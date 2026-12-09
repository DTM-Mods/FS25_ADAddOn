# Planned trips (TRIP)
What the planned modes (Fill Robot, Milk Transport, Top It Off, Auto. Prod. Refill) share. The add-on plans each pickup trip of
AutoDrive's Pickup and Deliver mode on the server: what to load, how much, where from and where to; it stops the
loading at that amount and ends the run with a message when there is nothing more to do.

## When a trip is planned
- **TRIP-001** A trip is planned only on the server, when the vehicle's button is ON and AutoDrive's Pickup and
  Deliver asks for a pickup (load) task. Otherwise AutoDrive's own task goes ahead unchanged.
- **TRIP-002** Without a 1st or a 2nd target nothing is planned (normal AutoDrive) and the log says
  `not planned: 1st target <bool>, 2nd target <bool>`.
- **TRIP-003** In Fill Robot, Milk Transport, Top It Off and Auto. Prod. Refill, while AutoDrive's helper restart is on or Courseplay is
  active for the vehicle, nothing is planned and the player is warned once a run: "AutoDrive's helper button
  (Courseplay / AI) is on for this vehicle, so the load is not limited. Switch it off for Fill Robot / Milk
  Transport."
- **TRIP-004** A new run starts, with nothing planned and no warning shown yet, when AutoDrive's Pickup and Deliver
  starts, when the button is switched and when the mode changes.
- **TRIP-005** Only a pickup trip carries a load amount: any other task clears it.

## Counting
- **TRIP-010** The load is what the vehicle and everything attached to it carry of the fill type; the vehicle's own
  tanks (fuel, DEF, air) never count as load or as room.
- **TRIP-011** The room for a fill type is the capacity of every fill unit that takes it and holds it already, is
  empty (under 0.5 l) or holds nothing known.
- **TRIP-012** A source's level is what its storage holds of the fill type for the farm; a storage that reports a
  level under 0 never runs out.
- **TRIP-013** The smallest trip: when the target's size is known, 5 % of it, but never more than a full vehicle;
  otherwise 1.5 % of what the vehicle holds; never under 1 l.
- **TRIP-014** A target's size is a feeding robot bin's capacity, else the summed capacity of the storages behind the
  unload point that take the fill type; a selling point has none.

## Finding the pickup and the delivery
- **TRIP-020** The source is the loading point nearest the 1st target, within the train's length plus 30 m, whose
  storage has the fill type (a loading point without a fill type list takes every type).
- **TRIP-021** The destination is the unload point within the train's length plus 30 m of the 2nd target that takes
  the fill type and is nearest the spot where the trailer's tipping point stops: the route into the 2nd target
  followed back by the distance from the tractor to the trailer's discharge point.
- **TRIP-022** On the server, with the button ON, the unload point AutoDrive really tips into is remembered per 2nd
  target and fill type and used for the next trips to it, with a log line when it differs from the planned one.
  Feeding robot runs don't learn.
- **TRIP-023** When the source or the destination isn't found, the log lists what is near the targets: loading
  points within 150 m of the 1st target, robot barns within 300 m and unload points within 80 m of the 2nd target.

## Loading
- **TRIP-030** For a planned trip AutoDrive loads the planned fill type only: its fill type is set to it and its
  list of selected fill types becomes that one type.
- **TRIP-031** On the server the loading point stops at the planned amount: under 1 l to go it stops; when one more frame (the
  fill speed, limited by the vehicle's own, times the frame time and the time scale) would reach it, it puts in
  exactly what is missing and stops. Other fill types load as the game does.
- **TRIP-032** At the pickup the vehicle leaves as soon as the planned amount (less 1 l) is on board or the source
  (not a buying station) has under 1 l left, once the loading point has stopped. It never waits to be full.
- **TRIP-033** With the planned amount on board AutoDrive doesn't try to load again: its loading is switched off.

## Delivery
- **TRIP-040** In Milk Transport, Top It Off and Auto. Prod. Refill, a delivery trip with less on board than the smallest trip (1.5 % of
  the vehicle, never more than the planned minimum or the source floor) doesn't start: "only <l> of <fill type> on
  board, not worth the trip (minimum <l>). Stopped."
- **TRIP-041** At the destination, with load on board and no room left (under 1 l) for 5 seconds, AutoDrive stops,
  the button switches OFF and the player reads "<2nd target> is full, <l> of <fill type> still on board. Stopped."
  (Top It Off: see TOP-030.)

## End of a run
- **TRIP-050** A run that ends switches the button OFF and sets AutoDrive's loops done to 0. When the job is done
  and a parking position is set, AutoDrive drives to it (its park state); otherwise, and always when the run stopped
  with a problem, AutoDrive stops where it is.
- **TRIP-051** The parking position is the map marker AutoDrive has as the vehicle's park destination; none is set
  when its number is under 1 or the marker doesn't exist.

## Messages and log
- **TRIP-060** Messages go through AutoDrive's message system as "ADAddOn - <vehicle>: <text>" for 10 seconds, as a
  warning or an info; names go in as arguments, so a "%" in a name can't break the text. Each message is also in the
  log.
- **TRIP-061** A warning that would come every trip is shown once a run; the log gets it every time.
- **TRIP-062** Amounts read in whole liters with thousands commas: "1,235 l".
- **TRIP-063** Storages and unload points are named by their own name, else the name of the placeable they belong
  to; nothing is "none".
- **TRIP-064** Log lines start with `[ADAddOn] <vehicle's AutoDrive name>:`, `?` when it has none.
