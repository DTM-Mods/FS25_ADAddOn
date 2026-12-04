# Refuel/Repair (RR)
Switching the button ON in Refuel/Repair sends the vehicle to a diesel refuel point first and then to a workshop,
using AutoDrive's own refuel and repair trips; the add-on picks the sites and the order.

## What it does
- **RR-001** Only the server starts a run, when the button is switched ON (or the mode picked while ON) in
  Refuel/Repair.
- **RR-002** A repair stop is added when the worst condition of the vehicle and everything attached (1 less its
  damage) is under 95 %; the site is AutoDrive's own pick. Without one the player is warned "No repair site found."
- **RR-003** A refuel stop is added when the vehicle runs on diesel and its tank is under 95 % full. Without a site
  the player is warned "No refuel site found."
- **RR-004** A vehicle on electricity or methane gets no refuel stop; the player is warned "Fuel type not supported
  at this time."
- **RR-005** When nothing needs doing the player reads "nothing to repair or refuel (95 % or better)."; with no stop
  the button switches OFF.
- **RR-006** The refuel stop goes first, then the repair stop.

## The refuel site
- **RR-010** The refuel site is a vehicle loading point with diesel that holds some: the farm's own diesel (tank,
  silo, production) first, then a buying station of the farm, then anywhere on the map; of the same kind the one
  nearest the vehicle.
- **RR-011** A refuel site needs an AutoDrive pin within AutoDrive's refuel distance (15 m when AutoDrive sets none).

## The run
- **RR-020** A vehicle AutoDrive is driving is stopped first; on the next update the first stop starts: AutoDrive's
  Drive To mode with the site as its 1st target, its repair or refuel flag set and AutoDrive started.
- **RR-021** During a run AutoDrive only repairs at a repair stop and only refuels at a refuel stop, at the site the
  add-on picked, and fills diesel only, while the tank is under 95 %. Without a run AutoDrive decides as usual.
- **RR-022** When a stop is done AutoDrive stops and the next stop starts on the next update.
- **RR-023** After the last stop AutoDrive's mode and 1st target are set back to the player's, the player reads
  "refuel/repair done.", the button switches OFF and, with a parking position set, the vehicle parks there.
- **RR-024** When AutoDrive isn't driving during a stop that started more than 3 seconds ago, without having
  finished it (no path, stopped by the player), the run ends with the warning "refuel/repair stopped: AutoDrive did not get to the <repair or refuel>
  site.", the player's mode and target back and the button OFF, without parking.
- ~~**RR-025** Switching the button OFF or picking another mode during a run ends it where it is, without a message
  and without parking: the player's mode and target back, AutoDrive stopped if it was driving and the button OFF,
  also when another mode was picked.~~ Replaced by RR-029 (2026-12-04): another mode picked while ON now keeps the
  button ON, like every other mode.
- **RR-029** Switching the button OFF or picking another mode during a run ends it where it is, without a message
  and without parking: the player's mode and target back and AutoDrive stopped if it was driving. Switched OFF, the
  button stays OFF; with another mode picked, the button stays ON and the new mode takes over (TRIP-004).
- **RR-026** A vehicle that is gone ends its run.
- **RR-027** Pickup trips in Refuel/Repair are not planned (normal AutoDrive).
- **RR-028** With an AutoDrive that lacks the repair or refuel trips, the button switches back OFF and the player is
  warned "Refuel/Repair is not available with this AutoDrive version."

## In the game
- **RR-030** In a real game AutoDrive reaches the picked sites and the vehicle is refueled and repaired there. [manual]
