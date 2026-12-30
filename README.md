# BLE Floorplan

[![Marketplace: default](https://img.shields.io/badge/Marketplace-default-41BDF5.svg)](#installation)

A Home Assistant integration that places Bluetooth Low Energy trackers on a floor plan of your home. It takes the signal strength that every Bluetooth scanner of Home Assistant reports for a tracker, turns it into distances and computes a position by trilateration. Each tracker gets a *Room* sensor and a presence tracker. A page in the sidebar, for administrators only, sets everything up; a dashboard card tells every user which tracker is in which room, or shows the plan with the trackers moving live.

What it is for, for example:

- see on a dashboard in which room the key tag, the phone or the watch is;
- a person counts as home while a scanner hears their phone, with the *Presence* tracker;
- an automation follows a tracker from room to room through Home Assistant's areas;
- play back where a tag was over the last days, on the plan;
- see on the plan which doors are open, from their contact sensors;
- get notified when a Bluetooth proxy goes quiet.

## Screenshots

Everything made up for these pictures. A tracker on the page: its distance circles on the plan, the distance and signal strength at every scanner:

<img src="docs/screenshots/tracker.png" alt="The details of a key tag: circles around four scanners, a table of distances and signal strengths" width="700">

Drawing the plan: an upper floor over the faint ground floor, stairs selected, the floors and buildings beside it:

<img src="docs/screenshots/editor.png" alt="Setup, Floor plan, in Draw mode: a room on an upper floor, stairs with their handles, the tools and the stairs' floors" width="700">

A guided calibration run, with the progress of every scanner, and where runs are still missing:

<img src="docs/screenshots/calibration-run.png" alt="Calibration, Measure, during a run: a crosshair on the plan, a bar per scanner and the table of rooms and trackers" width="700">

The coverage model, with a test scanner placed:

<img src="docs/screenshots/coverage.png" alt="Analysis, Coverage: the plan covered with coloured cells, the legend and a test scanner P1" width="700">

The quality of a scanner: reception, fidelity, contribution and the finding:

<img src="docs/screenshots/scanner-quality.png" alt="The quality of a scanner: three tiles and the finding well placed" width="700">

The card on a dashboard in the sizes its space allows (more of it under [The card](#the-card)), and its other view, the plan with the trackers live:

<img src="docs/screenshots/card.png" alt="The card five times: one line with the trackers and their rooms, a list in single lines, a list with a room below each name, and half as wide a list and one line with the number at home" width="500">

<img src="docs/screenshots/card-plan.png" alt="The card as a plan: the rooms of a flat with the key tag in the living room and the phone in the kitchen, the kitchen door open with its swing, the bedroom door shut and a sliding door to the hall" width="700">

The page on a phone in dark mode:

<img src="docs/screenshots/phone-dark.png" alt="Devices, Trackers on a phone in dark mode" width="300">

## Design

### Overview

```mermaid
flowchart LR
    admin(["Administrator"]) -->|"page, admin only"| ws["WebSocket commands"]
    subgraph ha["Home Assistant"]
        scanners["Bluetooth scanners<br/>adapter, ESPHome and Shelly proxies"]
        pbd["Private BLE Device<br/>current address of phones"]
        areas["areas"]
    end
    subgraph bf["BLE Floorplan"]
        ws --> store[("Store<br/>plan, runs, timeline")]
        store --> engine["Engine<br/>distances, trilateration, movement"]
        engine --> timeline["Timeline"]
        timeline --> store
    end
    scanners -->|"advertisements, RSSI"| engine
    pbd --> engine
    areas --> store
    engine --> entities["Entities<br/>Room, Presence, Trackers home, scanners"]
    engine --> card["Card<br/>overview, live plan"]
    entities --> card
    entities --> automations["Your automations"]
    automations --> persons["Persons, presence"]
    automations --> notify["Notifications"]
```

BLE Floorplan reads the advertisements Home Assistant's Bluetooth stack already holds; it opens no connection and polls no device. Once a second the engine computes the positions, updates the entities and the card, and, when days are kept, the timeline.

### Scanners and trackers

- **Every scanner Home Assistant has:** the Bluetooth adapter of the machine, [ESPHome Bluetooth proxies](https://esphome.io/components/bluetooth_proxy.html) and Shelly devices acting as proxies.
- **Phones and watches:** devices set up with [Private BLE Device](https://www.home-assistant.io/integrations/private_ble_device/) change their address every few minutes; BLE Floorplan follows whatever address they currently use, also after their device tracker was renamed. Tags and beacons with a fixed address work as they are.
- **A scanner's page** says what it is (for example *ESP32 · ESPHome*) and has its **system details** on a page of their own beside its overview and its quality: running time, Wi-Fi signal, device temperature, firmware, last reception, devices in range, scan mode, connection slots and a link to the device. They come from the entities of the device the scanner runs on and from Home Assistant's Bluetooth; what a device does not tell is left out.
- Two scanners that see a tracker give a position; three or more spread over the home give useful ones, four or more let the integration spot a scanner that disagrees with the others.

### How a position comes about

```mermaid
flowchart LR
    adv["Advertisements<br/>per scanner"] --> median["Median RSSI<br/>last 10 s"]
    median --> dist["Distance<br/>path loss model"]
    dist --> fit["Weighted least squares<br/>with heights"]
    fit --> move["Movement<br/>smoothing, speed, jumps, doors"]
    move --> room["Room and presence<br/>hold time, wall margin"]
```

1. **Signals.** Every second, for each tracker, the newest advertisement of every scanner that sees it is read: its signal strength (RSSI) and the time the scanner saw it. Per scanner, the RSSI is the median of the last 10 s; an advertisement older than 30 s counts as not seen.
2. **Distances.** The RSSI becomes a distance with the log-distance path loss model, `d = 10^((ref_power + rssi_offset + pair_offset - rssi) / (10 * attenuation))`, and is projected onto the floor with the heights of scanner and tracker. With a loss per wall set, each wall between the scanner and where the tracker was last measured gives that much back first: a wall is a piece of a room's outline without an opening, counted once where rooms share it. A tracker is not carried at one height, so by default its height is a range (its own, or its height ± *Height range*): the distance on the floor is the middle of what the range allows, and how much the range leaves it open lowers the scanner's weight. That matters for a scanner mounted high and close by; a few metres off, hardly at all.
3. **Position.** The distances of the scanners within reach go into a weighted Gauss-Newton least-squares fit. Near scanners count more, and a position nearer to a scanner than its measured distance costs less than one farther away, because walls make measured distances rather too long. With four or more scanners, one that the others contradict loses weight.
4. **Movement.** The shown position follows the measured one with smoothing, ignores small moves, confirms jumps, keeps to the top speed and passes walls only through doors, and not through a closed one where the plan knows its contact sensor: a step through a wall heads for the door of its room that lies best on the way instead. A measured position only a little behind a wall (*Wall tolerance*) is noise: the shown one slides along the wall and stays in its room.
5. **Room and presence.** The room is the room or zone the shown position lies in, and it changes only after the hold time and well inside the new room. Presence is `home` while any scanner saw the tracker within `away_seconds`.

### The page

**BLE Floorplan** in the sidebar, for administrators only, is built from Home Assistant's own elements: its frame for pages with tabs, tabs, settings rows, tooltips, cards, buttons, alerts and forms. It has five areas, each with its pages as tabs below the header:

| Area | Pages |
|---|---|
| **Live** | *Now*: notices (a scanner not reachable or of poor quality, runs from another scanner setup, new devices) and where the trackers are · *Timeline* |
| **Devices** | *Scanners* · *Trackers*: new suggestions, the list, the ignored suggestions folded below it; a scanner opens with the pages *Overview*, *Quality* and *System* |
| **Calibration** | *Measure*: the next run and where runs are missing · *Runs* · *Fine-tuning*: offsets and exponent from all runs, the pair corrections by hand |
| **Analysis** | *Coverage* · *Scanner quality* |
| **Setup** | *Overview*: the five steps of the setup with their state, and the version · *Floor plan* · *Positioning* and *Recording*: the settings |

Most pages show the plan with the trackers live and the details next to it. The header has the areas, and at its end on every page and subpage, as on Home Assistant's own pages, the time the page last got its data (*As of …*, left out on a phone), **Refresh**, which fetches everything the page shows again without reloading it, and the cog, which opens the integration on *Settings → Devices & services*. A scanner or a tracker opens as a subpage with a back arrow. On a phone the plan sits on top and the areas at the bottom. Explanations sit behind an (i), shown by hovering or tapping it; on the page stay the state in one line and the one line that asks for a tap on the plan. Opened without an address, the page starts on *Live*, or on *Setup* while there is no floor plan; the addresses of before (`/ble-floorplan/scanners`, `/settings` …) lead to the page that took their place.

1. **Draw the floor plan** under *Setup → Floor plan*. The text field starts with a template of two rooms and a door. Replace it with your rooms in metres, then **Save**. A mistake comes back as a message and nothing is saved. [The floor plan](#the-floor-plan) lists every option.
2. **Add the scanners** under *Devices → Scanners*. *Add scanner* offers every Bluetooth scanner Home Assistant knows. Choose one, set the height it is mounted at and **Add**. The page goes straight on to placing it: tap the plan where it is, or drag it, and **Save**.
3. **Add the trackers** under *Devices → Trackers*. *Add tracker* offers the Private BLE Devices and the devices with a fixed Bluetooth address. Choose one, give it a name and the height it is usually carried at, then **Add**. Its device and entities appear right away, without a reload; **Remove** takes them away again. A suggestion you do not want goes away with **Ignore**, so new ones stand out; *Ignored suggestions* below the list offers it again. While there is nothing new, the list says so and the card is not shown.
4. **Calibrate.** Put each tracker at a few known places and record a [calibration run](#calibration) each time. Without calibration the positions are rough.
5. **Check the coverage** under *Analysis → Coverage* and add or move scanners where it is poor; the defaults of the [settings](#settings) suit a flat.

*Setup → Overview* shows these five steps with their state and leads to the first one open. A step counts as done with: a room on the plan; three scanners that are not paused; a tracker; a run in every room of the guide and no outdated run; 80 % of the area good in the coverage model.

A scanner or a tracker is taken off the plan with **Remove** in its details, after a confirmation.

- **Zoom:** pinch with two fingers, turn the mouse wheel or use the buttons in the corner of the plan; zoomed in, drag to move the plan. The zoom stays from page to page.
- **Scanners:** what a scanner hears from every tracker, its offset and pair corrections. **Move** places it by tapping or dragging on the plan, **Edit** changes its name and its values; the pair corrections are changed under *Calibration → Fine-tuning*.
- **Trackers:** a tracker's distance circles on the plan, the distance and signal strength at every scanner, its height (and, with the height as a range, the heights it is carried from and up to), reference power and pair corrections. **Edit** changes them (but the pair corrections) and its name; the entity ids stay, and the tracker's device takes the new name. **Calibration run** takes it to *Calibration → Measure* with this tracker chosen.
- **Coverage:** where the scanners can place a tracker well and where not, as coloured cells of half a metre over the plan, and a table of the rooms, worst first. See [Coverage](#coverage).
- **Timeline** (once *Days kept* is above 0): a bar next to the plan with newer moments at the top and a bar per tracker where it was seen. Drag it up to go back, tap it to jump to a moment, scroll with the mouse wheel, zoom with − and + from minutes to days. ▶ plays from the moment shown at the speed chosen, *Back to live* returns. The trackers on the plan show where they were then, with their way over the two minutes before.
- **Keyboard:** where a point is to be placed (the place of a run, a scanner being moved, a test scanner), Tab reaches the plan and the arrow keys move the point, by 10 cm or with Shift by 1 m; on the coverage Enter places the test scanner.
- **Numbers** follow the number format of your profile in Home Assistant, in the fields too; a field takes a point or a comma.
- The buttons above the plan rotate it and switch the labels of rooms, scanners and trackers, per browser. Hovering a scanner or a tracker shows its readings, hovering a door with a contact sensor its name and state.

### The card

The integration brings a dashboard card, "BLE Floorplan" in the card picker (`custom:ble-floorplan-card`). It is for every user: it changes nothing and shows nothing that only administrators should see. It has two views (`mode`):

- **`overview`** (the default) reads entities only: every tracker with the room it is in, and how many trackers are home. A room linked to a Home Assistant area reads as the area is named. A tap on a tracker opens Home Assistant's own dialog of its *Room* sensor. Paused trackers are left out.
- **`plan`** shows the floor plan with the trackers live. Pinch with two fingers, Ctrl and the mouse wheel, a trackpad pinch or the buttons in the corner zoom it; zoomed in, drag to move it; a plan of several levels has a switch in its corner. Hovering or tapping a tracker shows its name and its room; an administrator also gets its distance circles and the distance and signal strength at every scanner. A door with a contact sensor is drawn open or shut; a tap on it opens Home Assistant's dialog of the sensor. The positions are in no entity (each would write a row to the recorder every second), so this view, and only this one, uses the subscription `ble_floorplan/subscribe` ([WebSocket commands](#websocket-commands)), which is open to every user and changes nothing. While the integration is not loaded, the view says so and tries again every 30 seconds.

The overview is as high as what it shows. Given fewer rows in a sections view, it shows what fits, in this order: the trackers at home with their rooms, how many are home, the trackers that are away, the unreachable scanners. Large is a list with the room below each name, medium a list in single lines, small one line: the trackers with their rooms, or the number at home where that is too long. `size` sets a size instead.

Every part can be switched on or off, in the card's editor or in YAML:

| Option | Default | Meaning |
|---|---|---|
| `title` | "BLE Floorplan" | the heading |
| `mode` | `overview` | `overview` or `plan` |
| `size` | `auto` | of the overview: `auto`, `small`, `medium` or `large` |
| `show_summary` | on | overview: how many trackers are home |
| `show_trackers` | on | overview: the trackers |
| `show_room` | on | overview: the room of each tracker |
| `show_away` | on | overview: the trackers that are away |
| `show_problem` | off | overview: a line while a scanner is unreachable |
| `rotation` | `0` | plan: turned by `0`, `90`, `180` or `270` degrees |
| `show_room_labels` | on | plan: the names of the rooms |
| `show_tracker_labels` | on | plan: the names of the trackers |
| `show_scanners` | off | plan: the scanners; a silent one is drawn red, a paused one grey |
| `show_scanner_labels` | on | plan: the names of the scanners, where they are drawn |

```yaml
type: custom:ble-floorplan-card
mode: plan
title: Home
rotation: 90
```

The integration adds the card to the dashboard resources by itself and removes it with the integration.

### Calibration

Every scanner hears every tracker a little differently: an adapter may hear a tag as loud as a proxy does, and a phone 15 dB louder. One reference power per tracker and one offset per scanner cannot express that. The calibration therefore records each tracker at known places.

```mermaid
sequenceDiagram
    actor Admin
    participant Page
    participant BF as BLE Floorplan
    Admin->>Page: tracker, height, tap the true position
    Page->>BF: calibration/start
    loop every advertisement
        BF->>BF: record RSSI per scanner
    end
    Admin->>Page: Stop run
    Page->>BF: calibration/stop
    BF->>BF: fit the tracker from all its runs
    BF-->>Page: reference power and pair corrections saved
    Admin->>Page: Compute, later Apply
    Page->>BF: calibration/solve, calibration/apply
```

1. Under *Calibration → Measure*, choose the tracker under *New run* (or tap it on the plan) and set its height for this run, or take one of the typical heights. Tap the plan where it lies and **Start run**. The run shows per scanner how far it is; with *End by itself* on, it stops once every scanner that hears the tracker often enough has enough samples (at least 45 s, at most 5 minutes), otherwise **Stop run** ends it. The stop saves the tracker's reference power and its correction per scanner from all of its runs, and the page shows what was saved and the error before and after. A run that a reload of the integration ends (for example by changing the option or replacing the whole plan) is saved the same way.
2. Repeat at other places and with the other trackers. *Where to measure* lists per room and tracker the runs that fit the scanners as they stand and marks the rooms still without one. A scanner needs at least three samples in a run to count. Deleting a run saves the tracker's values from the runs that are left; without a run left, they stay. The list shows when each run was made and marks a run whose scanners were moved, added or removed since: its true distances no longer hold, so delete it and measure again. **Remove outdated** in that warning deletes all such runs at once, after a confirmation, and saves each affected tracker's values from its runs left. **Delete all** clears the list after a confirmation and leaves the saved values as they are.
3. To adjust the scanners too, **Compute** under *Scanner offsets and exponent*. Fitting the exponent needs runs at different distances from a scanner, fitting the wall loss (*Fit the wall loss too*) runs with different numbers of walls between them and a scanner: runs in several rooms. With at least three runs whose tracker also has a run in another place, the exponent and the wall loss are chosen by the smallest position error in metres: every place is left out once, and its runs are placed with the values of the others. The current values stay unless others are at least 10 % better. With fewer runs they are fitted to the signals. The proposal lists the current and the proposed value of every parameter and the error before and after.
4. **Apply** writes the proposal into the plan. The offsets of the scanners, the exponent and the wall loss hold for every tracker, so they change only here.

*Runs* shows how far off each run is placed, in metres: computed like the live position, before the smoothing, with the tracker's values from its other runs. The only run of a tracker is marked with *, because it is placed with its own values.

How a tracker's values follow from its runs: the scanner offsets and the exponent stay as they are. Per scanner, the runs give the tracker's reference power plus the pair's correction; the reference power is the mean of that over the scanners, each scanner counting once, and what a scanner differs from it becomes the pair's correction.

How the fit over all runs works: for each run and scanner, the median signal strength is one observation, and its true distance follows from the positions and heights of the run and the scanner. A least-squares fit over `rssi = ref_power + rssi_offset - 10 * attenuation * log10(distance) - wall_loss * walls`, with the walls between the run's place and the scanner counted on the plan, gives the reference power of every tracker and the offset of every scanner, made to average zero. What the fit leaves per pair becomes the pair's correction.

### Scanner quality

How good a scanner is, and where its trouble lies, is gathered while Home Assistant runs, for the hours the setting *Scanner quality* keeps (24 by default, up to 720), and written to storage every five minutes, so restarts keep it. Each scanner counts from its own start: when it came into the plan, and afresh when it is moved, raised or lowered, or its offset or pair corrections change; what it gathered before is dropped. The list of scanners shows a light per scanner, *Analysis → Scanner quality* a table of all of them with their reception and fidelity, and a scanner's page *Quality* the three figures and the findings. While one of reception and fidelity still lacks data, a scanner that is good in the other counts as *good so far*:

- **Reception:** per tracker, how many advertisements the scanner took against the scanner that took the most in the same time since its start, averaged over the trackers it heard. On a Shelly mostly the device: it reports a fraction of what an ESPHome proxy does; elsewhere mostly the place: far from the trackers or shielded. Good from 60 %, fair from 35 %.
- **Fidelity:** every second, for every tracker that three other scanners place, the position is solved without the scanner and its circle held against it. The spread of these misses is good up to 1.5 m, fair up to 3 m; the mean (offset) is what the calibration corrects. When the trackers lie around the scanner in enough directions and its misses grow towards one side, the scanner stands elsewhere than the plan says: the page names how far and offers to look at the suggested place, to save or to cancel. In a corner, where all trackers lie on one side, such a shift cannot be told from an offset.
- **Contribution:** the share of the tracked cells of the coverage model on its level that would be worse without the scanner: a lower level, or positions expected to be off by at least a quarter more. The expected error weighs each good scanner by its distance (a distance read from the signal scatters in proportion to it), so a near scanner counts much and a far one little; with seven scanners in a flat every cell stays covered without any one of them, but not equally precise. Good from 10 %, fair from 5 %.

The findings: too little data yet; check its place in the plan; the site disturbs it (its misses scatter while the others agree); it receives seldom; hardly a contribution; or well placed. Each shows as one line; why and what to do are behind its (i).

### Coverage

*Analysis → Coverage* shows two maps, each for one tracker or for all of them:

- **Model:** predicted from the scanners' places and heights, their offsets and pair corrections, the tracker's reference power and height (or the default reference power and 1 m) and the path loss exponent, as the engine computes distances, only backwards. Walls have no term of their own: the exponent and the offsets from the calibration already hold what a wall typically takes. **Test scanners:** tap the plan to place up to five scanners that are only thought of, 1 m high, with the median offset of the scanners on the plan; the cells they make better are outlined. Nothing is saved.
- **Measured:** what the scanners received where the trackers really were. Every second, a seen tracker adds a sample to its grid cell: how many scanners received it well, how they lay around it, and how far their distance circles missed the raw position. A cell shows once it has 30 seconds of samples; rooms are weighted by time. The measurement is recorded only while the timeline is on and kept as many days; **Start anew** forgets it. Where a sample lands and how far the circles miss follow from the scanner setup and the calibration values, so when either changes while days are measured, the card names the days from before the change and offers **Start anew** right there. The page fetches it again every minute.

A scanner receives a tracker *well* from −85 dBm on. A place is **good** with three such scanners or more that lie around it rather than in a line (HDOP at most 2), **fair** with two, **poor** with one or none. Where a position is poor, it is also less accurate, so the measured map shows the poor places a little blurred.

### Timeline

When days are kept, a point goes into a tracker's track when it is seen again or no longer seen, when its room changes, and when it moved 0.3 m and the last point is 2 s old; a tracker at rest adds nothing. Every day (UTC) is a store of its own that starts with where the trackers were at midnight, written a minute after new points; days older than *Days kept* are deleted, and 0 deletes all of them at once. A stop of Home Assistant ends every track with a gap. A busy tracker adds about 10,000 points a day, some 350 kB.

### Settings

The settings are on two pages of *Setup*: *Positioning* (signal, motion, room changes, floors, robust weights) and *Recording* (timeline, scanner quality). Each is a row with an (i) beside its name for a short explanation; **Save** shows once a value is changed and saves all of them. Setting a value to 0 switches a rule off where noted.

| Setting | Default | Meaning |
|---|---|---|
| Path loss exponent (`attenuation`) | 3.0 | How fast the signal weakens with distance; 1 to 6. |
| Default reference power (`ref_power_default`) | −55 dBm | Signal strength at one metre for trackers without their own value; −127 to 0. |
| Largest distance (`max_distance`) | 15 m | Scanners farther away are ignored for the position. |
| Smoothing (`smoothing_seconds`) | 20 s | Time constant of the smoothing of the shown position. |
| Dead zone (`min_move`) | 0.25 m | Smaller moves are ignored. |
| Keep trackers in the rooms (`clamp`) | on | A position outside every room moves to the closest wall. |
| Outdoor areas count as rooms (`clamp_outdoor`) | off | Lets trackers stay on balconies and terraces. |
| Top speed (`max_speed`) | 1.5 m/s | The shown position never moves faster; 0 is off. |
| Jump distance (`jump_distance`) | 2 m | A measured position this far away counts as a jump; 0 is off. |
| Jump confirmation (`jump_confirm_seconds`) | 3 s | A jump is followed only after it stayed that long. |
| Through walls only at doors (`walls`) | on | The shown position passes walls inside a building only through openings. |
| Wall tolerance (`wall_tolerance`) | 0.5 m | A measured position at most this far behind a wall is noise: the shown position slides along the wall, inside its room, without a way round by a door. Farther behind, it heads for the door. 0 sends every step behind a wall to a door; at most 3 m. |
| Leave a building only through its doors (`exterior_doors`) | on | A step out of a building (outside, to an outdoor room or another building) passes the wall only through an opening. |
| Closed doors are walls (`closed_doors`) | off | A door whose contact sensor says closed is a wall to the shown position, where the two settings above hold it: a tracker stays in a closed room. Doors without a sensor, or with one unknown or unavailable, stay open. |
| Door closed: open for (`door_hold_seconds`) | 60 s | How long a door still counts as open after it closed. The shown position lags behind the real one; whoever shuts a door behind them is out already, and too short a time keeps them shut in on the plan. At most 600 s. |
| Change floors only over stairs (`stairs_only`) | on | Another floor is taken only where the tracker was at stairs joining the two; where no stairs join them, or after six times the hold time, anyway. Only with several floors. |
| Loss per wall (`wall_loss`) | 0 dB (off) | A wall between scanner and tracker weakens the signal by this much; it is added back for the walls between each scanner and where the tracker was last measured, and the coverage model takes it off. Drywall about 3 to 5 dB, brick or concrete 10 and more, at most 30; the calibration can fit it. |
| Loss per ceiling (`floor_loss`) | 10 dB | A ceiling between scanner and tracker weakens the signal by this much; it is added back for the floor assumed; at most 40. Only with several floors. |
| Floor change: better by (`floor_margin`) | 0.5 m | Another floor is taken once it fits the scanners better by this much (RMS of the misses). |
| Floor change: hold time (`floor_hold_seconds`) | 10 s | ... and only after it did for this long. |
| Away after (`away_seconds`) | 120 s | Presence turns `not_home` after this long without a sighting. |
| Height as a range (`height_uncertainty`) | on | A tracker counts anywhere in a range of heights; a scanner whose distance on the floor the range leaves open counts less. Off, the fixed height is taken as it is. |
| Height range ± (`height_spread`) | 0.4 m | The range of a tracker without its own: its height ∓ this, not below the floor; at most 3 m. |
| Hold time (`room_hold_seconds`) | 5 s | The room changes only after this long in the new room. |
| Wall margin (`room_margin`) | 0.3 m | ... and at least this far from the new room's walls; 0 is off. |
| Residual (`robust_residual`) | 1 m | With four or more scanners, a scanner the others contradict by more loses weight; 0 is off. |
| Days kept (`history_days`) | 0 | Days the timeline keeps, at most 30; 0 records nothing and deletes what was kept. |
| Scanner quality: hours (`quality_hours`) | 24 | Hours the scanner quality looks back over, 1 to 720; older hours are dropped. |

**Settings → Devices & services → BLE Floorplan → Configure** has one option: **Position sensors** (off by default) gives every tracker the sensors *Position X* and *Position Y*, for example for history graphs; they go into the recorder. Without the option the coordinates are on the page and in the timeline only. Saving reloads the integration.

### The floor plan

The floor plan is drawn under *Setup → Floor plan*. At the top, **Draw** or **YAML** chooses one of the two ways to edit it; the page keeps the choice and locks it while changes are unsaved. The drawing has tools for rectangular and polygon rooms, doors (tap a wall), stairs and a selection tool that moves rooms and stairs, drags their corners and adds corners in the middle of an edge. A room's name, area, floor, kind (zone, outdoor) and whether it is relevant for tracking are set beside the plan, a door's kind, width, floor and contact sensor (*Door contact*) too, and two buttons turn its leaves; **Undo** goes back step by step, **Save** writes the drawing, **Discard** asks before it drops the changes. Corners snap to a 5 cm grid and to the corners of the rooms nearby, also of the floor below, which is drawn faintly underneath.

With **YAML**, the same plan is edited as text. Everything is in metres; the origin is the top left corner and y grows downwards. Numbers must be finite.

```yaml
rooms:
  - name: Living room          # a rectangle
    area: living_room          # optional: the area of Home Assistant, by id or name
    x: 0
    y: 0
    w: 6
    h: 5
  - name: Bedroom              # a polygon
    points: [[0, 5], [6, 5], [6, 9], [2, 9], [2, 8], [0, 8]]
  - name: Dining               # a zone inside a room: dashed, and wins when a tracker lies in it
    x: 3
    y: 0
    w: 3
    h: 2.5
    zone: true
  - name: Balcony              # outdoors: dashed, trackers are kept out unless clamp_outdoor is on
    x: 0
    y: 9
    w: 10
    h: 2
    outdoor: true
    tracked: false             # optional: left out of the coverage, the scanners' contribution and the guide for runs
openings:                      # doors and open passages, as a line on a wall
  - [6, 1, 6, 2.5]
  - line: [3, 5, 4, 5]         # a door drawn like on a building plan
    kind: swing                # passage, swing, double or sliding
    hinge: end                 # the end of the line its hinges are on: start (default) or end
    side: right                # the side it opens to: left (default) or right
    door: binary_sensor.bedroom_door   # its contact sensor: the plan shows it open or shut
```

Room labels also take `lx`, `ly` (position), `fs` (font size), `rot` (rotation) and `label: false`. Of overlapping rooms the one drawn last wins; zones win over the rooms they lie in. Walls are the outlines of the rooms; a tracker passes them only where an opening lies on them, so add every door and open passage.

An opening with a `kind` is drawn like on a building plan: a `passage` as a gap in the wall, a `swing` door as a leaf on its hinges with the arc it swings through, a `double` door as two leaves, a `sliding` door as a leaf beside the opening along the wall. `hinge` tells which end of the line the hinges are on (a sliding door opens towards it), `side` to which side of the line, walked from its first to its second point, the door opens. In the drawing, *Kind* sets it, and **Swap hinges** and **Flip opening side** turn the door until it looks right; a new door is a swing door. An opening without a kind is drawn as a thin dashed line.

A door with a contact sensor (`door`, a binary sensor; in the drawing *Door contact*) is drawn shut, its leaves in the opening, while the sensor says closed, and open in the colour of an open door while it says open. Without a sensor, or while it is unknown or unavailable, a door is drawn open, as building plans do. On the card a tap on the door opens the sensor's dialog. Where a tracker may go does not depend on the kind. With *Closed doors are walls* on, a door whose sensor has said closed for longer than *Door closed: open for* is a wall to the shown position, so a tracker stays in a closed room; otherwise every opening counts as passable. Presence does not depend on doors: a tracker no scanner hears is away, closed doors or not.

A room with `tracked: false` (*Relevant for tracking* off in the drawing) is a place nobody needs to be found in, such as a terrace: trackers are still placed in it and its name still shows on the *Room* sensor, but its cells are left out of the coverage (model and measurement), and so of the scanners' contribution, and the guide does not ask for runs there. It is drawn faintly.

A room with `area` gives its *Room* sensor the attribute `area_id`; an area Home Assistant does not know is refused when the plan is saved.

### Floors and buildings

One plan covers the whole site in one coordinate system: the house, a garage, a garden house or a guest house stand where they are, and the floors of a building lie above each other. Without floors, the plan has one. In the drawing, **Add floor** adds a storey to the building of the selected floor, **Add building** a building at ground level; each floor has a name, a building, its elevation (where its floor lies above the ground), the height of its rooms and optionally its floor of Home Assistant. In YAML:

```yaml
floors:
  - {key: eg, name: Ground floor, building: House, elevation: 0}
  - {key: og, name: Upper floor, building: House, elevation: 2.8, ha_floor: upstairs}
  - {key: garage, name: Garage, building: Garage, elevation: 0}
rooms:
  - {name: Living room, x: 0, y: 0, w: 6, h: 5, floor: eg}
  - {name: Bedroom, x: 0, y: 0, w: 6, h: 5, floor: og}
openings:
  - [6, 1, 6, 2.5, og]          # the fifth value is the floor; without it, the first floor
  - {line: [3, 5, 4, 5], floor: og, kind: swing, door: binary_sensor.office_door}
stairs:
  - {floor: eg, to: og, x: 4, y: 3, w: 1.5, h: 1.5}
```

Rooms, openings and scanners without a floor lie on the first one; a scanner's height counts from its floor. Floors at the same elevation form a level: the ground floor of the house, the garage and the garden house are one level. The page and the card show one level at a time, with a switch in the corner of the plan.

How the floor is found: the position is solved for every level, with the tracker at its height above that level, and the distance of every scanner from the signal plus the loss of the ceilings between. The level whose position fits the scanners best, in three dimensions, is taken once it is better by *Floor change: better by* for *Floor change: hold time*, over stairs when *Change floors only over stairs* is on. A building is left through its doors when *Leave a building only through its doors* is on, also with *Through walls only at doors* off. The *Room* sensor's area tells the floor: Home Assistant assigns areas to its floors.

### Privacy

The integration stores the floor plan, the scanners' addresses, the trackers' addresses or device ids, the calibration runs, the scanner quality (per hour, how many advertisements each scanner took of each tracker, and sums of its misses, no positions) and, when *Days kept* is above 0, the timeline and the measured coverage in Home Assistant's storage. The timeline is a movement profile of the people who carry the trackers; only administrators can read it, and setting *Days kept* to 0 deletes it. The measured coverage holds per tracker and day how long it was in which half-metre cell; it follows the same rules. Every user can see the card, as every user can see the room sensors; users who are no administrators get the plan without addresses, device ids, corrections and runs, and the positions without what each scanner measured. The names of the trackers and of the unreachable scanners in the attributes `tracker_list` and `scanners` are not recorded in the history. It sends nothing anywhere else, and the page and the card talk to Home Assistant only. Tests in this repository check that the code uses no network library, that no real address is in any file and that the images carry no metadata.

## Examples

A person counts as home while a scanner hears their phone: in **Settings → People**, add the tracker *Phone Presence* (`device_tracker.phone_presence`) to the person.

Light in the room the phone is in, through the room's area:

```yaml
automation:
  - alias: Light follows the phone
    triggers:
      - trigger: state
        entity_id: sensor.phone_room
    conditions:
      - condition: template
        value_template: "{{ state_attr('sensor.phone_room', 'area_id') is not none }}"
    actions:
      - action: light.turn_on
        target:
          area_id: "{{ state_attr('sensor.phone_room', 'area_id') }}"
```

A notification when one of four scanners goes quiet, cleared once all are back:

```yaml
automation:
  - alias: Bluetooth scanner quiet
    mode: restart
    triggers:
      - trigger: numeric_state
        entity_id: sensor.ble_floorplan_active_scanners
        below: 4
        for: "00:05:00"
      - trigger: numeric_state
        entity_id: sensor.ble_floorplan_active_scanners
        above: 3
      - trigger: homeassistant
        event: start
        id: start
    actions:
      - if:
          - condition: trigger
            id: start
        then:
          - delay: "00:05:00"
      - choose:
          - conditions:
              - condition: numeric_state
                entity_id: sensor.ble_floorplan_active_scanners
                below: 4
            sequence:
              - action: persistent_notification.create
                data:
                  notification_id: ble_scanner_quiet
                  title: Bluetooth scanner quiet
                  message: >-
                    {{ state_attr('sensor.ble_floorplan_active_scanners', 'inactive') | join(', ') }}
          - conditions:
              - condition: numeric_state
                entity_id: sensor.ble_floorplan_active_scanners
                above: 3
            sequence:
              - action: persistent_notification.dismiss
                data:
                  notification_id: ble_scanner_quiet
```

## Known limitations

- Indoor signal strength scatters by 10–20 dB with reflections, bodies and orientation. Positions are rough; rooms are right most of the time when the scanners are spread out and the trackers calibrated.
- A corner that no scanner covers places trackers at the nearest wall.
- Uncalibrated trackers get the scanner offsets only, which fit the calibrated trackers best.
- The *Room* sensor changes only after the hold time, so it suits "who is where" better than switching lights the moment someone walks in; a motion sensor is quicker for that.
- Floors are told apart by the signal and the loss of the ceilings; with few scanners on a floor, or a light wooden ceiling, set *Loss per ceiling* lower and place a scanner on every floor.

## Troubleshooting

- **A tracker is never seen:** on its subpage, the table shows which scanners hear it. A phone needs its Private BLE Device set up and its device tracker present.
- **A tracker sticks to a wall:** add the door it should pass to `openings`, or the room it is in to the plan.
- **The card says BLE Floorplan is not set up:** the integration is not loaded. The overview shows it again by itself; the plan tries again every 30 seconds.
- **The card shows a list, not the plan:** the card shows the overview unless it is told otherwise; add `mode: plan` to the card.
- **The integration does not start and names a file in `.storage`:** that file cannot be read. BLE Floorplan leaves it as it is; correct or remove it and reload the integration.
- **An old page or card after an update:** reload the page; the Companion app keeps its own cache (*Settings → Companion app → Debugging → Reset frontend cache*).
- **A repair issue says a tracker has no device:** its Private BLE Device was removed. Take the tracker off the plan and add it again with the new device.
- **Something else:** download the diagnostics (**Settings → Devices & services → BLE Floorplan → ⋮ → Download diagnostics**) and attach them to an issue. They show the version, the option, the settings, how many rooms, zones and openings the plan has, the scanners and trackers as "Scanner 1", "Tracker 1" with their readings and the number of runs, and no names, addresses, device ids, rooms, areas or timeline.

## Interface

### Entities

Each tracker becomes a device with these entities:

| Entity | Description |
|---|---|
| Room (`sensor`) | The room the tracker is in; a short gap in the readings keeps the last room, so it is unknown once the tracker counts as away or when the room has no name. Attribute: `area_id`. Nothing that changes with every advertisement, so the recorder gets a row per room change only; the position and the distances are on the page and in the timeline. |
| Position X, Position Y (`sensor`, diagnostic) | Only with the option *Position sensors*: the coordinates on the plan in metres, rounded to a decimetre. |
| Presence (`device_tracker`) | `home` while a scanner of the plan saw the tracker within `away_seconds`, `not_home` after that. Right after a start of Home Assistant it stays unknown until the tracker is seen or `away_seconds` passed. |

The integration's own device *BLE Floorplan* carries:

| Entity | Description |
|---|---|
| Trackers home (`sensor`) | The number of trackers a scanner saw within `away_seconds`; paused trackers do not count. Attribute `tracker_list` (not recorded): every tracker of the plan with its `name` (the name of its device; one given in Home Assistant wins), `room_entity` and `presence_entity`, the entity IDs of its *Room* sensor and its *Presence*. It follows renamed entities and devices, so a dashboard lists the trackers without searching. |
| Active scanners (`sensor`) | The number of scanners of the plan that received anything within the last minute, with `total` and the names of the `active` and `inactive` ones as attributes. Paused scanners count neither way; the attribute `paused` names them. |
| Scanners unreachable (`binary_sensor`, problem, diagnostic) | On while a scanner of the plan received nothing within the last minute; the attribute `scanners` (not recorded) names them. Off while Home Assistant starts and for a minute after, so that a scanner that connects late is no problem; paused scanners do not count. Looked at every 30 seconds. |

The card finds these entities by their translation keys (`trackers_home`, `unreachable`), not by their entity IDs.

A scanner or a tracker can be **paused** on its page until it is resumed there, over restarts too: a paused scanner adds nothing to the positions, a paused tracker gets no position and its entities are unavailable. Both are drawn grey on the plan and the card.

### WebSocket commands

The page and the card use these commands; they are open for scripts and tools as well. Commands marked *admins* need an administrator.

| Command | Who | Description |
|---|---|---|
| `ble_floorplan/get_floorplan` | everyone | Returns `floorplan`, `positions` and `offline` (the keys of the silent scanners). Users who are no administrators get the plan as the card draws it (floors, rooms, openings, stairs, scanners with name and position, trackers with name) and of each position `key`, `x`, `y`, `room`, `present`, `floor` and `level`; the raw position and the `readings` of the scanners are for administrators. |
| `ble_floorplan/subscribe` | everyone | Sends `floorplan`, `positions`, `offline` and, for administrators, `calibration` and `about` (version) now, then an event for every change; each user gets of them what `get_floorplan` gives. The card's view `plan` uses it. |
| `ble_floorplan/get_layout` | admins | Returns `yaml`: the floors, rooms, openings and stairs, a template while the plan has none. |
| `ble_floorplan/set_layout` | admins | `yaml` (at most 200,000 characters) or `layout` (the same as data): replaces the floors, rooms, openings and stairs; scanners, trackers and settings stay. A scanner on a floor that is gone is refused; without floors every scanner stands on the one floor. Returns `yaml` and `floorplan`. |
| `ble_floorplan/set_floorplan` | admins | `floorplan`: replaces the whole plan and reloads the entry. |
| `ble_floorplan/candidates` | admins | Returns the `scanners` (`id`, `source`, `name`) and `trackers` (`id`, `device_id` or `address`, `name`) that are not on the plan yet and not ignored, and the `ignored` ones with their `kind`. The `id` is `scanner:<source>`, `device:<device id>` or `address:<address>`. |
| `ble_floorplan/ignore` | admins | `item` (an `id` of the candidates), optionally `ignored` (default true): stops or starts suggesting it; returns the candidates. The list is kept with the plan. |
| `ble_floorplan/scanner_system` | admins | `key`: returns the scanner's `model`, `manufacturer`, `integration`, `device_id`, `started` (`started_live` false for the last start known), `signal` (dBm), `firmware`, `firmware_latest` (when an update is available), `last_seen` (s), `in_range` (devices in the last minute), `mode`, `connectable`, `slots`, `slots_free`; null for what is not known. |
| `ble_floorplan/scanner_quality` | admins | With `key`: `rate` (`value`, `trackers`, `state`), `fidelity` (`n`, `bias`, `spread`, `outliers`, `shift` `{dx, dy, m}` or null, `state`), `contribution` (`worse`, `cells`, `share`, `state`), `findings` (`few_data`, `plan_position`, `site`, `device` (a Shelly) or `reception`, `redundant`, `good`), `since` (unix time the scanner started gathering) and `hours` (hours since, as far as they count). Without: `{scanner: {rate, fidelity, state}}`. States are `good`, `fair`, `poor`, `unknown`. |
| `ble_floorplan/add_scanner` | admins | `source`, optionally `name` (1 to 80 characters; without it the scanner's name in Home Assistant), `z` (default 1 m) and `floor`: puts a scanner in the middle of the plan, on the first floor without one. |
| `ble_floorplan/add_tracker` | admins | `device_id` or `address`, `name` (1 to 80 characters), optionally `height` (default 1 m): adds a tracker. |
| `ble_floorplan/remove_scanner` | admins | `key`: takes a scanner off the plan, with its pair corrections. |
| `ble_floorplan/remove_tracker` | admins | `key`: takes a tracker off the plan, with its pair corrections. |
| `ble_floorplan/set_scanner` | admins | `key` and any of `name` (1 to 80 characters), `x`, `y`, `z`, `floor`, `rssi_offset`, `paused`, `pair_offsets` (`{tracker: dB}`, null removes a pair). The key stays with a new name. |
| `ble_floorplan/set_tracker` | admins | `key` and any of `name` (1 to 80 characters), `height`, `height_min` and `height_max` (its own range of heights, null for height ∓ `height_spread`), `ref_power` (null for the default), `paused`, `pair_offsets` (`{scanner: dB}`). The key and the entity ids stay with a new name; the device takes it without a reload. |
| `ble_floorplan/set_settings` | admins | `settings`: the values to change; the others stay. |
| `ble_floorplan/calibration/start` | admins | `tracker`, `x`, `y`, optionally `height`, `floor` (the first without) and `auto_stop` (default off): starts a run (one at a time); with `auto_stop` it ends by itself once the scanners have enough. |
| `ble_floorplan/calibration/stop` | admins | Stops the run and saves the tracker's values; returns the run and `fit` (null when no scanner has three samples). |
| `ble_floorplan/calibration/list` | admins | Returns the runs with their sample counts; `samples: true` adds every sample. |
| `ble_floorplan/calibration/clear` | admins | Deletes every run, a going one too; the trackers and scanners keep their values. |
| `ble_floorplan/calibration/delete_stale` | admins | Deletes every finished run from another scanner setup and saves each affected tracker's values from its runs left (a tracker without one keeps its values); returns the runs, `deleted` and `fits` per tracker. |
| `ble_floorplan/calibration/delete` | admins | `run_id`: deletes a run and saves the tracker's values from the runs left; returns the runs and `fit`. |
| `ble_floorplan/calibration/fit` | admins | `tracker`: saves the tracker's values from its runs again and returns the `fit`. |
| `ble_floorplan/calibration/solve` | admins | Optionally `attenuation: true` to fit the exponent too, `walls: true` the loss per wall. Returns the proposal, with `error` (metres, `old` and `new`, over `runs`; null when too few runs to check on); nothing is written. |
| `ble_floorplan/calibration/accuracy` | admins | Returns per run the median position `error` in metres, the share in the right `room` and whether other runs gave the tracker's values (`independent`); the `median` over the independent runs. |
| `ble_floorplan/calibration/apply` | admins | `attenuation`, `wall_loss`, `trackers`, `scanners`, `pairs`, each optional: writes them into the plan. |
| `ble_floorplan/coverage/model` | admins | Optionally `tracker`, `level` (the elevation; the lowest without) and `probes` (up to 5 of `{x, y, z}`, z 1 m by default): returns `cells` (`[ix, iy, level, good scanners, HDOP]`, with probes also the level without them), `rooms` (`{name, cells: [poor, fair, good]}`), `cell` (m), `good_rssi`, `max_hdop`, `probe_offset`. Level 0 poor, 1 fair, 2 good. |
| `ble_floorplan/coverage/measured` | admins | Optionally `tracker` and `level`: returns `cells` (`[ix, iy, level, mean good scanners, mean miss in m, seconds]`), `rooms` (`{name, level, good, seconds}`, the level as a mean), `cell`, `good_rssi`, `max_hdop`, `days`, `change` (`at`, `reason`, the `days` from before the last change of the scanners or the calibration; null without) and `recording`. |
| `ble_floorplan/coverage/reset` | admins | Forgets the measured coverage. |
| `ble_floorplan/history` | admins | `day` (`YYYY-MM-DD`, UTC): returns `tracks` (`{tracker: [[unix time, x, y, room, level], …]}`, x and y null while not seen, the level only when not 0) and the stored `days`. |

Every number must be finite: NaN and infinity are refused.

### Repairs

A tracker whose Private BLE Device was removed from Home Assistant raises a repair issue; it goes once the device is back or the tracker is off the plan.

### Quality scale

`custom_components/ble_floorplan/quality_scale.yaml` lists every rule of Home Assistant's integration quality scale up to Platinum as done or exempt with a reason; `tests/test_quality_scale.py` checks it. `tests/test_contract.py` pins what this section lists: entity IDs, unique IDs, translation keys, attributes, the commands and the stores.

### Store

`.storage/ble_floorplan.floorplan` (the plan), `.storage/ble_floorplan.calibration` (the runs), `.storage/ble_floorplan.history` and one `.storage/ble_floorplan.history.<day>` per kept day (the timeline), `.storage/ble_floorplan.coverage` (the measured coverage), `.storage/ble_floorplan.quality` (the scanner quality, per hour).

## Installation

BLE Floorplan is part of the official catalog of the [Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/): you find it there by its name, with nothing to add first. There are three ways to install it, and each one is complete in itself. All need Home Assistant 2026.12 or later, with the Bluetooth integration, and nothing outside Home Assistant.

### Easy installation

Through the search in the Marketplace, the way for almost everyone.

1. Open **Settings → Marketplace** and search for **BLE Floorplan**.
2. Install it and restart Home Assistant.
3. **Settings → Devices & services → Add integration → BLE Floorplan.** There is nothing to fill in.
4. Open **BLE Floorplan** in the sidebar and set up the plan, see [The page](#the-page).
5. Add the card `custom:ble-floorplan-card` to a dashboard: it shows which tracker is in which room, or the plan with `mode: plan`.

### Alternative installation

By the link of the repository, if the search does not show BLE Floorplan.

1. Open **Settings → Marketplace → Add from link** (top right), enter `https://github.com/n-schilling/ha-ble-floorplan` as GitHub link and add it. This asks you to connect GitHub once.
2. Install **BLE Floorplan** and restart Home Assistant.
3. **Settings → Devices & services → Add integration → BLE Floorplan.** There is nothing to fill in.
4. Open **BLE Floorplan** in the sidebar and set up the plan, see [The page](#the-page).
5. Add the card `custom:ble-floorplan-card` to a dashboard: it shows which tracker is in which room, or the plan with `mode: plan`.

### Fully manual installation

Without the Marketplace, by copying the files yourself. Home Assistant then does not tell you about new versions: to update, repeat steps 1 to 4 with the newer release.

1. Open the [latest release](https://github.com/n-schilling/ha-ble-floorplan/releases/latest) and download **Source code (zip)**.
2. Unpack it. Inside is the folder `custom_components/ble_floorplan`.
3. Copy the folder `ble_floorplan` into the `custom_components` folder of your configuration directory, the one that holds `configuration.yaml`, so that it ends up as `custom_components/ble_floorplan`. Create `custom_components` if it does not exist yet.
4. Restart Home Assistant.
5. **Settings → Devices & services → Add integration → BLE Floorplan.** There is nothing to fill in.
6. Open **BLE Floorplan** in the sidebar and set up the plan, see [The page](#the-page).
7. Add the card `custom:ble-floorplan-card` to a dashboard: it shows which tracker is in which room, or the plan with `mode: plan`.

### Removal

**Settings → Devices & services → BLE Floorplan → ⋮ → Delete** removes the trackers' devices and entities, the stored plan, the calibration runs, the timeline, the measured coverage, the scanner quality, the repair issues, the page, the card's dashboard resource and its script on Home Assistant's pages. Then remove the integration in the Marketplace and restart. After a fully manual installation, delete the folder `custom_components/ble_floorplan` instead and restart.

## Development

```bash
uv venv --python 3.14 && uv pip install -r requirements_test.txt \
  -c "https://raw.githubusercontent.com/home-assistant/core/$(sed -n 's/^pytest-homeassistant==//p' requirements_test.txt)/homeassistant/package_constraints.txt"
scripts/check.sh
```

`scripts/check.sh` runs what CI runs: ruff, the changelog, link and translation checks (every language has every text of `strings.json`), mypy, the tests with full coverage, the page checks and hassfest in Docker. The page check is not part of CI: run `scripts/check.sh` before a release that changes the page.

The page checks start a throwaway Home Assistant with a made-up flat, reachable from this machine only. Made-up scanners (`scripts/panel/demo_ble`) hear made-up trackers, so the plan shows them where they are; no Bluetooth radio is touched. The checks drive the page and the card in a headless browser (plan and version, Home Assistant's frame with the five areas and the tab of each page, the stamp, Refresh and the cog on every page and subpage, the old addresses, trackers, subpages, ha-form edits, the confirmation before removing, the settings rows with their (i) and one save button, calibration, timeline, coverage, the scanner quality, the setup overview and the notices, the drawing, door contacts, the card for a user without administrator rights in the sizes its space allows and as a plan, phone width, dark mode, no page, no addresses and no readings for non-administrators) and stop Home Assistant again. They need their own environment:

```bash
uv venv --python 3.14 .venv-panel && uv pip install --python .venv-panel/bin/python -r requirements_panel.txt \
  -c "https://raw.githubusercontent.com/home-assistant/core/$(sed -n 's/^homeassistant==//p' requirements_panel.txt)/homeassistant/package_constraints.txt"
```

They use an installed Google Chrome, otherwise Playwright's Chromium (`.venv-panel/bin/python -m playwright install chromium`). The pictures in this README come from the same run; `--all-screenshots` keeps those of every check as well:

```bash
.venv-panel/bin/python -I scripts/panel/check_panel.py --browser chromium --screenshots docs/screenshots
```

Releases: CI runs on `dev`; once it is green, push that commit to `main`. CI does not run again there: the release workflow checks that CI passed for the commit, then tags the version from `manifest.json` and publishes a GitHub release with its CHANGELOG section; the Marketplace offers it as an update.

## License

Apache License 2.0, see [LICENSE](LICENSE).
