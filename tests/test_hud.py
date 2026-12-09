"""The bar on the AutoDrive window (docs/specs/hud.md, HUD): what is drawn where, in which color, and the mouse."""
from harness import check, near, new_game, test

W, H = 1920.0, 1080.0
HEADER = (0.2, 0.4, 0.3)
ORDER = ["Fill Robot - In Stock", "Fill Robot $$$", "Milk Transport", "Bale Collection", "Top It Off", "Refuel/Repair",
         "Auto. Prod. Refill"]
HUD = """
    hud = {posX = 0.6, width = 0.3, hudElements = {
        {name = "something"},
        {name = "header", ov = {x = 0.61, y = 0.5, width = 0.28, height = 0.03},
         position = {y = 0.4}, size = {height = 0.02}, extraHeight = 0.01}}}
    AD.AutoDrive.Hud = hud
    v = newVehicle(); controlledVehicle = v
"""


def layout(scale=1.0, bar_x=0.61, bar_y=0.53, bar_w=0.28):
    """The layout the spec describes, worked out here (not read from the mod)."""
    bar_h = 24 * scale / H
    gx, gy = 2 * scale / W, 2 * scale / H
    btn_h = bar_h - 2 * gy
    btn_w = btn_h * 256 / 208 * H / W
    btn_x, btn_y = bar_x + gx / 2, bar_y + gy
    font = bar_h * 0.55
    text_w = max(len(n) for n in ORDER) * font * 0.6 * H / W  # bold glyphs in the harness are 0.6 wide
    arrow_w = btn_h * 0.5 * H / W
    box_x = btn_x + btn_w + 3 * gx
    box_w = text_w + arrow_w + 6 * gx
    return dict(bar=(bar_x, bar_y, bar_w, bar_h), button=(btn_x, btn_y, btn_w, btn_h), gx=gx,
                box=(box_x, btn_y, box_w, btn_h), font=font)


def draw(game):
    game.run("clearDrawn(); AD.AutoDriveHud.drawHud(hud, v)")


def overlay(game, name):
    return game.g.drawnOverlay(name)


def rect_is(r, x, y, w, h):
    return near(r.x, x) and near(r.y, y) and near(r.w, w) and near(r.h, h)


@test
def bar_only_for_the_controlled_vehicle():
    game = new_game()
    game.run(HUD)
    draw(game)
    check(overlay(game, "button_off.dds") is not None, "HUD-001 the bar is drawn for the controlled vehicle")
    game.run("controlledVehicle = newVehicle()")
    game.run("clearDrawn(); AD.AutoDriveHud.drawHud(hud, v)")
    check(len(game.ev("overlays")) == 0 and len(game.ev("texts")) == 0, "HUD-001 not for another vehicle")
    game.run("AD.AutoDrive.aiFrameOpen = true")
    draw(game)
    check(overlay(game, "button_off.dds") is not None, "HUD-001 but while AutoDrive's AI frame is open")
    game.run("AD.AutoDrive.aiFrameOpen = false; controlledVehicle = v; v[ADAddOnSpec.SPEC_TABLE_NAME] = nil")
    draw(game)
    check(len(game.ev("overlays")) == 0, "HUD-001 not for a vehicle without the specialization")
    game = new_game()
    game.run(HUD + "hud.hudElements[2].name = 'body'")
    draw(game)
    check(len(game.ev("overlays")) == 0, "HUD-001 not when AutoDrive's HUD has no header")


@test
def bar_sits_on_the_header():
    game = new_game()
    game.run(HUD)
    draw(game)
    L = layout()
    bar = overlay(game, "ui_elements.png")
    check(rect_is(bar, *L["bar"]), "HUD-002 the bar: the header's left edge and width, on the header's top")
    check(rect_is(bar, *L["bar"][:3], 24 / H), "HUD-003 the bar is 24 px high at UI scale 1")
    check(list(bar.color.values()) == [*HEADER, 1], "HUD-003 the bar is in AutoDrive's header color")
    game.run("hud.hudElements[2].ov = nil")
    draw(game)
    bar = overlay(game, "ui_elements.png")
    check(rect_is(bar, 0.6, 0.4 + 0.02 + 0.01, 0.3, 24 / H),
          "HUD-002 without a drawn header: the HUD's left edge and width, on top of the header element")
    game.run("AD.AutoDrive.settings.guiScale = 1.5")
    draw(game)
    check(near(overlay(game, "ui_elements.png").h, 36 / H), "HUD-003 AutoDrive's GUI scale 1.5: 36 px")
    game.run("AD.AutoDrive.settings.guiScale = 0; g_gameSettings.uiScale = 0.75")
    draw(game)
    check(near(overlay(game, "ui_elements.png").h, 18 / H), "HUD-003 GUI scale 0: the game's UI scale 0.75, 18 px")


@test
def button_and_name():
    game = new_game()
    game.run(HUD)
    draw(game)
    L = layout()
    off = overlay(game, "textures/button_off.dds")
    check(off is not None and overlay(game, "button_on.dds") is None, "HUD-004 OFF shows button_off.dds")
    check(rect_is(off, *L["button"]), "HUD-004 the button: 2 px inside top and bottom, 1 px from the left, 256:208")
    check(list(off.color.values()) == [1, 1, 1, 1], "HUD-004 the button is white")
    game.run("v:setADAddOn(true)")
    draw(game)
    check(overlay(game, "textures/button_on.dds") is not None and overlay(game, "button_off.dds") is None,
          "HUD-004 ON shows button_on.dds")
    name = game.g.drawnText("ADAddOn")
    bar_x, bar_y, bar_w, bar_h = L["bar"]
    check(name is not None and name.bold and name.align == 2 and list(name.color.values()) == [1, 1, 1, 1],
          "HUD-005 'ADAddOn' in bold white, right-aligned")
    check(near(name.size, 0.6 * bar_h) and near(name.x, bar_x + bar_w - 3 * L["gx"]),
          "HUD-005 'ADAddOn' at 0.6 times the bar height, 3 gaps from the right edge")


@test
def mode_box():
    game = new_game()
    game.run(HUD + "v:setADAddOnMode(4)")
    draw(game)
    L = layout()
    box = [r for r in game.ev("rects").values() if rect_is(r, *L["box"])]
    check(len(box) == 1, "HUD-010 the box: 3 gaps right of the button, as high as it, as wide as the longest name")
    check([box[0].r, box[0].g, box[0].b, box[0].a] == [c * 0.55 for c in HEADER] + [1],
          "HUD-010 the box is the header color times 0.55")
    text = game.g.drawnText("Top It Off")
    check(text is not None and text.bold and list(text.color.values()) == [1, 1, 1, 1] and near(text.size, L["font"]),
          "HUD-010 the box shows the vehicle's mode in bold white")
    check(overlay(game, "arrow_down.dds") is not None and overlay(game, "arrow_up.dds") is None,
          "HUD-010 a closed list shows the down arrow")
    game.run("ADAddOn.modeListOpen = true")
    draw(game)
    check(overlay(game, "arrow_up.dds") is not None and overlay(game, "arrow_down.dds") is None,
          "HUD-010 an open list shows the up arrow")


@test
def open_list():
    game = new_game()
    game.run(HUD + "ADAddOn.modeListOpen = true")
    draw(game)
    L = layout()
    box_x, _, box_w, _ = L["box"]
    bar_y, bar_h = L["bar"][1], L["bar"][3]
    rects = list(game.ev("rects").values())
    texts = list(game.ev("texts").values())
    rows = [r for r in rects if r.layer >= 1 and near(r.h, bar_h)]
    check(len(rows) == 7, f"HUD-011 one row per mode: {len(rows)}")
    for i, r in enumerate(rows, 1):
        check(rect_is(r, box_x, bar_y - i * bar_h, box_w, bar_h), f"HUD-011 row {i} lies {i} bar heights below the bar")
    names = [t.str for t in texts if t.str in ORDER and t.y < bar_y]
    check(names == ORDER, f"HUD-011 the list's order: {names}")
    check(all(r.layer >= 1 for r in rows) and min(r.layer for r in rows) > max(
        o.layer for o in game.ev("overlays").values() if "button" in o.filename),
        "HUD-011 the list is on a new layer over the HUD")
    own = rows[1]  # Fill Robot $$$, the vehicle's mode 1
    check([own.r, own.g, own.b, own.a] == [c * 0.5 for c in HEADER] + [0.95],
          "HUD-012 the vehicle's mode: header color times 0.5, alpha 0.95")
    own_text = [t for t in texts if t.str == "Fill Robot $$$" and t.y < bar_y][0]
    expected = [min(1, HEADER[0] * 2.2), min(1, HEADER[1] * 2.2), min(1, HEADER[2] * 2.2 + 0.1), 1]
    check(all(near(a, b) for a, b in zip(own_text.color.values(), expected)),
          "HUD-012 its name in the header color times 2.2, blue plus 0.1")
    for r in rows[:1] + rows[2:]:
        check([r.r, r.g, r.b, r.a] == [0.02, 0.02, 0.02, 0.92], "HUD-012 the other rows are nearly black, alpha 0.92")
    for t in texts:
        if t.str in ORDER and t.y < bar_y and t.str != "Fill Robot $$$":
            check(list(t.color.values()) == [1, 1, 1, 1], f"HUD-012 {t.str} is white")
    frame = [r for r in rects if (r.r, r.g, r.b, r.a) == (*HEADER, 1)]
    last_y = bar_y - 7 * bar_h
    px, py = 1 / W, 1 / H
    check(len(frame) == 3 and rect_is(frame[0], box_x, last_y, box_w, py)
          and rect_is(frame[1], box_x, last_y, px, 7 * bar_h)
          and rect_is(frame[2], box_x + box_w - px, last_y, px, 7 * bar_h),
          "HUD-012 a 1 px header-colored frame along the bottom and both sides")
    # an AutoDrive drop-down list that is open is drawn again over the bar
    game.run("""
        ADAddOn.modeListOpen = false
        AD.AutoDrive.pullDownListExpanded = 1
        hud.hudElements[3] = {state = 2, onDraw = function(self, vehicle, scale) redrawn = {vehicle == v, scale, layers} end}
        hud.hudElements[4] = {state = 1, onDraw = function(self) closedDrawn = true end}
    """)
    draw(game)
    check(game.ev("redrawn ~= nil and redrawn[1] and redrawn[2] == 1 and redrawn[3] >= 1"),
          "HUD-013 an open AutoDrive list is drawn again, on a new layer")
    check(game.ev("closedDrawn") is None, "HUD-013 a closed one isn't")


def click(game, x, y, down=False, up=True, button=1):
    return game.ev(f"AD.AutoDriveHud.mouseEventOnHudElements(hud, v, {x}, {y}, {str(down).lower()}, "
                   f"{str(up).lower()}, {button})")


def center(r):
    return r[0] + r[2] / 2, r[1] + r[3] / 2


@test
def mouse_on_the_bar():
    game = new_game()
    game.run(HUD)
    draw(game)
    L = layout()
    bx, by = center(L["button"])
    check(click(game, bx, by, down=True, up=False) is True and game.ev("v:getIsADAddOnOn()") is False,
          "HUD-022 pressing the button belongs to the bar, the release switches")
    check(click(game, bx, by) is True and game.ev("v:getIsADAddOnOn()") is True, "HUD-020 a left click switches it ON")
    s = game.ev("samples[1]")
    check(s.sample == "click" and s.volume == 0.45, "HUD-020 with AutoDrive's click sound at 0.45")
    click(game, bx, by, button=2)
    check(game.ev("v:getIsADAddOnOn()") is True, "HUD-020 only the left button switches")
    click(game, bx, by)
    check(game.ev("v:getIsADAddOnOn()") is False, "HUD-020 and back OFF")
    check(click(game, *center(L["box"])) is True and game.ev("ADAddOn.modeListOpen") is True,
          "HUD-021 a click on the box opens the list")
    check(len(game.ev("samples")) == 3, "HUD-021 with the click sound")
    game.run("ADAddOn.modeListOpen = false")
    right = (L["bar"][0] + L["bar"][2] - 0.01, L["bar"][1] + L["bar"][3] / 2)
    check(click(game, *right) is True and game.ev("AD.AutoDriveHud.clicks") == 0,
          "HUD-022 a click elsewhere on the bar stays with the bar")
    check(click(game, 0.1, 0.1) == "AutoDrive", "HUD-022 a click off the bar goes to AutoDrive")
    game.run("hud.isMoving = true")
    check(click(game, bx, by) == "AutoDrive" and game.ev("v:getIsADAddOnOn()") is False,
          "HUD-022 while the HUD is moved AutoDrive gets the click")
    game.run("hud.isMoving = false; AD.AutoDrive.pullDownListExpanded = 1")
    check(click(game, bx, by) == "AutoDrive" and game.ev("v:getIsADAddOnOn()") is False,
          "HUD-022 while an AutoDrive list is open AutoDrive gets the click")


@test
def mouse_on_the_open_list():
    game = new_game()
    game.run(HUD + "ADAddOn.modeListOpen = true")
    L = layout()
    bar_y, bar_h = L["bar"][1], L["bar"][3]
    row3 = (L["box"][0] + 0.01, bar_y - 3 * bar_h + bar_h / 2)  # Milk Transport
    check(click(game, *row3, down=True, up=False) is True and game.ev("ADAddOn.modeListOpen") is True,
          "HUD-023 pressing on a row goes no further and keeps the list open")
    check(click(game, *center(L["box"]), down=True, up=False) is True, "HUD-023 pressing on the box goes no further")
    check(click(game, *row3) is True, "HUD-023 a click on a row goes no further")
    check(game.ev("v:getADAddOnMode()") == 2 and game.ev("ADAddOn.modeListOpen") is False,
          "HUD-023 a click on a row picks its mode and closes the list")
    check(len(game.ev("samples")) == 1, "HUD-023 with the click sound")
    game.run("ADAddOn.modeListOpen = true")
    check(click(game, 0.1, 0.1) == "AutoDrive" and game.ev("ADAddOn.modeListOpen") is False,
          "HUD-023 a click elsewhere closes the list and goes on to AutoDrive")
    check(game.ev("v:getADAddOnMode()") == 2 and len(game.ev("samples")) == 1, "HUD-023 and picks nothing")
    game.run("ADAddOn.modeListOpen = true")
    clicks = game.ev("AD.AutoDriveHud.clicks")
    check(click(game, *center(L["button"])) is True and game.ev("ADAddOn.modeListOpen") is False
          and game.ev("v:getIsADAddOnOn()") is True and game.ev("AD.AutoDriveHud.clicks") == clicks,
          "HUD-023 a click on the button closes the list and goes on to the bar, which switches the button")


@test
def mouse_over_the_hud():
    game = new_game()
    game.run(HUD)
    L = layout()
    over = lambda x, y: game.ev(f"AD.AutoDriveHud.isMouseOverHud(AutoDriveHudClass, {x}, {y})")
    game.run("AutoDriveHudClass = {}")
    check(over(*center(L["bar"])) is True, "HUD-024 over the bar of the focus vehicle")
    check(over(0.1, 0.1) is False, "HUD-024 not elsewhere")
    game.run("AutoDriveHudClass.overAutoDrive = true")
    check(over(0.1, 0.1) is True, "HUD-024 over AutoDrive's own HUD")
    game.run("AutoDriveHudClass.overAutoDrive = false")
    row = (L["box"][0] + 0.01, L["bar"][1] - 2 * L["bar"][3] + L["bar"][3] / 2)
    check(over(*row) is False, "HUD-024 a closed list's rows don't count")
    game.run("ADAddOn.modeListOpen = true")
    check(over(*row) is True, "HUD-024 over the open list's rows")
    game.run("AD.AutoDrive.settings.showHUD = false")
    check(over(*center(L["bar"])) is False, "HUD-024 not while AutoDrive's HUD is hidden")
