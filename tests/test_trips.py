"""Planned trips (docs/specs/trips.md, TRIP): what the planned modes share."""
from harness import check, new_game, test
from scenes import load, topoff


def plan(game, kind="load"):
    game.run(f'task, mode = nextTask(v, "{kind}")')


@test
def planned_only_on_the_server_with_the_button_on():
    game = new_game()
    topoff(game)
    plan(game)
    check(game.ev("spec.job ~= nil and spec.job.loadTarget") == 8000, "TRIP-001 a pickup trip is planned (8,000 l)")
    game = new_game()
    topoff(game, on=False)
    plan(game)
    check(game.ev("spec.job") is None and game.ev("task.destinationID") == "AutoDrive's",
          "TRIP-001 button OFF: AutoDrive's task unchanged")
    game = new_game(server=False)
    topoff(game)
    plan(game)
    check(game.ev("spec.job") is None, "TRIP-001 a client plans nothing")
    game = new_game()
    topoff(game)
    plan(game, "other")
    check(game.ev("spec.job") is None and game.ev("task.kind") == "other", "TRIP-001 another task is left alone")


@test
def no_targets_no_plan():
    game = new_game()
    topoff(game)
    game.run("v.ad.stateModule.first = nil")
    plan(game)
    check(game.ev("spec.job") is None and game.ev("task.kind") == "load", "TRIP-002 no 1st target: normal AutoDrive")
    check(game.logged("Truck: not planned: 1st target false, 2nd target true") is not None, "TRIP-002 the log says why")


@test
def helper_on_means_not_limited():
    for setting in ("v.ad.stateModule.canRestart = true", "v.cpActive = true"):
        game = new_game()
        topoff(game)
        game.run(setting)
        plan(game)
        plan(game)
        check(game.ev("spec.job") is None, f"TRIP-003 {setting}: nothing planned")
        text = ("AutoDrive's helper button (Courseplay / AI) is on for this vehicle, so the load is not limited. "
                "Switch it off for Fill Robot / Milk Transport.")
        check(game.g.countMessaged(text) == 1, f"TRIP-003 {setting}: the warning comes once a run")
        check(game.logged("not planned: AutoDrive helper restart on") is not None, "TRIP-003 the log says why")
    game = new_game()
    topoff(game, mode=2)
    game.run("v.ad.stateModule.canRestart = true")
    plan(game)
    check(game.g.countMessaged("AutoDrive's helper button") == 1, "TRIP-003 Milk Transport too")


@test
def a_new_run_starts_clean():
    game = new_game()
    topoff(game)
    game.run("v.ad.stateModule.fillType = 0")
    plan(game)
    plan(game)
    check(game.g.countMessaged("select the fill type") == 1, "TRIP-004 (the warning once in a run)")
    game.run("AD.PickupAndDeliverMode.start(mode)")
    plan(game)
    check(game.g.countMessaged("select the fill type") == 2, "TRIP-004 Pickup and Deliver's start starts a new run")
    for change in ("v:setADAddOn(false); v:setADAddOn(true)", "v:setADAddOnMode(2); v:setADAddOnMode(4)"):
        game.run("v.ad.stateModule.fillType = FT.WHEAT")
        plan(game)
        check(game.ev("spec.job") is not None, "TRIP-004 (a planned trip)")
        game.run(change)
        check(game.ev("spec.job") is None and game.ev("spec.deliver") is None and game.ev("spec.warned") is None,
              f"TRIP-004 {change}: a new run, nothing planned, no warning shown")


@test
def only_a_pickup_carries_a_load_amount():
    game = new_game()
    topoff(game)
    plan(game)
    check(game.ev("spec.job") is not None, "TRIP-005 (planned)")
    plan(game, "other")
    check(game.ev("spec.job") is None, "TRIP-005 another task clears the load amount")


@test
def counting_load_and_room():
    game = new_game()
    game.run("""
        v = newVehicle({units = {
            {fillType = FT.WHEAT, fillLevel = 300, capacity = 1000},
            {fillType = FT.BARLEY, fillLevel = 0.4, capacity = 2000},
            {fillType = 0, fillLevel = 5, capacity = 300},
            {fillType = FT.BARLEY, fillLevel = 10, capacity = 4000},
            {fillType = 0, fillLevel = 0, capacity = 500, supports = {}}}})
        trailer = newTrailer(v, {units = {{fillType = FT.WHEAT, fillLevel = 700, capacity = 5000}}})
        addTank(v, "WHEAT", 90, 400)
    """)
    check(game.ev("ADAddOn.getLoaded(v, FT.WHEAT)") == 1000,
          "TRIP-010 the load counts the vehicle and its trailer, not its own tank")
    check(game.ev("ADAddOn.getCapacity(v, FT.WHEAT)") == 1000 + 2000 + 300 + 5000,
          "TRIP-011 room: units with the type, empty (under 0.5 l) or unknown; not other types, not the tank")
    game.run("v.units[2].fillLevel = 0.5")
    check(game.ev("ADAddOn.getCapacity(v, FT.WHEAT)") == 1000 + 300 + 5000, "TRIP-011 0.5 l of another type is not empty")
    loaded_types = sorted(game.ev("ADAddOn.getAllLoadedTypes(v)").values())
    check(loaded_types == sorted([game.ev("FT.WHEAT"), game.ev("FT.BARLEY")]),
          f"TRIP-010 the types on board leave out the tank and unknown: {loaded_types}")


@test
def source_levels():
    game = new_game()
    game.run("""
        t = newLoadTrigger({x = 0, z = 0, levels = {[FT.WHEAT] = 1200, [FT.BARLEY] = -1}})
    """)
    check(game.ev("ADAddOn.getSourceLevel(t, FT.WHEAT, 3)") == 1200 and game.ev("t.source.askedFarm") == 3,
          "TRIP-012 the level the storage holds for the farm")
    check(game.ev("ADAddOn.getSourceLevel(t, FT.BARLEY, 3) == math.huge"), "TRIP-012 a level under 0 never runs out")
    check(game.ev("ADAddOn.getSourceLevel(nil, FT.WHEAT, 3)") == 0, "TRIP-012 no source: nothing")


@test
def smallest_trip_and_target_size():
    game = new_game()
    cases = [("10000, 100000", 5000), ("10000, 1000000", 10000), ("10000, nil", 150), ("10000, math.huge", 150),
             ("10, nil", 1), ("10, 10", 1), ("10000, 0", 150)]
    for args, expected in cases:
        got = game.ev(f"ADAddOn.getMinTrip({args})")
        check(abs(got - expected) < 1e-9, f"TRIP-013 getMinTrip({args}) = {expected}, got {got}")
    game.run("""
        function storage(cap, types) return {getCapacity = function(self, ft) return cap end, fillTypes = types} end
        a = newUnloadPoint({x = 0, z = 0, target = {targetStorages = {storage(1000), storage(500, {[FT.BARLEY] = true}),
            storage(300, {[FT.WHEAT] = true})}}})
        b = newUnloadPoint({x = 0, z = 0, target = {storages = {storage(700)}}})
        c = newUnloadPoint({x = 0, z = 0, target = {}})
        barn, robot = newRobotBarn({x = 0, z = 0, bins = {{fillTypes = {FT.SILAGE}, capacity = 6000, fillLevel = 1000,
            points = {{0, 0}}}}})
        ADAddOn.findRobotTrigger(0, 0, 50, 0, 0, FT.SILAGE)
        binTrigger = binPoint(robot.unloadingSpots[1])
    """)
    check(game.ev("ADAddOn.getTargetCapacity(a, FT.WHEAT)") == 1300,
          "TRIP-014 the storages behind the point that take the type")
    check(game.ev("ADAddOn.getTargetCapacity(b, FT.WHEAT)") == 700, "TRIP-014 its storages")
    check(game.ev("ADAddOn.getTargetCapacity(c, FT.WHEAT)") is None, "TRIP-014 a selling point has no size")
    check(game.ev("ADAddOn.getTargetCapacity(nil, FT.WHEAT)") is None, "TRIP-014 nothing has no size")
    check(game.ev("ADAddOn.getTargetCapacity(binTrigger, FT.SILAGE)") == 6000, "TRIP-014 a robot bin's capacity")


@test
def finding_the_source():
    game = new_game()
    game.run("""
        pin = addPin("Load", 0, 0)
        v = newVehicle({trainLength = 20})
        far = newLoadTrigger({x = 49, z = 0, levels = {[FT.WHEAT] = 10}})
        near = newLoadTrigger({x = 0, z = 8, levels = {[FT.WHEAT] = 10}})
        nearest = newLoadTrigger({x = 5, z = 0, levels = {[FT.WHEAT] = 10}, fillTypes = {[FT.WHEAT] = true}})
        closer = newLoadTrigger({x = 1, z = 0, levels = {[FT.WHEAT] = 10}, fillTypes = {[FT.BARLEY] = true}})
        empty = newLoadTrigger({x = 2, z = 0, levels = {[FT.BARLEY] = 10}})
    """)
    check(game.ev("ADAddOn.findSource(v, pin.id, FT.WHEAT, 1) == nearest"),
          "TRIP-020 the nearest loading point whose storage has the type")
    game.run("nearest.fillTypes = nil")
    check(game.ev("ADAddOn.findSource(v, pin.id, FT.WHEAT, 1) == nearest"), "TRIP-020 no list: every type")
    game.run("NODES[nearest.triggerNode].gone = true; NODES[near.triggerNode].gone = true")
    check(game.ev("ADAddOn.findSource(v, pin.id, FT.WHEAT, 1) == far"),
          "TRIP-020 within the train's length (20 m) plus 30 m")
    game.run("v.trainLength = 18")
    check(game.ev("ADAddOn.findSource(v, pin.id, FT.WHEAT, 1)") is None, "TRIP-020 not beyond it")


@test
def finding_the_destination():
    game = new_game()
    game.run("""
        back = addWayPoint(100, -30)
        pin = addPin("Tip", 100, 0, nil, back.id)
        v = newVehicle({x = 100, z = 0})
        trailer = newTrailer(v, {back = 12, units = {{fillType = FT.WHEAT, fillLevel = 10, capacity = 100}}})
        atPin = newUnloadPoint({x = 100, z = 2, takes = {[FT.WHEAT] = true}, name = "At the pin"})
        underTrailer = newUnloadPoint({x = 101, z = -11, takes = {[FT.WHEAT] = true}, name = "Under the trailer"})
        wrong = newUnloadPoint({x = 100, z = -12, takes = {[FT.BARLEY] = true}, name = "Barley only"})
        off = newUnloadPoint({x = 100, z = -12, takes = {[FT.WHEAT] = true}, enabled = false})
        px, pz = ADAddOn.getDischargePoint(v, pin.id, FT.WHEAT)
    """)
    check(game.ev("px") == 100 and abs(game.ev("pz") + 12) < 1e-9,
          "TRIP-021 the trailer's tipping point: the route followed back 12 m")
    check(game.ev("ADAddOn.findDestination(v, pin.id, FT.WHEAT) == underTrailer"),
          "TRIP-021 the unload point nearest the trailer's tipping point that takes the type")
    game.run("v.trainLength = 1; NODES[underTrailer.exactFillRootNode].z = -32")
    check(game.ev("ADAddOn.findDestination(v, pin.id, FT.WHEAT) == atPin"),
          "TRIP-021 only within the train's length plus 30 m")


@test
def learned_destination():
    game = new_game()
    topoff(game, mode=2)
    game.run("""
        other = newUnloadPoint({x = 205, z = 0, takes = {[FT.WHEAT] = true}, name = "Other tip"})
        trailer = newTrailer(v, {units = {{fillType = FT.WHEAT, fillLevel = 10, capacity = 100}}, over = other})
        spec.deliver = {fillType = FT.WHEAT, destination = tip}
        AD.ADTrailerModule.startUnloadingIntoTrigger(v.ad.trailerModule, trailer, nil)
    """)
    check(game.ev("ADAddOn.findDestination(v, tipPin.id, FT.WHEAT) == other"),
          "TRIP-022 the point AutoDrive really tipped into is used from now on")
    check(game.ev("spec.deliver.destination == other"), "TRIP-022 also for this delivery")
    check(game.logged("Truck: tipping into 'Other tip' (planned with 'Tip storage', using this one from now on)")
          is not None, "TRIP-022 the log says it differs from the planned one")
    game = new_game()
    topoff(game, mode=1)
    game.run("""
        other = newUnloadPoint({x = 205, z = 0, takes = {[FT.WHEAT] = true}, name = "Other tip"})
        trailer = newTrailer(v, {units = {{fillType = FT.WHEAT, fillLevel = 10, capacity = 100}}, over = other})
        spec.deliver = {fillType = FT.WHEAT, destination = tip, strict = true}
        AD.ADTrailerModule.startUnloadingIntoTrigger(v.ad.trailerModule, trailer, nil)
    """)
    check(game.ev("spec.learned") is None and game.ev("spec.deliver.destination == tip"),
          "TRIP-022 a feeding robot run doesn't learn")
    for setup, what in (("v:setADAddOn(false)", "button OFF"), ("g_server = nil", "a client")):
        game = new_game()
        topoff(game, mode=2)
        game.run(setup + """
            other = newUnloadPoint({x = 205, z = 0, takes = {[FT.WHEAT] = true}, name = "Other tip"})
            trailer = newTrailer(v, {units = {{fillType = FT.WHEAT, fillLevel = 10, capacity = 100}}, over = other})
            AD.ADTrailerModule.startUnloadingIntoTrigger(v.ad.trailerModule, trailer, nil)
        """)
        check(game.ev("spec.learned") is None, f"TRIP-022 {what}: nothing learned")


@test
def surroundings_in_the_log():
    game = new_game()
    topoff(game)
    game.run("""
        g_currentMission.nodeToObject[tip.exactFillRootNode] = nil
        newLoadTrigger({x = -140, z = 0, levels = {}, name = "Near loader"})
        newLoadTrigger({x = -160, z = 0, levels = {}, name = "Far loader"})
        newUnloadPoint({x = 200, z = 70, takes = {}, name = "Near point"})
        newUnloadPoint({x = 200, z = 90, takes = {}, name = "Far point"})
        newRobotBarn({name = "Near barn", x = 200, z = 250, bins = {}})
        newRobotBarn({name = "Far barn", x = 200, z = 350, bins = {}})
    """)
    plan(game)
    check(game.logged("Truck: search radius 40 m (train length + 30)") is not None, "TRIP-023 the search radius")
    check(game.logged("near 1st target: loading point 'Near loader' at 140 m") is not None,
          "TRIP-023 loading points within 150 m of the 1st target")
    check(game.logged("'Far loader'") is None, "TRIP-023 not beyond 150 m")
    check(game.logged("near 2nd target: unload point 'Near point' at 70 m") is not None,
          "TRIP-023 unload points within 80 m of the 2nd target")
    check(game.logged("'Far point'") is None, "TRIP-023 not beyond 80 m")
    check(game.logged("near 2nd target: robot barn 'Near barn' at 250 m") is not None,
          "TRIP-023 robot barns within 300 m of the 2nd target")
    check(game.logged("'Far barn'") is None, "TRIP-023 not beyond 300 m")


@test
def loading_only_the_planned_type():
    game = new_game()
    topoff(game)
    game.run("v.ad.stateModule.selectedFillTypes = {FT.BARLEY, FT.WHEAT}; v.ad.stateModule.fillType = FT.WHEAT")
    plan(game)
    selected = list(game.ev("v.ad.stateModule.selectedFillTypes").values())
    check(selected == [game.ev("FT.WHEAT")] and game.ev("v.ad.stateModule.dirty") == 1,
          "TRIP-030 the selected fill types become the planned one only")
    game.run("ADAddOn.useOnlyFillType(v.ad.stateModule, FT.BARLEY)")
    check(game.ev("v.ad.stateModule.fillType") == game.ev("FT.BARLEY"), "TRIP-030 AutoDrive's fill type is set to it")


LOAD_TRIGGER = """
    lt = {isServer = true, isLoading = true, currentFillableObject = v, selectedFillType = FT.WHEAT,
        fillLitersPerMS = 1, useTimeScale = true, fillUnitIndex = 1, added = {}, source = {}, raised = 0}
    function lt:setIsLoading(b) self.isLoading = b end
    function lt:raiseActive() self.raised = self.raised + 1 end
    function lt.source:addFillLevelToFillableObject(obj, unit, ft, liters, info, toolType)
        lt.added[#lt.added + 1] = liters
    end
    function v:getLoadTriggerMaxFillSpeed() return 0.5 end
    g_currentMission.timeScale = 2
"""


@test
def loading_point_stops_at_the_planned_amount():
    game = new_game()
    topoff(game)
    plan(game)
    game.run(LOAD_TRIGGER)
    load(game, 7000)
    game.run("LoadTrigger.update(lt, 16)")
    check(game.ev("lt.superCalls") == 1 and game.ev("lt.isLoading") is True, "TRIP-031 far from it: the game loads")
    load(game, 7984.5)  # 15.5 l to go; one frame is 0.5 l/ms x 16 ms x time scale 2 = 16 l
    game.run("LoadTrigger.update(lt, 16)")
    check(list(game.ev("lt.added").values()) == [15.5] and game.ev("lt.isLoading") is False
          and game.ev("lt.raised") == 1, "TRIP-031 one frame would reach it: exactly what is missing, then stop")
    check(game.ev("lt.superCalls") == 1, "TRIP-031 the game doesn't load that frame")
    game.run("lt.isLoading = true; lt.added = {}")
    load(game, 7983.5)  # 16.5 l to go, more than one frame
    game.run("LoadTrigger.update(lt, 16)")
    check(game.ev("lt.superCalls") == 2 and len(game.ev("lt.added")) == 0,
          "TRIP-031 the frame is the fill speed limited by the vehicle's, times the time and the time scale")
    load(game, 7999.5)
    game.run("LoadTrigger.update(lt, 16)")
    check(game.ev("lt.isLoading") is False and len(game.ev("lt.added")) == 0, "TRIP-031 under 1 l to go: it stops")
    game.run("lt.isLoading = true; lt.selectedFillType = FT.BARLEY; LoadTrigger.update(lt, 16)")
    check(game.ev("lt.superCalls") == 3 and game.ev("lt.isLoading") is True, "TRIP-031 other fill types load as usual")
    game.run("lt.selectedFillType = FT.WHEAT; lt.isServer = false; LoadTrigger.update(lt, 16)")
    check(game.ev("lt.superCalls") == 4 and game.ev("lt.isLoading") is True, "TRIP-031 only on the server")


@test
def leaving_the_pickup():
    game = new_game()
    topoff(game)
    plan(game)
    game.run("lt = newTask('load', v)")
    load(game, 7998)
    game.run("lt:update(16)")
    check(game.ev("lt.superCalls") == 1 and game.ev("lt.finishedCalls") is None,
          "TRIP-032 not at the pickup yet: AutoDrive's update")
    game.run("atPickup(v, lt)")
    check(game.ev("lt.finishedCalls") is None, "TRIP-032 2 l short of the plan: it waits")
    load(game, 7999)
    game.run("source.isLoading = true; atPickup(v, lt)")
    check(game.ev("lt.finishedCalls") is None, "TRIP-032 not while the loading point is still loading")
    game.run("source.isLoading = false; atPickup(v, lt)")
    check(game.ev("lt.finishedCalls") == 1 and game.ev("v.ad.trailerModule.stopped") == 1,
          "TRIP-032 the planned amount less 1 l on board: loading stops and it leaves")
    check(game.logged("Truck: leaving the pickup with 7999 l WHEAT (planned 8000)") is not None, "TRIP-032 log")
    load(game, 100)
    game.run("source.source.levels[FT.WHEAT] = 0.9; atPickup(v, lt)")
    check(game.ev("lt.finishedCalls") == 2, "TRIP-032 the source has under 1 l: it leaves")
    game.run("spec.job.fromBuyingStation = true; atPickup(v, lt)")
    check(game.ev("lt.finishedCalls") == 2, "TRIP-032 a buying station never runs out")


@test
def autodrive_does_not_load_again():
    game = new_game()
    topoff(game)
    plan(game)
    game.run("""
        tm = v.ad.trailerModule
        tm.isLoading = true
        tm.trigger = {isLoading = true, setIsLoading = function(self, b) self.isLoading = b end}
        trig = tm.trigger
    """)
    load(game, 5000)
    game.run("AD.ADTrailerModule.updateLoad(tm, 16)")
    check(game.ev("tm.superCalls") == 1 and game.ev("tm.isLoading") is True, "TRIP-033 short of it: AutoDrive loads")
    load(game, 7999)
    game.run("AD.ADTrailerModule.updateLoad(tm, 16)")
    check(game.ev("tm.superCalls") == 1 and game.ev("tm.isLoading") is False and game.ev("tm.trigger") is None
          and game.ev("trig.isLoading") is False, "TRIP-033 the planned amount on board: AutoDrive's loading is off")


@test
def no_delivery_trip_for_a_tiny_load():
    game = new_game()
    topoff(game)
    plan(game)
    load(game, 149)  # 1.5 % of 10,000 l is 150 l
    plan(game, "unload")
    check(game.ev("task.kind") == "stop", "TRIP-040 under the smallest trip: the run stops")
    check(game.messaged("only 149 l of Wheat on board, not worth the trip (minimum 150 l). Stopped.") is not None,
          "TRIP-040 the message")
    game = new_game()
    topoff(game)
    plan(game)
    load(game, 150)
    plan(game, "unload")
    check(game.ev("task.kind") == "unload", "TRIP-040 150 l goes")
    game = new_game()
    topoff(game)
    plan(game)
    game.run("spec.deliver.minTrip = 40; spec.deliver.sourceMin = 60")
    load(game, 45)
    plan(game, "unload")
    check(game.ev("task.kind") == "unload", "TRIP-040 never more than the planned minimum")
    game = new_game()
    topoff(game)
    plan(game)
    game.run("spec.deliver.sourceMin = 30")
    load(game, 35)
    plan(game, "unload")
    check(game.ev("task.kind") == "unload", "TRIP-040 never more than the source floor")
    game = new_game()
    topoff(game, mode=5)
    game.run("spec.deliver = {fillType = FT.WHEAT, destination = tip}")
    load(game, 10)
    plan(game, "unload")
    check(game.ev("task.kind") == "unload", "ROBOT-043 Fill Robot has no minimum load check before delivery")


UNLOAD = """
    ut = newTask("unload", v)
    v.ad.drivePathModule.reached = true
    spec.deliver = {fillType = FT.WHEAT, destination = tip}
"""


@test
def stops_when_the_destination_is_full():
    game = new_game()
    topoff(game, mode=2)
    game.run(UNLOAD + "tip.free = 0")
    load(game, 500)
    game.run("ut:update(4999)")
    check(game.ev("v.stops") == 0 and game.ev("ut.superCalls") == 1, "TRIP-041 under 5 seconds it waits")
    game.run("ut:update(1)")
    check(game.ev("v.stops") == 1 and game.ev("v:getIsADAddOnOn()") is False, "TRIP-041 after 5 s: stop, button OFF")
    check(game.messaged("Tip is full, 500 l of Wheat still on board. Stopped.") is not None, "TRIP-041 the message")
    game = new_game()
    topoff(game, mode=2)
    game.run(UNLOAD + "tip.free = 0")
    load(game, 500)
    game.run("ut:update(4000); tip.free = 1; ut:update(100); tip.free = 0.5; ut:update(4000)")
    check(game.ev("v.stops") == 0, "TRIP-041 room again resets the wait")
    game.run("v.ad.drivePathModule.reached = false; ut:update(4000); v.ad.drivePathModule.reached = true; ut:update(4000)")
    check(game.ev("v.stops") == 0, "TRIP-041 only while standing at the destination")


@test
def end_of_a_run():
    # job done, a parking position set: drive there
    game = new_game()
    topoff(game)
    game.run("park = addPin('Shed', 50, 50); v.ad.stateModule.park = park.markerIndex; tip.free = 100")
    plan(game)
    check(game.ev("task.kind") == "driveTo" and game.ev("task.destinationID == park.id"),
          "TRIP-050 job done with a parking position: AutoDrive drives there")
    check(game.ev("mode.state") == 7 and game.ev("v.ad.onRouteToPark") is True, "TRIP-050 in its park state")
    check(game.ev("v:getIsADAddOnOn()") is False and game.ev("v.ad.stateModule.loopsDone") == 0,
          "TRIP-050 button OFF, loops done 0")
    # job done, no parking position: stop
    game = new_game()
    topoff(game)
    game.run("tip.free = 100")
    plan(game)
    check(game.ev("task.kind") == "stop" and game.ev("task.propagate") == "dontPropagate" and game.ev("mode.state") == 8,
          "TRIP-050 no parking position: AutoDrive stops where it is")
    # stopped with a problem: stop even with a parking position
    game = new_game()
    topoff(game)
    game.run("park = addPin('Shed', 50, 50); v.ad.stateModule.park = park.markerIndex; source.source.levels[FT.WHEAT] = 10")
    plan(game)
    check(game.ev("task.kind") == "stop" and game.ev("v:getIsADAddOnOn()") is False,
          "TRIP-050 a run stopped with a problem stops where it is")
    game.run("MARKERS[0] = {id = park.id, name = 'Zero'}")
    for value, has in (("nil", False), ("0", False), ("99", False), ("park.markerIndex", True)):
        game.run(f"v.ad.stateModule.park = {value}")
        check((game.ev("ADAddOn.getParkMarker(v)") is not None) == has, f"TRIP-051 park destination {value}")


@test
def messages_and_log():
    game = new_game()
    topoff(game)
    game.run("v.ad.stateModule.name = '100% Truck'; tip.free = 100")
    plan(game)
    m = game.ev("messages[1]")
    check(m.raw == "ADAddOn - %s: %s is full of %s. Done." and m.text == "ADAddOn - 100% Truck: Tip is full of Wheat. Done.",
          "TRIP-060 'ADAddOn - <vehicle>: <text>', names as arguments (a % in a name is fine)")
    check(m.duration == 10000 and m.type == "INFO", "TRIP-060 for 10 seconds, as an info")
    check(game.logged("[ADAddOn] 100% Truck: message: Tip is full of Wheat. Done.") is not None,
          "TRIP-060 the message is in the log too")
    game = new_game()
    topoff(game)
    game.run("source.source.levels[FT.WHEAT] = 10")
    plan(game)
    check(game.ev("messages[1].type") == "WARN", "TRIP-060 a problem is a warning")
    game = new_game()
    topoff(game)
    game.run("v.ad.stateModule.fillType = 0")
    for _ in range(3):
        plan(game)
    check(game.g.countMessaged("select the fill type") == 1, "TRIP-061 a repeated warning is shown once a run")
    check(game.g.countLogged("warning (noTopOffType)") == 3, "TRIP-061 the log gets it every time")
    game = new_game()
    topoff(game)
    game.run("v.units[1].capacity = 100000")
    plan(game)
    game.run("spec.deliver.minTrip = nil; spec.deliver.sourceMin = nil")
    load(game, 1234.6)
    plan(game, "unload")
    check(game.messaged("only 1,235 l of Wheat on board, not worth the trip (minimum 1,500 l)") is not None,
          "TRIP-062 whole liters with thousands commas")
    game.run("""
        named = ADAddOn.nameOf({source = {getName = function() return "Storage A" end}})
        byPlaceable = ADAddOn.nameOf({target = {owningPlaceable = {getName = function() return "Barn B" end}}})
        own = ADAddOn.nameOf({getName = function() return "Point C" end})
        emptyName = ADAddOn.nameOf({source = {getName = function() return "" end},
            target = {getName = function() return "Target D" end}})
        none = ADAddOn.nameOf(nil)
    """)
    check(game.ev("named") == "Storage A" and game.ev("own") == "Point C" and game.ev("emptyName") == "Target D",
          "TRIP-063 their own name (an empty one doesn't count)")
    check(game.ev("byPlaceable") == "Barn B", "TRIP-063 else their placeable's name")
    check(game.ev("none") == "none", "TRIP-063 nothing is 'none'")
    game.run("ADAddOn.log(v, 'hello %d', 5); ADAddOn.log(nil, 'nobody')")
    check(game.logged("[ADAddOn] Truck: hello 5") is not None, "TRIP-064 log lines name the vehicle")
    check(game.logged("[ADAddOn] ?: nobody") is not None, "TRIP-064 '?' without one")
