"""A small stand-in for Farming Simulator 25 and AutoDrive Overdrive, enough to run ADAddOn's real scripts offline.

The three shipped scripts are loaded unchanged into Lua 5.1 (the lupa package) in the game's order:
scripts/ADAddOnRegister.lua and scripts/ADAddOn.lua from modDesc, scripts/ADAddOnSpec.lua through the specialization
manager (the file name ADAddOnRegister.lua registers). Underneath are stubs for the engine globals they touch and for
the parts of AutoDrive (FS25_AutoDrive) and Courseplay (FS25_Courseplay) they hook: the AutoDrive graph (pins, routes),
loading and unload points, feeding robot barns, vehicles with fill units, tasks, messages, drawing, network streams.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = ROOT.as_posix() + "/"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


def moddesc():
    return ET.parse(ROOT / "modDesc.xml").getroot()


def mod_order():
    """The scripts modDesc loads, in its order."""
    return [e.get("filename") for e in moddesc().iter("sourceFile")]


# ---------------------------------------------------------------------------------------------------------------
# Network streams: a shared Python list per stream id, typed, so a reader that reads in another order fails
# ---------------------------------------------------------------------------------------------------------------

STREAMS = {}


def _writer(kind, convert=lambda v: v):
    def write(sid, value, *extra):
        STREAMS.setdefault(int(sid), []).append((kind, convert(value)) + tuple(extra))
    return write


def _reader(kind):
    def read(sid, *extra):
        items = STREAMS[int(sid)]
        if not items:
            raise AssertionError(f"stream {sid}: read {kind} past the end")
        item = items.pop(0)
        if item[0] != kind or tuple(item[2:]) != tuple(extra):
            raise AssertionError(f"stream {sid}: read {kind}{extra} but {item} was written")
        return item[1]
    return read


STREAM_FUNCS = {
    "streamWriteBool": _writer("bool", bool), "streamReadBool": _reader("bool"),
    "streamWriteUIntN": _writer("uintN", int), "streamReadUIntN": _reader("uintN"),
    "streamWriteNodeId": _writer("node"), "streamReadNodeId": _reader("node"),
}


# ---------------------------------------------------------------------------------------------------------------
# The game, AutoDrive and Courseplay, as far as the scripts use them
# ---------------------------------------------------------------------------------------------------------------

GAME = r"""
-- log.txt ---------------------------------------------------------------------------------------------------------
logs = {}
Logging = {}
function Logging.info(s, ...) logs[#logs + 1] = string.format(s, ...) end
function Logging.warning(s, ...) logs[#logs + 1] = "WARNING " .. string.format(s, ...) end
function Logging.error(s, ...) logs[#logs + 1] = "ERROR " .. string.format(s, ...) end
function logged(pattern)
    for _, l in ipairs(logs) do if string.find(l, pattern, 1, true) then return l end end
    return nil
end
function countLogged(pattern)
    local n = 0
    for _, l in ipairs(logs) do if string.find(l, pattern, 1, true) then n = n + 1 end end
    return n
end

g_currentModName = "FS25_ADAddOn"
isServer = true

Utils = {
    overwrittenFunction = function(old, new) return function(self, ...) return new(self, old, ...) end end,
    appendedFunction = function(old, new)
        return function(...) if old ~= nil then old(...) end return new(...) end
    end,
    prependedFunction = function(old, new)
        return function(...) new(...) if old ~= nil then return old(...) end end
    end,
    getFilename = function(name, dir) return (dir or "") .. name end,
}
MathUtil = {vector2Length = function(x, z) return math.sqrt(x * x + z * z) end}

-- specializations and vehicle types -------------------------------------------------------------------------------
Drivable, Rideable, Motorized = {name = "drivable"}, {name = "rideable"}, {name = "motorized"}
SpecializationUtil = {}
function SpecializationUtil.hasSpecialization(spec, specs)
    for _, s in ipairs(specs) do if s == spec then return true end end
    return false
end
function SpecializationUtil.registerFunction(vt, name, fn) vt.functions[name] = fn end
function SpecializationUtil.registerEventListener(vt, name, spec) vt.listeners[#vt.listeners + 1] = {name = name, spec = spec} end
specializations = {}
g_specializationManager = {}
function g_specializationManager:getSpecializationByName(name) return specializations[name] end
function g_specializationManager:addSpecialization(name, className, filename, customEnv)
    specializations[name] = {name = name, className = className, filename = filename}
end
TypeManager = {validateTypes = function(self) self.validated = true end}
function newTypeManager(typeName, types)
    local tm = setmetatable({typeName = typeName, types = types, added = {}}, {__index = TypeManager})
    function tm:addSpecialization(typeName, specName)
        self.added[#self.added + 1] = typeName .. "=" .. specName
        self.types[typeName].specializationsByName[specName] = true
    end
    return tm
end
XMLValueType = {BOOL = "bool", INT = "int"}
schema = {}
Vehicle = {xmlSchemaSavegame = {register = function(self, kind, path, desc, default)
    schema[path] = {kind = kind, desc = desc, default = default}
end}}
function newXmlFile(values)
    local f = {values = values or {}}
    function f:getValue(key, default) local v = self.values[key] if v == nil then return default end return v end
    function f:setValue(key, value) self.values[key] = value end
    return f
end

-- classes, events, network -----------------------------------------------------------------------------------------
function Class(members, baseClass)
    members = members or {}
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    return {__index = members}
end
Event = {new = function(mt) return setmetatable({}, mt) end}
function InitEventClass(cls, name) cls.eventName = name end
broadcasts = {}
g_server = {broadcastEvent = function(self, event, sendLocal, ignoreConnection, object)
    broadcasts[#broadcasts + 1] = {event = event, sendLocal = sendLocal, ignore = ignoreConnection, object = object}
end}
serverConnection = {sent = {}, getIsServer = function(self) return true end,
    sendEvent = function(self, event) self.sent[#self.sent + 1] = event end}
g_client = {getServerConnection = function(self) return serverConnection end}
function newConnection(toServer)
    return {sent = {}, getIsServer = function(self) return toServer end,
        sendEvent = function(self, event) self.sent[#self.sent + 1] = event end}
end
netObjects = {}
NetworkUtil = {
    writeNodeObject = function(streamId, object) streamWriteNodeId(streamId, object.netId) end,
    readNodeObject = function(streamId) return netObjects[streamReadNodeId(streamId)] end,
}
listeners = {}
function addModEventListener(l) listeners[#listeners + 1] = l end
AIJobStartRequestEvent = {new = function(job, farmId) return {kind = "AIJobStartRequestEvent", job = job, farmId = farmId} end}
ToolType = {TRIGGER = "trigger"}
CollisionFlag = {FILLABLE = 1, TRIGGER = 2}
function CollisionFlag.getHasMaskFlagSet(node, flag) return NODES[node].mask ~= false end
function CollisionFlag.getHasGroupFlagSet(node, flag) return NODES[node].group ~= false end

-- world nodes ------------------------------------------------------------------------------------------------------
NODES = {}
function newNode(x, z) NODES[#NODES + 1] = {x = x, y = 0, z = z} return #NODES end
function entityExists(node) return node ~= nil and NODES[node] ~= nil and not NODES[node].gone end
function getWorldTranslation(node) local p = NODES[node] return p.x, p.y, p.z end

-- fill types -------------------------------------------------------------------------------------------------------
FILL_TYPES, FT = {}, {}
local names = {"WHEAT", "BARLEY", "DIESEL", "DEF", "AIR", "ELECTRICCHARGE", "METHANE", "SILAGE", "HAY", "STRAW",
    "GRASS_WINDROW", "MINERAL_FEED", "MILK", "BUFFALOMILK", "GOATMILK", "ROUNDBALE", "SQUAREBALE_WHEAT", "WOODCHIPS",
    "CARROT", "FORAGE", "POTATO", "SUGARBEET", "ONION", "SPINACH", "MANURE", "WATER"}
for i, name in ipairs(names) do
    local title = string.upper(string.sub(name, 1, 1)) .. string.lower(string.sub(name, 2))
    FILL_TYPES[i] = {index = i, name = name, title = title, pricePerLiter = 1}
    FT[name] = i
end
FillType = {UNKNOWN = 0, DIESEL = FT.DIESEL, WATER = FT.WATER}
g_fillTypeManager = {}
function g_fillTypeManager:getFillTypeNameByIndex(i) local f = FILL_TYPES[i] return f ~= nil and f.name or nil end
function g_fillTypeManager:getFillTypeByIndex(i) return FILL_TYPES[i] end
function g_fillTypeManager:getFillTypes() return FILL_TYPES end
EconomyManager = {multiplier = {}, getPriceMultiplier = function(ft) return EconomyManager.multiplier[ft] end}

-- the mission ------------------------------------------------------------------------------------------------------
PLACEABLES, UNLOADING_STATIONS = {}, {}
g_currentMission = {
    time = 0,
    timeScale = 1,
    placeableSystem = {placeables = PLACEABLES},
    vehicleSystem = {vehicles = {}},
    storageSystem = {getUnloadingStations = function(self) return UNLOADING_STATIONS end},
    nodeToObject = {},
    playerSystem = {getLocalPlayer = function(self) return {farmId = localFarm or 1} end},
    -- the game's AI system: the server starts helper jobs here
    aiSystem = {started = {}, startJob = function(self, job, farmId)
        self.started[#self.started + 1] = {job = job, farmId = farmId}
    end},
}
function g_currentMission:getEffectiveTimeScale() return self.timeScale end
FARMS = {}
g_farmManager = {getFarmById = function(self, id) return FARMS[id] end}
g_i18n = {}
function g_i18n:formatMoney(v, precision, withCurrency)
    local s = string.format("%d", math.floor(v + 0.5))
    while true do
        local k
        s, k = string.gsub(s, "^(-?%d+)(%d%d%d)", "%1,%2")
        if k == 0 then break end
    end
    return "$" .. s
end
FARMLANDS = {}
g_farmlandManager = {getFarmlandAtWorldPosition = function(self, x, z)
    for _, f in ipairs(FARMLANDS) do
        if x >= f.x1 and x <= f.x2 and z >= f.z1 and z <= f.z2 then return f end
    end
    return nil
end}
function newField(x1, z1, x2, z2, id, posX, posZ)
    local field = {posX = posX, posZ = posZ, id = id}
    function field:getId() return self.id end
    local farmland = {x1 = x1, z1 = z1, x2 = x2, z2 = z2, field = field}
    function farmland:getField() return self.field end
    FARMLANDS[#FARMLANDS + 1] = farmland
    return field
end

-- drawing ----------------------------------------------------------------------------------------------------------
g_screenWidth, g_screenHeight = 1920, 1080
g_baseUIFilename = "ui_elements.png"
g_colorBgUVs = {0, 0, 1, 1}
g_gameSettings = {uiScale = 1, getValue = function(self, name) return self[name] end}
function getNormalizedScreenValues(x, y) return x / g_screenWidth, y / g_screenHeight end
RenderText = {ALIGN_LEFT = 0, ALIGN_CENTER = 1, ALIGN_RIGHT = 2}
rects, texts, overlays, layers = {}, {}, {}, 0
local cur = {color = {1, 1, 1, 1}, align = 0, bold = false}
function drawFilledRect(x, y, w, h, r, g, b, a)
    rects[#rects + 1] = {x = x, y = y, w = w, h = h, r = r, g = g, b = b, a = a, layer = layers}
end
function setTextBold(b) cur.bold = b end
function setTextColor(r, g, b, a) cur.color = {r, g, b, a} end
function setTextAlignment(a) cur.align = a end
function renderText(x, y, size, str)
    texts[#texts + 1] = {x = x, y = y, size = size, str = str, color = cur.color, align = cur.align, bold = cur.bold}
end
-- a glyph is half as wide as high (a bold one 0.6); x is a share of the screen width, sizes a share of its height
function getTextWidth(size, str) return #str * size * (cur.bold and 0.6 or 0.5) * g_screenHeight / g_screenWidth end
function getTextHeight(size, str) return size end
function new2DLayer() layers = layers + 1 end
function clearDrawn() rects, texts, overlays, layers = {}, {}, {}, 0 end
function drawnText(str)
    for _, t in ipairs(texts) do if t.str == str then return t end end
    return nil
end
function drawnOverlay(file)
    for _, o in ipairs(overlays) do if string.find(o.filename, file, 1, true) then return o end end
    return nil
end
createdOverlays = {}
Overlay = {new = function(filename, x, y, w, h)
    local o = {filename = filename, deleted = false}
    function o:setUVs(uvs) self.uvs = uvs end
    function o:setPosition(x, y) self.x, self.y = x, y end
    function o:setDimension(w, h) self.w, self.h = w, h end
    function o:setColor(r, g, b, a) self.color = {r, g, b, a} end
    function o:render()
        overlays[#overlays + 1] = {filename = self.filename, x = self.x, y = self.y, w = self.w, h = self.h,
            color = self.color, layer = layers}
    end
    function o:delete() self.deleted = true end
    createdOverlays[#createdOverlays + 1] = o
    return o
end}

-- the game's load trigger (the ADAddOn hook replaces its update) ---------------------------------------------------
LoadTrigger = {update = function(self, dt) self.superCalls = (self.superCalls or 0) + 1 end}

-- AutoDrive Overdrive ----------------------------------------------------------------------------------------------
AD = {}
WAYPOINTS, MARKERS, LOAD_TRIGGERS, ALL_VEHICLES, messages, samples = {}, {}, {}, {}, {}, {}
AD.AutoDrive = {settings = {guiScale = 0, showHUD = true}, currentColors = {ad_color_header = {0.2, 0.4, 0.3, 1}},
    mouseClickSample = "click", MODE_DRIVETO = 2, MODE_PICKUPANDDELIVER = 3, aiFrameOpen = false, pullDownListExpanded = 0,
    cpStarts = 0, cpPasses = 0}
function AD.AutoDrive.getSetting(name) return AD.AutoDrive.settings[name] end
function AD.AutoDrive.getControlledVehicle() return controlledVehicle end
function AD.AutoDrive.getADFocusVehicle() return controlledVehicle end
function AD.AutoDrive.playSample(sample, volume) samples[#samples + 1] = {sample = sample, volume = volume} end
function AD.AutoDrive.getTractorTrainLength(vehicle, a, b) return vehicle.trainLength or 10 end
-- the route into a pin: the pin itself and the points listed in its waypoint's route
function AD.AutoDrive:checkIfPathTraversedOverPosition(wayPoint, pos, radius, steps)
    local points = {{x = wayPoint.x, z = wayPoint.z}}
    for _, p in ipairs(wayPoint.route or {}) do points[#points + 1] = p end
    for _, p in ipairs(points) do
        if math.sqrt((p.x - pos.x) ^ 2 + (p.z - pos.z) ^ 2) <= radius then return true end
    end
    return false
end
function AD.AutoDrive.getAllVehicles() return ALL_VEHICLES end
function AD.AutoDrive.getAllImplements(vehicle, includeSelf) return vehicle:getChildVehicles() end
function AD.AutoDrive:getIsCPActive(vehicle) return vehicle.cpActive == true end
repairSite = nil
function AD.AutoDrive.getClosestRepairTrigger(autoDrive, vehicle) return repairSite end
function AD.AutoDrive.getRequiredRefuels(vehicle, ignoreFillLevel) return {"AutoDrive's own"} end
function AD.AutoDrive.passToExternalMod_CP(vehicle) AD.AutoDrive.cpPasses = AD.AutoDrive.cpPasses + 1 end
function AD.AutoDrive:StartCP(vehicle) AD.AutoDrive.cpStarts = AD.AutoDrive.cpStarts + 1 end
function AD.AutoDrive:RestartCP(vehicle) AD.AutoDrive.cpStarts = AD.AutoDrive.cpStarts + 1 end
AD.AutoDrive.Hud = {}

AD.AutoDriveHud = {drawn = 0, clicks = 0}
function AD.AutoDriveHud.drawHud(hud, vehicle) AD.AutoDriveHud.drawn = AD.AutoDriveHud.drawn + 1 end
function AD.AutoDriveHud.mouseEventOnHudElements(hud, vehicle, posX, posY, isDown, isUp, button)
    AD.AutoDriveHud.clicks = AD.AutoDriveHud.clicks + 1
    return "AutoDrive"
end
function AD.AutoDriveHud.isMouseOverHud(hud, x, y) return hud.overAutoDrive == true end
AD.ADPullDownList = {STATE_EXPANDED = 2}

AD.PickupAndDeliverMode = {STATE_PARK = 7, STATE_FINISHED = 8}
function AD.PickupAndDeliverMode.start(self, user) self.started = (self.started or 0) + 1 end
function AD.PickupAndDeliverMode.getNextTask(self, forced) return self.adTask end
AD.LoadAtDestinationTask = {STATE_DRIVING = 2, name = "load"}
function AD.LoadAtDestinationTask.update(self, dt) self.superCalls = (self.superCalls or 0) + 1 end
function AD.LoadAtDestinationTask.finished(self) self.finishedCalls = (self.finishedCalls or 0) + 1 end
AD.UnloadAtDestinationTask = {STATE_DRIVING = 2, name = "unload"}
function AD.UnloadAtDestinationTask.update(self, dt) self.superCalls = (self.superCalls or 0) + 1 end
AD.OtherTask = {STATE_DRIVING = 2, name = "other"}
AD.StopAndDisableADTask = {}
function AD.StopAndDisableADTask:new(vehicle, propagate) return {kind = "stop", vehicle = vehicle, propagate = propagate} end
AD.DriveToDestinationTask = {}
function AD.DriveToDestinationTask:new(vehicle, id) return {kind = "driveTo", vehicle = vehicle, destinationID = id} end
AD.ADTaskModule = {DONT_PROPAGATE = "dontPropagate"}
function AD.ADTaskModule.hasToRepair(self) return "AutoDrive's own repair" end
function AD.ADTaskModule.hasToRefuel(self) return "AutoDrive's own refuel" end
AD.ADStateModule = {HELPER_NONE = 1, HELPER_CP = 2}
AD.ADGraphManager = {}
function AD.ADGraphManager:getWayPointById(id) return WAYPOINTS[id] end
function AD.ADGraphManager:getMapMarkers() return MARKERS end
function AD.ADGraphManager:getMapMarkerById(index) return MARKERS[index] end
function AD.ADGraphManager:getMapMarkerByWayPointId(id)
    for _, m in pairs(MARKERS) do if m.id == id then return m end end
    return nil
end
AD.ADTriggerManager = {}
function AD.ADTriggerManager.getLoadTriggers() return LOAD_TRIGGERS end
function AD.ADTriggerManager.getTriggerPos(trigger)
    if trigger.triggerNode == nil then return nil end
    return getWorldTranslation(trigger.triggerNode)
end
function AD.ADTriggerManager.getClosestRefuelDestination(vehicle, ignoreFillLevel) return "AutoDrive's own destination" end
function AD.ADTriggerManager.getClosestRefuelTrigger(vehicle, ignoreFillLevel) return "AutoDrive's own trigger" end
AD.ADMessagesManager = {messageTypes = {INFO = "INFO", WARN = "WARN"}}
AD.AutoDriveMessageEvent = {}
function AD.AutoDriveMessageEvent.sendMessageOrNotification(vehicle, messageType, text, duration, ...)
    messages[#messages + 1] = {vehicle = vehicle, type = messageType, raw = text, duration = duration,
        args = {...}, text = string.format(text, ...)}
end
function messaged(pattern)
    for _, m in ipairs(messages) do if string.find(m.text, pattern, 1, true) then return m end end
    return nil
end
function countMessaged(pattern)
    local n = 0
    for _, m in ipairs(messages) do if string.find(m.text, pattern, 1, true) then n = n + 1 end end
    return n
end
AD.ADBestPrice = {OFF = 1, ONE_STOP = 2}
function AD.ADBestPrice.getMode(vehicle) return vehicle.bestPrice or AD.ADBestPrice.ONE_STOP end
function AD.ADBestPrice.getStationPosition(station) return station.x, station.z end
AD.ADTrailerModule = {}
function AD.ADTrailerModule.startUnloadingIntoTrigger(self, trailer, trigger) self.started = (self.started or 0) + 1 end
function AD.ADTrailerModule.updateLoad(self, dt) self.superCalls = (self.superCalls or 0) + 1 end
function AD.ADTrailerModule.lookForPossibleUnloadTrigger(self, trailer) return self.offered end
AD.ADInputManager = {parks = {}, starts = {}}
function AD.ADInputManager:input_parkVehicle(vehicle, farmId) self.parks[#self.parks + 1] = {vehicle = vehicle, farmId = farmId} end
function AD.ADInputManager:input_start_stop(vehicle, farmId)
    self.starts[#self.starts + 1] = {vehicle = vehicle, farmId = farmId}
    vehicle.ad.stateModule.active = true
end
AD.RepairTask = {}
function AD.RepairTask.finished(self) self.superCalls = (self.superCalls or 0) + 1 end
AD.RefuelTask = {}
function AD.RefuelTask.finished(self) self.superCalls = (self.superCalls or 0) + 1 end
FS25_AutoDrive = AD

-- Courseplay ---------------------------------------------------------------------------------------------------------
CP = {AIDriveStrategyFindBales = {}}
function CP.AIDriveStrategyFindBales.finishJob(self) self.finished = (self.finished or 0) + 1 end
FS25_Courseplay = CP

-- the AutoDrive graph: pins (map markers) and the routes into them ---------------------------------------------------
-- route: the points the route into the pin passes over ({x =, z =}); incoming: the waypoint before it
function addWayPoint(x, z, incoming)
    local id = #WAYPOINTS + 1
    WAYPOINTS[id] = {id = id, x = x, z = z, incoming = incoming ~= nil and {incoming} or {}, route = {}}
    return WAYPOINTS[id]
end
function addPin(name, x, z, route, incoming)
    local wp = addWayPoint(x, z, incoming)
    wp.route = route or {}
    local index = #MARKERS + 1
    MARKERS[index] = {id = wp.id, name = name, markerIndex = index}
    return MARKERS[index]
end

-- placeables, storages, loading and unload points ----------------------------------------------------------------
function newPlaceable(opts)
    local p = {name = opts.name, farmId = opts.farm or 1}
    if opts.x ~= nil then p.rootNode = newNode(opts.x, opts.z) end
    function p:getOwnerFarmId() return self.farmId end
    function p:getName() return self.name end
    if opts.kind == "silo" then p.spec_silo = {}
    elseif opts.kind == "production" then p.spec_productionPoint = {}
    elseif opts.kind == "buy" then p.spec_buyingStation = {}
    elseif opts.kind == "husbandry" then p.spec_husbandry = {}
    elseif opts.kind == "heap" then p.spec_manureHeap = {}
    end
    PLACEABLES[#PLACEABLES + 1] = p
    return p
end
function newLoadTrigger(opts)
    local station = {levels = opts.levels or {}, owningPlaceable = opts.placeable, hasStoragePerFarm = opts.perFarm,
        name = opts.name, fillTypePrices = opts.prices, fillTypePricesScale = opts.scales, isLoading = false}
    function station:getAllFillLevels(farmId) self.askedFarm = farmId return self.levels end
    if opts.name ~= nil then function station:getName() return self.name end end
    if opts.prices ~= nil then
        function station:getEffectiveFillTypePrice(ft) return self.fillTypePrices[ft] end
    end
    local t = {source = station, triggerNode = newNode(opts.x, opts.z), fillTypes = opts.fillTypes,
        loadTriggerCallback = function() end, isLoading = false}
    if opts.aiAt ~= nil then t.aiNode = newNode(opts.aiAt[1], opts.aiAt[2]) end
    LOAD_TRIGGERS[#LOAD_TRIGGERS + 1] = t
    return t
end
function newUnloadPoint(opts)
    local target = opts.target
    if target == nil then
        target = {name = opts.name}
        if opts.name ~= nil then function target:getName() return self.name end end
    end
    local u = {target = target, exactFillRootNode = newNode(opts.x, opts.z), free = opts.free or 0,
        takes = opts.takes or {}, isEnabled = opts.enabled}
    function u:getFillUnitFreeCapacity(index, ft, farmId) return self.free end
    function u:getFillUnitAllowsFillType(index, ft) return self.takes[ft] == true end
    if not opts.hidden then g_currentMission.nodeToObject[u.exactFillRootNode] = u end
    return u
end
-- a barn with a feeding robot: bins = {{fillTypes =, capacity =, fillLevel =, points = {{x, z}, ...}}}
function newRobotBarn(opts)
    local p = newPlaceable({name = opts.name, farm = opts.farm, x = opts.x, z = opts.z, kind = "husbandry"})
    local robot = {unloadingSpots = {}}
    for i, b in ipairs(opts.bins) do
        local takes = {}
        for k, v in pairs(b.fillTypes or {}) do if v == true then takes[k] = true else takes[v] = true end end
        local bin = {capacity = b.capacity, fillLevel = b.fillLevel, fillTypes = b.fillTypes, spots = {}}
        for _, pos in ipairs(b.points or {}) do
            local u = newUnloadPoint({x = pos[1], z = pos[2], takes = takes, free = 0, name = (opts.name or "Barn") .. " robot",
                hidden = true})
            bin.spots[#bin.spots + 1] = {unloadTrigger = u}
        end
        robot.unloadingSpots[i] = bin
    end
    p.spec_husbandryFeedingRobot = {feedingRobot = robot}
    return p, robot
end
function binPoint(bin, i) return bin.spots[i or 1].unloadTrigger end
-- a production point: inputs = {[ft] = {level =, capacity =}}, unload points = {{x, z, takes = {ft, ...}}, ...}
-- (nil takes = every input). Its storage keeps the game's Storage fields (fillLevels, capacities, capacity) and
-- answers getFreeCapacity by the game's rule for a storage with a capacity per fill type (objects/Storage.lua).
function newProduction(opts)
    local p = newPlaceable({name = opts.name, farm = opts.farm, x = opts.x, z = opts.z})
    local storage = {fillLevels = {}, capacities = {}, capacity = opts.capacity or 0, supportsMultipleFillTypes = true}
    function storage:getFreeCapacity(ft)
        if self.fillLevels[ft] == nil then return 0 end
        local capacity = self.capacities[ft] or self.capacity
        return math.max(capacity - self.fillLevels[ft], 0)
    end
    function storage:getFillLevel(ft) return self.fillLevels[ft] or 0 end
    local pp = {storage = storage, inputFillTypeIds = {}, unloadingStation = {unloadTriggers = {}}, owningPlaceable = p}
    for ft, input in pairs(opts.inputs or {}) do
        pp.inputFillTypeIds[ft] = true
        storage.fillLevels[ft] = input.level
        storage.capacities[ft] = input.capacity
    end
    for _, u in ipairs(opts.points or {}) do
        local takes = {}
        for _, ft in ipairs(u.takes or {}) do takes[ft] = true end
        if u.takes == nil then for ft in pairs(pp.inputFillTypeIds) do takes[ft] = true end end
        local target = {name = opts.name}
        function target:getName() return self.name end
        local point = newUnloadPoint({x = u[1], z = u[2], takes = takes, free = 0, target = target})
        function point:getFillUnitFreeCapacity(index, ft, farmId) return storage:getFreeCapacity(ft) end
        pp.unloadingStation.unloadTriggers[#pp.unloadingStation.unloadTriggers + 1] = point
    end
    p.spec_productionPoint = {productionPoint = pp}
    return p, pp
end

-- vehicles -----------------------------------------------------------------------------------------------------------
VEHICLE_TYPE = {functions = {}, listeners = {}}
controlledVehicle = nil
nextNetId = 1
function newStateModule(v)
    local sm = {name = v.name, fillType = 0, selectedFillTypes = {}, usedHelper = AD.ADStateModule.HELPER_NONE,
        startHelper = false, canRestart = false, active = false, mode = AD.AutoDrive.MODE_PICKUPANDDELIVER, dirty = 0}
    function sm:getName() return self.name end
    function sm:getFirstMarker() return self.first end
    function sm:getSecondMarker() return self.second end
    function sm:getFirstMarkerName() return self.first ~= nil and self.first.name or nil end
    function sm:getSecondMarkerName() return self.second ~= nil and self.second.name or nil end
    function sm:setFirstMarkerByWayPointId(id) self.first = AD.ADGraphManager:getMapMarkerByWayPointId(id) end
    function sm:setSecondMarkerByWayPointId(id) self.second = AD.ADGraphManager:getMapMarkerByWayPointId(id) end
    function sm:getFillType() return self.fillType end
    function sm:setFillType(ft) self.fillType = ft end
    function sm:getSelectedFillTypes() return self.selectedFillTypes end
    function sm:raiseDirtyFlag() self.dirty = self.dirty + 1 end
    function sm:setLoopsDone(n) self.loopsDone = n end
    function sm:getUsedHelper() return self.usedHelper end
    function sm:setUsedHelper(h) self.usedHelper = h end
    function sm:getStartHelper() return self.startHelper end
    function sm:setStartHelper(b) self.startHelper = b end
    function sm:getCanRestartHelper() return self.canRestart end
    function sm:isActive() return self.active end
    function sm:getMode() return self.mode end
    function sm:setMode(m) self.mode = m end
    function sm:getParkDestinationAtJobFinished() return self.park end
    return sm
end
-- units: {{fillType =, fillLevel =, capacity =, supports = {[ft] = true} (nil = every type)}}
local function addFillUnits(v, units)
    v.units = units or {}
    v.spec_fillUnit = {}
    function v:getFillUnits() return self.units end
    function v:getFillUnitSupportsFillType(i, ft)
        local u = self.units[i]
        return u ~= nil and (u.supports == nil or u.supports[ft] == true)
    end
    function v:getFillUnitFillType(i) return self.units[i].fillType end
    function v:getFillUnitFillLevel(i) return self.units[i].fillLevel end
    function v:getFillUnitFillLevelPercentage(i) local u = self.units[i] return u.fillLevel / u.capacity end
    -- FillUnit:getFillUnitCanBeFilled: takes the type (empty or the same type) and has room
    function v:getFillUnitCanBeFilled(i, ft)
        local u = self.units[i]
        return self:getFillUnitSupportsFillType(i, ft) and (u.fillType == ft or u.fillLevel < 0.5 or u.fillType == 0)
            and u.fillLevel < u.capacity
    end
    -- FillUnit:addFillUnitFillLevel: the liters really added (or taken, negative); an empty pallet deletes itself
    function v:addFillUnitFillLevel(farmId, i, delta, ft, toolType)
        local u = self.units[i]
        self.fillCalls = self.fillCalls or {}
        self.fillCalls[#self.fillCalls + 1] = {farmId = farmId, delta = delta, ft = ft, toolType = toolType}
        local applied = delta > 0 and math.min(delta, u.capacity - u.fillLevel) or math.max(delta, -u.fillLevel)
        if applied > 0 then u.fillType = ft end
        u.fillLevel = u.fillLevel + applied
        if self.removeIfEmpty and u.fillLevel <= 0 and delta ~= 0 then
            self.isDeleted = true
            g_currentMission.vehicleSystem.vehicles[self] = nil
        end
        return applied
    end
end
function newVehicle(opts)
    opts = opts or {}
    local v = {name = opts.name or "Truck", farmId = opts.farm or 1, isServer = isServer, trainLength = opts.trainLength,
        components = {{node = newNode(opts.x or 0, opts.z or 0)}}, children = {}, stops = 0, netId = nextNetId}
    netObjects[v.netId] = v
    nextNetId = nextNetId + 1
    addFillUnits(v, opts.units)
    v[ADAddOnSpec.SPEC_TABLE_NAME] = {}
    for name, fn in pairs(VEHICLE_TYPE.functions) do v[name] = fn end
    function v:getChildVehicles()
        local list = {self}
        for _, c in ipairs(self.children) do list[#list + 1] = c end
        return list
    end
    function v:getOwnerFarmId() return self.farmId end
    function v:getIsSynchronized() return self.synced ~= false end
    function v:stopAutoDrive() self.stops = self.stops + 1 self.ad.stateModule.active = false end
    function v:getRootVehicle() return self end
    v.ad = {stateModule = newStateModule(v), drivePathModule = {reached = false}, trailerModule = {vehicle = v, stopped = 0},
        specialDrivingModule = {holds = 0, updates = 0}}
    function v.ad.specialDrivingModule:stopVehicle() self.holds = self.holds + 1 end
    function v.ad.specialDrivingModule:update(dt) self.updates = self.updates + 1 end
    function v.ad.drivePathModule:isTargetReached() return self.reached end
    function v.ad.trailerModule:stopLoading() self.stopped = self.stopped + 1 end
    ADAddOnSpec.onLoad(v, opts.savegame)
    ALL_VEHICLES[#ALL_VEHICLES + 1] = v
    return v
end
-- a trailer behind the vehicle, its discharge node `back` m behind the vehicle (along -z)
function newTrailer(root, opts)
    local t = {name = opts.name or "Trailer", root = root}
    addFillUnits(t, opts.units)
    local rx, _, rz = getWorldTranslation(root.components[1].node)
    t.discharge = {node = newNode(rx, rz - (opts.back or 0)), fillUnitIndex = 1, dischargeObject = opts.over}
    function t:getCurrentDischargeNode() return self.discharge end
    function t:getRootVehicle() return self.root end
    root.children[#root.children + 1] = t
    return t
end
-- a pallet standing on the ground (a vehicle of its own): level liters of fillType in a 5,000 l can that pumps into a
-- vehicle at `rate` l/s (FillTriggerVehicle), farm 1, deleted when empty. pump = false: a pallet without a fill
-- point (eggs, wool); mountedOn: loaded on that vehicle
function newPallet(opts)
    local p = {name = opts.name or "Pallet", farmId = opts.farm or 1, isPallet = true, rootNode = newNode(opts.x, opts.z),
        spec_pallet = {fillUnitIndex = 1}, removeIfEmpty = true, mountedOn = opts.mountedOn}
    if opts.pump ~= false then p.spec_fillTriggerVehicle = {litersPerSecond = opts.rate} end
    addFillUnits(p, {{fillType = FT[opts.fillType or "GOATMILK"], fillLevel = opts.level or 5000, capacity = 5000}})
    function p:getOwnerFarmId() return self.farmId end
    function p:getRootVehicle() return self end
    function p:getDynamicMountObject() return self.mountedOn end
    g_currentMission.vehicleSystem.vehicles[p] = p
    return p
end
-- an animal barn whose pallet spawner puts fillType out on pallets along spawn places {{x1, z1, x2, z2}, ...}
function newPalletBarn(opts)
    local p = newPlaceable({name = opts.name, farm = opts.farm, x = opts.x, z = opts.z, kind = "husbandry"})
    local places = {}
    for _, line in ipairs(opts.places) do
        local dx, dz = line[3] - line[1], line[4] - line[2]
        local width = math.sqrt(dx * dx + dz * dz)
        places[#places + 1] = {startX = line[1], startY = 0, startZ = line[2], dirX = dx / width, dirY = 0, dirZ = dz / width,
            width = width}
    end
    p.spec_husbandryPallets = {fillTypeIndexToPalletSpawner = {[FT[opts.fillType or "GOATMILK"]] = {spawnPlaces = places}}}
    p.palletInfoUpdates = 0
    function p:updatePalletInfo() self.palletInfoUpdates = self.palletInfoUpdates + 1 end
    return p
end
-- the vehicle's own fuel tank: a Motorized consumer fill unit
function addTank(v, fillTypeName, level, capacity)
    v.units[#v.units + 1] = {fillType = FT[fillTypeName], fillLevel = level, capacity = capacity,
        supports = {[FT[fillTypeName]] = true}}
    local index = #v.units
    v.spec_motorized = v.spec_motorized or {consumersByFillType = {}, consumersByFillTypeName = {}}
    v.spec_motorized.consumersByFillType[FT[fillTypeName]] = {fillUnitIndex = index}
    v.spec_motorized.consumersByFillTypeName[fillTypeName] = {fillUnitIndex = index}
    return index
end
function setTargets(v, first, second)
    v.ad.stateModule.first = first
    v.ad.stateModule.second = second
end

-- AutoDrive's Pickup and Deliver mode and its tasks -------------------------------------------------------------------
function newMode(v) return setmetatable({vehicle = v, state = 0}, {__index = AD.PickupAndDeliverMode}) end
function newTask(kind, v)
    local cls = kind == "load" and AD.LoadAtDestinationTask or (kind == "unload" and AD.UnloadAtDestinationTask or AD.OtherTask)
    local t = setmetatable({vehicle = v, kind = kind, state = cls.STATE_DRIVING, destinationID = "AutoDrive's"}, {__index = cls})
    function t:class() return cls end
    return t
end
-- AutoDrive asks for the next task: AutoDrive's own would be a task of this kind
function nextTask(v, kind, mode)
    mode = mode or newMode(v)
    mode.adTask = newTask(kind, v)
    local task = mode:getNextTask(false)
    return task, mode
end
-- the vehicle drives to the pickup and stands there: one update of the load task
function atPickup(v, task, dt)
    v.ad.drivePathModule.reached = true
    task:update(dt or 16)
end
"""


class Game:
    """One machine (server or client) with the mod loaded."""

    def __init__(self, lua):
        self.lua = lua
        self.g = lua.globals()

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logs(self):
        return list(self.ev("logs").values())

    def logged(self, text):
        return self.g.logged(text)

    def messages(self):
        return [m.text for m in self.ev("messages").values()]

    def messaged(self, text):
        return self.g.messaged(text)

    def load_map(self):
        self.run("for _, l in ipairs(listeners) do l:loadMap('map') end")


def load_script(lua, rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def new_game(server=True, load_map=True, dedicated=False, setup=None, before_map=None):
    """A fresh game with the mod loaded.

    `setup` is Lua run after the stubs and before the mod's scripts (e.g. to remove an AutoDrive class);
    `before_map` is Lua run after the scripts and before loadMap.
    """
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    for name, fn in STREAM_FUNCS.items():
        g[name] = fn
    STREAMS.clear()
    lua.execute(GAME)
    g.g_currentModDirectory = MOD_DIR
    g.isServer = server
    if not server:
        lua.execute("g_server = nil")
    if dedicated:
        lua.execute("g_dedicatedServer = {}")
    if setup:
        lua.execute(setup)
    # the game's order: modDesc's extraSourceFiles; the specialization file when ADAddOnRegister.lua registers it
    for rel in mod_order():
        load_script(lua, rel)
        if rel.endswith("ADAddOnRegister.lua"):
            spec = lua.eval("specializations.adAddOn")
            if spec is not None:
                load_script(lua, spec.filename[len(MOD_DIR):])
    lua.execute("ADAddOnSpec.initSpecialization(); ADAddOnSpec.registerFunctions(VEHICLE_TYPE); "
                "ADAddOnSpec.registerEventListeners(VEHICLE_TYPE)")
    game = Game(lua)
    if before_map:
        lua.execute(before_map)
    if load_map:
        game.load_map()
    return game
