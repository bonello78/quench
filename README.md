<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Multi-zone irrigation for Home Assistant. Each zone gets watered based on how
hot it has been, how much it rained and how much you already gave it, with its
own valves, units and limits.

🇮🇹 [Leggi in italiano](README.it.md)

> [!NOTE]
> **Shadow mode.** Up to 0.3 Quench **never turns a switch on or off**. It
> watches the area switches (driven by whatever you use today, Node-RED,
> Scheduler, automations), counts the water they give, keeps the weekly
> balance and works out what it would do instead. You can run it next to
> your current setup and compare before trusting it with the valves.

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
| Rain in the last 24 hours | optional sensor, skips the run past the threshold |
| Skip on rain | mm (last 24 h or forecast for the next 24 h) that skip the run, 0 turns it off |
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
- optional own temperature table, giving the area's weekly need directly
- optional runs per week: each run gives need / runs, capped at what's left
- unit: **mm** or **minutes**
- flow rate in mm/h
- weekly base need (multiplier table only)
- minimum and maximum run duration

A switch can belong to one area only. The flow rate is required when the area
works in mm, or when the table gives mm and the area works in minutes.

## How it decides

1. The reference temperature comes from the recorder's daily statistics of
   the temperature sensor (yesterday's max, or the 3 or 7 day mean).
2. The table turns it into the weekly need, converted to each area's unit.
3. Rain this week and the water already given are subtracted.
4. What's left becomes the run, unless something stops it. The checks go in
   this order: automatic irrigation off, pause, area disabled, rain forecast,
   need already covered, run shorter than the minimum. The run is capped at
   the area's maximum duration.

Weekly totals restart on Monday.

## Entities

| Device | Entities |
|---|---|
| System | Status, Automatic irrigation, Pause (days), Reference temperature, Table value, Rain this week, Rain forecast today |
| Each area | Watered this week, Weekly need, Remaining need, Need covered, Quench run, Decision, Last watering, Last run duration, Quench at last run, Decision at last run, Area enabled, Manual duration, Manual start |

When a real run starts, Quench stores the decision it had at that moment
(*Quench at last run*), so you can line it up against what actually happened.
It also fires `quench_run_observed` when the run ends.

## Dashboard

Quench ships a dashboard strategy that builds the views from your areas,
using built-in cards only.

1. **Settings → Dashboards → Add dashboard → New dashboard from scratch.**
2. Open it, then **Edit → three dots → Raw configuration editor**, and replace
   everything with:

   ```yaml
   strategy:
     type: custom:quench
   ```

You get an **Irrigation** view (system plus one section per area) and a
**Comparison** view that puts each area's last real run next to Quench's call.
Add or remove an area and the dashboard follows.

## Roadmap

- [x] 0.1 — setup, areas, entities, persistence
- [x] 0.2 — shadow mode, water balance, rain, decision, dashboard strategy
- [ ] 0.3 — built-in scheduler, services, events
- [ ] 0.4 — active mode: queue, series/parallel, safety
- [ ] 1.0 — HACS default listing

## License

[MIT](LICENSE)
