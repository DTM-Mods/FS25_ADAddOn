# Specs

What ADAddOn must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**TOP-012**~~ Retired in 1.8.0.0, replaced by TOP-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | modDesc, shipped files, the specialization, the hooks into AutoDrive and Courseplay | `PKG-` |
| [button.md](button.md) | The ON/OFF button and the mode per vehicle: defaults, savegame, multiplayer | `BTN-` |
| [hud.md](hud.md) | The bar on top of the AutoDrive window: layout, colors, mode list, mouse | `HUD-` |
| [trips.md](trips.md) | What the planned modes share: counting, pickup and delivery, loading, end of a run, messages | `TRIP-` |
| [topoff.md](topoff.md) | Top It Off | `TOP-` |
| [milk.md](milk.md) | Milk Transport | `MILK-` |
| [robot.md](robot.md) | Fill Robot - In Stock and Fill Robot $$$ | `ROBOT-` |
| [prod.md](prod.md) | Auto. Prod. Refill | `PROD-` |
| [bales.md](bales.md) | Bale Collection with Courseplay | `BALE-` |
| [refuel.md](refuel.md) | Refuel/Repair | `RR-` |
| [bestprice.md](bestprice.md) | AutoDrive's best price setting with the add-on ON | `PRICE-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, liter; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
