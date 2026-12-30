# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow [Semantic Versioning](https://semver.org/).

## [0.42.1] - 2026-12-30

### Changed

- The example automation in the README clears its notification once all scanners are back.

### Fixed

- An error shown on the page goes with the next *Refresh*; before, it stayed although the data had been fetched again.

## [0.42.0] - 2026-12-28

### Added

- *Calibration › Runs* shows the position error of every run in metres, and the median. The tracker's values come from its other runs for this, so a run does not confirm itself; the only run of a tracker is marked. New command `calibration/accuracy`.

### Changed

- *Fine-tuning* chooses the exponent and the wall loss by the smallest position error in metres instead of the best match of the signals, once there are enough runs to check on, and keeps the current values unless others are at least 10 % better. The proposal names the error before and after.

## [0.41.4] - 2026-12-28

### Fixed

- On a plan without rooms, *Setup › Floor plan* had no area to draw in, so the first room could only be added as YAML, and editing a floor raised a JavaScript error. The drawing area is now there from the start.

## [0.41.3] - 2026-12-21

### Changed

- The page shows the version at the bottom, with no room kept for a commit.
- The option *Position sensors* says where the coordinates are without it: on the page and in the timeline, not in attributes of the room sensor.

### Fixed

- Adding a scanner or a tracker (`add_scanner`, `add_tracker`) refuses an empty or blank name and one longer than 80 characters, as renaming does; names already saved stay as they are.

## [0.41.2] - 2026-12-16

### Fixed

- A scanner that reports its address in lower case, such as the BLE proxy of an SMLIGHT SLZB coordinator, gave no readings: its advertisements were not matched to the scanner on the plan, which keeps the address in capitals. They now are, for positions, quality and calibration runs.

## [0.41.1] - 2026-12-14

### Fixed

- On a plan with several floors, the runs on the *Calibrate* tab could mark a run as measured with another scanner setup (and count it in the warning) although *Remove outdated* would keep it: the page compared a scanner's height without its floor's elevation. It now compares the height above the ground, as the integration does.

## [0.41.0] - 2026-12-14

### Added

- *Remove outdated* in the runs on the *Calibrate* tab: one click (after a confirmation) deletes every run measured with another scanner setup. Each device measured in them gets its reference power and pair corrections anew from its other runs; a device without another run keeps its values. Runs whose setup was not recorded stay. WebSocket command `ble_floorplan/calibration/delete_stale`.

## [0.40.0] - 2026-12-02

### Changed

- Requires Home Assistant 2026.12 or later

## [0.39.0] - 2026-12-02

### Added

- Closed doors can be walls (*Closed doors are walls*, off by default): a door whose contact sensor has said closed for longer than *Door closed: open for* (60 s by default) is not passed by the shown position, so a tracker stays in a closed room instead of slipping through the wall. The delay covers the shown position's lag: someone who shuts a door behind them is not shut in on the plan. A sensor unknown or unavailable leaves the door open; presence does not depend on doors.

## [0.38.0] - 2026-12-02

### Added

- A door can name its contact sensor: in the drawing as *Door contact* beside the door, in the YAML as `{line: [x1, y1, x2, y2], door: binary_sensor.…}`. The page and the card draw the door shut or open as the sensor says; on the card a tap on it opens the sensor's dialog. Doors without a sensor, and plans saved before, stay as they are.
- Doors are drawn like on a building plan: an opening has a kind (passage, door, double door, sliding door), the end its hinges are on and the side it opens to. A door swings open with its arc, or lies shut in the opening, as its contact says; without one it is drawn open. In the drawing, *Kind* sets it and two buttons swap the hinges and flip the side; a new door is a door on hinges. Openings without a kind look as before.

## [0.37.0] - 2026-11-28

### Added

- A tracker's device can be deleted on its page in Home Assistant: the tracker leaves the plan, as when it is taken off on the integration's page. A device left over without a tracker can be deleted too.

### Fixed

- A tracker that gets a new address no longer keeps the old one on its device. Home Assistant finds a device by any of its addresses, so another tracker added later with the old address landed on the first tracker's device and shared it, and taking it off again left its entities behind. At setup every device is put right: only its own tracker and address, entities on the wrong device move to their own, those of trackers no longer on the plan go.
- Two trackers with the same address or the same Private BLE Device are refused in a plan.

## [0.36.3] - 2026-11-26

### Changed

- The card's texts follow the font size set in Home Assistant: their sizes and weights come from Home Assistant's variables, no longer from fixed pixels. With the default setting nothing changes but the note under the plan, which is 14 px instead of 13 px.

### Fixed

- The small buttons on the page (delete in the lists of calibrations and test points, zoom and play of the timeline) are small again. The page set their size with a variable Home Assistant 2026.11 no longer reads, so they had Home Assistant's full button size.

## [0.36.2] - 2026-11-26

### Changed

- Removing the integration stops loading the card's script on the pages of Home Assistant at once, no longer only after the next restart. A page that is open keeps the card it loaded.
- The repair issue of a tracker without a device belongs to the integration's entry, so Home Assistant removes it with the entry.
- The integration takes Home Assistant's classes and functions from the paths Home Assistant publishes them at. Nothing changes in what it does.

## [0.36.1] - 2026-11-26

### Fixed

- Home Assistant no longer logs a warning about a deprecated device lookup when *Trackers home* is set up. Nothing changes in what the sensor shows.

## [0.36.0] - 2026-11-26

### Changed

- **Breaking: the card shows an overview unless it is told otherwise.** The new view tells every user which tracker is in which room and how many are home, from entities only, in the size its space allows (`size`, or the rows it gets in a sections view), with every part switchable. The plan is the card's other view: add `mode: plan` to a card that should keep showing it.
- **Breaking: the plan view takes rotation and labels from the card's options**, set in its editor or in YAML, no longer per browser with buttons on the card. Scanners are drawn only with `show_scanners` (off by default).
- **Breaking: users who are no administrators get positions without the scanners' readings** from `ble_floorplan/get_floorplan` and `ble_floorplan/subscribe`: where a tracker is, not the raw position, distances and signal strengths. Tapping a tracker on the plan shows them its name and room; administrators see the readings as before.
- The card's editor has a field for every option, and the card picker shows a preview.
- The plan's drawing code is loaded only by a card in the view `plan`, no longer on every page of Home Assistant.

### Added

- **Trackers home** (`sensor`) on the integration's device: how many trackers are home, with the list of all trackers and the entities of their room and presence as an attribute, for dashboards.
- **Scanners unreachable** (`binary_sensor`, problem) on the integration's device: on while a scanner of the plan receives nothing, with their names. After a start of Home Assistant the scanners get a minute to connect before one counts as unreachable.
- `tests/test_contract.py` pins the interface the README lists.

## [0.35.3] - 2026-11-23

### Changed

- The repository passes the HACS validation without a skipped check: the brand images in the integration's `brand` folder are enough. Nothing changes in the integration itself.

## [0.35.2] - 2026-11-17

### Fixed

- On a phone with a notch or rounded corners (iPhone) the page's header was too high and the bar at the bottom ran off the screen.

## [0.35.1] - 2026-11-16

### Fixed

- A link within Home Assistant that changes only the query of the page's address (another scanner, `?view=quality`) shows that page: Home Assistant passes a new route only when the path changes, so the page reads the address itself. Back and forward follow it too.

## [0.35.0] - 2026-11-16

### Changed

- **The page is organised in five areas**, in Home Assistant's own frame for pages with tabs: *Live* (*Now*, *Timeline*), *Devices* (*Scanners*, *Trackers*), *Calibration* (*Measure*, *Runs*, *Fine-tuning*), *Analysis* (*Coverage*, *Scanner quality*) and *Setup* (*Overview*, *Floor plan*, *Positioning*, *Recording*). The areas are the header's tabs, at the bottom on a phone; the pages of an area are tabs below it. Opened without an address the page starts on *Live*, or on *Setup* while there is no floor plan. The addresses of before (`/ble-floorplan/scanners?key=…`, `/settings`, …) lead to the page that took their place.
- **Explanations sit behind an (i)** everywhere, in Home Assistant's tooltip, shown by hovering, tapping or Enter. On the page stay the state in one line (paused, not reachable, runs from another setup, …) and the one line that asks for a tap on the plan.
- **Settings** are Home Assistant's settings rows on *Setup → Positioning* and *Setup → Recording*, with the unit in the field and a name for screen readers; one **Save** button shows while something is changed and saves all of them.
- A scanner's page has the tabs *Overview*, *Quality* and *System*; the quality dialog and the folded system details are gone. The pair corrections are changed in one place, *Calibration → Fine-tuning*.
- New suggestions stand above the list of scanners or trackers, the ignored ones are folded below it (no longer in the settings).
- **Errors** read the same everywhere: one line by their kind (not set up, gone meanwhile, input does not fit, needs an administrator, …), what Home Assistant said behind the (i). The card shows the line alone.
- **Numbers** are written alike on the whole page, in the fields too: in the number format of the user's profile in Home Assistant (by default that of the language, so 0,25 in German), and a field takes a point or a comma. The fields are Home Assistant's text fields, as its number fields write a point whatever the language. The card follows the same format.
- Words: the section *Engine* is *Signal and position*, the room rules are *Room changes*, probe scanners are *test scanners*, the scanner's height is its *mounting height*, the cog is *Integration in Home Assistant*.

### Added

- *Live → Now*: notices of what needs a look (a scanner not reachable or of poor quality, runs from another scanner setup, new devices), each leading to it, and the trackers.
- *Setup → Overview*: the five steps of the setup (floor plan, scanners, trackers, calibration, coverage) with their state and the way to the next open one; the version of the integration is shown here.
- *Analysis → Scanner quality*: reception, fidelity and state of every active scanner in one table; a row opens the scanner's quality.
- The typical heights of a run are chips.
- **The plan with the keyboard:** where a point is to be placed (the place of a run, a scanner being moved, a test scanner), Tab reaches the plan and the arrow keys move the point the way they point on the screen, also on a rotated plan, by 10 cm or with Shift by 1 m; on the coverage Enter places the test scanner. The plan shows a focus ring.

### Fixed

- German: the buttons to pause a scanner or a tracker read *Anhalten* (the timeline's word), as one text key was written twice; a test now finds a key written twice.
- The quality of a scanner read *good* in the list while its page said *too little data*: while reception or fidelity still lacks data, a scanner good in the other is *good so far* everywhere.
- The samples of a scanner that is paused or not on the plan are kept to the window as well, instead of growing.
- A position on a level without rooms is kept in the whole site, no longer put at the corner of the plan.

## [0.34.0] - 2026-11-16

### Added

- The **device temperature** in a scanner's system details: the temperature the device behind the scanner measures of itself, such as the chip of an ESP32 (ESPHome's internal temperature sensor) or a Shelly's device temperature. Taken from a diagnostic temperature sensor of the device, else one named for it (CPU, internal, chip, …), else its only temperature sensor; left out when the device has none.

## [0.33.0] - 2026-11-15

### Added

- *Loss per wall* (`wall_loss`, 0 dB = off): what a wall between scanner and tracker takes from the signal. The walls are counted on the plan, from each scanner to where the tracker was last measured (a wall is a piece of a room's outline without an opening; the wall two rooms share counts once, the one a scanner is mounted on not at all), and their loss is added back before the distance, so a scanner behind a wall is not taken for far away. The coverage model takes the loss off, so the coverage and the scanners' contribution see the walls too.
- The calibration fits the loss per wall on demand (*Fit the wall loss too*; `calibration/solve` with `walls: true`, `calibration/apply` with `wall_loss`), from runs with different walls between them and a scanner. A tracker's own values after a run take the loss as set.

## [0.32.0] - 2026-11-15

### Added

- *Wall tolerance* (`wall_tolerance`, 0.5 m): with *Through walls only at doors* on, a measured position at most this far behind a wall is taken as noise. The shown position stays in its room and slides along the wall, 0.1 m inside, instead of heading for a door and through it into the next room. Farther behind, it goes by the door as before, step by step with the smoothing, so a short swing moves it towards the door only a little. 0 keeps the old behaviour.

## [0.31.0] - 2026-11-15

### Added

- The height of a tracker as a range: trackers are carried in a pocket, lie on a table or in bed. With *Height as a range* (`height_uncertainty`, on by default) a tracker counts anywhere from its own *Carried from* to *Carried up to* (`height_min`, `height_max`), or its height ± *Height range* (`height_spread`, 0.4 m) without them. The distance on the floor is the middle of what the range allows, and how much it leaves the distance open lowers the scanner's weight, against a scatter of the signal of 4 dB. A scanner mounted high and close by counts less; a line of sight shorter than the height difference no longer drops the distance to 0 at once. Off, the fixed height is taken as before.
- The scanner quality's fidelity solves with the same weights.

## [0.30.0] - 2026-11-15

### Changed

- Scanner quality: the contribution counts how precisely positions would be found without the scanner, not only whether a cell stays covered. A cell counts as worse when its level drops or its expected position error grows by a quarter or more; the error weighs each good scanner by its distance, so a near scanner counts much and a far one little. In a flat with many scanners every cell used to stay covered without any one of them, and nearly every scanner showed *Hardly a contribution*. Fair now starts at 5 % (was 3 %), so a second scanner right beside another stays poor.
- The tile reads "… cells would be less precise without it", the finding names both: covered worse or located less precisely.

## [0.29.0] - 2026-11-15

### Added

- Rooms can be left out of the tracking: *Relevant for tracking* in the drawing, `tracked: false` in YAML. Trackers are still placed in such a room and the *Room* sensor still names it, but its cells are left out of the coverage (model and measurement) and so of the scanners' contribution, and *Where to measure* does not ask for runs there. It is drawn faintly. Meant for a terrace or a garden nobody needs to be found in.

## [0.28.2] - 2026-11-15

### Fixed

- Scanner quality: each scanner counts from its own start instead of one start for all. A scanner that came in later no longer looks deaf against those that counted longer: its reception is held against the others only over the time since its start, in its first hour against what they took after it. *Gathered since* names the scanner's own start, and the hours are the time gone by, no longer the hours begun.
- Moving a scanner, changing its height, offset or pair corrections starts its quality afresh; figures of the old setup are dropped. A scanner taken out of the plan is forgotten.
- The finding of a low reception blames the device only on a Shelly; on other scanners it points at the place (far from the trackers, or shielded).

## [0.28.1] - 2026-11-14

### Changed

- README: seven current screenshots (a tracker, the drawing with floors and stairs, a guided calibration run, the coverage, the quality of a scanner, the card, a phone in dark mode) instead of nine of an older version.
- Development: the page checks keep only the README's pictures in the screenshot directory; `--all-screenshots` keeps those of every check.
- Development: types-PyYAML 6.0.12.20261103.

## [0.28.0] - 2026-11-14

### Changed

- The *Floor plan* tab edits the plan one way at a time: **Draw** or **YAML**, chosen at the top and kept. Drawing starts right away, without a button first; **Save** and **Discard** act once something changed, and the choice is locked while changes are unsaved. The YAML field fits the window and scrolls in itself.
- The (i) beside a switch on the *Settings* tab lines up with it.

## [0.27.0] - 2026-11-14

### Changed

- The scanner quality is kept in storage (`.storage/ble_floorplan.quality`), written every five minutes and on an unload: a restart no longer starts it afresh.
- How many hours it looks back over is a setting: *Scanner quality → Hours looked back over* (`quality_hours`, 24 by default, 1 to 720); a shorter time drops the older hours.
- Every setting has an (i) beside it that opens a short explanation below it.

## [0.26.0] - 2026-11-14

### Added

- Suggestions can be ignored: **Ignore** beside **Add** for scanners and trackers. Ignored ones are no longer offered and are listed under *Ignored suggestions* on the *Settings* tab, each with **Suggest again**. The list is kept with the plan (`ignored`).
- `ble_floorplan/ignore`; `ble_floorplan/candidates` gives every suggestion its `id` and returns the `ignored` ones.

### Changed

- The cards *Add scanner* and *Add tracker* are left out while there is nothing new to add.
- The buttons under a card stay in order where the sheet is narrow: the right group moves to a line of its own instead of wrapping button by button.

## [0.25.0] - 2026-11-14

### Added

- Scanner quality: reception against the best scanner, fidelity (the spread of the scanner's misses against the position the other scanners give, and the shift its misses suggest) and contribution to the coverage, over the last 24 hours in memory. A light per scanner in the list; on a scanner's page **Details** opens the three figures with the findings: too little data, check its place in the plan (with a look at the suggested place), the site disturbs it, it receives seldom, hardly a contribution, or well placed.
- `ble_floorplan/scanner_quality`.

## [0.24.0] - 2026-11-14

### Added

- Floors and buildings: one plan for the whole site, the floors of a building above each other at their elevation, a garage, garden house or guest house as buildings of their own. Rooms, openings, stairs and scanners belong to a floor; a scanner's height counts from it. A floor names its floor of Home Assistant (`ha_floor`, by id or name).
- The floor of a tracker: the position is solved for every level (the floors at one elevation) with the loss of the ceilings between scanner and tracker (*Loss per ceiling*, 10 dB); the level that fits the scanners best in three dimensions is taken after a margin and a hold time. New settings: *Change floors only over stairs* (stairs join two floors), *Leave a building only through its doors*, *Loss per ceiling*, *Floor change: better by*, *Floor change: hold time*.
- Positions carry `floor` and `level`; the timeline keeps the level; calibration runs keep their floor and the solver measures in three dimensions with the ceiling loss; the coverage is per level.
- The drawing on the *Floor plan* tab: rectangular and polygon rooms, doors on a wall, stairs, floors and buildings; select, move, drag corners, add corners, undo; room name, area, floor, zone, outdoor; corners snap to the grid and to rooms, also of the floor below, drawn faintly underneath. The YAML stays as the second way.
- The page and the card show one level at a time with a switch on the plan; opening a scanner or tracker shows its level.
- `set_layout` takes `layout` as data and returns the plan; `add_scanner`, `set_scanner` and `calibration/start` take `floor`; `coverage/model` and `coverage/measured` take `level`.

### Changed

- *Through walls only at doors* holds the walls inside a building; the walls a step leaves a building through follow *Leave a building only through its doors* (on).

## [0.23.0] - 2026-11-14

### Added

- Guided calibration: a going run shows per scanner a bar, its samples, how well their mean is known (± dB) and whether it has enough, hears the tracker too seldom to wait for, or hears nothing, and how long the run has been going.
- A run can end by itself (on by default on the page): after at least 45 s once one scanner has enough and every other has enough or hears the tracker too seldom, at the latest after 5 minutes. A scanner has enough with 30 samples, or with 15 whose mean is known to 1 dB. The page then says that it ended and what the stop saved.
- Typical heights for a run in one tap: floor, table, pocket or wrist, in the hand.
- *Where to measure*: per room and tracker the runs that fit the scanners as they stand, the rooms without one marked, and per tracker how many rooms are measured.
- `ble_floorplan/calibration/start` takes `auto_stop`; the calibration event carries `progress` while a run goes, `stopped` after a stop, and `guide`.

### Changed

- While a run goes, its progress is sent every second, also when no position changes.

## [0.22.0] - 2026-11-14

### Added

- Coverage: the measurement keeps what it was measured with, the scanner setup (places, heights, paused) and the calibration values (offsets, pair corrections, reference powers, exponent, maximum distance). When one of them changes while days are measured, the *Measured* card names how many days are from before the change, when it was and why, with **Start anew** right there; the days measured after it count as current. Kept over restarts; a reset clears it. Where a sample lands, which scanners count for it and how far their circles miss all follow from these values. Days are the unit: the day of a change itself counts as before it when it had samples then.
- `ble_floorplan/coverage/measured` returns `change` (`at`, `reason` *scanners* or *calibration*, `days`), null without such days.

## [0.21.0] - 2026-11-14

### Added

- Calibration: every run keeps where the scanners stood when it started. The list marks a run whose setup changed since, naming each scanner moved (by more than 5 cm, height included), added or removed, and says above the table how many runs no longer fit. Runs recorded before show *scanner setup not recorded*.
- Calibration: the date and time of every run.
- Calibration: **Delete all** removes every run, a going one too, after a confirmation; the values saved from them stay. WebSocket command `ble_floorplan/calibration/clear`, for administrators.
- The run summaries of `ble_floorplan/calibration/list` and the subscription carry `scanners` (`{key: [x, y, z]}`) when it was recorded.

## [0.20.0] - 2026-11-14

### Added

- **Pause** a scanner or a tracker on its page, and **Resume** it there; it stays paused over a restart. A paused scanner adds nothing to the positions, the coverage model and the calibration, is not marked as not reachable and counts neither as active nor as missing in *Active scanners* (attribute `paused` lists it, `total` leaves it out). A paused tracker gets no position, its entities are unavailable rather than away, and it starts afresh when resumed. Both are drawn grey with *paused* on the plan, in the lists, in the tooltips and on the card.
- `ble_floorplan/set_scanner` and `ble_floorplan/set_tracker` take `paused`; the plan stores it only when set.
- A page check that pauses and resumes a scanner and a tracker.

### Changed

- The room sensor carries only `area_id` as attribute. The position, the nearest scanner, the scanner count and the distances changed with every advertisement and wrote a recorder row each second (some 55,000 a day per tracker) although the room changed only a few dozen times; they remain on the page and in the timeline.
- A tracker that is briefly not seen keeps its last room until it counts as away (*away_seconds*), instead of turning unknown after 30 seconds; unknown now means away.

## [0.19.2] - 2026-11-14

### Fixed

- The system details find when a device last started also from a sensor of Home Assistant's *uptime* device class, as Shelly devices have it; before, only timestamp sensors counted, so a Shelly scanner showed no running time.
- The firmware is read from the stable update entity when a device also has a beta one.

## [0.19.1] - 2026-11-14

### Fixed

- The system details no longer use device registry calls that Home Assistant marks as deprecated (`async_get_device`, `DeviceEntry.primary_config_entry`); they logged a warning each time a scanner's page was opened.

## [0.19.0] - 2026-11-14

### Added

- A scanner's page names what the scanner is, in one line at the top: the model of the device it runs on and its integration (for example *ESP32 · ESPHome*, *Shelly Plug PM Gen3 · Shelly*), or the maker of a built-in adapter.
- **System details**, folded away at the bottom of a scanner's page and secondary to its own details: how long the device has been running (the last start when it is unavailable, from the recorder), its Wi-Fi signal, its firmware with a note when an update is available, when the scanner last received anything, how many devices it heard in the last minute, its scan mode, its connection slots and a link to the device in Home Assistant. Read from the entities of the device the scanner runs on and from Home Assistant's Bluetooth; what a device does not tell is left out. The page fetches them every 10 seconds while they are shown and remembers per browser whether they are open.
- WebSocket command `ble_floorplan/scanner_system`, for administrators.
- A page check for the system details.

## [0.18.0] - 2026-11-14

### Added

- A scanner that received nothing for over a minute, or that Home Assistant no longer has, is marked as **not reachable**: drawn as a red dashed outline on the plan of the page and of the card, red in the scanner list, with a warning on its page, and named in the tooltip and in a tracker's table. The same rule as the *Active scanners* sensor.
- `ble_floorplan/get_floorplan` and `ble_floorplan/subscribe` carry `offline`, the keys of those scanners; the subscription looks every 10 seconds and sends `{offline}` when it changed, because a silent scanner need not change any position.
- A page check for a silent scanner.

## [0.17.1] - 2026-11-13

### Fixed

- Coverage: a cell on the plan's far edge, which reaches past the outer wall, now counts for the room inside it. Its plain centre lay outside every room, so the model left the strip along that wall out and the measurement counted the cell for no room. Such a cell is drawn up to the wall only.

## [0.17.0] - 2026-11-13

### Added

- A *Coverage* tab on the page: where the scanners can place a tracker well and where not, as coloured cells of half a metre over the plan (good: three scanners or more at −85 dBm or louder that lie around the place; fair: two; poor: one or none), with a table of the rooms, worst first. For one tracker or all of them.
- **Model:** predicted from the scanners' places, heights, offsets and pair corrections, the tracker's reference power and the path loss exponent. **Probe scanners** placed by tapping the plan (up to five, nothing saved) show what a new scanner would change; the cells they make better are outlined.
- **Measured:** every second, a seen tracker adds to its cell how many scanners received it well, how they lay around it and how far their circles missed. Recorded while the timeline is on and kept as many days, in `.storage/ble_floorplan.coverage`; **Start anew** forgets it. The page fetches it again every minute.
- WebSocket commands `ble_floorplan/coverage/model`, `ble_floorplan/coverage/measured` and `ble_floorplan/coverage/reset`, for administrators.
- The page checks test the coverage: model cells, a probe scanner placed by a tap, the measured cells.

## [0.16.0] - 2026-11-12

### Added

- Renaming a scanner or a tracker on the page: *Edit* has a **Name** field. The key stays, and with it the entity ids, the pair corrections and the calibration runs; a tracker's device and its entities take the new name without a reload, and a name given to the device in Home Assistant stays on top of it.
- `ble_floorplan/set_tracker` and `ble_floorplan/set_scanner` take `name` (1 to 80 characters, spaces around it are cut).
- The page checks rename a tracker in the form.

## [0.15.0] - 2026-11-11

### Changed

- One header row like on Nico's other pages: the integration's icon (from its brand folder, as Home Assistant serves it), the name and right after it the tabs; the second row with the tabs is gone, so the plan gets more room. Subpages keep the back arrow and their name. On a phone the tabs stay at the bottom.
- The page checks test the header row on every tab: the icon loads, it sits left of the name, the tabs in the same row right after the name, no icon and no tabs on subpages, icon and name without tabs on a phone.

## [0.14.0] - 2026-11-11

### Added

- The same header on every tab and subpage of the page as on Nico's other integrations and apps: *As of HH:MM:SS* (when the page last got its data, left out on a phone), **Refresh** (fetches the plan, the positions, the floor plan YAML, the scanners on offer and the timeline again over the WebSocket, without reloading the page; a floor plan typed but not saved stays) and the cog, which opens the integration on *Settings → Devices & services* inside the app.
- The page checks test the header on every tab and subpage, that Refresh fetches again, spins and sets the stamp, and that the cog opens the integration's page without reloading.

### Changed

- The CI job *Page* uses the runner's Google Chrome and installs Playwright's Chromium only where there is none.

## [0.13.0] - 2026-11-10

### Added

- The page shows the version at the bottom, and for a test deployment the commit (`scripts/deploy.sh` writes it).
- Page checks in a real browser against a throwaway Home Assistant with a made-up flat and made-up scanners (`scripts/panel/check_panel.py`), in `scripts/check.sh` and as the CI job *Page*; they also render the screenshots of the README.
- `scripts/check.sh` runs locally what CI runs; `scripts/deploy.sh` copies the integration to a Home Assistant OS host for a test before a release.
- Diagnostics: settings, scanners and trackers as "Scanner 1", "Tracker 1" with their readings, without names, addresses, device ids, rooms, areas or the timeline.
- A repair issue for a tracker whose Private BLE Device was removed.
- Icons for *Active scanners* and *Presence*.
- `quality_scale.yaml`: every rule of the quality scale up to Platinum, done or exempt with a reason, checked by a test.

### Changed

- The page is built from Home Assistant's own elements: top app bar with the menu button, cards, buttons, icon buttons, alerts and forms with Home Assistant's selectors. A scanner or a tracker opens as a subpage with a back arrow, and removing one asks first in the page instead of a browser dialog.
- The scripts of the page and the card are loaded with a hash of their content, so a browser fetches every change.
- Requires Home Assistant 2026.11. The tests run on `pytest-homeassistant` 2026.11.1; the README follows the Marketplace and has the screenshots in `docs/screenshots`.
- Changing a setting other than *Days kept* no longer prunes the timeline.
- Adding or removing a tracker on the page no longer reloads the integration: its device and entities come and go at once.

### Fixed

- NaN and infinity are refused in every number; storage kept them as null, and the integration then no longer started.
- A file in `.storage` that cannot be read stops the setup with its name and leaves it as it is; a timeline day that cannot be read is left out with a warning.
- Turning the timeline off deletes today's track for good; a write scheduled before could bring it back.
- A tracker of a Private BLE Device is found again after its device tracker was renamed or created anew.
- A calibration run that a reload ends (adding a tracker, say) saves the tracker's values, as a stop does.
- Removing the integration removes the card's dashboard resource; adding it again brings it back.
- Devices of trackers taken off the plan are removed the way Home Assistant 2026.11 expects.
- The card and the page leave no subscription behind when they are closed while it is set up, and after a failure (integration not loaded) try again every 30 seconds instead of with every state change or never.
- The layout YAML is limited to 200,000 characters.

## [0.12.0] - 2026-11-02

### Added

- An option of the entry, **Position sensors** (**Configure** on the integration): only with it does every tracker get the sensors *Position X* and *Position Y*.

### Changed

- The position sensors are off by default. Without the option they are removed at the next start; the coordinates stay attributes of the room sensor, and the page and the timeline show the way.

## [0.11.2] - 2026-11-01

### Removed

- The pencil on the card and the button that led from an empty card to the page: the card only shows, for administrators as well; the page is in the sidebar.

## [0.11.1] - 2026-11-01

### Added

- Zoom and pan the plan, on the page and on the card: pinch with two fingers, the buttons in the corner (in, out, whole plan), the mouse wheel on the page, Ctrl and the wheel or a trackpad pinch on the card. Zoomed in, dragging moves the plan; a tap still selects, places a scanner or sets a run's position. The page keeps the zoom from tab to tab; rotating shows the whole plan again.

### Fixed

- The page takes the height of the window: in Home Assistant it grew with a tall plan, and the plan could only be seen by scrolling.
- On the card, swiping over the plan scrolls the dashboard again as long as the plan is not zoomed in.

## [0.11.0] - 2026-11-01

### Added

- A page of its own: **BLE Floorplan** in the sidebar of administrators, in the look of Home Assistant's settings pages, with the tabs *Floor plan*, *Scanners*, *Trackers*, *Calibration*, *Timeline* and *Settings*. The plan is on every tab but the settings, with the trackers live and the details next to it; on a phone the plan sits on top and the tabs at the bottom. Links like `/ble-floorplan/trackers?key=<tracker>` open a tracker or a scanner directly.
- A new scanner goes straight on to being placed: tap the plan where it is, or drag it.
- The calibration tab shows where every run was taken, as dots in the colour of its tracker.

### Changed

- The card only shows: the plan with the trackers live, readings on hover or tap, distance circles of a tapped tracker, rotation and labels. Setting up, calibrating, the timeline and the settings moved to the page; administrators get a pencil on the card that opens it at the scanner or tracker tapped.
- The card and the page share one module for the drawing of the plan; every import carries the version, so a browser that cached a release fetches the next one.
- README images show the page and the card.
- Users who are no administrators get the plan as the card draws it: no Bluetooth addresses of scanners and trackers, no device ids, no corrections, no settings and no calibration runs.
- The clock labels of the timeline get the room they need, for a 12-hour clock and with seconds.

## [0.10.0] - 2026-10-26

### Changed

- A calibration run saves its results: stopping it fits the tracker's reference power and its correction per scanner from all of its runs, with the scanner offsets and the exponent as they are, and saves them at once; the tracking uses them from the next second. The tracker panel shows what was saved and the error before and after. Deleting a run fits the tracker from the runs that are left. Until now a run only went into the proposal in the gear, which stayed unapplied unless *Apply* was pressed.
- The proposal in the gear (*Compute*, *Apply*) stays for the offsets of the scanners and the exponent, which hold for every tracker.

### Added

- `ble_floorplan/calibration/fit` saves a tracker's values from its runs on request; `calibration/stop` and `calibration/delete` return the `fit`.

## [0.9.0] - 2026-10-26

### Added

- Timeline: the clock of the card opens a bar next to the plan. Drag it to a moment of the last days or let it play at 1× to 1800×; the trackers move on the plan as they did, with their way over the two minutes before. A bar per tracker shows when it was seen. Kept for *Days kept* (`history_days`, new setting, 0 = off, at most 30) in one store per day; only administrators can read it (`ble_floorplan/history`).

### Changed

- The *Room* sensor's `x`, `y`, `nearest_scanner`, `scanner_count` and `distances` are no longer recorded: they changed with every advertisement and put a new attribute set into the recorder every second. The state and `area_id` are recorded as before.
- *Position X* and *Position Y* are rounded to a decimetre; the smoothed position crept by millimetres and wrote a new state nearly every second.

### Fixed

- A tracker in a room without a name had the *Room* state of an empty text; it is unknown now.

## [0.8.1] - 2026-10-23

### Fixed

- *Presence* stayed `home` after the tracker left when the local Bluetooth adapter of the host is bonded with it: the adapter keeps the device in its cache with the last RSSI after the advertisement expired, and the coordinator took each read of it as a new sample at the current time. A device without an advertisement timestamp is skipped now.

### Changed

- README rewritten: features first, an animated overview of the card, a table of all settings, one table of the WebSocket commands; no references to other integrations it does not need. The privacy test checks GIF images as well.

## [0.8.0] - 2026-10-22

### Added

- Rooms link to areas of Home Assistant: `area` with the area's id or name; the *Room* sensor carries the area of its room as `area_id`. An unknown area is refused when the plan or the layout is saved.
- *Presence* (`device_tracker`) per tracker: `home` while a scanner of the plan saw it within `away_seconds` (new setting, 120 s), `not_home` after that, unknown right after a start of Home Assistant until the tracker is seen or the time passed. It can be assigned to a person.
- *Active scanners* (`sensor`) on the integration's own device: the scanners of the plan that received anything within the last minute, with the active and inactive ones as attributes.

## [0.7.0] - 2026-10-22

### Removed

- The WebSocket command `ble_floorplan/import` for the configuration of the earlier dashboard card, with its matching by Bermuda's sensor names. The floor plan, the scanners and the trackers are set up in the card since 0.6.0.

### Changed

- The setup dialog and the card without a plan point to the gear of the card instead of the import.

## [0.6.1] - 2026-10-22

### Fixed

- The list of trackers to add read `DeviceEntry.config_entries`, which Home Assistant 2026.10 deprecates (a device belongs to one entry); it reads `config_entry_id` now.

### Changed

- The floor plan as YAML leaves out the defaults (`zone: false`, `outdoor: false`, `label: true`).

## [0.6.0] - 2026-10-22

### Added

- Setting up in the card, without the WebSocket API: the gear has sections for the floor plan (rooms and openings as YAML, with a commented template while the plan is empty), the scanners and the trackers. Scanners are chosen from those Home Assistant has, trackers from the Private BLE Devices and the devices with a fixed Bluetooth address; new scanners land in the middle of the plan. Both can be taken off the plan again.
- WebSocket `ble_floorplan/candidates`, `add_scanner`, `add_tracker`, `remove_scanner`, `remove_tracker`, `get_layout`, `set_layout`.
- README: *Getting started*, from the installation to the first position, with a screenshot of the setup.

### Changed

- An empty plan shows the way to the gear instead of a hint at the WebSocket API; the sections of the gear fold.

## [0.5.0] - 2026-10-22

### Added

- Walls: the shown position passes a wall only through an opening of the plan. A step that would cross a wall heads for the door of its room that lies best on the way to the measured position and goes through it; in a room without a door the position stops before the wall. Setting `walls` (on by default), switchable in the card.
- Screenshots in the README, rendered from the example flat of the tests; a privacy test makes sure every image in the repository carries pixels only.

### Changed

- Number fields of the card show their values in the language of Home Assistant and take a point or a comma as the decimal sign.
- The distance circles stay inside the map of the card.

## [0.4.0] - 2026-10-22

### Added

- WebSocket `ble_floorplan/set_tracker` (`key`, `height`, `ref_power` or null for the default, `pair_offsets` per scanner, null removes a pair) and `ble_floorplan/set_settings` (`settings`: the values to change; the rest stays). Neither reloads the entry.
- `ble_floorplan/set_scanner` takes `rssi_offset` and `pair_offsets` per tracker as well; `x` and `y` are optional now and stay as they are when left out.

### Changed

- The card is the plan: tapping a tracker or a scanner opens its panel with the details and, for admins, the actions. The tracker panel edits height, reference power and pair corrections and starts a calibration run (tap the plan for the true position); the scanner panel moves the scanner and edits position, height, offset and pair corrections. The gear opens the settings in sections (display, engine, motion, rooms, robust weights) and the calibration with the runs, the proposal and apply. The table under the plan and the header buttons are gone; rotation and labels are set on the card.
- The visual editor of the card offers the title only. `rotation` and `show_*` in the card configuration still work as defaults.

## [0.3.0] - 2026-10-22

### Added

- Motion rules for the shown position, all in the settings: `max_speed` (1.5 m/s) caps how fast it moves; a raw position farther than `jump_distance` (2 m) away is followed only once it stayed there for `jump_confirm_seconds` (3 s), meanwhile the position holds; the step after a confirmed jump is as large as if it had been followed all along.
- Room hysteresis: the *Room* sensor changes only after the position lay in another room for `room_hold_seconds` (5 s) and at least `room_margin` (0.3 m) away from that room's walls the whole time.
- Robust weights in the trilateration: with four or more scanners, a scanner whose distance the others contradict by more than `robust_residual` (1 m), while they agree with each other, loses weight in proportion to the square of the miss. Three scanners leave no way to tell which one is wrong and stay as they were.

### Changed

- All four rules are on by default; 0 switches each off (`jump_distance`, `max_speed`, `robust_residual`, `room_hold_seconds` and `room_margin`).

## [0.2.0] - 2026-10-22

### Added

- Calibration mode: a run records the raw RSSI of every scanner while a tracker sits at a known place (`ble_floorplan/calibration/start` with the tracker, its true position and optionally its height, `…/stop`, `…/list`, `…/delete`). The runs live in a store of their own; a run that is going when Home Assistant stops ends with its last sample.
- Adjustment over all finished runs (`ble_floorplan/calibration/solve`): least squares over the log-distance model with the true distances gives the reference power of every tracker, the offset of every scanner (averaging zero) and, on request, the path loss exponent; what the fit leaves per pair scanner × tracker becomes the pair's correction. The result is a proposal with the current and the proposed value of every parameter and the RMS error before and after; `ble_floorplan/calibration/apply` writes what it is given into the plan and reloads the entry. Nothing is applied by itself.
- `pair_offsets` in the floor plan: a correction in dB per scanner and tracker, added to the scanner's offset for that tracker only.
- The card has a calibration mode for admins: tap the plan for the true position, start and stop a run, the runs with their sample counts per scanner, compute with a preview of every change, apply.
- `ble_floorplan/subscribe` sends the runs with the snapshot, on every change, and with the positions while a run is going.

### Fixed

- A subscription of the card now follows a reload of the entry (after `set_floorplan`, `import` or `apply`) with a fresh snapshot instead of going quiet.

## [0.1.0] - 2026-10-22

### Added

- One config entry *BLE Floorplan*; the floor plan (rooms, openings), the scanners (position, height, RSSI offset) and the trackers (fixed address or Private BLE Device, height, reference power) live in a versioned store of the integration.
- Position engine: per tracker the RSSI of every scanner from Home Assistant's Bluetooth stack (median of a short window, advertisements older than 30 s count as not seen), distance by the log-distance path loss model, projected onto the floor from the scanner's height, weighted Gauss-Newton trilateration, clamping into the rooms, time-based smoothing with a dead zone, room by polygon.
- Sensors per tracker: *Room* (with position, nearest scanner, scanner count and the distance of every scanner as attributes), *Position X* and *Position Y* (diagnostic).
- WebSocket API: `ble_floorplan/get_floorplan`, `ble_floorplan/subscribe` (plan and live positions), `ble_floorplan/set_scanner` (move a scanner, set its height), `ble_floorplan/set_floorplan`, `ble_floorplan/import` (the configuration of the earlier dashboard card plus its saved scanner positions).
- Lovelace card `custom:ble-floorplan-card`, served by the integration and registered as a dashboard resource: draws the plan with the live positions, rotation, three label switches, tooltips with distances, distance circles for the selected tracker, drag scanners into place and set their heights (admins).
