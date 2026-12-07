"""Config flow of the Bayernluft integration."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, override

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import capabilities_to_data
from .const import (
    CONF_CAPABILITIES,
    CONF_FIRMWARE_CHECK,
    CONF_FROST_GUARD,
    CONF_MEASUREMENT_INTERVAL,
    CONF_POLL_INTERVAL,
    CONF_REDETECT,
    CONF_RESTORE,
    CONF_ROOM_MIN_TEMP,
    CONF_SHOW_PANEL,
    CONF_USE_HTTPS,
    CONF_USE_WEBSOCKET,
    CONF_VERIFY_SSL,
    DEFAULT_FIRMWARE_CHECK,
    DEFAULT_FROST_GUARD,
    DEFAULT_MEASUREMENT_INTERVAL,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_RESTORE,
    DEFAULT_ROOM_MIN_TEMP,
    DEFAULT_SHOW_PANEL,
    DEFAULT_USE_WEBSOCKET,
    DOMAIN,
    LOGGER,
    MODEL,
)
from .pybayernluft import (
    BayernluftAuthError,
    BayernluftClient,
    BayernluftConnectionError,
    BayernluftError,
    LiveData,
    detect_capabilities,
    normalize_host,
)

PASSWORD_SELECTOR = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)


def _connection_schema(defaults: Mapping[str, Any]) -> probatio.Schema:
    return probatio.Schema(
        {
            probatio.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            probatio.Optional(
                CONF_USE_HTTPS, default=defaults.get(CONF_USE_HTTPS, False)
            ): selector.BooleanSelector(),
            probatio.Optional(CONF_PASSWORD): PASSWORD_SELECTOR,
        }
    )


class CannotConnect(Exception):
    """The device could not be reached."""


class InvalidAuth(Exception):
    """The device rejected the password."""


class NotABayernluft(Exception):
    """The address answers, but not like a ventilation unit."""


async def validate_connection(
    hass: HomeAssistant, user_input: Mapping[str, Any]
) -> tuple[dict[str, Any], LiveData]:
    """Check the input against the device; return entry data and live data."""
    try:
        address = normalize_host(user_input[CONF_HOST])
    except ValueError as err:
        raise CannotConnect from err
    use_https = (
        address.use_https
        if address.use_https is not None
        else bool(user_input.get(CONF_USE_HTTPS, False))
    )
    data: dict[str, Any] = {
        CONF_HOST: address.host,
        CONF_USE_HTTPS: use_https,
        CONF_VERIFY_SSL: False,
    }
    if user_input.get(CONF_PASSWORD):
        data[CONF_PASSWORD] = user_input[CONF_PASSWORD]

    client = BayernluftClient(
        async_get_clientsession(hass),
        address.host,
        use_https=use_https,
        verify_ssl=False,
        password=data.get(CONF_PASSWORD),
    )
    try:
        live = await client.async_get_live()
    except BayernluftAuthError as err:
        raise InvalidAuth from err
    except BayernluftConnectionError as err:
        raise CannotConnect from err
    except BayernluftError as err:
        raise NotABayernluft from err
    if not live.mac:
        raise NotABayernluft
    return data, live


class BayernluftConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a BAYERNLÜFTER."""

    VERSION = 1

    async def _async_validate(
        self, user_input: Mapping[str, Any], errors: dict[str, str]
    ) -> tuple[dict[str, Any], LiveData] | None:
        try:
            return await validate_connection(self.hass, user_input)
        except CannotConnect:
            errors["base"] = "cannot_connect"
        except InvalidAuth:
            errors["base"] = "invalid_auth"
        except NotABayernluft:
            errors["base"] = "not_bayernluft"
        except Exception:
            LOGGER.exception("Unexpected error while checking the device")
            errors["base"] = "unknown"
        return None

    @override
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the address of the unit."""
        errors: dict[str, str] = {}
        if user_input is not None and (result := await self._async_validate(user_input, errors)):
            data, live = result
            await self.async_set_unique_id(live.mac)
            self._abort_if_unique_id_configured(
                updates={CONF_HOST: data[CONF_HOST], CONF_USE_HTTPS: data[CONF_USE_HTTPS]}
            )
            data[CONF_CAPABILITIES] = capabilities_to_data(detect_capabilities(live))
            return self.async_create_entry(title=live.device_name or MODEL, data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _connection_schema({}), user_input or {}
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address (or protocol, password) of a configured unit."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_PASSWORD) and entry.data.get(CONF_PASSWORD):
                user_input = {**user_input, CONF_PASSWORD: entry.data[CONF_PASSWORD]}
            if result := await self._async_validate(user_input, errors):
                data, live = result
                await self.async_set_unique_id(live.mac)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data_updates=data)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_connection_schema(entry.data),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The device asks for a (new) password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the password."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            candidate = {**entry.data, CONF_PASSWORD: user_input.get(CONF_PASSWORD, "")}
            if result := await self._async_validate(candidate, errors):
                _, live = result
                if live.mac != entry.unique_id:
                    return self.async_abort(reason="wrong_device")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input.get(CONF_PASSWORD, "")}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=probatio.Schema({probatio.Optional(CONF_PASSWORD): PASSWORD_SELECTOR}),
            description_placeholders={"name": entry.title},
            errors=errors,
        )

    @staticmethod
    @callback
    @override
    def async_get_options_flow(config_entry: ConfigEntry) -> BayernluftOptionsFlow:
        """Create the options flow."""
        return BayernluftOptionsFlow()


class BayernluftOptionsFlow(OptionsFlowWithReload):
    """Options of a configured unit."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show and save the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            # keep settings that live outside this form (e.g. the fireplace switch)
            options = {
                **self.config_entry.options,
                **{k: v for k, v in user_input.items() if k != CONF_REDETECT},
            }
            options[CONF_MEASUREMENT_INTERVAL] = int(options[CONF_MEASUREMENT_INTERVAL])
            options[CONF_POLL_INTERVAL] = int(options[CONF_POLL_INTERVAL])
            if user_input.get(CONF_REDETECT) and await self._async_redetect(errors):
                self.hass.config_entries.async_schedule_reload(self.config_entry.entry_id)
            if not errors:
                return self.async_create_entry(data=options)

        current = self.config_entry.options
        schema = probatio.Schema(
            {
                probatio.Optional(
                    CONF_USE_WEBSOCKET,
                    default=current.get(CONF_USE_WEBSOCKET, DEFAULT_USE_WEBSOCKET),
                ): selector.BooleanSelector(),
                probatio.Optional(
                    CONF_MEASUREMENT_INTERVAL,
                    default=current.get(CONF_MEASUREMENT_INTERVAL, DEFAULT_MEASUREMENT_INTERVAL),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=5,
                        max=600,
                        step=1,
                        unit_of_measurement="s",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                probatio.Optional(
                    CONF_POLL_INTERVAL,
                    default=current.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=10,
                        max=600,
                        step=1,
                        unit_of_measurement="s",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                probatio.Optional(
                    CONF_SHOW_PANEL,
                    default=current.get(CONF_SHOW_PANEL, DEFAULT_SHOW_PANEL),
                ): selector.BooleanSelector(),
                probatio.Optional(
                    CONF_FIRMWARE_CHECK,
                    default=current.get(CONF_FIRMWARE_CHECK, DEFAULT_FIRMWARE_CHECK),
                ): selector.BooleanSelector(),
                probatio.Optional(
                    CONF_FROST_GUARD,
                    default=current.get(CONF_FROST_GUARD, DEFAULT_FROST_GUARD),
                ): selector.BooleanSelector(),
                probatio.Optional(
                    CONF_ROOM_MIN_TEMP,
                    default=current.get(CONF_ROOM_MIN_TEMP, DEFAULT_ROOM_MIN_TEMP),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=0,
                        max=20,
                        step=0.5,
                        unit_of_measurement="°C",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                probatio.Optional(
                    CONF_RESTORE,
                    default=current.get(CONF_RESTORE, DEFAULT_RESTORE),
                ): selector.BooleanSelector(),
                probatio.Optional(CONF_REDETECT, default=False): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)

    async def _async_redetect(self, errors: dict[str, str]) -> bool:
        """Detect the unit's sensors again and store them in the entry."""
        entry = self.config_entry
        try:
            _, live = await validate_connection(self.hass, entry.data)
        except InvalidAuth:
            errors["base"] = "invalid_auth"
            return False
        except (CannotConnect, NotABayernluft):
            errors["base"] = "cannot_connect"
            return False
        self.hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, CONF_CAPABILITIES: capabilities_to_data(detect_capabilities(live))},
        )
        return True
