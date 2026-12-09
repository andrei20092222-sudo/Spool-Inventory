<p align="center"><img src="docs/images/icon.png" width="96" alt=""></p>

# Spool Inventory for Home Assistant

A local filament inventory for 3D printing, built as a Home Assistant custom integration.
No cloud, no extra server, no account. It adds a **Filament** entry to the sidebar, and every spool also
becomes a device with a sensor (grams left) for automations and dashboards.

<a href="https://ko-fi.com/mariusandreimihalache"><img src="docs/images/kofi.png" width="200" alt="Support me on Ko-fi"></a>

![Overview](docs/images/overview.png)

> **Made with AI.** I built this together with [Claude](https://claude.ai), an AI assistant made by Anthropic.
> Claude wrote the code; I decided what it should do and tested it on my own setup.
> Details in [How this was made](#how-this-was-made).

## Features

- **Inventory**: every spool with vendor, material, color, remaining grams, price, location, notes.
  Table or card view, search and filters, edit remaining grams in place.
- **Catalog**: pick vendor, material and color from a built-in catalog (the whole
  Open Filament Database: about 150 brands, 14,700 colors), or add your own custom entries. Prusament refills (900 g) are supported.
- **What fits?**: type the grams a print needs and see which spools have enough, by material and color.
- **Automatic subtraction (beta, off by default)**: with a PrusaLink or OctoPrint printer in Home Assistant, the grams of a print are subtracted from the spool loaded in that printer by themselves.
- **Weigh session**: step through your spools, type the scale reading, press Enter. Warns about
  implausible readings.
- **Loaded in printer**, **Used in printer** (subtract a print's grams from the loaded spool),
  **reorder list** with a "bought another" button, **archive** for finished spools.
- **By color** (one row per color family, tap to see its spools whatever the material) and **By location** views, plus a **value of filament left** card with your currency.
- **Low and empty alerts**: notifications and events for automations.
- **Printer tab**: printers, maintenance tasks with intervals and overdue alerts, parts and consumables
  (nozzles, sheets, IPA, wipes...) with low-stock warnings and a shared shopping list.
- **Price tab**: work out what a print costs (filament from your own spools' real price per gram, electricity, machine wear, your time, extras, failed prints) and what to ask for it. Save quotes per customer.
- **History** of every change, with "Set back to" for wrong entries; **undo** after deleting.
- **Backups**: download or restore JSON, CSV export, automatic daily and pre-upgrade copies.
- Works on phones (cards layout) and in dark mode. Visible to every HA user; only admins can change data.

| Add a spool | Weigh session |
|---|---|
| ![Add spool](docs/images/add_spool.png) | ![Weigh session](docs/images/weigh_session.png) |

| Printer tab | History |
|---|---|
| ![Printer](docs/images/printer.png) | ![History](docs/images/history.png) |

| Locations | Price calculator |
|---|---|
| ![Locations](docs/images/locations.png) | ![Price calculator](docs/images/price.png) |

| Phone: spools | Phone: price calculator |
|---|---|
| ![Phone](docs/images/phone_cards.png) | ![Phone price](docs/images/phone_price.png) |

## Requirements

Home Assistant 2026.9 or newer. Developed and tested on a Raspberry Pi installation.

## Printers and limits

The inventory itself (spools, weighing, "What fits?", history, backups) does not depend on any printer.
Only the optional automatic subtraction needs one, and it has some limits for now:

- **Tested on one printer only:** a Prusa Core One+ with PrusaLink. I don't own another modern printer, so
  I could not try anything else. Other printers with a Buddy board and PrusaLink (MK4S, MK3.9S, Core One L, XL)
  use the same interface, so they should work, but this is untested. Reports are welcome, good or bad.
- **Needs the official PrusaLink or OctoPrint integration** of Home Assistant, set up and working.
- **Two printers:** with more than one printer in the Printer tab, *Load* asks which printer the spool goes into
  (a printer holds one spool at a time). In Settings you link each printer of Home Assistant to a printer of the
  Printer tab, and a print takes its grams from the spool loaded in that printer.
- **One material per print:** MMU and multi-tool setups (XL with several tools, INDX) are not supported yet.
  Such a print is recognized, you get a notification, and nothing is subtracted.
- **OctoPrint (older printers like the MK3S+):** supported through Home Assistant's OctoPrint integration, but
  the file has to be uploaded to OctoPrint (not started from the printer's SD card). The grams are read from the
  slicer's comment at the end of the G-code, with OctoPrint's own length estimate as the fallback. OctoPrint reports
  "operational" after both a finished and a cancelled print, so the progress tells them apart. **Beta, tested only
  with simulated data so far**, real reports are welcome. Old printers with PrusaLink on a Raspberry Pi Zero still
  do not work with the Home Assistant PrusaLink integration.
- **Prints started from the USB stick:** on my Core One+ the printer does not give out the file (or its filament numbers)
  while it is printing it. The grams are then read when the print ends (or is cancelled). That worked correctly in my
  tests, and you only get a notification if reading the file fails at the end too.
- **It is an estimate:** the number comes from the slicer, so weigh the spool now and then.

## Installation

### HACS (custom repository)

Repository: https://github.com/andrei20092222-sudo/Spool-Inventory

1. HACS > three-dot menu > **Custom repositories**.
2. Add `https://github.com/andrei20092222-sudo/Spool-Inventory`, category **Integration**.
3. Download **Spool Inventory**, then restart Home Assistant.

### Manual

Copy `custom_components/spool_inventory` into `/config/custom_components/` and restart Home Assistant.

### Setup

Settings > Devices & services > **Add integration** > **Spool Inventory**. Then reload the browser page so
the **Filament** sidebar entry appears. Updating keeps your data.

## Using the panel

- **Add spool**: *From catalog* (vendor, material, product line, color; color code, spool size and
  empty-spool weight are filled in) or *Custom*. Choose the starting amount: new full spool, known grams
  left, or scale reading including the spool. **More fields** holds price, location and notes.
- **Row buttons**: loaded in printer, reorder, bought another (reorder list only), weigh, use filament,
  and a "..." menu with edit, history, duplicate, archive, delete. The same buttons are in the By location view and under each color in By color.
- **What fits?** (toolbar): pick a material (and color), type the grams the print needs, and get the spools with enough
  filament left. The lists only show what you own, and colors are grouped into families (all greens together, all greys together).
- **Automatic subtraction (beta)**: stays in beta for now while I keep testing it on real prints. It needs the official PrusaLink or OctoPrint integration already set up in Home Assistant. Switch it
  on in Settings. When a print starts, the filament estimate is read from the print file; when it finishes, it is
  subtracted from the spool marked as loaded. If a print is cancelled or fails, the share printed so far is subtracted.
  It is the slicer's estimate, so it is shown as "auto" in the history, can be undone with "Set back to", and weighing
  the spool always corrects it. Exactly one spool must be loaded per printer. Off by default.
- **Unload clears the loaded spool (optional)**: when the printer reports no filament, no spool is marked as loaded any more, so you choose the spool each time you load one. Off by default.
- **Sections**: *Filament*, *Printer* and *Price* are buttons in the blue bar. *Filament* keeps the Spools, By color, By location, Archive and History tabs.
- **Price tab**: pick a machine (price, service costs, working life and power use are set once under *Machines…*), pick the spool or spools used (the price per kg comes from the spool; you can overwrite it), type the weight, printing time (hours and minutes in two boxes), preparation and post-processing minutes and any extras. You get the cost, a suggested price (cost plus a markup, a smaller one above a limit that you set) and a fixed-markup price. Type the price you ask to see your profit, save the quote and open it again later. The customer box offers the names from your own customer list (*List…* to add, rename or remove). Rates (electricity, your hourly time, failure allowance, markups) are under *Rates*. They start at zero, so set them first. Everything stays in your own data; nothing is sent anywhere.
- **Weigh session** (toolbar): walks through never-weighed spools, all spools, or one location.
- **Used in printer** (toolbar): subtracts grams from the spool marked as loaded.
- **Settings**: low threshold (default 150 g), notifications, currency (default RON), storage locations (locations can be added or deleted), your own catalog, recently deleted spools, backup and restore.

Vendor logos are not shipped (they are trademarks). Without them each vendor gets a letter badge. To show
pictures, put your own images in `custom_components/spool_inventory/www/logos/` named `prusament.png`,
`azurefilm.png`, `polymaker.svg`, `rosa3d_filaments.png`, `raise3d.png`, `elegoo.png`, `buddy3d.png` for example (these are the filament brands that I use, so it's made around these), then reload.

## Actions

| Action | Target | What it does |
|---|---|---|
| `spool_inventory.add_spool` | none | Create a spool (returns `spool_id` and `name`) |
| `spool_inventory.weigh_spool` | spool sensor | Set remaining from a scale reading |
| `spool_inventory.consume_filament` | spool sensor | Subtract `grams` (never below 0) |
| `spool_inventory.update_spool` | spool sensor | Change any detail or weight |
| `spool_inventory.delete_spool` | spool sensor | Remove the spool, its device and sensor |
| `spool_inventory.list_spools` | none | Return spools as data (optional filters) |

```yaml
action: spool_inventory.add_spool
data:
  vendor: Prusament
  material: PETG
  color_name: Pistachio Green
  initial_weight: 1000   # filament on a new spool, g
  spool_weight: 201      # empty spool, g
  gross_weight: 742      # scale now, spool + filament -> 541 g left
  location: Bedroom storage
```

## Sensors

- One per active spool: state is grams left; attributes include `vendor`, `material`, `color_name`,
  `color_hex`, `remaining_percent`, `loaded`, `reorder`, `price`, `location`, `notes`. Archived spools have no sensor.
- `sensor.spool_inventory_total_filament`: total grams, with `breakdown`, `by_color`, `by_material`, `by_vendor`.
- `sensor.spool_inventory_spool_count`: number of spools, with `empty_spools`, `low_spools`, `loaded`, `to_reorder`.
- Maintenance overdue and low parts/consumables sensors for the Printer tab.

## Events

Use these as automation triggers (for example to send a phone notification):

| Event | When | Data |
|---|---|---|
| `spool_inventory_low` | a spool drops below the threshold | `spool_id`, `name`, `remaining_weight`, `threshold`, `location` |
| `spool_inventory_empty` | a spool runs out | same |
| `spool_inventory_task_due` | a maintenance task becomes due or overdue | task and printer details |
| `spool_inventory_item_low` | a part or consumable is at or below its minimum | item details |

```yaml
trigger:
  - platform: event
    event_type: spool_inventory_low
action:
  - action: notify.notify
    data:
      message: "{{ trigger.event.data.name }} is low: {{ trigger.event.data.remaining_weight }} g"
```

## Data and backups

Data lives in `/config/.storage/spool_inventory.spools`, so normal Home Assistant backups include it.
The format is versioned; before an upgrade changes it a copy is written to
`.storage/spool_inventory.backup_before_upgrade`, and a daily copy to `.storage/spool_inventory.backup_daily`.
Removing the integration keeps your data; adding it again restores it. The diagnostics download contains
spool and printer data but nothing else.

## Catalog

The built-in catalog is the whole [Open Filament Database](https://github.com/OpenFilamentCollective/open-filament-database)
(MIT): about 150 brands, 14,700 colors and 38 materials, 1.75 mm only. Pick a brand, material, product line and
color and the swatch, spool size and (where known) empty-spool weight are filled in. Seven brands (Prusament,
AzureFilm, Polymaker, Rosa3D, Raise3D, Elegoo, Buddy3D) have tidied product lines for PLA, PETG and TPU and come
first in the list (my primary used brands of filament, therefore from this started the project); all others follow alphabetically. Something missing? Use *Custom*, and tick "Save to my catalog".
`tools/build_catalog.py` rebuilds `www/catalog.json` from a database checkout:
`python3 -I tools/build_catalog.py /path/to/open-filament-database`. Missing or wrong colors are best fixed
upstream in the database, so everyone benefits.

## Not included yet

Automatic deduction for other printer brands, MMU / multi-tool prints,
NFC / OpenPrintTag tags, per-spool dashboard cards, drying tracker, QR labels. `tag_id` is stored but unused.

## Development

```
pip install -r requirements-test.txt
ruff check .
pytest
```

## How this was made

I want to be upfront about how this project came about, full transparency.

I wanted a filament inventory that lives inside Home Assistant, without running a separate server. I run Home Assistant
on a Raspberry Pi and print on a Prusa Core One+, so I started describing what I needed to Claude, an AI assistant
made by Anthropic, and we built it together over a couple of weeks.

- **Claude wrote the code.** The Python backend, the JavaScript panel, the tests, the documentation, the catalog
  build script and the screenshots all came from Claude. I did not write the code by hand. I used Claude as a tool, to build this faster and with less effort than I could have on my own.
- **I steered and tested.** I came up with the idea, decided what goes in (weigh sessions, the reorder list, the printer
  maintenance tab, and so on) and what stays out, and I run it on my own Home Assistant. When something looked
  wrong or was clumsy to use, I said so and we changed it. I'm the one who publishes the releases and answers issues.
- **How it was checked.** Claude ran automatic tests (about 70 tests with the Home Assistant test framework, plus browser
  tests of the panel) and the `ruff` code checker. The same tests, Home Assistant's `hassfest` and the HACS check also run
  on GitHub for every change. Passing tests don't prove there are no bugs.
- **No independent review yet.** As far as I know, nobody else has read the code line by line, and it has had limited
  real-world use, mostly on my own installation. If you find a problem, or you'd like to review the code, please
  open an issue or a pull request. I'd really appreciate it.
- **About the catalog.** The filament catalog comes from the
  [Open Filament Database](https://github.com/OpenFilamentCollective/open-filament-database) (MIT) and was tidied
  by script, so it can contain mistakes from the database or from the tidying. A few entries were added by hand
  with approximate color codes. Wrong or missing entries are best fixed in the database itself.
- **Your data stays with you.** The integration makes no network calls and sends nothing anywhere. Your inventory is
  stored in your Home Assistant's `.storage` folder, and you can read the code to confirm that.
- **Use at your own risk.** It's provided as is under the MIT license, without warranty. Please back up Home Assistant
  before installing or updating.

## Support

Spool Inventory is free and stays free, and it works the same for everyone. If it saves you some time and you feel
like it, you can [buy me a coffee on Ko-fi](https://ko-fi.com/mariusandreimihalache). It's completely optional,
it doesn't get you extra support or features, and it mostly goes to filament and parts for testing.
Bug reports and ideas are just as welcome on GitHub.

<a href="https://ko-fi.com/mariusandreimihalache"><img src="docs/images/kofi.png" width="200" alt="Support me on Ko-fi"></a>

## Disclaimer

Independent project, not affiliated with or endorsed by Prusa Research, Polymaker, AzureFilm, Rosa3D, Elegoo,
Raise3D, Buddy3D or Home Assistant. All names are trademarks of their owners. See `THIRD_PARTY_NOTICES.md`.

## License

MIT, see `LICENSE`. Changes per version: `CHANGELOG.md`.
