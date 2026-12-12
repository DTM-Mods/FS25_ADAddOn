"""Several trucks on one job, every planned mode (docs/specs/trips.md TRIP-080..084, TOP-007/008, MILK-008/009,
ROBOT-019/052, PROD-014)."""
from harness import check, new_game, test
from scenes import prod, robot, topoff


def start(game, t):
    """AutoDrive's Pickup and Deliver starts for truck `t` (it is driving from now on)."""
    game.run(f"modes = modes or {{}}; modes[{t}] = newMode({t}); AD.PickupAndDeliverMode.start(modes[{t}]); "
             f"{t}.ad.stateModule.active = true")


def plan(game, t, kind="load"):
    """AutoDrive asks truck `t` for its next task."""
    game.run(f"task = nextTask({t}, '{kind}', modes[{t}])")


def planned(game, t):
    """(fill type name, liters) of truck `t`'s planned trip, or None."""
    s = f"{t}[ADAddOnSpec.SPEC_TABLE_NAME]"
    if game.ev(f"{s}.job") is None:
        return None
    return game.ev(f"FILL_TYPES[{s}.job.fillType].name"), game.ev(f"{s}.job.loadTarget")


def texts(game):
    return [m.split(": ", 1)[1] for m in game.messages()]


def last_text(game):
    return texts(game)[-1] if texts(game) else None


# a second Top It Off truck at the TOPOFF scene's silo and tip
TOPOFF_TRUCK = """
    function truck(name, mode)
        local t = newVehicle({name = name, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t, silo, tipPin)
        t.ad.stateModule.fillType = FT.WHEAT
        t:setADAddOnMode(mode or 4); t:setADAddOn(true)
        return t
    end
    t2 = truck("Truck 2")
"""


@test
def the_list():
    game = new_game()
    topoff(game)
    game.run(TOPOFF_TRUCK + "tip.free = 30000")
    start(game, "t2")
    plan(game, "t2")
    check(game.ev("ADAddOn.trips[t2].destKey == tipTarget") and game.ev("ADAddOn.trips[t2].sourceKey == siloPlace")
          and game.ev("ADAddOn.trips[t2].fillType == FT.WHEAT") and game.ev("ADAddOn.trips[t2].planned") == 10000,
          "TRIP-080 a planned trip is on the list: the place it fills, the storage it loads at, fill type, load")
    game.run("others = ADAddOn.getOtherTrips(v)")
    check(game.ev("others.bringing[tipTarget][FT.WHEAT]") == 10000 and game.ev("others.reserved[siloPlace][FT.WHEAT]") == 10000,
          "TRIP-082 TRIP-083 going to load: its planned load counts at the tip and is kept at the silo")
    game.run("t2.units[1].fillType = FT.WHEAT; t2.units[1].fillLevel = 4000; others = ADAddOn.getOtherTrips(v)")
    check(game.ev("others.bringing[tipTarget][FT.WHEAT]") == 10000 and game.ev("others.reserved[siloPlace][FT.WHEAT]") == 6000,
          "TRIP-083 loading: only what it still has to load is kept at the silo")
    plan(game, "t2", "unload")
    game.run("t2.units[1].fillLevel = 7000; others = ADAddOn.getOtherTrips(v)")
    check(game.ev("others.bringing[tipTarget][FT.WHEAT]") == 7000 and game.ev("others.reserved[siloPlace]") is None,
          "TRIP-080 TRIP-082 on its way to deliver: what it has on board counts, nothing is kept at the silo")
    game.run("t2:setADAddOn(false)")
    check(game.ev("ADAddOn.trips[t2]") is None, "TRIP-080 switching the button takes it off the list")
    game = new_game()
    topoff(game)
    game.run(TOPOFF_TRUCK + "siloPlace.spec_buyingStation = {}")
    start(game, "t2")
    plan(game, "t2")
    check(game.ev("ADAddOn.trips[t2].sourceKey") is None, "TRIP-083 a buying station keeps nothing")


@test
def who_counts():
    for name, extra in (("switched OFF", "t2:setADAddOn(false)"), ("in Bale Collection", "t2:setADAddOnMode(3)"),
                        ("not driving", "t2.ad.stateModule.active = false")):
        game = new_game()
        topoff(game)
        game.run(TOPOFF_TRUCK)
        start(game, "t2")
        plan(game, "t2")
        game.run(extra + "; others = ADAddOn.getOtherTrips(v)")
        check(game.ev("others.bringing[tipTarget]") is None, f"TRIP-081 a truck {name} doesn't count")


@test
def top_it_off_together():
    game = new_game()
    topoff(game)
    game.run(TOPOFF_TRUCK + "tip.free = 15000")
    start(game, "t2")
    plan(game, "t2")
    start(game, "v")
    plan(game, "v")
    check(planned(game, "t2") == ("WHEAT", 10000) and planned(game, "v") == ("WHEAT", 5000),
          f"TOP-007 TRIP-084 the tip's room less what Truck 2 brings: {planned(game, 't2')} {planned(game, 'v')}")
    game = new_game()
    topoff(game)
    game.run(TOPOFF_TRUCK)
    start(game, "t2")
    plan(game, "t2")
    start(game, "v")
    plan(game, "v")
    check(planned(game, "v") is None and last_text(game) == "Tip: the other trucks are bringing the rest. Done."
          and game.ev("v:getIsADAddOnOn()") is False,
          f"TOP-007 the room is what Truck 2 brings: done, button OFF: {texts(game)}")
    game = new_game()
    topoff(game)
    game.run(TOPOFF_TRUCK + "tip.free = 30000; source.source.levels[FT.WHEAT] = 10000")
    start(game, "t2")
    plan(game, "t2")
    start(game, "v")
    plan(game, "v")
    check(planned(game, "v") is None and last_text(game) == "the other trucks are taking the Wheat left at Silo. Done."
          and game.ev("v:getIsADAddOnOn()") is False,
          f"TOP-008 the silo's wheat is Truck 2's load: done, button OFF: {texts(game)}")


@test
def modes_count_each_other():
    # a Top It Off truck bringing potato to the Veggie factory, an Auto. Prod. Refill truck filling it
    TOP_TRUCK = """
        t2 = newVehicle({name = "Truck 2", x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t2, siloPin, factoryPin)
        t2.ad.stateModule.fillType = FT.POTATO
        t2:setADAddOnMode(4); t2:setADAddOn(true)
    """
    game = new_game()
    prod(game, TOP_TRUCK)
    start(game, "t2")
    plan(game, "t2")
    start(game, "v")
    plan(game, "v")
    check(planned(game, "t2") == ("POTATO", 10000) and planned(game, "v") == ("SUGARBEET", 10000),
          f"TRIP-081 PROD-014 the refill truck counts the Top It Off truck's potato and takes another input: "
          f"{planned(game, 't2')} {planned(game, 'v')}")
    game = new_game()
    prod(game, TOP_TRUCK)
    start(game, "v")
    plan(game, "v")
    start(game, "t2")
    plan(game, "t2")
    check(planned(game, "v") == ("POTATO", 10000) and planned(game, "t2") == ("POTATO", 8000),
          f"TRIP-081 TOP-007 the Top It Off truck counts the refill truck's potato (18,000 - 10,000): {planned(game, 't2')}")


ROBOT_TRUCKS = """
    function feeder(name)
        local t = newVehicle({name = name, x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t, nil, barnPin)
        t:setADAddOnMode(MODE); t:setADAddOn(true)
        return t
    end
    t2, t3 = feeder("Feeder 2"), feeder("Feeder 3")
"""


@test
def fill_robot_together():
    game = new_game()
    robot(game, extra="MODE = 5" + ROBOT_TRUCKS)
    for t in ("v", "t2", "t3"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("SILAGE", 8000) and planned(game, "t2") == ("HAY", 1000),
          f"ROBOT-019 the silage bin's room is Feeder's load, so Feeder 2 fills the hay bin: "
          f"{planned(game, 'v')} {planned(game, 't2')}")
    check(planned(game, "t3") is None
          and last_text(game) == "feeding robot at Cow barn: the other trucks are bringing the rest. Done."
          and game.ev("t3:getIsADAddOnOn()") is False,
          f"ROBOT-052 TRIP-084 every bin's room is on the way: Feeder 3 is done, not a third load: {texts(game)}")
    game = new_game()
    robot(game, extra="MODE = 5; silageBin.capacity = 30000" + ROBOT_TRUCKS)
    for t in ("v", "t2"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("SILAGE", 10000) and planned(game, "t2") == ("HAY", 1000),
          f"ROBOT-019 a bin no other truck fills first (the silage bin still has 18,000 l room): {planned(game, 't2')}")
    game = new_game()
    robot(game, extra="MODE = 5; silageBin.capacity = 30000; siloTrigger.source.levels[FT.SILAGE] = 8000" + ROBOT_TRUCKS)
    for t in ("v", "t2", "t3"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("SILAGE", 8000) and planned(game, "t3") is None
          and last_text(game) == "feeding robot at Cow barn: the other trucks are bringing the rest. Done.",
          f"ROBOT-052 In Stock: the silage in stock is Feeder's load, so Feeder 3 doesn't say out of stock: {texts(game)}")
    # $$$, the feed store set up like test_robot.py's BUY scene (store price 0.5 per l, farm money 100,000)
    game = new_game()
    robot(game, mode=1, extra="""MODE = 1; silageBin.capacity = 30000; siloTrigger.source.levels[FT.SILAGE] = 8000
        store = newPlaceable({name = "Feed store", kind = "buy", x = 600, z = 0})
        storeTrigger = newLoadTrigger({x = 600, z = 0, fillTypes = {[FT.SILAGE] = true}, placeable = store,
            name = "Feed store", prices = {[FT.SILAGE] = 0.5}})
        storePin = addPin("Store pin", 600, 3)
        FARMS[1] = {money = 100000}
    """ + ROBOT_TRUCKS)
    for t in ("v", "t2", "t3"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("SILAGE", 8000) and game.ev("spec.job.buying") is False,
          f"Feeder loads the silo's 8,000 l silage: {planned(game, 'v')}")
    check(planned(game, "t3") == ("SILAGE", 10000) and game.ev("t3[ADAddOnSpec.SPEC_TABLE_NAME].job.buying") is True
          and game.ev("t3.ad.stateModule.first == storePin"),
          f"TRIP-083 $$$: the silo's silage is Feeder's load, so Feeder 3 buys what the bin still needs "
          f"(30,000 - 2,000 - 8,000 = 20,000 l, a full truck): {planned(game, 't3')}")


MILK_TRUCKS = """
    barnPin = addPin("Barn", 0, 0)
    dairyPin = addPin("Dairy", 200, 0)
    barnPlace = newPlaceable({name = "Cow barn", kind = "husbandry", x = 2, z = 0})
    milkSource = newLoadTrigger({x = 2, z = 0, levels = {[FT.MILK] = MILK, [FT.BUFFALOMILK] = 0, [FT.GOATMILK] = 3000},
        placeable = barnPlace, name = "Cow barn"})
    dairyTarget = {name = "Dairy"}
    function dairyTarget:getName() return self.name end
    dairy = newUnloadPoint({x = 202, z = 0, takes = {[FT.MILK] = true, [FT.BUFFALOMILK] = true, [FT.GOATMILK] = true},
        free = 100000, target = dairyTarget})
    function milker(name)
        local t = newVehicle({name = name, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t, barnPin, dairyPin)
        t:setADAddOnMode(2); t:setADAddOn(true)
        return t
    end
    v, t2, t3 = milker("Milk truck"), milker("Milk truck 2"), milker("Milk truck 3")
"""


@test
def milk_together():
    game = new_game()
    game.run("MILK = 50000" + MILK_TRUCKS)
    for t in ("v", "t2"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("MILK", 10000) and planned(game, "t2") == ("GOATMILK", 3000),
          f"MILK-008 a milk type no other truck is moving first: {planned(game, 't2')}")
    game = new_game()
    game.run("MILK = 5000" + MILK_TRUCKS)
    for t in ("v", "t2", "t3"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("MILK", 5000) and planned(game, "t2") == ("GOATMILK", 3000) and planned(game, "t3") is None
          and last_text(game) == "the other trucks are moving the rest of the milk to Dairy. Done."
          and game.ev("t3:getIsADAddOnOn()") is False,
          f"MILK-009 TRIP-084 the barn's milk is on the other trucks: Milk truck 3 is done: {texts(game)}")
    # only cow milk, 50,000 l at the barn; the dairy takes 10,000 l more: Milk truck's full load
    game = new_game()
    game.run("MILK = 50000" + MILK_TRUCKS + "milkSource.source.levels[FT.GOATMILK] = 0; dairy.free = 10000")
    for t in ("v", "t2"):
        start(game, t)
        plan(game, t)
    check(planned(game, "v") == ("MILK", 10000) and planned(game, "t2") is None
          and last_text(game) == "the other trucks are moving the rest of the milk to Dairy. Done.",
          f"MILK-009 the dairy's room is Milk truck's load: Milk truck 2 is done, not warned that the dairy is full: "
          f"{planned(game, 't2')} {texts(game)}")
