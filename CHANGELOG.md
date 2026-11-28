# Changelog

## 0.1.0

First skeleton release. Nothing gets watered yet.

- Config flow for the system: temperature and rain sensors, weather entity,
  reference temperature, table output, temperature table
- Areas as config subentries, each with its own device
- Entities: status, automatic irrigation, pause; per area watered this week,
  last watering, enabled, manual duration, manual start (dry run)
- State saved across restarts and reloads
