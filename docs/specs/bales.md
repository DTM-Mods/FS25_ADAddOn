# Bale Collection (BALE)
With a Courseplay bale collector, Courseplay collects the bales, AutoDrive takes each full load to the 2nd target and
drives back to the field (1st target), and Courseplay carries on until the field is clear.

## The helper
- **BALE-001** Switching the button ON in Bale Collection, on a vehicle Courseplay can collect bales with, sets
  AutoDrive's helper to Courseplay and its start helper on; the settings it had before are kept.
- **BALE-002** Switching the button OFF or picking another mode gives AutoDrive's helper settings back the way they
  were.
- **BALE-003** Pickup trips in Bale Collection are not planned (normal AutoDrive, the helper made sure). On a vehicle
  Courseplay can't collect bales with the player is warned once "this vehicle can't collect bales with Courseplay,
  driving as normal AutoDrive."

## Hand-over to Courseplay
- **BALE-010** Before AutoDrive hands over to Courseplay, both of Courseplay's bale jobs get the center of the field
  the vehicle is on as their field position; with no field there the log says so and Courseplay keeps its own.
- **BALE-011** When AutoDrive starts or restarts Courseplay in Bale Collection, Courseplay's bale job is started
  directly (no field work first), for the vehicle's farm; when that job doesn't validate, AutoDrive's own start runs.
- **BALE-012** On the server (a dedicated server, single player, or the host of a listen server), which is where
  AutoDrive hands over, the bale job's state is taken for the vehicle's owner farm, not a player's farm, and the
  server's AI system starts the job for that farm. It needs no local player and no client connection: on a dedicated
  server (no player, no client) the job starts without a Lua error, and no start request is sent over the network.
- **BALE-013** On a machine that is only a client (no server), the bale job's state is taken for the vehicle's owner
  farm and a start request for that farm is sent to the server; with neither a server nor a client, AutoDrive's own
  start runs.

## The field is clear
- **BALE-020** When Courseplay's bale job ends on the server and the loader isn't full, with nothing loaded and no
  bales of a wrong wrap left, or with bales loaded while the loader changes bale size, the player reads "no bales
  left on the field. Done." and the button switches OFF. A full loader goes to AutoDrive for the delivery.
- **BALE-021** With a parking position set, the vehicle drives there once Courseplay and the AI have let go of it;
  it gives up after 60 seconds, or when the vehicle is gone or the button is back ON.

## In the game
- **BALE-030** On a real field Courseplay collects the bales, AutoDrive delivers each full load and Courseplay
  carries on at the field until it is clear. [manual]
- **BALE-031** On the real dedicated server, with the vehicle bought by a player's farm, the hand-over starts
  Courseplay's bale collection and the server's log has no Lua error from the hand-over. [manual]
