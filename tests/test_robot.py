"""Fill Robot - In Stock and Fill Robot $$$ (docs/specs/robot.md, ROBOT)."""
from harness import check, new_game, test
from scenes import robot


def start(game):
    game.run("mode = newMode(v); AD.PickupAndDeliverMode.start(mode)")


def plan(game, kind="load"):
    game.run(f'task = nextTask(v, "{kind}", mode)')


def planned(game):
    """(fill type name, liters, 1st target name, 2nd target name) of the planned trip, or None."""
    if game.ev("spec.job") is None:
        return None
    return (game.ev("FILL_TYPES[spec.job.fillType].name"), game.ev("spec.job.loadTarget"),
            game.ev("v.ad.stateModule.first.name"), game.ev("v.ad.stateModule.second.name"))


def message(game, i=1):
    m = game.ev(f"messages[{i}]")
    return None if m is None else (m.text.split(": ", 1)[1], m.type)


@test
def first_target_filled_in():
    game = new_game()
    robot(game)
    start(game)
    check(game.ev("v.ad.stateModule.first == barnPin") and game.ev("spec.firstTargetFilledIn") is True,
          "ROBOT-001 no 1st target: the 2nd target's pin is set as the 1st")
    check(game.logged("Feeder: fill feeding robot: no 1st target set, ADAddOn fills it in") is not None, "ROBOT-001 log")
    plan(game)
    check(game.ev("v.ad.stateModule.first == siloPin"), "ROBOT-001 the trip then sets the real one")
    game = new_game()
    robot(game, mode=2)
    start(game)
    check(game.ev("v.ad.stateModule.first") is None, "ROBOT-001 only in the Fill Robot modes")
    game = new_game()
    robot(game, extra="setTargets(v, dryerPin, barnPin)")
    start(game)
    check(game.ev("v.ad.stateModule.first == dryerPin") and game.ev("spec.firstTargetFilledIn") is False,
          "ROBOT-001 a 1st target set by the player stays")


@test
def robot_barns():
    game = new_game()
    robot(game, extra="""
        other = newRobotBarn({name = "Neighbor barn", farm = 2, x = 450, z = 0, bins = {{fillTypes = {FT.SILAGE},
            capacity = 1000, fillLevel = 0, points = {{455, 0}}}}})
        b2, r2 = newRobotBarn({name = "Odd barn", x = 300, z = 0, bins = {
            {capacity = 1000, fillLevel = 0, points = {{301, 0}}},
            {capacity = 1000, fillLevel = 0, points = {{302, 0}}},
            {fillTypes = {[FT.SILAGE] = true}, capacity = 1000, fillLevel = 0, points = {{303, 0}}},
            {fillTypes = {FT.SILAGE}, capacity = 0, fillLevel = 0, points = {{304, 0}}},
            {fillTypes = {FT.SILAGE}, capacity = 1000, points = {{305, 0}}}}})
        r2.unloadingSpots[1].fillTypeIndex = FT.STRAW
        r2.unloadingSpots[2].fillType = FT.HAY
        r2.fillTypeToUnloadingSpot = {[FT.GRASS_WINDROW] = 2, [FT.FORAGE] = r2.unloadingSpots[1]}
        barns = ADAddOn.getRobotBarns(1)
        names = {}
        for _, b in ipairs(barns) do
            local bins = {}
            for _, info in ipairs(b.bins) do
                local fts = {}
                for _, ft in ipairs(info.fillTypes) do fts[#fts + 1] = FILL_TYPES[ft].name end
                bins[#bins + 1] = table.concat(fts, "+")
            end
            names[#names + 1] = b.placeable.name .. ": " .. table.concat(bins, ", ")
        end
        table.sort(names)
    """)
    names = list(game.ev("names").values())
    check(names == ["Cow barn: SILAGE, HAY+STRAW", "Odd barn: STRAW+FORAGE, HAY+GRASS_WINDROW, SILAGE"],
          f"ROBOT-002 the farm's robot barns and their bins' feed types (mineral feed, capacity 0, no fill level "
          f"and other farms left out): {names}")


@test
def no_robot_barn():
    game = new_game()
    robot(game, extra="v.farmId = 2")
    start(game)
    plan(game)
    check(message(game) == ("this farm has no barn with a feeding robot. Stopped.", "WARN")
          and game.ev("task.kind") == "stop", "ROBOT-003 no robot barn: warned, the run stops")


@test
def second_target_at_a_barn_without_robot():
    game = new_game()
    robot(game, extra="newPlaceable({name = 'Alpaca barn', kind = 'husbandry', x = 301, z = 0}); "
                      "setTargets(v, nil, addPin('Alpaca pin', 300, 0))")
    start(game)
    plan(game)
    check(message(game) == ("2nd target Alpaca pin is at Alpaca barn, which has no feeding robot. Pick a pin at a robot "
                            "barn. Stopped.", "WARN") and game.ev("task.kind") == "stop",
          "ROBOT-004 the nearest animal barn has no robot: warned, the run stops")
    game = new_game()
    robot(game, extra="newPlaceable({name = 'Alpaca barn', kind = 'husbandry', farm = 2, x = 301, z = 0}); "
                      "setTargets(v, nil, addPin('Alpaca pin', 300, 0))")
    start(game)
    plan(game)
    check(planned(game) is not None, "ROBOT-004 another farm's barn doesn't count")


@test
def second_target_without_a_waypoint():
    game = new_game()
    robot(game)
    start(game)
    game.run("WAYPOINTS[barnPin.id] = nil")
    plan(game)
    check(message(game) == ("no barn with a feeding robot found for 2nd target Barn pin. Stopped.", "WARN")
          and game.ev("task.kind") == "stop" and game.ev("spec.job") is None,
          "ROBOT-006 a 2nd target without a waypoint: warned, the run stops")


@test
def only_the_picked_barn():
    game = new_game()
    robot(game, extra="""
        b2, r2 = newRobotBarn({name = "Far barn", x = 520, z = 0, bins = {{fillTypes = {FT.SILAGE}, capacity = 10000,
            fillLevel = 0, points = {{525, 10}}}}})
        addPin("Far bin", 525, 12)
    """)
    start(game)
    plan(game)
    check(planned(game) == ("SILAGE", 8000, "Silo pin", "Silage bin") and game.ev("spec.robotRun.barn == barn"),
          "ROBOT-005 the barn nearest the 2nd target is filled, not an emptier one further away")


@test
def bin_order():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    check(game.ev("spec.deliver.bin == silageBin"), "ROBOT-010 the emptiest bin first (silage 20 % before hay 80 %)")
    game.run("silageBin.fillLevel = 9000")  # 90 % now, but the run is filling it
    plan(game)
    check(game.ev("spec.deliver.bin == silageBin"), "ROBOT-010 the bin this run is filling goes on first")
    game = new_game()
    robot(game, extra="v.units[1].fillType = FT.HAY; v.units[1].fillLevel = 100")
    start(game)
    plan(game)
    check(game.ev("spec.deliver.bin == hayBin"), "ROBOT-010 the bin of the feed on board first")
    game = new_game()
    robot(game, extra="silageBin.fillLevel = 9851; hayBin.fillLevel = 4500")
    start(game)
    plan(game)
    check(game.ev("spec.deliver.bin == hayBin"), "ROBOT-010 a bin with less room than the smallest trip is left out")
    game = new_game()
    robot(game)
    start(game)
    game.run("ADAddOn.planRobotRun(mode, 1); spec.robotRun.failedBins[silageBin] = true")
    plan(game)
    check(game.ev("spec.deliver.bin == hayBin"), "ROBOT-010 a bin that failed this run is left out")


@test
def bin_pins():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    check(game.ev("spec.deliver.markerId == silageBinPin.id"), "ROBOT-011 the pin right over the bin's tipping point")
    game = new_game()
    robot(game, extra="""
        MARKERS[silageBinPin.markerIndex] = nil
        addPin("Route pin", 505, 35, {{x = 504, z = 10}})
        addPin("Closer route pin", 505, 30, {{x = 506, z = 9}})
        addPin("Too far", 505, 60, {{x = 505, z = 10}})
    """)
    start(game)
    plan(game)
    check(game.ev("v.ad.stateModule.second.name") == "Closer route pin",
          "ROBOT-011 the nearest pin whose route passes within 6 m, within the train's length plus 30 m")
    game = new_game()
    robot(game, extra="""
        MARKERS[silageBinPin.markerIndex] = nil
        addPin("Wide route", 505, 30, {{x = 512, z = 10}})
        parked = newVehicle({name = "Parked"}); parked.ad.stateModule.park = addPin("Parking", 505, 11).markerIndex
    """)
    start(game)
    plan(game)
    check(game.ev("v.ad.stateModule.second == barnPin"),
          "ROBOT-011 a parking position and a route 7 m away don't count: the player's pin")
    check(game.logged("robot's Silage tipping point: no pin's route passes within 6 m") is not None,
          "ROBOT-011 the log says so")
    game = new_game()
    robot(game, extra="silageBin.spots = {}; hayBin.fillLevel = 5000")
    start(game)
    plan(game)
    check(message(game) == ("the robot's Silage bin at Cow barn has no tipping point ADAddOn can find. Skipped.", "WARN"),
          "ROBOT-011 a bin without a tipping point is skipped")


@test
def feed_choice():
    game = new_game()
    robot(game, extra="""
        silageBin.fillLevel = 10000
        straw = newPlaceable({name = "Straw shed", kind = "silo", x = 200, z = 0})
        newLoadTrigger({x = 200, z = 0, levels = {[FT.STRAW] = 5000}, placeable = straw, name = "Straw shed"})
        addPin("Straw pin", 200, 3)
    """)
    start(game)
    plan(game)
    check(planned(game) == ("STRAW", 1000, "Straw pin", "Hay bin"),
          "ROBOT-012 the feed the farm has most of: straw (5,000 l) before hay (3,000 l)")
    game = new_game()
    robot(game, extra="silageBin.fillLevel = 10000; v.units[1].supports = {[FT.WHEAT] = true}")
    start(game)
    plan(game)
    check(message(game) == ("this vehicle can't carry the feed of the robot's Hay/Straw bin at Cow barn. Skipped.",
                            "WARN"), "ROBOT-012 a vehicle that can't carry any of the bin's feed")
    game = new_game()
    robot(game, extra="silageBin.fillLevel = 9000; v.units[1].supports = {[FT.WHEAT] = true}; "
                      "v.units[1].fillType = FT.WHEAT; v.units[1].fillLevel = 50; "
                      "newTrailer(v, {units = {{fillType = 0, fillLevel = 0, capacity = 5000, supports = {[FT.SILAGE] = true}}}})")
    start(game)
    plan(game)
    check(game.logged("robot's Hay/Straw bin: WHEAT on board first, this bin waits") is not None
          and not game.ev("spec.robotRun.failedBins[hayBin]"), "ROBOT-012 other feed on board: the bin waits")
    check(planned(game) == ("SILAGE", 1000, "Silo pin", "Silage bin"), "ROBOT-012 (the run goes on with the next bin)")


@test
def waiting_bin_is_not_done():
    # the only bin with room waits for the wheat on board (ROBOT-012), and no other trip can be planned
    game = new_game()
    robot(game, extra="silageBin.fillLevel = 10000; v.units[1].supports = {[FT.WHEAT] = true}; "
                      "v.units[1].fillType = FT.WHEAT; v.units[1].fillLevel = 50; "
                      "v.ad.stateModule.park = addPin('Shed', 50, 50).markerIndex")
    start(game)
    plan(game)
    check(message(game) == ("feeding robot at Cow barn not done: Wheat on board takes the room for the robot's "
                            "Hay/Straw bin. Unload it. Stopped.", "WARN"),
          f"ROBOT-051 a waiting bin: warned that the robot is not done, never 'done': {message(game)}")
    check(game.ev("#messages") == 1, "ROBOT-051 no 'done' message as well")
    check(game.ev("task.kind") == "stop" and game.ev("spec.job") is None and game.ev("spec.robotRun") is None,
          "ROBOT-051 the run stops where it is, without parking")
    check(game.ev("v:getIsADAddOnOn()") is False, "ROBOT-051 the button switches OFF")


@test
def the_farms_storages():
    game = new_game()
    game.run("""
        function source(name, kind, farm, level, perFarm)
            local p = newPlaceable({name = name, kind = kind, farm = farm, x = 0, z = 0})
            return newLoadTrigger({x = 0, z = 0, levels = {[FT.SILAGE] = level}, placeable = p, name = name, perFarm = perFarm})
        end
        source("Own silo", "silo", 1, 100)
        source("Own production", "production", 1, 200)
        source("Shared silo", "silo", 2, 300, true)
        source("Other silo", "silo", 2, 400)
        source("Empty silo", "silo", 1, 0)
        source("Own store", "buy", 1, 0)
        source("Other store", "buy", 2, 0)
        source("Barn", "husbandry", 1, 500)
        twice = source("Twice", "silo", 1, 600)
        newLoadTrigger({x = 0, z = 0, levels = {[FT.SILAGE] = 600}, placeable = twice.source.owningPlaceable})
        found = {}
        for _, s in ipairs(ADAddOn.getFeedSources(FT.SILAGE, 1)) do
            found[#found + 1] = s.placeable.name .. "=" .. s.kind .. ":" .. (s.level == math.huge and "inf" or s.level)
        end
        table.sort(found)
    """)
    found = list(game.ev("found").values())
    check(found == ["Own production=production:200", "Own silo=silo:100", "Own store=buy:inf",
                    "Shared silo=silo:300", "Twice=silo:600"],
          f"ROBOT-013 own silos and productions (or per farm), own buying stations unlimited, one per placeable: {found}")


@test
def own_storages():
    game = new_game()
    robot(game, extra="""
        big = newPlaceable({name = "Big production", kind = "production", x = 50, z = 0})
        newLoadTrigger({x = 50, z = 0, levels = {[FT.SILAGE] = 90000}, placeable = big, name = "Big production"})
        addPin("Big pin", 50, 3)
        full = newPlaceable({name = "Fuller silo", kind = "silo", x = 80, z = 0})
        newLoadTrigger({x = 80, z = 0, levels = {[FT.SILAGE] = 30000}, placeable = full, name = "Fuller silo"})
        addPin("Fuller pin", 80, 3)
    """)
    start(game)
    plan(game)
    check(planned(game) == ("SILAGE", 8000, "Fuller pin", "Silage bin"),
          "ROBOT-014 silos before productions, the fullest silo first; the load is the bin's room")
    game = new_game()
    robot(game, extra="""
        full = newPlaceable({name = "Pinless silo", kind = "silo", x = 80, z = 0})
        newLoadTrigger({x = 80, z = 0, levels = {[FT.SILAGE] = 30000}, placeable = full, name = "Pinless silo"})
        addPin("Off pin", 80, 16)
    """)
    start(game)
    plan(game)
    check(planned(game)[2] == "Silo pin", "ROBOT-014 a storage without a pin within 15 m is skipped")
    check(game.logged("'Pinless silo' has 30000 l SILAGE but no pin's route passes within 15 m of its loading point")
          is not None, "ROBOT-014 with a log line")
    game = new_game()
    robot(game, extra="siloTrigger.source.levels[FT.SILAGE] = 3000; v.units[1].fillType = FT.SILAGE; "
                      "v.units[1].fillLevel = 1000")
    start(game)
    plan(game)
    check(planned(game)[1] == 4000, "ROBOT-014 no more than the storage has, with what is on board")
    game = new_game()
    robot(game, extra="v.units[1].capacity = 5000")
    start(game)
    plan(game)
    check(planned(game)[1] == 5000, "ROBOT-014 no more than the vehicle holds")
    game = new_game()
    robot(game, extra="""
        siloTrigger.source.levels[FT.SILAGE] = 149
        other = newPlaceable({name = "Small silo", kind = "silo", x = 80, z = 0})
        newLoadTrigger({x = 80, z = 0, levels = {[FT.SILAGE] = 150}, placeable = other, name = "Small silo"})
        addPin("Small pin", 80, 3)
    """)
    start(game)
    plan(game)
    check(planned(game)[2] == "Small pin", "ROBOT-014 a storage under the smallest trip (150 l) is left out")


@test
def trips_drive_to_the_chosen_pins():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    check(planned(game) == ("SILAGE", 8000, "Silo pin", "Silage bin"),
          "ROBOT-015 the 1st target is the storage's pin, the 2nd the bin's")
    check(game.ev("task.destinationID == siloPin.id"), "ROBOT-015 the pickup trip drives to the storage's pin")
    plan(game, "unload")
    check(game.ev("task.destinationID == silageBinPin.id"), "ROBOT-015 the delivery drives to the bin's pin")
    check(game.ev("ADAddOn.getFreeCapacity(silagePoint, FT.SILAGE, 1)") == 8000,
          "ROBOT-016 a bin's room is its capacity less its fill level")
    game.run("v.ad.stateModule.second = barnPin")
    plan(game, "unload")
    check(game.ev("task.destinationID == silageBinPin.id"), "ROBOT-015 whatever AutoDrive would pick")


@test
def bin_names():
    game = new_game()
    robot(game, extra="""
        silageBin.spots = {}
        hayBin.spots = {}
        b2, r2 = newRobotBarn({name = "Mix barn", x = 900, z = 900, bins = {{fillTypes = {FT.HAY, FT.STRAW, FT.SILAGE},
            capacity = 1000, fillLevel = 0, points = {{900, 900}}}}})
        titles = {}
        for _, b in ipairs(ADAddOn.getRobotBarns(1)) do
            for _, info in ipairs(b.bins) do titles[#titles + 1] = info.title end
        end
    """)
    check(list(game.ev("titles").values()) == ["Silage", "Hay/Straw", "Silage/Hay..."],
          f"ROBOT-017 a bin's name: {list(game.ev('titles').values())}")


@test
def the_players_pick():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    check(game.ev("v.ad.stateModule.second == silageBinPin"), "ROBOT-018 (the add-on set the bin's pin)")
    # a new run: the 2nd target is still the pin the add-on set; the bin pin is gone, so the fallback shows the pick
    game.run("MARKERS[silageBinPin.markerIndex] = nil; v:setADAddOn(false); v:setADAddOn(true)")
    start(game)
    plan(game)
    check(game.ev("v.ad.stateModule.second == barnPin"),
          "ROBOT-018 a pin the add-on set doesn't count as the player's pick: the earlier pick stays")
    game = new_game()
    robot(game, extra="MARKERS[silageBinPin.markerIndex] = nil; otherPick = addPin('Other pick', 498, 2)")
    start(game)
    plan(game)
    game.run("v:setADAddOn(false); v.ad.stateModule.second = otherPick; v:setADAddOn(true)")
    start(game)
    plan(game)
    check(game.ev("v.ad.stateModule.second == otherPick"), "ROBOT-018 a new pick by the player counts")


@test
def in_stock_never_buys():
    game = new_game()
    robot(game, extra="""
        siloTrigger.source.levels[FT.SILAGE] = 0
        store = newPlaceable({name = "Feed store", kind = "buy", x = 600, z = 0})
        newLoadTrigger({x = 600, z = 0, fillTypes = {[FT.SILAGE] = true}, placeable = store, name = "Feed store"})
        addPin("Store pin", 600, 3)
    """)
    start(game)
    plan(game)
    check(message(game) == ("Silage out of stock (robot's Silage bin at Cow barn, 8,000 l short). Next bin.", "WARN"),
          "ROBOT-020 In Stock: out of stock, never the store")
    check(planned(game) == ("HAY", 1000, "Dryer pin", "Hay bin"), "ROBOT-020 the run goes on to the next bin")


BUY = """
    siloTrigger.source.levels[FT.SILAGE] = 0
    store = newPlaceable({name = "Feed store", kind = "buy", x = 600, z = 0})
    storeTrigger = newLoadTrigger({x = 600, z = 0, fillTypes = {[FT.SILAGE] = true}, placeable = store, name = "Feed store",
        prices = {[FT.SILAGE] = 0.5}})
    storePin = addPin("Store pin", 600, 3)
    farStore = newPlaceable({name = "Far store", kind = "buy", x = 2000, z = 0})
    newLoadTrigger({x = 2000, z = 0, fillTypes = {[FT.SILAGE] = true}, placeable = farStore, name = "Far store",
        prices = {[FT.SILAGE] = 0.1}})
    addPin("Far store pin", 2000, 3)
    FARMS[1] = {money = 100000}
"""


@test
def buying():
    game = new_game()
    robot(game, mode=1, extra=BUY)
    start(game)
    plan(game)
    check(planned(game) == ("SILAGE", 8000, "Store pin", "Silage bin") and game.ev("spec.job.buying") is True,
          "ROBOT-030 $$$: the farm's buying station nearest the barn")
    check(game.ev("spec.job.price") == 0.5, "ROBOT-031 the station's own price")
    game = new_game()
    robot(game, mode=1, extra=BUY + "MARKERS[storePin.markerIndex] = nil; addPin('Lot pin', 640, 0)")
    start(game)
    plan(game)
    check(planned(game)[2] == "Lot pin", "ROBOT-030 no pin over its loading point: the nearest pin within 50 m")
    game = new_game()
    robot(game, mode=1, extra=BUY + "MARKERS[storePin.markerIndex] = nil; addPin('Lot pin', 651, 0); "
                                    "hayBin.fillLevel = 5000")
    start(game)
    plan(game)
    check(planned(game) is None and message(game) == (
        "Silage missing, cannot fill the robot's bin at Cow barn (8,000 l short).", "WARN"),
        "ROBOT-030 without a pin within 50 m the store isn't used")


@test
def buying_price():
    game = new_game()
    robot(game, mode=1, extra=BUY + """
        storeTrigger.source.fillTypePrices = nil
        storeTrigger.source.fillTypePricesScale = {[FT.SILAGE] = 0.9}
        storeTrigger.source.getEffectiveFillTypePrice = nil
        FILL_TYPES[FT.SILAGE].pricePerLiter = 0.8
        EconomyManager.multiplier[FT.SILAGE] = 1.5
    """)
    start(game)
    plan(game)
    check(abs(game.ev("spec.job.price") - 0.8 * 1.5 * 0.9) < 1e-9,
          "ROBOT-031 no station price: the feed's price x the market multiplier x the station's scale")
    game = new_game()
    robot(game, mode=1, extra=BUY + """
        storeTrigger.source.fillTypePrices = {[FT.HAY] = 2}
        FILL_TYPES[FT.SILAGE].pricePerLiter = 0.8
    """)
    start(game)
    plan(game)
    check(abs(game.ev("spec.job.price") - 0.8) < 1e-9, "ROBOT-031 a station without a price for the feed: the feed's")
    game = new_game()
    robot(game, mode=1, extra=BUY + "storeTrigger.source.fillTypePrices = {}; FILL_TYPES[FT.SILAGE].pricePerLiter = 0; "
                                    "FARMS[1].money = 10")
    start(game)
    plan(game)
    check(planned(game)[1] == 8000 and game.ev("spec.job.price") is None,
          "ROBOT-031 an unknown price doesn't limit the load")


@test
def buying_with_the_farms_money():
    game = new_game()
    robot(game, mode=1, extra=BUY + "FARMS[1].money = 1000")
    start(game)
    plan(game)
    check(planned(game)[1] == 2000, "ROBOT-032 the money pays for 2,000 l at 0.50")
    game = new_game()
    robot(game, mode=1, extra=BUY + "v.units[1].capacity = 6000")
    start(game)
    plan(game)
    check(planned(game)[1] == 6000, "ROBOT-032 no more than the vehicle holds")
    game = new_game()
    robot(game, mode=1, extra=BUY + "FARMS[1].money = 74; hayBin.fillLevel = 5000")  # 148 l, under the 150 l trip
    start(game)
    plan(game)
    check(planned(game) is None and message(game) == (
        "Silage missing, cannot fill the robot's bin at Cow barn (8,000 l short) (not enough money on the farm to buy "
        "it).", "WARN"), "ROBOT-032 not enough money for the smallest trip")
    game = new_game()
    robot(game, mode=1, extra=BUY + "FARMS[1].money = 75")
    start(game)
    plan(game)
    check(planned(game)[1] == 150, "ROBOT-032 enough money for 150 l")


@test
def bought_message():
    game = new_game()
    robot(game, mode=1, extra=BUY)
    start(game)
    plan(game)
    game.run("lt = newTask('load', v); v.units[1].fillType = FT.SILAGE; v.units[1].fillLevel = 8000; atPickup(v, lt)")
    check(message(game) == ("bought 8,000 l of Silage for $4,000 ($4,000 this run, Cow barn).", "INFO"),
          "ROBOT-033 the liters bought times the price")
    check(game.ev("spec.robotRun.bought") == 8000 and game.ev("spec.robotRun.spentTotal") == 4000,
          "ROBOT-033 the run total")
    game.run("silageBin.fillLevel = 10000; v.units[1].fillLevel = 0; hayBin.fillLevel = 5000")
    plan(game)
    check(message(game, 2) == ("feeding robot at Cow barn done, 8,000 l bought for $4,000.", "INFO"),
          "ROBOT-050 the end message says what was bought")
    game = new_game()
    robot(game, mode=1, extra=BUY + "storeTrigger.source.fillTypePrices = {}; FILL_TYPES[FT.SILAGE].pricePerLiter = 0")
    start(game)
    plan(game)
    game.run("FARMS[1].money = 99000; lt = newTask('load', v); v.units[1].fillType = FT.SILAGE; "
             "v.units[1].fillLevel = 8000; atPickup(v, lt)")
    check(message(game) == ("bought 8,000 l of Silage for $1,000 ($1,000 this run, Cow barn).", "INFO"),
          "ROBOT-033 unknown price: the farm's money before less after")


@test
def no_store_either():
    game = new_game()
    robot(game, mode=1, extra="siloTrigger.source.levels[FT.SILAGE] = 0")
    start(game)
    plan(game)
    check(message(game) == ("Silage missing, cannot fill the robot's bin at Cow barn (8,000 l short).", "WARN"),
          "ROBOT-034 no buying station: warned")
    check(planned(game) == ("HAY", 1000, "Dryer pin", "Hay bin"), "ROBOT-034 the run goes on to the next bin")


TROUGH = """
    trough = newUnloadPoint({x = 503, z = 10, takes = {[FT.SILAGE] = true}, name = "Trough"})
    trailer = newTrailer(v, {units = {{fillType = FT.SILAGE, fillLevel = 500, capacity = 5000}}, over = trough})
"""


@test
def tips_only_into_the_robot():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    game.run(TROUGH + """
        tm = v.ad.trailerModule
        tm.offered = {name = "offer"}
        tm.siloTrigger = "set"
        r1 = AD.ADTrailerModule.lookForPossibleUnloadTrigger(tm, trailer)
        r2 = AD.ADTrailerModule.lookForPossibleUnloadTrigger(tm, trailer)
    """)
    check(game.ev("r1") is None and game.ev("tm.siloTrigger") is None,
          "ROBOT-040 another unload point is not offered to AutoDrive")
    check(game.g.countLogged("not tipping into 'Trough': it is not the robot's storage") == 1,
          "ROBOT-040 a log line per point")
    game.run("second = binPoint(silageBin); trailer.discharge.dischargeObject = silagePoint; "
             "r3 = AD.ADTrailerModule.lookForPossibleUnloadTrigger(tm, trailer)")
    check(game.ev("r3 ~= nil"), "ROBOT-040 the robot's bin is offered")
    game.run("trailer.discharge.dischargeObject = trough; tm.offered = {bunkerSiloArea = {}}; "
             "r4 = AD.ADTrailerModule.lookForPossibleUnloadTrigger(tm, trailer)")
    check(game.ev("r4 ~= nil"), "ROBOT-040 a bunker silo is left to AutoDrive")
    game.run("tm.offered = {}; trailer.units[1].fillType = FT.HAY; "
             "r5 = AD.ADTrailerModule.lookForPossibleUnloadTrigger(tm, trailer)")
    check(game.ev("r5 ~= nil"), "ROBOT-040 another fill type than the run's is left alone")


@test
def trailer_not_over_the_bin():
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    game.run(TROUGH + 'ut = newTask("unload", v); v.ad.drivePathModule.reached = true; ut:update(4999)')
    check(game.ev("v.stops") == 0, "ROBOT-041 not before 5 seconds")
    game.run("ut:update(1)")
    check(message(game) == ("the trailer is not at the robot's Silage tipping point at Silage bin. Move the 2nd target "
                            "pin so the trailer stops over it. Stopped.", "WARN"), "ROBOT-041 the warning")
    check(game.ev("v.stops") == 1 and game.ev("v:getIsADAddOnOn()") is False, "ROBOT-041 AutoDrive stops, button OFF")
    game = new_game()
    robot(game)
    start(game)
    plan(game)
    game.run(TROUGH + 'trailer.discharge.dischargeObject = silagePoint; ut = newTask("unload", v); '
             "v.ad.drivePathModule.reached = true; ut:update(6000)")
    check(game.ev("v.stops") == 0, "ROBOT-041 over the bin's tipping point it tips")


@test
def starting_with_feed_on_board():
    game = new_game()
    robot(game, extra="""
        hayBin.fillLevel = 3000
        robot.unloadingSpots[4] = {fillTypes = {FT.HAY}, capacity = 5000, fillLevel = 1000,
            spots = {{unloadTrigger = newUnloadPoint({x = 505, z = 40, takes = {[FT.HAY] = true}, hidden = true})}}}
        hay2Pin = addPin("Hay bin 2", 505, 42)
        b2, r2 = newRobotBarn({name = "Far barn", x = 900, z = 0, bins = {{fillTypes = {FT.HAY}, capacity = 5000,
            fillLevel = 0, points = {{905, 0}}}}})
        addPin("Far hay", 905, 2)
        setTargets(v, dryerPin, barnPin)
        v.units[1].fillType = FT.HAY; v.units[1].fillLevel = 300
    """)
    start(game)
    plan(game, "unload")
    check(game.ev("spec.deliver.bin == robot.unloadingSpots[4]") and game.ev("task.destinationID == hay2Pin.id"),
          "ROBOT-042 feed on board goes to the emptiest bin of the picked barn that takes it, at its pin")
    game.run("spec.deliver = nil; robot.unloadingSpots[4].fillLevel = 4500")
    plan(game, "unload")
    check(game.ev("spec.deliver.bin == hayBin") and game.ev("task.destinationID == hayBinPin.id"),
          "ROBOT-042 the emptiest: now the first hay bin (60 % before 90 %)")
    game = new_game()
    robot(game, extra="setTargets(v, dryerPin, barnPin); v.units[1].fillType = FT.HAY; v.units[1].fillLevel = 300; "
                      "MARKERS[hayBinPin.markerIndex] = nil")
    start(game)
    plan(game, "unload")
    check(game.ev("spec.deliver.bin == hayBin") and game.ev("task.destinationID == barnPin.id"),
          "ROBOT-042 without a bin pin: the pin the player picked the barn with")


@test
def run_done():
    game = new_game()
    robot(game, extra="silageBin.fillLevel = 9900; hayBin.fillLevel = 4900")
    start(game)
    plan(game)
    check(message(game) == ("feeding robot at Cow barn done.", "INFO") and game.ev("task.kind") == "stop",
          "ROBOT-050 every bin full: done")
    check(game.ev("v:getIsADAddOnOn()") is False, "ROBOT-050 the button switches OFF")


NO_POINTS = "silageBin.spots = {}; hayBin.spots = {}; robot.unloadingSpots[3].spots = {}; "


@test
def without_tipping_points():
    game = new_game()
    robot(game, extra=NO_POINTS + "setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.SILAGE")
    start(game)
    plan(game)
    check(planned(game) == ("SILAGE", 8000, "Silo pin", "Barn pin"),
          "ROBOT-060 no tipping point: the targets set by hand, the 2nd topped off with the selected feed")
    check(game.logged("no tipping point found on the robot at 'Cow barn', using the targets set by hand") is not None,
          "ROBOT-060 log")
    game = new_game()
    robot(game, extra=NO_POINTS + "v.ad.stateModule.fillType = FT.SILAGE")
    start(game)
    plan(game)
    check(message(game) == ("no AutoDrive target leads over a feeding robot tipping point at Barn pin. Set the 1st "
                            "target by hand. Stopped.", "WARN") and game.ev("task.kind") == "stop",
          "ROBOT-060 a 1st target the add-on filled in: warned, the run stops")


@test
def without_tipping_points_needs_a_feed():
    for ft in ("0", "FT.ROUNDBALE", "FT.GOATMILK"):
        game = new_game()
        robot(game, extra=NO_POINTS + f"setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = {ft}")
        start(game)
        plan(game)
        plan(game)
        check(game.g.countMessaged("no robot barn found; select the feed to top off the 2nd target with.") == 1
              and game.ev("task.kind") == "load", f"ROBOT-061 fill type {ft}: warned once, normal AutoDrive")
    game = new_game()
    robot(game, extra=NO_POINTS + "setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.MINERAL_FEED")
    start(game)
    plan(game)
    plan(game)
    check(game.g.countMessaged("mineral feed is left to normal AutoDrive.") == 1 and game.ev("spec.job") is None,
          "ROBOT-061 mineral feed: warned once, normal AutoDrive")


@test
def without_tipping_points_top_off():
    game = new_game()
    robot(game, extra=NO_POINTS + "setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.SILAGE; "
                                  "silageBin.fillLevel = 9851")
    start(game)
    plan(game)
    check(message(game) == ("Barn pin is full of Silage. Done.", "INFO"), "ROBOT-062 the bin's room under 150 l: done")
    game = new_game()
    robot(game, extra=NO_POINTS + "setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.SILAGE; "
                                  "siloTrigger.source.levels[FT.SILAGE] = 149")
    start(game)
    plan(game)
    check(message(game) == ("Silage missing, cannot fill Barn pin (8,000 l short).", "WARN")
          and game.ev("task.kind") == "stop", "ROBOT-062 too little at the source: missing, the run stops")
    game = new_game()
    robot(game, extra=NO_POINTS + """
        setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.FORAGE
        siloTrigger.source.levels[FT.FORAGE] = 100
        seller = newUnloadPoint({x = 502, z = 0, takes = {[FT.FORAGE] = true}, free = math.huge, name = "Seller"})
    """)
    start(game)
    plan(game)
    check(message(game) == ("no Forage left at Silo pin. Done.", "INFO"),
          "ROBOT-062 no robot bin for the feed: the unload point at the 2nd target; no limit there: done")
    game = new_game()
    robot(game, extra=NO_POINTS + """
        setTargets(v, siloPin, barnPin); v.ad.stateModule.fillType = FT.FORAGE
        siloTrigger.source.levels[FT.FORAGE] = 10000
        trough = newUnloadPoint({x = 502, z = 0, takes = {[FT.FORAGE] = true}, free = 700, name = "Trough"})
    """)
    start(game)
    plan(game)
    check(planned(game) == ("FORAGE", 700, "Silo pin", "Barn pin") and game.ev("spec.deliver.destination == trough"),
          "ROBOT-062 the unload point's room")
