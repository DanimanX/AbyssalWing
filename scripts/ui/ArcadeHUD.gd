extends Control
class_name ArcadeHUD

## Authentic 1994 Taito F3 (320x240) Bitmap-Font Arcade HUD!
## Renders 100% of text via the chunky 8x8 pixel-art atlas (arcade_font_8x8.png) —
## ZERO smooth modern system fonts anywhere. Exact 2x integer scale to H700 640x480!

const VIEW_W := 320.0
const VIEW_H := 240.0

var _font_atlas: Texture2D
var _tex_life: Texture2D
var _tex_title_art: Texture2D
var _time: float = 0.0

var mode: String = "title"  # "title", "playing", "zone_select", "paused", "continue", "gameover", "victory"
var bonus := 0
var track := 0
var cursor := 0
var initials := "AAA"
var pause_index: int = 0
var continue_timer: float = 9.9

var boss_active: bool = false
var boss_name: String = ""
var boss_hp_ratio: float = 0.0
var warning_timer: float = 0.0
var warning_boss_name: String = ""
var warning_boss_sub: String = ""

var zone_banner_timer: float = 0.0
var zone_banner_text: String = ""
var zone_banner_sub: String = ""

var branch_up: String = "B"
var branch_down: String = "C"
var branch_choice: int = 0

var _popups: Array[Dictionary] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_font_atlas = load("res://assets/sprites/arcade_font_8x8.png")
	_tex_life = load("res://assets/sprites/hud_life.png")
	_tex_title_art = load("res://assets/sprites/title_art.png")

	GameState.boss_hud_updated.connect(_on_boss_hud)
	GameState.warning_triggered.connect(_on_warning)
	GameState.zone_changed.connect(_on_zone_changed)
	GameState.floating_text_requested.connect(_on_floating_text)


func _on_boss_hud(active: bool, bname: String, ratio: float) -> void:
	boss_active = active
	boss_name = bname
	boss_hp_ratio = ratio


func _on_warning(bname: String, bsub: String) -> void:
	warning_boss_name = bname
	warning_boss_sub = bsub
	warning_timer = 2.9


func _on_zone_changed(zone_id: String, title: String) -> void:
	zone_banner_text = "ZONE " + zone_id
	zone_banner_sub = title
	zone_banner_timer = 2.4


func _on_floating_text(pos: Vector2, txt: String, col: Color) -> void:
	if _popups.size() >= 18:
		_popups.pop_front()
	_popups.append({
		"pos": pos,
		"text": txt.to_upper(),
		"color": col,
		"age": 0.0,
		"dur": 0.85,
	})


func _process(delta: float) -> void:
	_time += delta
	if mode == "playing" and warning_timer > 0.0:
		warning_timer = maxf(0.0, warning_timer - delta)
	if mode == "playing" and zone_banner_timer > 0.0:
		zone_banner_timer = maxf(0.0, zone_banner_timer - delta)

	for i in range(_popups.size() - 1, -1, -1):
		var p: Dictionary = _popups[i]
		p["age"] = float(p["age"]) + delta
		p["pos"] = (p["pos"] as Vector2) + Vector2(0.0, -16.0 * delta)
		if float(p["age"]) >= float(p["dur"]):
			_popups.remove_at(i)

	queue_redraw()


func _draw_px_text(x: float, y: float, text: String, col: Color = Color.WHITE, scale_i: int = 1, centered: bool = false) -> void:
	if not _font_atlas:
		return
	var upper := text.to_upper()
	var step := float(8 * scale_i)
	var start_x := x
	if centered:
		start_x = floorf((VIEW_W - float(upper.length()) * step) * 0.5)
	else:
		start_x = floorf(x)
	var py := floorf(y)

	for i in range(upper.length()):
		var code := upper.unicode_at(i)
		if code < 32 or code > 95:
			code = 32
		var idx := code - 32
		var gx := float((idx % 16) * 8)
		var gy := float((idx / 16) * 8)
		var src := Rect2(gx, gy, 8.0, 8.0)
		var dst := Rect2(start_x + float(i) * step, py, step, step)
		draw_texture_rect_region(_font_atlas, dst, src, col)


func _draw() -> void:
	if mode in ["results","sound","initials","records"]:
		_draw_panel()
		return
	# 1. Floating arcade score/powerup popups
	for p in _popups:
		var t := float(p["age"]) / float(p["dur"])
		var c: Color = p["color"]
		c.a = 1.0 - t
		var pos: Vector2 = p["pos"]
		_draw_px_text(clampf(pos.x, 4.0, VIEW_W - 64.0), clampf(pos.y, 26.0, VIEW_H - 34.0), str(p["text"]), c)

	# 2. Gameplay HUD
	if mode != "title":
		_draw_gameplay_hud()

	if GameState.demo:
		_draw_px_text(0,42,"DEMO   INSERT COIN",Color.GOLD,1,true)
	elif mode == "playing" and GameState.chain >= 5:
		_draw_px_text(242,29,"%03d X%d" % [GameState.chain,mini(5,1+int(GameState.chain/5))],Color.GOLD)
	# 3. Zone Intro Banner
	if mode == "playing" and zone_banner_timer > 0.0:
		var env := clampf(minf(zone_banner_timer, 2.4 - zone_banner_timer) * 2.5, 0.0, 1.0)
		draw_rect(Rect2(60, 92, 200, 36), Color(0.03, 0.02, 0.10, 0.80 * env))
		draw_rect(Rect2(60, 92, 200, 1), Color(0.32, 0.90, 1.0, env))
		draw_rect(Rect2(60, 127, 200, 1), Color(1.0, 0.35, 0.25, env))
		_draw_px_text(0, 98, zone_banner_text, Color(1.0, 0.88, 0.25, env), 2, true)
		_draw_px_text(0, 116, zone_banner_sub, Color(0.65, 0.95, 1.0, env), 1, true)

	# 4. Iconic 1994 Darius Gaiden WARNING!! Alert Banner
	if mode == "playing" and warning_timer > 0.0:
		_draw_boss_warning()

	# 5. Mode Screens
	match mode:
		"title":
			_draw_title_screen()
		"zone_select":
			_draw_zone_select()
		"paused":
			_draw_pause_menu()
		"continue":
			_draw_continue_screen()
		"gameover":
			_draw_gameover_screen()
		"victory":
			_draw_victory_screen()

	# 6. Authentic 1994 Arcade CRT Scanlines (every 2px at 320x240)
	if GameState.scanlines_enabled:
		var sc := Color(0.0, 0.0, 0.0, 0.14)
		for y in range(0, int(VIEW_H), 2):
			draw_rect(Rect2(0.0, float(y), VIEW_W, 1.0), sc)


func _draw_gameplay_hud() -> void:
	# Compact 1994 top & bottom HUD bars (leaving max vertical playfield!)
	draw_rect(Rect2(0, 0, VIEW_W, 24), Color(0.02, 0.01, 0.06, 0.72))
	draw_rect(Rect2(0, 23, VIEW_W * 0.5, 1), Color(0.24, 0.86, 1.0, 0.70))
	draw_rect(Rect2(VIEW_W * 0.5, 23, VIEW_W * 0.5, 1), Color(1.0, 0.26, 0.22, 0.70))

	draw_rect(Rect2(0, VIEW_H - 26, VIEW_W, 26), Color(0.02, 0.01, 0.06, 0.80))
	draw_rect(Rect2(0, VIEW_H - 26, VIEW_W * 0.5, 1), Color(0.24, 0.86, 1.0, 0.70))
	draw_rect(Rect2(VIEW_W * 0.5, VIEW_H - 26, VIEW_W * 0.5, 1), Color(1.0, 0.26, 0.22, 0.70))

	# TOP LEFT: 1UP + 7-digit Score + Mini Silver Hawks
	_draw_px_text(6, 3, "1UP", Color(1.0, 0.48, 0.22))
	_draw_px_text(6, 12, "%07d" % GameState.score, Color(0.96, 0.98, 1.0))
	if _tex_life:
		for i in range(maxi(0, GameState.lives)):
			draw_texture(_tex_life, Vector2(6.0 + float(i) * 11.0, 25.0))

	# TOP CENTER: HI-SCORE + Boxed ZONE Emblem (authentic Darius Gaiden 1994!)
	_draw_px_text(86, 3, "HI-SCORE", Color(1.0, 0.48, 0.22))
	_draw_px_text(90, 12, "%07d" % GameState.hi_score, Color(1.0, 0.92, 0.45))

	# Boxed ZONE letter + STAGE X/7 (authentic Darius Gaiden 1994!)
	draw_rect(Rect2(166, 2, 38, 19), Color(0.05, 0.03, 0.14))
	draw_rect(Rect2(166, 2, 38, 19), Color(1.0, 0.86, 0.25), false, 1.0)
	var cur_rd := int(GameState.get_zone_data().get("round", 1))
	_draw_px_text(168, 3, "ST%d" % cur_rd, Color(1.0, 0.86, 0.25))
	_draw_px_text(177, 11, GameState.current_zone, Color(1.0, 1.0, 1.0))

	# TOP RIGHT: RANK + CREDIT + BH BOMBS
	_draw_px_text(212, 3, "RK:%02d" % int(GameState.rank), Color(1.0, 0.35, 0.55))
	_draw_px_text(262, 3, "CR:%02d" % GameState.credits, Color(0.95, 0.96, 1.0))
	var bh_s := "BH:%d" % GameState.bh_bombs
	if GameState.autofire_enabled:
		bh_s += " AUTO"
	_draw_px_text(212, 12, bh_s, Color(0.55, 0.88, 1.0))

	# BOTTOM ROW 1: SHOT / BOMB / ARM compact 8-block arcade gauges
	var y1 := VIEW_H - 22.0
	_draw_gauge(6, y1, "S", GameState.shot_level, 5, Color(1.0, 0.84, 0.20), Color(1.0, 0.52, 0.16))
	_draw_gauge(86, y1, "B", GameState.bomb_level, 8, Color(1.0, 0.30, 0.22), Color(1.0, 0.46, 0.22))
	var arm_col := GameState.get_shield_color()
	arm_col.a = 1.0
	_draw_gauge(166, y1, "A", GameState.arm_level, 8, arm_col, Color(0.32, 0.84, 1.0))
	_draw_px_text(250, y1, "SHD:%d" % GameState.shield_hp, arm_col if GameState.shield_hp > 0 else Color(0.55, 0.32, 0.38))

	# BOTTOM ROW 2: BOSS HP BAR or Mode/Weapon Status
	var y2 := VIEW_H - 11.0
	if boss_active:
		_draw_px_text(6, y2, boss_name.left(15), Color(1.0, 0.40, 0.28))
		var bx := 132.0
		var bw := 182.0
		draw_rect(Rect2(bx - 1, y2, bw + 2, 8), Color(0.08, 0.05, 0.14))
		draw_rect(Rect2(bx - 1, y2, bw + 2, 8), Color(0.82, 0.86, 0.96), false, 1.0)
		var segs := 30
		var lit := int(ceil(boss_hp_ratio * float(segs)))
		var sw := (bw - float(segs)) / float(segs)
		for i in range(segs):
			var sx := bx + float(i) * (sw + 1.0)
			if i < lit:
				var frac := float(i) / float(segs - 1)
				var sc := Color(0.96, 0.16, 0.14).lerp(Color(1.0, 0.88, 0.22), frac)
				draw_rect(Rect2(sx, y2 + 1.0, sw, 6.0), sc)
			else:
				draw_rect(Rect2(sx, y2 + 1.0, sw, 6.0), Color(0.18, 0.12, 0.22))
	else:
		var m_lbl := "MANIAC" if GameState.is_maniac() else "94-ARC"
		_draw_px_text(6, y2, "WPN:" + GameState.get_shot_tier_name() + " LV" + str(GameState.shot_level) + "  MODE:" + m_lbl, Color(0.66, 0.78, 0.94))


func _draw_gauge(x: float, y: float, lbl: String, val: int, max_v: int, fill_c: Color, lbl_c: Color) -> void:
	_draw_px_text(x, y, lbl, lbl_c)
	var gx := x + 12.0
	for i in range(max_v):
		var rx := gx + float(i) * 7.0
		draw_rect(Rect2(rx, y + 1, 5, 6), Color(0.14, 0.12, 0.22))
		if i < val:
			draw_rect(Rect2(rx, y + 1, 5, 6), fill_c)
		else:
			draw_rect(Rect2(rx, y + 1, 5, 6), Color(0.32, 0.30, 0.44), false, 1.0)


func _draw_boss_warning() -> void:
	var blink := (int(_time * 12.0) % 2) == 0
	draw_rect(Rect2(14, 72, VIEW_W - 28, 76), Color(0.14, 0.01, 0.03, 0.88))
	var border_c := Color(1.0, 0.22, 0.16) if blink else Color(1.0, 0.78, 0.18)
	draw_rect(Rect2(14, 72, VIEW_W - 28, 2), border_c)
	draw_rect(Rect2(14, 146, VIEW_W - 28, 2), border_c)
	_draw_px_text(0, 80, "WARNING!!", Color(1.0, 0.22, 0.16) if blink else Color(1.0, 0.85, 0.25), 2, true)
	_draw_px_text(0, 102, "A HUGE BATTLESHIP", Color(1.0, 0.90, 0.50), 1, true)
	_draw_px_text(0, 116, warning_boss_name, Color(0.35, 0.95, 1.0), 1, true)
	_draw_px_text(0, 130, "IS APPROACHING FAST!", Color(1.0, 0.60, 0.48), 1, true)


func _draw_title_screen() -> void:
	if _tex_title_art:
		draw_texture(_tex_title_art, Vector2.ZERO)

	draw_rect(Rect2(0, 0, VIEW_W, 18), Color(0.02, 0.01, 0.06, 0.72))
	draw_rect(Rect2(0, 166, VIEW_W, 74), Color(0.02, 0.01, 0.06, 0.82))

	# Top Arcade Cabinet Header
	_draw_px_text(0, 5, "HI-SCORE %07d  CR:%02d" % [GameState.hi_score, GameState.credits], Color(1.0, 0.86, 0.30), 1, true)

	# Bold 1994 2x Chunky Pixel Arcade Title!
	draw_rect(Rect2(44, 24, 232, 42), Color(0.03, 0.01, 0.08, 0.74))
	draw_rect(Rect2(44, 24, 232, 1), Color(1.0, 0.28, 0.20))
	draw_rect(Rect2(44, 65, 232, 1), Color(0.24, 0.88, 1.0))
	_draw_px_text(0, 30, "ABYSSAL WING", Color(1.0, 0.26, 0.18), 2, true)
	_draw_px_text(0, 29, "ABYSSAL WING", Color(1.0, 0.86, 0.26), 2, true)
	_draw_px_text(0, 52, "FM METAL EDITION  1994", Color(0.55, 0.95, 1.0), 1, true)

	# Difficulty Mode Selector (Left/Right!)
	var d_arc := Color(1.0, 0.90, 0.25) if GameState.difficulty_mode == 0 else Color(0.52, 0.56, 0.68)
	var d_man := Color(1.0, 0.30, 0.36) if GameState.difficulty_mode == 1 else Color(0.52, 0.56, 0.68)
	_draw_px_text(22, 173, (">1994 ARCADE<" if GameState.difficulty_mode == 0 else " 1994 ARCADE "), d_arc)
	_draw_px_text(184, 173, (">MANIAC 90S<" if GameState.difficulty_mode == 1 else " MANIAC 90S "), d_man)

	if int(_time * 3.0) % 2 == 0:
		_draw_px_text(0, 190, "INSERT COIN   PRESS START", Color(1.0, 0.95, 0.40), 1, true)

	_draw_px_text(0, 206, "Z/A:FIRE  X/B:B.HOLE  C/L1:WPN", Color(0.88, 0.92, 1.0), 1, true)
	_draw_px_text(0, 220, "UP SOUND TEST    DOWN TOP 10", Color(0.50, 0.74, 0.92), 1, true)


func _draw_zone_select() -> void:
	draw_rect(Rect2(8, 24, VIEW_W - 16, 192), Color(0.03, 0.02, 0.10, 0.94))
	draw_rect(Rect2(8, 24, VIEW_W - 16, 192), Color(0.32, 0.88, 1.0), false, 1.0)
	var cur_rd := int(GameState.get_zone_data().get("round", 1))
	_draw_px_text(0, 30, "ZONE %s CLEAR! (STG %d/7)" % [GameState.current_zone, cur_rd], Color(1.0, 0.88, 0.25), 1, true)

	# Full 28-Node / 7-Column Original Darius Branching Pyramid Mini-Map!
	var node_pos := {}
	var idx := 0
	var x0 := 24.0
	var col_step := 23.0
	var row_step := 17.0
	for r in range(7):
		var cnt := r + 1
		var cx := x0 + float(r) * col_step
		var start_y := 118.0 - float(cnt - 1) * row_step * 0.5
		for k in range(cnt):
			var zid: String = GameState.ZONE_ORDER[idx]
			node_pos[zid] = Vector2(cx, start_y + float(k) * row_step)
			idx += 1

	# Connecting pyramid edges
	for zid in GameState.ZONE_ORDER:
		var zd := GameState.get_zone_data(zid)
		var p0: Vector2 = node_pos[zid]
		var nu: String = str(zd["next_up"])
		var nd: String = str(zd["next_down"])
		if nu != "":
			var lit_u: bool = GameState.visited_zones.has(zid) and (GameState.visited_zones.has(nu) or (zid == GameState.current_zone and branch_choice == 0))
			draw_line(p0, node_pos[nu], Color(0.42, 0.95, 1.0) if lit_u else Color(0.24, 0.30, 0.48), 1.0)
		if nd != "":
			var lit_d: bool = GameState.visited_zones.has(zid) and (GameState.visited_zones.has(nd) or (zid == GameState.current_zone and branch_choice == 1))
			draw_line(p0, node_pos[nd], Color(0.42, 0.95, 1.0) if lit_d else Color(0.24, 0.30, 0.48), 1.0)

	# Draw all 28 Zone nodes
	var blink := (int(_time * 10.0) % 2) == 0
	for zid in GameState.ZONE_ORDER:
		var pos: Vector2 = node_pos[zid]
		var is_sel: bool = (zid == branch_up and branch_choice == 0) or (zid == branch_down and branch_choice == 1)
		var is_cur: bool = (zid == GameState.current_zone)
		var visited: bool = GameState.visited_zones.has(zid)
		var c := Color(0.22, 0.24, 0.38)
		var r_px := 4.0
		if is_sel:
			c = Color(1.0, 0.88, 0.22) if blink else Color(1.0, 0.44, 0.20)
			r_px = 6.0
		elif is_cur:
			c = Color(1.0, 1.0, 1.0)
			r_px = 5.0
		elif visited:
			c = Color(0.26, 0.88, 1.0)
			r_px = 4.5
		draw_circle(pos, r_px, c)
		if is_sel or is_cur:
			draw_arc(pos, r_px + 1.0, 0.0, TAU, 12, Color.WHITE, 1.0)

	# UP / DOWN Route Info Cards on Right
	var up_d := GameState.get_zone_data(branch_up)
	var dn_d := GameState.get_zone_data(branch_down)
	_draw_route_box(Rect2(174, 52, 130, 56), "UP: ZONE " + branch_up, str(up_d["title"]), str(up_d["boss_name"]), branch_choice == 0)
	_draw_route_box(Rect2(174, 120, 130, 56), "DN: ZONE " + branch_down, str(dn_d["title"]), str(dn_d["boss_name"]), branch_choice == 1)
	_draw_px_text(0, 198, "UP/DN:SELECT   FIRE:WARP", Color(1.0, 0.90, 0.35), 1, true)


func _draw_route_box(rect: Rect2, head: String, zone_t: String, boss_s: String, sel: bool) -> void:
	draw_rect(rect, Color(0.14, 0.09, 0.26) if sel else Color(0.06, 0.05, 0.14))
	draw_rect(rect, Color(1.0, 0.86, 0.24) if sel else Color(0.34, 0.42, 0.58), false, 1.0)
	_draw_px_text(rect.position.x + 4, rect.position.y + 6, (">" if sel else " ") + head, Color(1.0, 0.88, 0.28) if sel else Color(0.76, 0.82, 0.92))
	_draw_px_text(rect.position.x + 4, rect.position.y + 22, zone_t.left(15), Color(0.48, 0.94, 1.0))
	_draw_px_text(rect.position.x + 4, rect.position.y + 38, boss_s.left(15), Color(1.0, 0.46, 0.34))


func _draw_pause_menu() -> void:
	draw_rect(Rect2(60, 48, 200, 160), Color(0.03, 0.02, 0.10, 0.94))
	draw_rect(Rect2(60, 48, 200, 160), Color(0.36, 0.88, 1.0), false, 1.0)
	_draw_px_text(0, 66, "PAUSED", Color(1.0, 0.88, 0.26), 2, true)
	var items: Array[String] = [
		"RESUME",
		"AUTO-FIRE:" + ("ON" if GameState.autofire_enabled else "OFF"),
		"SCANLINES:" + ("ON" if GameState.scanlines_enabled else "OFF"),
		"SPEED:%d" % (GameState.speed_index+1),
		"SHAKE:" + ("ON" if GameState.shake else "OFF"),
		"TITLE SCREEN",
		"QUIT GAME",
	]
	for i in range(items.size()):
		var sel: bool = (i == pause_index)
		var col := Color(1.0, 0.88, 0.28) if sel else Color(0.84, 0.90, 0.96)
		var txt: String = (">" + items[i] + "<") if sel else items[i]
		_draw_px_text(0, 92.0 + float(i) * 16.0, txt, col, 1, true)


func _draw_continue_screen() -> void:
	draw_rect(Rect2(50, 68, 220, 102), Color(0.06, 0.02, 0.10, 0.92))
	draw_rect(Rect2(50, 68, 220, 102), Color(1.0, 0.38, 0.24), false, 1.0)
	_draw_px_text(0, 78, "CONTINUE?", Color(1.0, 0.88, 0.26), 2, true)
	_draw_px_text(0, 104, str(maxi(0, int(ceil(continue_timer)))), Color(0.38, 0.95, 1.0), 2, true)
	_draw_px_text(0, 132, "CREDITS: %02d" % GameState.credits, Color(0.95, 0.96, 1.0), 1, true)
	_draw_px_text(0, 150, "PRESS FIRE / START", Color(1.0, 0.56, 0.28), 1, true)


func _draw_gameover_screen() -> void:
	draw_rect(Rect2(44, 74, 232, 88), Color(0.06, 0.02, 0.08, 0.92))
	draw_rect(Rect2(44, 74, 232, 88), Color(1.0, 0.26, 0.22), false, 1.0)
	_draw_px_text(0, 86, "GAME OVER", Color(1.0, 0.28, 0.22), 2, true)
	_draw_px_text(0, 116, "SCORE %07d" % GameState.score, Color(1.0, 0.90, 0.35), 1, true)
	_draw_px_text(0, 140, "FIRE FOR RANKING", Color(0.84, 0.94, 1.0), 1, true)


func _draw_victory_screen() -> void:
	draw_rect(Rect2(16, 44, 288, 150), Color(0.03, 0.04, 0.14, 0.94))
	draw_rect(Rect2(16, 44, 288, 150), Color(0.36, 0.94, 1.0), false, 1.0)
	_draw_px_text(0, 54, "ALL 7 CLEAR!", Color(1.0, 0.88, 0.26), 2, true)
	_draw_px_text(0, 78, "ENDING ZONE " + GameState.current_zone + " ACHIEVED", Color(0.45, 0.95, 1.0), 1, true)
	_draw_px_text(0, 98, "ROUTE:" + "-".join(GameState.visited_zones), Color(1.0, 0.68, 0.36), 1, true)
	_draw_px_text(0, 118, "SCORE   %07d" % GameState.score, Color(0.96, 0.98, 1.0), 1, true)
	_draw_px_text(0, 134, "HI-SCR  %07d" % GameState.hi_score, Color(1.0, 0.86, 0.30), 1, true)
	_draw_px_text(0, 152, "FM METAL EDITION", Color(0.62, 0.82, 1.0), 1, true)
	_draw_px_text(0, 172, "FIRE FOR RANKING", Color(0.70, 0.96, 1.0), 1, true)

func _draw_panel() -> void:
	draw_rect(Rect2(18,20,284,200),Color("070c21f2"))
	draw_rect(Rect2(18,20,284,200),Color("42bdda"),false)
	var titles := {"results":"ZONE CLEAR","sound":"SOUND TEST","initials":"YOUR NAME","records":"TOP 10"}
	_draw_px_text(0,34,titles[mode],Color.GOLD,2,true)
	var hint := "FIRE TO RETURN"
	match mode:
		"results":
			_draw_px_text(0,76,"FORMATIONS  %02d" % GameState.formations,Color.CYAN,1,true)
			_draw_px_text(0,96,"NO MISS  +50000" if GameState.deaths == 0 else "SHIPS LOST  %d" % GameState.deaths,Color.WHITE,1,true)
			_draw_px_text(0,119,"BONUS  %06d" % bonus,Color.GOLD,1,true)
			_draw_px_text(0,153,"%09d" % GameState.score,Color.WHITE,2,true)
			hint = "FIRE TO ADVANCE"
		"sound":
			_draw_px_text(0,80,"<  %02d / %02d  >" % [track+1,AudioManager.TRACKS.size()],Color.CYAN,1,true)
			_draw_px_text(0,108,AudioManager.NAMES[track],Color.WHITE,1,true)
			_draw_px_text(0,151,"FM + PSG    LEFT / RIGHT",Color.GOLD,1,true)
		"initials":
			for i in range(3):
				_draw_px_text(116+36*i,94,initials[i],Color.GOLD if i==cursor else Color.WHITE,2)
			_draw_px_text(0,145,"ARROWS TO EDIT",Color.CYAN,1,true)
			hint = "FIRE TO SAVE"
		"records":
			for i in range(10):
				var entry := "---   ---------"
				if i < GameState.records.size():
					entry = "%s   %09d" % GameState.records[i]
				_draw_px_text(0,61+i*13,"%02d   " % (i+1)+entry,Color.GOLD if i==0 else Color.WHITE,1,true)
	_draw_px_text(0,202,hint,Color.CYAN,1,true)
