"""Coordinators of the Bayernluft integration.

The live coordinator does not poll on its own: a LiveFeed (WebSocket push with
HTTP fallback) delivers data, and the coordinator passes it on to the entities.
Changes of states (on/off, mode, stages, flags) are passed on at once; measured
values at most every `measurement_interval` seconds, to keep the recorder small.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from time import monotonic
from typing import override

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ANALYTICS_SAVE_DELAY,
    CONF_MEASUREMENT_INTERVAL,
    CONF_POLL_INTERVAL,
    CONF_USE_WEBSOCKET,
    DEFAULT_MEASUREMENT_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_USE_WEBSOCKET,
    DOMAIN,
    FIREPLACE_RETRY,
    FIRMWARE_UPDATE_INTERVAL,
    HOURS_UPDATE_INTERVAL,
    LOGGER,
    RESTORE_DELAY,
    ROOM_TOO_COLD_HYSTERESIS,
    RUN_STATE_SAVE_DELAY,
    STORAGE_VERSION,
)
from .pybayernluft import (
    BayernluftAuthError,
    BayernluftClient,
    BayernluftError,
    Capabilities,
    FeedState,
    LiveData,
    LiveFeed,
    OperatingHours,
)
from .pybayernluft.analytics import Analytics
from .pybayernluft.firmware import async_get_latest_firmware
from .pybayernluft.frost import FrostControl, FrostStep
from .pybayernluft.restore import RunState
from .split import (
    Command,
    fireplace_in_room,
    frost_takeover_enabled,
    restore_enabled,
    room_min_temperature,
    split_commands,
)

type BayernluftConfigEntry = ConfigEntry[BayernluftRuntimeData]

NOTIFICATIONS = {
    "frost_emergency": {
        "de": (
            "Bayernlüfter: Frostschutz",
            "Bei {name} reichte auch der volle Frostschutz-Lüfter nicht: Die Luft am "
            "Frischluft-Eintritt blieb bei {temperature} °C. Die Integration hat die "
            "Geräteregelung wieder eingeschaltet – das Gerät schützt seinen Wärmetauscher "
            "jetzt selbst (Automatik, Zu- und Abluft wieder gleich). Getrennte Stufen lassen "
            "sich danach wieder einstellen.",
        ),
        "en": (
            "Bayernlüfter: frost protection",
            "On {name} even the full frost-protection fan was not enough: the air at the "
            "fresh-air inlet stayed at {temperature} °C. The integration switched the unit "
            "control back on – the unit now protects its heat exchanger itself (automatic, "
            "supply and extract equal again). Separate stages can be set again afterwards.",
        ),
    },
    "room_too_cold": {
        "de": (
            "Bayernlüfter: Raum zu kalt",
            "Die Raumluft bei {name} (Abluft) hat nur noch {temperature} °C, die Warnschwelle "
            "ist {limit} °C. Wasserleitungen an Außenwänden können einfrieren – bitte heizen "
            "oder die Lüftung verringern.",
        ),
        "en": (
            "Bayernlüfter: room too cold",
            "The room air at {name} (extract air) is down to {temperature} °C, the warning "
            "threshold is {limit} °C. Water pipes near outer walls can freeze – heat the room "
            "or ventilate less.",
        ),
    },
    "fireplace_extract_off": {
        "de": (
            "Bayernlüfter: Feuerstätten-Schutz",
            "Bei {name} lief die Abluft (Stufe {extract}), während die Zuluft stand. Weil "
            "„Feuerstätte im Raum“ eingeschaltet ist, hat die Integration die Abluft sofort "
            "abgeschaltet. Bitte den Zuluftlüfter prüfen.",
        ),
        "en": (
            "Bayernlüfter: fireplace guard",
            "On {name} the extract fan ran (stage {extract}) while the supply fan stood "
            'still. As "fireplace in the room" is on, the integration switched the extract '
            "fan off at once. Please check the supply fan.",
        ),
    },
    "fireplace_extract_lowered": {
        "de": (
            "Bayernlüfter: Feuerstätten-Schutz",
            "Bei {name} lief die Abluft (Stufe {extract}) über der Zuluft (Stufe {supply}). "
            "Weil „Feuerstätte im Raum“ eingeschaltet ist, hat die Integration die Abluft "
            "sofort auf Stufe {supply} gesenkt.",
        ),
        "en": (
            "Bayernlüfter: fireplace guard",
            "On {name} the extract fan (stage {extract}) ran above the supply fan (stage "
            '{supply}). As "fireplace in the room" is on, the integration lowered the '
            "extract fan to stage {supply} at once.",
        ),
    },
    "fireplace_unit_off": {
        "de": (
            "Bayernlüfter: Feuerstätten-Schutz",
            "Bei {name} lief die Abluft (Stufe {extract}) über der Zuluft (Stufe {supply}), "
            "während die Geräteregelung an war. Weil „Feuerstätte im Raum“ eingeschaltet ist "
            "und sich die Abluft dann nicht einzeln stellen lässt, hat die Integration das "
            "Gerät sofort ausgeschaltet. Bitte das Gerät prüfen und danach wieder einschalten.",
        ),
        "en": (
            "Bayernlüfter: fireplace guard",
            "On {name} the extract fan (stage {extract}) ran above the supply fan (stage "
            '{supply}) while the unit control was on. As "fireplace in the room" is on and '
            "the extract fan cannot be set on its own then, the integration switched the unit "
            "off at once. Please check the unit and switch it on again afterwards.",
        ),
    },
    "fireplace_failed": {
        "de": (
            "Bayernlüfter: Feuerstätten-Schutz fehlgeschlagen",
            "Bei {name} läuft die Abluft (Stufe {extract}) über der Zuluft (Stufe {supply}), "
            "und „Feuerstätte im Raum“ ist eingeschaltet. Das Abschalten hat nicht geklappt: "
            "{error}. Bitte das Gerät sofort von Hand ausschalten. Die Integration versucht "
            "es weiter.",
        ),
        "en": (
            "Bayernlüfter: fireplace guard failed",
            "On {name} the extract fan (stage {extract}) runs above the supply fan (stage "
            '{supply}), and "fireplace in the room" is on. Switching it off failed: '
            "{error}. Please switch the unit off by hand at once. The integration keeps "
            "trying.",
        ),
    },
    "restored": {
        "de": (
            "Bayernlüfter: Betrieb wiederhergestellt",
            "{name} lief nach einer Unterbrechung (Stromausfall oder Neustart) nicht mehr wie "
            "vorher. Die Integration hat den vorherigen Betrieb wiederhergestellt: {state}.",
        ),
        "en": (
            "Bayernlüfter: operation restored",
            "{name} no longer ran as before after an interruption (power cut or restart). "
            "The integration restored the previous operation: {state}.",
        ),
    },
    "restore_failed": {
        "de": (
            "Bayernlüfter: Wiederherstellen fehlgeschlagen",
            "{name} lief nach einer Unterbrechung nicht mehr wie vorher ({state}). Das "
            "Zurückstellen hat nicht geklappt: {error}. Bitte in Home Assistant oder am Gerät "
            "wieder einstellen.",
        ),
        "en": (
            "Bayernlüfter: restore failed",
            "{name} no longer ran as before after an interruption ({state}). Restoring it "
            "failed: {error}. Please set it again in Home Assistant or on the unit.",
        ),
    },
}

RUN_STATE_TEXT = {
    "de": {
        "split": "getrennt, Zuluft {supply} / Abluft {extract}",
        "automatic": "Geräteregelung an, Automatik",
        "stage": "Geräteregelung an, Stufe {stage}",
    },
    "en": {
        "split": "separate, supply {supply} / extract {extract}",
        "automatic": "unit control on, automatic",
        "stage": "unit control on, stage {stage}",
    },
}

# Values whose change is passed on immediately.
DISCRETE_FIELDS: tuple[str, ...] = (
    "system_on",
    "system_mode",
    "speed",
    "speed_in",
    "speed_out",
    "speed_antifreeze",
    "frost_protection",
    "defrost",
    "speed_frozen",
    "timer_active",
    "cross_ventilation",
    "landlord_mode",
)


@dataclass
class BayernluftRuntimeData:
    """Everything a loaded config entry needs."""

    client: BayernluftClient
    live: BayernluftLiveCoordinator
    hours: BayernluftHoursCoordinator | None
    capabilities: Capabilities
    firmware: BayernluftFirmwareCoordinator | None = None


def discrete_changed(old: LiveData, new: LiveData) -> bool:
    """Return True if any state value differs between two data sets."""
    return any(getattr(old, name) != getattr(new, name) for name in DISCRETE_FIELDS)


class BayernluftLiveCoordinator(DataUpdateCoordinator[LiveData]):
    """Hand live data from the device's feed to the entities."""

    config_entry: BayernluftConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: BayernluftConfigEntry,
        client: BayernluftClient,
        initial: LiveData,
    ) -> None:
        """Initialize the coordinator with the data read during setup."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {client.host}",
            update_interval=None,
        )
        options = config_entry.options
        self.client = client
        self.measurement_interval = float(
            options.get(CONF_MEASUREMENT_INTERVAL, DEFAULT_MEASUREMENT_INTERVAL)
        )
        self.feed = LiveFeed(
            client,
            self._handle_data,
            self._handle_state,
            use_websocket=options.get(CONF_USE_WEBSOCKET, DEFAULT_USE_WEBSOCKET),
            poll_interval=float(options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)),
        )
        self.feed_state: FeedState | None = None
        self.data = initial
        self._last_publish = monotonic()
        self._firmware = initial.fw_wifi
        self.analytics = Analytics()
        self._store: Store[dict] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{config_entry.entry_id}.analytics"
        )
        self._save_scheduled = False
        self.frost_takeover = frost_takeover_enabled(config_entry)
        self.frost = FrostControl()
        self._frost_busy = False
        self.room_min_temperature = room_min_temperature(config_entry)
        self._room_warned = False
        self._latest = initial
        self.restore = restore_enabled(config_entry)
        self.run_state: RunState | None = None
        self._run_store: Store[dict] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{config_entry.entry_id}.run_state"
        )
        # Setting up counts as after an interruption: the unit may have lost
        # power while Home Assistant was down (often both at once).
        self._interrupted = True
        self._restore_cancel: CALLBACK_TYPE | None = None
        self._restoring = False
        self._fireplace_busy = False
        self._fireplace_retry_at = 0.0
        self._fireplace_failed = False

    @property
    def latest(self) -> LiveData:
        """The newest frame from the unit (entities may show an older one, see above)."""
        return self._latest

    async def async_load_analytics(self) -> None:
        """Restore the running totals from the last run."""
        self.analytics = Analytics.from_dict(await self._store.async_load())

    async def async_save_analytics(self) -> None:
        """Write the running totals now."""
        await self._store.async_save(self.analytics.to_dict())

    async def async_load_run_state(self) -> None:
        """Restore the last operation seen before Home Assistant stopped."""
        self.run_state = RunState.from_dict(await self._run_store.async_load())

    def _analytics_to_save(self) -> dict:
        self._save_scheduled = False
        return self.analytics.to_dict()

    @callback
    def _schedule_save(self) -> None:
        # Store.async_delay_save postpones a pending write on every call, so
        # only one write is scheduled at a time.
        if not self._save_scheduled:
            self._save_scheduled = True
            self._store.async_delay_save(self._analytics_to_save, ANALYTICS_SAVE_DELAY)

    @override
    async def _async_update_data(self) -> LiveData:
        """Read over HTTP; used for a manual refresh and after commands."""
        try:
            self._latest = await self.client.async_get_live()
            return self._latest
        except BayernluftAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err

    @callback
    def _handle_data(self, data: LiveData) -> None:
        """Take data from the feed; pass it on when it matters."""
        now = monotonic()
        self._latest = data
        self.analytics.feed(now, data)
        self._schedule_save()
        self._check_fireplace(now, data)
        self._run_frost_control(now, data)
        self._check_room_temperature(data)
        self._track_run_state(data)
        if (
            self.last_update_success
            and self.data is not None
            and not discrete_changed(self.data, data)
            and now - self._last_publish < self.measurement_interval
        ):
            return
        self._last_publish = now
        self._async_check_firmware(data)
        self.async_set_updated_data(data)

    @callback
    def _check_fireplace(self, now: float, data: LiveData) -> None:
        """Fireplace in the room: stop an extract fan that runs above the supply fan.

        Checked on every frame, whoever set the stages (the unit itself, its own
        web interface, a stopped supply fan). The unit reports the stage it drives
        each fan with, not whether the fan turns – a fan that stands although its
        stage is set cannot be seen here.
        """
        if self._fireplace_busy or not fireplace_in_room(self.config_entry):
            return
        supply, extract = data.speed_in, data.speed_out
        if supply is None or extract is None or extract <= supply:
            self._fireplace_failed = False
            return
        if now < self._fireplace_retry_at:
            return
        self._fireplace_busy = True
        self._fireplace_retry_at = now + FIREPLACE_RETRY
        self.config_entry.async_create_background_task(
            self.hass,
            self._async_fireplace_stop(data, supply, extract),
            f"{DOMAIN} fireplace {self.client.host}",
        )

    async def _async_fireplace_stop(self, data: LiveData, supply: int, extract: int) -> None:
        control_on = data.system_on is not False
        try:
            if control_on:
                # the extract fan cannot be set on its own while the control is on
                await self.client.async_set_power(False)
            else:
                await self.client.async_set_extract_stage(supply)
        except BayernluftError as err:
            LOGGER.error(
                "Fireplace in the room: extract %s above supply %s on %s, stopping it failed: %s",
                extract,
                supply,
                self.config_entry.title,
                err,
            )
            if not self._fireplace_failed:
                self._fireplace_failed = True
                self._notify("fireplace_failed", supply=supply, extract=extract, error=str(err))
            self._fireplace_busy = False
            return
        if control_on:
            kind, action = "fireplace_unit_off", "switched the unit off"
        elif supply == 0:
            kind, action = "fireplace_extract_off", "switched the extract fan off"
        else:
            kind, action = "fireplace_extract_lowered", f"lowered the extract fan to {supply}"
        LOGGER.warning(
            "Fireplace in the room: extract %s above supply %s on %s, %s",
            extract,
            supply,
            self.config_entry.title,
            action,
        )
        self._notify(kind, supply=supply, extract=extract)
        self._fireplace_busy = False
        await self.async_request_refresh()

    @callback
    def _run_frost_control(self, now: float, data: LiveData) -> None:
        """Run the frost fan while supply and extract run apart (control off)."""
        if not self.frost_takeover or self._frost_busy:
            return
        step = self.frost.update(now, data)
        if step is None:
            return
        self._frost_busy = True
        self.config_entry.async_create_background_task(
            self.hass, self._async_frost_step(step, data), f"{DOMAIN} frost {self.client.host}"
        )

    async def _async_frost_step(self, step: FrostStep, data: LiveData) -> None:
        try:
            if step.emergency:
                await self.client.async_set_power(True)
                LOGGER.warning(
                    "Frost protection: full frost output was not enough on %s (%s °C), "
                    "switched the unit control back on",
                    self.config_entry.title,
                    data.temp_fresh,
                )
                self._notify("frost_emergency", temperature=data.temp_fresh)
            elif step.output is not None:
                LOGGER.debug("Frost protection: output %s at %s °C", step.output, data.temp_fresh)
                await self.client.async_set_antifreeze_output(step.output)
        except BayernluftError as err:
            # the controller tries again after its interval
            LOGGER.warning(
                "Frost protection: command to %s failed: %s", self.config_entry.title, err
            )
            self._frost_busy = False
            return
        self._frost_busy = False
        await self.async_request_refresh()

    @callback
    def _track_run_state(self, data: LiveData) -> None:
        """Remember how the unit runs; after an interruption, compare first."""
        if self._restore_cancel is not None or self._restoring:
            return  # the unit may still be starting up, or the restore is on its way
        if self._interrupted:
            self._interrupted = False
            target = self.run_state
            if (
                self.restore
                and target is not None
                and target.mode != "off"
                and not target.matches(data)
            ):
                LOGGER.debug(
                    "%s runs differently after an interruption, check again in %s s",
                    self.config_entry.title,
                    RESTORE_DELAY,
                )
                self._restore_cancel = async_call_later(self.hass, RESTORE_DELAY, self._restore_due)
                return
        state = RunState.from_data(data)
        if state is not None and state != self.run_state:
            self.run_state = state
            self._run_store.async_delay_save(self._run_state_to_save, RUN_STATE_SAVE_DELAY)

    def _run_state_to_save(self) -> dict:
        return self.run_state.to_dict() if self.run_state is not None else {}

    @callback
    def async_cancel_restore(self) -> None:
        """Drop a pending restore (on unload, a new interruption or a command)."""
        if self._restore_cancel is not None:
            self._restore_cancel()
            self._restore_cancel = None

    @callback
    def async_user_command(self) -> None:
        """A command from Home Assistant: what the owner chooses now wins."""
        if self._restore_cancel is not None:
            LOGGER.debug("Restore of %s dropped: command sent", self.config_entry.title)
        self.async_cancel_restore()

    @callback
    def _restore_due(self, _now: datetime) -> None:
        self._restore_cancel = None
        target = self.run_state
        data = self._latest
        if target is None or target.matches(data):
            return  # the unit got there by itself
        self._restoring = True
        self.config_entry.async_create_background_task(
            self.hass, self._async_restore(target, data), f"{DOMAIN} restore {self.client.host}"
        )

    def _restore_commands(self, target: RunState, data: LiveData) -> list[Command]:
        client = self.client
        if target.mode == "split":
            extract = target.extract
            if fireplace_in_room(self.config_entry):
                extract = min(extract, target.supply)
            return split_commands(client, data, target.supply, extract)
        commands: list[Command] = []
        if data.system_on is not True:
            commands.append(lambda: client.async_set_power(True))
        if target.stage is not None:
            stage = target.stage
            commands.append(lambda: client.async_set_stage(stage))
        elif data.system_on and data.speed_frozen:
            commands.append(client.async_release_automatic)
        return commands

    def _describe(self, state: RunState) -> str:
        texts = RUN_STATE_TEXT[self._language()]
        if state.mode == "split":
            return texts["split"].format(supply=state.supply, extract=state.extract)
        if state.stage is not None:
            return texts["stage"].format(stage=state.stage)
        return texts["automatic"]

    async def _async_restore(self, target: RunState, data: LiveData) -> None:
        try:
            for command in self._restore_commands(target, data):
                await command()
        except BayernluftError as err:
            LOGGER.warning(
                "Could not restore the operation of %s: %s", self.config_entry.title, err
            )
            self._notify("restore_failed", state=self._describe(target), error=str(err))
        else:
            LOGGER.info(
                "%s ran differently after an interruption, restored: %s",
                self.config_entry.title,
                target,
            )
            self._notify("restored", state=self._describe(target))
        finally:
            self._restoring = False
        await self.async_request_refresh()

    @callback
    def _check_room_temperature(self, data: LiveData) -> None:
        """Warn once when the room (extract air) gets colder than the threshold."""
        limit = self.room_min_temperature
        if limit is None or data.temp_out is None:
            return
        if data.temp_out < limit and not self._room_warned:
            self._room_warned = True
            LOGGER.warning("Room air at %s °C on %s", data.temp_out, self.config_entry.title)
            self._notify("room_too_cold", temperature=data.temp_out, limit=limit)
        elif data.temp_out >= limit + ROOM_TOO_COLD_HYSTERESIS:
            self._room_warned = False

    def _language(self) -> str:
        return "de" if (self.hass.config.language or "").startswith("de") else "en"

    @callback
    def _notify(self, kind: str, **fields: float | str | None) -> None:
        language = self._language()
        title, message = NOTIFICATIONS[kind][language]

        def text(value: float | str | None) -> str:
            if value is None:
                return "–"
            if isinstance(value, float):
                number = f"{value:.1f}"
                return number.replace(".", ",") if language == "de" else number
            return str(value)

        persistent_notification.async_create(
            self.hass,
            message.format(
                name=self.config_entry.title, **{key: text(value) for key, value in fields.items()}
            ),
            title=title,
            notification_id=f"{DOMAIN}_{kind}_{self.config_entry.entry_id}",
        )

    @callback
    def _handle_state(self, state: FeedState, error: BayernluftError | None) -> None:
        """React to the feed's connection state."""
        self.feed_state = state
        if state is FeedState.OFFLINE:
            # unreachable (power cut, reboot, WLAN): compare again when it is back
            self._interrupted = True
            self.async_cancel_restore()
        if state is FeedState.OFFLINE and error is not None:
            if isinstance(error, BayernluftAuthError):
                self.config_entry.async_start_reauth(self.hass)
            self.async_set_update_error(error)
            return
        self.async_update_listeners()

    @callback
    def _async_check_firmware(self, data: LiveData) -> None:
        """Keep the firmware version in the device registry up to date."""
        if not data.fw_wifi or data.fw_wifi == self._firmware:
            return
        self._firmware = data.fw_wifi
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, self.config_entry.unique_id), self.config_entry.entry_id
        )
        if device is not None:
            registry.async_update_device(device.id, sw_version=data.fw_wifi)


class BayernluftHoursCoordinator(DataUpdateCoordinator[OperatingHours | None]):
    """Read the operating hours every few minutes."""

    config_entry: BayernluftConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: BayernluftConfigEntry,
        client: BayernluftClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} {client.host} operating hours",
            update_interval=HOURS_UPDATE_INTERVAL,
        )
        self.client = client

    @override
    async def _async_update_data(self) -> OperatingHours | None:
        try:
            return await self.client.async_get_operating_hours()
        except BayernluftAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err


class BayernluftFirmwareCoordinator(DataUpdateCoordinator[str | None]):
    """Read the newest firmware version from the vendor's change list (opt-in)."""

    config_entry: BayernluftConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: BayernluftConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=f"{DOMAIN} firmware",
            update_interval=FIRMWARE_UPDATE_INTERVAL,
        )

    @override
    async def _async_update_data(self) -> str | None:
        try:
            return await async_get_latest_firmware(async_get_clientsession(self.hass))
        except BayernluftError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
