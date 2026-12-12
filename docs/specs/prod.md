# Auto. Prod. Refill (PROD)
Auto. Prod. Refill fills a production's inputs from the farm's own silos and productions. The player only picks the
production (2nd target); the add-on picks the input, the storage and the amount for each trip, and sets AutoDrive's
1st target. Several trucks can fill the same production: each counts what the others carry, and they spread over
the inputs. It never buys.

## The production
- **PROD-001** When Pickup and Deliver starts in Auto. Prod. Refill with a 2nd target but no 1st target, the 1st
  target is set to the 2nd target's pin, so AutoDrive starts (each trip then sets the real one).
- **PROD-002** The production is the farm's own production point with an unload point (of its unloading station)
  within the train's length plus 30 m of the 2nd target's pin; of several, the one with the unload point nearest
  the pin. Its inputs are its input fill types (and every input of its production lines), water left out.
- **PROD-005** Auto. Prod. Refill never moves water: water is never planned, loaded or delivered (productions have
  auto watering; Top It Off moves water when the player wants it). Water on board: "Water on board, Auto. Prod.
  Refill doesn't move water. Unload it. Stopped." and the run stops where it is.
- **PROD-003** No such production: the player is warned "2nd target <name> is not at a production of this farm.
  Stopped." and the run stops without driving anywhere. A 2nd target without a waypoint is warned the same way.
- **PROD-004** The pin the player picked stays the 2nd target for every trip; the delivery goes to it.

## Which input
- ~~**PROD-010** An input's room is what the production's storage still takes of it. What the other trucks bring to
  this production for that input is taken off: a truck that is going to load counts its planned load, a truck on
  its way to deliver counts what it has on board. Only trucks with the button ON, in Auto. Prod. Refill and with
  AutoDrive driving count.~~ Retired in 1.10.0.0, replaced by PROD-014.
- **PROD-014** An input's room is what the production's storage still takes of it, less what the other trucks bring
  to this production for that input (TRIP-082). Every truck of TRIP-081 counts, also one in Top It Off taking the input
  there.
- **PROD-011** An input is open when its room is at least the smallest trip (TRIP-013, of what the vehicle holds of
  it) and the vehicle can carry it.
- **PROD-012** Of the open inputs, an input the vehicle has on board goes first, then the inputs no other truck is
  bringing, then the one with the most room left; same room, the lower fill type number.
- **PROD-013** The order is decided again at every trip, so a truck whose input is full moves on to another.

## Where from
- **PROD-020** The storages are the farm's own silos, productions, animal barns and manure heaps that hold the input
  (TRIP-012 levels; a barn's milk pallets too, TRIP-070), the production being filled left out; buying stations and other
  storages don't count. Auto. Prod. Refill never buys.
- **PROD-021** What other trucks are going to load at a storage (their planned load less what they have loaded) is
  taken off its level (TRIP-083, trucks of every planned mode).
- **PROD-022** Silos first, then productions, barns and manure heaps, the fullest first, each with at least the smallest trip left and a pin whose
  route passes within 15 m of its loading point (a storage without one is skipped, with a log line). Stock that no
  pin leads to: "no AutoDrive pin leads to a storage with <input> (<production>). Next input."
- **PROD-023** The load is the input's room, no more than the storage has (with what is on board) and the vehicle
  holds. The trip sets AutoDrive's 1st target to the storage's pin and AutoDrive loads only that input.
- **PROD-024** An open input with none left in the farm's storages: the player is warned once a run "<input> out of
  stock (<production>, <l> short). Next input." and the run goes on with the other inputs.

## Delivery
- **PROD-030** The delivery goes to the 2nd target, into the production's unload point that takes the input. A run
  that starts with an input on board takes it there.

## End
- **PROD-040** When no input can be planned and no other truck is bringing anything, the player reads
  "<production> done." and the job is done (TRIP-050).
- **PROD-041** When no input can be planned but other trucks are still bringing loads, the player reads
  "<production>: the other trucks are bringing the rest. Done." and the job is done.
- **PROD-042** A vehicle that can't carry any of the inputs: "this vehicle can't carry anything <production>
  takes. Stopped." and the run stops.
- **PROD-043** A load on board that the production doesn't take: "<fill type> on board, <production> doesn't take
  it. Unload it. Stopped." and the run stops where it is.
