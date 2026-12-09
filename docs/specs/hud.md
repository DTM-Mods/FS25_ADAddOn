# The bar on the AutoDrive window (HUD)
A green bar sits on top of AutoDrive's HUD: the ON/OFF button on the left, the mode box with its drop-down list in
the middle, "ADAddOn" on the right. It is drawn only on players' screens and works with the mouse only.

## The bar
- **HUD-001** The bar is drawn only when the add-on is loaded, the vehicle has the specialization and it is the
  vehicle the player controls or AutoDrive's AI frame is open, and only when AutoDrive's HUD has its header.
- **HUD-002** The bar sits on AutoDrive's header as AutoDrive drew it this frame: same left edge and width as the
  header, its bottom on the header's top. Without a drawn header it uses the HUD's left edge and width and the top of
  the header element (position + height + extra height).
- **HUD-003** The bar is 24 px times the UI scale high (AutoDrive's GUI scale when it is not 0, else the game's UI
  scale) and drawn in AutoDrive's header color.
- **HUD-004** The button shows `textures/button_on.dds` when the vehicle's button is ON and
  `textures/button_off.dds` when it is OFF, in white, 2 px times the UI scale inside the bar at the top and bottom,
  1 px times the UI scale from its left edge, in the 256:208 shape of the texture.
- **HUD-005** "ADAddOn" is written in bold white at 0.6 times the bar height, right-aligned 3 gaps from the bar's
  right edge.

## The mode box and list
- **HUD-010** The mode box sits 3 gaps right of the button, as high as the button, filled in the header color times
  0.55, wide enough for the longest mode name in bold at 0.55 times the bar height plus the arrow and 6 gaps. It
  shows the vehicle's mode in bold white and `textures/arrow_down.dds`, or `textures/arrow_up.dds` while the list
  is open.
- **HUD-011** The open list has one row per mode, in this order: Fill Robot - In Stock, Fill Robot $$$, Milk
  Transport, Bale Collection, Top It Off, Refuel/Repair, Auto. Prod. Refill. Row i lies i bar heights below the bar's bottom, as wide as
  the box, on a new layer over the rest of the HUD.
- **HUD-012** In the list the vehicle's own mode has a row in the header color times 0.5 (alpha 0.95) and its name
  in the header color times 2.2 (blue plus 0.1, each at most 1); the other rows are nearly black (0.02, alpha 0.92)
  with white names; a 1 px frame in the header color runs along the bottom and both sides.
- **HUD-013** An AutoDrive drop-down list that is open (targets, fill types) is drawn again on a new layer, so it lies
  over the bar.
- **HUD-014** The bar, the button, the box and the list look right on AutoDrive's HUD at every UI scale and HUD
  width. [manual]

## Mouse
- **HUD-020** A left click (released) on the button switches the vehicle's button and plays AutoDrive's click sound
  at volume 0.45.
- **HUD-021** A left click (released) on the mode box opens the list, with the click sound.
- **HUD-022** Every click on the bar belongs to the bar and doesn't reach AutoDrive or the world behind it, except
  while the HUD is being moved or an AutoDrive drop-down list is open: then AutoDrive gets the click.
- **HUD-023** While the list is open, a left click released on a row picks that mode (with the click sound) and
  closes the list, and released anywhere else it closes the list. Clicks on a row or on the box go no further; other
  clicks go on as with the list closed: to the bar (HUD-020 to HUD-022), else to AutoDrive.
- **HUD-024** The mouse counts as over the HUD (so the camera doesn't turn) over AutoDrive's own HUD, over the bar of
  AutoDrive's focus vehicle while AutoDrive's HUD is shown, and over the rows of the open list.
