# Patch notes

## 1.10.0.0

- Several trucks on one job work together in every planned mode, not only Auto. Prod. Refill (spec TRIP-080..084).
  In game a feeding robot got three trucks all bringing the last load of straw. Every planned trip is now on one list:
  each truck counts what the others bring to the same robot bin, tip, dairy or production (by liters: the planned
  load while it still loads, what is on board on the way to deliver) and what they are about to load at a storage is
  kept for them. Only trucks with the button ON in a planned mode and AutoDrive driving count.
- The modes count each other: a Top It Off truck and an Auto. Prod. Refill truck at one production, a Fill Robot truck
  and a refill truck taking straw from one silo (PROD-014, was PROD-010).
- Fill Robot: a bin's room is less what the others bring; bins no other truck is filling go first (ROBOT-019, was
  ROBOT-010). When what is left is theirs: "feeding robot at <barn>: the other trucks are bringing the rest. Done.";
  In Stock says that instead of "out of stock" when the stock is there but kept for the other trucks (ROBOT-052).
  Fill Robot $$$ buys only what the bin still needs after the others' loads.
- Milk Transport: milk types no other truck is moving go first (MILK-008, was MILK-002); when the barn's milk or the
  dairy's room is the others': "the other trucks are moving the rest of the milk to <2nd target>. Done." (MILK-009).
- Top It Off: the tip's room is less what the others bring ("<2nd target>: the other trucks are bringing the rest.
  Done.", TOP-007), the source's level less what they are about to load ("the other trucks are taking the <fill type>
  left at <1st target>. Done.", TOP-008).
- Bale Collection and Refuel/Repair are unchanged: they plan no loads.

## 1.9.2.0

- Auto. Prod. Refill never moves water (PROD-005, PROD-002): water is left out of a production's inputs, so it is
  never planned, loaded or delivered. In game 2026-12-10 a truck was sent for water and came back full of it with
  nowhere to put it. Productions have auto watering; Top It Off still moves water when the player wants it. A truck
  that starts with water on board stops: "Water on board, Auto. Prod. Refill doesn't move water. Unload it. Stopped."

## 1.9.1.0

- Auto. Prod. Refill also loads from the farm's manure heaps (placeables with spec_manureHeap, e.g. FS25_Fed_Mods_Pack
  manureHeap.xml), with the productions and barns, fullest first (PROD-020, PROD-022). In game 2026-12-10 BGA Nord
  said "Manure out of stock (2,427,040 l short)" with 3.3 million l in the heap, which Top It Off loaded from fine.
  The Fill Robot modes still leave manure heaps out (ROBOT-013).

## 1.9.0.0

- Milk on pallets (spec TRIP-070..073): some maps put a barn's milk out as pallets at the barn instead of into a tank
  with a loading point (NF Marsch 4x: goat milk cans), so nothing saw it. Now a barn's milk pallets count as a source
  everywhere ADAddOn looks for one: Milk Transport and Top It Off at the 1st target, Auto. Prod. Refill in the farm's
  storages. Only the farm's own liquid pallets within 5 m of the barn's pallet spawn places count; pallets loaded on a
  vehicle don't. At the pickup the truck stands still and the milk is pumped the way the pallet's own fill point does
  it: one pallet at a time, the emptiest first, at the pallet's rate (150 l/s when it has none). Empty pallets go
  away. It leaves with the planned amount, or when nothing could be pumped for 2 seconds.
- Auto. Prod. Refill also loads from the farm's animal barns (their loading points: milk tanks, slurry...), after the
  silos, with the productions, fullest first (PROD-020, PROD-022). In game 2026-12-10 the Dairy's milk was reported
  "out of stock" with full cow, buffalo and goat barns. The Fill Robot modes still leave barns out (ROBOT-013).

## 1.8.0.0

- New mode Auto. Prod. Refill (7th in the menu, under Refuel/Repair). Set only the 2nd target at one of your
  productions; each trip fills one of its inputs from your own silos and productions, exactly what it still takes.
  It never buys: an input that runs out is reported and skipped. When nothing is left it says "<production> done."
  and the button goes OFF (spec PROD).
- Several trucks on one production share the work by liters: each counts what the others carry or are about to
  load, and what they are about to load at a silo is kept for them. Inputs no truck is bringing go first, then the
  one with the most room left, decided again at every trip.

## 1.7.0.4

- Picking another mode during a Refuel/Repair run keeps the button ON, so the new mode starts right away, like in
  every other mode. Switching the button OFF still ends the run (RR-029, was RR-025).

## 1.7.0.3

- Milk Transport always delivers to the unload point at the 2nd target (the dairy), never into a feeding robot's bin
  next to it, even a modded robot that would take milk.

## 1.7.0.2

- Fixed: Fill Robot said "feeding robot at <barn> done." while a bin still waited because other feed was on board
  (feed for a bin that is already full, or a load no bin takes). It now warns "feeding robot at <barn> not done:
  <feed> on board takes the room for the robot's <bin> bin. Unload it. Stopped." and stops where it is.

## 1.7.0.1

- Bale Collection works on a dedicated server. When AutoDrive handed the vehicle over to Courseplay, ADAddOn asked
  for the local player and the client connection, which a dedicated server doesn't have: a Lua error, and
  Courseplay's bale job never started. The server now starts the job itself, for the vehicle's farm.
- In single player and on a hosted game the bale job is now set up for the vehicle's farm, not the host player's.

## 1.7.0.0

- Best price works with the add-on on when the unload target is a selling point you don't own (Aldi, Harbor, Train
  Station, a BGA you haven't bought...): AutoDrive's best price setting picks the best-paying seller in the folder.
- Unchanged for your own places: when the unload target is a production, BGA or silo your farm owns, best price stays
  off and Top It Off fills it (your carrots still go to your veggie factory, not the Roadside Stand).
- The unloading station nearest the unload target (within 60 m) decides. No station near the target counts as your
  own, so best price stays off.
- The log says once per target which way it decided: "best price: target '...' is own / a seller".
- Description: Refuel/Repair refuels first, then repairs (it said "the closer one first").

## 1.6.4.3

- Description in GIANTS' ModHub layout (category, price, upkeep or hotkeys at the top).

## 1.6.4.2

- Updated for the current game version: modDesc descVersion 116 (the game build of 2026-10-27; GIANTS TestRunner 0.9.24 accepts only 116).

## 1.6.4.1
- Meets the GIANTS ModHub checks (TestRunner): textures, icon and modDesc brought up to date.
- Errors are no longer hidden: they show in the log.
