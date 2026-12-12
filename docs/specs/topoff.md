# Top It Off (TOP)
Moves the fill type selected in AutoDrive from the loading point (1st target) to the tip (2nd target) until the tip is
full. Each load is only what the tip still takes, so the tip never overfills.

## Planning
- **TOP-001** Top It Off needs a fill type selected in AutoDrive; with none, or a bale type (ROUNDBALE...,
  SQUAREBALE...), the player is warned once "select the fill type to top off <2nd target> with." and AutoDrive drives
  as normal. Silage and anything else that can be baled is fine.
- **TOP-002** The tip is the unload point at the 2nd target (see TRIP-021), never a feeding robot's storage. Without
  one the player is warned once "nothing that takes <fill type> found at <2nd target>, driving as normal AutoDrive."
- **TOP-003** Each load is the tip's room, but no more than the source has (with what is already on board) and the
  vehicle holds. A buying station, or no source found, doesn't limit it.
- **TOP-004** When the tip's room is under the smallest trip (see TRIP-013, with the tip's size), the player reads
  "<2nd target> is full of <fill type>. Done." and the job is done.
- **TOP-005** The source is taken down to 250 l (or a full vehicle, when it holds less): with less there, on board
  included, the player is warned "Out of <fill type> at <1st target>." and the run stops.
- **TOP-006** A vehicle that can't carry the fill type: the player is warned once "this vehicle can't carry
  <fill type>, driving as normal AutoDrive."

## With other trucks
- **TOP-007** The tip's room is less what the other trucks bring to it (TRIP-082). When it had room for the smallest
  trip but what is left after theirs doesn't, the player reads "<2nd target>: the other trucks are bringing the rest.
  Done." and the job is done.
- **TOP-008** The source's level is less what the other trucks are going to load there (TRIP-083). When it had enough
  (TOP-005) but what is left after theirs doesn't, the player reads "the other trucks are taking the <fill type> left
  at <1st target>. Done." and the job is done.

## At the tip
- **TOP-030** When the tip is full with load still on board for 5 seconds (it got filled from somewhere else), the
  player is warned "Overfill detected.", AutoDrive stops and the button switches OFF.
