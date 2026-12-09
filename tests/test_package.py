"""Mod package (docs/specs/package.md, PKG): modDesc.xml, the shipped files, the specialization and the hooks."""
from harness import MOD_DIR, ROOT, check, moddesc, new_game, test

MODE_NAMES = ["Fill Robot - In Stock", "Fill Robot $$$", "Milk Transport", "Bale Collection", "Top It Off",
              "Refuel/Repair", "Auto. Prod. Refill"]

# every function the mod hooks when the map loads: (Lua expression, what it is)
HOOKED = [
    ("AD.AutoDriveHud.drawHud", "HUD draw"), ("AD.AutoDriveHud.mouseEventOnHudElements", "HUD mouse"),
    ("AD.AutoDriveHud.isMouseOverHud", "HUD mouse over"), ("AD.PickupAndDeliverMode.start", "Pickup and Deliver start"),
    ("AD.PickupAndDeliverMode.getNextTask", "next task"), ("AD.LoadAtDestinationTask.update", "load task"),
    ("AD.UnloadAtDestinationTask.update", "unload task"), ("LoadTrigger.update", "the game's load trigger"),
    ("AD.ADTrailerModule.startUnloadingIntoTrigger", "start unloading"), ("AD.ADTrailerModule.updateLoad", "loading"),
    ("AD.ADTrailerModule.lookForPossibleUnloadTrigger", "unload trigger search"),
    ("AD.AutoDrive.passToExternalMod_CP", "pass to Courseplay"), ("AD.AutoDrive.StartCP", "StartCP"),
    ("AD.AutoDrive.RestartCP", "RestartCP"), ("CP.AIDriveStrategyFindBales.finishJob", "Courseplay's bale job end"),
    ("AD.ADBestPrice.getMode", "best price"), ("AD.ADTaskModule.hasToRepair", "repair trip"),
    ("AD.ADTaskModule.hasToRefuel", "refuel trip"), ("AD.AutoDrive.getClosestRepairTrigger", "repair site"),
    ("AD.ADTriggerManager.getClosestRefuelDestination", "refuel destination"),
    ("AD.ADTriggerManager.getClosestRefuelTrigger", "refuel trigger"), ("AD.AutoDrive.getRequiredRefuels", "refuels"),
    ("AD.RepairTask.finished", "repair task end"), ("AD.RefuelTask.finished", "refuel task end"),
]
KEEP_ORIGINALS = "orig = {" + ", ".join(f'["{e}"] = {e}' for e, _ in HOOKED) + "}"


@test
def moddesc_basics():
    md = moddesc()
    check(md.findtext("title/en") == "ADAddOn (AutoDrive Add-On)", "PKG-001 the English title")
    check(md.findtext("iconFilename") == "icon_ADAddOn.dds", "PKG-001 the icon")
    check(md.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    check([d.text for d in md.iter("dependency")] == ["FS25_AutoDrive"], "PKG-001 depends on FS25_AutoDrive")
    files = [f.get("filename") for f in md.find("extraSourceFiles")]
    check(files == ["scripts/ADAddOnRegister.lua", "scripts/ADAddOn.lua"], f"PKG-001 the two scripts, in order: {files}")


@test
def docs_state_what_the_code_does():
    game = new_game(load_map=False)
    md = moddesc()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    menu = [game.ev(f"ADAddOn.MODE_NAMES[ADAddOn.MODE_ORDER[{i}]]") for i in range(1, 8)]
    check(menu == MODE_NAMES, f"PKG-002 the menu's names: {menu}")
    good = round(game.ev("ADAddOn.RR_GOOD") * 100)
    for name, text in (("en", md.findtext("description/en")), ("de", md.findtext("description/de")),
                       ("README", readme)):
        for mode in menu:
            check(mode in text, f"PKG-002 the {name} description names the mode {mode}")
        for message in ("Out of ...", "Overfill detected."):
            check(message in text, f"PKG-002 the {name} description quotes {message}")
        check(f"{good} %" in text, f"PKG-002 the {name} description states the {good} % of Refuel/Repair")
    distance = game.ev("ADAddOn.OWN_TARGET_DISTANCE")
    check(distance == 60, "PKG-002 best price looks 60 m around the target")
    for doc in ("PATCH_NOTES.md", "BEST_PRICE_NOTES.md"):
        check(f"within {distance} m" in (ROOT / doc).read_text(encoding="utf-8"), f"PKG-002 {doc} states {distance} m")


@test
def every_loaded_file_ships():
    game = new_game()
    loaded = [o.filename for o in game.ev("createdOverlays").values() if o.filename.startswith(MOD_DIR)]
    rels = sorted(f[len(MOD_DIR):] for f in loaded)
    check(rels == ["textures/arrow_down.dds", "textures/arrow_up.dds", "textures/button_off.dds",
                   "textures/button_on.dds"], f"PKG-003 the textures the HUD loads: {rels}")
    for rel in rels + ["scripts/ADAddOnRegister.lua", "scripts/ADAddOn.lua", "scripts/ADAddOnSpec.lua",
                       moddesc().findtext("iconFilename")]:
        check((ROOT / rel).is_file(), f"PKG-003 {rel} ships with the mod")


@test
def specialization_is_registered_once():
    game = new_game(load_map=False)
    spec = game.ev("specializations.adAddOn")
    check(spec.className == "ADAddOnSpec" and spec.filename == MOD_DIR + "scripts/ADAddOnSpec.lua",
          "PKG-010 the specialization adAddOn: class ADAddOnSpec in scripts/ADAddOnSpec.lua")
    game = new_game(load_map=False, setup="specializations.adAddOn = {name = 'adAddOn', className = 'Earlier', "
                                          "filename = g_currentModDirectory .. 'scripts/ADAddOnSpec.lua'}")
    check(game.ev("specializations.adAddOn.className") == "Earlier",
          "PKG-010 a specialization already registered under that name is kept")


@test
def added_to_drivable_vehicle_types():
    game = new_game(load_map=False)
    game.run("""
        local function t(...) return {specializations = {...}, specializationsByName = {}} end
        types = {tractor = t(Drivable, Motorized), horse = t(Drivable, Rideable), trailer = t(),
                 done = t(Drivable)}
        types.done.specializationsByName["FS25_ADAddOn.adAddOn"] = true
        tm = newTypeManager("vehicle", types)
        tm:validateTypes()
        ptm = newTypeManager("placeable", {barn = t(Drivable)})
        ptm:validateTypes()
    """)
    added = list(game.ev("tm.added").values())
    check(added == ["tractor=FS25_ADAddOn.adAddOn"], f"PKG-011 only the drivable non-horse type gets it: {added}")
    check(game.ev("tm.validated") is True, "PKG-011 the game's own validation still runs")
    check(game.logged("[ADAddOn] Added to 1 vehicle types") is not None, "PKG-011 the log says how many types")
    check(len(game.ev("ptm.added")) == 0, "PKG-011 other type managers get nothing")
    check(game.ev("ADAddOnSpec.prerequisitesPresent({Drivable})") is True
          and game.ev("ADAddOnSpec.prerequisitesPresent({Motorized})") is False, "PKG-012 the prerequisite is Drivable")


@test
def hooks_are_set_and_the_originals_still_run():
    game = new_game(before_map=KEEP_ORIGINALS)
    for expr, what in HOOKED:
        check(game.ev(f'orig["{expr}"] ~= {expr}'), f"PKG-020 the {what} is hooked")
    check(game.logged("[ADAddOn] loaded, AutoDrive hooks installed") is not None, "PKG-020 the log says it loaded")
    game.run("""
        v = newVehicle()
        hud = {}
        AD.AutoDriveHud.drawHud(hud, v)
        AD.PickupAndDeliverMode.start(newMode(v))
        task = nextTask(v, "other")
        lt = {isServer = true, isLoading = false}
        LoadTrigger.update(lt, 16)
        tm = {vehicle = v}
        AD.ADTrailerModule.updateLoad(tm, 16)
        AD.ADTrailerModule.startUnloadingIntoTrigger(tm, nil, nil)
        AD.AutoDrive.passToExternalMod_CP(v)
        AD.AutoDrive:StartCP(v)
        bestPrice = AD.ADBestPrice.getMode(v)
        repair = AD.ADTaskModule.hasToRepair({vehicle = v})
    """)
    check(game.ev("AD.AutoDriveHud.drawn") == 1, "PKG-020 AutoDrive still draws its HUD")
    check(game.ev("task.kind") == "other", "PKG-020 AutoDrive's next task still comes from AutoDrive")
    check(game.ev("lt.superCalls") == 1, "PKG-020 the game's load trigger still runs")
    check(game.ev("tm.superCalls") == 1 and game.ev("tm.started") == 1, "PKG-020 AutoDrive's trailer module still runs")
    check(game.ev("AD.AutoDrive.cpPasses") == 1 and game.ev("AD.AutoDrive.cpStarts") == 1,
          "PKG-020 AutoDrive's hand-over to Courseplay still runs")
    check(game.ev("bestPrice") == game.ev("AD.ADBestPrice.ONE_STOP"), "PKG-020 AutoDrive's best price still answers")
    check(game.ev("repair") == "AutoDrive's own repair", "PKG-020 AutoDrive's repair trip still decides")


@test
def without_autodrive_nothing_runs():
    game = new_game(setup="FS25_AutoDrive = nil", before_map=KEEP_ORIGINALS)
    check(game.logged("ERROR [ADAddOn] FS25_AutoDrive not found, add-on disabled") is not None,
          "PKG-021 the log says AutoDrive is missing")
    check(not game.ev("ADAddOn.isReady"), "PKG-021 the add-on stays off")
    for expr, what in HOOKED:
        check(game.ev(f'orig["{expr}"] == {expr}'), f"PKG-021 the {what} is not hooked")
    game.run("v = newVehicle(); controlledVehicle = v; clearDrawn(); ADAddOn.drawHud(AD.AutoDrive.Hud, v)")
    check(len(game.ev("rects")) == 0 and len(game.ev("overlays")) == 0, "PKG-021 no bar is drawn")


@test
def missing_autodrive_classes_are_named():
    game = new_game(setup="AD.ADGraphManager = nil; AD.AutoDriveMessageEvent = nil", before_map=KEEP_ORIGINALS)
    for name in ("ADGraphManager", "AutoDriveMessageEvent"):
        check(game.logged(f"ERROR [ADAddOn] AutoDrive class '{name}' not found, add-on disabled") is not None,
              f"PKG-022 the log names the missing class {name}")
    check(not game.ev("ADAddOn.isReady"), "PKG-022 the add-on stays off")
    check(game.ev('orig["AD.PickupAndDeliverMode.getNextTask"] == AD.PickupAndDeliverMode.getNextTask'),
          "PKG-022 nothing is hooked")


@test
def optional_parts_are_skipped_with_a_warning():
    game = new_game(setup="AD.AutoDrive.StartCP = nil; FS25_Courseplay = nil; "
                          "AD.ADTrailerModule.lookForPossibleUnloadTrigger = nil; AD.RefuelTask = nil")
    check(game.ev("ADAddOn.isReady") is True, "PKG-023 the rest loads")
    check(game.logged("WARNING [ADAddOn] AutoDrive's StartCP / RestartCP not found") is not None,
          "PKG-023 a warning names StartCP / RestartCP")
    check(game.logged("WARNING [ADAddOn] Courseplay's AIDriveStrategyFindBales.finishJob not found") is not None,
          "PKG-023 a warning names Courseplay's bale job end")
    check(game.logged("WARNING [ADAddOn] AutoDrive's ADTrailerModule.lookForPossibleUnloadTrigger not found")
          is not None, "PKG-023 a warning names the unload trigger search")
    check(game.logged("WARNING [ADAddOn] AutoDrive's RefuelTask not found: Repair/Refill disabled") is not None,
          "PKG-023 a warning names the missing RefuelTask")
    check(not game.ev("ADAddOn.repairRefillReady"), "PKG-023 Refuel/Repair is off")
    game = new_game(setup="AD.ADTrailerModule = nil; AD.UnloadAtDestinationTask = nil; AD.ADBestPrice = nil; "
                          "AD.AutoDrive.passToExternalMod_CP = nil; AD.ADInputManager = nil")
    check(game.ev("ADAddOn.isReady") is True, "PKG-023 without the trailer module, unload task and best price it loads")
    check(game.logged("AutoDrive's ADInputManager not found: Repair/Refill disabled") is not None,
          "PKG-023 a warning names the missing ADInputManager")


@test
def overlays_only_on_screens_and_deleted_with_the_map():
    game = new_game(dedicated=True)
    check(len(game.ev("createdOverlays")) == 0, "PKG-024 a dedicated server creates no overlays")
    check(game.ev("ADAddOn.barOverlay") is None, "PKG-024 a dedicated server has no bar")
    game = new_game()
    created = list(game.ev("createdOverlays").values())
    check(len(created) == 5, "PKG-024 a player's game creates five overlays")
    game.run("ADAddOn:deleteMap()")
    check(all(o.deleted for o in created), "PKG-024 leaving the map deletes all five")
    check(game.ev("ADAddOn.barOverlay") is None and game.ev("ADAddOn.arrowUpOverlay") is None,
          "PKG-024 the overlays are gone")
    check(game.ev("ADAddOn.isReady") is False, "PKG-024 leaving the map switches the add-on off")
