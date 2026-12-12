/*
 * Quench – dashboard.
 *
 * Una sola dashboard, tre viste:
 *   Indicatori  – stato di impianto e aree, controlli d'uso quotidiano
 *   Statistiche – storico e confronto con il sistema che irriga oggi
 *   Admin       – configurazione completa (solo amministratori)
 *
 * Uso: dashboard vuota, editor di configurazione grezza:
 *   strategy:
 *     type: custom:quench
 *
 * Solo card native, più la card di configurazione custom:quench-admin-card.
 */

const VERSION = "0.11.0";

/* ------------------------------------------------------------------ testi */

const LABELS = {
  it: {
    indicators: "Indicatori",
    statistics: "Statistiche",
    admin: "Admin",
    status: "Stato",
    winterMode: "Modalità inverno",
    winterSince: "Modalità inverno attiva dal",
    winterOff: "Spegni la modalità inverno",
    pause: "Pausa",
    refTemp: "Temperatura di riferimento",
    tableValue: "Valore tabella",
    rainWeek: "Pioggia",
    rainForecast: "Pioggia prevista",
    coverage: "Copertura fabbisogno",
    irrigated: "Irrigato W",
    need: "Fabbisogno W",
    residual: "Mancano",
    lastRun: "Ultima irrigazione",
    nextRun: "Run Quench",
    decision: "Decisione",
    enabled: "Area abilitata",
    manualDuration: "Durata manuale",
    manualStart: "Avvio manuale",
    realRun: "Run reale",
    quenchRun: "Quench avrebbe dato",
    quenchReason: "Decisione di Quench",
    weekTrend: "Irrigato e fabbisogno, 30 giorni",
    coverageTrend: "Copertura, 30 giorni",
    runTrend: "Run reale e decisione Quench, 30 giorni",
    weatherTrend: "Temperatura e pioggia, 30 giorni",
    compare: "Confronto con l'irrigazione attuale",
    shadow:
      "**Modalità ombra.** Quench non comanda le valvole: osserva gli switch e calcola cosa farebbe. " +
      "Per ogni area trovi l'ultimo run reale accanto alla decisione che Quench aveva in quel momento.",
    empty: "Nessun impianto Quench. Aggiungi l'integrazione da Impostazioni → Dispositivi e servizi.",
    noAreas: "Nessuna area configurata. Aggiungile dalla vista Admin.",
    // card admin
    plantSection: "Impianto",
    areasSection: "Aree",
    name: "Nome",
    tempSensor: "Sensore temperatura esterna",
    rainSensor: "Pioggia giornaliera",
    rain24Sensor: "Pioggia ultime 24 ore",
    rainWeekSensor: "Pioggia settimanale",
    rainWindow: "Pioggia contata nel bilancio",
    rainWindowHelp: "Settimana: da lunedì, oppure il sensore settimanale se c'è. 7 giorni: gli ultimi 7 giorni oggi compreso, così la pioggia del weekend conta anche a inizio settimana.",
    weather: "Meteo (previsioni)",
    language: "Lingua",
    languageHelp: "Vale per la dashboard e per i nomi delle entità di Quench.",
    rainSkip: "Soglia pioggia (mm)",
    rainSkipHelp: "Vale per le ultime 24 ore e per la previsione delle prossime 24. 0 spegne il controllo.",
    tempRef: "Temperatura di riferimento",
    tableOutput: "La tabella restituisce",
    table: "Tabella delle temperature",
    tableHelp: "Vale la riga con la soglia più alta non superiore alla temperatura. Sotto la prima soglia il valore è 0.",
    from: "Da °C",
    value: "Valore",
    addRow: "Aggiungi soglia",
    today: "Oggi",
    none: "— nessuno —",
    choose: "— scegli —",
    switches: "Switch associati",
    addSwitch: "Aggiungi switch",
    noSwitch: "Nessuno switch associato.",
    mode: "Modalità",
    modeHelp: "Ombra: Quench osserva e calcola, non tocca le valvole. Attiva: Quench irriga da solo agli orari del programma.",
    schedule: "Programma",
    days: "Giorni",
    times: "Orari",
    addTime: "Aggiungi orario",
    scheduleHelp: "Con un programma le erogazioni a settimana si contano da qui (giorni × orari).",
    runsFromSchedule: "Erogazioni a settimana dal programma",
    nextScheduled: "Prossimo run",
    lastSkip: "Ultimo salto",
    skipNext: "Salta il prossimo",
    activeWarn: "In modalità attiva Quench accende e spegne gli switch. Assicurati che nessun altro sistema (es. Node-RED) comandi le stesse valvole.",
    remove: "Togli",
    switchMode: "Più switch",
    unit: "Unità",
    flowRate: "Portata (mm/h)",
    baseValue: "Fabbisogno base settimanale",
    ownTable: "Tabella propria dell'area",
    ownTableHelp: "Il valore è già il fabbisogno settimanale dell'area, nella sua unità.",
    runs: "Erogazioni a settimana",
    runsHelp: "Vuoto: ogni run dà tutto il residuo.",
    minDur: "Durata minima (min)",
    maxDur: "Durata massima (min)",
    save: "Salva",
    saved: "Salvato",
    del: "Elimina",
    cancel: "Annulla",
    addArea: "Aggiungi area",
    newArea: "Nuova area",
    confirmDelete: "Eliminare l'area {name}? Le sue entità e i suoi totali verranno tolti.",
    loading: "Carico la configurazione…",
    adminOnly: "Solo gli amministratori possono modificare la configurazione.",
    opts: {
      max_yesterday: "Massima di ieri",
      mean_3d: "Media 3 giorni",
      mean_7d: "Media 7 giorni",
      week: "Settimana in corso",
      rolling_7d: "Ultimi 7 giorni",
      mm_week: "mm a settimana",
      min_day: "Minuti al giorno",
      multiplier: "Moltiplicatore",
      serial: "In serie",
      parallel: "In parallelo",
      mm: "Millimetri",
      min: "Minuti",
      shadow: "Ombra",
      active: "Attiva",
      auto: "Automatica (profilo utente)",
      it: "Italiano",
      en: "English",
    },
    weekdays: { mon: "Lun", tue: "Mar", wed: "Mer", thu: "Gio", fri: "Ven", sat: "Sab", sun: "Dom" },
    errors: {
      invalid_time: "Orario non valido (HH:MM)",
      schedule_required: "In modalità attiva serve un programma (giorni e orari)",
      schedule_incomplete: "Il programma vuole sia i giorni sia gli orari",
      required: "Campo obbligatorio",
      rain_required: "Serve il sensore giornaliero o quello settimanale",
      invalid_number: "Numero non valido",
      invalid_choice: "Scelta non valida",
      table_format: "Riga della tabella non valida",
      table_empty: "La tabella è vuota",
      table_duplicate: "La stessa temperatura compare due volte",
      no_switches: "Scegli almeno uno switch",
      switch_in_use: "Uno switch è già usato in un'altra area",
      flow_rate_required: "Con queste unità serve la portata",
      base_value_required: "Con la tabella a moltiplicatore serve il fabbisogno base",
      min_over_max: "La minima deve essere inferiore alla massima",
    },
  },
  en: {
    indicators: "Indicators",
    statistics: "Statistics",
    admin: "Admin",
    status: "Status",
    winterMode: "Winter mode",
    winterSince: "Winter mode on since",
    winterOff: "Turn winter mode off",
    pause: "Pause",
    refTemp: "Reference temp.",
    tableValue: "Table value",
    rainWeek: "Rain",
    rainForecast: "Rain forecast",
    coverage: "Need covered",
    irrigated: "Watered",
    need: "Need",
    residual: "Missing",
    lastRun: "Last watering",
    nextRun: "Quench run",
    decision: "Decision",
    enabled: "Area enabled",
    manualDuration: "Manual duration",
    manualStart: "Manual start",
    realRun: "Actual run",
    quenchRun: "Quench would have given",
    quenchReason: "Quench decision",
    weekTrend: "Watered and need, 30 days",
    coverageTrend: "Need covered, 30 days",
    runTrend: "Actual run and Quench decision, 30 days",
    weatherTrend: "Temperature and rain, 30 days",
    compare: "Comparison with current irrigation",
    shadow:
      "**Shadow mode.** Quench doesn't drive the valves: it watches the switches and works out what it would do. " +
      "Each area shows the last actual run next to the decision Quench had at that moment.",
    empty: "No Quench system. Add the integration from Settings → Devices & services.",
    noAreas: "No areas yet. Add them from the Admin view.",
    plantSection: "System",
    areasSection: "Areas",
    name: "Name",
    tempSensor: "Outdoor temperature sensor",
    rainSensor: "Daily rain",
    rain24Sensor: "Rain in the last 24 hours",
    rainWeekSensor: "Weekly rain",
    rainWindow: "Rain counted in the balance",
    rainWindowHelp: "Week: since Monday, or the weekly sensor if you set one. 7 days: the last 7 days including today, so weekend rain still counts early in the week.",
    weather: "Weather (forecast)",
    language: "Language",
    languageHelp: "Applies to the dashboard and to Quench entity names.",
    rainSkip: "Rain threshold (mm)",
    rainSkipHelp: "Applies to the last 24 hours and to the forecast for the next 24. 0 turns it off.",
    tempRef: "Reference temperature",
    tableOutput: "The table gives",
    table: "Temperature table",
    tableHelp: "The row with the highest threshold not above the temperature applies. Below the first one the value is 0.",
    from: "From °C",
    value: "Value",
    addRow: "Add threshold",
    today: "Today",
    none: "— none —",
    choose: "— choose —",
    switches: "Linked switches",
    addSwitch: "Add switch",
    noSwitch: "No switch linked.",
    mode: "Mode",
    modeHelp: "Shadow: Quench watches and computes, never touches the valves. Active: Quench waters on its own at the scheduled times.",
    schedule: "Schedule",
    days: "Days",
    times: "Times",
    addTime: "Add time",
    scheduleHelp: "With a schedule, runs per week come from here (days × times).",
    runsFromSchedule: "Runs per week from the schedule",
    nextScheduled: "Next run",
    lastSkip: "Last skip",
    skipNext: "Skip next",
    activeWarn: "In active mode Quench turns the switches on and off. Make sure no other system (e.g. Node-RED) drives the same valves.",
    remove: "Remove",
    switchMode: "Multiple switches",
    unit: "Unit",
    flowRate: "Flow rate (mm/h)",
    baseValue: "Weekly base need",
    ownTable: "Area's own table",
    ownTableHelp: "The value is already the area's weekly need, in its unit.",
    runs: "Runs per week",
    runsHelp: "Empty: each run gives everything that's left.",
    minDur: "Minimum duration (min)",
    maxDur: "Maximum duration (min)",
    save: "Save",
    saved: "Saved",
    del: "Delete",
    cancel: "Cancel",
    addArea: "Add area",
    newArea: "New area",
    confirmDelete: "Delete the area {name}? Its entities and totals will be removed.",
    loading: "Loading configuration…",
    adminOnly: "Only administrators can change the configuration.",
    opts: {
      max_yesterday: "Yesterday's maximum",
      mean_3d: "3-day mean",
      mean_7d: "7-day mean",
      week: "Current week",
      rolling_7d: "Last 7 days",
      mm_week: "mm per week",
      min_day: "Minutes per day",
      multiplier: "Multiplier",
      serial: "In series",
      parallel: "In parallel",
      mm: "Millimetres",
      min: "Minutes",
      shadow: "Shadow",
      active: "Active",
      auto: "Automatic (user profile)",
      it: "Italiano",
      en: "English",
    },
    weekdays: { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" },
    errors: {
      invalid_time: "Invalid time (HH:MM)",
      schedule_required: "Active mode needs a schedule (days and times)",
      schedule_incomplete: "The schedule needs both days and times",
      required: "Required",
      rain_required: "Pick the daily or the weekly rain sensor",
      invalid_number: "Invalid number",
      invalid_choice: "Invalid choice",
      table_format: "Invalid table row",
      table_empty: "The table is empty",
      table_duplicate: "The same temperature appears twice",
      no_switches: "Pick at least one switch",
      switch_in_use: "A switch is already used by another area",
      flow_rate_required: "These units need the flow rate",
      base_value_required: "A multiplier table needs the base need",
      min_over_max: "Minimum must be lower than maximum",
    },
  },
};

// Lingua: quella scelta nella vista Admin (attributo dello stato dell'impianto),
// altrimenti quella del profilo utente.
const lang = (hass) => {
  for (const ent of Object.values(hass?.entities || {})) {
    if (ent.platform === "quench" && ent.translation_key === "status") {
      const chosen = hass.states?.[ent.entity_id]?.attributes?.language;
      if (chosen === "it" || chosen === "en") return chosen;
      break;
    }
  }
  return (hass?.locale?.language || hass?.language || "en").startsWith("it") ? "it" : "en";
};
const t = (hass) => LABELS[lang(hass)];

/* ------------------------------------------------------------------ entità */

function collect(hass) {
  const byDevice = {};
  for (const ent of Object.values(hass.entities || {})) {
    if (ent.platform !== "quench" || !ent.device_id || !ent.translation_key) continue;
    (byDevice[ent.device_id] ||= {})[ent.translation_key] = ent.entity_id;
  }
  const devices = hass.devices || {};
  return Object.keys(byDevice)
    .filter((id) => devices[id] && !devices[id].via_device_id)
    .map((id) => ({
      id,
      entryId: (devices[id].config_entries || [])[0],
      name: devices[id].name_by_user || devices[id].name,
      e: byDevice[id],
      areas: Object.keys(byDevice)
        .filter((aid) => devices[aid]?.via_device_id === id)
        .map((aid) => ({ id: aid, name: devices[aid].name_by_user || devices[aid].name, e: byDevice[aid] }))
        .sort((a, b) => a.name.localeCompare(b.name)),
    }));
}

/* ------------------------------------------------------------------ viste */

const tile = (entity, name, extra = {}) => (entity ? [{ type: "tile", entity, name, ...extra }] : []);
const third = { grid_options: { columns: 4 }, vertical: true };
const half = { grid_options: { columns: 6 } };
const graph = (title, entities, hours = 720) =>
  entities.filter(Boolean).length
    ? [{ type: "history-graph", title, hours_to_show: hours, entities: entities.filter(Boolean) }]
    : [];

// Avviso in testa quando la modalità inverno è accesa: solo card di base di HA.
function winterBanner(entity, L) {
  if (!entity) return [];
  return [
    {
      type: "conditional",
      conditions: [{ condition: "state", entity, state: "on" }],
      card: {
        type: "vertical-stack",
        cards: [
          {
            type: "markdown",
            content: `❄️ **${L.winterSince}** {{ as_timestamp(state_attr('${entity}', 'since')) | timestamp_custom('%d/%m/%Y %H:%M') }}`,
          },
          {
            type: "button",
            entity,
            name: L.winterOff,
            icon: "mdi:snowflake-off",
            show_state: false,
            tap_action: { action: "perform-action", perform_action: "switch.turn_off", target: { entity_id: entity } },
          },
        ],
      },
      grid_options: { columns: 12 },
    },
  ];
}

function plantIndicators(p, L) {
  const e = p.e;
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: p.name, heading_style: "title", icon: "mdi:water" },
      ...winterBanner(e.winter_mode, L),
      ...tile(e.status, L.status, half),
      ...tile(e.winter_mode, L.winterMode, half),
      ...tile(e.ref_temperature, L.refTemp, half),
      ...tile(e.table_value, L.tableValue, half),
      ...tile(e.rain_week, L.rainWeek, half),
      ...tile(e.rain_forecast, L.rainForecast, half),
      ...tile(e.pause_days, L.pause, { hide_state: true, features: [{ type: "numeric-input", style: "buttons" }] }),
    ],
  };
}

function areaIndicators(a, plant, L) {
  const e = a.e;
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: a.name, heading_style: "title", icon: "mdi:sprinkler-variant" },
      ...tile(e.coverage, L.coverage, { color: "green", features: [{ type: "bar-gauge" }], features_position: "inline" }),
      ...tile(e.week_total, L.irrigated, { ...third, color: "teal" }),
      ...tile(plant.e.rain_week, L.rainWeek, { ...third, color: "cyan" }),
      ...tile(e.need, L.need, { ...third }),
      ...tile(e.last_run, L.lastRun, { ...half }),
      ...tile(e.residual, L.residual, half),
      ...tile(e.next_run, L.nextRun, { ...half, color: "blue" }),
      ...tile(e.decision, L.decision, { ...half, color: "amber" }),
      ...tile(e.next_scheduled, L.nextScheduled, { ...half }),
      ...tile(e.last_skip, L.lastSkip, { ...half, color: "amber" }),
      ...tile(e.area_enabled, L.enabled, half),
      ...tile(e.manual_start, L.manualStart, {
        ...half,
        hide_state: true,
        tap_action: { action: "perform-action", perform_action: "button.press", target: { entity_id: e.manual_start } },
      }),
      ...tile(e.skip_next, L.skipNext, {
        ...half,
        hide_state: true,
        tap_action: { action: "perform-action", perform_action: "button.press", target: { entity_id: e.skip_next } },
      }),
      ...tile(e.manual_duration, L.manualDuration, { ...half, hide_state: true, features: [{ type: "numeric-input", style: "buttons" }] }),
    ],
  };
}

function plantStatistics(p, L) {
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: p.name, heading_style: "title", icon: "mdi:chart-line" },
      ...graph(L.weatherTrend, [p.e.ref_temperature, p.e.rain_week]),
    ],
  };
}

function areaStatistics(a, L) {
  const e = a.e;
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: a.name, heading_style: "title", icon: "mdi:chart-bar" },
      ...graph(L.weekTrend, [e.week_total, e.need]),
      ...graph(L.coverageTrend, [e.coverage]),
      { type: "heading", heading: L.compare, heading_style: "subtitle", icon: "mdi:compare-horizontal" },
      ...tile(e.last_run, L.lastRun),
      ...tile(e.last_run_minutes, L.realRun, { ...half, color: "teal" }),
      ...tile(e.compare_minutes, L.quenchRun, { ...half, color: "blue" }),
      ...tile(e.compare_reason, L.quenchReason, { icon: "mdi:head-cog-outline" }),
      ...graph(L.runTrend, [e.last_run_minutes, e.compare_minutes]),
    ],
  };
}

class QuenchDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const L = t(hass);
    const plants = collect(hass);
    const isAdmin = !!hass.user?.is_admin;
    const views = [];

    if (!plants.length) {
      views.push({ title: "Quench", cards: [{ type: "markdown", content: L.empty }] });
    }
    const many = plants.length > 1;
    for (const p of plants) {
      const sfx = many ? ` · ${p.name}` : "";
      const slug = many ? `-${p.id}` : "";
      const noAreas = p.areas.length
        ? []
        : [{ type: "grid", cards: [{ type: "markdown", content: L.noAreas }] }];
      views.push({
        title: L.indicators + sfx,
        path: `indicatori${slug}`,
        icon: "mdi:sprinkler-variant",
        type: "sections",
        max_columns: 4,
        sections: [plantIndicators(p, L), ...p.areas.map((a) => areaIndicators(a, p, L)), ...noAreas],
      });
      views.push({
        title: L.statistics + sfx,
        path: `statistiche${slug}`,
        icon: "mdi:chart-line",
        type: "sections",
        max_columns: 4,
        header: { card: { type: "markdown", text_only: true, content: L.shadow } },
        sections: [plantStatistics(p, L), ...p.areas.map((a) => areaStatistics(a, L))],
      });
    }
    if (isAdmin) {
      views.push({
        title: L.admin,
        path: "admin",
        icon: "mdi:cog",
        type: "panel",
        cards: [{ type: "custom:quench-admin-card" }],
      });
    }
    return { title: "Quench", views };
  }
}

/* ------------------------------------------------------------------ card Admin */

const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const parseTable = (text) =>
  String(text || "")
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"))
    .map((l) => {
      const [a, b] = l.split(/[:=]/);
      return { t: (a || "").trim(), v: (b || "").trim() };
    });

const tableText = (rows) =>
  rows
    .filter((r) => String(r.t).trim() !== "" || String(r.v).trim() !== "")
    .map((r) => `${String(r.t).replace(",", ".")}: ${String(r.v).replace(",", ".")}`)
    .join("\n");

const lookup = (rows, temp) => {
  let value = 0;
  const sorted = rows
    .map((r) => ({ t: parseFloat(String(r.t).replace(",", ".")), v: parseFloat(String(r.v).replace(",", ".")) }))
    .filter((r) => !isNaN(r.t) && !isNaN(r.v))
    .sort((a, b) => a.t - b.t);
  for (const r of sorted) {
    if (temp >= r.t) value = r.v;
    else break;
  }
  return value;
};

const STYLE = `
  :host { display: block; }
  .wrap { max-width: 1100px; margin: 0 auto; padding: 16px; box-sizing: border-box; }
  ha-card { margin-bottom: 16px; padding: 16px 20px 20px; }
  h2 { margin: 0 0 12px; font-size: 1.25rem; font-weight: 500; display: flex; align-items: center; gap: 8px; }
  h3 { margin: 0; font-size: 1.05rem; font-weight: 500; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px 16px; }
  .full { grid-column: 1 / -1; }
  label { display: block; font-size: 0.8rem; color: var(--secondary-text-color); margin-bottom: 4px; }
  input, select { width: 100%; box-sizing: border-box; padding: 8px 10px; border-radius: 8px;
    border: 1px solid var(--divider-color); background: var(--card-background-color);
    color: var(--primary-text-color); font: inherit; }
  input:focus, select:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
  .help { font-size: 0.75rem; color: var(--secondary-text-color); margin-top: 4px; }
  .err { font-size: 0.75rem; color: var(--error-color); margin-top: 4px; }
  .bad input, .bad select { border-color: var(--error-color); }
  .table { display: grid; grid-template-columns: 1fr 1fr 36px; gap: 6px 8px; align-items: center; max-width: 420px; }
  .table .head { font-size: 0.75rem; color: var(--secondary-text-color); }
  .preview { font-size: 0.85rem; margin-top: 6px; color: var(--primary-color); }
  .swlist { display: flex; flex-direction: column; gap: 6px; margin-bottom: 8px; }
  .sw { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 10px;
    background: var(--secondary-background-color); }
  .swname { display: flex; flex-direction: column; flex: 1; font-size: 0.95rem; }
  .swname small { color: var(--secondary-text-color); font-size: 0.75rem; }
  .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--disabled-text-color, #999); flex: none; }
  .dot.on { background: var(--state-switch-active-color, var(--success-color, #2e7d32)); }
  button { font: inherit; cursor: pointer; border-radius: 8px; padding: 8px 14px; border: none; }
  .primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .ghost { background: transparent; color: var(--primary-color); border: 1px solid var(--divider-color); }
  .danger { background: transparent; color: var(--error-color); border: 1px solid var(--error-color); }
  .icon { background: transparent; color: var(--secondary-text-color); padding: 2px 6px; font-size: 1.1rem; line-height: 1; }
  .actions { display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px; align-items: center; }
  .ok { color: var(--success-color, #2e7d32); font-size: 0.85rem; margin-right: auto; }
  details { border: 1px solid var(--divider-color); border-radius: 12px; padding: 0 16px; margin-bottom: 12px; }
  details[open] { padding-bottom: 16px; }
  summary { cursor: pointer; padding: 14px 0; list-style: none; display: flex; align-items: center; gap: 10px; }
  summary::-webkit-details-marker { display: none; }
  summary .meta { color: var(--secondary-text-color); font-size: 0.85rem; margin-left: auto; }
  .days { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
  .day { display: inline-flex; align-items: center; gap: 4px; padding: 4px 10px; border-radius: 16px;
    background: var(--secondary-background-color); font-size: 0.85rem; color: var(--primary-text-color); margin: 0; }
  .day input { width: auto; }
  .times { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .time { display: inline-flex; align-items: center; gap: 2px; }
  .time input { width: 120px; }
  .toggle { display: flex; align-items: center; gap: 8px; font-size: 0.9rem; margin: 4px 0 8px; }
  .toggle input { width: auto; }
`;

class QuenchAdminCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
  }

  getCardSize() {
    return 12;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    if (first) this._load();
  }

  async _load() {
    const L = t(this._hass);
    if (!this._hass.user?.is_admin) {
      this._shell(`<ha-card><div>${esc(L.adminOnly)}</div></ha-card>`);
      return;
    }
    this._shell(`<ha-card><div>${esc(L.loading)}</div></ha-card>`);
    try {
      const res = await this._hass.callWS({ type: "quench/get_config" });
      this._entries = res.entries.map((e) => ({
        ...e,
        plantDraft: { ...e.plant, _rows: parseTable(e.plant.temperature_table) },
        plantErrors: {},
        areas: e.areas.map((a) => this._areaState(a)),
      }));
      this._render();
    } catch (err) {
      this._shell(`<ha-card><div class="err">${esc(err.message || err)}</div></ha-card>`);
    }
  }

  _areaState(a) {
    const d = a.data;
    return {
      subentry_id: a.subentry_id,
      title: a.title,
      open: false,
      errors: {},
      draft: {
        ...d,
        switches: [...(d.switches || [])],
        days: [...(d.days || [])],
        times: [...(d.times || [])],
        mode: d.mode || "shadow",
        _own: !!(d.area_table || "").trim(),
        _rows: parseTable(d.area_table || ""),
      },
    };
  }

  _shell(inner) {
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><div class="wrap">${inner}</div>`;
  }

  /* ---------------- helper per le liste di entità */

  _entities(domain, deviceClass) {
    return Object.values(this._hass.states)
      .filter((s) => s.entity_id.startsWith(domain + "."))
      .filter((s) => !deviceClass || s.attributes.device_class === deviceClass)
      .map((s) => ({ id: s.entity_id, name: s.attributes.friendly_name || s.entity_id }))
      .sort((a, b) => a.name.localeCompare(b.name));
  }

  _entitySelect(key, value, domain, deviceClass, optional, errors) {
    const L = t(this._hass);
    const list = this._entities(domain, deviceClass);
    if (value && !list.some((x) => x.id === value)) list.unshift({ id: value, name: value });
    const opts = list
      .map((x) => `<option value="${esc(x.id)}" ${x.id === value ? "selected" : ""}>${esc(x.name)} · ${esc(x.id)}</option>`)
      .join("");
    return `<select data-k="${key}"><option value="">${esc(optional ? L.none : L.choose)}</option>${opts}</select>${this._err(key, errors)}`;
  }

  _choice(key, value, options) {
    const L = t(this._hass);
    return `<select data-k="${key}">${options
      .map((o) => `<option value="${o}" ${o === value ? "selected" : ""}>${esc(L.opts[o] || o)}</option>`)
      .join("")}</select>`;
  }

  _err(key, errors) {
    const L = t(this._hass);
    const code = errors?.[key];
    return code ? `<div class="err">${esc(L.errors[code] || code)}</div>` : "";
  }

  _field(label, inner, key, errors, help = "", cls = "") {
    const bad = errors?.[key] ? "bad" : "";
    return `<div class="${cls} ${bad}"><label>${esc(label)}</label>${inner}${help ? `<div class="help">${esc(help)}</div>` : ""}</div>`;
  }

  _num(key, value, step = "any") {
    return `<input type="number" step="${step}" data-k="${key}" value="${value ?? ""}">`;
  }

  _refTemp(entry) {
    const devices = this._hass.devices || {};
    for (const ent of Object.values(this._hass.entities || {})) {
      if (ent.platform !== "quench" || ent.translation_key !== "ref_temperature") continue;
      const dev = devices[ent.device_id];
      if (dev && (dev.config_entries || []).includes(entry.entry_id)) {
        const v = parseFloat(this._hass.states[ent.entity_id]?.state);
        return isNaN(v) ? null : v;
      }
    }
    return null;
  }

  _tableEditor(scope, rows, errors, key, unitLabel, temp) {
    const L = t(this._hass);
    const body = rows
      .map(
        (r, i) => `
        <input type="number" step="any" data-row="${i}" data-col="t" data-scope="${scope}" value="${esc(r.t)}">
        <input type="number" step="any" data-row="${i}" data-col="v" data-scope="${scope}" value="${esc(r.v)}">
        <button class="icon" data-act="row-del" data-scope="${scope}" data-row="${i}" title="×">×</button>`
      )
      .join("");
    const preview =
      temp !== null && rows.length
        ? `<div class="preview">${esc(L.today)} (${temp} °C): ${lookup(rows, temp)} ${esc(unitLabel)}</div>`
        : "";
    return `
      <div class="table">
        <div class="head">${esc(L.from)}</div><div class="head">${esc(L.value)}${unitLabel ? ` (${esc(unitLabel)})` : ""}</div><div></div>
        ${body}
      </div>
      <button class="ghost" style="margin-top:8px" data-act="row-add" data-scope="${scope}">+ ${esc(L.addRow)}</button>
      ${preview}${this._err(key, errors)}`;
  }

  /* ---------------- render */

  _render() {
    const L = t(this._hass);
    const html = this._entries
      .map((entry, ei) => this._renderEntry(entry, ei, L))
      .join("");
    this._shell(html);
    this._bind();
  }

  _renderEntry(entry, ei, L) {
    const p = entry.plantDraft;
    const er = entry.plantErrors;
    const temp = this._refTemp(entry);
    const outLabel = { mm_week: "mm", min_day: "min", multiplier: "×" }[p.table_output] || "";
    const plant = `
      <ha-card data-entry="${ei}" data-scope="plant">
        <h2>💧 ${esc(L.plantSection)} · ${esc(entry.title)}</h2>
        <div class="grid">
          ${this._field(L.name, `<input type="text" data-k="_title" value="${esc(entry.titleDraft ?? entry.title)}">`, "_title", er)}
          ${this._field(L.language, this._choice("language", p.language || "auto", ["auto", "it", "en"]), "language", er, L.languageHelp)}
          ${this._field(L.tempSensor, this._entitySelect("temperature_sensor", p.temperature_sensor, "sensor", "temperature", false, er), "temperature_sensor", er)}
          ${this._field(L.tempRef, this._choice("temperature_reference", p.temperature_reference, ["max_yesterday", "mean_3d", "mean_7d"]), "temperature_reference", er)}
          ${this._field(L.rainSensor, this._entitySelect("rain_sensor", p.rain_sensor, "sensor", "precipitation", true, er), "rain_sensor", er)}
          ${this._field(L.rainWeekSensor, this._entitySelect("rain_week_sensor", p.rain_week_sensor, "sensor", "precipitation", true, er), "rain_week_sensor", er)}
          ${this._field(L.rainWindow, this._choice("rain_window", p.rain_window || "week", ["week", "rolling_7d"]), "rain_window", er, L.rainWindowHelp)}
          ${this._field(L.rain24Sensor, this._entitySelect("rain_24h_sensor", p.rain_24h_sensor, "sensor", "precipitation", true, er), "rain_24h_sensor", er)}
          ${this._field(L.weather, this._entitySelect("weather_entity", p.weather_entity, "weather", null, true, er), "weather_entity", er)}
          ${this._field(L.rainSkip, this._num("rain_skip_threshold", p.rain_skip_threshold, "0.5"), "rain_skip_threshold", er, L.rainSkipHelp)}
          ${this._field(L.tableOutput, this._choice("table_output", p.table_output, ["mm_week", "min_day", "multiplier"]), "table_output", er)}
          ${this._field(L.table, this._tableEditor("plant", p._rows, er, "temperature_table", outLabel, temp), "temperature_table", er, L.tableHelp, "full")}
        </div>
        <div class="actions">
          ${entry.plantSaved ? `<span class="ok">✓ ${esc(L.saved)}</span>` : ""}
          <button class="primary" data-act="plant-save">${esc(L.save)}</button>
        </div>
      </ha-card>`;

    const areas = entry.areas.map((a, ai) => this._renderArea(entry, a, ai, L, temp)).join("");
    return `${plant}
      <ha-card data-entry="${ei}">
        <h2>🌱 ${esc(L.areasSection)}</h2>
        ${areas}
        <button class="ghost" data-act="area-new">+ ${esc(L.addArea)}</button>
      </ha-card>`;
  }

  _renderArea(entry, a, ai, L, temp) {
    const d = a.draft;
    const er = a.errors;
    const unitLabel = d.unit === "min" ? "min" : "mm";
    const switches = this._entities("switch");
    const names = Object.fromEntries(switches.map((s) => [s.id, s.name]));
    const stateOf = (id) => this._hass.states[id]?.state ?? "?";
    const linked = d.switches.length
      ? d.switches
          .map(
            (s, i) => `
          <div class="sw">
            <span class="dot ${stateOf(s) === "on" ? "on" : ""}"></span>
            <span class="swname">${esc(names[s] || s)}<small>${esc(s)} · ${esc(stateOf(s))}</small></span>
            <button class="icon" data-act="sw-del" data-i="${i}" title="${esc(L.remove)}">×</button>
          </div>`
          )
          .join("")
      : `<div class="help">${esc(L.noSwitch)}</div>`;
    // Uno switch sta in una sola area: nascondo quelli già usati altrove.
    const taken = new Set(entry.areas.filter((x) => x !== a).flatMap((x) => x.draft.switches));
    const addOpts = switches
      .filter((s) => !d.switches.includes(s.id) && !taken.has(s.id))
      .map((s) => `<option value="${esc(s.id)}">${esc(s.name)} · ${esc(s.id)}</option>`)
      .join("");
    const showBase = !d._own && entry.plantDraft.table_output === "multiplier";
    const WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    const days = WD.map(
      (w) => `<label class="day"><input type="checkbox" data-day="${w}" ${(d.days || []).includes(w) ? "checked" : ""}>${esc(L.weekdays[w])}</label>`
    ).join("");
    const times = (d.times || [])
      .map((tm, i) => `<span class="time"><input type="time" data-time="${i}" value="${esc(tm)}"><button class="icon" data-act="time-del" data-i="${i}">×</button></span>`)
      .join("");
    const planned = (d.days || []).length * (d.times || []).filter(Boolean).length;
    const meta = [L.opts[d.mode || "shadow"], d.switches.length ? d.switches.join(", ") : "", unitLabel].filter(Boolean).join(" · ");
    return `
      <details data-area="${ai}" ${a.open ? "open" : ""}>
        <summary><h3>${esc(a.title || L.newArea)}</h3><span class="meta">${esc(meta)}</span></summary>
        <div class="grid" data-scope="area">
          ${this._field(L.name, `<input type="text" data-k="_title" value="${esc(a.title)}">`, "name", er)}
          ${this._field(
            `${L.switches} (${d.switches.length})`,
            `<div class="swlist">${linked}</div><select data-k="_addsw"><option value="">+ ${esc(L.addSwitch)}</option>${addOpts}</select>${this._err("switches", er)}`,
            "switches",
            er,
            "",
            "full"
          )}
          ${this._field(L.mode, this._choice("mode", d.mode || "shadow", ["shadow", "active"]), "mode", er, L.modeHelp)}
          ${d.mode === "active" ? `<div class="full help" style="color:var(--warning-color)">⚠ ${esc(L.activeWarn)}</div>` : ""}
          ${this._field(L.switchMode, this._choice("switch_mode", d.switch_mode, ["serial", "parallel"]), "switch_mode", er)}
          ${this._field(L.unit, this._choice("unit", d.unit, ["mm", "min"]), "unit", er)}
          ${this._field(L.flowRate, this._num("flow_rate", d.flow_rate, "0.1") + this._err("flow_rate", er), "flow_rate", er)}
          ${planned
            ? this._field(L.runsFromSchedule, `<input type="text" value="${planned}" disabled>`, "runs_per_week", er)
            : this._field(L.runs, this._num("runs_per_week", d.runs_per_week, "1") + this._err("runs_per_week", er), "runs_per_week", er, L.runsHelp)}
          ${this._field(L.minDur, this._num("min_duration", d.min_duration, "1") + this._err("min_duration", er), "min_duration", er)}
          ${this._field(L.maxDur, this._num("max_duration", d.max_duration, "1") + this._err("max_duration", er), "max_duration", er)}
          ${showBase ? this._field(L.baseValue, this._num("base_value", d.base_value, "0.5") + this._err("base_value", er), "base_value", er) : ""}
          <div class="full">
            <label>${esc(L.schedule)}</label>
            <div class="days">${days}</div>${this._err("days", er)}
            <div class="times">${times}<button class="ghost" data-act="time-add">+ ${esc(L.addTime)}</button></div>
            ${this._err("times", er)}
            <div class="help">${esc(L.scheduleHelp)}</div>
          </div>
          <div class="full">
            <label class="toggle"><input type="checkbox" data-k="_own" ${d._own ? "checked" : ""}> ${esc(L.ownTable)}</label>
            ${d._own ? `<div class="help" style="margin-bottom:8px">${esc(L.ownTableHelp)}</div>${this._tableEditor(`area:${ai}`, d._rows, er, "area_table", unitLabel, temp)}` : ""}
          </div>
        </div>
        <div class="actions">
          ${a.saved ? `<span class="ok">✓ ${esc(L.saved)}</span>` : ""}
          ${a.subentry_id ? `<button class="danger" data-act="area-del">${esc(L.del)}</button>` : `<button class="ghost" data-act="area-cancel">${esc(L.cancel)}</button>`}
          <button class="primary" data-act="area-save">${esc(L.save)}</button>
        </div>
      </details>`;
  }

  /* ---------------- eventi */

  _bind() {
    const root = this.shadowRoot;
    root.querySelectorAll("details").forEach((det) =>
      det.addEventListener("toggle", () => {
        const { entry, area } = this._ctx(det);
        if (area) area.open = det.open;
      })
    );
    root.querySelectorAll("input, select").forEach((el) =>
      el.addEventListener("change", (ev) => this._onChange(ev.target))
    );
    root.querySelectorAll("button[data-act]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        ev.preventDefault();
        this._onAction(ev.currentTarget);
      })
    );
  }

  _ctx(el) {
    const card = el.closest("ha-card[data-entry]");
    const entry = this._entries[Number(card?.dataset.entry)];
    const det = el.closest("details[data-area]");
    const area = det ? entry.areas[Number(det.dataset.area)] : null;
    return { entry, area };
  }

  _rowsFor(entry, scope) {
    if (scope === "plant") return entry.plantDraft._rows;
    return entry.areas[Number(scope.split(":")[1])].draft._rows;
  }

  _onChange(el) {
    const { entry, area } = this._ctx(el);
    if (el.dataset.day !== undefined && area) {
      const set = new Set(area.draft.days);
      el.checked ? set.add(el.dataset.day) : set.delete(el.dataset.day);
      area.draft.days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].filter((w) => set.has(w));
      this._render();
      return;
    }
    if (el.dataset.time !== undefined && area) {
      area.draft.times[Number(el.dataset.time)] = el.value;
      this._render();
      return;
    }
    if (el.dataset.row !== undefined) {
      this._rowsFor(entry, el.dataset.scope)[Number(el.dataset.row)][el.dataset.col] = el.value;
      this._render();
      return;
    }
    const k = el.dataset.k;
    const value = el.type === "checkbox" ? el.checked : el.value;
    if (area) {
      if (k === "_title") area.title = value;
      else if (k === "_addsw") {
        if (value) area.draft.switches.push(value);
      } else if (k === "_own") {
        area.draft._own = value;
        if (value && !area.draft._rows.length) area.draft._rows = [{ t: "", v: "" }];
      } else area.draft[k] = value;
    } else if (k === "_title") entry.titleDraft = value;
    else entry.plantDraft[k] = value;
    this._render();
  }

  async _onAction(btn) {
    const L = t(this._hass);
    const act = btn.dataset.act;
    const { entry, area } = this._ctx(btn);

    if (act === "row-add") {
      this._rowsFor(entry, btn.dataset.scope).push({ t: "", v: "" });
      return this._render();
    }
    if (act === "row-del") {
      this._rowsFor(entry, btn.dataset.scope).splice(Number(btn.dataset.row), 1);
      return this._render();
    }
    if (act === "time-add") {
      area.draft.times.push("06:00");
      return this._render();
    }
    if (act === "time-del") {
      area.draft.times.splice(Number(btn.dataset.i), 1);
      return this._render();
    }
    if (act === "sw-del") {
      area.draft.switches.splice(Number(btn.dataset.i), 1);
      return this._render();
    }
    if (act === "area-new") {
      entry.areas.push({
        subentry_id: null,
        title: "",
        open: true,
        errors: {},
        draft: { switches: [], mode: "shadow", days: [], times: [], switch_mode: "serial", unit: "mm", min_duration: 2, max_duration: 60, _own: false, _rows: [] },
      });
      return this._render();
    }
    if (act === "area-cancel") {
      entry.areas.splice(entry.areas.indexOf(area), 1);
      return this._render();
    }
    if (act === "plant-save") {
      const plant = { ...entry.plantDraft, temperature_table: tableText(entry.plantDraft._rows) };
      delete plant._rows;
      const res = await this._hass.callWS({
        type: "quench/save_plant",
        entry_id: entry.entry_id,
        title: entry.titleDraft ?? entry.title,
        plant,
      });
      entry.plantErrors = res.errors || {};
      entry.plantSaved = res.success;
      if (res.success) return this._reloadSoon();
      return this._render();
    }
    if (act === "area-save") {
      const d = area.draft;
      const payload = {
        switches: d.switches,
        mode: d.mode,
        days: d.days,
        times: d.times.filter(Boolean),
        switch_mode: d.switch_mode,
        unit: d.unit,
        flow_rate: d.flow_rate,
        base_value: d.base_value,
        runs_per_week: d.runs_per_week,
        min_duration: d.min_duration,
        max_duration: d.max_duration,
        area_table: d._own ? tableText(d._rows) : "",
      };
      const res = await this._hass.callWS({
        type: "quench/save_area",
        entry_id: entry.entry_id,
        subentry_id: area.subentry_id,
        title: area.title || "",
        area: payload,
      });
      area.errors = res.errors || {};
      area.saved = res.success;
      if (res.success) return this._reloadSoon();
      return this._render();
    }
    if (act === "area-del") {
      if (!confirm(L.confirmDelete.replace("{name}", area.title))) return;
      await this._hass.callWS({ type: "quench/delete_area", entry_id: entry.entry_id, subentry_id: area.subentry_id });
      return this._reloadSoon();
    }
  }

  _reloadSoon() {
    this._render();
    // L'impianto si ricarica dopo il salvataggio: rileggo la configurazione.
    setTimeout(() => this._load(), 1200);
  }
}

/* ------------------------------------------------------------------ registrazione */

if (!customElements.get("ll-strategy-dashboard-quench")) {
  customElements.define("ll-strategy-dashboard-quench", QuenchDashboardStrategy);
}
if (!customElements.get("quench-admin-card")) {
  customElements.define("quench-admin-card", QuenchAdminCard);
}

window.customStrategies = window.customStrategies || [];
if (!window.customStrategies.some((s) => s.type === "quench")) {
  window.customStrategies.push({
    type: "quench",
    strategyType: "dashboard",
    name: "Quench",
    description: "Irrigation dashboard: indicators, statistics and admin",
    documentationURL: "https://github.com/bonello78/quench",
  });
}
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "quench-admin-card")) {
  window.customCards.push({
    type: "quench-admin-card",
    name: "Quench admin",
    description: "Quench configuration: system, areas, switches, tables",
  });
}

console.info(`%c QUENCH %c ${VERSION} `, "background:#121829;color:#3ee0cf;font-weight:700", "background:#3ee0cf;color:#121829");
