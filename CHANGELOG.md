# Changelog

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
