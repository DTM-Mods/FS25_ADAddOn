"""The button and the mode (docs/specs/button.md, BTN): defaults, savegame, multiplayer."""
from harness import check, new_game, test

KEY = "vehicles.vehicle(?).FS25_ADAddOn.adAddOn"
RECORD_CALLBACKS = """
    calls = {}
    ADAddOnSpec.onSwitchedCallback = function(v, isOn) calls[#calls + 1] = "switched " .. tostring(isOn) end
    ADAddOnSpec.onModeChangedCallback = function(v, mode) calls[#calls + 1] = "mode " .. mode end
"""


@test
def defaults_and_modes():
    game = new_game()
    game.run("v = newVehicle()")
    check(game.ev("v:getIsADAddOnOn()") is False, "BTN-001 the button starts OFF")
    check(game.ev("v:getADAddOnMode()") == 1, "BTN-001 the mode starts as Fill Robot $$$ (1)")
    names = {i: game.ev(f"ADAddOn.MODE_NAMES[{i}]") for i in range(1, 8)}
    check(names == {1: "Fill Robot $$$", 2: "Milk Transport", 3: "Bale Collection", 4: "Top It Off",
                    5: "Fill Robot - In Stock", 6: "Refuel/Repair",
                    7: "Auto. Prod. Refill"}, f"BTN-002 the mode numbers: {names}")
    consts = [game.ev(f"ADAddOnSpec.{c}") for c in ("MODE_FILL_ROBOT", "MODE_MILK", "MODE_BALES", "MODE_TOP_OFF",
                                                    "MODE_FILL_ROBOT_STOCK", "MODE_REPAIR_REFILL", "MODE_PROD_REFILL",
                                                    "NUM_MODES")]
    check(consts == [1, 2, 3, 4, 5, 6, 7, 7], f"BTN-002 the mode constants: {consts}")
    robot = [i for i in range(0, 8) if game.ev(f"ADAddOnSpec.isFillRobotMode({i})")]
    check(robot == [1, 5], f"BTN-002 the Fill Robot modes are 1 and 5: {robot}")
    game.run(RECORD_CALLBACKS + "v:setADAddOn(true); v:setADAddOnMode(4)")
    check(game.ev("v:getIsADAddOnOn()") is True and game.ev("v:getADAddOnMode()") == 4,
          "BTN-003 setADAddOn / setADAddOnMode change what the getters return")


@test
def invalid_and_repeated_settings():
    game = new_game()
    game.run(RECORD_CALLBACKS + "v = newVehicle(); v:setADAddOnMode(3)")
    for bad in (0, 8, -1):
        game.run(f"v:setADAddOnMode({bad})")
        check(game.ev("v:getADAddOnMode()") == 1, f"BTN-004 mode {bad} becomes mode 1")
        game.run("v:setADAddOnMode(3)")
    before = (len(game.ev("broadcasts")), len(game.ev("calls")))
    game.run("v:setADAddOnMode(3); v:setADAddOn(false)")
    after = (len(game.ev("broadcasts")), len(game.ev("calls")))
    check(before == after, f"BTN-004 setting the same state again sends nothing and starts nothing: {before} {after}")


@test
def savegame():
    game = new_game()
    check(game.ev(f'schema["{KEY}#isOn"].kind') == "bool" and game.ev(f'schema["{KEY}#isOn"].default') is False,
          "BTN-010 #isOn is a bool, default false")
    check(game.ev(f'schema["{KEY}#mode"].kind') == "int" and game.ev(f'schema["{KEY}#mode"].default') == 1,
          "BTN-010 #mode is an int, default 1")
    game.run("""
        v = newVehicle(); v:setADAddOn(true); v:setADAddOnMode(4)
        xml = newXmlFile()
        ADAddOnSpec.saveToXMLFile(v, xml, "vehicles.vehicle(3).FS25_ADAddOn.adAddOn", {})
        loaded = newVehicle({savegame = {xmlFile = xml, key = "vehicles.vehicle(3)"}})
    """)
    check(game.ev('xml.values["vehicles.vehicle(3).FS25_ADAddOn.adAddOn#isOn"]') is True
          and game.ev('xml.values["vehicles.vehicle(3).FS25_ADAddOn.adAddOn#mode"]') == 4,
          "BTN-011 the button and the mode are saved under the vehicle's key")
    check(game.ev("loaded:getIsADAddOnOn()") is True and game.ev("loaded:getADAddOnMode()") == 4,
          "BTN-011 the button and the mode are read back")
    game.run("""
        bad = newVehicle({savegame = {key = "k", xmlFile = newXmlFile({["k.FS25_ADAddOn.adAddOn#isOn"] = true,
            ["k.FS25_ADAddOn.adAddOn#mode"] = 9})}})
        reset = newVehicle({savegame = {key = "vehicles.vehicle(3)", xmlFile = xml, resetVehicles = true}})
    """)
    check(game.ev("bad:getADAddOnMode()") == 1 and game.ev("bad:getIsADAddOnOn()") is True,
          "BTN-012 a saved mode outside 1 to 7 loads as mode 1")
    check(game.ev("reset:getIsADAddOnOn()") is False and game.ev("reset:getADAddOnMode()") == 1,
          "BTN-012 reset vehicles ignores the saved values")


@test
def joining_player_stream():
    server = new_game()
    client = new_game(server=False)
    server.run("v = newVehicle(); v:setADAddOn(true); v:setADAddOnMode(4); ADAddOnSpec.onWriteStream(v, 5, nil)")
    client.run("v = newVehicle(); ADAddOnSpec.onReadStream(v, 5, nil)")
    check(client.ev("v:getIsADAddOnOn()") is True and client.ev("v:getADAddOnMode()") == 4,
          "BTN-020 a joining player gets the button and the mode (bool, then 3 bits)")
    client.run("streamWriteBool(6, false); streamWriteUIntN(6, 0, 3); ADAddOnSpec.onReadStream(v, 6, nil)")
    check(client.ev("v:getADAddOnMode()") == 1 and client.ev("v:getIsADAddOnOn()") is False,
          "BTN-020 a mode 0 read from the stream becomes mode 1")


@test
def changes_reach_every_player():
    server = new_game()
    client = new_game(server=False)
    other = new_game(server=False)
    for g in (server, client, other):
        g.run(RECORD_CALLBACKS + "v = newVehicle()")
    # a change on the server: broadcast to every client
    server.run("v:setADAddOnMode(2)")
    b = server.ev("broadcasts[1]")
    check(len(server.ev("broadcasts")) == 1 and b.event.isOn is False and b.event.mode == 2 and b.ignore is None
          and server.ev("broadcasts[1].object == v"), "BTN-021 a server change is broadcast to every client")
    server.run("broadcasts[1].event:writeStream(11, nil)")
    client.run("e = ADAddOnEvent.emptyNew(); e:readStream(11, newConnection(true))")
    check(client.ev("v:getADAddOnMode()") == 2, "BTN-021 the client applies the server's change (vehicle, bool, 3 bits)")
    check(len(client.ev("serverConnection.sent")) == 0, "BTN-022 a received change is not sent on again")
    # a change on a client: to the server, which applies it and passes it to the others, not back
    client.run("v:setADAddOn(true)")
    sent = client.ev("serverConnection.sent")
    check(len(sent) == 1 and len(client.ev("broadcasts")) == 0, "BTN-021 a client's change goes to the server")
    client.run("serverConnection.sent[1]:writeStream(12, nil)")
    server.run("from = newConnection(false); e = ADAddOnEvent.emptyNew(); e:readStream(12, from)")
    check(server.ev("v:getIsADAddOnOn()") is True and server.ev("v:getADAddOnMode()") == 2,
          "BTN-021 the server applies the client's change")
    fwd = server.ev("broadcasts[2]")
    check(len(server.ev("broadcasts")) == 2 and server.ev("broadcasts[2].ignore == from") and fwd.sendLocal is False,
          "BTN-021 the server passes it on to every other client, not back to the sender")
    check(len(server.ev("broadcasts")) == 2, "BTN-022 the server applies it without a second broadcast")
    server.run("broadcasts[2].event:writeStream(13, nil)")
    other.run("e = ADAddOnEvent.emptyNew(); e:readStream(13, newConnection(true))")
    check(other.ev("v:getIsADAddOnOn()") is True, "BTN-021 the other client gets it")
    # only synchronized vehicles with the specialization
    other.run("v.synced = false; streamWriteNodeId(14, v.netId); streamWriteBool(14, false); streamWriteUIntN(14, 3, 3)"
              "; e = ADAddOnEvent.emptyNew(); e:readStream(14, newConnection(true))")
    check(other.ev("v:getIsADAddOnOn()") is True and other.ev("v:getADAddOnMode()") == 2,
          "BTN-022 a vehicle that isn't synchronized yet is left alone")
    other.run("w = newVehicle(); w[ADAddOnSpec.SPEC_TABLE_NAME] = nil; streamWriteNodeId(15, w.netId)"
              "; streamWriteBool(15, true); streamWriteUIntN(15, 3, 3)"
              "; e = ADAddOnEvent.emptyNew(); e:readStream(15, newConnection(true))")
    check(other.ev("w[ADAddOnSpec.SPEC_TABLE_NAME]") is None, "BTN-022 a vehicle without the specialization is left alone")


@test
def only_the_server_starts_work():
    server = new_game()
    server.run(RECORD_CALLBACKS + "v = newVehicle(); v:setADAddOn(true); v:setADAddOnMode(3); v:setADAddOn(false)")
    calls = list(server.ev("calls").values())
    check(calls == ["switched true", "mode 3", "switched false"],
          f"BTN-023 the server runs the switch handler for the button and the mode handler for a mode: {calls}")
    server.run("calls = {}; w = newVehicle(); streamWriteNodeId(21, w.netId); streamWriteBool(21, true)"
               "; streamWriteUIntN(21, 4, 3); e = ADAddOnEvent.emptyNew(); e:readStream(21, newConnection(false))")
    calls = list(server.ev("calls").values())
    check(calls == ["switched true"] and server.ev("w:getADAddOnMode()") == 4,
          f"BTN-023 a change of the button and the mode at once runs only the switch handler: {calls}")
    client = new_game(server=False)
    client.run(RECORD_CALLBACKS + "v = newVehicle(); v:setADAddOn(true); v:setADAddOnMode(3)")
    check(len(client.ev("calls")) == 0, "BTN-023 a client runs neither handler")
    check(client.ev("v:getIsADAddOnOn()") is True and client.ev("v:getADAddOnMode()") == 3,
          "BTN-023 a client still changes the state")
