// BLE Floorplan: what the card and the panel share. The texts, the drawing of
// the floor plan with its scanners and trackers, the hover tooltip and the
// icons. The plan comes from the integration over the WebSocket API; this
// module only turns it into SVG.
export const VERSION = "0.42.0";

export const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);

export const COLORS = ["#e8590c", "#1c7ed6", "#2f9e44", "#ae3ec9", "#f59f00", "#0c8599"];

// The panel in the sidebar
export const PANEL_PATH = "/ble-floorplan";

const TEXTS = {
  en: {
    title: "BLE Floorplan", rooms: "Rooms", scanners: "Scanners", trackers: "Trackers",
    labels: "Labels", rotate: "Rotate the plan by 90°", settings: "Settings", close: "Close", back: "Back",
    edit: "Edit", move: "Move", save: "Save", cancel: "Cancel", remove: "Remove", measure: "Calibration run",
    start: "Start run", stop: "Stop run", circles: "Circles", tracker: "Tracker", scanner: "Scanner",
    room: "Room", count: "scanners", notSeen: "not seen", ignored: "ignored", position: "Position",
    height: "Height", heightMin: "Carried from", heightMax: "Carried up to", refPower: "Reference power", default: "default", offset: "Offset",
    pairs: "Pair corrections", none: "none", hears: "Hears", heardBy: "Heard by",
    system: "System details", sysUptime: "Running for", sysLastStart: "Last start", sysUnavailable: "unavailable",
    sysSignal: "Wi-Fi signal", sysTemperature: "Device temperature", sysFirmware: "Firmware", sysUpdate: "update to {v} available",
    sysLastSeen: "Last received", sysAgo: "{t} ago", sysInRange: "Devices in range", sysInRangeHint: "last minute",
    sysMode: "Scan mode", sysActive: "active", sysPassive: "passive", sysSlots: "Connection slots",
    sysSlotsUsed: "{used} of {n} in use", sysReceiveOnly: "none, receive only", sysDevice: "Device",
    sysOpenDevice: "Open in Home Assistant", sysNotInHa: "not in Home Assistant",
    paused: "paused", pause: "Pause", resume: "Resume", pausedNote: "Paused", resumedNote: "Resumed",
    pausedScannerHint: "Paused: this scanner adds nothing to the positions and does not count as an active scanner until you resume it.",
    pausedTrackerHint: "Paused: this tracker gets no position and its entities are unavailable until you resume it.",
    offline: "not reachable", offlineHint: "This scanner has received nothing for over a minute. Is it powered and connected to Home Assistant?",
    hintMeasure: "Tap the plan where the tracker lies, then start.",
    hintMove: "Tap the plan where the scanner is, or drag it; then save.", runs: "Runs", duration: "Length",
    delete: "Delete", fitExponent: "Fit the exponent too", fitWalls: "Fit the wall loss too", wallLoss: "Loss per wall", perWall: "per wall", compute: "Compute", apply: "Apply",
    preview: "Proposal", now: "now", proposed: "proposed", obs: "observations", exponent: "Exponent",
    rms: "RMS error (dB)", applied: "Applied.", saved: "Saved.", display: "Display", engine: "Signal and position",
    motion: "Motion", roomRules: "Room changes", robust: "Robust weights", attenuation: "Path loss exponent",
    refDefault: "Default reference power", maxDistance: "Largest distance",
    smoothing: "Smoothing", minMove: "Dead zone", clamp: "Keep trackers in the rooms",
    clampOutdoor: "Outdoor areas count as rooms", maxSpeed: "Top speed",
    jumpDistance: "Jump distance", jumpConfirm: "Jump confirmation",
    walls: "Through walls only at doors", wallTolerance: "Wall tolerance",
    exteriorDoors: "Leave a building only through its doors", closedDoors: "Closed doors are walls", doorHold: "Door closed: open for", floorsSec: "Floors", floor: "Floor",
    ignore: "Ignore", unignore: "Suggest again", ignoredTitle: "Ignored suggestions",
    ignoredHint: "Scanners and devices the page no longer offers to add, so new ones stand out.",
    qTitle: "Quality", qTry: "View suggestion",
    qRate: "Reception", qRateSub: "against the best scanner, over {n} trackers", qFid: "Fidelity",
    qFidSub: "spread of the misses · offset {bias} m · outliers {out}", qFewMisses: "{n} of 300 misses so far",
    qPart: "Contribution", qPartSub: "{worse} of {cells} cells would be less precise without it",
    q_good: "good", q_fair: "fair", q_poor: "poor", q_unknown: "too little data",
    qBtn: "Details", qSince: "Gathered since {time} ({h} h so far, the last {max} h count); kept over restarts. Starts afresh when the scanner moves or its calibration changes.",
    qualitySec: "Scanner quality", qualityHours: "Hours looked back over", info: "Explanation",
    h_wall_loss: "How much a wall between scanner and tracker weakens the signal. Drywall about 3 to 5 dB, brick or concrete 10 and more. It is counted from where the tracker was last measured, so scanners behind walls are not taken for far away. 0 is off. The calibration can fit it from runs in several rooms.",
    h_wall_tolerance: "A measured position at most this far behind a wall is taken as noise: the shown position stays in its room and slides along the wall, without a way round by a door. Farther behind, it goes through the nearest door on the way. 0 takes every step behind a wall to a door.",
    h_height_uncertainty: "Trackers are not carried at one height: in a pocket, on a table, in bed. On, a tracker counts anywhere in a range of heights, its own or its height ± the range below; a scanner high above it, close by, then counts less, as its distance on the floor depends most on the height. Off, the fixed height is taken as it is.",
    h_height_spread: "How far above or below its height a tracker without a range of its own is taken to be. 0.4 m covers a table to a hand for a phone in the pocket at 1 m.",
    h_attenuation: "How fast the signal weakens with distance. About 2 in the open, 3 to 4 indoors with walls. The calibration can fit it from runs at different distances.", h_ref_power_default: "The signal strength a tracker has at one metre, for trackers without their own value. A calibration run sets each tracker's own.", h_max_distance: "Scanners that hear a tracker from farther away than this are left out of its position: far readings are mostly noise.", h_smoothing_seconds: "How calmly the shown position follows the measured one: the time constant of the smoothing. Larger is calmer but slower.", h_min_move: "Moves of the measured position smaller than this are ignored, so a tracker lying still does not wander.", h_clamp: "A position outside every room is moved to the nearest wall: trackers stay in the house.", h_clamp_outdoor: "Balconies, terraces and gardens count as rooms a tracker may be in; off, they are kept out.", h_max_speed: "The shown position never moves faster than this, as a person walks; 0 is no limit.", h_jump_distance: "A measured position this far from the shown one counts as a jump and is followed only after the confirmation time; 0 follows at once.", h_jump_confirm_seconds: "How long a jump must stay before the shown position follows it: short swings of the signal are ignored.", h_walls: "Inside a building, the shown position passes walls only through doors and passages drawn in the plan.", h_exterior_doors: "Leaving a building (outside, to an outdoor room or another building) only through its doors; also when the inner walls are off.", h_closed_doors: "A door whose contact sensor says closed is a wall: the shown position does not pass it, so a tracker stays in a closed room. Only doors with a contact sensor; one unknown or unavailable counts as open.", h_door_hold_seconds: "After a door closed, it counts as open this long: the shown position lags behind, and whoever shut the door behind them is outside already. Too short, and they stay shut in on the plan.", h_away_seconds: "After this long without any scanner hearing the tracker it counts as away: presence turns not_home and the room unknown.", h_room_hold_seconds: "The room changes only after the position lay this long in the new room: no flicker at the door.", h_room_margin: "... and at least this far from the new room's walls the whole time; 0 is off.", h_stairs_only: "Another floor only where the tracker was at stairs joining the two; without stairs between them, or after six times the hold time, anyway.", h_floor_loss: "How much a ceiling between scanner and tracker weakens the signal. Concrete about 10 to 15 dB, wood about 5. It tells the floors apart.", h_floor_margin: "Another floor is taken only once it fits the scanners better by this much than the current one.", h_floor_hold_seconds: "... and only after it did for this long.", h_robust_residual: "With four scanners or more, a scanner whose circle the others contradict by more than this loses weight, so one swinging scanner cannot drag the position; 0 is off.", h_history_days: "Days the timeline and the measured coverage keep, at most 30; 0 records nothing and deletes what was kept.", h_quality_hours: "Hours the scanner quality looks back over, 1 to 720; it is kept over restarts, older hours are dropped.",
    f_few_data: "Too little data yet: reception needs a tracker heard a while, fidelity some minutes of a tracker placed by three other scanners.",
    f_plan_position: "Check its place in the plan: its circles say it stands about {m} m off (x {dx} m, y {dy} m).",
    f_site: "The site disturbs it: its distances scatter while the other scanners agree. Reflections, metal or something in the way; move it a little or higher.",
    f_device: "It receives seldom: few advertisements against the best scanner. Typical for a Shelly; an ESPHome proxy hears more.",
    f_reception: "It receives seldom: few advertisements against the best scanner. Far from where the trackers are, or shielded: metal, a wall, the floor? Higher and more in the open helps.",
    f_redundant: "Hardly a contribution: without it, almost no cell would be covered worse or located less precisely. One too many here, or better placed elsewhere.",
    f_good: "Well placed: good reception, its circles fit, it adds to the coverage.",
    planModeLocked: "Save or discard the changes first.",
    edEdit: "Draw", edYaml: "Floor plan as YAML",
    edTitle: "Drawing", edSelect: "Select", edRect: "Room", edPoly: "Polygon room", edDoor: "Door", edStairs: "Stairs",
    edHintSelect: "Tap a room, door or stairs to change it; drag it to move, drag a corner to resize, the square in an edge's middle adds a corner. Drag the empty plan to pan.",
    edHintRect: "Drag a rectangle on the plan.", edHintPoly: "Tap the corners one after the other; tap the first again, press Enter or Done to close it.",
    edHintDoor: "Tap a wall where the door is.", edHintStairs: "Drag the stairs as a rectangle; they lead from this floor to the next one of the building.",
    edFinish: "Done", edUndo: "Undo", edDiscard: "Discard the changes to the drawing?", edDiscardYes: "Discard",
    edRoomTitle: "Room", edArea: "Area", edZone: "Zone in a room", edOutdoor: "Outdoor", edLabel: "Show name", edTracked: "Relevant for tracking",
    edDoorTitle: "Door", edWidth: "Width", edDoorSensor: "Door contact", edKind: "Kind",
    edKind_passage: "Passage", edKind_swing: "Door", edKind_double: "Double door", edKind_sliding: "Sliding door",
    edHinge: "Swap hinges", edSide: "Flip opening side",
    edDoorSensorHelp: "A contact sensor of this door: the plan shows whether it is open or closed.", edStairsTitle: "Stairs", edFrom: "From floor", edTo: "To floor",
    edFloors: "Floors and buildings", edOneFloor: "The plan has one floor. Add a floor for a storey above or below, a building for a garage or garden house.",
    edAddFloor: "Add floor", edAddBuilding: "Add building", edMain: "Main building", edBuildingName: "Building",
    edBuildingHelp: "Floors with the same building name form one building.", edElevation: "Elevation", edHeight: "Room height",
    edHaFloor: "Floor in Home Assistant", edFloorsHint: "Tap a floor to draw on it. Elevation: height of its floor above the ground; buildings at ground level all stand at 0 m.",
    edFloorUsed: "Something still lies on this floor: move or delete its rooms, doors, stairs and scanners first.",
    edRoom: "Room", edGround: "Ground floor", edBuilding: "Building", edFloor: "Floor", edNoWall: "No wall close by: tap right on a wall.",
    stairsOnly: "Change floors only over stairs", floorLoss: "Loss per ceiling",
    floorMargin: "Floor change: better by", floorHold: "Floor change: hold time", awaySeconds: "Away without a sighting after", heightUncertainty: "Height as a range", heightSpread: "Height range ±", roomHold: "Hold time",
    roomMargin: "Wall margin", robustResidual: "Residual",
    calibration: "Calibration", noRuns: "No runs yet.", running: "running",
    date: "Date", setupMoved: "{name} moved", setupAdded: "{name} new", setupRemoved: "{name} removed",
    setupUnknown: "scanner setup not recorded", clearRuns: "Delete all",
    staleRuns: "{n} of {m} runs were measured with another scanner setup: scanners moved, added or removed since. Their values no longer fit; delete them and measure again.",
    unknownRuns: "{n} of {m} runs are older than the record of the scanner setup: whether it changed since is not known.",
    confirmClear: "Delete all {n} runs? The values saved from them stay until you measure again.", cleared: "All runs deleted.",
    staleDelete: "Remove outdated", confirmStale: "Delete the outdated runs ({n})? The values of the devices measured in them are worked out anew from their other runs; a device without another run keeps its values.",
    staleDeleted: "Outdated runs deleted: {n}.", staleRefit: " Values worked out anew: {names}.",
    samples: "samples", rotation: "Rotation",
    noPlan: "No floor plan yet: an administrator sets it up in BLE Floorplan in the sidebar.",
    notLoaded: "BLE Floorplan is not set up.", unknown: "–",
    plan: "Floor plan", add: "Add", name: "Name",
    layoutHint: "Rooms as rectangles (x, y, w, h) or polygons (points), zones, outdoor areas and openings (a door as {line, kind, hinge, side, door}), in metres; area links a room to an area of Home Assistant, tracked: false leaves it out of the coverage and the guide for runs. See the README.",
    confirmRemove: "Take {name} off the plan?", startHere: "No rooms yet: start with the floor plan under Setup.",
    timeline: "Timeline", live: "LIVE", backToLive: "Back to live", play: "Play", tlPause: "Pause",
    speed: "Speed", zoomIn: "Zoom in", zoomOut: "Zoom out", fit: "Whole plan", historyDays: "Days kept",
    timelineHint: "Keeps where the trackers were in Home Assistant's storage, at most 30 days.",
    timelineOff: "The timeline is off. Set the days to keep in the settings.",
    runOne: "1 run", runMany: "{n} runs", fitSaved: "Saved from {runs}: reference power {ref} dBm (was {old}), corrections {pairs}. Error {rmsOld} → {rmsNew} dB.",
    fitNone: "Nothing saved: no scanner heard the tracker at least 3 times. Let the run go on longer.",
    accError: "Error", accRoom: "In the right room: {n} %", accMedian: "Median error {e} m over {n} runs",
    accOwn: "* Only run of this tracker: placed with values it gave itself, so the error looks better than it is.",
    h_accuracy: "Every run is placed again as the live position is, before smoothing, and compared with where the tracker really was. The tracker's own values come from its other runs, so a run does not confirm itself.",
    tuneFew: "Too few runs to choose by metres; fitted to the signals instead.",
    h_tuneFew: "To choose the exponent and the wall loss by the smallest error in metres, at least three runs are needed whose tracker also has a run in another place.",
    calHint: "A stopped or deleted run saves the tracker's reference power and its correction per scanner at once.",
    advanced: "Scanner offsets and exponent",
    advancedHint: "Compute and Apply fit the offsets of the scanners and the exponent from all runs, for all trackers.",
    newRun: "New run", pickTracker: "Tracker", runAt: "At",
    autoStop: "End by itself once every scanner has enough", heightPresets: "Typical heights",
    hFloor: "Floor", hTable: "Table", hPocket: "Pocket or wrist", hHand: "In the hand",
    elapsed: "Running for {t}", autoUntil: "Ends by itself once every scanner has enough samples, at the latest after {max} min. Leave the tracker where it is until then.",
    manualUntil: "Runs until Stop.", progressCol: "Progress", stDone: "enough", stCollecting: "collecting", stWeak: "too seldom", stNone: "hears nothing",
    autoStopped: "The run ended by itself. ",
    guide: "Where to measure", guideHint: "Runs per room and tracker that fit the scanners as they stand. Aim for one run in every room a tracker is in, two in large rooms; tap the room on the plan to place the next one.",
    guideCount: "{n} of {m} rooms",
    addScanner: "Add scanner", addTracker: "Add tracker", trackerCount: "{n} trackers", seenBy: "{n} scanners",
    planSaved: "Floor plan saved.",
    tabPlan: "Floor plan", tabScanners: "Scanners", tabTrackers: "Trackers", tabCalibration: "Calibration",
    tabTimeline: "Timeline", tabSettings: "Settings", menu: "Menu",
    about: "BLE Floorplan {version}",
    asOf: "As of {time}", refresh: "Refresh", integrationSettings: "Integration in Home Assistant",
    tabCoverage: "Coverage", coverage: "Coverage", covMode: "Map", covModel: "Model", covMeasured: "Measured",
    covDefault: "Default values", covAll: "All trackers",
    covGood: "Good: 3 or more scanners, around the place", covFair: "Fair: 2 scanners", covPoor: "Poor: 1 scanner or none",
    covUp: "Better with the test scanners",
    covModelHint: "Predicted from the scanners' places, offsets and the path loss model. A scanner counts when it should receive at least {rssi} dBm.",
    covMeasuredHint: "What the scanners received where the trackers really were, over the days the timeline keeps. Grey: no tracker was there long enough.",
    covSummary: "{good} % of the area good, {fair} % fair, {poor} % poor.",
    probes: "Test scanners", probeHint: "Tap the plan to place a scanner that is only thought of (up to 5, 1 m high). Nothing is saved.",
    probeOffset: "Test scanners get the median offset of the scanners on the plan ({offset} dB).",
    removeAll: "Remove all", covOff: "The measurement records only while the timeline is on: set the days it keeps in the settings.",
    covDays: "{n} days since {first}", covNone: "No measurement yet.", covReset: "Start anew",
    covResetAsk: "Forget the whole measurement? Useful after a scanner moved or came in.",
    covStale: "{n} of the {m} measured days are from before the change on {date} ({reason}): there the measurement shows partly the old state. Start anew to measure only the current one.",
    covReasonScanners: "scanners moved, added, removed or paused", covReasonCalibration: "calibration values changed",
    covRooms: "Rooms", covGoodScanners: "Good scanners", covLevel: "Level", covTime: "Time", covMiss: "Miss",
    covCellModel: "{good} scanners good · HDOP {hdop}", covCellMeasured: "Ø {good} scanners good · miss {miss} m · {time}",
    // The five areas and their pages
    tabLive: "Live", tabDevices: "Devices", tabAnalysis: "Analysis", tabSetup: "Setup",
    subNow: "Now", subHistory: "Timeline", subMeasure: "Measure", subTuning: "Fine-tuning",
    subQuality: "Scanner quality", subOverview: "Overview", subLocation: "Positioning", subRecording: "Recording", subSystem: "System",
    mountHeight: "Mounting height",
    // One line of state; the why behind its (i)
    stPaused: "Paused", stOffline: "Not reachable",
    // One line asking for a tap on the plan
    prMeasure: "Tap the plan where the tracker lies.", prMove: "Tap or drag the scanner to its place.",
    prProbe: "Tap the plan to place a test scanner ({n} left).",
    prSelect: "Tap a room, door or stairs.", prRect: "Drag a rectangle.", prPoly: "Tap the corners; tap the first again to close.",
    prDoor: "Tap the wall where the door is.", prStairs: "Drag the stairs as a rectangle.",
    stairsNeedFloor: "Add a second floor first.",
    i_newRun: "A run measures how every scanner hears the tracker at a place you know. Lay the tracker down, tap its place on the plan, start, and leave it there until the run ends. A stopped or deleted run saves the tracker's reference power and its correction per scanner at once.",
    i_measured: "What the scanners received where the trackers really were, over the days the timeline keeps. Grey: no tracker was there long enough.",
    i_floors: "Tap a floor to draw on it. Elevation: height of its floor above the ground; buildings at ground level all stand at 0 m. Floors with the same building name form one building. Add a floor for a storey above or below, a building for a garage or garden house.",
    i_pairs: "A correction in dB for one scanner and one tracker together, on top of the scanner's offset and the tracker's reference power. A stopped run sets it; here it can be changed by hand.",
    i_quality: "Reception and fidelity of each active scanner over the hours set under Recording. The contribution is in the scanner's own page, as it takes longer to compute. Good so far: one figure still lacks data.",
    i_hints: "What needs a look: scanners that receive nothing, runs from another scanner setup, new devices and scanners of poor quality.",
    i_setup: "The steps in their order. Done: the plan has a room; at least three scanners are placed; a tracker is added; every tracked room has a run that fits the scanners as they stand; at least 80 % of the area is good in the coverage model.",
    // Short lines, the long text behind (i)
    qSinceShort: "Since {time} · {h} h", staleShort: "{n} of {m} runs from another scanner setup", unknownShort: "{n} of {m} runs with an unknown setup",
    covStaleShort: "{n} of {m} days from before the change on {date}", autoShort: "Ends by itself, at the latest after {max} min.",
    histOff: "The timeline is off.", recOff: "Recording is off.", turnOn: "Turn on",
    noneNew: "Nothing new found.",
    q_prelim: "good so far", qState: "State",
    f_t_few_data: "Too little data yet", f_t_plan_position: "Check its place in the plan: about {m} m off", f_t_site: "The site disturbs it",
    f_t_device: "It receives seldom", f_t_reception: "It receives seldom", f_t_redundant: "Hardly a contribution", f_t_good: "Well placed",
    // Live
    hintsTitle: "Notices", hNone: "Nothing needs a look.", hOffline: "{name} is not reachable", hNew: "New devices found: {n}",
    hStale: "Runs from another scanner setup: {n}", hPoor: "{name}: quality poor", setUp: "Set up",
    // Setup
    setupTitle: "Setup", stepPlan: "Floor plan", stepScanners: "Scanners", stepTrackers: "Trackers", stepCal: "Calibration", stepCov: "Check the coverage",
    sPlan: "Rooms: {rooms} · floors: {floors}", sScanners: "{n} placed · {off} not reachable", sTrackers: "{n} added · {unseen} not seen",
    sCal: "{n} of {m} rooms measured", sCalStale: " · outdated runs: {k}", sCov: "{good} % of the area good (model)", sOpen: "open",
    open: "Open", next: "Continue", unsaved: "Unsaved changes", covG: "good", covF: "fair", covP: "poor",
    // Errors: one line by kind, what Home Assistant said behind the (i)
    e_not_loaded: "BLE Floorplan is not set up.", e_not_found: "This is gone meanwhile. Refresh and try again.",
    e_invalid_format: "The input does not fit.", e_calibration_running: "A calibration run is already going.",
    e_no_calibration: "No calibration run is going.", e_calibration_failed: "Nothing could be computed from the runs.",
    e_unauthorized: "This needs an administrator.", e_other: "That did not work. Please try again.", errDetail: "Message",
    kbd: "With the keyboard: Tab to the plan; the arrow keys move the point, by 1 m with Shift.",
    kbdProbe: "With the keyboard: Tab to the plan; the arrow keys move the cross, by 1 m with Shift; Enter places the test scanner.",
    mapLabel: "Floor plan. Where a point is to be placed, the arrow keys move it.",
  },
  de: {
    title: "BLE-Grundriss", rooms: "Räume", scanners: "Scanner", trackers: "Tracker",
    labels: "Beschriftung", rotate: "Grundriss um 90° drehen", settings: "Einstellungen", close: "Schließen", back: "Zurück",
    edit: "Bearbeiten", move: "Verschieben", save: "Speichern", cancel: "Abbrechen", remove: "Entfernen", measure: "Messlauf",
    start: "Messlauf starten", stop: "Messlauf beenden", circles: "Kreise", tracker: "Tracker", scanner: "Scanner",
    room: "Raum", count: "Scanner", notSeen: "nicht gesehen", ignored: "ignoriert", position: "Position",
    height: "Höhe", heightMin: "Getragen ab", heightMax: "Getragen bis", refPower: "Referenzleistung", default: "Standard", offset: "Offset",
    pairs: "Korrektur je Paar", none: "keine", hears: "Hört", heardBy: "Gehört von",
    system: "Systemdetails", sysUptime: "Läuft seit", sysLastStart: "Letzter Start", sysUnavailable: "nicht verfügbar",
    sysSignal: "WLAN-Signal", sysTemperature: "Gerätetemperatur", sysFirmware: "Firmware", sysUpdate: "Update auf {v} verfügbar",
    sysLastSeen: "Zuletzt empfangen", sysAgo: "vor {t}", sysInRange: "Geräte in Reichweite", sysInRangeHint: "letzte Minute",
    sysMode: "Scanmodus", sysActive: "aktiv", sysPassive: "passiv", sysSlots: "Verbindungsplätze",
    sysSlotsUsed: "{used} von {n} belegt", sysReceiveOnly: "keine, nur Empfang", sysDevice: "Gerät",
    sysOpenDevice: "In Home Assistant öffnen", sysNotInHa: "nicht in Home Assistant",
    paused: "pausiert", pause: "Pausieren", resume: "Fortsetzen", pausedNote: "Pausiert", resumedNote: "Fortgesetzt",
    pausedScannerHint: "Pausiert: Dieser Scanner fließt nicht in die Positionen ein und zählt nicht als aktiver Scanner, bis du ihn fortsetzt.",
    pausedTrackerHint: "Pausiert: Dieser Tracker bekommt keine Position, seine Entitäten sind nicht verfügbar, bis du ihn fortsetzt.",
    offline: "nicht erreichbar", offlineHint: "Dieser Scanner hat seit über einer Minute nichts empfangen. Hat er Strom und ist er mit Home Assistant verbunden?",
    hintMeasure: "Auf den Grundriss tippen, wo der Tracker liegt, dann starten.",
    hintMove: "Auf den Grundriss tippen, wo der Scanner hängt, oder ihn ziehen; dann speichern.", runs: "Messläufe", duration: "Dauer",
    delete: "Löschen", fitExponent: "Exponent mitschätzen", fitWalls: "Wanddämpfung mitschätzen", wallLoss: "Dämpfung je Wand", perWall: "je Wand", compute: "Berechnen", apply: "Übernehmen",
    preview: "Vorschlag", now: "jetzt", proposed: "neu", obs: "Beobachtungen", exponent: "Exponent",
    rms: "RMS-Fehler (dB)", applied: "Übernommen.", saved: "Gespeichert.", display: "Anzeige", engine: "Signal und Position",
    motion: "Bewegung", roomRules: "Raumwechsel", robust: "Robuste Gewichte", attenuation: "Pfadverlust-Exponent",
    refDefault: "Referenzleistung Standard", maxDistance: "Größter Abstand",
    smoothing: "Glättung", minMove: "Totzone", clamp: "Tracker in den Räumen halten",
    clampOutdoor: "Außenflächen zählen als Räume", maxSpeed: "Höchstgeschwindigkeit",
    jumpDistance: "Sprungweite", jumpConfirm: "Sprung-Bestätigung",
    walls: "Wände nur an Türen passieren", wallTolerance: "Wandtoleranz",
    exteriorDoors: "Gebäude nur durch ihre Türen verlassen", closedDoors: "Geschlossene Türen sperren", doorHold: "Tür zu: noch offen für", floorsSec: "Etagen", floor: "Etage",
    ignore: "Ignorieren", unignore: "Wieder vorschlagen", ignoredTitle: "Ignorierte Vorschläge",
    ignoredHint: "Scanner und Geräte, die die Seite nicht mehr zum Hinzufügen anbietet, damit neue auffallen.",
    qTitle: "Qualität", qTry: "Vorschlag ansehen",
    qRate: "Empfang", qRateSub: "gegen den besten Scanner, über {n} Tracker", qFid: "Modelltreue",
    qFidSub: "Streuung der Abweichung · Versatz {bias} m · Ausreißer {out}", qFewMisses: "bisher {n} von 300 Messungen",
    qPart: "Beitrag", qPartSub: "{worse} von {cells} Zellen wären ohne ihn ungenauer",
    q_good: "gut", q_fair: "mittel", q_poor: "schlecht", q_unknown: "zu wenig Daten",
    qBtn: "Details", qSince: "Gesammelt seit {time} (bisher {h} h, es zählen die letzten {max} h); bleibt über Neustarts erhalten. Beginnt neu, wenn der Scanner verschoben oder seine Kalibrierung geändert wird.",
    qualitySec: "Scanner-Qualität", qualityHours: "Zeitraum", info: "Erklärung",
    h_wall_loss: "Wie stark eine Wand zwischen Scanner und Tracker das Signal schwächt. Trockenbau etwa 3 bis 5 dB, Mauerwerk oder Beton 10 und mehr. Gezählt wird ab der zuletzt gemessenen Position, so wirken Scanner hinter Wänden nicht zu weit weg. 0 ist aus. Die Kalibrierung kann sie aus Messläufen in mehreren Räumen bestimmen.",
    h_wall_tolerance: "Eine gemessene Position höchstens so weit hinter einer Wand gilt als Rauschen: Die gezeigte Position bleibt im Raum und gleitet an der Wand entlang, ohne Umweg über eine Tür. Liegt sie weiter dahinter, geht sie durch die nächste Tür auf dem Weg. 0 schickt jeden Schritt hinter eine Wand zur Tür.",
    h_height_uncertainty: "Tracker liegen nicht auf einer festen Höhe: in der Tasche, auf dem Tisch, im Bett. An, zählt ein Tracker irgendwo in einem Höhenbereich, seinem eigenen oder seine Höhe ± den Bereich darunter; ein Scanner hoch darüber und in der Nähe zählt dann weniger, weil sein Abstand auf dem Boden am stärksten von der Höhe abhängt. Aus, gilt die feste Höhe wie eingetragen.",
    h_height_spread: "So weit über oder unter seiner Höhe wird ein Tracker ohne eigenen Bereich angenommen. 0,4 m deckt beim Handy in der Hosentasche (1 m) Tisch bis Hand ab.",
    h_attenuation: "Wie schnell das Signal mit dem Abstand schwächer wird. Im Freien etwa 2, drinnen mit Wänden 3 bis 4. Die Kalibrierung kann ihn aus Messläufen in verschiedenen Abständen bestimmen.", h_ref_power_default: "Die Signalstärke eines Trackers in einem Meter Abstand, für Tracker ohne eigenen Wert. Ein Messlauf setzt den eigenen Wert jedes Trackers.", h_max_distance: "Scanner, die einen Tracker aus größerer Entfernung hören, zählen für seine Position nicht: Ferne Werte sind vor allem Rauschen.", h_smoothing_seconds: "Wie ruhig die gezeigte Position der gemessenen folgt: die Zeitkonstante der Glättung. Größer ist ruhiger, aber träger.", h_min_move: "Bewegungen der gemessenen Position unter diesem Wert werden ignoriert, damit ein liegender Tracker nicht wandert.", h_clamp: "Eine Position außerhalb aller Räume wird an die nächste Wand gesetzt: Tracker bleiben im Haus.", h_clamp_outdoor: "Balkon, Terrasse und Garten zählen als Räume, in denen ein Tracker sein darf; aus, werden sie ausgespart.", h_max_speed: "Die gezeigte Position bewegt sich nie schneller, wie ein Mensch geht; 0 ist ohne Grenze.", h_jump_distance: "Eine gemessene Position so weit von der gezeigten entfernt gilt als Sprung und wird erst nach der Bestätigungszeit übernommen; 0 folgt sofort.", h_jump_confirm_seconds: "So lange muss ein Sprung bestehen, bevor die gezeigte Position folgt: kurze Ausreißer des Signals werden ignoriert.", h_walls: "Innerhalb eines Gebäudes geht die gezeigte Position nur durch eingezeichnete Türen und Durchgänge durch Wände.", h_exterior_doors: "Ein Gebäude wird nur durch seine Türen verlassen (nach draußen, in einen Außenbereich oder ein anderes Gebäude); auch wenn die Innenwände aus sind.", h_closed_doors: "Eine Tür, deren Kontaktsensor geschlossen meldet, ist eine Wand: Die gezeigte Position geht nicht durch sie, ein Tracker bleibt im geschlossenen Raum. Nur Türen mit Kontaktsensor; einer, der unbekannt oder nicht erreichbar ist, gilt als offen.", h_door_hold_seconds: "Nach dem Schließen gilt eine Tür so lange noch als offen: Die gezeigte Position läuft hinterher, und wer die Tür hinter sich zugemacht hat, ist schon draußen. Zu kurz, und er bleibt auf dem Plan eingesperrt.", h_away_seconds: "So lange kein Scanner den Tracker hört, gilt er als weg: Anwesenheit wird not_home, der Raum unbekannt.", h_room_hold_seconds: "Der Raum wechselt erst, wenn die Position so lange im neuen Raum lag: kein Flackern an der Tür.", h_room_margin: "… und dabei die ganze Zeit mindestens so weit von dessen Wänden entfernt; 0 ist aus.", h_stairs_only: "Eine andere Etage nur dort, wo der Tracker an einer Treppe zwischen beiden war; ohne Treppe dazwischen, oder nach sechsfacher Haltezeit, trotzdem.", h_floor_loss: "Wie stark eine Decke zwischen Scanner und Tracker das Signal schwächt. Beton etwa 10 bis 15 dB, Holz etwa 5. Daran werden die Etagen unterschieden.", h_floor_margin: "Eine andere Etage wird erst genommen, wenn sie die Scanner um so viel besser erklärt als die jetzige.", h_floor_hold_seconds: "… und erst, wenn das so lange anhält.", h_robust_residual: "Ab vier Scannern verliert ein Scanner an Gewicht, dessen Kreis die anderen um mehr als diesen Wert widerlegen: Ein schwankender Scanner zieht die Position nicht weg; 0 ist aus.", h_history_days: "So viele Tage behalten Verlauf und gemessene Abdeckung, höchstens 30; 0 zeichnet nichts auf und löscht das Gespeicherte.", h_quality_hours: "Über so viele Stunden schaut die Scanner-Qualität zurück, 1 bis 720; sie bleibt über Neustarts erhalten, ältere Stunden fallen weg.",
    f_few_data: "Noch zu wenig Daten: Für den Empfang muss ein Tracker eine Weile gehört werden, für die Modelltreue einige Minuten ein Tracker, den drei andere Scanner orten.",
    f_plan_position: "Position im Plan prüfen: Seine Kreise sagen, dass er etwa {m} m daneben steht (x {dx} m, y {dy} m).",
    f_site: "Der Standort stört: Seine Abstände streuen stark, während die anderen Scanner sich einig sind. Reflexionen, Metall oder etwas im Weg; etwas versetzen oder höher stellen.",
    f_device: "Er empfängt selten: wenige Pakete gegenüber dem besten Scanner. Typisch für einen Shelly; ein ESPHome-Proxy hört mehr.",
    f_reception: "Er empfängt selten: wenige Pakete gegenüber dem besten Scanner. Weit weg von den Trackern oder abgeschirmt: Metall, eine Wand, der Boden? Höher und freier hilft.",
    f_redundant: "Kaum ein Beitrag: Ohne ihn wäre fast keine Zelle schlechter abgedeckt oder ungenauer geortet. Hier einer zu viel, oder woanders besser aufgehoben.",
    f_good: "Gut platziert: guter Empfang, seine Kreise passen, er trägt zur Abdeckung bei.",
    planModeLocked: "Erst speichern oder verwerfen.",
    edEdit: "Zeichnen", edYaml: "Grundriss als YAML",
    edTitle: "Zeichnen", edSelect: "Auswählen", edRect: "Raum", edPoly: "Raum als Vieleck", edDoor: "Tür", edStairs: "Treppe",
    edHintSelect: "Raum, Tür oder Treppe antippen, um sie zu ändern; ziehen verschiebt, an einer Ecke ziehen ändert die Größe, das Quadrat in einer Kantenmitte fügt eine Ecke ein. Leeren Grundriss ziehen verschiebt die Ansicht.",
    edHintRect: "Ein Rechteck im Grundriss aufziehen.", edHintPoly: "Die Ecken nacheinander antippen; zum Schließen die erste erneut antippen, Enter oder „Fertig“.",
    edHintDoor: "Die Wand antippen, wo die Tür ist.", edHintStairs: "Die Treppe als Rechteck aufziehen; sie führt von dieser Etage zur nächsten des Gebäudes.",
    edFinish: "Fertig", edUndo: "Rückgängig", edDiscard: "Änderungen an der Zeichnung verwerfen?", edDiscardYes: "Verwerfen",
    edRoomTitle: "Raum", edArea: "Bereich", edZone: "Zone in einem Raum", edOutdoor: "Außen", edLabel: "Namen zeigen", edTracked: "Fürs Tracking relevant",
    edDoorTitle: "Tür", edWidth: "Breite", edDoorSensor: "Türkontakt", edKind: "Art",
    edKind_passage: "Durchgang", edKind_swing: "Drehtür", edKind_double: "Doppeltür", edKind_sliding: "Schiebetür",
    edHinge: "Anschlag tauschen", edSide: "Aufschlag umklappen",
    edDoorSensorHelp: "Ein Kontaktsensor dieser Tür: Der Grundriss zeigt, ob sie offen oder geschlossen ist.", edStairsTitle: "Treppe", edFrom: "Von Etage", edTo: "Zu Etage",
    edFloors: "Etagen und Gebäude", edOneFloor: "Der Grundriss hat eine Etage. Eine Etage hinzufügen für ein Stockwerk darüber oder darunter, ein Gebäude für Garage, Gartenhaus oder Gästehaus.",
    edAddFloor: "Etage hinzufügen", edAddBuilding: "Gebäude hinzufügen", edMain: "Hauptgebäude", edBuildingName: "Gebäude",
    edBuildingHelp: "Etagen mit demselben Gebäudenamen bilden ein Gebäude.", edElevation: "Höhe über Grund", edHeight: "Raumhöhe",
    edHaFloor: "Etage in Home Assistant", edFloorsHint: "Etage antippen, um auf ihr zu zeichnen. Höhe über Grund: wo ihr Boden liegt; Gebäude auf Bodenhöhe stehen alle bei 0 m.",
    edFloorUsed: "Auf dieser Etage liegt noch etwas: zuerst ihre Räume, Türen, Treppen und Scanner verschieben oder löschen.",
    edRoom: "Raum", edGround: "Erdgeschoss", edBuilding: "Gebäude", edFloor: "Etage", edNoWall: "Keine Wand in der Nähe: direkt auf eine Wand tippen.",
    stairsOnly: "Etage nur über Treppen wechseln", floorLoss: "Dämpfung je Decke",
    floorMargin: "Etagenwechsel: besser um", floorHold: "Etagenwechsel: Haltezeit", awaySeconds: "Abwesend ohne Empfang nach", heightUncertainty: "Höhe als Bereich", heightSpread: "Höhenbereich ±", roomHold: "Haltezeit",
    roomMargin: "Wandabstand", robustResidual: "Residuum",
    calibration: "Kalibrierung", noRuns: "Noch keine Messläufe.", running: "läuft",
    date: "Datum", setupMoved: "{name} verschoben", setupAdded: "{name} neu", setupRemoved: "{name} entfernt",
    setupUnknown: "Scanner-Aufbau nicht gespeichert", clearRuns: "Alle löschen",
    staleRuns: "{n} von {m} Messläufen stammen von einem anderen Scanner-Aufbau: Seither wurden Scanner verschoben, hinzugefügt oder entfernt. Ihre Werte passen nicht mehr; am besten löschen und neu messen.",
    unknownRuns: "{n} von {m} Messläufen sind älter als die Aufzeichnung des Scanner-Aufbaus: Ob er sich seither geändert hat, ist nicht bekannt.",
    confirmClear: "Alle {n} Messläufe löschen? Die daraus gespeicherten Werte bleiben, bis du neu misst.", cleared: "Alle Messläufe gelöscht.",
    staleDelete: "Veraltete entfernen", confirmStale: "Die veralteten Messläufe ({n}) löschen? Die Werte der darin gemessenen Geräte werden aus ihren übrigen Messläufen neu berechnet; ein Gerät ohne weiteren Messlauf behält seine Werte.",
    staleDeleted: "Veraltete Messläufe gelöscht: {n}.", staleRefit: " Neu berechnet: {names}.",
    samples: "Messwerte", rotation: "Drehung",
    noPlan: "Noch kein Grundriss: Eine Administratorin oder ein Administrator richtet ihn in BLE Floorplan in der Seitenleiste ein.",
    notLoaded: "BLE Floorplan ist nicht eingerichtet.", unknown: "–",
    plan: "Grundriss", add: "Hinzufügen", name: "Name",
    layoutHint: "Räume als Rechteck (x, y, w, h) oder Polygon (points), Zonen, Außenflächen und Öffnungen (eine Tür als {line, kind, hinge, side, door}), in Metern; area verknüpft einen Raum mit einem Bereich von Home Assistant, tracked: false nimmt ihn aus Abdeckung und „Wo messen“. Siehe README.",
    confirmRemove: "{name} vom Plan nehmen?", startHere: "Noch keine Räume: unter Einrichtung mit dem Grundriss beginnen.",
    timeline: "Verlauf", live: "LIVE", backToLive: "Zurück zu live", play: "Abspielen", tlPause: "Anhalten",
    speed: "Tempo", zoomIn: "Vergrößern", zoomOut: "Verkleinern", fit: "Ganzer Grundriss", historyDays: "Tage aufbewahren",
    timelineHint: "Speichert, wo die Tracker waren, im Speicher von Home Assistant, höchstens 30 Tage.",
    timelineOff: "Der Verlauf ist aus. In den Einstellungen festlegen, wie viele Tage er aufbewahrt wird.",
    runOne: "1 Messlauf", runMany: "{n} Messläufen", fitSaved: "Gespeichert aus {runs}: Referenzleistung {ref} dBm (vorher {old}), Korrekturen {pairs}. Fehler {rmsOld} → {rmsNew} dB.",
    fitNone: "Nichts gespeichert: Kein Scanner hat den Tracker mindestens 3-mal gehört. Den Messlauf länger laufen lassen.",
    accError: "Fehler", accRoom: "Im richtigen Raum: {n} %", accMedian: "Median des Fehlers {e} m über {n} Messläufe",
    accOwn: "* Einziger Messlauf dieses Trackers: mit den Werten berechnet, die er selbst geliefert hat; der Fehler sieht besser aus, als er ist.",
    h_accuracy: "Jeder Messlauf wird noch einmal wie die Live-Position berechnet, vor der Glättung, und mit dem Platz verglichen, an dem der Tracker wirklich lag. Die Werte des Trackers kommen aus seinen anderen Messläufen, damit sich ein Messlauf nicht selbst bestätigt.",
    tuneFew: "Zu wenige Messläufe für die Wahl nach Metern; stattdessen an die Signale angepasst.",
    h_tuneFew: "Um Exponent und Wanddämpfung nach dem kleinsten Fehler in Metern zu wählen, braucht es mindestens drei Messläufe, deren Tracker auch an einem anderen Platz gemessen wurde.",
    calHint: "Ein beendeter oder gelöschter Messlauf speichert sofort die Referenzleistung des Trackers und seine Korrektur je Scanner.",
    advanced: "Scanner-Offsets und Exponent",
    advancedHint: "Berechnen und Übernehmen passen aus allen Messläufen die Offsets der Scanner und den Exponenten an, für alle Tracker.",
    newRun: "Neuer Messlauf", pickTracker: "Tracker", runAt: "Ort",
    autoStop: "Automatisch beenden, sobald jeder Scanner genug hat", heightPresets: "Übliche Höhen",
    hFloor: "Boden", hTable: "Tisch", hPocket: "Hosentasche/Handgelenk", hHand: "In der Hand",
    elapsed: "Läuft seit {t}", autoUntil: "Endet von selbst, sobald jeder Scanner genug Samples hat, spätestens nach {max} min. Den Tracker bis dahin liegen lassen.",
    manualUntil: "Läuft bis „Beenden“.", progressCol: "Fortschritt", stDone: "genug", stCollecting: "sammelt", stWeak: "zu selten", stNone: "hört nichts",
    autoStopped: "Der Messlauf hat sich selbst beendet. ",
    guide: "Wo messen", guideHint: "Messläufe je Raum und Tracker, die zum heutigen Scanner-Aufbau passen. Ziel: ein Messlauf in jedem Raum, in dem ein Tracker unterwegs ist, in großen Räumen zwei; für den nächsten auf den Raum im Grundriss tippen.",
    guideCount: "{n} von {m} Räumen",
    addScanner: "Scanner hinzufügen", addTracker: "Tracker hinzufügen", trackerCount: "{n} Tracker", seenBy: "{n} Scanner",
    planSaved: "Grundriss gespeichert.",
    tabPlan: "Grundriss", tabScanners: "Scanner", tabTrackers: "Tracker", tabCalibration: "Kalibrieren",
    tabTimeline: "Verlauf", tabSettings: "Einstellungen", menu: "Menü",
    about: "BLE Floorplan {version}",
    asOf: "Stand {time}", refresh: "Aktualisieren", integrationSettings: "Integration in Home Assistant",
    tabCoverage: "Abdeckung", coverage: "Abdeckung", covMode: "Karte", covModel: "Modell", covMeasured: "Gemessen",
    covDefault: "Standardwerte", covAll: "Alle Tracker",
    covGood: "Gut: 3 oder mehr Scanner, rundherum verteilt", covFair: "Mittel: 2 Scanner", covPoor: "Schwach: 1 Scanner oder keiner",
    covUp: "Besser mit den Test-Scannern",
    covModelHint: "Berechnet aus Standorten, Offsets und dem Pfadverlust-Modell der Scanner. Ein Scanner zählt, wenn er mindestens {rssi} dBm empfangen müsste.",
    covMeasuredHint: "Was die Scanner dort empfangen haben, wo die Tracker wirklich waren, über die Tage, die der Verlauf aufbewahrt. Grau: Dort war kein Tracker lange genug.",
    covSummary: "{good} % der Fläche gut, {fair} % mittel, {poor} % schwach.",
    probes: "Test-Scanner", probeHint: "Auf den Grundriss tippen, um einen gedachten Scanner zu setzen (bis zu 5, 1 m hoch). Gespeichert wird nichts.",
    probeOffset: "Test-Scanner bekommen den mittleren Offset der Scanner auf dem Plan ({offset} dB).",
    removeAll: "Alle entfernen", covOff: "Die Messung zeichnet nur auf, solange der Verlauf an ist: In den Einstellungen festlegen, wie viele Tage er aufbewahrt.",
    covDays: "{n} Tage seit {first}", covNone: "Noch keine Messung.", covReset: "Neu beginnen",
    covResetAsk: "Die ganze Messung vergessen? Sinnvoll, nachdem ein Scanner umgezogen oder dazugekommen ist.",
    covStale: "{n} der {m} gemessenen Tage stammen von vor der Änderung am {date} ({reason}): Dort zeigt die Messung teils den alten Stand. „Neu beginnen“ misst nur noch den aktuellen.",
    covReasonScanners: "Scanner verschoben, hinzugefügt, entfernt oder pausiert", covReasonCalibration: "Kalibrierwerte geändert",
    covRooms: "Räume", covGoodScanners: "Gute Scanner", covLevel: "Stufe", covTime: "Zeit", covMiss: "Abweichung",
    covCellModel: "{good} Scanner gut · HDOP {hdop}", covCellMeasured: "Ø {good} Scanner gut · Abweichung {miss} m · {time}",
    // Die fünf Bereiche und ihre Seiten
    tabLive: "Live", tabDevices: "Geräte", tabAnalysis: "Analyse", tabSetup: "Einrichtung",
    subNow: "Jetzt", subHistory: "Verlauf", subMeasure: "Messen", subTuning: "Feinabstimmung",
    subQuality: "Scanner-Qualität", subOverview: "Übersicht", subLocation: "Ortung", subRecording: "Aufzeichnung", subSystem: "System",
    mountHeight: "Montagehöhe",
    stPaused: "Pausiert", stOffline: "Nicht erreichbar",
    prMeasure: "Auf den Grundriss tippen, wo der Tracker liegt.", prMove: "Den Scanner an seinen Platz tippen oder ziehen.",
    prProbe: "Auf den Grundriss tippen für einen Test-Scanner (noch {n}).",
    prSelect: "Raum, Tür oder Treppe antippen.", prRect: "Ein Rechteck aufziehen.", prPoly: "Ecken antippen; die erste erneut antippen zum Schließen.",
    prDoor: "Die Wand antippen, wo die Tür ist.", prStairs: "Die Treppe als Rechteck aufziehen.",
    stairsNeedFloor: "Erst eine zweite Etage anlegen.",
    i_newRun: "Ein Messlauf misst, wie jeder Scanner den Tracker an einem bekannten Ort hört. Tracker hinlegen, seinen Ort im Grundriss antippen, starten und bis zum Ende liegen lassen. Ein beendeter oder gelöschter Messlauf speichert sofort die Referenzleistung des Trackers und seine Korrektur je Scanner.",
    i_measured: "Was die Scanner dort empfangen haben, wo die Tracker wirklich waren, über die Tage, die der Verlauf aufbewahrt. Grau: Dort war kein Tracker lange genug.",
    i_floors: "Etage antippen, um auf ihr zu zeichnen. Höhe über Grund: wo ihr Boden liegt; Gebäude auf Bodenhöhe stehen alle bei 0 m. Etagen mit demselben Gebäudenamen bilden ein Gebäude. Eine Etage hinzufügen für ein Stockwerk darüber oder darunter, ein Gebäude für Garage, Gartenhaus oder Gästehaus.",
    i_pairs: "Eine Korrektur in dB für einen Scanner und einen Tracker zusammen, zusätzlich zum Offset des Scanners und zur Referenzleistung des Trackers. Ein beendeter Messlauf setzt sie; hier lässt sie sich von Hand ändern.",
    i_quality: "Empfang und Modelltreue jedes aktiven Scanners über die Stunden, die unter Aufzeichnung eingestellt sind. Der Beitrag steht auf der Seite des Scanners, weil er länger braucht. Vorläufig gut: Für eine Kennzahl fehlen noch Daten.",
    i_hints: "Was einen Blick braucht: Scanner, die nichts empfangen, Messläufe von einem anderen Scanner-Aufbau, neue Geräte und Scanner mit schlechter Qualität.",
    i_setup: "Die Schritte in ihrer Reihenfolge. Erledigt: Der Grundriss hat einen Raum; mindestens drei Scanner sind platziert; ein Tracker ist hinzugefügt; jeder Raum fürs Tracking hat einen Messlauf, der zum heutigen Scanner-Aufbau passt; mindestens 80 % der Fläche sind im Modell gut abgedeckt.",
    qSinceShort: "Seit {time} · {h} h", staleShort: "{n} von {m} Messläufen von einem anderen Scanner-Aufbau", unknownShort: "{n} von {m} Messläufen mit unbekanntem Aufbau",
    covStaleShort: "{n} von {m} Tagen vor der Änderung am {date}", autoShort: "Endet von selbst, spätestens nach {max} min.",
    histOff: "Der Verlauf ist aus.", recOff: "Die Aufzeichnung ist aus.", turnOn: "Einschalten",
    noneNew: "Nichts Neues gefunden.",
    q_prelim: "vorläufig gut", qState: "Zustand",
    f_t_few_data: "Noch zu wenig Daten", f_t_plan_position: "Position im Plan prüfen: etwa {m} m daneben", f_t_site: "Der Standort stört",
    f_t_device: "Empfängt selten", f_t_reception: "Empfängt selten", f_t_redundant: "Kaum ein Beitrag", f_t_good: "Gut platziert",
    hintsTitle: "Hinweise", hNone: "Alles in Ordnung.", hOffline: "{name} ist nicht erreichbar", hNew: "Neue Geräte gefunden: {n}",
    hStale: "Messläufe von einem anderen Scanner-Aufbau: {n}", hPoor: "{name}: Qualität schlecht", setUp: "Einrichten",
    setupTitle: "Einrichtung", stepPlan: "Grundriss", stepScanners: "Scanner", stepTrackers: "Tracker", stepCal: "Kalibrierung", stepCov: "Abdeckung prüfen",
    sPlan: "Räume: {rooms} · Etagen: {floors}", sScanners: "{n} platziert · {off} nicht erreichbar", sTrackers: "{n} hinzugefügt · {unseen} nicht gesehen",
    sCal: "{n} von {m} Räumen gemessen", sCalStale: " · veraltete Messläufe: {k}", sCov: "{good} % der Fläche gut (Modell)", sOpen: "offen",
    open: "Öffnen", next: "Weiter", unsaved: "Ungespeicherte Änderungen", covG: "gut", covF: "mittel", covP: "schwach",
    e_not_loaded: "BLE Floorplan ist nicht eingerichtet.", e_not_found: "Das gibt es inzwischen nicht mehr. Aktualisieren und erneut versuchen.",
    e_invalid_format: "Die Eingabe passt nicht.", e_calibration_running: "Es läuft schon ein Messlauf.",
    e_no_calibration: "Es läuft kein Messlauf.", e_calibration_failed: "Aus den Messläufen ließ sich nichts berechnen.",
    e_unauthorized: "Dafür braucht es einen Administrator.", e_other: "Das hat nicht geklappt. Bitte erneut versuchen.", errDetail: "Meldung",
    kbd: "Mit der Tastatur: den Grundriss mit Tab anwählen; die Pfeiltasten verschieben den Punkt, mit Umschalt um 1 m.",
    kbdProbe: "Mit der Tastatur: den Grundriss mit Tab anwählen; die Pfeiltasten verschieben das Kreuz, mit Umschalt um 1 m; Enter setzt den Test-Scanner.",
    mapLabel: "Grundriss. Wo ein Punkt zu setzen ist, verschieben ihn die Pfeiltasten.",
  },
};

export const texts = (hass) => TEXTS[(hass?.language || "en").slice(0, 2)] || TEXTS.en;

// An error of a call as the page and the card show it: one line by its kind, the
// same for every call, and what Home Assistant said for the (i)
export const errorText = (t, err) => {
  const code = err?.code;
  const text = (code && t[`e_${code}`]) || t.e_other;
  const said = err?.message || (typeof err === "string" ? err : "");
  return { text, detail: said && said !== text ? said : "" };
};

// Numbers to read, in the language of Home Assistant
// The locale numbers are written in, as Home Assistant writes them: the number
// format of the user's profile, by default that of the language
export const numberLocale = (hass) => {
  const format = hass?.locale?.number_format;
  if (format === "system") return undefined;
  return { comma_decimal: "en-US", decimal_comma: "de", space_comma: "fr", none: "en-US" }[format] ||
    hass?.locale?.language || hass?.language || "en";
};
const grouping = (hass) => hass?.locale?.number_format !== "none";

export const formatter = (hass) => {
  const lang = numberLocale(hass);
  const useGrouping = grouping(hass);
  return (v, d = 1) =>
    Number.isFinite(v) ? v.toLocaleString(lang, { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping }) : "–";
};

// Numbers in a field: the number format of the profile; typing takes a point or a comma
export const fieldNumber = (hass, value) =>
  Number.isFinite(value) ? value.toLocaleString(numberLocale(hass), { useGrouping: false, maximumFractionDigits: 3 }) : "";

export const numOrNull = (v) => {
  const n = parseFloat(String(v).replace(",", "."));
  return Number.isFinite(n) ? n : null;
};

// Rooms are rectangles (x, y, w, h) or polygons (points), all in metres
export const roomPoints = (r) =>
  r.points || [[r.x, r.y], [r.x + r.w, r.y], [r.x + r.w, r.y + r.h], [r.x, r.y + r.h]];

const roomLabelPos = (r) => {
  if (r.lx !== undefined) return [r.lx, r.ly];
  const p = roomPoints(r);
  return [p.reduce((a, q) => a + q[0], 0) / p.length, p.reduce((a, q) => a + q[1], 0) / p.length];
};

export const computeBounds = (plan) => {
  let maxX = 0;
  let maxY = 0;
  for (const r of plan?.rooms || []) {
    for (const [x, y] of roomPoints(r)) {
      maxX = Math.max(maxX, x);
      maxY = Math.max(maxY, y);
    }
  }
  return { w: maxX || 1, h: maxY || 1 };
};

// ---- Floors and levels ----
// A plan without floors has one, the default floor at ground level. Floors at
// one elevation form a level; the plan shows one level at a time.
export const floorsOf = (plan) =>
  plan?.floors?.length ? plan.floors : [{ key: "", name: "", building: "", elevation: 0 }];
const elevationOf = (f) => f.elevation ?? 0;
export const levelsOf = (plan) => [...new Set(floorsOf(plan).map(elevationOf))].sort((a, b) => a - b);
// The plan as it arrives, with every opening in one shape: [x1, y1, x2, y2,
// floor or "", door contact or "", kind or "", hinge end, side]. Stored, an
// opening is a line [x1, y1, x2, y2, floor?] or a mapping {line, floor?, kind?,
// hinge?, side?, door?} with the defaults left out.
export const withOpenings = (plan) =>
  plan && {
    ...plan,
    openings: (plan.openings || []).map((o) =>
      Array.isArray(o)
        ? [o[0], o[1], o[2], o[3], o[4] ?? "", "", "", "start", "left"]
        : [...o.line, o.floor ?? "", o.door ?? "", o.kind ?? "", o.hinge ?? "start", o.side ?? "left"]
    ),
  };

// The kinds of an opening, as the drawing offers them
export const OPENING_KINDS = ["passage", "swing", "double", "sliding"];

// An opening drawn like on a building plan: the wall broken, and in it nothing
// (a passage), a leaf on its hinges with the arc it swings through, two of them,
// or a leaf beside the opening that it slides along. Shut, the leaves lie in
// the opening. `open`: true or false as a contact says, null without one: then
// a door is drawn open, as building plans do. Without a kind, a thin dashed line.
const openingShapes = (w, open) => {
  const n3 = (v) => Math.round(v * 1000) / 1000;
  const line = (cls, a, b) => `<line class="${cls}" x1="${n3(a[0])}" y1="${n3(a[1])}" x2="${n3(b[0])}" y2="${n3(b[1])}"/>`;
  const p1 = [w[0], w[1]];
  const p2 = [w[2], w[3]];
  const len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) || 1;
  const u = [(p2[0] - p1[0]) / len, (p2[1] - p1[1]) / len];
  // The side it opens to: left or right of the line walked from its first point
  const n = w[8] === "right" ? [-u[1], u[0]] : [u[1], -u[0]];
  const at = (p, d, k) => [p[0] + d[0] * k, p[1] + d[1] * k];
  const state = open === true ? " open" : open === false ? " closed" : "";
  const shut = open === false;
  // The arc a leaf swings through, around its hinge, from its open end to the opening
  const arc = (hinge, r, to) => {
    const tip = at(hinge, n, r);
    const d = [to[0] - hinge[0], to[1] - hinge[1]];
    const sweep = n[0] * d[1] - n[1] * d[0] > 0 ? 1 : 0;
    return line(`leaf${state}`, hinge, tip) +
      `<path class="swingarc${state}" d="M${n3(tip[0])} ${n3(tip[1])} A${n3(r)} ${n3(r)} 0 0 ${sweep} ${n3(to[0])} ${n3(to[1])}"/>`;
  };
  const gap = line("gap", p1, p2);
  switch (w[6]) {
    case "passage":
      return gap;
    case "swing": {
      const [hinge, end] = w[7] === "end" ? [p2, p1] : [p1, p2];
      return gap + (shut ? line(`leaf${state}`, hinge, end) : arc(hinge, len, end));
    }
    case "double": {
      const mid = at(p1, u, len / 2);
      return gap + (shut ? line(`leaf${state}`, p1, p2) : arc(p1, len / 2, mid) + arc(p2, len / 2, mid));
    }
    case "sliding": {
      // On the side it opens to, a little off the wall; open, beside the opening towards its hinge end
      const off = (p) => at(p, n, 0.07);
      if (shut) return gap + line(`leaf${state}`, off(p1), off(p2));
      const shift = w[7] === "end" ? len : -len;
      return gap + line(`leaf${state}`, off(at(p1, u, shift)), off(at(p2, u, shift)));
    }
    default:
      return gap + line(`opening${state}`, p1, p2);
  }
};
// The floor key of a room or scanner, of an opening: the first floor without
export const floorKeyOf = (plan, item) => item.floor ?? floorsOf(plan)[0].key;
export const openingFloor = (plan, o) => o[4] || floorsOf(plan)[0].key;

// What the doors' contact sensors say: open, closed or nothing known, and the
// sensor's name and state as Home Assistant puts them for the tooltip. Worked
// out anew only when a sensor changed: Home Assistant replaces a state object
// only then, so comparing the objects is enough.
export class DoorWatch {
  constructor() {
    this.states = {};
    this._seen = [];
  }

  // Whether a door's contact changed since the last call
  update(plan, hass) {
    const doors = (plan?.openings || []).map((o) => o[5]).filter(Boolean);
    const seen = doors.map((id) => hass?.states?.[id]);
    if (seen.length === this._seen.length && seen.every((e, i) => e === this._seen[i])) return false;
    this._seen = seen;
    this.states = {};
    doors.forEach((id, i) => {
      const entity = seen[i];
      if (!entity) return;
      const open = entity.state === "on" ? true : entity.state === "off" ? false : null;
      const state = hass.formatEntityState?.(entity) ?? entity.state;
      this.states[id] = { open, name: entity.attributes.friendly_name || id, state };
    });
    return true;
  }
}
export const floorOf = (plan, key) => floorsOf(plan).find((f) => f.key === key) || floorsOf(plan)[0];
export const levelOfFloor = (plan, key) => elevationOf(floorOf(plan, key));
// The names of the floors of a level, as one label
export const levelName = (plan, level) =>
  floorsOf(plan).filter((f) => elevationOf(f) === level).map((f) => f.name || f.key).join(" · ");
// The level a position is on; a plan of one level has only that one
export const positionLevel = (plan, pos) => pos?.level ?? levelsOf(plan)[0];
// The plan of one level: its rooms, openings, stairs and scanners; trackers and settings stay
export const onLevel = (plan, level) => {
  if (!plan || level == null || levelsOf(plan).length < 2) return plan;
  const keys = new Set(floorsOf(plan).filter((f) => elevationOf(f) === level).map((f) => f.key));
  return {
    ...plan,
    rooms: plan.rooms.filter((r) => keys.has(floorKeyOf(plan, r))),
    openings: (plan.openings || []).filter((o) => keys.has(openingFloor(plan, o))),
    stairs: (plan.stairs || []).filter((s) => keys.has(s.floor) || keys.has(s.to)),
    scanners: plan.scanners.filter((s) => keys.has(floorKeyOf(plan, s))),
  };
};
// The room with walls at a point, the one drawn last on top; null outside
const inPolygon = (pts, x, y) => {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i];
    const [xj, yj] = pts[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
export const spaceAt = (plan, x, y) =>
  [...plan.rooms].reverse().find((r) => !r.zone && inPolygon(roomPoints(r), x, y)) || null;
// The floor a point of a level lies on: its room's, else the level's first floor
export const floorAt = (plan, level, x, y) => {
  const room = spaceAt(onLevel(plan, level), x, y);
  if (room) return floorKeyOf(plan, room);
  return (floorsOf(plan).find((f) => elevationOf(f) === level) || floorsOf(plan)[0]).key;
};
// The level shown: the one kept if the plan still has it, else the lowest
export const shownLevel = (plan, kept) => {
  const levels = levelsOf(plan);
  return levels.includes(kept) ? kept : levels.includes(0) ? 0 : levels[0];
};
// A switch between the levels; nothing for a plan of one level
export const levelSwitch = (plan, level, attr = "data-act=\"level\"") => {
  const levels = levelsOf(plan);
  if (levels.length < 2) return "";
  return `<div class="levels">${levels
    .slice()
    .reverse()
    .map((l) => `<button ${attr} data-key="${l}" class="${l === level ? "on" : ""}">${esc(levelName(plan, l))}</button>`)
    .join("")}</div>`;
};

export const trackerColor = (plan, key) => {
  const i = (plan?.trackers || []).findIndex((t) => t.key === key);
  return COLORS[(i < 0 ? 0 : i) % COLORS.length];
};

// What each tracker and each scanner shows: position, readings, colour, whether the scanner is silent
export const planInfo = (plan, positions, scannerPos, offline = []) => {
  const info = { trackers: {}, scanners: {} };
  for (const s of plan.scanners) {
    info.scanners[s.key] = { name: s.name, p: scannerPos(s), z: s.z, offline: offline.includes(s.key), paused: !!s.paused, trackers: [] };
  }
  plan.trackers.forEach((tr, i) => {
    const color = COLORS[i % COLORS.length];
    const pos = positions[tr.key] || {};
    const readings = pos.readings || {};
    const seen = pos.x != null && pos.y != null;
    info.trackers[tr.key] = { name: tr.name, color, readings, p: seen ? pos : null, room: pos.room, paused: !!tr.paused };
    for (const s of plan.scanners) {
      const r = readings[s.key] || {};
      info.scanners[s.key].trackers.push({ key: tr.key, name: tr.name, color, d: r.distance ?? null, rssi: r.rssi, used: !!r.used });
    }
  });
  return info;
};

// Rotation and labels: per browser, under a key of the card or of the panel
// A number kept in the browser; the fallback without one
export const loadNumber = (key, fallback) => {
  let v = null;
  try {
    v = window.localStorage.getItem(key);
  } catch (e) {
    // no storage
  }
  const n = v === null ? NaN : Number(v);
  return Number.isFinite(n) ? n : fallback;
};

export const loadRot = (key, fallback) => {
  let v = null;
  try {
    v = window.localStorage.getItem(key);
  } catch (e) {
    // no storage
  }
  const r = v === null ? fallback : parseInt(v, 10);
  return [0, 90, 180, 270].includes(r) ? r : 0;
};

export const loadLabels = (key, fallback) => {
  try {
    const v = JSON.parse(window.localStorage.getItem(key) || "null");
    if (v && typeof v === "object") return { ...fallback, ...v };
  } catch (e) {
    // no storage or bad content
  }
  return fallback;
};

export const keep = (key, value) => {
  try {
    window.localStorage.setItem(key, typeof value === "string" ? value : JSON.stringify(value));
  } catch (e) {
    // no storage
  }
};

// Turn a text back at its anchor so it stays readable on the rotated plan
const upright = (rot, x, y, extra = 0) => (extra - rot ? ` transform="rotate(${extra - rot} ${x} ${y})"` : "");

export const dotHtml = (tr, i, pos, { rot, labels, open }) => {
  const color = COLORS[i % COLORS.length];
  return (
    `<g class="tracker${open ? " open" : ""}" data-key="${esc(tr.key)}"><circle cx="${pos.x}" cy="${pos.y}" r="0.28" fill="${color}"/>` +
    (labels.trackers
      ? `<text class="tlabel" x="${pos.x}" y="${pos.y - 0.42}" fill="${color}"${upright(rot, pos.x, pos.y)}>${esc(tr.name)}</text>`
      : "") +
    `</g>`
  );
};

// The floor plan as SVG. `marks` goes above the rooms and below the scanners
// (true positions, run positions), `trails` below the trackers.
// The whole plan on screen, in the units of the plan: rotated, with a margin
const fullBox = (B, rot) => {
  const pad = 0.9;
  const landscape = rot % 180 !== 0;
  return [-pad, -pad, (landscape ? B.h : B.w) + 2 * pad, (landscape ? B.w : B.h) + 2 * pad];
};

const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

// The part of the plan in view. Zoomed in (view.k > 1), the box takes the
// shape of the map (view.a = width / height), so a zoomed plan fills it,
// and its centre stays where the plan is.
export const viewBox = (B, rot, view) => {
  let [x, y, w, h] = fullBox(B, rot);
  if (!view || view.k <= 1) return [x, y, w, h];
  if (view.a > 0) {
    if (w / h < view.a) {
      x -= (h * view.a - w) / 2;
      w = h * view.a;
    } else {
      y -= (w / view.a - h) / 2;
      h = w / view.a;
    }
  }
  const vw = w / view.k;
  const vh = h / view.k;
  view.cx = clamp(view.cx, x + vw / 2, x + w - vw / 2);
  view.cy = clamp(view.cy, y + vh / 2, y + h - vh / 2);
  return [view.cx - vw / 2, view.cy - vh / 2, vw, vh];
};

export const planSvg = (whole, o) => {
  // One level at a time: its rooms, openings, stairs and scanners, the trackers on it
  const plan = onLevel(whole, o.level);
  const here = (pos) => o.level == null || positionLevel(whole, pos) === o.level;
  const B = o.bounds;
  const rot = o.rot;
  // Rotate the plan as a whole, turn every text back at its anchor so it stays readable
  const planTf = {
    0: "",
    90: `rotate(90) translate(0 ${-B.h})`,
    180: `rotate(180) translate(${-B.w} ${-B.h})`,
    270: `rotate(270) translate(${-B.w} 0)`,
  }[rot];
  const rooms = plan.rooms
    .map((r) => {
      const cls = (r.zone ? "zone" : r.outdoor ? "room outdoor" : "room") + (r.tracked === false ? " untracked" : "");
      const [lx, ly] = roomLabelPos(r);
      const fs = r.fs ? ` style="font-size:${r.fs}px"` : "";
      // A room's own `rot` is relative to the plan; on screen the label stays
      // horizontal or reads from bottom to top
      const screenRot = r.rot ? ((((r.rot + rot) % 180) + 180) % 180 === 0 ? 0 : -90) : 0;
      const label = r.label === false || !o.labels.rooms || !r.name
        ? ""
        : `<text class="rlabel" x="${lx}" y="${ly}"${fs}${upright(rot, lx, ly, screenRot)}>${esc(r.name)}</text>`;
      const shape = r.points
        ? `<polygon class="${cls}" points="${r.points.map((p) => p.join(",")).join(" ")}"/>`
        : `<rect class="${cls}" x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}"/>`;
      return shape + label;
    })
    .join("");
  // Doors and open passages, shut or open as their contact says; a tap on one
  // with a contact opens the sensor's dialog where the card allows it
  const openings = (plan.openings || [])
    .map((w) => {
      const id = w[5];
      const door = id ? o.doors?.[id] : null;
      const shape = openingShapes(w, door ? door.open : null);
      if (!door) return shape;
      return `<g class="doorg"${o.doorDialog ? ` data-entity="${esc(id)}"` : ""}>` +
        `<title>${esc(door.name)}: ${esc(door.state)}</title>${shape}` +
        `<line class="doorhit" x1="${w[0]}" y1="${w[1]}" x2="${w[2]}" y2="${w[3]}"/></g>`;
    })
    .join("");
  // Stairs: a hatched outline where trackers go from one floor to the other
  const stairs = (plan.stairs || [])
    .map((st) => `<polygon class="stairs" points="${st.points.map((p) => p.join(",")).join(" ")}"/>`)
    .join("");
  let circles = "";
  const dots = [];
  plan.trackers.forEach((tr, i) => {
    const pos = o.positions[tr.key] || {};
    if (pos.x == null || pos.y == null || !here(pos)) return;
    dots.push(dotHtml(tr, i, pos, { rot, labels: o.labels, open: o.openTracker === tr.key }));
    if (o.circles === tr.key) {
      const readings = pos.readings || {};
      circles += plan.scanners
        .filter((s) => readings[s.key]?.used)
        .map((s) => {
          const [x, y] = o.scannerPos(s);
          return `<circle class="range" cx="${x}" cy="${y}" r="${readings[s.key].distance}" stroke="${COLORS[i % COLORS.length]}"/>`;
        })
        .join("");
    }
  });
  const scanners = plan.scanners
    .map((s) => {
      const [x, y] = o.scannerPos(s);
      const cls = `scanner${o.movable === s.key ? " movable" : ""}${o.openScanner === s.key ? " open" : ""}` +
        `${o.offline?.includes(s.key) ? " offline" : ""}${s.paused ? " paused" : ""}`;
      return (
        `<g class="${cls}" data-key="${esc(s.key)}">` +
        `<rect x="${x - 0.22}" y="${y - 0.22}" width="0.44" height="0.44" rx="0.08"/>` +
        (o.labels.scanners ? `<text class="slabel" x="${x}" y="${y + 0.62}"${upright(rot, x, y)}>${esc(s.name)}</text>` : "") +
        `</g>`
      );
    })
    .join("");
  return `<svg viewBox="${viewBox(B, rot, o.view).join(" ")}" preserveAspectRatio="${o.align || "xMidYMin"} meet">` +
    `<g id="plan" transform="${planTf}">${rooms}${stairs}${openings}${circles}${o.marks || ""}<g id="trails">${o.trails || ""}</g>` +
    `${scanners}<g id="dots">${dots.join("")}</g></g></svg>`;
};

// A crosshair at a true position: dashed while it is chosen, solid while a run is going
export const crosshair = (x, y, live) =>
  `<g class="truepos${live ? " live" : ""}"><circle cx="${x}" cy="${y}" r="0.3"/>` +
  `<line x1="${x - 0.45}" y1="${y}" x2="${x + 0.45}" y2="${y}"/>` +
  `<line x1="${x}" y1="${y - 0.45}" x2="${x}" y2="${y + 0.45}"/></g>`;

// The point of the plan under the pointer, inside the plan
export const toPlan = (root, e, bounds) => {
  const plan = root.getElementById("plan");
  const pt = plan.ownerSVGElement.createSVGPoint();
  pt.x = e.clientX;
  pt.y = e.clientY;
  const p = pt.matrixTransform(plan.getScreenCTM().inverse());
  return [Math.min(Math.max(p.x, 0), bounds.w), Math.min(Math.max(p.y, 0), bounds.h)];
};

export const snap = (v) => Math.round(v * 20) / 20;

// The facts of a tracker or a scanner, for the tooltip and the card's info box.
// `plain` is what users who are no administrators get: the name and where it
// is, no readings (the integration sends them none)
export const detailHtml = (info, kind, key, t, fmt, plain = false) => {
  if (kind === "tracker") {
    const tr = info.trackers[key];
    if (!tr) return "";
    if (plain) {
      const where = tr.paused ? t.paused : tr.p ? tr.room ?? t.unknown : t.notSeen;
      return `<b><span class="dot" style="background:${tr.color}"></span>${esc(tr.name)}</b><div class="sub">${esc(where)}</div>`;
    }
    const rows = Object.values(info.scanners)
      .map((s) => {
        const e = s.trackers.find((x) => x.key === key) || {};
        const status = s.paused ? t.paused : s.offline ? t.offline : e.d == null ? t.notSeen : e.used ? "" : t.ignored;
        return `<tr class="${e.used ? "" : "ign"}"><td>${esc(s.name)}</td><td class="num">${e.d == null ? "" : `${fmt(e.d)} m`}</td>` +
          `<td class="num">${e.rssi == null ? "" : `${fmt(e.rssi, 0)} dBm`}</td><td>${status}</td></tr>`;
      })
      .join("");
    const posText = tr.paused ? t.paused : tr.p
      ? `${esc(tr.room ?? t.unknown)} (${fmt(tr.p.x)} / ${fmt(tr.p.y)} m) · ${tr.p.scanner_count} ${t.count}`
      : t.notSeen;
    return `<b><span class="dot" style="background:${tr.color}"></span>${esc(tr.name)}</b><div class="sub">${t.position}: ${posText}</div><table>${rows}</table>`;
  }
  const s = info.scanners[key];
  if (!s) return "";
  const rows = s.trackers
    .map(
      (e) =>
        `<tr class="${e.used ? "" : "ign"}"><td><span class="dot" style="background:${e.color}"></span>${esc(e.name)}</td>` +
        `<td class="num">${e.d == null ? "" : `${fmt(e.d)} m`}</td><td class="num">${e.rssi == null ? "" : `${fmt(e.rssi, 0)} dBm`}</td>` +
        `<td>${e.d == null ? t.notSeen : e.used ? "" : t.ignored}</td></tr>`
    )
    .join("");
  const off = s.paused ? `<div class="sub">${esc(t.paused)}</div>` : s.offline ? `<div class="sub offline">${esc(t.offline)}</div>` : "";
  if (plain) return `<b>${esc(s.name)}</b>${off}`;
  return `<b>${esc(s.name)}</b>${off}<div class="sub">${t.position} ${fmt(s.p[0])} / ${fmt(s.p[1])} m · ${t.height} ${fmt(s.z)} m</div><table>${rows}</table>`;
};

// Tooltip next to the pointer over a scanner or a tracker; not on touch
export const bindHover = (map, tip, html) => {
  if (!map || !tip) return;
  let over = null;
  const place = (e) => {
    const r = map.getBoundingClientRect();
    let x = e.clientX - r.left + 14;
    const y = e.clientY - r.top + 14;
    if (x + tip.offsetWidth > r.width) x = Math.max(0, e.clientX - r.left - tip.offsetWidth - 14);
    tip.style.left = `${x}px`;
    tip.style.top = `${y}px`;
  };
  map.addEventListener("pointerover", (e) => {
    const g = e.target.closest?.(".scanner, .tracker");
    if (!g || e.pointerType === "touch") return;
    over = { kind: g.classList.contains("scanner") ? "scanner" : "tracker", key: g.dataset.key };
    tip.innerHTML = html(over.kind, over.key);
    tip.style.display = tip.innerHTML ? "block" : "none";
    place(e);
  });
  map.addEventListener("pointermove", (e) => {
    if (over) place(e);
  });
  map.addEventListener("pointerout", (e) => {
    const g = e.target.closest?.(".scanner, .tracker");
    if (!g || g.contains(e.relatedTarget)) return;
    over = null;
    tip.style.display = "none";
  });
  // Live data: the tooltip follows the readings while the pointer stays
  return () => {
    if (over) tip.innerHTML = html(over.kind, over.key);
  };
};

// Go to a page of Home Assistant without reloading it
export const navigate = (path, replace = false) => {
  if (replace) window.history.replaceState(null, "", path);
  else window.history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace } }));
};

// Zoom and pan of the plan in a map: pinch, wheel (on the card with Ctrl, as a
// trackpad pinch sends it), the buttons in the corner; drag pans while
// zoomed in. The map stays, the plan in it is redrawn every second: the view
// lives here and goes into every drawing (planSvg's `view`).
export class PlanZoom {
  // geom() returns {bounds, rot}; wheel: zoom with the plain wheel too
  constructor({ geom, texts, wheel }) {
    this.geom = geom;
    this.texts = texts;
    this.wheel = wheel;
    this.view = null;
  }

  // Bind to a (new) map element
  attach(map) {
    this.map = map;
    this.pointers = new Map();
    this.gesture = null;
    const btns = document.createElement("div");
    btns.className = "zoombtns";
    map.append(btns);
    this.btns = btns;
    this._buttons();
    btns.addEventListener("click", (e) => {
      e.stopPropagation();
      const b = e.target.closest("[data-zoom]");
      if (!b || b.disabled) return;
      if (b.dataset.zoom === "fit") this.reset();
      else this.zoomBy(b.dataset.zoom === "in" ? 1.5 : 1 / 1.5);
    });
    map.addEventListener("wheel", (e) => this._wheel(e), { passive: false });
    map.addEventListener("pointerdown", (e) => this._down(e));
    map.addEventListener("pointermove", (e) => this._move(e));
    for (const ev of ["pointerup", "pointercancel"]) map.addEventListener(ev, (e) => this._up(e));
    // The click that ends a pan or a pinch selects nothing
    map.addEventListener("click", (e) => {
      if (this.moved) {
        e.stopPropagation();
        e.preventDefault();
        this.moved = false;
      }
    }, true);
  }

  reset() {
    this.view = null;
    this._apply();
  }

  zoomBy(f) {
    const b = this._box();
    if (b) this._zoomAt([b.x + b.width / 2, b.y + b.height / 2], (this.view?.k || 1) * f);
  }

  _svg() {
    return this.map?.querySelector("svg:not(.mdi)");
  }

  _box() {
    return this._svg()?.viewBox.baseVal;
  }

  // Screen point → plan view units
  _pt(x, y) {
    const svg = this._svg();
    const pt = svg.createSVGPoint();
    pt.x = x;
    pt.y = y;
    const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    return [p.x, p.y];
  }

  // Plan units per screen pixel
  _scale() {
    return 1 / (this._svg().getScreenCTM()?.a || 1);
  }

  _zoomAt(p, k) {
    const svg = this._svg();
    const b = this._box();
    if (!svg || !b) return;
    const k0 = this.view?.k || 1;
    const k1 = clamp(k, 1, 10);
    if (k1 <= 1.001) {
      this.reset();
      return;
    }
    const r = svg.getBoundingClientRect();
    const c = [b.x + b.width / 2, b.y + b.height / 2];
    this.view = { k: k1, cx: p[0] + ((c[0] - p[0]) * k0) / k1, cy: p[1] + ((c[1] - p[1]) * k0) / k1, a: r.width / r.height };
    this._apply();
  }

  _panBy(dx, dy) {
    if (!this.view) return;
    const s = this._scale();
    this.view.cx -= dx * s;
    this.view.cy -= dy * s;
    this._apply();
  }

  _apply() {
    const svg = this._svg();
    if (svg) {
      const { bounds, rot } = this.geom();
      svg.setAttribute("viewBox", viewBox(bounds, rot, this.view).join(" "));
    }
    this.map?.classList.toggle("zoomed", !!this.view);
    this._buttons();
  }

  _buttons() {
    if (!this.btns) return;
    const t = this.texts();
    const k = this.view?.k || 1;
    const btn = (z, name, title, off) =>
      iconButton(name, title, `data-zoom="${z}"${off ? " disabled" : ""}`);
    const html = btn("in", "plus", t.zoomIn, k >= 10) + btn("out", "minus", t.zoomOut, k <= 1) +
      (this.view ? btn("fit", "fit", t.fit, false) : "");
    if (this.btns.innerHTML !== html) this.btns.innerHTML = html;
  }

  _wheel(e) {
    if (!this._svg() || (!this.wheel && !e.ctrlKey)) return;
    e.preventDefault();
    // A trackpad pinch comes as small steps with Ctrl
    const f = Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0015));
    this._zoomAt(this._pt(e.clientX, e.clientY), (this.view?.k || 1) * f);
  }

  _down(e) {
    if (!this._svg() || e.target.closest(".zoombtns, .maptools, .scanner.movable") || (e.pointerType === "mouse" && e.button !== 0)) return;
    if (this.skip?.(e)) return;
    this.pointers.set(e.pointerId, [e.clientX, e.clientY]);
    this.moved = false;
    this._start();
  }

  _start() {
    const ps = [...this.pointers.values()];
    if (ps.length >= 2) {
      const [a, b] = ps;
      this.gesture = { pinch: true, d: Math.hypot(a[0] - b[0], a[1] - b[1]), m: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
    } else if (ps.length === 1) {
      this.gesture = { pinch: false, p: ps[0], pan: false };
    } else this.gesture = null;
  }

  _move(e) {
    if (!this.pointers.has(e.pointerId) || !this.gesture) return;
    this.pointers.set(e.pointerId, [e.clientX, e.clientY]);
    const g = this.gesture;
    const ps = [...this.pointers.values()];
    if (g.pinch && ps.length >= 2) {
      const [a, b] = ps;
      const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      if (g.d > 0) this._zoomAt(this._pt(m[0], m[1]), (this.view?.k || 1) * (d / g.d));
      this._panBy(m[0] - g.m[0], m[1] - g.m[1]);
      g.d = d;
      g.m = m;
      this.moved = true;
    } else if (!g.pinch && this.view) {
      const dx = e.clientX - g.p[0];
      const dy = e.clientY - g.p[1];
      if (!g.pan && Math.hypot(dx, dy) < 5) return;
      if (!g.pan) {
        g.pan = true;
        this.map.setPointerCapture?.(e.pointerId);
        this.map.classList.add("panning");
      }
      this._panBy(dx, dy);
      g.p = [e.clientX, e.clientY];
      this.moved = true;
    }
  }

  _up(e) {
    if (!this.pointers.delete(e.pointerId)) return;
    this.map.classList.remove("panning");
    this._start();
  }
}

// Material Design Icons, as Home Assistant draws them
export const MDI = {
  menu: "M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",
  plus: "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
  minus: "M19,13H5V11H19V13Z",
  info: "M11,9H13V7H11M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M11,17H13V11H11V17Z",
  fit: "M17,4H20C21.1,4 22,4.9 22,6V8H20V6H17V4M4,8V6H7V4H4C2.9,4 2,4.9 2,6V8H4M20,16V18H17V20H20C21.1,20 22,19.1 22,18V16H20M7,18H4V16H2V18C2,19.1 2.9,20 4,20H7V18M18,8H6V16H18V8M16,14H8V10H16V14Z",
  close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
  back: "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z",
  refresh: "M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z",
  cog: "M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10M10,22C9.75,22 9.54,21.82 9.5,21.58L9.13,18.93C8.5,18.68 7.96,18.34 7.44,17.94L4.95,18.95C4.73,19.03 4.46,18.95 4.34,18.73L2.34,15.27C2.21,15.05 2.27,14.78 2.46,14.63L4.57,12.97L4.5,12L4.57,11L2.46,9.37C2.27,9.22 2.21,8.95 2.34,8.73L4.34,5.27C4.46,5.05 4.73,4.96 4.95,5.05L7.44,6.05C7.96,5.66 8.5,5.32 9.13,5.07L9.5,2.42C9.54,2.18 9.75,2 10,2H14C14.25,2 14.46,2.18 14.5,2.42L14.87,5.07C15.5,5.32 16.04,5.66 16.56,6.05L19.05,5.05C19.27,4.96 19.54,5.05 19.66,5.27L21.66,8.73C21.79,8.95 21.73,9.22 21.54,9.37L19.43,11L19.5,12L19.43,13L21.54,14.63C21.73,14.78 21.79,15.05 21.66,15.27L19.66,18.73C19.54,18.95 19.27,19.04 19.05,18.95L16.56,17.95C16.04,18.34 15.5,18.68 14.87,18.93L14.5,21.58C14.46,21.82 14.25,22 14,22H10M11.25,4L10.88,6.61C9.68,6.86 8.62,7.5 7.85,8.39L5.44,7.35L4.69,8.65L6.8,10.2C6.4,11.37 6.4,12.64 6.8,13.8L4.68,15.36L5.43,16.66L7.86,15.62C8.63,16.5 9.68,17.14 10.87,17.38L11.24,20H12.76L13.13,17.39C14.32,17.14 15.37,16.5 16.14,15.62L18.57,16.66L19.32,15.36L17.2,13.81C17.6,12.64 17.6,11.37 17.2,10.2L19.31,8.65L18.56,7.35L16.15,8.39C15.38,7.5 14.32,6.86 13.12,6.62L12.75,4H11.25Z",
  plus: "M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z",
  delete: "M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z",
  play: "M8,5.14V19.14L19,12.14L8,5.14Z",
  pause: "M14,19H18V5H14M6,19H10V5H6V19Z",
  stop: "M18,18H6V6H18V18Z",
  chevron: "M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z",
  rotate: "M16.89,15.5L18.31,16.89C19.21,15.73 19.76,14.39 19.93,13H17.91C17.77,13.87 17.43,14.72 16.89,15.5M13,17.9V19.92C14.39,19.75 15.74,19.21 16.9,18.31L15.46,16.87C14.71,17.41 13.87,17.76 13,17.9M19.93,11C19.76,9.61 19.21,8.27 18.31,7.11L16.89,8.53C17.43,9.28 17.77,10.13 17.91,11M15.55,5.55L11,1V4.07C7.06,4.56 4,7.92 4,12C4,16.08 7.05,19.44 11,19.93V17.91C8.16,17.43 6,14.97 6,12C6,9.03 8.16,6.57 11,6.09V10L15.55,5.55Z",
  label: "M16,17H5V7H16L19.55,12M17.63,5.84C17.27,5.33 16.67,5 16,5H5A2,2 0 0,0 3,7V17A2,2 0 0,0 5,19H16C16.67,19 17.27,18.66 17.63,18.15L22,12L17.63,5.84Z",
  move: "M13,6V11H18V7.75L22.25,12L18,16.25V13H13V18H16.25L12,22.25L7.75,18H11V13H6V16.25L1.75,12L6,7.75V11H11V6H7.75L12,1.75L16.25,6H13Z",
  plan: "M2,2H8V4H16V2H22V8H20V16H22V22H16V20H8V22H2V16H4V8H2V2M16,8V6H8V8H6V16H8V18H16V16H18V8H16M4,4V6H6V4H4M18,4V6H20V4H18M4,18V20H6V18H4M18,18V20H20V18H18Z",
  scanner: "M4.93,4.93C3.12,6.74 2,9.24 2,12C2,14.76 3.12,17.26 4.93,19.07L6.34,17.66C4.89,16.22 4,14.22 4,12C4,9.79 4.89,7.78 6.34,6.34L4.93,4.93M19.07,4.93L17.66,6.34C19.11,7.78 20,9.79 20,12C20,14.22 19.11,16.22 17.66,17.66L19.07,19.07C20.88,17.26 22,14.76 22,12C22,9.24 20.88,6.74 19.07,4.93M7.76,7.76C6.67,8.85 6,10.35 6,12C6,13.65 6.67,15.15 7.76,16.24L9.17,14.83C8.45,14.11 8,13.11 8,12C8,10.89 8.45,9.89 9.17,9.17L7.76,7.76M16.24,7.76L14.83,9.17C15.55,9.89 16,10.89 16,12C16,13.11 15.55,14.11 14.83,14.83L16.24,16.24C17.33,15.15 18,13.65 18,12C18,10.35 17.33,8.85 16.24,7.76M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10Z",
  tracker: "M12,11.5A2.5,2.5 0 0,1 9.5,9A2.5,2.5 0 0,1 12,6.5A2.5,2.5 0 0,1 14.5,9A2.5,2.5 0 0,1 12,11.5M12,2A7,7 0 0,0 5,9C5,14.25 12,22 12,22C12,22 19,14.25 19,9A7,7 0 0,0 12,2Z",
  calibration: "M11,2V4.07C7.38,4.53 4.53,7.38 4.07,11H2V13H4.07C4.53,16.62 7.38,19.47 11,19.93V22H13V19.93C16.62,19.47 19.47,16.62 19.93,13H22V11H19.93C19.47,7.38 16.62,4.53 13,4.07V2M11,6.08V8H13V6.09C15.5,6.5 17.5,8.5 17.92,11H16V13H17.91C17.5,15.5 15.5,17.5 13,17.92V16H11V17.91C8.5,17.5 6.5,15.5 6.08,13H8V11H6.09C6.5,8.5 8.5,6.5 11,6.08M12,11A1,1 0 0,0 11,12A1,1 0 0,0 12,13A1,1 0 0,0 13,12A1,1 0 0,0 12,11Z",
  coverage: "M3,21H6V18H3M8,21H11V14H8M13,21H16V9H13M18,21H21V3H18V21Z",
  timeline: "M13.5,8H12V13L16.28,15.54L17,14.33L13.5,12.25V8M13,3A9,9 0 0,0 4,12H1L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3",
  save: "M15,9H5V5H15M12,19A3,3 0 0,1 9,16A3,3 0 0,1 12,13A3,3 0 0,1 15,16A3,3 0 0,1 12,19M17,3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V7L17,3Z",
  check: "M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z",
  alert: "M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z",
  settings: "M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z",
};

// Home Assistant's own icon and icon button, with the paths above: nothing to load
export const icon = (name) => `<ha-svg-icon path="${MDI[name]}"></ha-svg-icon>`;
export const iconButton = (name, label, attrs = "") =>
  `<ha-icon-button path="${MDI[name]}" label="${esc(label)}"${attrs ? ` ${attrs}` : ""}></ha-icon-button>`;

// How long a failed subscription waits before it tries again (ms)
const RETRY_MS = 30000;

// The live subscription of the card and the page: one at a time, none left
// behind by an element that went away while it was being set up, and after a
// failure (the integration not loaded, say) a new try only every RETRY_MS
export class LiveSubscription {
  constructor(host, onEvent, onError) {
    this._host = host;
    this._onEvent = onEvent;
    this._onError = onError;
    this._unsub = null;
    // Bumped by close(): a subscription that arrives for an older one is dropped
    this._gen = 0;
    this._pending = -1;
    this._retryAt = 0;
    this._timer = null;
  }

  get active() {
    return !!this._unsub;
  }

  // Subscribe unless subscribed, on the way, waiting for a retry or the host is gone
  ensure(hass) {
    this._hass = hass;
    if (!hass || this._unsub || this._pending === this._gen || !this._host.isConnected) return;
    if (Date.now() < this._retryAt) return;
    const gen = (this._pending = this._gen);
    hass.connection
      .subscribeMessage((event) => this._onEvent(event), { type: "ble_floorplan/subscribe" })
      .then(
        (unsub) => {
          if (this._pending === gen) this._pending = -1;
          if (gen !== this._gen || !this._host.isConnected) {
            unsub().catch(() => {});
            if (gen !== this._gen) this.ensure(this._hass);
            return;
          }
          this._unsub = unsub;
          this._retryAt = 0;
          this._onError(null);
        },
        (err) => {
          if (this._pending === gen) this._pending = -1;
          if (gen !== this._gen) return;
          this._retryAt = Date.now() + RETRY_MS;
          clearTimeout(this._timer);
          this._timer = setTimeout(() => this.ensure(this._hass), RETRY_MS);
          this._onError(err);
        }
      );
  }

  close() {
    this._gen += 1;
    this._retryAt = 0;
    clearTimeout(this._timer);
    this._timer = null;
    if (this._unsub) {
      const unsub = this._unsub;
      this._unsub = null;
      unsub().catch(() => {});
    }
  }
}

// The floor plan, its tooltip and the icon buttons on it
export const PLAN_CSS = `
  .map { position: relative; min-width: 0; }
  .map svg:not(.mdi) { width: 100%; height: 100%; display: block; touch-action: pan-x pan-y; overflow: hidden; }
  .map.zoomed svg:not(.mdi), .map.aim svg:not(.mdi) { touch-action: none; }
  .map.zoomed svg:not(.mdi) { cursor: grab; }
  .map.panning svg:not(.mdi) { cursor: grabbing; }
  .zoombtns { position: absolute; right: 8px; bottom: 8px; display: flex; flex-direction: column; gap: 2px; z-index: 1;
    background: var(--card-background-color); border-radius: 20px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2); }
  .zoombtns ha-icon-button { color: var(--secondary-text-color); }
  .map.aim svg:not(.mdi) { cursor: crosshair; }
  .room { fill: var(--card-background-color); stroke: var(--primary-text-color); stroke-width: 0.08; stroke-linejoin: miter; }
  .room.outdoor { fill: none; stroke-width: 0.04; stroke-dasharray: 0.25 0.15; opacity: 0.6; }
  .untracked { opacity: 0.4; }
  .zone { fill: none; stroke: var(--secondary-text-color); stroke-width: 0.03; stroke-dasharray: 0.15 0.12; }
  .gap { stroke: var(--card-background-color); stroke-width: 0.12; }
  .stairs { fill: var(--secondary-text-color); fill-opacity: 0.14; stroke-dasharray: 0.12 0.08; stroke: var(--secondary-text-color); stroke-width: 0.03; }
  .levels { position: absolute; left: 8px; top: 8px; z-index: 2; display: flex; flex-direction: column; gap: 2px; padding: 2px;
    background: var(--card-background-color); border-radius: 12px; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2); }
  .levels button { font: inherit; font-size: var(--ha-font-size-s); border: none; border-radius: 10px; padding: 6px 12px; cursor: pointer; text-align: left;
    background: none; color: var(--secondary-text-color); max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .levels button.on { background: color-mix(in srgb, var(--primary-color) 16%, transparent); color: var(--primary-color); font-weight: var(--ha-font-weight-medium); }
  .opening { stroke: var(--secondary-text-color); stroke-width: 0.025; stroke-dasharray: 0.1 0.08; }
  .opening.closed { stroke-width: 0.05; stroke-dasharray: none; }
  .leaf { stroke: var(--secondary-text-color); stroke-width: 0.05; stroke-linecap: round; }
  .swingarc { fill: none; stroke: var(--secondary-text-color); stroke-width: 0.02; stroke-dasharray: 0.06 0.05; opacity: 0.7; }
  .leaf.open, .swingarc.open { stroke: var(--state-binary_sensor-active-color, var(--warning-color)); }
  .opening.open { stroke: var(--state-binary_sensor-active-color, var(--warning-color)); stroke-width: 0.05; }
  .doorhit { stroke: transparent; stroke-width: 0.4; }
  .doorg[data-entity] { cursor: pointer; }
  .rlabel { font-size: 0.38px; fill: var(--secondary-text-color); text-anchor: middle; dominant-baseline: middle; }
  .scanner rect { fill: var(--primary-text-color); }
  .scanner, .tracker { cursor: pointer; }
  .scanner.open rect { fill: var(--primary-color); stroke: var(--primary-color); stroke-width: 0.08; }
  .tracker.open circle { stroke: var(--primary-text-color); stroke-width: 0.06; }
  .scanner.movable { cursor: grab; }
  .scanner.movable rect { fill: var(--primary-color); }
  .scanner.offline rect { fill: var(--card-background-color); stroke: var(--error-color); stroke-width: 0.08; stroke-dasharray: 0.1 0.06; }
  .scanner.offline .slabel, .sub.offline { fill: var(--error-color); color: var(--error-color); }
  .scanner.paused rect { fill: var(--card-background-color); stroke: var(--disabled-text-color, #9e9e9e); stroke-width: 0.06; }
  .scanner.paused .slabel { fill: var(--disabled-text-color, #9e9e9e); }
  .slabel { font-size: 0.3px; fill: var(--primary-text-color); text-anchor: middle; }
  .tlabel { font-size: 0.36px; font-weight: 600; text-anchor: middle; }
  .range { fill: none; stroke-width: 0.04; stroke-dasharray: 0.12 0.1; opacity: 0.8; }
  .truepos circle { fill: none; stroke: var(--primary-color); stroke-width: 0.06; stroke-dasharray: 0.12 0.08; }
  .truepos line { stroke: var(--primary-color); stroke-width: 0.05; }
  .truepos.live circle { stroke-dasharray: none; stroke-width: 0.08; }
  .runmark { stroke: var(--card-background-color); stroke-width: 0.04; opacity: 0.85; }
  .cov { stroke: none; fill-opacity: 0.38; }
  .cov.l0 { fill: var(--error-color, #db4437); }
  .cov.l1 { fill: var(--warning-color, #ffa600); }
  .cov.l2 { fill: var(--success-color, #43a047); }
  .cov.up { stroke: var(--primary-text-color); stroke-width: 0.03; stroke-dasharray: 0.08 0.06; }
  .probe rect { fill: none; stroke: var(--primary-color); stroke-width: 0.06; stroke-dasharray: 0.1 0.07; }
  .probe text { font-size: 0.3px; font-weight: 600; fill: var(--primary-color); text-anchor: middle; dominant-baseline: middle; }
  .trail { fill: none; stroke-width: 0.08; stroke-linecap: round; stroke-linejoin: round; opacity: 0.55; }
  .tip { position: absolute; z-index: 3; pointer-events: none; white-space: nowrap; font-size: var(--ha-font-size-s); line-height: 1.5; display: none;
    background: var(--card-background-color); color: var(--primary-text-color);
    border: 1px solid var(--divider-color); border-radius: 8px; padding: 8px 12px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2); }
  .tip b, .info b { display: flex; align-items: center; font-weight: var(--ha-font-weight-medium); font-size: var(--ha-font-size-m); }
  .tip .sub, .info .sub { color: var(--secondary-text-color); }
  .tip table, .info table { border-collapse: collapse; margin-top: 4px; }
  .tip td, .info td { padding: 1px 12px 1px 0; }
  .tip td.num, .info td.num { text-align: right; font-variant-numeric: tabular-nums; }
  .tip tr.ign, .info tr.ign { color: var(--secondary-text-color); }
  .dot { display: inline-block; flex: none; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; }
  ha-icon-button { color: var(--secondary-text-color); }
  ha-icon-button.on { color: var(--primary-color); }
  .menu { position: absolute; right: 0; top: 44px; z-index: 4; display: flex; flex-direction: column; padding: 4px 0;
    background: var(--card-background-color); border-radius: 8px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25); white-space: nowrap; }
  .menu label { display: flex; align-items: center; gap: 12px; padding: 8px 16px; cursor: pointer; color: var(--primary-text-color); }
  .menu label:hover { background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
  .menu input { accent-color: var(--primary-color); width: 18px; height: 18px; margin: 0; }
`;
