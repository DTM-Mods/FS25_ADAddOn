"""Ready-made places for the trip tests: a loading point, a tip and a truck with AutoDrive targets set.

The scenes only build the world through the harness's stand-ins; they check nothing themselves.
"""

# A silo (1st target "Silo") with 50,000 l wheat, a tip (2nd target "Tip") 200 m away that holds 100,000 l and has
# `free` liters of room, a 10,000 l truck. The mode and the button are left to the test.
TOPOFF = """
    silo = addPin("Silo", 0, 0)
    tipPin = addPin("Tip", 200, 0)
    siloPlace = newPlaceable({name = "Farm silo", kind = "silo", x = 2, z = 0})
    source = newLoadTrigger({x = 2, z = 0, levels = {[FT.WHEAT] = 50000}, placeable = siloPlace, name = "Farm silo"})
    tipTarget = {name = "Tip storage", targetStorages = {{getCapacity = function(self, ft) return 100000 end}}}
    function tipTarget:getName() return self.name end
    tip = newUnloadPoint({x = 202, z = 0, takes = {[FT.WHEAT] = true}, free = 8000, target = tipTarget})
    v = newVehicle({name = "Truck", units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
    setTargets(v, silo, tipPin)
    v.ad.stateModule.fillType = FT.WHEAT
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
"""


def topoff(game, mode=4, on=True):
    """The TOPOFF scene with the vehicle in `mode` and the button ON (or OFF)."""
    game.run(TOPOFF + f"v:setADAddOnMode({mode})" + ("; v:setADAddOn(true)" if on else ""))


def load(game, liters, fill_type="WHEAT"):
    """Put liters of a fill type into the truck's first fill unit."""
    game.run(f"v.units[1].fillType = FT.{fill_type}; v.units[1].fillLevel = {liters}")


# Farm 1's "Cow barn" at (500, 0) with a feeding robot: a silage bin (10,000 l, 2,000 in it, tipping point at
# (505, 10), pin "Silage bin" right over it), a hay/straw bin (5,000 l, 4,000 in it, tipping point at (505, 20), pin
# "Hay bin") and a mineral feed bin. The player's pin "Barn pin" at (500, 0) is the 2nd target, no 1st target.
# Farm 1 has a silage silo (20,000 l, pin "Silo pin" 3 m from its loading point) and a hay dryer production
# (3,000 l hay, pin "Dryer pin"). The 10,000 l truck belongs to farm 1. Mode `mode`, button ON.
ROBOT = """
    barnPin = addPin("Barn pin", 500, 0)
    silageBinPin = addPin("Silage bin", 505, 12)
    hayBinPin = addPin("Hay bin", 505, 23)
    barn, robot = newRobotBarn({name = "Cow barn", x = 500, z = 0, bins = {
        {fillTypes = {FT.SILAGE}, capacity = 10000, fillLevel = 2000, points = {{505, 10}}},
        {fillTypes = {FT.HAY, FT.STRAW}, capacity = 5000, fillLevel = 4000, points = {{505, 20}}},
        {fillTypes = {FT.MINERAL_FEED}, capacity = 1000, fillLevel = 0, points = {{505, 30}}}}})
    silageBin, hayBin = robot.unloadingSpots[1], robot.unloadingSpots[2]
    silagePoint, hayPoint = binPoint(silageBin), binPoint(hayBin)
    siloPin = addPin("Silo pin", 0, 3)
    silo = newPlaceable({name = "Silage silo", kind = "silo", x = 0, z = 0})
    siloTrigger = newLoadTrigger({x = 0, z = 0, levels = {[FT.SILAGE] = 20000}, placeable = silo, name = "Silage silo"})
    dryerPin = addPin("Dryer pin", 100, 3)
    dryer = newPlaceable({name = "Hay dryer", kind = "production", x = 100, z = 0})
    dryerTrigger = newLoadTrigger({x = 100, z = 0, levels = {[FT.HAY] = 3000}, placeable = dryer, name = "Hay dryer"})
    v = newVehicle({name = "Feeder", x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
    setTargets(v, nil, barnPin)
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
"""


def robot(game, mode=5, extra=""):
    """The ROBOT scene, `extra` Lua run before the button goes ON in `mode`."""
    game.run(ROBOT + extra + f"\nv:setADAddOnMode({mode}); v:setADAddOn(true)")


# Farm 1's "Veggie factory" at (500, 0): inputs potato (2,000 of 20,000 l), sugar beet (5,000 of 20,000), carrot
# (10,000 of 20,000), onion (18,000 of 20,000) and spinach (19,500 of 20,000), one unload point at (505, 5) that
# takes them all; the player's pin "Factory pin" at (500, 0) is the 2nd target, no 1st target. Farm 1's "Farm silo"
# (pin "Silo pin" 3 m from its loading point) has potato 50,000, sugar beet 30,000, carrot 4,000, onion 1,000 and
# spinach 3,000. Trucks hold 10,000 l (smallest trip 150 l). `truck(name)` adds another truck set up the same way.
PROD = """
    factoryPin = addPin("Factory pin", 500, 0)
    factory, pp = newProduction({name = "Veggie factory", x = 500, z = 0, inputs = {
        [FT.POTATO] = {level = 2000, capacity = 20000}, [FT.SUGARBEET] = {level = 5000, capacity = 20000},
        [FT.CARROT] = {level = 10000, capacity = 20000}, [FT.ONION] = {level = 18000, capacity = 20000},
        [FT.SPINACH] = {level = 19500, capacity = 20000}}, points = {{505, 5}}})
    factoryPoint = pp.unloadingStation.unloadTriggers[1]
    siloPin = addPin("Silo pin", 0, 3)
    silo = newPlaceable({name = "Farm silo", kind = "silo", x = 0, z = 0})
    siloTrigger = newLoadTrigger({x = 0, z = 0, placeable = silo, name = "Farm silo", levels = {[FT.POTATO] = 50000,
        [FT.SUGARBEET] = 30000, [FT.CARROT] = 4000, [FT.ONION] = 1000, [FT.SPINACH] = 3000}})
    function truck(name)
        local t = newVehicle({name = name, x = 400, z = 0, units = {{fillType = 0, fillLevel = 0, capacity = 10000}}})
        setTargets(t, nil, factoryPin)
        t:setADAddOnMode(7); t:setADAddOn(true)
        t.ad.stateModule.active = true
        return t
    end
    v = truck("Truck 1")
    spec = v[ADAddOnSpec.SPEC_TABLE_NAME]
"""


def prod(game, extra=""):
    """The PROD scene, `extra` Lua run after it."""
    game.run(PROD + extra)
