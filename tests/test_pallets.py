"""Barn pallets: a barn's milk put out on pallets (docs/specs/trips.md TRIP-070..073), and barns as storages in
Auto. Prod. Refill (docs/specs/prod.md PROD-020)."""
from harness import check, new_game, test

# Farm 1's "Goat barn" puts goat milk out on pallets along a spawn line from (300, 10) to (320, 10). Counted: pallet A
# (5,000 l) on the line and pallet B (3,000 l) 2 m off it. Not counted: a pallet 10 m off the line, another farm's,
# one loaded on a trailer, one without a fill point and a cow milk pallet. Pin "Goat pallets" (310, 14) is the 1st
# target, the dairy's unload point by pin "Dairy" (600, 0) the 2nd; a 10,000 l tanker, farm 1.
PALLETS = """
    goatBarn = newPalletBarn({name = "Goat barn", x = 300, z = 0, places = {{300, 10, 320, 10}}})
    palletA = newPallet({x = 305, z = 10, level = 5000})
    palletB = newPallet({x = 310, z = 12, level = 3000})
    farPallet = newPallet({x = 310, z = 20, level = 4000})
    otherFarm = newPallet({x = 306, z = 10, level = 5000, farm = 2})
    onTrailer = newPallet({x = 307, z = 10, level = 5000, mountedOn = {}})
    noPump = newPallet({x = 308, z = 10, level = 5000, pump = false})
    cowMilk = newPallet({x = 309, z = 10, level = 5000, fillType = "MILK"})
    palletPin = addPin("Goat pallets", 310, 14)
    dairyPin = addPin("Dairy", 600, 0)
    dairy = newUnloadPoint({x = 602, z = 0, takes = {[FT.GOATMILK] = true, [FT.MILK] = true}, free = 20000, name = "Dairy"})
    v = newVehicle({name = "Tanker", x = 310, z = 14, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
    setTargets(v, palletPin, dairyPin)
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
"""


def milk_run(game, extra=""):
    """The PALLETS scene in Milk Transport, button ON, the pickup trip planned."""
    game.run(PALLETS + extra + "\nv:setADAddOnMode(2); v:setADAddOn(true); task = nextTask(v, 'load'); lt = newTask('load', v)")


@test
def what_counts_at_a_barn():
    game = new_game()
    game.run(PALLETS + """
        otherBarn = newPalletBarn({name = "Neighbor's barn", farm = 2, x = 0, z = 0, places = {{0, 10, 20, 10}}})
        strawBarn = newPalletBarn({name = "Straw barn", fillType = "STRAW", x = 0, z = 0, places = {{0, 10, 20, 10}}})
        goat = ADAddOn.getPalletSources(FT.GOATMILK, 1)
        goatLevel = ADAddOn.getPalletLevel(goat[1], 1)
        goatLevels = goat[1].source:getAllFillLevels(1)
    """)
    check(len(game.ev("goat")) == 1 and game.ev("goat[1].source.owningPlaceable == goatBarn"),
          "TRIP-070 the farm's barn whose pallet spawner puts goat milk out is a source; another farm's barn is not")
    check(game.ev("goatLevel") == 8000 and game.ev("goatLevels[FT.GOATMILK]") == 8000,
          "TRIP-070 its level: the farm's own goat milk pallets with a fill point within 5 m of the spawn line, "
          "none loaded on a vehicle, no other milk")
    check(len(game.ev("ADAddOn.getPalletSources(FT.STRAW, 1)")) == 0,
          "TRIP-070 other pallet goods are left to AutoDrive and autoload trailers")
    game.run("palletB.isDeleted = true")
    check(game.ev("ADAddOn.getPalletLevel(goat[1], 1)") == 5000, "TRIP-070 a pallet that went away no longer counts")
    check(game.ev("ADAddOn.getPalletSources(FT.GOATMILK, 1)[1] == goat[1]"), "TRIP-070 the same source every time")


@test
def found_like_a_loading_point():
    game = new_game()
    game.run(PALLETS + """
        found = ADAddOn.findSource(v, palletPin.id, FT.GOATMILK, 1)
        farPin = addPin("Far pin", 310, 60)
        notFound = ADAddOn.findSource(v, farPin.id, FT.GOATMILK, 1)
        stock = ADAddOn.getFeedSources(FT.GOATMILK, 1, true)
        robotStock = ADAddOn.getFeedSources(FT.GOATMILK, 1)
    """)
    check(game.ev("found ~= nil and found.isPalletSource") and game.ev("ADAddOn.nameOf(found)") == "Goat barn",
          "TRIP-071 at the 1st target the barn's pallets are the source, named by the barn")
    check(game.ev("notFound") is None, "TRIP-071 not past the train's length plus 30 m from the nearest spawn place")
    check(len(game.ev("stock")) == 1 and game.ev("stock[1].kind") == "pallets" and game.ev("stock[1].level") == 8000
          and game.ev("stock[1].placeable == goatBarn"), "TRIP-071 in the farm's storages for Auto. Prod. Refill")
    check(len(game.ev("robotStock")) == 0, "TRIP-071 not for the Fill Robot modes (ROBOT-013)")
    check(game.ev("found.x") == 310 and game.ev("found.z") == 10, "TRIP-071 its loading point: the middle of the spawn places")


@test
def milk_transport_from_pallets():
    game = new_game()
    milk_run(game)
    check(game.ev("FILL_TYPES[spec.job.fillType].name") == "GOATMILK" and game.ev("spec.job.loadTarget") == 8000
          and game.ev("spec.job.source.isPalletSource"), "MILK-003 Milk Transport plans the goat milk on the barn's pallets")


@test
def pumping_at_the_pickup():
    game = new_game()
    milk_run(game)
    game.run("lt:update(16)")
    check(game.ev("lt.superCalls") == 1 and game.ev("v.units[1].fillLevel") == 0,
          "TRIP-072 not at the pickup yet: AutoDrive drives on")
    game.run("atPickup(v, lt, 1000)")
    check(game.ev("v.ad.specialDrivingModule.holds") == 1 and game.ev("v.ad.specialDrivingModule.updates") == 1
          and game.ev("lt.superCalls") == 1, "TRIP-072 at the pickup the vehicle stands still, AutoDrive doesn't load")
    check(game.ev("v.units[1].fillLevel") == 150 and game.ev("palletB.units[1].fillLevel") == 2850
          and game.ev("palletA.units[1].fillLevel") == 5000,
          "TRIP-072 the emptiest pallet first, at 150 l/s when it has no rate of its own")
    check(game.ev("v.fillCalls[1].toolType") == "trigger" and game.ev("v.fillCalls[1].farmId") == 1
          and game.ev("palletB.fillCalls[1].delta") == -150, "TRIP-072 the same amount comes off the pallet")
    game.run("atPickup(v, lt, 100000)")
    check(game.ev("palletB.isDeleted") is True and game.ev("v.units[1].fillLevel") == 3000,
          "TRIP-072 one pallet at a time; the empty pallet goes away")
    check(game.ev("lt.finishedCalls") is None, "TRIP-073 not done yet")
    game.run("atPickup(v, lt, 100000)")
    check(game.ev("v.units[1].fillLevel") == 8000 and game.ev("palletA.isDeleted") is True,
          "TRIP-072 then the next pallet")
    check(game.ev("lt.finishedCalls") == 1, "TRIP-073 the planned amount on board: it leaves")
    check(game.logged("Tanker: leaving the barn pallets with 8000 l GOATMILK (planned 8000)") is not None
          and game.ev("goatBarn.palletInfoUpdates") == 1, "TRIP-073 log and the barn's pallet display")
    for name in ("otherFarm", "onTrailer", "noPump", "cowMilk"):
        check(game.ev(f"{name}.units[1].fillLevel") == 5000, f"TRIP-070 {name} untouched")
    check(game.ev("farPallet.units[1].fillLevel") == 4000, "TRIP-070 farPallet untouched")


@test
def pallet_rate_and_fill_units():
    game = new_game()
    milk_run(game, """
        palletB.spec_fillTriggerVehicle.litersPerSecond = 200
        v.units[2] = {fillType = FT.WHEAT, fillLevel = 100, capacity = 5000}
        v.units[1], v.units[2] = v.units[2], v.units[1]
    """)
    game.run("atPickup(v, lt, 1000)")
    check(game.ev("v.units[2].fillLevel") == 200 and game.ev("v.units[1].fillLevel") == 100,
          "TRIP-072 the pallet's own rate, only into a fill unit that takes it")


@test
def leaving_without_milk():
    game = new_game()
    milk_run(game)
    game.run("palletA.isDeleted = true; palletB.isDeleted = true; atPickup(v, lt, 1000)")
    check(game.ev("lt.finishedCalls") is None, "TRIP-073 nothing pumped for 1 s: it still waits")
    game.run("atPickup(v, lt, 1000)")
    check(game.ev("lt.finishedCalls") == 1, "TRIP-073 nothing pumped for 2 seconds: it leaves")
    check(game.logged("Tanker: leaving the barn pallets with 0 l GOATMILK (planned 8000)") is not None, "TRIP-073 log")


@test
def production_refill_from_barns():
    game = new_game()
    game.run(PALLETS + """
        cowBarn = newPlaceable({name = "Cow barn", kind = "husbandry", x = 0, z = 0})
        cowTank = newLoadTrigger({x = 0, z = 0, levels = {[FT.MILK] = 6000}, placeable = cowBarn, fillTypes = {[FT.MILK] = true}})
        cowPin = addPin("Cow pin", 0, 3)
        factoryPin = addPin("Factory pin", 900, 0)
        factory, pp = newProduction({name = "Cheese dairy", x = 900, z = 0, inputs = {
            [FT.MILK] = {level = 0, capacity = 20000}, [FT.GOATMILK] = {level = 0, capacity = 20000}}, points = {{905, 5}}})
        t = newVehicle({name = "Milk truck", x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t, nil, factoryPin)
        t:setADAddOnMode(7); t:setADAddOn(true)
        t.ad.stateModule.active = true
        tspec = t[ADAddOnSpec.SPEC_TABLE_NAME]
        mode = newMode(t)
        AD.PickupAndDeliverMode.start(mode)
        nextTask(t, 'load', mode)
        first = {FILL_TYPES[tspec.job.fillType].name, tspec.job.loadTarget, t.ad.stateModule.first.name}
        pp.storage.fillLevels[FT.MILK] = 20000
        nextTask(t, 'load', mode)
        second = {FILL_TYPES[tspec.job.fillType].name, tspec.job.loadTarget, t.ad.stateModule.first.name}
    """)
    check(list(game.ev("first").values()) == ["MILK", 6000, "Cow pin"],
          f"PROD-020 an animal barn's loading point is a storage: {list(game.ev('first').values())}")
    check(list(game.ev("second").values()) == ["GOATMILK", 8000, "Goat pallets"]
          and game.ev("tspec.job.source.isPalletSource"),
          f"PROD-020 a barn's milk pallets too: {list(game.ev('second').values())}")
    check(game.logged("this trip 6000 l from 'Cow barn' (barn)") is not None
          and game.logged("this trip 8000 l from 'Goat barn' (pallets)") is not None, "PROD-022 log")


@test
def production_refill_from_a_manure_heap():
    game = new_game()
    game.run("""
        heap = newPlaceable({name = "Manure Heap", kind = "heap", x = 0, z = 0})
        heapPoint = newLoadTrigger({x = 0, z = 0, levels = {[FT.MANURE] = 3000000}, placeable = heap})
        otherHeap = newPlaceable({name = "Neighbor's heap", kind = "heap", farm = 2, x = 50, z = 0})
        newLoadTrigger({x = 50, z = 0, levels = {[FT.MANURE] = 9000000}, placeable = otherHeap})
        heapPin = addPin("Heap pin", 0, 3)
        bgaPin = addPin("BGA pin", 900, 0)
        bga, pp = newProduction({name = "BGA Nord", x = 900, z = 0, inputs = {
            [FT.MANURE] = {level = 0, capacity = 2500000}}, points = {{905, 5}}})
        t = newVehicle({name = "Agro-Truck", x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 120000}}})
        setTargets(t, nil, bgaPin)
        t:setADAddOnMode(7); t:setADAddOn(true)
        t.ad.stateModule.active = true
        tspec = t[ADAddOnSpec.SPEC_TABLE_NAME]
        mode = newMode(t)
        AD.PickupAndDeliverMode.start(mode)
        nextTask(t, 'load', mode)
        robotStock = ADAddOn.getFeedSources(FT.MANURE, 1)
    """)
    check(game.ev("FILL_TYPES[tspec.job.fillType].name") == "MANURE" and game.ev("tspec.job.loadTarget") == 120000
          and game.ev("t.ad.stateModule.first.name") == "Heap pin",
          "PROD-020 the farm's manure heap is a storage (another farm's is not)")
    check(game.logged("this trip 120000 l from 'Manure Heap' (heap)") is not None, "PROD-022 log")
    check(len(game.ev("robotStock")) == 0, "ROBOT-013 the Fill Robot modes still leave manure heaps out")
