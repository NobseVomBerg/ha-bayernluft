/*
 * Bayernluft dashboard card: a compact overview of one unit for any dashboard.
 *
 *   type: custom:bayernluft-card
 *   device: <config entry id>   # optional, default: the first unit
 *   hours: 24                   # time span of the temperature chart (6, 12, 24, 48)
 *   show_graph: true
 *   show_humidity: true
 *   show_controls: true         # on/off, stage A/1-10, timer +1 h, supply/extract -/+
 *   show_name: true             # the sidebar panel hides it (it has its own heading)
 *   show_heat_recovery: true    # the sidebar panel hides it (its diagram shows it)
 *
 * Loaded automatically by the integration (no resource to add). No build step,
 * no external libraries; texts follow the user's profile language (de/en).
 * The controls only call the integration's own entities (fan, timer button),
 * so the integration's checks and error messages apply.
 */

const CARD_TEXT = {
  de: {
    name: "Bayernluft",
    description: "Kompakte Übersicht und Bedienung eines BAYERNLÜFTERs: Stufe, Automatik, Timer, WRG, Feuchte, Temperaturverlauf.",
    supply: "Zuluft",
    extract: "Abluft",
    outdoor: "Außenluft",
    heatRecovery: "WRG",
    automatic: "Automatik",
    manual: "Manuell",
    off: "Aus",
    toAutomatic: "zur Automatik",
    stageShort: "Stufe",
    humidity: "rel. Feuchte",
    noDevice: "Kein BAYERNLÜFTER gefunden.",
    loading: "Lade …",
    noData: "Noch keine Verlaufsdaten.",
    hoursLabel: "Zeitraum der Grafik",
    deviceLabel: "Gerät",
    graphLabel: "Temperaturgrafik zeigen",
    humidityLabel: "Feuchte zeigen",
    controlsLabel: "Bedienung zeigen (Ein/Aus, Stufe, Timer, Zu-/Abluft getrennt)",
    firstDevice: "erstes Gerät",
    stages: "Lüfterstufe",
    autoTitle: "Automatik: das Gerät wählt die Stufe selbst",
    stageTitle: "Stufe {n} fest einstellen (Zu- und Abluft, Automatik pausiert)",
    powerOn: "Geräteregelung einschalten",
    powerOff: "Geräteregelung ausschalten (Lüfter und Frostschutz aus)",
    confirmOff: "Aus?",
    confirmOffTitle: "Nochmal tippen zum Ausschalten",
    timer: "+1 h",
    timerTitle: "Timer +1 Stunde (läuft mit der am Gerät eingestellten Timer-Stufe)",
    timerActive: "Timer läuft – tippen verlängert um 1 Stunde",
    failed: "Befehl fehlgeschlagen",
    split: "Getrennt",
    splitHint: "Getrennte Stufen schalten die Geräteregelung aus (Frostschutz übernimmt dann Home Assistant) – zum Bestätigen nochmal tippen.",
    fireplaceBlocked: "Feuerstätte im Raum: Abluft nie über Zuluft",
    supplyShort: "Zu",
    extractShort: "Ab",
    autoLabel: "Auto",
    linked: "Gekoppelt",
    unlinked: "Getrennt",
    linkTitleLinked: "Zu- und Abluft laufen gleich – tippen, um sie getrennt einzustellen",
    linkTitleUnlinked: "Getrennt – tippen setzt beide auf die Zuluftstufe (Regelung wieder an)",
    linkTitleUndo: "Zurück zu gleichen Stufen",
    stageBoth: "Stufe {n} für Zu- und Abluft (Automatik pausiert)",
    stageSide: "{side}: Stufe {n}",
    fireplace: "Feuerstätte",
    fireplaceOn: "Feuerstätte im Raum: Abluft nie über Zuluft – tippen zum Ausschalten",
    fireplaceOff: "Feuerstätte im Raum aus – tippen zum Einschalten",
    fireplaceConfirm: "Schutz aus? Nochmal tippen",
    modeLabel: "Betriebsart",
    modes: { comfort: "Behaglichkeitsmodus", basement: "Kellermodus", timed: "Zeitgesteuert" },
  },
  en: {
    name: "Bayernluft",
    description: "Compact overview and control of a BAYERNLÜFTER: stage, automatic, timer, heat recovery, humidity, temperature history.",
    supply: "Supply",
    extract: "Extract",
    outdoor: "Outdoor",
    heatRecovery: "Heat recovery",
    automatic: "Automatic",
    manual: "Manual",
    off: "Off",
    toAutomatic: "back to automatic",
    stageShort: "Stage",
    humidity: "rel. humidity",
    noDevice: "No BAYERNLÜFTER found.",
    loading: "Loading …",
    noData: "No history yet.",
    hoursLabel: "Chart time span",
    deviceLabel: "Unit",
    graphLabel: "Show temperature chart",
    humidityLabel: "Show humidity",
    controlsLabel: "Show controls (on/off, stage, timer, separate supply/extract)",
    firstDevice: "first unit",
    stages: "Fan stage",
    autoTitle: "Automatic: the unit chooses the stage itself",
    stageTitle: "Set stage {n} (supply and extract, pauses the automatic)",
    powerOn: "Switch the unit control on",
    powerOff: "Switch the unit control off (fans and frost protection off)",
    confirmOff: "Off?",
    confirmOffTitle: "Tap again to switch off",
    timer: "+1 h",
    timerTitle: "Timer +1 hour (runs at the timer stage set on the unit)",
    timerActive: "Timer running – tap to add 1 hour",
    failed: "Command failed",
    split: "Separate",
    splitHint: "Separate stages switch the unit control off (Home Assistant then takes over the frost protection) – tap again to confirm.",
    fireplaceBlocked: "Fireplace in the room: extract never above supply",
    supplyShort: "In",
    extractShort: "Out",
    autoLabel: "Auto",
    linked: "Linked",
    unlinked: "Separate",
    linkTitleLinked: "Supply and extract run alike – tap to set them apart",
    linkTitleUnlinked: "Separate – tap to set both to the supply stage (control on again)",
    linkTitleUndo: "Back to equal stages",
    stageBoth: "Stage {n} for supply and extract (pauses the automatic)",
    stageSide: "{side}: stage {n}",
    fireplace: "Fireplace",
    fireplaceOn: "Fireplace in the room: extract never above supply – tap to switch off",
    fireplaceOff: "Fireplace in the room off – tap to switch on",
    fireplaceConfirm: "Guard off? Tap again",
    modeLabel: "Operating mode",
    modes: { comfort: "Comfort mode", basement: "Basement mode", timed: "Timed" },
  },
};

// Reference palette, categorical slots 1-3 (validated all-pairs), light / dark.
const CARD_COLORS = {
  light: { outdoor: "#2a78d6", supply: "#1baf7a", extract: "#eb6834" },
  dark: { outdoor: "#3987e5", supply: "#199e70", extract: "#d95926" },
};

const cardEsc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const SVG_NS = "http://www.w3.org/2000/svg";

function cardText(hass) {
  const language = (hass?.locale?.language || hass?.language || "en").toLowerCase();
  return language.startsWith("de") ? CARD_TEXT.de : CARD_TEXT.en;
}

// One request for all cards on a page.
let devicesPromise = null;
let devicesFetched = 0;
function loadDevices(hass) {
  if (!devicesPromise || Date.now() - devicesFetched > 60000) {
    devicesFetched = Date.now();
    devicesPromise = hass.callWS({ type: "bayernluft/devices" }).then((r) => r.devices || []);
    devicesPromise.catch(() => (devicesPromise = null));
  }
  return devicesPromise;
}

class BayernluftCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("bayernluft-card-editor");
  }

  static getStubConfig() {
    return { hours: 24, show_graph: true, show_humidity: true, show_controls: true };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._device = null;
    this._series = null;
    this._seriesFetched = 0;
  }

  setConfig(config) {
    const hours = Number(config.hours ?? 24);
    this._config = {
      hours: [6, 12, 24, 48].includes(hours) ? hours : 24,
      show_graph: config.show_graph !== false,
      show_humidity: config.show_humidity !== false,
      show_name: config.show_name !== false,
      show_heat_recovery: config.show_heat_recovery !== false,
      show_controls: config.show_controls !== false,
      device: config.device || null,
    };
    this._series = null;
    this._built = false;
    if (this._hass) this._start();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._start();
    else this._update();
  }

  getCardSize() {
    const controls = this._config?.show_controls === false ? 0 : 2;
    return (this._config?.show_graph === false ? 2 : 5) + controls;
  }

  getGridOptions() {
    const graph = this._config?.show_graph !== false;
    const controls = this._config?.show_controls === false ? 0 : 2;
    return {
      columns: 12,
      rows: (graph ? 5 : 2) + controls,
      min_columns: 6,
      min_rows: (graph ? 4 : 2) + controls,
    };
  }

  connectedCallback() {
    this._timer = setInterval(() => this._loadSeries(true), 300000);
    this._resize = new ResizeObserver(() => {
      const box = this.shadowRoot.querySelector(".chart");
      if (box && this._series && Math.abs((box.clientWidth || 0) - (this._chartWidth || 0)) > 4) {
        this._renderChart();
      }
    });
    this._resize.observe(this);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._resize?.disconnect();
    clearTimeout(this._armTimer);
    clearTimeout(this._busyTimer);
    clearTimeout(this._errorTimer);
  }

  get _t() {
    return cardText(this._hass);
  }

  get _locale() {
    return this._hass?.locale?.language || this._hass?.language || "en";
  }

  get _colors() {
    return this._hass?.themes?.darkMode ? CARD_COLORS.dark : CARD_COLORS.light;
  }

  _entity(key, domain = "sensor") {
    const info = this._device?.entities?.[`${domain}.${key}`];
    return info && !info.disabled ? info.entity_id : null;
  }

  _state(key, domain = "sensor") {
    const id = this._entity(key, domain);
    return id ? this._hass.states[id] : undefined;
  }

  _num(value, digits) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || Number.isNaN(number)) return "–";
    return number.toLocaleString(this._locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  _value(key, digits, withUnit = true) {
    const state = this._state(key);
    if (!state || state.state === "unknown" || state.state === "unavailable") return "–";
    const unit = withUnit ? state.attributes.unit_of_measurement : "";
    return `${this._num(state.state, digits)}${unit ? ` ${unit}` : ""}`;
  }

  async _start() {
    if (!this._config || !this._hass) return;
    try {
      const devices = await loadDevices(this._hass);
      this._device = devices.find((d) => d.entry_id === this._config.device) || devices[0] || null;
    } catch (_err) {
      this._device = null;
    }
    this._build();
    this._loadSeries(false);
  }

  _build() {
    const t = this._t;
    if (!this._device) {
      this.shadowRoot.innerHTML = `<style>${CARD_STYLE}</style><ha-card><div class="pad muted">${cardEsc(t.noDevice)}</div></ha-card>`;
      return;
    }
    const hum = this._config.show_humidity && this._device.capabilities?.humidity;
    const controls = this._config.show_controls && Boolean(this._entity("ventilation", "fan"));
    const name = this._config.show_name ? `<button class="name" type="button">${cardEsc(this._device.name)}</button>` : "";
    const timer =
      controls && this._entity("timer", "button")
        ? `<button type="button" class="ctl timer" data-a="timer"><ha-icon icon="mdi:timer-plus-outline"></ha-icon><span>${cardEsc(t.timer)}</span></button>`
        : "";
    const power = controls
      ? `<button type="button" class="ctl power" data-a="power"><ha-icon icon="mdi:power"></ha-icon><span class="arm-text"></span></button>`
      : "";
    const wrg = this._config.show_heat_recovery;
    const fire = controls && Boolean(this._entity("fireplace_in_room", "switch"));
    const fireHtml = fire
      ? `<button type="button" class="fire" data-a="fireplace"><ha-icon></ha-icon><span class="fire-text"></span></button>`
      : "";
    const modeHtml =
      controls && this._entity("system_mode", "select")
        ? `<select class="mode-select" aria-label="${cardEsc(t.modeLabel)}" title="${cardEsc(t.modeLabel)}"></select>`
        : '<span class="mode" data-k="mode"></span>';
    const body = controls
      ? `${this._stagesHtml()}
        <div class="hint" hidden></div>
        <div class="err" hidden></div>
        ${
          wrg || hum
            ? `<div class="info">
                ${wrg ? `<span><ha-icon icon="mdi:heat-wave"></ha-icon>${cardEsc(t.heatRecovery)} <b data-k="eff"></b></span>` : ""}
                ${hum ? `<span>${cardEsc(t.humidity)} ${cardEsc(t.supply)} <b data-k="rh-in"></b> · ${cardEsc(t.extract)} <b data-k="rh-out"></b></span>` : ""}
              </div>`
            : ""
        }`
      : `<div class="row">
          <div class="fig"><ha-icon icon="mdi:fan-chevron-down"></ha-icon><div><div class="lbl">${cardEsc(t.supply)}</div><div class="val" data-k="in"></div></div></div>
          <div class="fig"><ha-icon icon="mdi:fan-chevron-up"></ha-icon><div><div class="lbl">${cardEsc(t.extract)}</div><div class="val" data-k="out"></div></div></div>
          ${wrg ? `<div class="fig"><ha-icon icon="mdi:heat-wave"></ha-icon><div><div class="lbl">${cardEsc(t.heatRecovery)}</div><div class="val" data-k="eff"></div></div></div>` : ""}
        </div>
        ${
          hum
            ? `<div class="row humidity"><span class="lbl">${cardEsc(t.humidity)}</span>
                <span>${cardEsc(t.supply)} <b data-k="rh-in"></b></span>
                <span>${cardEsc(t.extract)} <b data-k="rh-out"></b></span></div>`
            : ""
        }`;
    this.shadowRoot.innerHTML = `
      <style>${CARD_STYLE}</style>
      <ha-card>
        <div class="head">
          <div class="left">${power}${timer}${name}</div>
          <span class="right">${
            // Fireplace button next to the mode: in the panel (no name, one line)
            // left of it, in the card (name, the right part wraps) right of it.
            this._config.show_name ? modeHtml + fireHtml : fireHtml + modeHtml
          }${
            // With the controls shown, power button, Auto and the bracket already tell
            // the state; the badge is only needed for the read-only card.
            controls
              ? ""
              : '<span class="status"><span data-k="automode-label"></span><span class="go" data-k="automode"></span></span>'
          }</span>
        </div>
        ${body}
        ${this._config.show_graph ? `<div class="graph"><div class="chart"></div><div class="legend"></div></div>` : ""}
      </ha-card>`;
    this.shadowRoot.querySelector(".name")?.addEventListener("click", () => {
      const id = this._entity("ventilation", "fan");
      if (id) this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: id }, bubbles: true, composed: true }));
    });
    this.shadowRoot.querySelector("ha-card").addEventListener("click", (event) => {
      const button = event.target.closest("button[data-a]");
      if (button && !button.disabled) this._control(button);
    });
    this.shadowRoot.querySelector(".mode-select")?.addEventListener("change", (event) => this._selectMode(event.target));
    this._built = true;
    this._update();
  }

  // Separate stages need the integration's action bayernluft.set_split_stages,
  // which the payload announces with "split".
  _splitAvailable() {
    return Boolean(
      this._device?.split && this._entity("fan_stage_supply") && this._entity("fan_stage_extract"),
    );
  }

  // Two bars (supply, extract), the bracket that links them, and Auto.
  _stagesHtml() {
    const t = this._t;
    const bar = (side, label) =>
      Array.from(
        { length: 10 },
        (_, i) => `<button type="button" class="seg" data-a="stage" data-side="${side}" data-n="${i + 1}">${i + 1}</button>`,
      ).join("");
    const label = (long, short) => `<span class="long">${cardEsc(long)}</span><span class="short">${cardEsc(short)}</span>`;
    const link = this._splitAvailable()
      ? `<button type="button" class="link" data-a="link"><ha-icon></ha-icon><span class="link-text"></span></button>`
      : "";
    return `
      <div class="stagegrid ${link ? "" : "nolink"}">
        <span class="lbl l-in">${label(t.supply, t.supplyShort)}</span>
        <div class="bar b-in" role="group" aria-label="${cardEsc(t.supply)}">${bar("in")}</div>
        <span class="lbl l-out">${label(t.extract, t.extractShort)}</span>
        <div class="bar b-out" role="group" aria-label="${cardEsc(t.extract)}">${bar("out")}</div>
        ${link}
        <button type="button" class="auto" data-a="auto" title="${cardEsc(t.autoTitle)}">${cardEsc(t.autoLabel)}</button>
      </div>`;
  }

  _fireplaceOn() {
    const state = this._state("fireplace_in_room", "switch");
    return state ? state.state === "on" : Boolean(this._device?.split?.fireplace);
  }

  _stageState() {
    const fan = this._state("ventilation", "fan");
    const supply = Number(this._state("fan_stage_supply")?.state);
    const extract = Number(this._state("fan_stage_extract")?.state);
    const valid = Number.isFinite(supply) && Number.isFinite(extract);
    const on = fan?.state === "on";
    // control off while fans run: the unit is in split operation
    const split = fan?.state === "off" && valid && (supply > 0 || extract > 0);
    return {
      valid,
      on,
      auto: on && fan?.attributes?.preset_mode === "auto",
      split,
      supply: valid ? supply : 0,
      extract: valid ? extract : 0,
      linked: !split && !this._unlinked,
      fireplace: this._fireplaceOn(),
    };
  }

  // State of the controls as one string: a change ends the "busy" marker.
  _controlSignature() {
    const fan = this._state("ventilation", "fan");
    const timer = this._state("timer", "binary_sensor");
    return [
      fan?.state,
      fan?.attributes?.percentage,
      fan?.attributes?.preset_mode,
      timer?.state,
      this._state("fan_stage_supply")?.state,
      this._state("fan_stage_extract")?.state,
      this._state("fireplace_in_room", "switch")?.state,
    ].join("|");
  }

  _disarm() {
    this._armed = false;
    this._splitArmed = null;
    this._fireArmed = false;
    clearTimeout(this._armTimer);
  }

  _arm(apply) {
    clearTimeout(this._armTimer);
    apply();
    this._armTimer = setTimeout(() => {
      this._disarm();
      this._updateControls();
    }, 4000);
    this._updateControls();
  }

  _segTarget(state, side, n) {
    return {
      supply: side === "in" ? n : state.supply,
      extract: side === "out" ? n : state.extract,
    };
  }

  _control(button) {
    const t = this._t;
    const action = button.dataset.a;
    const fanId = this._entity("ventilation", "fan");
    const state = this._stageState();
    let call;
    if (action === "power") {
      if (!state.on) call = ["fan", "turn_on", { entity_id: fanId }];
      else if (this._armed) call = ["fan", "turn_off", { entity_id: fanId }];
      else {
        // Switching off also stops the frost protection: ask with a second tap.
        this._arm(() => {
          this._splitArmed = null;
          this._armed = true;
        });
        return;
      }
    } else if (action === "stage") {
      const n = Number(button.dataset.n);
      if (state.linked) call = ["fan", "set_percentage", { entity_id: fanId, percentage: n * 10 }];
      else {
        const key = `${button.dataset.side}:${n}`;
        if (!state.split && this._splitArmed !== key) {
          // Leaving the unit's own control: ask with a second tap on the same field.
          this._arm(() => {
            this._armed = false;
            this._splitArmed = key;
          });
          return;
        }
        const target = this._segTarget(state, button.dataset.side, n);
        call = [
          "bayernluft",
          "set_split_stages",
          { config_entry_id: this._device.entry_id, supply: target.supply, extract: target.extract },
        ];
      }
    } else if (action === "link") {
      if (state.split) {
        // close the bracket: both to the supply stage, unit control on again
        const stage = state.supply || state.extract || 1;
        this._unlinked = false;
        call = ["fan", "set_percentage", { entity_id: fanId, percentage: stage * 10 }];
      } else {
        // only the view changes; a command goes out with the next tap on a bar
        this._unlinked = !this._unlinked;
        this._disarm();
        this._updateControls();
        return;
      }
    } else if (action === "auto") {
      this._unlinked = false;
      call = ["fan", "set_preset_mode", { entity_id: fanId, preset_mode: "auto" }];
    } else if (action === "timer") call = ["button", "press", { entity_id: this._entity("timer", "button") }];
    else if (action === "fireplace") {
      const entityId = this._entity("fireplace_in_room", "switch");
      if (!this._fireplaceOn()) call = ["switch", "turn_on", { entity_id: entityId }];
      else if (this._fireArmed) call = ["switch", "turn_off", { entity_id: entityId }];
      else {
        // switching a safety guard off: ask with a second tap
        this._arm(() => {
          this._armed = false;
          this._splitArmed = null;
          this._fireArmed = true;
        });
        return;
      }
    }
    if (!call) return;
    this._disarm();
    this._busy = button;
    this._busySignature = this._controlSignature();
    clearTimeout(this._busyTimer);
    this._busyTimer = setTimeout(() => this._clearBusy(), 10000);
    this._showError("");
    this._updateControls();
    this._hass.callService(...call).then(
      () => {
        // The integration has sent the command and asked for fresh data; a
        // command that changes nothing visible (same stage, timer +1 h) ends here.
        clearTimeout(this._busyTimer);
        this._busyTimer = setTimeout(() => this._clearBusy(), 2500);
      },
      (err) => {
        this._clearBusy();
        this._showError(`${t.failed}: ${err?.message || err}`);
      },
    );
  }

  // Operating mode: the integration rewrites the unit's parameter block (only the mode).
  _selectMode(select) {
    const t = this._t;
    const entityId = this._entity("system_mode", "select");
    if (!entityId) return;
    select.disabled = true;
    this._showError("");
    this._hass.callService("select", "select_option", { entity_id: entityId, option: select.value }).then(
      () => {
        select.disabled = false;
      },
      (err) => {
        select.disabled = false;
        this._updateMode(true);
        this._showError(`${t.failed}: ${err?.message || err}`);
      },
    );
  }

  _updateMode(force = false) {
    const select = this.shadowRoot.querySelector(".mode-select");
    if (!select) return;
    const t = this._t;
    const state = this._state("system_mode", "select");
    const options = state?.attributes?.options || [];
    const label = (option) => {
      // without a translation HA returns the raw option ("comfort"); then use our own text
      const formatted = state && this._hass.formatEntityState?.(state, option);
      return formatted && formatted !== option ? formatted : t.modes[option] || option;
    };
    const signature = options.join("|");
    if (select.dataset.options !== signature) {
      select.innerHTML = options.map((o) => `<option value="${cardEsc(o)}">${cardEsc(label(o))}</option>`).join("");
      select.dataset.options = signature;
    }
    if ((force || document.activeElement !== this) && state && select.value !== state.state) select.value = state.state;
    if (!state || state.state === "unavailable") select.disabled = true;
  }

  _clearBusy() {
    clearTimeout(this._busyTimer);
    this._busy = null;
    this._updateControls();
  }

  _showError(message) {
    const box = this.shadowRoot.querySelector(".err");
    if (!box) return;
    box.textContent = message;
    box.hidden = !message;
    clearTimeout(this._errorTimer);
    if (message) this._errorTimer = setTimeout(() => this._showError(""), 8000);
  }

  _updateControls() {
    const root = this.shadowRoot.querySelector("ha-card");
    if (!root || !root.querySelector("button[data-a]")) return;
    const t = this._t;
    const state = this._stageState();
    const hint = this.shadowRoot.querySelector(".hint");
    if (hint) {
      hint.textContent = this._splitArmed ? t.splitHint : "";
      hint.hidden = !this._splitArmed;
    }
    if (this._busy && this._controlSignature() !== this._busySignature) {
      clearTimeout(this._busyTimer);
      this._busy = null;
    }
    const fan = this._state("ventilation", "fan");
    const available = Boolean(fan) && fan.state !== "unavailable" && fan.state !== "unknown";
    const timerOn = this._state("timer", "binary_sensor")?.state === "on";
    const grid = root.querySelector(".stagegrid");
    grid?.classList.toggle("unlinked", !state.linked);
    for (const button of root.querySelectorAll("button[data-a]")) {
      const action = button.dataset.a;
      let active = false;
      let current = false;
      let blocked = "";
      if (action === "power") {
        active = state.on;
        button.classList.toggle("arm", Boolean(this._armed && state.on));
        button.querySelector(".arm-text").textContent = this._armed && state.on ? t.confirmOff : "";
        button.title = this._armed && state.on ? t.confirmOffTitle : state.on ? t.powerOff : t.powerOn;
      } else if (action === "timer") {
        active = timerOn;
        button.title = timerOn ? t.timerActive : t.timerTitle;
      } else if (action === "auto") active = state.auto;
      else if (action === "stage") {
        const side = button.dataset.side;
        const n = Number(button.dataset.n);
        const running = side === "in" ? state.supply : state.extract;
        const shown = (state.on || state.split) && state.valid && n === running;
        active = shown && !state.auto;
        current = shown && state.auto;
        if (!state.linked) {
          const target = this._segTarget(state, side, n);
          if (state.fireplace && target.extract > target.supply) blocked = t.fireplaceBlocked;
          const key = `${side}:${n}`;
          button.classList.toggle("arm", this._splitArmed === key);
          button.title =
            this._splitArmed === key
              ? t.splitHint
              : blocked || t.stageSide.replace("{side}", side === "in" ? t.supply : t.extract).replace("{n}", n);
        } else {
          button.classList.remove("arm");
          button.title = t.stageBoth.replace("{n}", n);
        }
      } else if (action === "fireplace") {
        const on = this._fireplaceOn();
        active = on;
        button.classList.toggle("arm", Boolean(this._fireArmed));
        button.querySelector("ha-icon").setAttribute("icon", on ? "mdi:fire" : "mdi:fire-off");
        button.querySelector(".fire-text").textContent = this._fireArmed ? t.fireplaceConfirm : t.fireplace;
        button.title = on ? t.fireplaceOn : t.fireplaceOff;
        button.classList.toggle("on", active);
        button.classList.toggle("busy", button === this._busy);
        button.setAttribute("aria-pressed", String(active));
        button.disabled = Boolean(this._busy);
        continue;
      } else if (action === "link") {
        active = state.linked;
        button.querySelector("ha-icon").setAttribute("icon", state.linked ? "mdi:link-variant" : "mdi:link-variant-off");
        button.querySelector(".link-text").textContent = state.linked ? t.linked : t.unlinked;
        button.title = state.split ? t.linkTitleUnlinked : state.linked ? t.linkTitleLinked : t.linkTitleUndo;
      }
      button.classList.toggle("on", active);
      button.classList.toggle("cur", current);
      button.classList.toggle("busy", button === this._busy);
      button.setAttribute("aria-pressed", String(active));
      button.disabled = !available || Boolean(this._busy) || Boolean(blocked);
    }
  }

  _update() {
    if (!this._built || !this._device) return;
    const t = this._t;
    const set = (key, value) => {
      const el = this.shadowRoot.querySelector(`[data-k="${key}"]`);
      if (el && el.textContent !== value) el.textContent = value;
    };
    const fan = this._state("ventilation", "fan");
    const frozen = this._state("stage_frozen", "binary_sensor")?.state === "on";
    const stageIn = this._value("fan_stage_supply", 0, false);
    const stageOut = this._value("fan_stage_extract", 0, false);
    set("in", `${t.stageShort} ${stageIn}`);
    set("out", `${t.stageShort} ${stageOut}`);
    set("eff", this._value("heat_recovery", 1));
    set("mode", this._state("operating_mode")?.state ?? "");
    set("rh-in", this._value("humidity_supply", 1));
    set("rh-out", this._value("humidity_extract", 1));

    const autoBox = this.shadowRoot.querySelector(".status");
    let label;
    let detail = "";
    const toAutomatic =
      this._entity("ventilation", "fan") && !this._config.show_controls ? ` → ${t.toAutomatic}` : "";
    if (this._stageState().split) {
      label = t.split;
      detail = toAutomatic;
    } else if (fan?.state === "off") label = t.off;
    else if (frozen || fan?.attributes?.preset_mode !== "auto") {
      label = t.manual;
      detail = toAutomatic;
    } else label = t.automatic;
    set("automode-label", label);
    set("automode", detail);
    const clickable = Boolean(detail);
    if (autoBox && autoBox.classList.contains("clickable") !== clickable) {
      autoBox.classList.toggle("clickable", clickable);
      // The fan's preset "auto" switches the control on if needed and releases the automatic.
      autoBox.onclick = clickable
        ? () =>
            this._hass.callService("fan", "set_preset_mode", {
              entity_id: this._entity("ventilation", "fan"),
              preset_mode: "auto",
            })
        : null;
      autoBox.setAttribute("role", clickable ? "button" : "group");
    }
    this._updateControls();
    this._updateMode();
    this._renderLegend();
  }

  async _loadSeries(force) {
    if (!this._config?.show_graph || !this._device || !this._hass) return;
    if (!force && this._series && Date.now() - this._seriesFetched < 300000) {
      this._renderChart();
      return;
    }
    const ids = {
      outdoor: this._entity("temperature_outdoor"),
      supply: this._entity("temperature_supply"),
      extract: this._entity("temperature_extract"),
    };
    const start = new Date(Date.now() - this._config.hours * 3600000);
    try {
      const result = await this._hass.callWS({
        type: "recorder/statistics_during_period",
        start_time: start.toISOString(),
        statistic_ids: Object.values(ids).filter(Boolean),
        period: "5minute",
        types: ["mean"],
      });
      this._series = Object.fromEntries(
        Object.entries(ids).map(([key, id]) => [
          key,
          (result[id] || [])
            .map((r) => ({ t: typeof r.start === "number" ? r.start : Date.parse(r.start), v: Number(r.mean) }))
            .filter((p) => Number.isFinite(p.v)),
        ]),
      );
    } catch (_err) {
      this._series = { outdoor: [], supply: [], extract: [] };
    }
    this._seriesFetched = Date.now();
    this._renderChart();
  }

  _renderLegend() {
    const legend = this.shadowRoot.querySelector(".legend");
    if (!legend) return;
    const t = this._t;
    const c = this._colors;
    const html = [
      ["outdoor", t.outdoor, "temperature_outdoor"],
      ["supply", t.supply, "temperature_supply"],
      ["extract", t.extract, "temperature_extract"],
    ]
      .map(
        ([key, label, entity]) =>
          `<span><i style="background:${c[key]}"></i>${cardEsc(label)} <b>${cardEsc(this._value(entity, 1))}</b></span>`,
      )
      .join("");
    if (legend.innerHTML !== html) legend.innerHTML = html;
  }

  _renderChart() {
    const box = this.shadowRoot.querySelector(".chart");
    if (!box) return;
    const t = this._t;
    const series = this._series || {};
    const all = ["outdoor", "supply", "extract"].flatMap((k) => series[k] || []);
    if (!all.length) {
      box.innerHTML = `<div class="muted small pad-s">${cardEsc(this._series ? t.noData : t.loading)}</div>`;
      return;
    }
    // Real pixel width, fixed height: text stays crisp and the chart does not
    // grow taller in wide columns. A ResizeObserver redraws on width changes.
    const width = Math.max(240, Math.round(box.clientWidth || 480));
    const height = 140;
    this._chartWidth = width;
    const pad = { left: 34, right: 8, top: 8, bottom: 20 };
    const end = Date.now();
    const begin = end - this._config.hours * 3600000;
    let min = Math.min(...all.map((p) => p.v));
    let max = Math.max(...all.map((p) => p.v));
    const step = max - min > 20 ? 10 : 5;
    min = Math.floor(min / step) * step;
    max = Math.ceil(max / step) * step;
    if (min === max) max = min + step;
    const sx = (time) => pad.left + ((time - begin) / (end - begin)) * (width - pad.left - pad.right);
    const sy = (v) => pad.top + ((max - v) / (max - min)) * (height - pad.top - pad.bottom);
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", `${t.outdoor}, ${t.supply}, ${t.extract} °C`);
    const add = (name, attrs, text) => {
      const el = document.createElementNS(SVG_NS, name);
      for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
      if (text !== undefined) el.textContent = text;
      svg.append(el);
      return el;
    };
    for (let v = min; v <= max; v += step) {
      add("line", { x1: pad.left, x2: width - pad.right, y1: sy(v), y2: sy(v), class: "grid" });
      add("text", { x: pad.left - 5, y: sy(v) + 3.5, "text-anchor": "end" }, `${v}°`);
    }
    const tickHours =
      this._config.hours <= 12 ? 3 : this._config.hours <= 24 ? (width < 360 ? 12 : 6) : width < 360 ? 24 : 12;
    const first = new Date(begin);
    first.setMinutes(0, 0, 0);
    first.setHours(Math.ceil(first.getHours() / tickHours) * tickHours);
    for (let time = first.getTime(); time <= end; time += tickHours * 3600000) {
      const d = new Date(time);
      add("text", { x: sx(time), y: height - 5, "text-anchor": "middle" }, `${String(d.getHours()).padStart(2, "0")}:00`);
    }
    const colors = this._colors;
    for (const key of ["outdoor", "extract", "supply"]) {
      const points = (series[key] || []).filter((p) => p.t >= begin);
      if (points.length < 2) continue;
      // Break the line at gaps longer than 15 minutes instead of bridging them.
      let d = "";
      points.forEach((p, i) => {
        const gap = i > 0 && p.t - points[i - 1].t > 900000;
        d += `${i === 0 || gap ? "M" : "L"}${sx(p.t).toFixed(1)},${sy(p.v).toFixed(1)}`;
      });
      add("path", { d, fill: "none", stroke: colors[key], "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" });
    }
    const cross = add("line", { x1: 0, x2: 0, y1: pad.top, y2: height - pad.bottom, class: "cross", visibility: "hidden" });
    box.innerHTML = "";
    box.append(svg);
    const tip = document.createElement("div");
    tip.className = "tip";
    tip.hidden = true;
    box.append(tip);
    const labels = { outdoor: t.outdoor, supply: t.supply, extract: t.extract };
    svg.addEventListener("mousemove", (event) => {
      const rect = svg.getBoundingClientRect();
      const x = ((event.clientX - rect.left) / rect.width) * width;
      const time = begin + ((x - pad.left) / (width - pad.left - pad.right)) * (end - begin);
      if (time < begin || time > end) {
        tip.hidden = true;
        cross.setAttribute("visibility", "hidden");
        return;
      }
      const rows = [];
      for (const key of ["outdoor", "supply", "extract"]) {
        const points = series[key] || [];
        let best = null;
        for (const p of points) if (!best || Math.abs(p.t - time) < Math.abs(best.t - time)) best = p;
        if (best && Math.abs(best.t - time) < 900000)
          rows.push(`<span><i style="background:${colors[key]}"></i>${cardEsc(labels[key])} ${this._num(best.v, 1)} °C</span>`);
      }
      if (!rows.length) {
        tip.hidden = true;
        return;
      }
      const when = new Date(time).toLocaleTimeString(this._locale, { hour: "2-digit", minute: "2-digit" });
      tip.innerHTML = `<b>${cardEsc(when)}</b>${rows.join("")}`;
      tip.hidden = false;
      const left = event.clientX - rect.left;
      tip.style.left = `${left > rect.width / 2 ? left - tip.offsetWidth - 12 : left + 12}px`;
      tip.style.top = "4px";
      cross.setAttribute("x1", x);
      cross.setAttribute("x2", x);
      cross.setAttribute("visibility", "visible");
    });
    svg.addEventListener("mouseleave", () => {
      tip.hidden = true;
      cross.setAttribute("visibility", "hidden");
    });
  }
}

class BayernluftCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      loadDevices(hass)
        .then((devices) => {
          this._devices = devices;
          this._render();
        })
        .catch(() => {});
    }
  }

  _render() {
    if (!this._config) return;
    const t = cardText(this._hass);
    const devices = this._devices || [];
    const hours = Number(this._config.hours ?? 24);
    this.innerHTML = `
      <style>
        .bl-editor { display: grid; gap: 12px; padding: 4px 0; }
        .bl-editor label { display: grid; gap: 4px; font-size: 14px; }
        .bl-editor label.check { display: flex; align-items: center; gap: 8px; }
        .bl-editor select { font: inherit; padding: 6px; border-radius: 6px; }
      </style>
      <div class="bl-editor">
        <label>${cardEsc(t.deviceLabel)}
          <select name="device">
            <option value="">${cardEsc(t.firstDevice)}</option>
            ${devices
              .map((d) => `<option value="${cardEsc(d.entry_id)}" ${d.entry_id === this._config.device ? "selected" : ""}>${cardEsc(d.name)}</option>`)
              .join("")}
          </select>
        </label>
        <label>${cardEsc(t.hoursLabel)}
          <select name="hours">${[6, 12, 24, 48]
            .map((h) => `<option value="${h}" ${h === hours ? "selected" : ""}>${h} h</option>`)
            .join("")}</select>
        </label>
        <label class="check"><input type="checkbox" name="show_graph" ${this._config.show_graph !== false ? "checked" : ""}>${cardEsc(t.graphLabel)}</label>
        <label class="check"><input type="checkbox" name="show_humidity" ${this._config.show_humidity !== false ? "checked" : ""}>${cardEsc(t.humidityLabel)}</label>
        <label class="check"><input type="checkbox" name="show_controls" ${this._config.show_controls !== false ? "checked" : ""}>${cardEsc(t.controlsLabel)}</label>
      </div>`;
    this.querySelectorAll("select, input").forEach((el) =>
      el.addEventListener("change", () => {
        const config = { ...this._config };
        if (el.name === "device") {
          if (el.value) config.device = el.value;
          else delete config.device;
        } else if (el.name === "hours") config.hours = Number(el.value);
        else config[el.name] = el.checked;
        this._config = config;
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
      }),
    );
  }
}

const CARD_STYLE = `
  ha-card { padding: 12px 14px 10px; }
  .pad { padding: 4px 0; }
  .pad-s { padding: 24px 0; text-align: center; }
  .muted { color: var(--secondary-text-color); }
  .small { font-size: 12px; }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
  .right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
  .status { font-size: 12px; padding: 2px 10px; border-radius: 10px; background: var(--secondary-background-color);
            color: var(--primary-text-color); white-space: nowrap; }
  .status.clickable { cursor: pointer; outline: 1px solid var(--primary-color); }
  .status .go { color: var(--primary-color); }
  .name { all: unset; cursor: pointer; font-size: 16px; font-weight: 500; color: var(--primary-text-color); }
  .name:focus-visible { outline: 2px solid var(--primary-color); border-radius: 4px; }
  .mode { font-size: 13px; color: var(--secondary-text-color); text-align: right; }
  .mode-select { font: inherit; font-size: 13px; color: var(--primary-text-color); background: var(--secondary-background-color);
                 border: 0; border-radius: 8px; padding: 5px 8px; cursor: pointer; max-width: 100%; }
  .mode-select:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .mode-select:disabled { opacity: 0.6; cursor: default; }
  .row { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; }
  .fig { display: flex; align-items: center; gap: 8px; min-width: 92px; }
  .fig ha-icon { color: var(--state-icon-color, var(--secondary-text-color)); --mdc-icon-size: 22px; }
  .lbl { font-size: 12px; color: var(--secondary-text-color); }
  .val { font-size: 18px; font-weight: 500; color: var(--primary-text-color); }
  .head .left { display: flex; align-items: center; gap: 8px; min-width: 0; }
  ha-card button { font: inherit; color: var(--primary-text-color); border: 0; cursor: pointer;
                   -webkit-tap-highlight-color: transparent; }
  ha-card button:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  ha-card button[data-a]:disabled { cursor: default; opacity: 0.4; }
  ha-card button.busy:disabled { opacity: 1; animation: bl-pulse 0.9s ease-in-out infinite; }
  @keyframes bl-pulse { 50% { opacity: 0.4; } }
  .ctl { height: 38px; min-width: 42px; padding: 0 10px; border-radius: 10px; display: inline-flex; align-items: center;
         justify-content: center; gap: 6px; background: var(--secondary-background-color); white-space: nowrap; font-size: 14px; }
  .ctl ha-icon { --mdc-icon-size: 20px; }
  .ctl.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .ctl.arm { background: var(--error-color, #db4437); color: #fff; }
  .stagegrid { display: grid; grid-template-columns: auto minmax(0, 1fr) 34px 66px; grid-template-rows: 36px 36px;
               gap: 8px 10px; align-items: center; margin-top: 2px; }
  .stagegrid.nolink { grid-template-columns: auto minmax(0, 1fr) 66px; }
  .stagegrid .lbl { font-size: 13px; }
  .stagegrid .short { display: none; }
  .l-in { grid-area: 1 / 1; } .b-in { grid-area: 1 / 2; } .l-out { grid-area: 2 / 1; } .b-out { grid-area: 2 / 2; }
  .bar { display: flex; height: 36px; border-radius: 9px; overflow: hidden; background: var(--secondary-background-color); }
  .seg { flex: 1 1 0; min-width: 20px; height: 100%; padding: 0; background: transparent; font-size: 14px;
         font-variant-numeric: tabular-nums; }
  .seg + .seg { box-shadow: inset 1px 0 0 var(--divider-color); }
  .seg:not(:disabled):hover { background: var(--divider-color); }
  .seg.on, .seg.on:not(:disabled):hover { background: var(--primary-color); color: var(--text-primary-color, #fff); box-shadow: none; }
  .seg.cur { box-shadow: inset 1px 0 0 var(--divider-color), inset 0 -3px 0 var(--primary-color); font-weight: 600; }
  .seg.arm, .seg.arm:hover { background: var(--warning-color, #ffa600); color: #fff; }
  .link { grid-area: 1 / 3 / 3 / 4; align-self: stretch; margin: 6px 0; padding: 0; background: transparent;
          border: 2px dashed var(--divider-color) !important; border-left: 0 !important; border-radius: 0 12px 12px 0;
          display: flex; align-items: center; justify-content: center; color: var(--secondary-text-color); }
  .link.on { border-style: solid !important; border-color: var(--primary-color) !important; color: var(--primary-color); }
  .link ha-icon { --mdc-icon-size: 20px; background: var(--card-background-color, var(--ha-card-background, #fff)); }
  .link .link-text { display: none; }
  .auto { grid-area: 1 / 4 / 3 / 5; height: 56px; border-radius: 12px; background: var(--secondary-background-color);
          font-size: 15px; font-weight: 600; }
  .stagegrid.nolink .auto { grid-area: 1 / 3 / 3 / 4; }
  .auto.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .info { display: flex; flex-wrap: wrap; gap: 4px 16px; margin-top: 8px; font-size: 13px; color: var(--secondary-text-color); }
  .info ha-icon { --mdc-icon-size: 16px; margin-right: 4px; vertical-align: -3px; color: var(--state-icon-color, var(--secondary-text-color)); }
  .info b { font-weight: 500; color: var(--primary-text-color); }
  .fire { display: inline-flex; align-items: center; gap: 4px; height: 30px; padding: 0 10px;
          border-radius: 8px; font-size: 13px; background: var(--secondary-background-color); color: var(--secondary-text-color); }
  .fire ha-icon { --mdc-icon-size: 16px; margin: 0; color: inherit; }
  .fire.on { background: color-mix(in srgb, #eb6834 18%, transparent); color: var(--primary-text-color); }
  .fire.on ha-icon { color: #eb6834; }
  .fire.arm { background: var(--warning-color, #ffa600); color: #fff; }
  .fire.arm ha-icon { color: #fff; }
  /* Narrow card: short labels, bracket and Auto as two buttons below the bars. */
  ha-card { container-type: inline-size; }
  @container (max-width: 400px) {
    .stagegrid, .stagegrid.nolink { grid-template-columns: auto minmax(0, 1fr) minmax(0, 1fr); grid-template-rows: 34px 34px 40px; }
    .stagegrid .long { display: none; }
    .stagegrid .short { display: inline; }
    .b-in { grid-area: 1 / 2 / 2 / 4; } .b-out { grid-area: 2 / 2 / 3 / 4; }
    .bar { height: 34px; }
    .link { grid-area: 3 / 1 / 4 / 3; margin: 0; height: 40px; border: 1px solid var(--divider-color) !important;
            border-radius: 10px; gap: 6px; }
    .link.on { border-style: solid !important; }
    .link .link-text { display: inline; font-size: 14px; }
    .auto, .stagegrid.nolink .auto { grid-area: 3 / 3 / 4 / 4; height: 40px; border-radius: 10px; }
    .stagegrid.nolink .auto { grid-area: 3 / 1 / 4 / 4; }
  }
  .hint { margin-top: 6px; font-size: 12px; color: var(--warning-color, #ffa600); }
  .hint[hidden] { display: none; }
  .err { margin-top: 4px; font-size: 12px; color: var(--error-color, #db4437); }
  .err[hidden] { display: none; }
  .humidity { margin-top: 6px; font-size: 13px; color: var(--primary-text-color); }
  .humidity b { font-weight: 500; }
  .graph { margin-top: 8px; }
  .chart { position: relative; }
  .chart svg { display: block; max-width: 100%; }
  .chart text { font-size: 10px; fill: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .chart line.grid { stroke: var(--divider-color); stroke-width: 1; }
  .chart line.cross { stroke: var(--secondary-text-color); stroke-width: 1; opacity: 0.6; }
  .tip { position: absolute; pointer-events: none; display: grid; gap: 2px; background: var(--card-background-color);
         color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 6px; padding: 6px 8px;
         font-size: 12px; white-space: nowrap; box-shadow: 0 2px 6px rgba(0,0,0,0.15); z-index: 2; }
  .tip[hidden] { display: none; }
  .tip i, .legend i { display: inline-block; width: 10px; height: 3px; border-radius: 2px; margin-right: 5px; vertical-align: 3px; }
  .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; color: var(--secondary-text-color); margin-top: 4px; }
  .legend b { color: var(--primary-text-color); font-weight: 500; }
`;

if (!customElements.get("bayernluft-card")) {
  customElements.define("bayernluft-card", BayernluftCard);
  customElements.define("bayernluft-card-editor", BayernluftCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "bayernluft-card",
    name: "Bayernluft",
    description: cardText(document.querySelector("home-assistant")?.hass).description,
    preview: true,
    documentationURL: "https://github.com/NobseVomBerg/ha-bayernluft",
  });
}
