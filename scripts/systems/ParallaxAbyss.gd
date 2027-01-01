extends Node2D
class_name ParallaxAbyss

## 1994 Taito F3 (320x240) Darius Gaiden Color-Cycling Parallax Backdrop.
## 6 distinct psychedelic multi-stage color-cycling themes covering all 28 Zones!

const VIEW_W := 320.0
const VIEW_H := 240.0
const HORIZON_Y := 156.0
const OCEAN_STRIPS := 12

var _tex_sky_city: Texture2D
var _tex_ocean_pano: Texture2D

var depth := 0.0
var scroll_speed: float = 1.0
var _time: float = 0.0
var _palette_time: float = 0.0
var _theme_id: int = 0
var _boss_alert_blend: float = 0.0
var _boss_phase: int = 0
var _shake_intensity: float = 0.0
var _flash_alpha: float = 0.0

var _sky_scroll: float = 0.0
var _ocean_scroll: float = 0.0
var _stars: Array[Dictionary] = []

# 6 Curated Darius Gaiden color-cycling themes across the 28-Zone Pyramid!
const PALETTE_THEMES := {
	0: [
		# Neo-Colony Dusk -> Electric Cobalt -> Burning Sunset -> Deep Aurora
		{"sky": Color(0.84, 0.42, 0.64), "horizon": Color(1.0, 0.28, 0.42, 0.36), "ocean_far": Color(0.68, 0.38, 0.80), "ocean_near": Color(0.28, 0.42, 0.78), "bg": Color(0.08, 0.02, 0.14)},
		{"sky": Color(0.34, 0.72, 1.0),  "horizon": Color(0.20, 0.94, 1.0, 0.34), "ocean_far": Color(0.26, 0.78, 0.98), "ocean_near": Color(0.12, 0.36, 0.74), "bg": Color(0.02, 0.06, 0.16)},
		{"sky": Color(1.0, 0.56, 0.26),  "horizon": Color(1.0, 0.72, 0.18, 0.38), "ocean_far": Color(0.96, 0.46, 0.30), "ocean_near": Color(0.46, 0.20, 0.32), "bg": Color(0.14, 0.03, 0.05)},
		{"sky": Color(0.32, 0.92, 0.62), "horizon": Color(0.38, 1.0, 0.74, 0.34), "ocean_far": Color(0.26, 0.80, 0.68), "ocean_near": Color(0.18, 0.28, 0.68), "bg": Color(0.02, 0.10, 0.10)},
	],
	1: [
		# Crimson Solar Sea -> Molten Gold -> Neon Magenta
		{"sky": Color(1.0, 0.32, 0.28),  "horizon": Color(1.0, 0.42, 0.18, 0.40), "ocean_far": Color(0.95, 0.32, 0.34), "ocean_near": Color(0.44, 0.14, 0.26), "bg": Color(0.16, 0.02, 0.04)},
		{"sky": Color(1.0, 0.76, 0.24),  "horizon": Color(1.0, 0.88, 0.28, 0.36), "ocean_far": Color(0.92, 0.62, 0.26), "ocean_near": Color(0.42, 0.26, 0.18), "bg": Color(0.14, 0.06, 0.02)},
		{"sky": Color(0.92, 0.28, 0.82), "horizon": Color(1.0, 0.30, 0.88, 0.38), "ocean_far": Color(0.78, 0.28, 0.86), "ocean_near": Color(0.28, 0.14, 0.56), "bg": Color(0.12, 0.02, 0.14)},
	],
	2: [
		# Emerald Trench -> Ultramarine Abyss -> Acid Viridian
		{"sky": Color(0.28, 0.92, 0.64), "horizon": Color(0.32, 1.0, 0.72, 0.36), "ocean_far": Color(0.24, 0.86, 0.70), "ocean_near": Color(0.12, 0.38, 0.48), "bg": Color(0.02, 0.10, 0.08)},
		{"sky": Color(0.32, 0.54, 1.0),  "horizon": Color(0.40, 0.76, 1.0, 0.36), "ocean_far": Color(0.34, 0.60, 1.0),  "ocean_near": Color(0.14, 0.24, 0.62), "bg": Color(0.03, 0.04, 0.18)},
		{"sky": Color(0.72, 0.96, 0.30), "horizon": Color(0.86, 1.0, 0.36, 0.34), "ocean_far": Color(0.54, 0.86, 0.36), "ocean_near": Color(0.18, 0.38, 0.26), "bg": Color(0.05, 0.10, 0.03)},
	],
	3: [
		# Royal Amethyst -> Rose Nebula -> Cyan Frost
		{"sky": Color(0.64, 0.32, 0.98), "horizon": Color(0.88, 0.32, 1.0, 0.38), "ocean_far": Color(0.54, 0.28, 0.92), "ocean_near": Color(0.20, 0.14, 0.54), "bg": Color(0.08, 0.02, 0.16)},
		{"sky": Color(0.98, 0.42, 0.68), "horizon": Color(1.0, 0.56, 0.76, 0.36), "ocean_far": Color(0.84, 0.36, 0.66), "ocean_near": Color(0.36, 0.16, 0.42), "bg": Color(0.14, 0.03, 0.10)},
		{"sky": Color(0.42, 0.88, 1.0),  "horizon": Color(0.68, 0.96, 1.0, 0.36), "ocean_far": Color(0.36, 0.74, 0.96), "ocean_near": Color(0.16, 0.34, 0.58), "bg": Color(0.02, 0.08, 0.14)},
	],
	4: [
		# Copper Industrial -> Volcanic Vermilion -> Twilight Steel
		{"sky": Color(0.92, 0.54, 0.30), "horizon": Color(1.0, 0.62, 0.24, 0.38), "ocean_far": Color(0.78, 0.44, 0.28), "ocean_near": Color(0.36, 0.22, 0.22), "bg": Color(0.12, 0.04, 0.03)},
		{"sky": Color(0.98, 0.28, 0.22), "horizon": Color(1.0, 0.48, 0.16, 0.42), "ocean_far": Color(0.88, 0.24, 0.26), "ocean_near": Color(0.38, 0.12, 0.18), "bg": Color(0.16, 0.02, 0.02)},
		{"sky": Color(0.58, 0.66, 0.86), "horizon": Color(0.74, 0.78, 0.96, 0.34), "ocean_far": Color(0.48, 0.56, 0.78), "ocean_near": Color(0.20, 0.26, 0.42), "bg": Color(0.05, 0.06, 0.12)},
	],
	5: [
		# Stage 7 Final Eclipse -> Blood Horizon -> Hyper Violet Void
		{"sky": Color(0.54, 0.22, 0.78), "horizon": Color(1.0, 0.18, 0.44, 0.42), "ocean_far": Color(0.44, 0.18, 0.68), "ocean_near": Color(0.14, 0.08, 0.34), "bg": Color(0.06, 0.01, 0.10)},
		{"sky": Color(0.96, 0.18, 0.28), "horizon": Color(1.0, 0.32, 0.16, 0.44), "ocean_far": Color(0.86, 0.16, 0.30), "ocean_near": Color(0.30, 0.06, 0.14), "bg": Color(0.14, 0.01, 0.04)},
		{"sky": Color(0.28, 0.76, 0.92), "horizon": Color(0.96, 0.24, 0.88, 0.40), "ocean_far": Color(0.32, 0.56, 0.94), "ocean_near": Color(0.14, 0.18, 0.46), "bg": Color(0.03, 0.04, 0.14)},
	],
}

const BOSS_ALERT_PALETTE := {
	"sky": Color(1.0, 0.18, 0.18),
	"horizon": Color(1.0, 0.14, 0.14, 0.48),
	"ocean_far": Color(0.96, 0.16, 0.22),
	"ocean_near": Color(0.42, 0.06, 0.12),
	"bg": Color(0.20, 0.01, 0.03),
}

var _cur_palette: Dictionary = {}


func _ready() -> void:
	_tex_sky_city = load("res://assets/sprites/bg_sky_city.png")
	_tex_ocean_pano = load("res://assets/sprites/bg_ocean_pano.png")
	for i in range(28):
		_stars.append({
			"x": randf_range(0.0, VIEW_W),
			"y": randf_range(16.0, 96.0),
			"spd": randf_range(6.0, 22.0),
		})
	_cur_palette = PALETTE_THEMES[0][0].duplicate()


func set_zone(zone_id: String) -> void:
	depth = 0.0
	var zd := GameState.get_zone_data(zone_id)
	_theme_id = int(zd.get("palette", 0))
	_palette_time = fmod(float(int(zd.get("index", 0))) * 0.45, 3.0)
	_boss_alert_blend = 0.0
	_boss_phase = 0


func set_boss_alert(active: bool) -> void:
	_boss_alert_blend = 1.0 if active else 0.0


func set_boss_phase(phase: int) -> void:
	_boss_phase = phase


func set_boss_enraged(enraged: bool) -> void:
	_boss_phase = 1 if enraged else 0


func add_shake(amount: float) -> void:
	if GameState.shake:
		_shake_intensity = maxf(_shake_intensity, amount)


func trigger_flash(alpha: float = 0.65) -> void:
	_flash_alpha = maxf(_flash_alpha, alpha)


func _process(delta: float) -> void:
	_time += delta
	var cycle_rate := 0.12
	if _boss_phase == 1:
		cycle_rate = 0.28
	elif _boss_phase >= 2:
		cycle_rate = 0.56
	_palette_time += delta * cycle_rate

	var spd := scroll_speed
	_sky_scroll += 16.0 * spd * delta
	_ocean_scroll += 46.0 * spd * delta

	for s in _stars:
		s["x"] = float(s["x"]) - float(s["spd"]) * spd * delta
		if float(s["x"]) < -2.0:
			s["x"] = VIEW_W + 2.0
			s["y"] = randf_range(16.0, 96.0)

	if _shake_intensity > 0.0:
		_shake_intensity = maxf(0.0, _shake_intensity - delta * 18.0)
		position = Vector2(
			roundf(randf_range(-_shake_intensity, _shake_intensity)),
			roundf(randf_range(-_shake_intensity, _shake_intensity))
		)
	else:
		position = Vector2.ZERO

	if _flash_alpha > 0.0:
		_flash_alpha = maxf(0.0, _flash_alpha - delta * 2.8)

	_update_palette()
	queue_redraw()


func _update_palette() -> void:
	var list: Array = PALETTE_THEMES.get(_theme_id, PALETTE_THEMES[0])
	var count := list.size()
	var idx_f := fmod(_palette_time, float(count))
	var idx_a := int(floor(idx_f)) % count
	var idx_b := (idx_a + 1) % count
	var t := smoothstep(0.0, 1.0, idx_f - floor(idx_f))

	var pal_a: Dictionary = list[idx_a]
	var pal_b: Dictionary = list[idx_b]

	var alert_pulse := 0.0
	if _boss_alert_blend > 0.01:
		alert_pulse = (0.52 + 0.45 * sin(_time * 10.0)) * _boss_alert_blend
	elif _boss_phase >= 2:
		alert_pulse = 0.35 + 0.30 * sin(_time * 8.0)
	elif _boss_phase == 1:
		alert_pulse = 0.20 + 0.16 * sin(_time * 5.0)

	for k in pal_a:
		var c: Color = (pal_a[k] as Color).lerp(pal_b[k] as Color, t)
		if alert_pulse > 0.01:
			c = c.lerp(BOSS_ALERT_PALETTE[k] as Color, alert_pulse)
		_cur_palette[k] = c


func _draw() -> void:
	var sky_tint: Color = _cur_palette["sky"]
	var horizon_col: Color = _cur_palette["horizon"]
	var ocean_far: Color = _cur_palette["ocean_far"]
	var ocean_near: Color = _cur_palette["ocean_near"]
	var bg_col: Color = _cur_palette["bg"]

	draw_rect(Rect2(0.0, 0.0, VIEW_W, VIEW_H), bg_col)

	if _tex_sky_city:
		var tw := float(_tex_sky_city.get_width())
		var sx := floorf(fmod(_sky_scroll, tw))
		draw_texture(_tex_sky_city, Vector2(-sx, 0.0), sky_tint)
		if -sx + tw < VIEW_W:
			draw_texture(_tex_sky_city, Vector2(-sx + tw, 0.0), sky_tint)

	for s in _stars:
		draw_rect(Rect2(floorf(float(s["x"])), floorf(float(s["y"])), 1.0, 1.0), Color(0.95, 0.96, 1.0, 0.55))

	for band in range(5):
		var bell := sin((float(band) / 4.0) * PI)
		var c := Color(horizon_col.r, horizon_col.g, horizon_col.b, horizon_col.a * 0.50 * bell)
		draw_rect(Rect2(0.0, HORIZON_Y - 10.0 + float(band) * 4.0, VIEW_W, 4.0), c)

	if _tex_ocean_pano:
		var ocean_h := VIEW_H - HORIZON_Y
		var strip_dst_h := ocean_h / float(OCEAN_STRIPS)
		var tw := float(_tex_ocean_pano.get_width())
		var th := float(_tex_ocean_pano.get_height())
		var strip_src_h := th / float(OCEAN_STRIPS)

		for i in range(OCEAN_STRIPS):
			var depth := float(i) / float(OCEAN_STRIPS - 1)
			var strip_speed := 0.55 + depth * 2.25
			var sx := floorf(fposmod(_ocean_scroll * strip_speed + 3*sin(_time*3+i), tw))
			var dst_y := HORIZON_Y + float(i) * strip_dst_h
			var src_rect := Rect2(0.0, float(i) * strip_src_h, tw, strip_src_h)
			var tint := ocean_far.lerp(ocean_near, depth)
			var dx := -sx
			while dx < VIEW_W:
				draw_texture_rect_region(_tex_ocean_pano, Rect2(dx, dst_y, tw, strip_dst_h + 1.0), src_rect, tint)
				dx += tw

	# Two silhouette planes frame the playable corridor.
	for layer in range(2):
		var drift := int(_ocean_scroll * (0.65 + layer*1.6))
		var style := (_theme_id + int(self.depth >= 0.5)) % 4
		var ink := Color(0.025,0.035,0.105,0.45+layer*0.24)
		for i in range(8):
			var x := i*52 - drift%52 - 40
			var h := 12 + ((i+drift/52)*17 + layer*11)%32
			var y := 218 if layer else 156
			match style:
				0:
					draw_rect(Rect2(x,y-h,13,h),ink)
					draw_rect(Rect2(x-3,y-h,19,5),ink)
				1:
					draw_rect(Rect2(x,y-h,26,h),ink)
					for j in range(3):
						draw_rect(Rect2(x+3+j*7,y-h+4,3,2),Color(1,0.48,0.16,0.6))
				2:
					draw_colored_polygon(PackedVector2Array([Vector2(x,y),Vector2(x+15,y-h),Vector2(x+44,y)]),ink)
				3:
					draw_rect(Rect2(x,y-h,36,h),ink)
					for j in range(3):
						draw_rect(Rect2(x+j*13,y-h-6,9,6),ink)
	if _flash_alpha > 0.01:
		draw_rect(Rect2(0.0, 0.0, VIEW_W, VIEW_H), Color(1.0, 0.96, 0.92, _flash_alpha))
