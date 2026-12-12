# Fill Robot (ROBOT)
Fill Robot - In Stock and Fill Robot $$$ fill every bin of a barn's feeding robot. The player only picks the barn
(2nd target); the add-on picks the bin, the feed and the storage, and sets AutoDrive's targets for each trip. In
Stock never buys; $$$ buys what the farm doesn't have.

## The barn
- **ROBOT-001** When Pickup and Deliver starts in a Fill Robot mode with a 2nd target but no 1st target, the 1st
  target is set to the 2nd target's pin, so AutoDrive starts (each trip then sets the real one).
- **ROBOT-002** The robot barns are the farm's own placeables with a feeding robot, with bins that have a capacity
  over 0, a fill level and at least one feed type. A bin's feed types come from its fill type list, its fill type
  and the robot's fill type to bin table; mineral feed is left out.
- **ROBOT-003** A farm without a robot barn: the player is warned "this farm has no barn with a feeding robot.
  Stopped." and the run stops without driving anywhere.
- **ROBOT-004** When the farm's animal barn nearest the 2nd target has no feeding robot, the player is warned
  "2nd target <name> is at <barn>, which has no feeding robot. Pick a pin at a robot barn. Stopped." and the run
  stops.
- **ROBOT-005** A run fills only the robot barn nearest the 2nd target.
- **ROBOT-006** When the 2nd target's pin has no AutoDrive waypoint, the player is warned "no barn with a feeding
  robot found for 2nd target <name>. Stopped." and the run stops.

## Bins and feed
- ~~**ROBOT-010** The bin of the feed on board goes first, then the bin this run is already filling, then the emptiest
  (lowest share full). A bin with less room than the smallest trip (see TRIP-013) or that failed this run is left
  out.~~ Retired in 1.10.0.0, replaced by ROBOT-019.
- **ROBOT-019** A bin's room is less what the other trucks bring to it (TRIP-082). The bin of the feed on board goes
  first, then the bins no other truck is filling, then the bin this run is already filling, then the emptiest (lowest
  share full, the others' loads counted in). A bin with less room than the smallest trip (see TRIP-013) or that failed
  this run is left out.
- **ROBOT-011** A bin's pin is the nearest AutoDrive target whose route passes within 6 m of one of the bin's
  tipping points, within the train's length plus 30 m of it; a parking position is never used. With none it is the
  pin the player picked the barn with. A bin without a tipping point: "the robot's <bin> bin at <barn> has no
  tipping point ADAddOn can find. Skipped."
- **ROBOT-012** Of a bin's feed types the vehicle can carry, the one the farm has most of (silos and productions
  together) goes first. When the vehicle can carry none of them and other feed is on board the bin waits for the
  next trip (see ROBOT-051); with nothing on board the player reads "this vehicle can't carry the feed of the robot's
  <bin> bin at <barn>. Skipped."
- **ROBOT-013** The farm's storages (less what the other trucks are going to load there, TRIP-083): silos and productions it owns (or that keep a storage per farm) that hold the
  feed, one per placeable; its own buying stations count as unlimited. Other storages don't count.
- **ROBOT-014** From its own storages: silos before productions, the fullest first, each with at least the smallest
  trip and a pin whose route passes within 15 m of its loading point (a storage without one is skipped, with a log
  line). The load is the bin's room, no more than the storage has (with what is on board) and the vehicle holds.
- **ROBOT-015** A planned trip sets AutoDrive's 1st target to the storage's pin and the 2nd target to the bin's pin,
  and the pickup and the delivery trips drive to those pins whatever AutoDrive would pick (folders, best price).
- **ROBOT-016** A bin's room is its capacity less its fill level, the numbers the robot shows.
- **ROBOT-017** A bin is named in messages by its first two feed types (by number) joined by "/", with "..." when
  it takes more.
- **ROBOT-018** The pin the player picked the barn with is the 2nd target when the run starts, unless the add-on set
  that pin itself on an earlier trip: then the player's earlier pick stays.

## In Stock
- **ROBOT-020** Fill Robot - In Stock never buys: with none of the bin's feed in the farm's storages the player is
  warned "<feed> / <feed> out of stock (robot's <bin> bin at <barn>, <l> short). Next bin." and the run goes on to
  the next bin.

## $$$
- **ROBOT-030** Fill Robot $$$ buys what the farm's storages don't have, at the farm's buying station nearest the
  barn that has the feed: its pin is one whose route passes within 15 m of its loading point, else the nearest pin
  within 50 m; without a pin it isn't used.
- **ROBOT-031** The price per liter is the station's own price for the feed when it has one; else the feed's price
  per liter times the market multiplier times the station's price scale. An unknown price doesn't limit the load.
- **ROBOT-032** The load is the bin's room, no more than the vehicle holds and what the farm's money pays for. When
  the money doesn't pay for the smallest trip the player is warned "<bin> missing, cannot fill the robot's bin at
  <barn> (<l> short) (not enough money on the farm to buy it)."
- **ROBOT-033** After a bought load the player reads "bought <l> of <feed> for <cost> (<run total> this run,
  <barn>)."; the cost is the liters bought times the price (the farm's money before less after when the price is
  unknown).
- **ROBOT-034** With no buying station either the player is warned "<bin> missing, cannot fill the robot's bin at
  <barn> (<l> short)." and the run goes on to the next bin.

## Delivery
- **ROBOT-040** A robot run tips only into the robot's bin: any other unload point the trailer passes with the run's
  feed is not offered to AutoDrive (a log line per point), so it drives on. Bunker silos are left to AutoDrive.
- **ROBOT-041** When the vehicle stands at the bin's pin with feed on board and room in the bin, but the trailer is
  not over the bin's tipping point for 5 seconds, the player is warned "the trailer is not at the robot's <feed>
  tipping point at <2nd target>. Move the 2nd target pin so the trailer stops over it. Stopped.", AutoDrive stops and
  the button switches OFF.
- **ROBOT-042** A run that starts with feed on board takes it to the emptiest bin of the picked barn that takes it,
  at that bin's pin (or the pin the player picked the barn with).
- **ROBOT-043** Fill Robot has no minimum load check before the delivery trip (TRIP-040 doesn't apply).

## End
- **ROBOT-050** When every bin is full or skipped (none waits, see ROBOT-051) the player reads "feeding robot at
  <barn> done." (", <l> bought for <cost>" before the period when the run bought feed) and the job is done.
- **ROBOT-051** When no trip can be planned but a bin waits for other feed on board (ROBOT-012), the run is not done:
  the player is warned "feeding robot at <barn> not done: <feed on board> on board takes the room for the robot's
  <bin> bin. Unload it. Stopped." (the waiting bins joined by ", ", the feed on board by " / "), the run stops where
  it is, without parking, and the button switches OFF.

- **ROBOT-052** When no trip can be planned and a bin still has room that the other trucks are bringing (ROBOT-019),
  or Fill Robot - In Stock finds a bin's feed in stock but all of it kept for the other trucks (instead of out of
  stock, ROBOT-020), the player reads "feeding robot at <barn>: the other trucks are bringing the rest. Done."
  (", <l> bought for <cost>" after "the rest" when the run bought feed) and the job is done. ROBOT-051 still comes
  first.

## Without the robot's tipping points
- **ROBOT-060** When the picked barn's robot has no tipping point the add-on can find, the targets set by hand are
  used: the 2nd target is topped off with the feed selected in AutoDrive. When the add-on filled in the 1st target
  itself the player is warned instead "no AutoDrive target leads over a feeding robot tipping point at <2nd target>.
  Set the 1st target by hand. Stopped." and the run stops.
- **ROBOT-061** That top off needs a feed selected: none, a bale or a milk type warns once "no robot barn found;
  select the feed to top off the 2nd target with."; mineral feed warns once "mineral feed is left to normal
  AutoDrive." and AutoDrive drives as normal.
- **ROBOT-062** It fills the farm's robot bin that takes the feed (the one nearest the 2nd target), else the unload
  point at the 2nd target: "<2nd target> is full of <feed>. Done." when there's no room for the smallest trip; with
  too little at the source "no <feed> left at <1st target>. Done." when the destination has no limit, else "<feed>
  missing, cannot fill <2nd target> (<l> short)." and the run stops.
