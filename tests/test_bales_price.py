"""Bale Collection (docs/specs/bales.md, BALE) and best price (docs/specs/bestprice.md, PRICE)."""
from harness import check, new_game, test

BALER = """
    field = addPin("Field", 0, 0)
    yard = addPin("Yard", 300, 0)
    v = newVehicle({name = "Bale truck", farm = 3})
    setTargets(v, field, yard)
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
    sm = v.ad.stateModule
    canCollect = true
    function v:getCanStartCpBaleFinder() return canCollect end
    v.cpStartStopDriver = {}
    function newJob()
        local position = {setPosition = function(self, x, z) self.x, self.z = x, z end}
        local job = {position = position, valid = true, applied = 0}
        function job:getCpJobParameters() return {fieldPosition = self.position} end
        function job:applyCurrentState(vehicle, mission, farmId, isDirectStart)
            self.applied, self.appliedFarm = self.applied + 1, farmId
        end
        function job:setValues() self.valuesSet = true end
        function job:validate(b) return self.valid end
        return job
    end
    v.spec_cpAIBaleFinder = {cpJob = newJob(), cpJobStartAtLastWp = newJob()}
"""


def baler(game, on=True):
    game.run(BALER + "v:setADAddOnMode(3)" + ("; v:setADAddOn(true)" if on else ""))


@test
def helper_set_to_courseplay():
    game = new_game()
    baler(game)
    check(game.ev("sm.usedHelper") == game.ev("AD.ADStateModule.HELPER_CP") and game.ev("sm.startHelper") is True,
          "BALE-001 button ON: AutoDrive's helper is Courseplay, start helper on")
    game.run("v:setADAddOn(false)")
    check(game.ev("sm.usedHelper") == 1 and game.ev("sm.startHelper") is False,
          "BALE-002 button OFF: the helper settings are back")
    game.run("v:setADAddOn(true); v:setADAddOnMode(2)")
    check(game.ev("sm.usedHelper") == 1 and game.ev("sm.startHelper") is False,
          "BALE-002 another mode: the helper settings are back")
    game = new_game()
    game.run(BALER + "canCollect = false; v:setADAddOnMode(3); v:setADAddOn(true)")
    check(game.ev("sm.usedHelper") == 1 and game.ev("sm.startHelper") is False,
          "BALE-001 a vehicle Courseplay can't collect bales with keeps its helper")


@test
def bale_trips_are_not_planned():
    game = new_game()
    baler(game)
    game.run("sm.usedHelper = 1; task = nextTask(v, 'load')")
    check(game.ev("task.kind") == "load" and game.ev("spec.job") is None, "BALE-003 normal AutoDrive")
    check(game.ev("sm.usedHelper") == 2, "BALE-003 the helper made sure")
    game.run("v:setADAddOn(false)")
    check(game.ev("sm.usedHelper") == 1 and game.ev("sm.startHelper") is False,
          "BALE-001 the settings from before the first switch are kept, not the ones in between")
    game = new_game()
    game.run(BALER + "canCollect = false; v:setADAddOnMode(3); v:setADAddOn(true)")
    game.run("nextTask(v, 'load'); nextTask(v, 'load')")
    check(game.g.countMessaged("this vehicle can't collect bales with Courseplay, driving as normal AutoDrive.") == 1,
          "BALE-003 a vehicle Courseplay can't collect bales with: warned once")


@test
def field_position_for_courseplay():
    game = new_game()
    baler(game)
    game.run("newField(-100, -100, 100, 100, 7, 12.5, -3); AD.AutoDrive.passToExternalMod_CP(v)")
    for job in ("cpJob", "cpJobStartAtLastWp"):
        check(game.ev(f"v.spec_cpAIBaleFinder.{job}.position.x") == 12.5
              and game.ev(f"v.spec_cpAIBaleFinder.{job}.position.z") == -3,
              f"BALE-010 Courseplay's {job} gets the field's center")
    check(game.logged("Courseplay field position set to field 7 (12.5 -3.0)") is not None, "BALE-010 log")
    check(game.ev("AD.AutoDrive.cpPasses") == 1, "BALE-010 AutoDrive's hand-over still runs")
    game = new_game()
    baler(game)
    game.run("AD.AutoDrive.passToExternalMod_CP(v)")
    check(game.ev("v.spec_cpAIBaleFinder.cpJob.position.x") is None
          and game.logged("bale collection: no field at 0.0 0.0, Courseplay keeps its own field position") is not None,
          "BALE-010 no field there: Courseplay keeps its own")
    game = new_game()
    baler(game)
    game.run("v:setADAddOnMode(2); newField(-100, -100, 100, 100, 7, 12.5, -3); AD.AutoDrive.passToExternalMod_CP(v)")
    check(game.ev("v.spec_cpAIBaleFinder.cpJob.position.x") is None, "BALE-010 only in Bale Collection")


@test
def courseplay_starts_collecting():
    for fn in ("StartCP", "RestartCP"):
        game = new_game()
        baler(game)
        game.run(f"AD.AutoDrive:{fn}(v)")
        check(game.ev("#g_currentMission.aiSystem.started") == 1
              and game.ev("g_currentMission.aiSystem.started[1].job == v.spec_cpAIBaleFinder.cpJobStartAtLastWp")
              and game.ev("g_currentMission.aiSystem.started[1].farmId") == 3,
              f"BALE-011 {fn}: Courseplay's bale job is started for the vehicle's farm")
        check(game.ev("AD.AutoDrive.cpStarts") == 0, f"BALE-011 {fn}: no field work first")
        check(game.logged("bale collection: Courseplay started collecting bales") is not None, "BALE-011 log")
    game = new_game()
    baler(game)
    game.run("v.spec_cpAIBaleFinder.cpJobStartAtLastWp.valid = false; AD.AutoDrive:StartCP(v)")
    check(game.ev("AD.AutoDrive.cpStarts") == 1 and game.ev("#g_currentMission.aiSystem.started") == 0
          and len(game.ev("serverConnection.sent")) == 0,
          "BALE-011 a bale job that doesn't validate: AutoDrive's own start")
    game = new_game()
    baler(game)
    game.run("v:setADAddOnMode(2); AD.AutoDrive:StartCP(v)")
    check(game.ev("AD.AutoDrive.cpStarts") == 1, "BALE-011 only in Bale Collection")


def started_on_server(game, where):
    """The bale job was started by the server's AI system for the vehicle's farm (3), with no request sent."""
    job = "v.spec_cpAIBaleFinder.cpJobStartAtLastWp"
    check(game.ev(f"{job}.appliedFarm") == 3, f"BALE-012 {where}: the job's state is taken for the vehicle's farm")
    check(game.ev("#g_currentMission.aiSystem.started") == 1
          and game.ev(f"g_currentMission.aiSystem.started[1].job == {job}")
          and game.ev("g_currentMission.aiSystem.started[1].farmId") == 3,
          f"BALE-012 {where}: the server's AI system starts the bale job for the vehicle's farm")
    check(len(game.ev("serverConnection.sent")) == 0 and game.ev("AD.AutoDrive.cpStarts") == 0,
          f"BALE-012 {where}: no start request over the network, no field work first")


@test
def courseplay_starts_on_a_dedicated_server():
    # a dedicated server: no local player, no client, only the server
    for fn in ("StartCP", "RestartCP"):
        game = new_game(dedicated=True, setup="g_client = nil; "
                        "g_currentMission.playerSystem.getLocalPlayer = function(self) return nil end")
        baler(game)
        game.run(f"AD.AutoDrive:{fn}(v)")
        started_on_server(game, f"dedicated server, {fn}")


@test
def courseplay_starts_on_a_listen_host():
    # single player or the host of a listen server: server and client on one machine; the host player is on farm 1,
    # the vehicle belongs to farm 3 (a client's farm)
    game = new_game(setup="localFarm = 1")
    baler(game)
    game.run("AD.AutoDrive:StartCP(v)")
    started_on_server(game, "listen host")


@test
def courseplay_start_from_a_client():
    game = new_game(server=False, setup="localFarm = 1")
    game.run(BALER + "spec.mode = ADAddOnSpec.MODE_BALES; spec.isOn = true; AD.AutoDrive:StartCP(v)")
    job = "v.spec_cpAIBaleFinder.cpJobStartAtLastWp"
    sent = game.ev("serverConnection.sent[1]")
    check(game.ev(f"{job}.appliedFarm") == 3 and sent is not None and sent.kind == "AIJobStartRequestEvent"
          and game.ev(f"serverConnection.sent[1].job == {job}") and sent.farmId == 3
          and game.ev("#g_currentMission.aiSystem.started") == 0,
          "BALE-013 a client: a start request for the vehicle's farm goes to the server")
    game = new_game(server=False, setup="g_client = nil")
    game.run(BALER + "spec.mode = ADAddOnSpec.MODE_BALES; spec.isOn = true; AD.AutoDrive:StartCP(v)")
    check(game.ev("AD.AutoDrive.cpStarts") == 1 and game.ev(f"{job}.applied") == 0,
          "BALE-013 neither server nor client: AutoDrive's own start")


STRATEGY = """
    st = {vehicle = v, full = false, loaded = false, changing = false, baleLoader = true, wrongWrapTypeFound = false}
    function st:areBaleLoadersFull() return self.full end
    function st:hasBalesLoaded() return self.loaded end
    st.baleLoaderController = {isChangingBaleSize = function() return st.changing end}
"""


@test
def field_clear():
    cases = [("", True), ("st.wrongWrapTypeFound = true", False), ("st.full = true", False),
             ("st.loaded = true", False), ("st.loaded = true; st.changing = true", True),
             ("st.wrongWrapTypeFound = true; st.baleLoader = false", True)]
    for setup, clear in cases:
        game = new_game()
        baler(game)
        game.run(STRATEGY + setup + "; CP.AIDriveStrategyFindBales.finishJob(st)")
        m = game.ev("messages[1]")
        got = m is not None and m.text == "ADAddOn - Bale truck: no bales left on the field. Done." and m.type == "INFO"
        check(got == clear and (game.ev("v:getIsADAddOnOn()") is False) == clear,
              f"BALE-020 {setup or 'nothing loaded'}: field clear {clear}")
        check(game.ev("st.finished") == 1, "BALE-020 Courseplay's own job end still runs")
    game = new_game(server=False)
    baler(game)
    game.run(STRATEGY + "CP.AIDriveStrategyFindBales.finishJob(st)")
    check(len(game.ev("messages")) == 0, "BALE-020 only on the server")


@test
def parks_once_courseplay_lets_go():
    game = new_game()
    baler(game)
    game.run(STRATEGY + """
        shed = addPin("Shed", 50, 50); sm.park = shed.markerIndex
        cpOn = true
        function v:getIsCpActive() return cpOn end
        function v:getIsAIActive() return false end
        CP.AIDriveStrategyFindBales.finishJob(st)
        ADAddOn:update(16)
    """)
    check(len(game.ev("AD.ADInputManager.parks")) == 0, "BALE-021 not while Courseplay still has the vehicle")
    game.run("cpOn = false; ADAddOn:update(16)")
    park = game.ev("AD.ADInputManager.parks[1]")
    check(park is not None and game.ev("AD.ADInputManager.parks[1].vehicle == v") and park.farmId == 3,
          "BALE-021 then it parks (AutoDrive's park button)")
    for setup in ("g_currentMission.time = 60001", "v:setADAddOn(true)", "v.isDeleted = true"):
        game = new_game()
        baler(game)
        game.run(STRATEGY + "shed = addPin('Shed', 50, 50); sm.park = shed.markerIndex; "
                 "function v:getIsCpActive() return true end; CP.AIDriveStrategyFindBales.finishJob(st); "
                 + setup + "; ADAddOn:update(16); v.getIsCpActive = nil; v.isDeleted = false; ADAddOn:update(16)")
        check(len(game.ev("AD.ADInputManager.parks")) == 0, f"BALE-021 {setup}: it gives up")
    game = new_game()
    baler(game)
    game.run(STRATEGY + "shed = addPin('Shed', 50, 50); sm.park = shed.markerIndex; "
             "function v:getIsCpActive() return true end; CP.AIDriveStrategyFindBales.finishJob(st); "
             "g_currentMission.time = 60000; ADAddOn:update(16); v.getIsCpActive = nil; ADAddOn:update(16)")
    check(len(game.ev("AD.ADInputManager.parks")) == 1, "BALE-021 it still waits at 60 seconds")


PRICE = """
    factoryPin = addPin("Veggie factory", 0, 0)
    v = newVehicle({name = "Carrot truck", farm = 1})
    v.bestPrice = AD.ADBestPrice.ONE_STOP
    setTargets(v, nil, factoryPin)
    function station(x, farm, name)
        local p = nil
        if farm ~= nil then p = newPlaceable({name = name, farm = farm}) end
        local s = {x = x, z = 0, owningPlaceable = p}
        UNLOADING_STATIONS[#UNLOADING_STATIONS + 1] = s
        return s
    end
"""


def best_price(game):
    return game.ev("AD.ADBestPrice.getMode(v)")


@test
def best_price_rule():
    game = new_game()
    game.run(PRICE + "station(12, 1, 'Gemuesefabrik'); v:setADAddOn(true)")
    check(best_price(game) == 1, "PRICE-001 button ON at an own place: best price OFF")
    game.run("v:setADAddOn(false)")
    check(best_price(game) == 2, "PRICE-001 button OFF: AutoDrive's own setting")
    for setup, what in (("station(20, nil)", "a map selling point"), ("station(20, 2, 'Other farm')", "another farm's"),
                        ("station(20, 0, 'Farm 0')", "farm 0"),
                        ("station(30, 1, 'Own'); station(5, nil)", "a seller nearer than an own place")):
        game = new_game()
        game.run(PRICE + setup + "; v:setADAddOn(true)")
        check(best_price(game) == 2, f"PRICE-002 {what}: a seller, AutoDrive's own setting")
    game = new_game()
    game.run(PRICE + "station(5, 1, 'Own'); station(30, nil); v:setADAddOn(true)")
    check(best_price(game) == 1, "PRICE-002 the nearest station decides (own)")
    game = new_game()
    game.run(PRICE + "station(60, nil); v:setADAddOn(true)")
    check(best_price(game) == 2, "PRICE-002 a seller 60 m away still counts")


@test
def best_price_safe_side():
    for setup, what in (("station(61, nil)", "no station within 60 m"),
                        ("station(5, nil); setTargets(v, nil, nil)", "no 2nd target"),
                        ("station(5, nil); WAYPOINTS[factoryPin.id] = nil", "no waypoint")):
        game = new_game()
        game.run(PRICE + setup + "; v:setADAddOn(true)")
        check(best_price(game) == 1, f"PRICE-003 {what}: counts as own, best price OFF")


@test
def best_price_log():
    game = new_game()
    game.run(PRICE + "s = station(12, 1, 'Gemuesefabrik'); v:setADAddOn(true)")
    best_price(game)
    best_price(game)
    line = ("[ADAddOn] Carrot truck: best price: target 'Veggie factory' is own (Top It Off, best price off) "
            "('Gemuesefabrik', 12 m)")
    check(game.g.countLogged(line) == 1, "PRICE-004 the log says it once per target and answer")
    game.run("s.owningPlaceable.farmId = 2")
    best_price(game)
    best_price(game)
    check(game.g.countLogged("best price: target 'Veggie factory' is a seller (best price allowed) "
                             "('Gemuesefabrik', 12 m)") == 1, "PRICE-004 a new answer is logged once")
