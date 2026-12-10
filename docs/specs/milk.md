# Milk Transport (MILK)
Moves every milk type the barn at the 1st target has (cow, buffalo, goat, mod milks) to the 2nd target, one type per
load, until the barn is empty or the destination is full.

## Planning
- **MILK-001** A milk type is every fill type whose name contains "MILK".
- **MILK-002** The milk types are tried in this order: one already on board, then the one selected in AutoDrive, then
  the rest by number.
- **MILK-003** A milk type gets a trip when the vehicle can carry it, the barn at the 1st target (its loading point,
  or its milk pallets: TRIP-070) has at least 250 l of it (or a full vehicle, when it holds less; on board included) and the destination has room for at least the
  smallest trip (see TRIP-013). The load is the barn's milk, no more than the room and the vehicle.
- **MILK-004** When no milk type has a source at the 1st target the player is warned once "no milk found at
  <1st target>, driving as normal AutoDrive."
- **MILK-005** When milk is left but the destination has no room for it the player is warned "<2nd target> can't take
  any more <fill type>, milk left at <1st target>." and the run stops.
- **MILK-006** When no milk is left the player reads "all milk moved to <2nd target>. Done." and the job is done.
- **MILK-007** The delivery point is the unload point at the 2nd target that takes the milk type (see TRIP-021),
  never a feeding robot's storage, even one that would take milk.
