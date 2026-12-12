"""Genera strings.json, translations/en.json e translations/it.json."""

import json
import sys
from pathlib import Path

BASE = Path(sys.argv[1])

TABLE_HELP = {
    "it": "Una soglia per riga, nel formato temperatura: valore (es. 24: 20). "
          "Vale la riga con la soglia più alta non superiore alla temperatura; sotto la prima il valore è 0.",
    "en": "One threshold per line, as temperature: value (e.g. 24: 20). "
          "The row with the highest threshold not above the temperature applies; below the first one the value is 0.",
}

T = {
    "it": {
        "plant_title": "Impianto di irrigazione",
        "setup_desc": "Dai un nome all'impianto. Sensori, tabella e aree si configurano poi dalla vista Admin della dashboard Quench.",
        "use_dashboard": "Le aree si aggiungono e si modificano dalla vista Admin della dashboard Quench.",
        "name": "Nome",
        "temp": "Sensore temperatura esterna",
        "rain": "Sensore pioggia giornaliera",
        "weather": "Entità meteo (previsioni)",
        "temp_ref": "Temperatura di riferimento",
        "output": "Output della tabella",
        "table": "Tabella delle temperature",
        "weather_help": "Facoltativa. Serve per saltare il run quando è prevista pioggia.",
        "options_title": "Modifica impianto",
        "area_title": "Area",
        "area_name": "Nome area",
        "switches": "Switch di irrigazione",
        "switch_mode": "Più switch: come si aprono",
        "unit": "Unità di misura",
        "flow_rate": "Portata (mm/h)",
        "flow_rate_help": "Obbligatoria se l'area lavora in mm, o se la tabella dà mm e l'area minuti.",
        "base_value": "Fabbisogno base settimanale",
        "base_value_help": "Solo con tabella a moltiplicatore, nell'unità dell'area.",
        "min_duration": "Durata minima di un run",
        "max_duration": "Durata massima di un run (sicurezza)",
        "add_area": "Aggiungi area",
        "reconf_area": "Modifica area",
        "err_table_format": "Riga non valida: usa temperatura: valore, una per riga.",
        "err_table_empty": "La tabella è vuota.",
        "err_table_duplicate": "La stessa temperatura compare due volte.",
        "err_no_switches": "Scegli almeno uno switch.",
        "err_switch_in_use": "Uno degli switch è già usato in un'altra area.",
        "err_flow_rate_required": "Con questa combinazione di unità serve la portata.",
        "err_base_value_required": "Con la tabella a moltiplicatore serve il fabbisogno base.",
        "err_min_over_max": "La durata minima deve essere inferiore alla massima.",
        "abort_reconf": "Area aggiornata.",
        "ref_max_yesterday": "Massima di ieri",
        "ref_mean_3d": "Media degli ultimi 3 giorni",
        "ref_mean_7d": "Media degli ultimi 7 giorni",
        "out_mm_week": "mm a settimana",
        "out_min_day": "Minuti al giorno",
        "out_multiplier": "Moltiplicatore",
        "mode_parallel": "In parallelo",
        "mode_serial": "In serie",
        "unit_mm": "Millimetri",
        "unit_min": "Minuti",
        "e_status": "Stato",
        "s_idle": "In attesa",
        "s_running": "In irrigazione",
        "s_paused": "In pausa",
        "s_winter": "Inverno",
        "e_week_total": "Irrigato settimana",
        "e_last_run": "Ultima irrigazione",
        "e_winter_mode": "Modalità inverno",
        "e_area_enabled": "Area abilitata",
        "e_pause_days": "Pausa",
        "e_manual_duration": "Durata manuale",
        "e_manual_start": "Avvio manuale",
        "rain_skip": "Soglia pioggia per saltare il run (mm)",
        "rain_skip_help": "Vale per la pioggia delle ultime 24 ore e per quella prevista nelle prossime 24. Con 0 il controllo è spento.",
        "e_ref_temperature": "Temperatura di riferimento",
        "e_table_value": "Valore tabella",
        "e_rain_week": "Pioggia nel bilancio",
        "e_rain_forecast": "Pioggia prevista 24 ore",
        "e_need": "Fabbisogno settimana",
        "e_residual": "Fabbisogno residuo",
        "e_coverage": "Copertura fabbisogno",
        "e_next_run": "Run Quench",
        "e_decision": "Decisione",
        "e_last_run_minutes": "Durata ultimo run",
        "e_compare_minutes": "Quench all'ultimo run",
        "e_compare_reason": "Decisione all'ultimo run",
        "r_run": "Irrigherebbe",
        "r_winter": "Modalità inverno",
        "r_paused": "In pausa",
        "r_area_disabled": "Area disattivata",
        "r_rain_forecast": "Pioggia prevista",
        "r_rain_recent": "Pioggia nelle ultime 24 ore",
        "rain24": "Sensore pioggia ultime 24 ore",
        "rainweek": "Sensore pioggia settimanale",
        "rainweek_help": "Facoltativo. Se c'è, la pioggia della settimana si legge da qui invece di accumularla dal sensore giornaliero.",
        "rain24_help": "Facoltativo. Se supera la soglia di pioggia, il run salta.",
        "area_table": "Tabella propria dell'area",
        "area_table_help": "Facoltativa. Stesso formato della tabella dell'impianto, ma il valore è già il fabbisogno settimanale dell'area (mm o minuti). Se c'è, sostituisce quella dell'impianto.",
        "runs": "Erogazioni a settimana",
        "runs_help": "Facoltativo. Ogni run dà fabbisogno / erogazioni, mai più del residuo. Vuoto: un run dà tutto il residuo.",
        "r_covered": "Fabbisogno già coperto",
        "r_below_min": "Sotto la durata minima",
        "r_no_data": "Dati insufficienti",
        "r_skip_next": "Salto richiesto a mano",
        "e_next_scheduled": "Prossimo run in programma",
        "e_last_skip": "Ultimo salto",
        "e_mode": "Modalità",
        "m_shadow": "Ombra",
        "m_active": "Attiva",
        "e_skip_next": "Salta il prossimo run",
        "svc_start": "Avvia area",
        "svc_start_d": "Avvia un run sull'area. In modalità ombra è una prova a vuoto.",
        "svc_area": "Area",
        "svc_area_d": "Il dispositivo dell'area Quench.",
        "svc_dur": "Durata",
        "svc_dur_d": "Minuti. Se manca vale la durata manuale dell'area. Mai oltre la durata massima.",
        "svc_skip": "Salta il prossimo run",
        "svc_skip_d": "Il prossimo run in programma dell'area non parte.",
        "svc_stop": "Ferma tutto",
        "svc_stop_d": "Interrompe il run in corso e svuota la coda, in tutti gli impianti.",
        "svc_pause": "Pausa",
        "svc_pause_d": "Sospende l'irrigazione automatica per il numero di giorni indicato. 0 la riprende.",
        "issue_legacy_title": "Lo switch «Irrigazione automatica» non esiste più",
        "issue_legacy_d": "Dalla 0.11 Quench ha la «Modalità inverno» al posto di «Irrigazione automatica», e la logica è invertita: accendere l'automatica equivale a spegnere l'inverno. Lo switch vecchio ({entity_id}) è ancora citato in: {files}. Punta quei riferimenti al nuovo switch Modalità inverno. Questo avviso si chiude da solo quando non ne restano.",
        "svc_days": "Giorni",
        "exc_unknown_area": "Area Quench non trovata: {area}",
    },
    "en": {
        "plant_title": "Irrigation system",
        "setup_desc": "Name the system. Sensors, table and areas are set up afterwards from the Admin view of the Quench dashboard.",
        "use_dashboard": "Areas are added and edited from the Admin view of the Quench dashboard.",
        "name": "Name",
        "temp": "Outdoor temperature sensor",
        "rain": "Daily rain sensor",
        "weather": "Weather entity (forecast)",
        "temp_ref": "Reference temperature",
        "output": "Table output",
        "table": "Temperature table",
        "weather_help": "Optional. Used to skip a run when rain is forecast.",
        "options_title": "Edit system",
        "area_title": "Area",
        "area_name": "Area name",
        "switches": "Irrigation switches",
        "switch_mode": "Multiple switches: how they open",
        "unit": "Unit of measurement",
        "flow_rate": "Flow rate (mm/h)",
        "flow_rate_help": "Required if the area works in mm, or if the table gives mm and the area minutes.",
        "base_value": "Weekly base need",
        "base_value_help": "Only with a multiplier table, in the area's unit.",
        "min_duration": "Minimum run duration",
        "max_duration": "Maximum run duration (safety)",
        "add_area": "Add area",
        "reconf_area": "Edit area",
        "err_table_format": "Invalid line: use temperature: value, one per line.",
        "err_table_empty": "The table is empty.",
        "err_table_duplicate": "The same temperature appears twice.",
        "err_no_switches": "Pick at least one switch.",
        "err_switch_in_use": "One of the switches is already used by another area.",
        "err_flow_rate_required": "This unit combination needs the flow rate.",
        "err_base_value_required": "A multiplier table needs the base need.",
        "err_min_over_max": "Minimum duration must be lower than the maximum.",
        "abort_reconf": "Area updated.",
        "ref_max_yesterday": "Yesterday's maximum",
        "ref_mean_3d": "Mean of the last 3 days",
        "ref_mean_7d": "Mean of the last 7 days",
        "out_mm_week": "mm per week",
        "out_min_day": "Minutes per day",
        "out_multiplier": "Multiplier",
        "mode_parallel": "In parallel",
        "mode_serial": "In series",
        "unit_mm": "Millimetres",
        "unit_min": "Minutes",
        "e_status": "Status",
        "s_idle": "Idle",
        "s_running": "Watering",
        "s_paused": "Paused",
        "s_winter": "Winter",
        "e_week_total": "Watered this week",
        "e_last_run": "Last watering",
        "e_winter_mode": "Winter mode",
        "e_area_enabled": "Area enabled",
        "e_pause_days": "Pause",
        "e_manual_duration": "Manual duration",
        "e_manual_start": "Manual start",
        "rain_skip": "Rain threshold to skip the run (mm)",
        "rain_skip_help": "Applies to rain in the last 24 hours and rain forecast for the next 24. 0 turns the check off.",
        "e_ref_temperature": "Reference temperature",
        "e_table_value": "Table value",
        "e_rain_week": "Rain in the balance",
        "e_rain_forecast": "Rain forecast 24 h",
        "e_need": "Weekly need",
        "e_residual": "Remaining need",
        "e_coverage": "Need covered",
        "e_next_run": "Quench run",
        "e_decision": "Decision",
        "e_last_run_minutes": "Last run duration",
        "e_compare_minutes": "Quench at last run",
        "e_compare_reason": "Decision at last run",
        "r_run": "Would water",
        "r_winter": "Winter mode",
        "r_paused": "Paused",
        "r_area_disabled": "Area disabled",
        "r_rain_forecast": "Rain forecast",
        "r_rain_recent": "Rain in the last 24 hours",
        "rain24": "Rain in the last 24 hours sensor",
        "rainweek": "Weekly rain sensor",
        "rainweek_help": "Optional. When set, the week's rain is read from it instead of being summed from the daily sensor.",
        "rain24_help": "Optional. If it reaches the rain threshold, the run is skipped.",
        "area_table": "Area's own table",
        "area_table_help": "Optional. Same format as the system table, but the value is already the area's weekly need (mm or minutes). When set, it replaces the system table.",
        "runs": "Runs per week",
        "runs_help": "Optional. Each run gives need / runs, never more than what's left. Empty: one run gives everything that's left.",
        "r_covered": "Need already covered",
        "r_below_min": "Below minimum duration",
        "r_no_data": "Not enough data",
        "r_skip_next": "Skipped by hand",
        "e_next_scheduled": "Next scheduled run",
        "e_last_skip": "Last skip",
        "e_mode": "Mode",
        "m_shadow": "Shadow",
        "m_active": "Active",
        "e_skip_next": "Skip next run",
        "svc_start": "Start area",
        "svc_start_d": "Starts a run on the area. In shadow mode it's a dry run.",
        "svc_area": "Area",
        "svc_area_d": "The Quench area device.",
        "svc_dur": "Duration",
        "svc_dur_d": "Minutes. Defaults to the area's manual duration. Never beyond the maximum duration.",
        "svc_skip": "Skip next run",
        "svc_skip_d": "The area's next scheduled run won't start.",
        "svc_stop": "Stop all",
        "svc_stop_d": "Stops the running run and clears the queue, in every system.",
        "svc_pause": "Pause",
        "svc_pause_d": "Pauses automatic irrigation for the given number of days. 0 resumes it.",
        "issue_legacy_title": "The \"Automatic irrigation\" switch is gone",
        "issue_legacy_d": "Since 0.11 Quench has \"Winter mode\" instead of \"Automatic irrigation\", with the logic inverted: turning automatic irrigation on is the same as turning winter mode off. The old switch ({entity_id}) is still mentioned in: {files}. Point those references to the new winter mode switch. This notice closes by itself once none are left.",
        "svc_days": "Days",
        "exc_unknown_area": "Quench area not found: {area}",
    },
}

REASONS = ["run", "winter", "paused", "area_disabled", "rain_recent", "rain_forecast", "skip_next", "covered", "below_min", "no_data"]
ERRORS = ["table_format", "table_empty", "table_duplicate"]
AREA_ERRORS = ["table_format", "table_empty", "table_duplicate", "no_switches", "switch_in_use", "flow_rate_required", "base_value_required", "min_over_max"]


def build(lang: str) -> dict:
    t = T[lang]
    plant_fields = {
        "temperature_sensor": t["temp"],
        "rain_sensor": t["rain"],
        "rain_24h_sensor": t["rain24"],
        "rain_week_sensor": t["rainweek"],
        "weather_entity": t["weather"],
        "rain_skip_threshold": t["rain_skip"],
        "temperature_reference": t["temp_ref"],
        "table_output": t["output"],
        "temperature_table": t["table"],
    }
    plant_desc = {"rain_24h_sensor": t["rain24_help"], "rain_week_sensor": t["rainweek_help"], "weather_entity": t["weather_help"], "rain_skip_threshold": t["rain_skip_help"], "temperature_table": TABLE_HELP[lang]}
    area_fields = {
        "name": t["area_name"],
        "switches": t["switches"],
        "switch_mode": t["switch_mode"],
        "unit": t["unit"],
        "flow_rate": t["flow_rate"],
        "base_value": t["base_value"],
        "area_table": t["area_table"],
        "runs_per_week": t["runs"],
        "min_duration": t["min_duration"],
        "max_duration": t["max_duration"],
    }
    area_desc = {
        "flow_rate": t["flow_rate_help"],
        "base_value": t["base_value_help"],
        "area_table": t["area_table_help"],
        "runs_per_week": t["runs_help"],
    }
    area_step = {"data": area_fields, "data_description": area_desc}

    return {
        "config": {
            "step": {
                "user": {
                    "title": t["plant_title"],
                    "description": t["setup_desc"],
                    "data": {"name": t["name"]},
                }
            },
        },
        "config_subentries": {
            "area": {
                "entry_type": t["area_title"],
                "initiate_flow": {"user": t["add_area"]},
                "step": {"user": {"title": t["add_area"], "description": t["use_dashboard"]}},
                "abort": {"use_dashboard": t["use_dashboard"]},
            }
        },
        "selector": {
            "temperature_reference": {
                "options": {k: t[f"ref_{k}"] for k in ["max_yesterday", "mean_3d", "mean_7d"]}
            },
            "table_output": {
                "options": {k: t[f"out_{k}"] for k in ["mm_week", "min_day", "multiplier"]}
            },
            "switch_mode": {"options": {k: t[f"mode_{k}"] for k in ["parallel", "serial"]}},
            "unit": {"options": {k: t[f"unit_{k}"] for k in ["mm", "min"]}},
        },
        "entity": {
            "sensor": {
                "status": {
                    "name": t["e_status"],
                    "state": {s: t[f"s_{s}"] for s in ["idle", "running", "paused", "winter"]},
                },
                "week_total": {"name": t["e_week_total"]},
                "last_run": {"name": t["e_last_run"]},
                **{k: {"name": t[f"e_{k}"]} for k in [
                    "ref_temperature", "table_value", "rain_week", "rain_forecast", "need",
                    "residual", "coverage", "next_run", "last_run_minutes", "compare_minutes",
                ]},
                **{k: {"name": t[f"e_{k}"], "state": {r: t[f"r_{r}"] for r in REASONS}}
                   for k in ["decision", "compare_reason", "last_skip"]},
                "next_scheduled": {"name": t["e_next_scheduled"]},
                "mode": {"name": t["e_mode"], "state": {"shadow": t["m_shadow"], "active": t["m_active"]}},
            },
            "switch": {
                "winter_mode": {"name": t["e_winter_mode"]},
                "area_enabled": {"name": t["e_area_enabled"]},
            },
            "number": {
                "pause_days": {"name": t["e_pause_days"]},
                "manual_duration": {"name": t["e_manual_duration"]},
            },
            "button": {
                "manual_start": {"name": t["e_manual_start"]},
                "skip_next": {"name": t["e_skip_next"]},
            },
        },
        "services": {
            "start_area": {
                "name": t["svc_start"], "description": t["svc_start_d"],
                "fields": {
                    "area": {"name": t["svc_area"], "description": t["svc_area_d"]},
                    "duration": {"name": t["svc_dur"], "description": t["svc_dur_d"]},
                },
            },
            "skip_next": {
                "name": t["svc_skip"], "description": t["svc_skip_d"],
                "fields": {"area": {"name": t["svc_area"], "description": t["svc_area_d"]}},
            },
            "stop_all": {"name": t["svc_stop"], "description": t["svc_stop_d"]},
            "pause": {
                "name": t["svc_pause"], "description": t["svc_pause_d"],
                "fields": {"days": {"name": t["svc_days"], "description": t["svc_pause_d"]}},
            },
        },
        "exceptions": {"unknown_area": {"message": t["exc_unknown_area"]}},
        "issues": {
            "legacy_switch": {"title": t["issue_legacy_title"], "description": t["issue_legacy_d"]}
        },
    }


CHECK = "--check" in sys.argv
stale: list[str] = []


def dump(path: Path, data: dict) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if CHECK:
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(str(path))
        return
    path.write_text(text, encoding="utf-8")


dump(BASE / "strings.json", build("en"))
dump(BASE / "translations" / "en.json", build("en"))
dump(BASE / "translations" / "it.json", build("it"))

if stale:
    sys.exit("Traduzioni non allineate, rigenera con tools/gen_translations.py: " + ", ".join(stale))
print("ok")
