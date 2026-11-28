/*
 * Quench – strategia di dashboard.
 *
 * Uso: crea una dashboard vuota e nell'editor di configurazione grezza scrivi
 *   strategy:
 *     type: custom:quench
 *
 * Le viste si rigenerano da sole a ogni apertura: aree aggiunte o tolte
 * compaiono senza toccare la dashboard. Solo card native di Home Assistant.
 */

const LABELS = {
  it: {
    plant: "Impianto",
    irrigation: "Irrigazione",
    compare: "Confronto",
    status: "Stato",
    master: "Irrigazione automatica",
    pause: "Pausa",
    refTemp: "Temperatura di riferimento",
    tableValue: "Valore tabella",
    rainWeek: "Pioggia W",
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
    trend: "Ultimi 7 giorni",
    shadow:
      "**Modalità ombra.** Quench non comanda le valvole: osserva gli switch e calcola cosa farebbe. " +
      "Qui confronti, per ogni area, l'ultimo run reale con la decisione che Quench aveva in quel momento.",
    empty: "Nessun impianto Quench configurato. Aggiungi l'integrazione da Impostazioni → Dispositivi e servizi.",
  },
  en: {
    plant: "System",
    irrigation: "Irrigation",
    compare: "Comparison",
    status: "Status",
    master: "Automatic irrigation",
    pause: "Pause",
    refTemp: "Reference temperature",
    tableValue: "Table value",
    rainWeek: "Rain this week",
    rainForecast: "Rain forecast",
    coverage: "Need covered",
    irrigated: "Watered this week",
    need: "Weekly need",
    residual: "Still missing",
    lastRun: "Last watering",
    nextRun: "Quench run",
    decision: "Decision",
    enabled: "Area enabled",
    manualDuration: "Manual duration",
    manualStart: "Manual start",
    realRun: "Actual run",
    quenchRun: "Quench would have given",
    quenchReason: "Quench decision",
    trend: "Last 7 days",
    shadow:
      "**Shadow mode.** Quench doesn't drive the valves: it watches the switches and works out what it would do. " +
      "Here you compare, per area, the last actual run with the decision Quench had at that moment.",
    empty: "No Quench system configured. Add the integration from Settings → Devices & services.",
  },
};

const t = (hass) => LABELS[(hass.locale?.language || hass.language || "en").startsWith("it") ? "it" : "en"];

function collect(hass) {
  const byDevice = {};
  for (const ent of Object.values(hass.entities || {})) {
    if (ent.platform !== "quench" || !ent.device_id || !ent.translation_key) continue;
    (byDevice[ent.device_id] ||= {})[ent.translation_key] = ent.entity_id;
  }
  const devices = hass.devices || {};
  const plants = Object.keys(byDevice)
    .filter((id) => devices[id] && !devices[id].via_device_id)
    .map((id) => ({
      id,
      name: devices[id].name_by_user || devices[id].name,
      e: byDevice[id],
      areas: Object.keys(byDevice)
        .filter((aid) => devices[aid]?.via_device_id === id)
        .map((aid) => ({ id: aid, name: devices[aid].name_by_user || devices[aid].name, e: byDevice[aid] }))
        .sort((a, b) => a.name.localeCompare(b.name)),
    }));
  return plants;
}

const tile = (entity, name, extra = {}) => (entity ? [{ type: "tile", entity, name, ...extra }] : []);
const third = { grid_options: { columns: 4 }, vertical: true };
const half = { grid_options: { columns: 6 } };

function plantSection(p, L) {
  const e = p.e;
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: p.name, heading_style: "title", icon: "mdi:water" },
      ...tile(e.status, L.status, half),
      ...tile(e.master, L.master, half),
      ...tile(e.ref_temperature, L.refTemp, half),
      ...tile(e.table_value, L.tableValue, half),
      ...tile(e.rain_week, L.rainWeek, half),
      ...tile(e.rain_forecast, L.rainForecast, half),
      ...tile(e.pause_days, L.pause, { features: [{ type: "numeric-input", style: "buttons" }] }),
    ],
  };
}

function areaSection(a, plant, L) {
  const e = a.e;
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: a.name, heading_style: "title", icon: "mdi:sprinkler-variant" },
      ...tile(e.coverage, L.coverage, {
        color: "green",
        features: [{ type: "bar-gauge" }],
        features_position: "inline",
      }),
      ...tile(e.week_total, L.irrigated, { ...third, color: "teal", icon: "mdi:sprinkler" }),
      ...tile(plant.e.rain_week, L.rainWeek, { ...third, color: "cyan" }),
      ...tile(e.need, L.need, { ...third, icon: "mdi:bullseye-arrow" }),
      ...tile(e.last_run, L.lastRun, { ...half, icon: "mdi:history" }),
      ...tile(e.residual, L.residual, half),
      ...tile(e.next_run, L.nextRun, { ...half, icon: "mdi:calendar-clock", color: "blue" }),
      ...tile(e.decision, L.decision, { ...half, icon: "mdi:skip-next", color: "amber" }),
      ...tile(e.area_enabled, L.enabled, half),
      ...tile(e.manual_start, L.manualStart, {
        ...half,
        icon: "mdi:play-circle-outline",
        tap_action: { action: "perform-action", perform_action: "button.press", target: { entity_id: e.manual_start } },
      }),
      ...tile(e.manual_duration, L.manualDuration, { features: [{ type: "numeric-input", style: "buttons" }] }),
    ],
  };
}

function compareSection(a, L) {
  const e = a.e;
  const trend = [e.last_run_minutes, e.compare_minutes].filter(Boolean);
  return {
    type: "grid",
    cards: [
      { type: "heading", heading: a.name, heading_style: "title", icon: "mdi:compare-horizontal" },
      ...tile(e.last_run, L.lastRun),
      ...tile(e.last_run_minutes, L.realRun, { ...half, color: "teal" }),
      ...tile(e.compare_minutes, L.quenchRun, { ...half, color: "blue" }),
      ...tile(e.compare_reason, L.quenchReason, { icon: "mdi:head-cog-outline" }),
      ...(trend.length
        ? [{ type: "history-graph", title: L.trend, hours_to_show: 168, entities: trend }]
        : []),
    ],
  };
}

class QuenchDashboardStrategy extends HTMLElement {
  static async generate(config, hass) {
    const L = t(hass);
    const plants = collect(hass);
    if (!plants.length) {
      return { views: [{ title: "Quench", cards: [{ type: "markdown", content: L.empty }] }] };
    }
    const views = [];
    for (const p of plants) {
      const suffix = plants.length > 1 ? ` · ${p.name}` : "";
      views.push({
        title: L.irrigation + suffix,
        path: `irrigation-${p.id}`,
        icon: "mdi:sprinkler-variant",
        type: "sections",
        max_columns: 4,
        sections: [plantSection(p, L), ...p.areas.map((a) => areaSection(a, p, L))],
      });
      views.push({
        title: L.compare + suffix,
        path: `compare-${p.id}`,
        icon: "mdi:compare-horizontal",
        type: "sections",
        max_columns: 4,
        header: { card: { type: "markdown", text_only: true, content: L.shadow } },
        sections: p.areas.map((a) => compareSection(a, L)),
      });
    }
    return { title: "Quench", views };
  }
}

if (!customElements.get("ll-strategy-dashboard-quench")) {
  customElements.define("ll-strategy-dashboard-quench", QuenchDashboardStrategy);
}

window.customStrategies = window.customStrategies || [];
if (!window.customStrategies.some((s) => s.type === "quench")) {
  window.customStrategies.push({
    type: "quench",
    strategyType: "dashboard",
    name: "Quench",
    description: "Irrigation dashboard generated from your Quench areas",
    documentationURL: "https://github.com/bonello78/quench",
  });
}
