"""Auto. Prod. Refill (docs/specs/prod.md, PROD)."""
from harness import check, new_game, test
from scenes import prod


def start(game, t="v"):
    """AutoDrive's Pickup and Deliver starts for truck `t`."""
    game.run(f"modes = modes or {{}}; modes[{t}] = newMode({t}); AD.PickupAndDeliverMode.start(modes[{t}])")


def plan(game, t="v", kind="load"):
    """AutoDrive asks truck `t` for its next task."""
    game.run(f"task = nextTask({t}, '{kind}', modes[{t}])")


def planned(game, t="v"):
    """(fill type name, liters, 1st target name, 2nd target name) of truck `t`'s planned trip, or None."""
    s = f"{t}[ADAddOnSpec.SPEC_TABLE_NAME]"
    if game.ev(f"{s}.job") is None:
        return None
    return (game.ev(f"FILL_TYPES[{s}.job.fillType].name"), game.ev(f"{s}.job.loadTarget"),
            game.ev(f"{t}.ad.stateModule.first.name"), game.ev(f"{t}.ad.stateModule.second.name"))


def texts(game):
    return [m.split(": ", 1)[1] for m in game.messages()]


def deliver(game, t="v"):
    """Truck `t` has loaded its planned trip and drives to the factory (the load is on board, AutoDrive delivers)."""
    s = f"{t}[ADAddOnSpec.SPEC_TABLE_NAME]"
    game.run(f"{t}.units[1].fillType = {s}.job.fillType; {t}.units[1].fillLevel = {s}.job.loadTarget")
    plan(game, t, "unload")


def tipped(game, t="v"):
    """Truck `t` tips its load into the factory."""
    game.run(f"local u = {t}.units[1]; pp.storage.fillLevels[u.fillType] = pp.storage.fillLevels[u.fillType] + u.fillLevel; "
             f"u.fillLevel = 0; u.fillType = 0")


@test
def first_target_filled_in():
    game = new_game()
    prod(game)
    start(game)
    check(game.ev("v.ad.stateModule.first == factoryPin") and game.ev("spec.firstTargetFilledIn") is True,
          "PROD-001 no 1st target: the 2nd target's pin is set as the 1st")
    check(game.logged("Truck 1: production refill: no 1st target set, ADAddOn fills it in") is not None, "PROD-001 log")
    plan(game)
    check(game.ev("v.ad.stateModule.first == siloPin"), "PROD-001 the trip then sets the real one")
    game = new_game()
    prod(game, "v:setADAddOnMode(4)")
    start(game)
    check(game.ev("v.ad.stateModule.first") is None, "PROD-001 only in the Fill Robot modes and Auto. Prod. Refill")


@test
def the_production():
    game = new_game()
    prod(game)
    start(game)
    plan(game)
    check(game.ev("spec.prodRun.pp == pp") and game.logged("production refill: 'Veggie factory' (at the 2nd target)"),
          "PROD-002 the farm's production with an unload point by the 2nd target")
    game.run("names = {}; for _, ft in ipairs(ADAddOn.getProductionInputs(pp)) do names[#names + 1] = FILL_TYPES[ft].name end")
    names = list(game.ev("names").values())
    check(names == ["CARROT", "POTATO", "SUGARBEET", "ONION", "SPINACH"], f"PROD-002 its inputs: {names}")
    game = new_game()
    prod(game, """
        pp.inputFillTypeIds = {}
        pp.productions = {{inputs = {{type = FT.POTATO, amount = 1}, {type = FT.CARROT, amount = 2}}},
                          {inputs = {{type = FT.ONION, amount = 1}}}}
        list = ADAddOn.getProductionInputs(pp)
    """)
    check([game.ev("FILL_TYPES[list[%d]].name" % i) for i in (1, 2, 3)] == ["CARROT", "POTATO", "ONION"]
          and len(game.ev("list")) == 3, "PROD-002 the inputs of every production line count too")
    game = new_game()
    prod(game, """
        near, nearPp = newProduction({name = "Near factory", x = 520, z = 0, inputs = {[FT.POTATO] = {level = 0,
            capacity = 1000}}, points = {{501, 2}}})
    """)
    start(game)
    plan(game)
    check(game.ev("spec.prodRun.pp == nearPp"), "PROD-002 of several, the one with the unload point nearest the pin")

    for name, extra in (("another farm's", "factory.farmId = 2"),
                        ("too far", "factoryPoint.exactFillRootNode = newNode(560, 0)")):
        game = new_game()
        prod(game, extra)
        start(game)
        plan(game)
        check(texts(game) == ["2nd target Factory pin is not at a production of this farm. Stopped."]
              and game.ev("task.kind") == "stop" and game.ev("v:getIsADAddOnOn()") is False,
              f"PROD-003 {name} production: warned, the run stops")
    game = new_game()
    prod(game)
    start(game)
    game.run("WAYPOINTS[factoryPin.id] = nil")
    plan(game)
    check(texts(game) == ["2nd target Factory pin is not at a production of this farm. Stopped."],
          "PROD-003 a 2nd target without a waypoint: warned the same way")


@test
def one_truck_trip_after_trip():
    game = new_game()
    prod(game)
    start(game)
    plan(game)
    check(planned(game) == ("POTATO", 10000, "Silo pin", "Factory pin"),
          f"PROD-012 PROD-023 the input with the most room, a full truck from the silo: {planned(game)}")
    check(game.ev("v.ad.stateModule.fillType") == game.ev("FT.POTATO") and game.ev("task.destinationID") == game.ev("siloPin.id"),
          "PROD-023 AutoDrive loads only that input, at the silo's pin")
    deliver(game)
    check(game.ev("spec.deliver.destination == factoryPoint") and game.ev("task.destinationID") == game.ev("factoryPin.id"),
          "PROD-030 PROD-004 the delivery goes into the factory's unload point at the player's pin")
    tipped(game)
    plan(game)
    check(planned(game) == ("SUGARBEET", 10000, "Silo pin", "Factory pin"),
          f"PROD-013 next trip: decided again, sugar beet has the most room now (potato 8,000): {planned(game)}")
    deliver(game)
    tipped(game)
    plan(game)
    check(planned(game) == ("CARROT", 4000, "Silo pin", "Factory pin"),
          f"PROD-023 carrot: room 10,000, only 4,000 in the silo: {planned(game)}")
    check(game.ev("v.ad.stateModule.second == factoryPin"), "PROD-004 the player's pin stays the 2nd target")


@test
def trucks_spread_over_the_inputs():
    game = new_game()
    prod(game, 'for i = 2, 6 do _G["t" .. i] = truck("Truck " .. i) end')
    picks = []
    for t in ("v", "t2", "t3", "t4", "t5", "t6"):
        start(game, t)
        plan(game, t)
        picks.append(planned(game, t)[:2])
    check(picks[:5] == [("POTATO", 10000), ("SUGARBEET", 10000), ("CARROT", 4000), ("ONION", 1000), ("SPINACH", 500)],
          f"PROD-012 each truck takes an input no other truck brings: {picks[:5]}")
    check(picks[5] == ("POTATO", 8000),
          f"PROD-010 PROD-012 every input served: the most room left after the others' loads (potato 18,000 - "
          f"10,000): {picks[5]}")


@test
def what_counts_of_the_other_trucks():
    game = new_game()
    prod(game, 't2 = truck("Truck 2")')
    start(game, "t2")
    plan(game, "t2")
    deliver(game, "t2")
    game.run("t2.units[1].fillLevel = 6000")  # tipping: 4,000 of the 10,000 l are in already
    game.run("bringing = ADAddOn.getOtherProdTrips(v, pp)")
    check(game.ev("bringing[FT.POTATO]") == 6000, "PROD-010 a truck on its way to deliver counts what it has on board")
    for name, extra in (("switched OFF", "t2:setADAddOn(false)"), ("in another mode", "t2:setADAddOnMode(4)"),
                        ("not driving", "t2.ad.stateModule.active = false")):
        game = new_game()
        prod(game, 't2 = truck("Truck 2")')
        start(game, "t2")
        plan(game, "t2")
        game.run(extra + "; bringing = ADAddOn.getOtherProdTrips(v, pp)")
        check(game.ev("bringing[FT.POTATO]") is None, f"PROD-010 a truck {name} doesn't count")


@test
def open_inputs():
    game = new_game()
    # every input full but spinach, which has 100 l room (smallest trip 150 l)
    prod(game, "for ft in pairs(pp.storage.fillLevels) do pp.storage.fillLevels[ft] = 20000 end; "
               "pp.storage.fillLevels[FT.SPINACH] = 19900")
    start(game)
    plan(game)
    check(game.ev("spec.job") is None and "Veggie factory done." in texts(game),
          "PROD-011 an input with less room than the smallest trip is not open")
    game = new_game()
    prod(game, "v.units[1].supports = {[FT.POTATO] = true}")
    start(game)
    plan(game)
    check(planned(game)[0] == "POTATO", "PROD-011 only inputs the vehicle can carry")
    deliver(game)
    tipped(game)
    plan(game)
    plan(game)
    check(game.ev("v.units[1].supports[FT.CARROT]") is None and planned(game)[0] == "POTATO",
          "PROD-011 the vehicle never plans one it can't carry")


@test
def on_board_first():
    game = new_game()
    # two compartments: spinach in one, the other empty (it could take potato, which has the most room)
    prod(game, "v.units[1].fillType = FT.SPINACH; v.units[1].fillLevel = 300; "
               "v.units[2] = {fillType = 0, fillLevel = 0, capacity = 10000}")
    start(game)
    plan(game)
    check(planned(game) == ("SPINACH", 500, "Silo pin", "Factory pin"),
          f"PROD-012 an input on board goes first (topped up to its room): {planned(game)}")
    game = new_game()
    prod(game, "siloTrigger.source.levels[FT.SPINACH] = 0; v.units[1].fillType = FT.SPINACH; v.units[1].fillLevel = 400")
    start(game)
    plan(game)
    check(game.ev("spec.job.loadTarget") == 400 and game.ev("spec.deliver.destination == factoryPoint")
          and texts(game) == [], "PROD-030 on board, none left to load: straight on to the factory")
    game = new_game()
    prod(game, "v.units[1].fillType = FT.CARROT; v.units[1].fillLevel = 3000")
    start(game)
    plan(game, kind="unload")
    check(game.ev("spec.deliver.fillType") == game.ev("FT.CARROT") and game.ev("spec.deliver.destination == factoryPoint")
          and game.ev("task.destinationID") == game.ev("factoryPin.id"),
          "PROD-030 a run that starts with an input on board takes it to the factory")


@test
def where_from():
    game = new_game()
    prod(game, """
        buyPin = addPin("Buy pin", 50, 3)
        shop = newPlaceable({name = "Shop", kind = "buy", x = 50, z = 0})
        newLoadTrigger({x = 50, z = 0, placeable = shop, levels = {[FT.POTATO] = -1}})
        newLoadTrigger({x = 500, z = -5, placeable = factory, levels = {[FT.POTATO] = 2000}})
        addPin("Factory out", 500, -3)
        siloTrigger.source.levels[FT.POTATO] = 0
    """)
    start(game)
    plan(game)
    check(planned(game)[0] != "POTATO" and "Potato out of stock (Veggie factory, 18,000 l short). Next input." in texts(game),
          f"PROD-020 PROD-024 never a buying station, never the factory itself; out of stock: warned, next input "
          f"{planned(game)} {texts(game)}")
    plan(game)
    check(texts(game).count("Potato out of stock (Veggie factory, 18,000 l short). Next input.") == 1,
          "PROD-024 once a run")

    game = new_game()
    prod(game, """
        millPin = addPin("Mill pin", 100, 3)
        mill = newPlaceable({name = "Mill", kind = "production", x = 100, z = 0})
        newLoadTrigger({x = 100, z = 0, placeable = mill, name = "Mill", levels = {[FT.POTATO] = 60000}})
        silo2 = newPlaceable({name = "Small silo", kind = "silo", x = 200, z = 0})
        newLoadTrigger({x = 200, z = 0, placeable = silo2, name = "Small silo", levels = {[FT.POTATO] = 20000}})
        addPin("Small silo pin", 200, 3)
        siloTrigger.source.levels[FT.POTATO] = 10000
    """)
    start(game)
    plan(game)
    check(planned(game)[2] == "Small silo pin", f"PROD-022 silos before productions, the fullest first: {planned(game)}")
    game = new_game()
    prod(game, """
        silo2 = newPlaceable({name = "Small silo", kind = "silo", x = 200, z = 0})
        newLoadTrigger({x = 200, z = 0, placeable = silo2, name = "Small silo", levels = {[FT.POTATO] = 80000}})
    """)
    start(game)
    plan(game)
    check(planned(game)[2] == "Silo pin" and game.logged("'Small silo' has 80000 l POTATO but no pin's route passes within 15 m"),
          "PROD-022 a storage without a pin is skipped, with a log line")
    game = new_game()
    prod(game, "MARKERS[siloPin.markerIndex] = nil; pp.inputFillTypeIds = {[FT.POTATO] = true}")
    start(game)
    plan(game)
    check("no AutoDrive pin leads to a storage with Potato (Veggie factory). Next input." in texts(game),
          "PROD-022 stock without a pin: warned, next input")


@test
def stock_kept_for_other_trucks():
    game = new_game()
    prod(game, 't2 = truck("Truck 2"); pp.inputFillTypeIds = {[FT.CARROT] = true}')
    start(game, "t2")
    plan(game, "t2")
    check(planned(game, "t2") == ("CARROT", 4000, "Silo pin", "Factory pin"), "Truck 2 takes the 4,000 l carrot")
    start(game)
    plan(game)
    check(game.ev("spec.job") is None and texts(game) == ["Veggie factory: the other trucks are bringing the rest. Done."],
          f"PROD-021 PROD-041 the silo's carrot is kept for Truck 2: {texts(game)}")
    check(game.ev("task.kind") == "stop" and game.ev("v:getIsADAddOnOn()") is False, "PROD-041 the job is done")


@test
def end_of_a_run():
    game = new_game()
    prod(game, "for ft, _ in pairs(pp.storage.fillLevels) do pp.storage.fillLevels[ft] = 20000 end")
    start(game)
    plan(game)
    check(texts(game) == ["Veggie factory done."] and game.ev("messages[1].type") == "INFO"
          and game.ev("task.kind") == "stop" and game.ev("v:getIsADAddOnOn()") is False,
          "PROD-040 nothing to plan, no other truck: done, button OFF")
    check(game.ev("ADAddOn.prodTrips[v]") is None and game.ev("spec.prodRun") is None, "PROD-040 the trip is cleared")
    game = new_game()
    prod(game, "v.units[1].supports = {[FT.MILK] = true}")
    start(game)
    plan(game)
    check(texts(game) == ["this vehicle can't carry anything Veggie factory takes. Stopped."] and game.ev("task.kind") == "stop",
          "PROD-042 a vehicle that can't carry any input: stopped")
    game = new_game()
    prod(game, "v.units[1].fillType = FT.WHEAT; v.units[1].fillLevel = 500")
    start(game)
    plan(game)
    check(texts(game) == ["Wheat on board, Veggie factory doesn't take it. Unload it. Stopped."]
          and game.ev("task.kind") == "stop" and game.ev("spec.job") is None,
          "PROD-043 a load the production doesn't take: stopped where it is")


@test
def never_water():
    # the factory takes water too, with the most room of all, and the silo has plenty
    water = ("pp.inputFillTypeIds[FT.WATER] = true; pp.storage.fillLevels[FT.WATER] = 0; "
             "pp.storage.capacities[FT.WATER] = 100000; factoryPoint.takes[FT.WATER] = true; "
             "siloTrigger.source.levels[FT.WATER] = 500000")
    game = new_game()
    prod(game, water)
    game.run("names = {}; for _, ft in ipairs(ADAddOn.getProductionInputs(pp)) do names[#names + 1] = FILL_TYPES[ft].name end")
    check("WATER" not in list(game.ev("names").values()), "PROD-005 water is not an input")
    start(game)
    plan(game)
    check(planned(game)[0] == "POTATO", f"PROD-005 water is never planned, even with the most room: {planned(game)}")
    game = new_game()
    prod(game, water + "; pp.inputFillTypeIds = {[FT.WATER] = true}")
    start(game)
    plan(game)
    check(game.ev("spec.job") is None and texts(game) == ["this vehicle can't carry anything Veggie factory takes. Stopped."],
          f"PROD-005 a production that only takes water: nothing to plan {texts(game)}")
    game = new_game()
    prod(game, water + "; v.units[1].fillType = FT.WATER; v.units[1].fillLevel = 8000")
    start(game)
    plan(game)
    check(texts(game) == ["Water on board, Auto. Prod. Refill doesn't move water. Unload it. Stopped."]
          and game.ev("task.kind") == "stop" and game.ev("spec.job") is None,
          f"PROD-005 water on board: stopped where it is {texts(game)}")
    game = new_game()
    prod(game, water + "; v.units[1].fillType = FT.WATER; v.units[1].fillLevel = 8000")
    start(game)
    plan(game, kind="unload")
    check(game.ev("spec.deliver") is None, "PROD-005 water on board is never delivered")


@test
def a_truck_moves_on_when_its_input_is_full():
    game = new_game()
    prod(game, 'for i = 2, 5 do _G["t" .. i] = truck("Truck " .. i) end')
    for t in ("v", "t2", "t3", "t4", "t5"):
        start(game, t)
        plan(game, t)
    check(planned(game, "t5")[0] == "SPINACH", "Truck 5 has spinach")
    deliver(game, "t5")
    tipped(game, "t5")
    plan(game, "t5")
    check(planned(game, "t5") == ("POTATO", 8000, "Silo pin", "Factory pin"),
          f"PROD-013 spinach full in one load: Truck 5 moves on to the input that needs the most: {planned(game, 't5')}")
