# The button and the mode (BTN)
Each vehicle has its own ON/OFF button and its own mode. Both are kept in the specialization, saved with the vehicle
and the same for every player in a multiplayer game.

## State
- **BTN-001** A vehicle starts with the button OFF and the mode Fill Robot $$$ (mode 1).
- **BTN-002** The modes are numbered 1 Fill Robot $$$, 2 Milk Transport, 3 Bale Collection, 4 Top It Off, 5 Fill
  Robot - In Stock, 6 Refuel/Repair, 7 Auto. Prod. Refill; modes 1 and 5 are the two Fill Robot modes.
- **BTN-003** `getIsADAddOnOn` and `getADAddOnMode` return the vehicle's button and mode; `setADAddOn` and
  `setADAddOnMode` change them.
- **BTN-004** A mode outside 1 to 7 becomes mode 1. Setting the button and mode to what they already are does
  nothing: no event, no new run.

## Savegame
- **BTN-010** The savegame schema has `vehicles.vehicle(?).<mod name>.adAddOn#isOn` (bool, default false) and
  `#mode` (int, default 1).
- **BTN-011** The button and the mode are saved with the vehicle and read back when the savegame loads.
- **BTN-012** A saved mode outside 1 to 7 loads as mode 1. A savegame loaded with "reset vehicles" ignores the saved
  values: button OFF, mode 1.

## Multiplayer
- **BTN-020** A player who joins gets each vehicle's button (bool) and mode (3 bits), in that order; a mode outside
  1 to 7 read there becomes mode 1.
- **BTN-021** A change on the server is broadcast to every client as an `ADAddOnEvent` (the vehicle, the button,
  the mode in 3 bits, in that order). A change on a client goes to the server, which applies it and passes it on to
  every other client, not back to the sender.
- **BTN-022** A received change applies only to a vehicle that is synchronized and has the specialization, and is
  not sent on again from there.
- **BTN-023** Only the server starts or ends work: switching the button there runs the add-on's switch handler, a
  new mode alone runs its mode handler (a change of both at once runs only the switch handler); a client only
  changes and shows the state.
