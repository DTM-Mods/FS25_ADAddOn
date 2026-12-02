# Best price (PRICE)
AutoDrive Overdrive's "Best price unload" setting picks the best-paying seller in the unload target's folder. With
the add-on button ON it stays off at the farm's own places (Top It Off fills them) and works at selling points the
farm doesn't own. See BEST_PRICE_NOTES.md.

## The rule
- **PRICE-001** With the button ON and the unload target at a place the farm owns, AutoDrive's best price is OFF;
  at a seller, and always with the button OFF, AutoDrive's own setting for the vehicle applies.
- **PRICE-002** The unloading station nearest the 2nd target, within 60 m, decides: it is own when its placeable
  belongs to the vehicle's farm. A map selling point (no placeable, or another farm) is a seller.
- **PRICE-003** Without a 2nd target or its waypoint, or without an unloading station within 60 m, the target counts
  as own, so best price stays off.
- **PRICE-004** The log says once per target and answer `best price: target '<name>' is own (Top It Off, best price
  off) ('<placeable>', <m> m)` or `... is a seller (best price allowed) ...`.

## In the game
- **PRICE-010** In a real game a truck with best price on and its target at a seller that doesn't buy the load goes
  to a seller in the same folder that does. [manual]
