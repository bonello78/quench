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

1. **Settings → Devices & services → Add integration → Quench**, and give the
   system a name. That's the only step there.
2. Create the dashboard (below) and open its **Admin** view. Everything else is
   configured from there and can be changed at any time:
   - **System:** temperature sensor and reference (yesterday's max, 3 or 7 day
     mean), daily, weekly and last-24h rain sensors, weather entity, rain
     threshold, table output (mm per week, minutes per day, multiplier) and the
     temperature table, edited row by row with a preview of today's value
   - **Areas:** add, rename, delete; switches (one area each, in series or in
     parallel), unit (mm or minutes), flow rate, runs per week, minimum and
     maximum run length, optional own table that gives the area's weekly need
     directly

The table works in steps: the row with the highest threshold that doesn't
exceed the temperature wins. Below the first threshold the value is 0.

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

One dashboard, three views, built from your areas and updated on its own:

| View | Who | What |
|---|---|---|
| **Indicators** | everyone | system status and controls, one section per area: need covered, watered, rain, need, last watering, Quench's run and decision, manual start |
| **Statistics** | everyone | 30-day history of watered vs need, coverage, temperature and rain; the comparison between each actual run and Quench's call |
| **Admin** | administrators | the whole configuration |

To create it: **Settings → Dashboards → Add dashboard → New dashboard from
scratch**, open it, **Edit → three dots → Raw configuration editor**, and
replace everything with:

```yaml
strategy:
  type: custom:quench
```

## Roadmap

- [x] 0.1 — setup, areas, entities, persistence
- [x] 0.2 — shadow mode, water balance, rain, decision, dashboard strategy
- [x] 0.3 — dashboard with Indicators, Statistics and Admin views; setup moved out of the config flow
- [ ] 0.4 — built-in scheduler, services, events
- [ ] 0.5 — active mode: queue, series/parallel, safety
- [ ] 1.0 — HACS default listing

## License

[MIT](LICENSE)
