<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.png">
  <img src="docs/logo.png" alt="Quench" width="360">
</picture>

Smart irrigation for Home Assistant that waters on what each area really got:
scheduled runs, rain and manual watering all count toward a weekly need set by
temperature. Multi-zone, own schedule and valves, shadow mode to test safely.

🇮🇹 [Leggi in italiano](README.it.md)

> [!NOTE]
> **Shadow mode.** Every area starts in shadow mode, where Quench **never
> turns a switch on or off**. It watches the area switches (driven by whatever you use today, Node-RED,
> Scheduler, automations), counts the water they give, keeps the weekly
> balance and works out what it would do instead. You can run it next to
> your current setup and compare before trusting it with the valves.

## Screenshots

| Indicators | Statistics | Admin |
|---|---|---|
| ![Indicators](docs/screenshots/indicators.png) | ![Statistics](docs/screenshots/statistics.png) | ![Admin](docs/screenshots/admin.png) |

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
   - **System:** language (automatic, Italian, English) for the dashboard and
     the entity names (entity IDs always stay in English); temperature sensor and reference (yesterday's max, 3 or 7 day
     mean), daily, weekly and last-24h rain sensors, weather entity, rain
     threshold, table output (mm per week, minutes per day, multiplier) and the
     temperature table, edited row by row with a preview of today's value
   - **Areas:** add, rename, delete; mode (shadow or active); schedule (days and
     start times); switches (one area each, in series or in
     parallel), unit (mm or minutes), flow rate, runs per week, minimum and
     maximum run length, optional own table that gives the area's weekly need
     directly

The table works in steps: the row with the highest threshold that doesn't
exceed the temperature wins. Below the first threshold the value is 0.

## Shadow and active

Every area starts in **shadow** mode: Quench never touches its switches, it
watches them, counts the water and, at the scheduled times, records what it
would have given. Switch an area to **active** when you trust it: at the
scheduled times Quench decides and waters, one area at a time.

In active mode the switches are always turned off at the end of a run, after
an error or after `quench.stop_all`; a switch going unavailable stops the run;
after a restart any switch of an active area found on is turned off.

## Services

| Service | What it does |
|---|---|
| `quench.start_area` | Runs an area now (area device, optional minutes). Dry run in shadow mode |
| `quench.skip_next` | The area's next scheduled run won't start |
| `quench.stop_all` | Stops the running run and clears the queue |
| `quench.pause` | Pauses automatic irrigation for N days, 0 resumes |

Events: `quench_run_started`, `quench_run_finished`, `quench_skipped`,
`quench_shadow_run`, `quench_run_observed`.

## How it decides

1. The reference temperature comes from the recorder's daily statistics of
   the temperature sensor (yesterday's max, or the 3 or 7 day mean).
2. The table turns it into the weekly need, converted to each area's unit.
3. The rain and the water already given this week are subtracted. Rain is
   counted since Monday by default, or over the last 7 days if you pick that
   in the Admin view, so a wet weekend still counts early in the week.
4. What's left becomes the run, unless something stops it. The checks go in
   this order: winter mode, pause, area disabled, rain forecast,
   need already covered, run shorter than the minimum. The run is capped at
   the area's maximum duration.

Weekly totals restart on Monday.

## Winter mode

Turn on the **Winter mode** switch when the garden is shut down for the
season. While it is on, Quench opens no valve and simulates no run, in every
area and in both modes. Nothing turns it on or off but you: there is no
temperature or date threshold.

- At each scheduled time every area logs a skip with the reason `winter`, and
  the dashboard shows a banner at the top of Indicators.
- Manual start still works, and so does Stop all. Water given by hand, or by
  another system on a shadow area, is still counted.
- Turning it on stops a scheduled run that is in progress (the water given so
  far is counted). A manual run finishes. Turning it off does not make up for
  the runs that were skipped.
- A pending *Skip next* waits and is used on the first run after winter. The
  pause counter keeps counting but has no effect meanwhile.
- It survives restarts, and fires `quench_winter_mode_changed` with `enabled`.

## Entities

| Device | Entities |
|---|---|
| System | Status, Winter mode, Pause (days), Reference temperature, Table value, Rain in the balance, Rain forecast 24 h |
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
- [x] 0.4 — schedule, active mode (queue, series/parallel, safety), services, events
- [x] 0.9 — polish: icons, diagnostics, screenshots, docs
- [x] 0.10 — rain over the last 7 days
- [x] 0.11 — winter mode
- [x] 1.0 — first stable release
- [ ] Marketplace catalog listing (in review)

## Security

Quench runs inside Home Assistant with its permissions, and its dashboard
script loads in every page of your HA session, so both are checked on every
push and before every release. The Python audit rejects dynamic code,
external processes, network clients, file writes and unpinned dependencies:
Quench only reads entities you pick, switches the valves you assign and saves
its state through HA's own storage. The script audit rejects network calls,
browser storage and obfuscated code, allows websocket calls only to Quench's
admin API, then runs the script in a sandbox to confirm it defines nothing
beyond its dashboard strategy and admin card. Each audit also proves it would
catch a tampered copy.

Dependency updates come from Dependabot: GitHub's own actions are merged
automatically once every required check passes, anything else is reviewed by
hand. The `main` branch refuses force pushes and deletions.

Releases carry no attachments: the Marketplace installs the files of the
release tag. A weekly job checks that the latest tag still points at the
commit it was released from, that nothing was attached afterwards and that
the tagged code still passes both audits.

## Troubleshooting

- **Diagnostics:** Settings → Devices & services → Quench → three dots →
  *Download diagnostics*. Attach the file to issues.
- **Debug log:** same menu → *Enable debug logging*, reproduce, then disable.
- **Dashboard not updating after an upgrade:** hard-reload the browser, or in
  the app use *Settings → Reset frontend cache*.

## License

[MIT](LICENSE)
