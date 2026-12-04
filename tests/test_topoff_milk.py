"""Top It Off (docs/specs/topoff.md, TOP) and Milk Transport (docs/specs/milk.md, MILK)."""
from harness import check, new_game, test
from scenes import load, topoff


def plan(game, kind="load"):
    game.run(f'task, mode = nextTask(v, "{kind}")')


def job(game):
    return game.ev("spec.job ~= nil and spec.job.loadTarget or nil")


@test
def top_off_needs_a_fill_type():
    for ft in ("0", "FT.ROUNDBALE", "FT.SQUAREBALE_WHEAT"):
        game = new_game()
        topoff(game)
        game.run(f"v.ad.stateModule.fillType = {ft}")
        plan(game)
        plan(game)
        check(game.g.countMessaged("select the fill type to top off Tip with.") == 1 and job(game) is None
              and game.ev("task.kind") == "load", f"TOP-001 fill type {ft}: warned once, normal AutoDrive")
    game = new_game()
    topoff(game)
    game.run("FILL_TYPES[FT.SILAGE].isBaleType = true; tip.takes[FT.SILAGE] = true; "
             "source.source.levels[FT.SILAGE] = 30000; v.ad.stateModule.fillType = FT.SILAGE")
    plan(game)
    check(job(game) == 8000 and game.ev("spec.job.fillType == FT.SILAGE"), "TOP-001 silage (it can be baled) is fine")


@test
def the_tip():
    game = new_game()
    topoff(game)
    game.run("""
        barn, robot = newRobotBarn({name = "Robot barn", x = 201, z = 5, bins = {{fillTypes = {FT.WHEAT}, capacity = 9000,
            fillLevel = 0, points = {{201, 0}}}}})
    """)
    plan(game)
    check(game.ev("spec.deliver.destination == tip") and not game.ev("spec.deliver.strict"),
          "TOP-002 the tip at the 2nd target, never the feeding robot next to it")
    game = new_game()
    topoff(game)
    game.run("g_currentMission.nodeToObject[tip.exactFillRootNode] = nil")
    plan(game)
    plan(game)
    check(game.g.countMessaged("nothing that takes Wheat found at Tip, driving as normal AutoDrive.") == 1
          and job(game) is None and game.ev("task.kind") == "load", "TOP-002 no tip: warned once, normal AutoDrive")


@test
def each_load_is_what_the_tip_takes():
    game = new_game()
    topoff(game)
    plan(game)
    check(job(game) == 8000, "TOP-003 the tip's room (8,000 l)")
    game = new_game()
    topoff(game)
    game.run("source.source.levels[FT.WHEAT] = 3000")
    load(game, 500)
    plan(game)
    check(job(game) == 3500, "TOP-003 no more than the source has, with what is on board")
    game = new_game()
    topoff(game)
    game.run("tip.free = 20000")
    plan(game)
    check(job(game) == 10000, "TOP-003 no more than the vehicle holds")
    game = new_game()
    topoff(game)
    game.run("siloPlace.spec_buyingStation = {}; source.source.levels[FT.WHEAT] = 100")
    plan(game)
    check(job(game) == 8000, "TOP-003 a buying station doesn't limit it")
    game = new_game()
    topoff(game)
    game.run("NODES[source.triggerNode].gone = true")
    plan(game)
    check(job(game) == 8000, "TOP-003 no source found doesn't limit it")


@test
def done_when_the_tip_is_full():
    for free, done in ((4999, True), (5000, False)):  # 5 % of the tip's 100,000 l
        game = new_game()
        topoff(game)
        game.run(f"tip.free = {free}")
        plan(game)
        check((game.messaged("ADAddOn - Truck: Tip is full of Wheat. Done.") is not None) == done
              and (game.ev("task.kind") == "stop") == done, f"TOP-004 {free} l room in a 100,000 l tip: done {done}")
    for free, done in ((149, True), (150, False)):  # tip size unknown: 1.5 % of the 10,000 l truck
        game = new_game()
        topoff(game)
        game.run(f"tip.free = {free}; tipTarget.targetStorages = nil")
        plan(game)
        check((game.messaged("Tip is full of Wheat. Done.") is not None) == done,
              f"TOP-004 {free} l room, tip size unknown: done {done}")


@test
def out_of_the_source():
    cases = [("10000", 249, 0, True), ("10000", 250, 0, False), ("10000", 100, 150, False), ("200", 199, 0, True),
             ("200", 200, 0, False)]
    for capacity, level, on_board, out in cases:
        game = new_game()
        topoff(game)
        game.run(f"v.units[1].capacity = {capacity}; source.source.levels[FT.WHEAT] = {level}")
        if on_board:
            load(game, on_board)
        plan(game)
        message = game.ev("messages[1]")
        got = message is not None and message.text == "ADAddOn - Truck: Out of Wheat at Silo." and message.type == "WARN"
        check(got == out and (game.ev("task.kind") == "stop") == out and (job(game) is None) == out,
              f"TOP-005 a {capacity} l truck, {level} l at the source and {on_board} on board: out {out}")


@test
def vehicle_that_cannot_carry_it():
    game = new_game()
    topoff(game)
    game.run("v.units[1].supports = {[FT.BARLEY] = true}")
    plan(game)
    plan(game)
    check(game.g.countMessaged("this vehicle can't carry Wheat, driving as normal AutoDrive.") == 1
          and job(game) is None and game.ev("task.kind") == "load", "TOP-006 warned once, normal AutoDrive")


@test
def overfill_detected():
    game = new_game()
    topoff(game)
    game.run('ut = newTask("unload", v); v.ad.drivePathModule.reached = true; '
             "spec.deliver = {fillType = FT.WHEAT, destination = tip}; tip.free = 0.5")
    load(game, 800)
    game.run("ut:update(4999)")
    check(game.ev("v.stops") == 0, "TOP-030 not before 5 seconds")
    game.run("ut:update(1)")
    m = game.ev("messages[1]")
    check(m is not None and m.text == "ADAddOn - Truck: Overfill detected." and m.type == "WARN",
          "TOP-030 the warning 'Overfill detected.'")
    check(game.ev("v.stops") == 1 and game.ev("v:getIsADAddOnOn()") is False and len(game.ev("messages")) == 1,
          "TOP-030 AutoDrive stops, the button switches OFF, no other message")


MILK = """
    barnPin = addPin("Barn", 0, 0)
    dairyPin = addPin("Dairy", 200, 0)
    milkSource = newLoadTrigger({x = 2, z = 0, levels = {[FT.MILK] = 5000, [FT.BUFFALOMILK] = 0, [FT.GOATMILK] = 3000},
        name = "Cow barn"})
    dairyTarget = {name = "Dairy"}
    function dairyTarget:getName() return self.name end
    dairy = newUnloadPoint({x = 202, z = 0, takes = {[FT.MILK] = true, [FT.BUFFALOMILK] = true, [FT.GOATMILK] = true},
        free = 100000, target = dairyTarget})
    v = newVehicle({name = "Milk truck", units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
    setTargets(v, barnPin, dairyPin)
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
    v:setADAddOnMode(2); v:setADAddOn(true)
"""


@test
def milk_types():
    game = new_game()
    types = list(game.ev("ADAddOn.getMilkFillTypes()").values())
    check(types == [game.ev("FT.MILK"), game.ev("FT.BUFFALOMILK"), game.ev("FT.GOATMILK")],
          f"MILK-001 every fill type with MILK in its name, by number: {types}")
    check(game.ev("ADAddOn.isMilk(FT.GOATMILK)") and not game.ev("ADAddOn.isMilk(FT.WHEAT)"), "MILK-001 isMilk")


@test
def milk_order():
    game = new_game()
    game.run(MILK)
    plan(game)
    check(game.ev("spec.job.fillType == FT.MILK"), "MILK-002 by number: cow milk first (buffalo has none)")
    game = new_game()
    game.run(MILK + "v.ad.stateModule.fillType = FT.GOATMILK")
    plan(game)
    check(game.ev("spec.job.fillType == FT.GOATMILK"), "MILK-002 the type selected in AutoDrive before the rest")
    game = new_game()
    game.run(MILK + "v.ad.stateModule.fillType = FT.GOATMILK; v.units[1].fillType = FT.BUFFALOMILK; "
                    "v.units[1].fillLevel = 300; newTrailer(v, {units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})")
    plan(game)
    check(game.ev("spec.job.fillType == FT.BUFFALOMILK"), "MILK-002 the type on board first")


@test
def milk_trip():
    game = new_game()
    game.run(MILK)
    plan(game)
    check(job(game) == 5000 and game.ev("spec.deliver.destination == dairy"),
          "MILK-003 the barn's milk to the destination (5,000 l)")
    check(list(game.ev("v.ad.stateModule.selectedFillTypes").values()) == [game.ev("FT.MILK")],
          "MILK-003 one type per load")
    game = new_game()
    game.run(MILK + "milkSource.source.levels[FT.MILK] = 249")
    plan(game)
    check(game.ev("spec.job.fillType == FT.GOATMILK"), "MILK-003 under 250 l at the barn: no trip for that type")
    game = new_game()
    game.run(MILK + "milkSource.source.levels[FT.MILK] = 250; milkSource.source.levels[FT.GOATMILK] = 0")
    plan(game)
    check(job(game) == 250, "MILK-003 250 l is a trip")
    game = new_game()
    game.run(MILK + "v.units[1].capacity = 100; milkSource.source.levels[FT.MILK] = 100")
    plan(game)
    check(job(game) == 100, "MILK-003 a vehicle under 250 l: a full vehicle is enough")
    game = new_game()
    game.run(MILK + "dairy.free = 3000")
    plan(game)
    check(job(game) == 3000, "MILK-003 no more than the room")
    game = new_game()
    game.run(MILK + "dairyTarget.storages = {{getCapacity = function() return 100000 end}}; dairy.free = 4999")
    plan(game)
    check(job(game) is None and game.messaged("Dairy can't take any more Milk, milk left at Barn.") is not None,
          "MILK-003 room under the smallest trip (5 % of a 100,000 l dairy) is no trip")
    game = new_game()
    game.run(MILK + "dairyTarget.storages = {{getCapacity = function() return 100000 end}}; dairy.free = 5000")
    plan(game)
    check(job(game) == 5000, "MILK-003 5,000 l room is a trip")


@test
def milk_endings():
    game = new_game()
    game.run(MILK + "NODES[milkSource.triggerNode].gone = true")
    plan(game)
    plan(game)
    check(game.g.countMessaged("no milk found at Barn, driving as normal AutoDrive.") == 1
          and game.ev("task.kind") == "load", "MILK-004 no milk source: warned once, normal AutoDrive")
    game = new_game()
    game.run(MILK + "dairy.free = 0")
    plan(game)
    m = game.ev("messages[1]")
    check(m.text == "ADAddOn - Milk truck: Dairy can't take any more Milk, milk left at Barn." and m.type == "WARN"
          and game.ev("task.kind") == "stop", "MILK-005 milk left, no room: warned, the run stops")
    game = new_game()
    game.run(MILK + "park = addPin('Shed', 9, 9); v.ad.stateModule.park = park.markerIndex; "
                    "milkSource.source.levels[FT.MILK] = 100; milkSource.source.levels[FT.GOATMILK] = 249")
    plan(game)
    m = game.ev("messages[1]")
    check(m.text == "ADAddOn - Milk truck: all milk moved to Dairy. Done." and m.type == "INFO"
          and game.ev("task.kind") == "driveTo", "MILK-006 no milk left: done (and it parks)")


@test
def milk_never_to_a_robot():
    game = new_game()
    game.run(MILK.replace("v:setADAddOnMode(2)", """
        barn, robot = newRobotBarn({name = "Robot barn", x = 201, z = 5, bins = {{fillTypes = {FT.MILK}, capacity = 9000,
            fillLevel = 0, points = {{201, 0}}}}})
        v:setADAddOnMode(2)"""))
    plan(game)
    check(game.ev("spec.deliver.destination == dairy") and not game.ev("spec.deliver.strict") and job(game) == 5000,
          "MILK-007 the dairy at the 2nd target, never a feeding robot's bin that would take milk")
