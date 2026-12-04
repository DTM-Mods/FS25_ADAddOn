"""Refuel/Repair (docs/specs/refuel.md, RR)."""
from harness import check, new_game, test

# a tractor (farm 1) at the origin with a 400 l diesel tank, a trailer; the farm's diesel tank 1,000 m away, the
# farm's fuel station 300 m away, a map station 100 m away, a workshop; the player's own targets "Field" / "Yard"
RR = """
    fieldPin = addPin("Field", 10, 10)
    yardPin = addPin("Yard", 20, 20)
    workshopPin = addPin("Workshop", 0, 200)
    repairSite = {marker = workshopPin.id}
    v = newVehicle({name = "Tractor", farm = 1})
    tank = addTank(v, "DIESEL", 200, 400)
    damage = 0
    function v:getDamageAmount() return damage end
    trailer = newTrailer(v, {units = {}})
    setTargets(v, fieldPin, yardPin)
    sm = v.ad.stateModule
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
    function dieselSite(name, kind, farm, x, pinAt)
        local p = kind ~= nil and newPlaceable({name = name, kind = kind, farm = farm, x = x, z = 0}) or nil
        local t = newLoadTrigger({x = x, z = 0, levels = {[FT.DIESEL] = 5000}, fillTypes = {[FT.DIESEL] = true},
            placeable = p, name = name})
        local pin = addPin(name .. " pin", x, pinAt or 5)
        return t, pin
    end
    ownTank, ownPin = dieselSite("Farm tank", "silo", 1, 1000)
    farmStation, farmStationPin = dieselSite("Farm station", "buy", 1, 300)
    mapStation, mapPin = dieselSite("Map station", nil, nil, 100)
"""


def rr(game, extra="", on=True):
    game.run(RR + extra + "\nv:setADAddOnMode(6)" + ("; v:setADAddOn(true)" if on else ""))


def update(game, dt=16, times=1):
    for _ in range(times):
        game.run(f"g_currentMission.time = g_currentMission.time + {dt}; ADAddOn:update({dt})")


def steps(game):
    if game.ev("ADAddOn.rrRuns[v]") is None:
        return None
    return [(s.kind, s.site.name) for s in game.ev("ADAddOn.rrRuns[v].steps").values()]


def message(game, i=1):
    m = game.ev(f"messages[{i}]")
    return None if m is None else (m.text.split(": ", 1)[1], m.type)


@test
def only_the_server_starts_a_run():
    game = new_game()
    rr(game)
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-001 button ON in Refuel/Repair: a run")
    game = new_game()
    rr(game, extra="v:setADAddOn(true)", on=False)
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-001 picking the mode while ON: a run")
    game = new_game(server=False)
    rr(game)
    check(steps(game) is None and game.ev("v:getIsADAddOnOn()") is True, "RR-001 a client starts nothing")


@test
def repair_stop():
    game = new_game()
    rr(game, extra="damage = 0.06; v.units[tank].fillLevel = 400")
    check(steps(game) == [("repair", "Workshop")], "RR-002 condition 94 %: a repair stop at AutoDrive's site")
    game = new_game()
    rr(game, extra="damage = 0.05; v.units[tank].fillLevel = 400")
    check(steps(game) is None and game.logged("repair/refill: condition 95 %, no repair needed") is not None,
          "RR-002 condition 95 %: no repair")
    game = new_game()
    rr(game, extra="trailer.spec_wearable = {damage = 0.1}; v.units[tank].fillLevel = 400")
    check(steps(game) == [("repair", "Workshop")], "RR-002 the worst of the vehicle and what is attached")
    game = new_game()
    rr(game, extra="damage = 0.5; repairSite = nil")
    check(message(game) == ("No repair site found.", "WARN"), "RR-002 no site: warned")
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-002 (the refuel stop still goes)")


@test
def refuel_stop():
    game = new_game()
    rr(game, extra="v.units[tank].fillLevel = 379")  # 94.75 %
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-003 tank under 95 %: a refuel stop")
    game = new_game()
    rr(game, extra="v.units[tank].fillLevel = 380")  # 95 %
    check(steps(game) is None and game.logged("repair/refill: tank 95 % full, no refuel needed") is not None,
          "RR-003 tank 95 %: no refuel")
    game = new_game()
    rr(game, extra="LOAD_TRIGGERS = {}; AD.ADTriggerManager.getLoadTriggers = function() return {} end")
    check(message(game) == ("No refuel site found.", "WARN"), "RR-003 no site: warned")


@test
def unsupported_fuel():
    for fuel in ("ELECTRICCHARGE", "METHANE"):
        game = new_game()
        rr(game, extra=f"v.spec_motorized = nil; v.units = {{}}; addTank(v, '{fuel}', 10, 100); damage = 0.5")
        check(message(game) == ("Fuel type not supported at this time.", "WARN"), f"RR-004 {fuel}: warned")
        check(steps(game) == [("repair", "Workshop")], f"RR-004 {fuel}: no refuel stop")


@test
def nothing_to_do():
    game = new_game()
    rr(game, extra="v.units[tank].fillLevel = 400")
    check(message(game) == ("nothing to repair or refuel (95 % or better).", "INFO"), "RR-005 the message")
    check(game.ev("v:getIsADAddOnOn()") is False and steps(game) is None, "RR-005 the button switches OFF")
    game = new_game()
    rr(game, extra="v.units[tank].fillLevel = 400; damage = 0.5; repairSite = nil")
    check(game.ev("v:getIsADAddOnOn()") is False and game.g.countMessaged("nothing to repair") == 0,
          "RR-005 no stop for another reason: button OFF without that message")


@test
def refuel_first():
    game = new_game()
    rr(game, extra="damage = 0.5")
    check(steps(game) == [("refuel", "Farm tank pin"), ("repair", "Workshop")], "RR-006 refuel first, then repair")


@test
def refuel_site_choice():
    game = new_game()
    rr(game)
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-010 the farm's own diesel first, however far")
    game = new_game()
    rr(game, extra="ownTank.source.levels[FT.DIESEL] = 0")
    check(steps(game) == [("refuel", "Farm station pin")], "RR-010 then the farm's buying station")
    game = new_game()
    rr(game, extra="ownTank.source.levels[FT.DIESEL] = 0; farmStation.source.owningPlaceable.farmId = 2; "
                   "ownTank.fillTypes = {[FT.WHEAT] = true}")
    check(steps(game) == [("refuel", "Map station pin")], "RR-010 then anywhere on the map")
    game = new_game()
    rr(game, extra="ownTank.source.levels[FT.DIESEL] = 0; dieselSite('Near station', 'buy', 1, 50)")
    check(steps(game) == [("refuel", "Near station pin")], "RR-010 of the same kind, the nearest to the vehicle")
    game = new_game()
    rr(game, extra="NODES[ownTank.triggerNode].mask = false")
    check(steps(game) == [("refuel", "Farm station pin")], "RR-010 only loading points for vehicles")
    game = new_game()
    rr(game, extra="ownTank.source.levels[FT.DIESEL] = 0; farmStation.source.levels[FT.DIESEL] = 0; "
                   "farmStation.fillTypes = {}; dieselSite('Other farm tank', 'production', 2, 20)")
    check(steps(game) == [("refuel", "Other farm tank pin")],
          "RR-010 another farm's production counts as the map's: the nearest of those")
    game = new_game()
    rr(game, extra="dieselSite('Other farm tank', 'production', 2, 20)")
    check(steps(game) == [("refuel", "Farm tank pin")], "RR-010 the farm's own diesel before another farm's")
    game = new_game()
    rr(game, extra="LOAD_TRIGGERS = {}; dieselSite('Map near', nil, nil, 30); dieselSite('Station near', 'buy', 1, 40); "
                   "dieselSite('Own far', 'silo', 1, 900)")
    check(steps(game) == [("refuel", "Own far pin")],
          "RR-010 the farm's own diesel wins over nearer sites of a later kind found before it")


@test
def refuel_pin_distance():
    game = new_game()
    rr(game, extra="LOAD_TRIGGERS = {}; AD.ADTriggerManager.getLoadTriggers = function() return LOAD_TRIGGERS end; "
                   "dieselSite('Close', 'silo', 1, 500, 14.9)")
    check(steps(game) == [("refuel", "Close pin")], "RR-011 a pin within 15 m")
    game = new_game()
    rr(game, extra="LOAD_TRIGGERS = {}; AD.ADTriggerManager.getLoadTriggers = function() return LOAD_TRIGGERS end; "
                   "dieselSite('Far', 'silo', 1, 500, 15)")
    check(steps(game) is None and message(game) == ("No refuel site found.", "WARN"), "RR-011 not 15 m or more")
    game = new_game()
    rr(game, extra="AD.AutoDrive.MAX_REFUEL_TRIGGER_DISTANCE = 20; LOAD_TRIGGERS = {}; "
                   "AD.ADTriggerManager.getLoadTriggers = function() return LOAD_TRIGGERS end; "
                   "dieselSite('Far', 'silo', 1, 500, 15)")
    check(steps(game) == [("refuel", "Far pin")], "RR-011 AutoDrive's own refuel distance when it sets one")


@test
def the_run_starts():
    game = new_game()
    rr(game, extra="damage = 0.5; sm.active = true")
    check(game.ev("v.stops") == 1 and game.ev("v.ad.isStoppingWithError") is False,
          "RR-020 a vehicle AutoDrive is driving is stopped first")
    check(len(game.ev("AD.ADInputManager.starts")) == 0, "RR-020 the stop starts on the next update")
    update(game)
    check(game.ev("sm.first == ownPin") and game.ev("sm.mode") == game.ev("AD.AutoDrive.MODE_DRIVETO"),
          "RR-020 Drive To with the site as the 1st target")
    check(game.ev("v.ad.onRouteToRefuel") is True and game.ev("v.ad.onRouteToRepair") is False,
          "RR-020 the refuel flag set")
    check(game.ev("AD.ADInputManager.starts[1].vehicle == v"), "RR-020 AutoDrive started")


@test
def autodrive_only_does_the_current_stop():
    game = new_game()
    rr(game, extra="damage = 0.5")
    update(game)
    check(game.ev("AD.ADTaskModule.hasToRefuel({vehicle = v})") is True
          and game.ev("AD.ADTaskModule.hasToRepair({vehicle = v})") is False, "RR-021 refuel stop: refuel, no repair")
    check(game.ev("AD.ADTriggerManager.getClosestRefuelDestination(v, false) == ownPin.markerIndex")
          and game.ev("AD.ADTriggerManager.getClosestRefuelTrigger(v, false) == ownTank"),
          "RR-021 at the site the add-on picked")
    check(list(game.ev("AD.AutoDrive.getRequiredRefuels(v, false)").values()) == [game.ev("FT.DIESEL")],
          "RR-021 diesel only")
    game.run("v.units[tank].fillLevel = 380")
    check(len(game.ev("AD.AutoDrive.getRequiredRefuels(v, false)")) == 0, "RR-021 not at 95 % or more")
    check(game.ev("AD.AutoDrive.getClosestRepairTrigger(AD.AutoDrive, v) == repairSite"),
          "RR-021 no repair site of the run's at a refuel stop: AutoDrive's own")
    game.run("v.ad.onRouteToRefuel = false")
    check(game.ev("AD.ADTaskModule.hasToRefuel({vehicle = v})") is False, "RR-021 only while on the way to it")
    game.run("AD.RefuelTask.finished({vehicle = v})")
    update(game)
    check(game.ev("AD.ADTaskModule.hasToRepair({vehicle = v})") is True
          and game.ev("AD.ADTaskModule.hasToRefuel({vehicle = v})") is False, "RR-021 repair stop: repair, no refuel")
    r = game.ev("AD.AutoDrive.getClosestRepairTrigger(AD.AutoDrive, v)")
    check(r.marker == game.ev("workshopPin.id") and game.ev("AD.AutoDrive.getClosestRepairTrigger(AD.AutoDrive, v) ~= repairSite"),
          "RR-021 the run's repair site")
    check(len(game.ev("AD.AutoDrive.getRequiredRefuels(v, false)")) == 0, "RR-021 no refuel at a repair stop")
    game = new_game()
    game.run(RR + "w = newVehicle()")
    check(game.ev("AD.ADTaskModule.hasToRepair({vehicle = w})") == "AutoDrive's own repair"
          and game.ev("AD.ADTaskModule.hasToRefuel({vehicle = w})") == "AutoDrive's own refuel"
          and game.ev("AD.ADTriggerManager.getClosestRefuelDestination(w, false)") == "AutoDrive's own destination"
          and game.ev("AD.ADTriggerManager.getClosestRefuelTrigger(w, false)") == "AutoDrive's own trigger"
          and game.ev("AD.AutoDrive.getRequiredRefuels(w, false)[1]") == "AutoDrive's own",
          "RR-021 without a run AutoDrive decides as usual")


@test
def stop_done_next_stop():
    game = new_game()
    rr(game, extra="damage = 0.5; sm.park = addPin('Shed', 1, 1).markerIndex")
    update(game)
    game.run("rt = {vehicle = v, refuelTrigger = {}, wasRefuelling = true}; AD.RefuelTask.finished(rt)")
    check(game.ev("v.stops") == 1 and game.ev("rt.superCalls") is None and game.ev("v.ad.onRouteToRefuel") is False,
          "RR-022 a refuel stop done: AutoDrive stops (its own finish doesn't run)")
    check(game.logged("repair/refill: refueled, tank 50 %") is not None, "RR-022 log")
    update(game)
    check(game.ev("sm.first == workshopPin") and game.ev("v.ad.onRouteToRepair") is True
          and len(game.ev("AD.ADInputManager.starts")) == 2, "RR-022 the next stop starts on the next update")
    game.run("AD.RepairTask.finished({vehicle = v})")
    check(game.ev("v.stops") == 2, "RR-022 a repair stop done: AutoDrive stops")
    update(game)
    check(game.ev("sm.first == fieldPin") and game.ev("sm.mode") == game.ev("AD.AutoDrive.MODE_PICKUPANDDELIVER"),
          "RR-023 after the last stop the player's mode and 1st target are back")
    check(message(game) == ("refuel/repair done.", "INFO") and game.ev("v:getIsADAddOnOn()") is False,
          "RR-023 'refuel/repair done.', button OFF")
    check(game.ev("AD.ADInputManager.parks[1].vehicle == v"), "RR-023 it parks at the parking position")
    check(game.ev("ADAddOn.rrRuns[v]") is None, "RR-023 the run is over")
    game = new_game()
    game.run(RR + "rt = {vehicle = v}; AD.RefuelTask.finished(rt); pt = {vehicle = v}; AD.RepairTask.finished(pt)")
    check(game.ev("rt.superCalls") == 1 and game.ev("pt.superCalls") == 1, "RR-022 without a run AutoDrive finishes")


@test
def autodrive_did_not_get_there():
    game = new_game()
    rr(game, extra="sm.park = addPin('Shed', 1, 1).markerIndex")
    update(game)
    game.run("sm.active = false")
    update(game, dt=3000)
    check(game.ev("ADAddOn.rrRuns[v]") is not None, "RR-024 not within 3 seconds of the stop's start")
    game.run("sm.active = true")
    update(game, dt=5000)
    check(game.ev("ADAddOn.rrRuns[v]") is not None, "RR-024 not while AutoDrive is driving")
    game.run("sm.active = false")
    update(game, dt=1)
    check(message(game) == ("refuel/repair stopped: AutoDrive did not get to the refuel site.", "WARN"),
          "RR-024 after 3 seconds: the warning")
    check(game.ev("sm.first == fieldPin") and game.ev("sm.mode") == 3 and game.ev("v:getIsADAddOnOn()") is False,
          "RR-024 the player's mode and target back, button OFF")
    check(len(game.ev("AD.ADInputManager.parks")) == 0, "RR-024 without parking")


@test
def switched_off_during_a_run():
    for change in ("v:setADAddOn(false)", "v:setADAddOnMode(2)"):
        game = new_game()
        rr(game, extra="sm.park = addPin('Shed', 1, 1).markerIndex")
        update(game)
        game.run(change)
        check(game.ev("ADAddOn.rrRuns[v]") is None and game.ev("sm.first == fieldPin") and game.ev("sm.mode") == 3,
              f"RR-029 {change}: the run ends, the player's mode and target back")
        check(game.ev("v.stops") == 1 and game.ev("v.ad.isStoppingWithError") is True,
              f"RR-029 {change}: AutoDrive, driving, is stopped")
        check(len(game.ev("messages")) == 0 and len(game.ev("AD.ADInputManager.parks")) == 0,
              f"RR-029 {change}: no message, no parking")
        if change == "v:setADAddOn(false)":
            check(game.ev("v:getIsADAddOnOn()") is False, f"RR-029 {change}: switched OFF, the button stays OFF")
        else:
            check(game.ev("v:getIsADAddOnOn()") is True and game.ev("v:getADAddOnMode()") == 2,
                  f"RR-029 {change}: another mode picked, the button stays ON in the new mode")
    game = new_game()
    rr(game)
    update(game)
    game.run("sm.active = false; v:setADAddOn(false)")
    check(game.ev("v.stops") == 0 and game.ev("ADAddOn.rrRuns[v]") is None, "RR-029 not stopped when it wasn't driving")


@test
def vehicle_gone():
    game = new_game()
    rr(game)
    game.run("v.isDeleted = true")
    update(game)
    check(game.ev("ADAddOn.rrRuns[v]") is None and len(game.ev("AD.ADInputManager.starts")) == 0,
          "RR-026 a vehicle that is gone before its first stop ends its run")
    game = new_game()
    rr(game)
    update(game)
    game.run("v.isDeleted = true")
    update(game)
    check(game.ev("ADAddOn.rrRuns[v]") is None, "RR-026 and during a stop")


@test
def pickup_trips_not_planned():
    game = new_game()
    rr(game)
    game.run("v.ad.stateModule.canRestart = true; task = nextTask(v, 'load')")
    check(game.ev("v:getIsADAddOnOn()") is True and game.ev("task.kind") == "load" and game.ev("spec.job") is None,
          "RR-027 button ON in Refuel/Repair: the pickup trip is normal AutoDrive")
    check(game.g.countMessaged("AutoDrive's helper button") == 0 and game.logged("not planned") is None,
          "RR-027 no planning at all (not even the helper check)")


@test
def autodrive_without_repair_trips():
    game = new_game(setup="AD.RepairTask = nil")
    rr(game)
    check(message(game) == ("Refuel/Repair is not available with this AutoDrive version.", "WARN"),
          "RR-028 warned")
    check(game.ev("v:getIsADAddOnOn()") is False and steps(game) is None, "RR-028 the button switches back OFF")
