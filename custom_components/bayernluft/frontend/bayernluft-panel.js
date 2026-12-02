/*
 * Bayernluft sidebar panel for Home Assistant.
 *
 * One ES module, no build step, no external libraries. Live values come from the
 * entity states, history from the recorder's WebSocket API, everything else from
 * the integration's own command "bayernluft/devices". Texts follow the language
 * of the user's profile (German or English).
 */

const TEXT = {
  de: {
    tabs: {
      overview: "Übersicht",
      history: "Verlauf",
      analysis: "Auswertung",
      device: "Gerät",
    },
    loading: "Lade …",
    noDevices: "Keine BAYERNLÜFTER eingerichtet.",
    loadError: "Daten konnten nicht geladen werden",
    outdoor: "Außenluft",
    supply: "Zuluft",
    extract: "Abluft",
    heatRecovery: "Wärmerückgewinnung",
    ventilation: "Lüftung",
    stage: "Stufe",
    off: "Aus",
    split: "Getrennt",
    automatic: "Automatik",
    fixed: "fixiert",
    removing: "entfeuchtet",
    adding: "befeuchtet",
    perDay: "pro Tag",
    noFlags: "Keine Besonderheiten",
    outside: "Außen",
    room: "Raum",
    exhaust: "Fortluft",
    supplyFan: "Zuluft-Lüfter",
    extractFan: "Abluft-Lüfter",
    heatRecoveryShort: "WRG",
    flags: {
      frost_protection: "Frostschutz aktiv",
      defrost: "Abtaubetrieb",
      timer: "Timer läuft",
      cross_ventilation: "Querlüftung",
      landlord_mode: "Vermietermodus",
      frost_risk: "Frostrisiko: Regelung aus",
      frost_takeover: "Frostschutz durch Home Assistant",
      room_too_cold: "Raum zu kalt",
    },
    connection: { websocket: "Live", polling: "Abfrage (HTTP)", offline: "Offline", connecting: "Verbinde" },
    timer: "Timer +1 h",
    timerConfirm:
      "Timer um eine Stunde verlängern? Er läuft mit der am Gerät eingestellten Timer-Stufe und endet nur durch Ablauf oder Ausschalten.",
    releaseAuto: "Automatik freigeben",
    today: "Heute",
    waterRemoved: "Wasser ausgelüftet",
    waterAdded: "Feuchte eingetragen",
    heatRecovered: "Wärme zurückgewonnen (Schätzung)",
    heatPower: "Leistung (Schätzung)",
    ranges: { "24h": "24 h", "7d": "7 Tage", "30d": "30 Tage", "1y": "1 Jahr" },
    temperatures: "Temperaturen",
    absHumidity: "Absolute Feuchte",
    fanStage: "Lüfterstufe",
    moistureTransport: "Feuchtetransport",
    avgEfficiency: "Ø Wärmerückgewinnung",
    avgOutdoor: "Ø Außenluft",
    scatterTitle: "Wärmerückgewinnung über Außenluft-Temperatur",
    scatterNote: "Je Punkt ein Stundenmittel (bei 1 Jahr: Tagesmittel).",
    profileTitle: "Feuchtetransport im Tagesverlauf",
    profileNote: "Mittel je Uhrzeit über den gewählten Zeitraum.",
    profileNeedsHours: "Der Tagesverlauf braucht Stundenwerte – wähle 7 oder 30 Tage.",
    waterPerDay: "Wasser je Tag",
    waterPerMonth: "Wasser je Monat",
    heatPerDay: "Wärme je Tag (Schätzung)",
    heatPerMonth: "Wärme je Monat (Schätzung)",
    noData: "Noch keine Daten im gewählten Zeitraum.",
    table: "Tabelle",
    hour: "Uhrzeit",
    time: "Zeit",
    value: "Wert",
    hoursTitle: "Laufzeit je Lüfterstufe",
    hoursTotal: "Gesamt",
    hoursNote: "Der Zähler läuft im Gerät seit dem Update auf die WSCR-Firmware.",
    hoursMissing: "Diese Firmware liefert keine Betriebsstunden.",
    hoursUnit: "h",
    deviceInfo: "Gerät",
    name: "Name",
    model: "Modell",
    firmware: "Firmware",
    firmwareLatest: "Neueste Firmware",
    hardware: "Hardware",
    webInterface: "Weboberfläche öffnen",
    webSettings: "Weitere Einstellungen (z. B. Betriebsart, Kindersicherung, Rauchgasthermostat) in der Weboberfläche.",
    haDevice: "Gerät in Home Assistant",
    humiditySensors: "Feuchtefühler",
    yes: "ja",
    no: "nein",
    connectionTitle: "Verbindung",
    frames: "Empfangene Datensätze",
    rotations: "Neuverbindungen",
    interval: "Messwerte an HA höchstens alle",
    seconds: "s",
    clockOffset: "Abweichung Geräteuhr",
    flowTitle: "Volumenstrom je Stufe (gelernt)",
    flowNote:
      "Zurückgerechnet aus dem Feuchtetransport des Geräts; gelernt wird nur bei mindestens 0,5 g/m³ Feuchteunterschied zwischen Zu- und Abluft.",
    flowNone: "Noch nichts gelernt.",
    samples: "Messungen",
    legendRemoving: "entfeuchtend",
    legendAdding: "befeuchtend",
    manualTitle: "Lüfter einzeln (manuell)",
    manualNote:
      "Wirkt nur bei ausgeschalteter Geräteregelung – dann ist auch der Frostschutz des Geräts aus. Die Warnung „Frostrisiko“ meldet sich bei Außenluft ≤ 2 °C.",
  },
  en: {
    tabs: {
      overview: "Overview",
      history: "History",
      analysis: "Analysis",
      device: "Device",
    },
    loading: "Loading …",
    noDevices: "No BAYERNLÜFTER set up.",
    loadError: "Could not load the data",
    outdoor: "Outdoor air",
    supply: "Supply air",
    extract: "Extract air",
    heatRecovery: "Heat recovery",
    ventilation: "Ventilation",
    stage: "Stage",
    off: "Off",
    split: "Separate",
    automatic: "Automatic",
    fixed: "fixed",
    removing: "drying",
    adding: "humidifying",
    perDay: "per day",
    noFlags: "Nothing special",
    outside: "Outside",
    room: "Room",
    exhaust: "Exhaust air",
    supplyFan: "Supply fan",
    extractFan: "Extract fan",
    heatRecoveryShort: "Recovery",
    flags: {
      frost_protection: "Frost protection active",
      defrost: "Defrosting",
      timer: "Timer running",
      cross_ventilation: "Cross ventilation",
      landlord_mode: "Landlord mode",
      frost_risk: "Frost risk: unit control off",
      frost_takeover: "Frost protection by Home Assistant",
      room_too_cold: "Room too cold",
    },
    connection: { websocket: "Live", polling: "Polling (HTTP)", offline: "Offline", connecting: "Connecting" },
    timer: "Timer +1 h",
    timerConfirm:
      "Extend the timer by one hour? It runs at the timer stage set on the unit and only ends when it expires or the unit is switched off.",
    releaseAuto: "Release automatic",
    today: "Today",
    waterRemoved: "Water removed",
    waterAdded: "Moisture brought in",
    heatRecovered: "Heat recovered (estimate)",
    heatPower: "Power (estimate)",
    ranges: { "24h": "24 h", "7d": "7 days", "30d": "30 days", "1y": "1 year" },
    temperatures: "Temperatures",
    absHumidity: "Absolute humidity",
    fanStage: "Fan stage",
    moistureTransport: "Moisture transport",
    avgEfficiency: "Avg. heat recovery",
    avgOutdoor: "Avg. outdoor air",
    scatterTitle: "Heat recovery over outdoor air temperature",
    scatterNote: "One dot per hourly mean (1 year: daily mean).",
    profileTitle: "Moisture transport over the day",
    profileNote: "Mean per time of day over the selected period.",
    profileNeedsHours: "The daily profile needs hourly values – choose 7 or 30 days.",
    waterPerDay: "Water per day",
    waterPerMonth: "Water per month",
    heatPerDay: "Heat per day (estimate)",
    heatPerMonth: "Heat per month (estimate)",
    noData: "No data in the selected period yet.",
    table: "Table",
    hour: "Time of day",
    time: "Time",
    value: "Value",
    hoursTitle: "Run time per fan stage",
    hoursTotal: "Total",
    hoursNote: "The unit counts since the update to the WSCR firmware.",
    hoursMissing: "This firmware does not report operating hours.",
    hoursUnit: "h",
    deviceInfo: "Device",
    name: "Name",
    model: "Model",
    firmware: "Firmware",
    firmwareLatest: "Newest firmware",
    hardware: "Hardware",
    webInterface: "Open web interface",
    webSettings: "More settings (e.g. operating mode, child lock, flue-gas thermostat) in the web interface.",
    haDevice: "Device in Home Assistant",
    humiditySensors: "Humidity sensors",
    yes: "yes",
    no: "no",
    connectionTitle: "Connection",
    frames: "Data sets received",
    rotations: "Reconnects",
    interval: "Measured values to HA at most every",
    seconds: "s",
    clockOffset: "Device clock offset",
    flowTitle: "Air flow per stage (learned)",
    flowNote:
      "Derived from the unit's moisture transport; only learned with at least 0.5 g/m³ humidity difference between supply and extract air.",
    flowNone: "Nothing learned yet.",
    samples: "samples",
    legendRemoving: "drying",
    legendAdding: "humidifying",
    manualTitle: "Fans individually (manual)",
    manualNote:
      "Only works while the unit control is off – then the unit's frost protection is off too. The “frost risk” warning reports outdoor air ≤ 2 °C.",
  },
};

const TABS = ["overview", "history", "analysis", "device"];
const FLAG_KEYS = ["room_too_cold", "frost_risk", "frost_protection", "frost_takeover", "defrost", "timer", "cross_ventilation", "landlord_mode"];
const WARN_FLAGS = ["room_too_cold", "frost_risk"];
// Reference palette (validated): series blue and orange, light / dark steps.
const COLORS = {
  light: { blue: "#2a78d6", orange: "#eb6834", red: "#e34948", green: "#1baf7a" },
  dark: { blue: "#3987e5", orange: "#d95926", red: "#e66767", green: "#199e70" },
};

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const svgNs = "http://www.w3.org/2000/svg";

class BayernluftPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._deviceIndex = 0;
    this._historyRange = "24h";
    this._analysisRange = "30d";
    this._devices = null;
    this._error = null;
    this._cards = [];
    this._liveTimer = null;
    this._buildToken = 0;
  }

  // --- properties set by Home Assistant -------------------------------------------

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    for (const card of this._cards) card.hass = hass;
    if (first) {
      this._loadDevices();
    } else {
      this._scheduleLive();
    }
  }

  get hass() {
    return this._hass;
  }

  set narrow(narrow) {
    this._narrow = narrow;
    const menu = this.shadowRoot.querySelector(".menu");
    if (menu) menu.hidden = !narrow;
  }

  set panel(_panel) {}

  set route(_route) {}

  connectedCallback() {
    this._refreshTimer = setInterval(() => this._loadDevices(), 60000);
  }

  disconnectedCallback() {
    clearInterval(this._refreshTimer);
    clearTimeout(this._liveTimer);
  }

  // --- helpers ---------------------------------------------------------------------------

  get _t() {
    const language = (this._hass?.locale?.language || this._hass?.language || "en").toLowerCase();
    return language.startsWith("de") ? TEXT.de : TEXT.en;
  }

  get _locale() {
    return this._hass?.locale?.language || this._hass?.language || "en";
  }

  get _colors() {
    return this._hass?.themes?.darkMode ? COLORS.dark : COLORS.light;
  }

  get _device() {
    return this._devices?.[this._deviceIndex] ?? this._devices?.[0];
  }

  // Entities are keyed "<domain>.<key>": unique-ID keys repeat across platforms.
  _entity(device, key, domain = "sensor") {
    const info = device?.entities?.[`${domain}.${key}`];
    return info && !info.disabled ? info.entity_id : null;
  }

  _state(device, key, domain = "sensor") {
    const id = this._entity(device, key, domain);
    return id ? this._hass.states[id] : undefined;
  }

  _num(value, digits = 1) {
    const number = Number(value);
    if (value === null || value === undefined || value === "" || Number.isNaN(number)) return "–";
    return number.toLocaleString(this._locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  _value(device, key, digits = 1) {
    const state = this._state(device, key);
    if (!state || state.state === "unavailable" || state.state === "unknown") return "–";
    const unit = state.attributes.unit_of_measurement;
    return `${this._num(state.state, digits)}${unit ? ` ${unit}` : ""}`;
  }

  _isOn(device, key, domain = "binary_sensor") {
    return this._state(device, key, domain)?.state === "on";
  }

  async _loadDevices() {
    if (!this._hass) return;
    try {
      const result = await this._hass.callWS({ type: "bayernluft/devices" });
      const firstLoad = this._devices === null;
      this._devices = result.devices || [];
      this._error = null;
      if (this._deviceIndex >= this._devices.length) this._deviceIndex = 0;
      if (firstLoad) this._build();
      else if (this._tab === "device") this._build();
      else this._updateLive();
    } catch (err) {
      this._error = err?.message || String(err);
      this._build();
    }
  }

  _scheduleLive() {
    if (this._liveTimer) return;
    this._liveTimer = setTimeout(() => {
      this._liveTimer = null;
      this._updateLive();
    }, 1000);
  }

  async _cardEl(config) {
    if (!window.loadCardHelpers) {
      const placeholder = document.createElement("div");
      placeholder.className = "card muted";
      placeholder.textContent = config.title || config.entity || config.type;
      return placeholder;
    }
    const helpers = await window.loadCardHelpers();
    const card = helpers.createCardElement(config);
    card.hass = this._hass;
    this._cards.push(card);
    return card;
  }

  async _statistics(ids, start, period, types) {
    const ids_ = ids.filter(Boolean);
    if (!ids_.length) return {};
    return this._hass.callWS({
      type: "recorder/statistics_during_period",
      start_time: start.toISOString(),
      statistic_ids: ids_,
      period,
      types,
    });
  }

  _time(value) {
    return typeof value === "number" ? new Date(value) : new Date(value);
  }

  // --- layout -----------------------------------------------------------------------------

  _build() {
    const t = this._t;
    this._cards = [];
    this._buildToken += 1;
    const devices = this._devices || [];
    const deviceSelect =
      devices.length > 1
        ? `<select class="device" aria-label="${esc(t.deviceInfo)}">${devices
            .map((d, i) => `<option value="${i}" ${i === this._deviceIndex ? "selected" : ""}>${esc(d.name)}</option>`)
            .join("")}</select>`
        : "";
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="toolbar">
        <button class="menu" aria-label="Menu" ${this._narrow ? "" : "hidden"}><ha-icon icon="mdi:menu"></ha-icon></button>
        <div class="title">Bayernluft</div>
        ${deviceSelect}
      </div>
      <nav class="tabs" role="tablist">
        ${TABS.map(
          (tab) =>
            `<button role="tab" data-tab="${tab}" aria-selected="${tab === this._tab}" class="${
              tab === this._tab ? "active" : ""
            }">${esc(t.tabs[tab])}</button>`,
        ).join("")}
      </nav>
      <main class="content"></main>`;

    this.shadowRoot.querySelector(".menu").addEventListener("click", () =>
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })),
    );
    this.shadowRoot.querySelectorAll(".tabs button").forEach((button) =>
      button.addEventListener("click", () => {
        this._tab = button.dataset.tab;
        this._build();
      }),
    );
    const select = this.shadowRoot.querySelector("select.device");
    if (select)
      select.addEventListener("change", () => {
        this._deviceIndex = Number(select.value);
        this._build();
      });

    const main = this.shadowRoot.querySelector(".content");
    if (this._error) {
      main.innerHTML = `<div class="card"><p>${esc(t.loadError)}: ${esc(this._error)}</p></div>`;
      return;
    }
    if (this._devices === null) {
      main.innerHTML = `<p class="muted">${esc(t.loading)}</p>`;
      return;
    }
    if (!devices.length) {
      main.innerHTML = `<div class="card"><p>${esc(t.noDevices)}</p></div>`;
      return;
    }
    const builders = {
      overview: () => this._buildOverview(main),
      history: () => this._buildHistory(main),
      analysis: () => this._buildAnalysis(main),
      device: () => this._buildDevice(main),
    };
    builders[this._tab]();
    this._updateLive();
  }

  _rangePills(current, ranges, onChange) {
    const t = this._t;
    const wrap = document.createElement("div");
    wrap.className = "pills";
    wrap.setAttribute("role", "group");
    for (const range of ranges) {
      const button = document.createElement("button");
      button.textContent = t.ranges[range];
      button.className = range === current ? "active" : "";
      button.setAttribute("aria-pressed", String(range === current));
      button.addEventListener("click", () => onChange(range));
      wrap.append(button);
    }
    return wrap;
  }

  // --- live values (overview) ----------------------------------------------------------

  _updateLive() {
    if (!this._hass || !this._devices) return;
    const t = this._t;
    for (const el of this.shadowRoot.querySelectorAll("[data-live]")) {
      const device = this._devices[Number(el.dataset.device)];
      if (!device) continue;
      const kind = el.dataset.live;
      if (kind === "value") {
        el.textContent = this._value(device, el.dataset.key, Number(el.dataset.digits ?? 1));
      } else if (kind === "transport") {
        const state = this._state(device, "humidity_transport");
        const value = Number(state?.state);
        if (!state || Number.isNaN(value)) el.textContent = "–";
        else
          el.textContent = `${value <= 0 ? t.removing : t.adding} ${this._num(Math.abs(value), 0)} g ${t.perDay}`;
      } else if (kind === "flow") {
        this._updateFlow(el, device);
      } else if (kind === "transport-value" || kind === "transport-word") {
        const value = Number(this._state(device, "humidity_transport")?.state);
        if (!Number.isFinite(value)) el.textContent = "–";
        else if (kind === "transport-value") el.textContent = `${this._num(Math.abs(value), 0)} g ${t.perDay}`;
        else el.textContent = value <= 0 ? t.removing : t.adding;
      } else if (kind === "flags") {
        const active = FLAG_KEYS.filter((key) => this._isOn(device, key));
        el.innerHTML = active.length
          ? active
              .map(
                (key) =>
                  `<span class="chip ${WARN_FLAGS.includes(key) ? "warn" : ""}">${
                    key === "frost_risk"
                      ? '<ha-icon icon="mdi:snowflake-alert"></ha-icon>'
                      : key === "room_too_cold"
                        ? '<ha-icon icon="mdi:home-thermometer-outline"></ha-icon>'
                        : ""
                  }${esc(t.flags[key])}</span>`,
              )
              .join("")
          : `<span class="muted">${esc(t.noFlags)}</span>`;
      } else if (kind === "connection") {
        const state = this._state(device, "connection")?.state || device.connection;
        el.textContent = t.connection[state] || state || "–";
        el.className = `chip conn ${state || ""}`;
      }
    }
  }

  // Symbolic unit: outdoor air (left top) crosses the room air (right top) in the
  // heat exchanger and leaves as supply air (right bottom); the room air leaves as
  // exhaust air (left bottom). Values sit at the four ends, the fans turn with
  // their stage, the flow marks move with it.
  _flowHtml(device, index) {
    const t = this._t;
    const c = this._colors;
    const exhaust = this._hass?.themes?.darkMode ? "#a97c63" : "#b98a70";
    const hum = device.capabilities?.humidity;
    const live = (key, digits = 1) =>
      `<span data-live="value" data-device="${index}" data-key="${key}" data-digits="${digits}">–</span>`;
    const humLine = (side) =>
      hum ? `<div class="sub">${live(`humidity_${side}`)} · ${live(`absolute_humidity_${side}`)}</div>` : "";
    const end = (cls, color, caption, body) =>
      `<div class="end ${cls}" style="--c:${color}"><div class="cap">${esc(caption)}</div>${body}</div>`;
    const pathIn = "M0,50 H70 C110,50 115,100 150,100 C185,100 190,150 230,150 H300";
    const pathOut = "M300,50 H230 C190,50 185,100 150,100 C115,100 110,150 70,150 H0";
    const blade = "M0,-11 C5,-10 5,-3 0,0 C-5,-3 -5,-10 0,-11 Z";
    const fan = (x, y, side) => `
      <g class="fan fan-${side}" transform="translate(${x} ${y})"><title></title>
        <circle class="hub" r="15"></circle>
        <g class="blades"><circle r="12" fill="none"></circle>
          <path d="${blade}"></path><path d="${blade}" transform="rotate(120)"></path><path d="${blade}" transform="rotate(240)"></path>
        </g>
      </g>`;
    const id = `bl-${index}`;
    return `
      <div class="flow" data-live="flow" data-device="${index}">
        <div class="side-cap out">${esc(t.outside)}</div>
        <div class="side-cap room">${esc(t.room)}</div>
        ${end("a", c.blue, t.outdoor, `<div class="val">${live("temperature_outdoor")}</div>`)}
        ${end("b", c.orange, t.extract, `<div class="val">${live("temperature_extract")}</div>${humLine("extract")}`)}
        <div class="unit">
          <svg viewBox="0 0 300 200" aria-hidden="true" focusable="false">
            <defs>
              <linearGradient id="${id}-in" x1="0" x2="1"><stop offset="0" stop-color="${c.blue}"></stop><stop offset="1" stop-color="${c.green}"></stop></linearGradient>
              <linearGradient id="${id}-out" x1="0" x2="1"><stop offset="0" stop-color="${exhaust}"></stop><stop offset="1" stop-color="${c.orange}"></stop></linearGradient>
            </defs>
            <rect class="body" x="22" y="8" width="256" height="184" rx="22"></rect>
            <path class="stream" d="${pathOut}" stroke="url(#${id}-out)"></path>
            <path class="stream" d="${pathIn}" stroke="url(#${id}-in)"></path>
            <path class="dash dash-out" d="${pathOut}"></path>
            <path class="dash dash-in" d="${pathIn}"></path>
            <rect class="hx" x="114" y="64" width="72" height="72" rx="12" transform="rotate(45 150 100)"></rect>
            ${fan(258, 150, "in")}
            ${fan(258, 50, "out")}
          </svg>
          <div class="wrg"><div class="cap">${esc(t.heatRecoveryShort)}</div><div class="val">${live("heat_recovery")}</div></div>
        </div>
        ${end(
          "c",
          exhaust,
          t.exhaust,
          hum
            ? `<div class="val" data-live="transport-value" data-device="${index}">–</div><div class="sub" data-live="transport-word" data-device="${index}"></div>`
            : "",
        )}
        ${end("d", c.green, t.supply, `<div class="val">${live("temperature_supply")}</div>${humLine("supply")}`)}
      </div>
      <div class="flags" data-live="flags" data-device="${index}"></div>`;
  }

  _updateFlow(el, device) {
    const t = this._t;
    for (const [side, key, label] of [
      ["in", "fan_stage_supply", t.supplyFan],
      ["out", "fan_stage_extract", t.extractFan],
    ]) {
      const value = Number(this._state(device, key)?.state);
      const stage = Number.isFinite(value) ? value : 0;
      const flow = stage > 0 ? `${(8 / stage).toFixed(2)}s` : "0s";
      const spin = stage > 0 ? `${(5 / stage).toFixed(2)}s` : "0s";
      if (el.style.getPropertyValue(`--flow-${side}`) !== flow) el.style.setProperty(`--flow-${side}`, flow);
      if (el.style.getPropertyValue(`--spin-${side}`) !== spin) el.style.setProperty(`--spin-${side}`, spin);
      el.classList.toggle(`stop-${side}`, stage <= 0);
      const title = el.querySelector(`.fan-${side} title`);
      const text = `${label}: ${t.stage} ${Number.isFinite(value) ? value : "–"}`;
      if (title && title.textContent !== text) title.textContent = text;
    }
  }

  async _buildOverview(main) {
    const t = this._t;
    const token = this._buildToken;
    for (const [index, device] of this._devices.entries()) {
      const section = document.createElement("section");
      section.className = "device-block";
      const hum = device.capabilities?.humidity;
      section.innerHTML = `
        <h2>${esc(device.name)} <span data-live="connection" data-device="${index}" class="chip conn"></span></h2>
        <div class="card flow-card">${this._flowHtml(device, index)}</div>
        <div class="grid controls"></div>
        ${hum ? `<div class="grid today"></div>` : ""}`;
      main.append(section);

      const controls = section.querySelector(".controls");
      const fanId = this._entity(device, "ventilation", "fan");
      if (fanId && customElements.get("bayernluft-card")) {
        // The dashboard card brings all controls: on/off, automatic, stage, timer,
        // supply/extract apart, with the same guards and confirmations.
        const card = document.createElement("bayernluft-card");
        card.setConfig({
          device: device.entry_id,
          show_graph: false,
          show_humidity: false,
          show_name: false,
          show_heat_recovery: false,
        });
        card.hass = this._hass;
        this._cards.push(card);
        const wrap = document.createElement("div");
        wrap.className = "wide";
        wrap.append(card);
        controls.append(wrap);
      } else if (fanId && window.loadCardHelpers) {
        const card = await this._cardEl({
          type: "tile",
          entity: fanId,
          name: t.ventilation,
          features: [{ type: "fan-speed" }, { type: "fan-preset-modes", style: "icons" }],
          features_position: "bottom",
        });
        if (token !== this._buildToken) return;
        const wrap = document.createElement("div");
        wrap.className = "wide";
        wrap.append(card);
        controls.append(wrap);
      }
      const buttons = document.createElement("div");
      buttons.className = "card buttons";
      for (const [key, label, confirmText] of customElements.get("bayernluft-card") ? [] : [
        ["timer", t.timer, t.timerConfirm],
        ["release_automatic", t.releaseAuto, null],
      ]) {
        const id = this._entity(device, key, "button");
        if (!id) continue;
        const button = document.createElement("button");
        button.className = "action";
        button.textContent = label;
        button.addEventListener("click", () => {
          if (confirmText && !window.confirm(confirmText)) return;
          this._hass.callService("button", "press", { entity_id: id });
        });
        buttons.append(button);
      }
      if (buttons.childElementCount) controls.append(buttons);

      const manualKeys = ["supply_stage_manual", "extract_stage_manual", "antifreeze_output_manual"];
      const manualIds = manualKeys.map((key) => this._entity(device, key, "number")).filter(Boolean);
      if (manualIds.length && window.loadCardHelpers) {
        const manual = document.createElement("div");
        manual.className = "card wide";
        manual.innerHTML = `<h3>${esc(t.manualTitle)}</h3><p class="muted small">${esc(t.manualNote)}</p><div class="grid manual"></div>`;
        controls.append(manual);
        for (const id of manualIds) {
          const card = await this._cardEl({ type: "tile", entity: id, features: [{ type: "numeric-input", style: "buttons" }] });
          if (token !== this._buildToken) return;
          manual.querySelector(".manual").append(card);
        }
      }

      if (hum) this._fillToday(section.querySelector(".today"), device, token);
    }
    this._updateLive();
  }

  async _fillToday(container, device, token) {
    const t = this._t;
    const start = new Date();
    start.setHours(0, 0, 0, 0);
    const ids = {
      removed: this._entity(device, "water_removed"),
      added: this._entity(device, "water_added"),
      heat: this._entity(device, "heat_recovered"),
    };
    let stats = {};
    try {
      stats = await this._statistics(Object.values(ids), start, "day", ["change"]);
    } catch (_err) {
      stats = {};
    }
    if (token !== this._buildToken) return;
    const sum = (id) => (stats[id] || []).reduce((acc, row) => acc + (Number(row.change) || 0), 0);
    const tile = (label, value, unit, digits) =>
      `<div class="card stat"><div class="label">${esc(t.today)} · ${esc(label)}</div><div class="stat-value">${this._num(
        value,
        digits,
      )} ${unit}</div></div>`;
    container.innerHTML =
      (ids.removed ? tile(t.waterRemoved, sum(ids.removed), "L", 2) : "") +
      (ids.added ? tile(t.waterAdded, sum(ids.added), "L", 2) : "") +
      (ids.heat ? tile(t.heatRecovered, sum(ids.heat), "kWh", 2) : "") +
      `<div class="card stat"><div class="label">${esc(t.heatPower)}</div><div class="stat-value"><span data-live="value" data-device="${this._devices.indexOf(
        device,
      )}" data-key="heat_recovery_power" data-digits="0">–</span></div></div>`;
    this._updateLive();
  }

  // --- history ---------------------------------------------------------------------------

  async _buildHistory(main) {
    const t = this._t;
    const token = this._buildToken;
    const device = this._device;
    main.append(
      this._rangePills(this._historyRange, ["24h", "7d", "30d", "1y"], (range) => {
        this._historyRange = range;
        this._build();
      }),
    );
    const grid = document.createElement("div");
    grid.className = "grid charts";
    main.append(grid);
    const e = (key) => this._entity(device, key);
    const groups = [
      [t.temperatures, [["temperature_outdoor", t.outdoor], ["temperature_supply", t.supply], ["temperature_extract", t.extract]]],
      [t.heatRecovery, [["heat_recovery", t.heatRecovery]]],
      [t.absHumidity, [["absolute_humidity_supply", t.supply], ["absolute_humidity_extract", t.extract]]],
      [t.fanStage, [["fan_stage", t.fanStage]]],
      [t.moistureTransport, [["humidity_transport", t.moistureTransport]]],
    ];
    const range = this._historyRange;
    for (const [title, series] of groups) {
      const entities = series.filter(([key]) => e(key)).map(([key, name]) => ({ entity: e(key), name }));
      if (!entities.length) continue;
      const config =
        range === "24h"
          ? { type: "history-graph", title, hours_to_show: 24, entities }
          : {
              type: "statistics-graph",
              title,
              entities,
              days_to_show: { "7d": 7, "30d": 30, "1y": 365 }[range],
              period: { "7d": "hour", "30d": "day", "1y": "week" }[range],
              stat_types: ["mean"],
              chart_type: "line",
            };
      const card = await this._cardEl(config);
      if (token !== this._buildToken) return;
      grid.append(card);
    }
  }

  // --- analysis --------------------------------------------------------------------------

  async _buildAnalysis(main) {
    const t = this._t;
    const token = this._buildToken;
    const device = this._device;
    const range = this._analysisRange;
    main.append(
      this._rangePills(range, ["7d", "30d", "1y"], (value) => {
        this._analysisRange = value;
        this._build();
      }),
    );
    const days = { "7d": 7, "30d": 30, "1y": 365 }[range];
    const period = range === "1y" ? "day" : "hour";
    const start = new Date(Date.now() - days * 86400000);
    const ids = {
      eff: this._entity(device, "heat_recovery"),
      outdoor: this._entity(device, "temperature_outdoor"),
      stage: this._entity(device, "fan_stage"),
      transport: this._entity(device, "humidity_transport"),
      removed: this._entity(device, "water_removed"),
      added: this._entity(device, "water_added"),
      heat: this._entity(device, "heat_recovered"),
    };
    const stats = document.createElement("div");
    stats.className = "grid stats";
    main.append(stats);
    stats.innerHTML = `<p class="muted">${esc(t.loading)}</p>`;

    let means = {};
    let changes = {};
    try {
      [means, changes] = await Promise.all([
        this._statistics([ids.eff, ids.outdoor, ids.stage, ids.transport], start, period, ["mean"]),
        this._statistics([ids.removed, ids.added, ids.heat], start, range === "1y" ? "month" : "day", ["change"]),
      ]);
    } catch (err) {
      stats.innerHTML = `<p class="muted">${esc(t.loadError)}: ${esc(err?.message || err)}</p>`;
      return;
    }
    if (token !== this._buildToken) return;

    const rows = (id) => (id ? means[id] || [] : []);
    const avg = (id) => {
      const values = rows(id).map((r) => Number(r.mean)).filter((v) => Number.isFinite(v));
      return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
    };
    const total = (id) => (id ? (changes[id] || []).reduce((acc, r) => acc + (Number(r.change) || 0), 0) : null);
    const tile = (label, value, unit, digits) =>
      value === null
        ? ""
        : `<div class="card stat"><div class="label">${esc(label)}</div><div class="stat-value">${this._num(
            value,
            digits,
          )} ${unit}</div></div>`;
    stats.innerHTML =
      tile(t.avgEfficiency, avg(ids.eff), "%", 1) +
      tile(t.avgOutdoor, avg(ids.outdoor), "°C", 1) +
      tile(t.waterRemoved, total(ids.removed), "L", 2) +
      tile(t.waterAdded, total(ids.added), "L", 2) +
      tile(t.heatRecovered, total(ids.heat), "kWh", 2);

    const charts = document.createElement("div");
    charts.className = "grid charts";
    main.append(charts);

    // Scatter: heat recovery over outdoor temperature
    if (ids.eff && ids.outdoor) {
      const byTime = new Map(rows(ids.outdoor).map((r) => [Number(this._time(r.start)), Number(r.mean)]));
      const stageByTime = new Map(rows(ids.stage).map((r) => [Number(this._time(r.start)), Number(r.mean)]));
      const points = rows(ids.eff)
        .map((r) => {
          const time = Number(this._time(r.start));
          return { time, x: byTime.get(time), y: Number(r.mean), stage: stageByTime.get(time) };
        })
        .filter((p) => Number.isFinite(p.x) && Number.isFinite(p.y));
      charts.append(this._scatterCard(t.scatterTitle, t.scatterNote, points, "°C", "%"));
    }

    // Profile: moisture transport by time of day
    if (ids.transport) {
      if (period !== "hour") {
        charts.append(this._noteCard(t.profileTitle, t.profileNeedsHours));
      } else {
        const sums = Array.from({ length: 24 }, () => ({ sum: 0, n: 0 }));
        for (const r of rows(ids.transport)) {
          const value = Number(r.mean);
          if (!Number.isFinite(value)) continue;
          const hour = this._time(r.start).getHours();
          sums[hour].sum += value;
          sums[hour].n += 1;
        }
        const values = sums.map((s, hour) => ({ label: `${hour}`, value: s.n ? s.sum / s.n : null }));
        charts.append(this._profileCard(t.profileTitle, t.profileNote, values));
      }
    }

    // Native bar charts for water and heat (one unit per chart)
    const periodLabel = range === "1y";
    const barSets = [
      [periodLabel ? t.waterPerMonth : t.waterPerDay, [[ids.removed, t.waterRemoved], [ids.added, t.waterAdded]]],
      [periodLabel ? t.heatPerMonth : t.heatPerDay, [[ids.heat, t.heatRecovered]]],
    ];
    for (const [title, series] of barSets) {
      const entities = series.filter(([id]) => id).map(([entity, name]) => ({ entity, name }));
      if (!entities.length) continue;
      const card = await this._cardEl({
        type: "statistics-graph",
        title,
        entities,
        days_to_show: days,
        period: range === "1y" ? "month" : "day",
        stat_types: ["change"],
        chart_type: "bar",
      });
      if (token !== this._buildToken) return;
      charts.append(card);
    }
  }

  _noteCard(title, text) {
    const card = document.createElement("div");
    card.className = "card chart";
    card.innerHTML = `<h3>${esc(title)}</h3><p class="muted">${esc(text)}</p>`;
    return card;
  }

  _scatterCard(title, note, points, xUnit, yUnit) {
    const t = this._t;
    const card = document.createElement("div");
    card.className = "card chart";
    card.innerHTML = `<h3>${esc(title)}</h3><p class="muted small">${esc(note)}</p>`;
    if (!points.length) {
      card.insertAdjacentHTML("beforeend", `<p class="muted">${esc(t.noData)}</p>`);
      return card;
    }
    const width = 560;
    const height = 280;
    const pad = { left: 50, right: 22, top: 10, bottom: 32 };
    const xs = points.map((p) => p.x);
    let xMin = Math.floor(Math.min(...xs) / 5) * 5;
    let xMax = Math.ceil(Math.max(...xs) / 5) * 5;
    if (xMin === xMax) xMax = xMin + 5;
    const yMin = 0;
    const yMax = 100;
    const sx = (x) => pad.left + ((x - xMin) / (xMax - xMin)) * (width - pad.left - pad.right);
    const sy = (y) => height - pad.bottom - ((y - yMin) / (yMax - yMin)) * (height - pad.top - pad.bottom);
    const svg = this._svg(width, height, title);
    for (let y = 0; y <= 100; y += 25) {
      this._line(svg, pad.left, sy(y), width - pad.right, sy(y), "grid");
      this._text(svg, pad.left - 6, sy(y) + 4, `${y} ${yUnit}`, "end");
    }
    for (let x = xMin; x <= xMax; x += 5) {
      this._text(svg, sx(x), height - pad.bottom + 18, `${x} ${xUnit}`, "middle");
    }
    const color = this._colors.blue;
    const circles = [];
    for (const p of points) {
      const c = document.createElementNS(svgNs, "circle");
      c.setAttribute("cx", sx(p.x));
      c.setAttribute("cy", sy(Math.max(yMin, Math.min(yMax, p.y))));
      c.setAttribute("r", "4");
      c.setAttribute("fill", color);
      c.setAttribute("fill-opacity", "0.55");
      c.setAttribute("class", "dot");
      svg.append(c);
      circles.push([c, p]);
    }
    const wrap = this._chartWrap(svg);
    const tip = wrap.querySelector(".tip");
    svg.addEventListener("mousemove", (event) => {
      const box = svg.getBoundingClientRect();
      const mx = ((event.clientX - box.left) / box.width) * width;
      const my = ((event.clientY - box.top) / box.height) * height;
      let best = null;
      let bestDist = 14 * 14;
      for (const [c, p] of circles) {
        const dx = Number(c.getAttribute("cx")) - mx;
        const dy = Number(c.getAttribute("cy")) - my;
        const d = dx * dx + dy * dy;
        if (d < bestDist) {
          bestDist = d;
          best = p;
        }
      }
      if (!best) {
        tip.hidden = true;
        return;
      }
      const when = new Date(best.time).toLocaleString(this._locale, { dateStyle: "short", timeStyle: "short" });
      tip.innerHTML = `${esc(when)}<br>${this._num(best.x, 1)} ${xUnit} → ${this._num(best.y, 1)} ${yUnit}${
        Number.isFinite(best.stage) ? `<br>${esc(t.stage)} ${this._num(best.stage, 1)}` : ""
      }`;
      tip.hidden = false;
      tip.style.left = `${event.clientX - box.left + 12}px`;
      tip.style.top = `${event.clientY - box.top + 12}px`;
    });
    svg.addEventListener("mouseleave", () => (tip.hidden = true));
    card.append(wrap);
    return card;
  }

  _profileCard(title, note, values) {
    const t = this._t;
    const card = document.createElement("div");
    card.className = "card chart";
    card.innerHTML = `<h3>${esc(title)}</h3><p class="muted small">${esc(note)}</p>`;
    const present = values.filter((v) => v.value !== null);
    if (!present.length) {
      card.insertAdjacentHTML("beforeend", `<p class="muted">${esc(t.noData)}</p>`);
      return card;
    }
    const width = 560;
    const height = 240;
    const pad = { left: 48, right: 8, top: 10, bottom: 28 };
    // Scale over the range actually used; zero always included.
    const maxPos = Math.max(0, ...present.map((v) => v.value));
    const minNeg = Math.min(0, ...present.map((v) => v.value));
    const step = this._niceStep(Math.max(10, maxPos - minNeg));
    let top = Math.ceil(maxPos / step) * step;
    const bottom = Math.floor(minNeg / step) * step;
    if (top === bottom) top = bottom + step;
    const sy = (v) => pad.top + ((top - v) / (top - bottom)) * (height - pad.top - pad.bottom);
    const band = (width - pad.left - pad.right) / 24;
    const barWidth = Math.min(16, band - 4);
    const svg = this._svg(width, height, title);
    for (let v = bottom; v <= top + step / 1000; v += step) {
      this._line(svg, pad.left, sy(v), width - pad.right, sy(v), v === 0 ? "axis" : "grid");
      this._text(svg, pad.left - 6, sy(v) + 4, this._num(v, 0), "end");
    }
    const { blue, orange } = this._colors;
    const hits = [];
    values.forEach((v, hour) => {
      const x = pad.left + hour * band + (band - barWidth) / 2;
      if (hour % 3 === 0) this._text(svg, x + barWidth / 2, height - pad.bottom + 16, `${hour}`, "middle");
      if (v.value === null) return;
      const y0 = sy(0);
      const y1 = sy(v.value);
      const path = document.createElementNS(svgNs, "path");
      path.setAttribute("d", this._barPath(x, Math.min(y0, y1), barWidth, Math.abs(y1 - y0), v.value >= 0));
      path.setAttribute("fill", v.value <= 0 ? blue : orange);
      svg.append(path);
      const hit = document.createElementNS(svgNs, "rect");
      hit.setAttribute("x", pad.left + hour * band);
      hit.setAttribute("y", pad.top);
      hit.setAttribute("width", band);
      hit.setAttribute("height", height - pad.top - pad.bottom);
      hit.setAttribute("fill", "transparent");
      svg.append(hit);
      hits.push([hit, hour, v.value]);
    });
    const wrap = this._chartWrap(svg);
    const tip = wrap.querySelector(".tip");
    for (const [hit, hour, value] of hits) {
      hit.addEventListener("mousemove", (event) => {
        const box = svg.getBoundingClientRect();
        tip.innerHTML = `${hour}:00–${hour + 1}:00<br>${this._num(value, 0)} g/24h (${
          value <= 0 ? esc(t.legendRemoving) : esc(t.legendAdding)
        })`;
        tip.hidden = false;
        tip.style.left = `${event.clientX - box.left + 12}px`;
        tip.style.top = `${event.clientY - box.top + 12}px`;
      });
      hit.addEventListener("mouseleave", () => (tip.hidden = true));
    }
    card.append(wrap);
    card.insertAdjacentHTML(
      "beforeend",
      `<div class="legend"><span><i style="background:${blue}"></i>${esc(t.legendRemoving)}</span><span><i style="background:${orange}"></i>${esc(
        t.legendAdding,
      )}</span><span class="muted">g/24h</span></div>
      <details><summary>${esc(t.table)}</summary><table><tr><th>${esc(t.hour)}</th><th>${esc(t.value)} (g/24h)</th></tr>${values
        .map((v, hour) => `<tr><td>${hour}:00</td><td>${v.value === null ? "–" : this._num(v.value, 0)}</td></tr>`)
        .join("")}</table></details>`,
    );
    return card;
  }

  // --- device ----------------------------------------------------------------------------

  _buildDevice(main) {
    const t = this._t;
    const device = this._device;
    const index = this._devices.indexOf(device);
    const row = (label, value) => `<tr><th>${esc(label)}</th><td>${value}</td></tr>`;
    const flows = Object.entries(device.flows || {});
    const samples = device.flow_samples || {};
    main.insertAdjacentHTML(
      "beforeend",
      `<div class="grid">
        <div class="card">
          <h3>${esc(t.deviceInfo)}</h3>
          <table class="info">
            ${row(t.name, esc(device.name))}
            ${row(t.model, esc(device.model || "–"))}
            ${row(t.firmware, esc(device.firmware || "–"))}
            ${device.firmware_latest ? row(t.firmwareLatest, esc(device.firmware_latest)) : ""}
            ${row(t.hardware, esc(device.hardware || "–"))}
            ${row(t.humiditySensors, device.capabilities?.humidity ? esc(t.yes) : esc(t.no))}
            ${row(
              t.clockOffset,
              `<span data-live="value" data-device="${index}" data-key="clock_offset" data-digits="0">–</span>`,
            )}
          </table>
          <p class="links">
            <a href="${esc(device.configuration_url)}" target="_blank" rel="noreferrer">${esc(t.webInterface)}</a>
            ${device.device_id ? ` · <a href="/config/devices/device/${esc(device.device_id)}">${esc(t.haDevice)}</a>` : ""}
          </p>
          <p class="muted small">${esc(t.webSettings)}</p>
        </div>
        <div class="card">
          <h3>${esc(t.connectionTitle)}</h3>
          <table class="info">
            ${row(t.connectionTitle, `<span data-live="connection" data-device="${index}" class="chip conn"></span>`)}
            ${row(t.frames, this._num(device.feed?.frames, 0))}
            ${row(t.rotations, this._num(device.feed?.rotations, 0))}
            ${row(t.interval, `${this._num(device.measurement_interval, 0)} ${esc(t.seconds)}`)}
          </table>
        </div>
        <div class="card">
          <h3>${esc(t.flowTitle)}</h3>
          ${
            flows.length
              ? `<table class="info">${flows
                  .map(([stage, flow]) =>
                    row(`${t.stage} ${stage}`, `${this._num(flow, 1)} m³/h <span class="muted small">(${this._num(samples[stage], 0)} ${esc(t.samples)})</span>`),
                  )
                  .join("")}</table>`
              : `<p class="muted">${esc(t.flowNone)}</p>`
          }
          <p class="muted small">${esc(t.flowNote)}</p>
        </div>
        ${this._hoursCard(device)}
      </div>`,
    );
  }

  // Run time per stage: one compact list with a bar per stage (no extra chart or table).
  _hoursCard(device) {
    const t = this._t;
    const minutes = device.operating_minutes;
    if (!minutes) return `<div class="card"><h3>${esc(t.hoursTitle)}</h3><p class="muted">${esc(t.hoursMissing)}</p></div>`;
    const stages = Array.from({ length: 10 }, (_, i) => ({ stage: i + 1, hours: (minutes[String(i + 1)] || 0) / 60 }));
    const total = stages.reduce((sum, s) => sum + s.hours, 0);
    const max = Math.max(...stages.map((s) => s.hours)) || 1;
    const color = this._colors.blue;
    const rows = stages
      .map(
        (s) => `<tr>
          <th scope="row">${esc(t.stage)} ${s.stage}</th>
          <td class="bar">${s.hours > 0 ? `<span style="width:${((s.hours / max) * 100).toFixed(1)}%;background:${color}"></span>` : ""}</td>
          <td class="num">${this._num(s.hours, 1)} ${esc(t.hoursUnit)}</td>
          <td class="num muted">${total ? this._num((s.hours / total) * 100, 0) : "0"} %</td>
        </tr>`,
      )
      .join("");
    return `<div class="card">
      <h3>${esc(t.hoursTitle)}</h3>
      <table class="hours">${rows}
        <tr class="sum"><th scope="row">${esc(t.hoursTotal)}</th><td></td><td class="num">${this._num(total, 1)} ${esc(t.hoursUnit)}</td><td></td></tr>
      </table>
      <p class="muted small">${esc(t.hoursNote)}</p>
    </div>`;
  }

  // --- SVG helpers ----------------------------------------------------------------------

  _svg(width, height, label) {
    const svg = document.createElementNS(svgNs, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
    return svg;
  }

  _chartWrap(svg) {
    const wrap = document.createElement("div");
    wrap.className = "chart-wrap";
    wrap.append(svg);
    const tip = document.createElement("div");
    tip.className = "tip";
    tip.hidden = true;
    wrap.append(tip);
    return wrap;
  }

  _line(svg, x1, y1, x2, y2, cls) {
    const line = document.createElementNS(svgNs, "line");
    line.setAttribute("x1", x1);
    line.setAttribute("y1", y1);
    line.setAttribute("x2", x2);
    line.setAttribute("y2", y2);
    line.setAttribute("class", cls);
    svg.append(line);
  }

  _text(svg, x, y, value, anchor) {
    const text = document.createElementNS(svgNs, "text");
    text.setAttribute("x", x);
    text.setAttribute("y", y);
    text.setAttribute("text-anchor", anchor);
    text.textContent = value;
    svg.append(text);
  }

  _niceStep(max) {
    const raw = max / 3;
    const power = 10 ** Math.floor(Math.log10(raw));
    const n = raw / power;
    return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * power;
  }

  // Vertical bar with a 4px rounded data end; square at the baseline.
  _barPath(x, y, w, h, roundTop) {
    const r = Math.min(4, w / 2, h);
    if (h <= 0) return "";
    if (roundTop) {
      return `M${x},${y + h} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h} Z`;
    }
    return `M${x},${y} V${y + h - r} Q${x},${y + h} ${x + r},${y + h} H${x + w - r} Q${x + w},${y + h} ${x + w},${y + h - r} V${y} Z`;
  }
}

const STYLE = `
  :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color);
          font-family: var(--paper-font-body1_-_font-family, system-ui, -apple-system, "Segoe UI", sans-serif); }
  .toolbar { display: flex; align-items: center; gap: 12px; height: 56px; padding: 0 16px;
             background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
  .toolbar .title { font-size: 20px; flex: 1; }
  .toolbar .menu { background: none; border: 0; color: inherit; cursor: pointer; padding: 8px; }
  .toolbar select { font: inherit; padding: 4px 8px; border-radius: 6px; }
  .tabs { display: flex; gap: 4px; padding: 0 12px; overflow-x: auto; scrollbar-width: none;
          background: var(--app-header-background-color, var(--primary-color)); }
  .tabs::-webkit-scrollbar { display: none; }
  .tabs button { background: none; border: 0; border-bottom: 2px solid transparent; color: var(--app-header-text-color, #fff);
                 opacity: 0.75; padding: 10px 12px; font: inherit; cursor: pointer; white-space: nowrap; }
  .tabs button.active { opacity: 1; border-bottom-color: var(--app-header-text-color, #fff); }
  .content { padding: 16px; max-width: 1200px; margin: 0 auto; }
  h2 { font-size: 20px; font-weight: 500; margin: 8px 0 12px; display: flex; align-items: center; gap: 8px; }
  h3 { font-size: 16px; font-weight: 500; margin: 0 0 8px; }
  .device-block + .device-block { margin-top: 24px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; margin-bottom: 12px; }
  .grid.charts { grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); }
  .grid.stats { grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); }
  @media (max-width: 600px) { .grid.charts { grid-template-columns: 1fr; } }
  .card { background: var(--card-background-color, var(--ha-card-background)); border-radius: var(--ha-card-border-radius, 12px);
          border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color)); padding: 16px; }
  .wide { grid-column: 1 / -1; }
  .label { color: var(--secondary-text-color); font-size: 13px; }
  .muted { color: var(--secondary-text-color); }
  .small { font-size: 13px; }
  .big { font-size: 26px; font-weight: 500; }
  .stat-value { font-size: 24px; font-weight: 500; margin-top: 4px; }
  .flow-card { margin-bottom: 12px; container-type: inline-size; }
  .flow { display: grid; gap: 8px 14px; align-items: center;
          grid-template-columns: minmax(130px, 1fr) minmax(240px, 1.8fr) minmax(130px, 1fr);
          grid-template-rows: auto 1fr 1fr; grid-template-areas: "co unit cr" "a unit b" "c unit d"; }
  .flow .side-cap { font-size: 11px; letter-spacing: 0.08em; text-transform: uppercase; color: var(--secondary-text-color); }
  .flow .side-cap.out { grid-area: co; }
  .flow .side-cap.room { grid-area: cr; text-align: right; }
  .flow .end.a { grid-area: a; } .flow .end.b { grid-area: b; } .flow .end.c { grid-area: c; } .flow .end.d { grid-area: d; }
  .end { border-radius: 10px; padding: 8px 12px; border-left: 4px solid var(--c);
         background: color-mix(in srgb, var(--c) 12%, transparent); }
  .end.b, .end.d { border-left: 0; border-right: 4px solid var(--c); text-align: right; }
  .end .cap { font-size: 12px; color: var(--secondary-text-color); }
  .end .val { font-size: 22px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .end .sub { font-size: 12.5px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .flow .unit { grid-area: unit; position: relative; }
  .flow .unit svg { display: block; width: 100%; height: auto; max-height: 280px; }
  .flow .body { fill: var(--secondary-background-color); opacity: 0.6; }
  .flow .stream { fill: none; stroke-width: 16; }
  .flow .dash { fill: none; stroke: #fff; stroke-opacity: 0.65; stroke-width: 3; stroke-linecap: round; stroke-dasharray: 1 13; }
  .flow .dash-in { animation: bl-flow var(--flow-in, 2s) linear infinite; }
  .flow .dash-out { animation: bl-flow var(--flow-out, 2s) linear infinite; }
  .flow.stop-in .dash-in, .flow.stop-out .dash-out { animation: none; stroke-opacity: 0; }
  @keyframes bl-flow { to { stroke-dashoffset: -28; } }
  .flow .hx { fill: var(--card-background-color, #fff); stroke: var(--divider-color); stroke-width: 1.5; }
  .flow .fan .hub { fill: var(--card-background-color, #fff); stroke: var(--divider-color); stroke-width: 1.5; }
  .flow .fan .blades { fill: var(--secondary-text-color); transform-box: fill-box; transform-origin: center; }
  .flow .fan-in .blades { animation: bl-spin var(--spin-in, 1s) linear infinite; }
  .flow .fan-out .blades { animation: bl-spin var(--spin-out, 1s) linear infinite; }
  .flow.stop-in .fan-in .blades, .flow.stop-out .fan-out .blades { animation: none; }
  @keyframes bl-spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .flow .dash, .flow .fan .blades { animation: none !important; } }
  .flow .wrg { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); text-align: center; pointer-events: none; }
  .flow .wrg .cap { font-size: 11px; color: var(--secondary-text-color); }
  .flow .wrg .val { font-size: 19px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
  @container (max-width: 560px) {
    .flow { grid-template-columns: 1fr 1fr; grid-template-rows: auto; grid-template-areas: "unit unit" "a b" "c d"; }
    .flow .side-cap { display: none; }
    .end .val { font-size: 19px; }
  }
  .flags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
  .chip { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; padding: 2px 8px; border-radius: 12px;
          background: var(--secondary-background-color); color: var(--primary-text-color); font-weight: 400; }
  .chip ha-icon { --mdc-icon-size: 16px; }
  .chip.warn { border: 1px solid var(--error-color, #d03b3b); }
  .chip.conn.offline { border: 1px solid var(--error-color, #d03b3b); }
  .buttons { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  button.action { font: inherit; padding: 8px 14px; border-radius: 18px; cursor: pointer; border: 1px solid var(--divider-color);
                  background: var(--secondary-background-color); color: var(--primary-text-color); }
  button.action:hover { border-color: var(--primary-color); }
  .pills { display: flex; gap: 6px; margin-bottom: 12px; flex-wrap: wrap; }
  .pills button { font: inherit; padding: 6px 12px; border-radius: 16px; border: 1px solid var(--divider-color); cursor: pointer;
                  background: var(--card-background-color); color: var(--primary-text-color); }
  .pills button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  .chart-wrap { position: relative; }
  svg { width: 100%; height: auto; display: block; }
  svg text { font-size: 11px; fill: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  svg line.grid { stroke: var(--divider-color); stroke-width: 1; }
  svg line.axis { stroke: var(--secondary-text-color); stroke-width: 1; opacity: 0.6; }
  svg circle.dot { stroke: var(--card-background-color, #fff); stroke-width: 2; }
  .tip { position: absolute; pointer-events: none; background: var(--card-background-color); color: var(--primary-text-color);
         border: 1px solid var(--divider-color); border-radius: 6px; padding: 6px 8px; font-size: 12px; white-space: nowrap;
         box-shadow: 0 2px 6px rgba(0,0,0,0.15); z-index: 2; }
  .legend { display: flex; gap: 14px; font-size: 12px; color: var(--secondary-text-color); margin-top: 6px; flex-wrap: wrap; }
  .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; vertical-align: -1px; }
  details { margin-top: 8px; font-size: 13px; }
  table { border-collapse: collapse; }
  table.info th { text-align: left; font-weight: 400; color: var(--secondary-text-color); padding: 3px 12px 3px 0; }
  table.info td { padding: 3px 0; }
  table.hours { width: 100%; font-size: 13px; font-variant-numeric: tabular-nums; }
  table.hours th { text-align: left; font-weight: 400; color: var(--secondary-text-color); white-space: nowrap; padding: 2px 10px 2px 0; }
  table.hours td { padding: 2px 0 2px 10px; }
  table.hours td.bar { width: 100%; padding-left: 0; }
  table.hours td.bar span { display: block; height: 8px; min-width: 2px; border-radius: 0 4px 4px 0; }
  table.hours td.num { text-align: right; white-space: nowrap; }
  table.hours tr.sum th, table.hours tr.sum td { border-top: 1px solid var(--divider-color); padding-top: 4px; color: var(--primary-text-color); font-weight: 500; }
  details table th, details table td { padding: 2px 10px 2px 0; text-align: left; font-variant-numeric: tabular-nums; }
  .links a { color: var(--primary-color); }
`;

if (!customElements.get("bayernluft-panel")) {
  customElements.define("bayernluft-panel", BayernluftPanel);
}
