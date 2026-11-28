<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Multi-zone irrigation for Home Assistant. Each zone gets watered based on how
hot it has been, how much it rained and how much you already gave it, with its
own valves, units and limits.

🇮🇹 [Leggi in italiano](README.it.md)

> [!WARNING]
> **0.1.0 is a skeleton release.** Setup, entities and state persistence are
> in place, but Quench **never turns a switch on** yet. The manual start
> button does a dry run: it writes to the log and fires `quench_dry_run`.
> Watering logic, scheduling and services land in the next releases.

## Installation

### HACS

1. HACS → three-dot menu → **Custom repositories**.
2. Add `https://github.com/bonello78/quench`, category **Integration**.
3. Install **Quench** and restart Home Assistant.

### Manual

Copy `custom_components/quench` into `/config/custom_components/` and restart.

## Setup

**Settings → Devices & services → Add integration → Quench.** Then use
**Add area** on the integration page, once per zone.

### System

| Field | Notes |
|---|---|
| Outdoor temperature sensor | `device_class: temperature` |
| Daily rain sensor | `device_class: precipitation` |
| Weather entity | optional, for the forecast |
| Reference temperature | yesterday's max, 3-day mean, 7-day mean |
| Table output | mm per week, minutes per day, multiplier |
| Temperature table | one threshold per line, e.g. `24: 20` |

The table works in steps: the row with the highest threshold that doesn't
exceed the temperature wins. Below the first threshold the value is 0.

```text
10: 0
18: 10
24: 20
30: 30
```

### Area

- one or more switches, opened **in series** or **in parallel**
- unit: **mm** or **minutes**
- flow rate in mm/h
- weekly base need (multiplier table only)
- minimum and maximum run duration

A switch can belong to one area only. The flow rate is required when the area
works in mm, or when the table gives mm and the area works in minutes.

## Entities

| Device | Entity |
|---|---|
| System | Status, Automatic irrigation, Pause (days) |
| Each area | Watered this week, Last watering, Area enabled, Manual duration, Manual start |

## Roadmap

- [x] 0.1 — setup, areas, entities, persistence
- [ ] 0.2 — water balance, temperature table, rain, guards, queue, safety
- [ ] 0.3 — built-in scheduler, services, events
- [ ] 1.0 — HACS default listing, brand icon

## License

[MIT](LICENSE)
