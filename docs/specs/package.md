# Mod package (PKG)
What the mod ships and how its scripts hook into the game, AutoDrive Overdrive and Courseplay when they load: the
modDesc, the shipped files, the specialization that gives every drivable vehicle the button, and the hooks.

## modDesc and files
- **PKG-001** modDesc.xml has the English title "ADAddOn (AutoDrive Add-On)", the icon `icon_ADAddOn.dds`,
  supports multiplayer, depends on `FS25_AutoDrive` and loads `scripts/ADAddOnRegister.lua` and then
  `scripts/ADAddOn.lua`.
- **PKG-002** The English and German descriptions and the README name the seven modes the way the menu shows them
  (Fill Robot - In Stock, Fill Robot $$$, Milk Transport, Bale Collection, Top It Off, Refuel/Repair, Auto. Prod. Refill), the messages
  "Out of ..." and "Overfill detected." and the 95 % condition or fuel that Refuel/Repair skips; PATCH_NOTES.md and
  BEST_PRICE_NOTES.md state the 60 m best price distance.
- **PKG-003** Every file the scripts load ships with the mod: the three scripts, `textures/button_off.dds`,
  `textures/button_on.dds`, `textures/arrow_down.dds`, `textures/arrow_up.dds` and the icon.

## The specialization
- **PKG-010** `scripts/ADAddOnRegister.lua` registers the specialization `adAddOn` (class `ADAddOnSpec`, file
  `scripts/ADAddOnSpec.lua`), unless a specialization of that name is already registered.
- **PKG-011** Before the game validates the vehicle types, `<mod name>.adAddOn` is added to every vehicle type that
  has Drivable, except horses (Rideable) and types that already have it, and the log says
  `[ADAddOn] Added to <n> vehicle types`. Type managers other than the vehicle one get nothing.
- **PKG-012** The specialization needs Drivable (its prerequisite).

## Hooks
- **PKG-020** When the map loads with AutoDrive Overdrive present, the mod hooks AutoDrive's HUD (draw, mouse,
  mouse over), Pickup and Deliver (start, next task), the load and unload tasks, the trailer module (start
  unloading, loading, the unload trigger search), the hand-over to Courseplay (pass to Courseplay, StartCP,
  RestartCP), best price, the repair and refuel trips, the game's load trigger and Courseplay's bale job end. The
  original functions still run where the mod doesn't replace a result, and the log says
  `[ADAddOn] loaded, AutoDrive hooks installed`.
- **PKG-021** Without FS25_AutoDrive the log says `ERROR [ADAddOn] FS25_AutoDrive not found, add-on disabled` and
  the add-on stays off: no hooks, no bar, no work.
- **PKG-022** When one of the AutoDrive classes it needs is missing (AutoDrive, AutoDriveHud, PickupAndDeliverMode,
  LoadAtDestinationTask, StopAndDisableADTask, ADTaskModule, ADStateModule, ADGraphManager, ADTriggerManager,
  ADMessagesManager, AutoDriveMessageEvent), the log names each missing one
  (`AutoDrive class '<name>' not found, add-on disabled`) and the add-on stays off.
- **PKG-023** Optional parts that are missing are skipped and the rest loads: without AutoDrive's StartCP / RestartCP,
  Courseplay's bale job end or the trailer module's unload trigger search the log has a warning naming it; without
  AutoDrive's RepairTask, RefuelTask or ADInputManager the log says `AutoDrive's <name> not found: Repair/Refill
  disabled`.
- **PKG-024** A dedicated server creates no HUD overlays. Leaving the map deletes the five overlays (bar, button
  on/off, arrow up/down) and switches the add-on off.
