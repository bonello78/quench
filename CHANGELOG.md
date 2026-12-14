# Changelog

## 1.0.0

First stable release. No functional changes from 0.11.1: this is what 0.1 to 0.11 built, tested on last season's data and on a live system.

- **Weekly water balance per area:** the reference temperature (yesterday's max, or the 3 or 7 day mean) goes through a temperature table to a weekly need. Rain, scheduled runs and manual watering are subtracted, and what is left becomes the next run
- **Rain:** daily, weekly and last-24h rain sensors, the forecast from a weather entity, and a choice between the current week and the last 7 days
- **Areas:** each with its own switches in series or in parallel, unit (mm or minutes), flow rate, durations, schedule and optional own table
- **Shadow mode** to run next to an existing setup and compare. **Active mode** waters one area at a time and always turns the switches off, even after an error, a stop or a restart
- **Winter mode** stops every automatism by hand until you turn it off
- **Dashboard** with Indicators, Statistics and Admin views. All the setup is done in the Admin view, in Italian or English. Entity IDs always stay in English
- **Services and events** to drive it from automations: `start_area`, `skip_next`, `stop_all`, `pause`, and run, skip and observation events
- **Security:** audits of the Python code and of the dashboard script on every push and before every release. Releases are made only after the checks pass, and a weekly job verifies the latest one

## 0.11.1

- Entity IDs are now always built from the English names, whatever the language chosen for Quench: `switch.<plant>_winter_mode`, `sensor.<area>_watered_this_week` and so on. Only display names follow the language. Before, an entity created after picking a language got its ID in that language
- If 0.11.0 created the winter mode switch with a translated ID (for example `switch.irrigazione_modalita_inverno`), it is renamed to `..._winter_mode`. An ID you chose yourself is left alone. Other existing entities keep their IDs

## 0.11.0

- New **Winter mode** switch. While it is on, Quench opens no valve and simulates no run, in every area, whatever the mode. It only turns on and off by hand. The dashboard shows a banner on top of Indicators, areas show the decision `winter`, and every skipped scheduled time is logged with that reason
- Manual start, Stop all and the water count keep working. Turning it on closes a scheduled run in progress; a manual run finishes. A pending Skip next waits until winter mode is off
- It survives restarts and fires `quench_winter_mode_changed`, with the user in the logbook
- **Breaking change:** the **Automatic irrigation** switch is gone, replaced by Winter mode with the logic inverted. Automatic irrigation on becomes winter mode off, and off becomes on. Automations, scripts and dashboards that use the old switch stop working: to turn automatic irrigation on, turn winter mode off. Quench opens a repair issue listing where the old switch is still mentioned, and closes it once nothing is left
- The plant status and the "skipped" reason `disabled` are now `winter`

## 0.10.0

- New option in the Admin view: **Rain counted in the balance**. "Current week" works as before (since Monday, or the weekly sensor). "Last 7 days" counts the rain of the last 7 days including today, so a wet weekend still reduces watering early in the week. On last season's data this saved 244 of 2494 minutes on the lawn
- When you switch to the 7-day window, the days before are filled in from the recorder's statistics of the daily rain sensor
- The "Rain this week" sensor is now called "Rain in the balance", because it shows whichever window you picked. The entity ID does not change

## 0.9.5

- CI: the HACS check now runs in full, brands included (the logo lives in the integration's `brand/` folder). No functional changes

## 0.9.4

- CI: a release is created only once Validate and Tests have both passed on the same commit. No functional changes

## 0.9.3

- After **Skip next run**, the area's Decision shows "Skipped by hand" right away instead of waiting for the run, so the dashboard tells you the next run won't happen

## 0.9.2

Security: audits and CI hardening. No functional changes.

- `tools/audit.py` checks the integration's Python code: no dynamic code,
  external processes, network clients, file writes or unpinned requirements
- `tools/audit.mjs` checks the dashboard script: no network calls, storage or
  obfuscation; websocket calls limited to Quench's own admin API; runs it in a
  sandbox and verifies it only defines its two elements and two globals
- Both audits run on every push, with negative self-tests, and before each
  release; a weekly job re-checks the latest release
- Workflows with minimal permissions, third-party actions pinned to commits,
  Dependabot for actions and test dependencies

## 0.9.1

- **Language** setting in the Admin view: automatic (user profile), Italian or
  English. It applies to the dashboard and to Quench entity names, whatever
  the system language. Entity ids don't change

## 0.9.0

Polish before 1.0.

- Icons for every entity, changing with state where it helps (status,
  decision, mode, switches)
- Diagnostics download from the integration page
- Dashboard: buttons and number controls no longer show a meaningless state,
  shorter English labels so tiles don't truncate
- README: screenshots and troubleshooting

## 0.4.1

- Translations: add the area subentry step, so hassfest validation passes again

## 0.4.0

Quench can water on its own.

- **Schedule per area:** days of the week and one or more start times, set in
  the Admin view. With a schedule, runs per week come from it
- **Mode per area:** *shadow* (default) watches and computes; at scheduled
  times it records what it would have given (`quench_shadow_run`). *Active*
  decides and waters at the scheduled times
- **Active mode:** one area at a time through a queue; switches of an area in
  series (each for the full run) or in parallel; HA timers instead of sleeps;
  switches always turned off, even after an error or a stop; a switch going
  unavailable stops the run; after a restart, switches of active areas found
  on are turned off
- **Services:** `quench.start_area` (area device, optional duration),
  `quench.skip_next`, `quench.stop_all`, `quench.pause`
- **Events:** `quench_run_started`, `quench_run_finished`, `quench_skipped`,
  `quench_shadow_run`
- **New entities per area:** next scheduled run, last skip, mode (diagnostic),
  skip next run button. System status now lists the running area and the queue
- Manual start and `start_area` water for real in active mode, dry run in
  shadow mode. Durations never exceed the area's maximum

## 0.3.1

- Admin view: each area lists its linked switches with name, entity id and
  current state, with the add control below
- Devices are registered once at setup, linking areas to the system with
  `via_device_id` where Home Assistant supports it (no more deprecation
  warning on 2026.11)

## 0.3.0

Setup moves to the dashboard.

- The config flow only asks for the system's name
- New **Admin** view (administrators only) with the whole configuration:
  system sensors, thresholds and temperature table edited row by row with a
  preview of today's value; areas added, renamed and deleted, switches picked
  from a list, own table, runs per week, durations; errors shown per field
- The dashboard strategy now builds three views: **Indicators**,
  **Statistics** (30-day history and the comparison with actual runs) and
  **Admin**
- Admin-only websocket API: `quench/get_config`, `quench/save_plant`,
  `quench/save_area`, `quench/delete_area`
- Existing systems keep their configuration: nothing to redo

## 0.2.2

- Optional weekly rain sensor: when set, the week's rain is read from it
  (e.g. the weather station's weekly counter) instead of being summed from
  the daily sensor
- Run length rounds halves up, like JavaScript's Math.round

## 0.2.1

- Area's own temperature table: values are already the area's weekly need,
  so areas with different curves can live in the same system
- Runs per week: each run gives need / runs, never more than what's left
- Optional "rain in the last 24 hours" sensor that skips the run past the
  rain threshold
- Rain forecast now sums the next 24 hourly forecasts, falling back to today's
  daily forecast
- Run length rounded to whole minutes
- HACS installs straight from the repository (no release zip needed)

## 0.2.0

Quench now runs in shadow mode next to your current irrigation.

- Watches the area switches and counts the water actually given (series and
  parallel switches average per switch)
- Weekly balance: reference temperature from recorder statistics, temperature
  table, rain this week from the daily rain sensor, rain forecast from the
  weather entity
- Per-area decision with reason: run length or why it would skip
- Snapshot of Quench's decision when a real run starts, plus the
  `quench_run_observed` event
- Pause now counts down in days
- New option: skip on forecast rain (mm)
- Dashboard strategy `custom:quench` with Irrigation and Comparison views
- Brand images in the integration's `brand/` folder

## 0.1.0

First skeleton release. Nothing gets watered yet.

- Config flow for the system: temperature and rain sensors, weather entity,
  reference temperature, table output, temperature table
- Areas as config subentries, each with its own device
- Entities: status, automatic irrigation, pause; per area watered this week,
  last watering, enabled, manual duration, manual start (dry run)
- State saved across restarts and reloads
