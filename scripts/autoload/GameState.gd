extends Node

## Global 1994 arcade state, Darius Gaiden Rank system, difficulty modes,
## and the FULL 7-Stage / 28-Zone Original Darius Branching Pyramid (A .. V')!

signal hud_updated
signal boss_hud_updated(active: bool, boss_name: String, hp_ratio: float)
signal warning_triggered(boss_name: String, boss_subtitle: String)
signal zone_changed(zone_id: String, zone_title: String)
signal floating_text_requested(pos: Vector2, text: String, color: Color)

var save_path := "user://abyssal_hiscore.cfg"

# Exact 28-Zone Pyramid order (1+2+3+4+5+6+7 = 28 zones, authentic Darius Gaiden!)
const ZONE_ORDER: Array[String] = [
	"A",
	"B", "C",
	"D", "E", "F",
	"G", "H", "I", "J",
	"K", "L", "M", "N", "O",
	"P", "Q", "R", "S", "T", "U",
	"V", "W", "X", "Y", "Z", "Z'", "V'",
]

# Authentic Darius Gaiden 28-Zone Data Table (6 animated 3D bosses + late-stage variants + 6 color themes!)
var ZONES: Dictionary = {}

const ZONE_MUSIC := [
	"stage1",
	"stage2", "zone_c",
	"stage3", "zone_e", "zone_f",
	"stage4", "zone_h", "zone_i", "zone_j",
	"stage5", "zone_l", "zone_m", "zone_n", "zone_o",
	"stage6", "zone_q", "zone_r", "zone_s", "zone_t", "zone_u",
	"stage7", "zone_w", "zone_x", "zone_y", "zone_z", "zone_z_prime", "zone_v_prime",
]
const BOSS_MUSIC := {
	"coelacanth": "boss", "anemone": "boss_anemone", "urchin": "boss_urchin",
	"lobster": "boss_lobster", "kraken": "boss_kraken", "manta": "boss_manta",
	"leviathan": "final",
}

const WEAPONS := ["VULCAN","LASER","WAVE","HUNTER","NAPALM","THUNDER","ORBIT","PHOTON"]
var weapon := 0
var speed_index := 1
var shake := true
var demo := false
var records: Array = []
var chain := 0
var chain_time := 0.0
var deaths := 0
var formations := 0
var score: int = 0
var hi_score: int = 1250000
var lives: int = 3
var credits: int = 3
var current_zone: String = "A"
var visited_zones: Array[String] = ["A"]

# 0 = 1994 ARCADE, 1 = MANIAC 90S
var difficulty_mode: int = 0

# Authentic Darius Gaiden dynamic Rank (1.0 .. 16.0)
var rank: float = 1.0
var _rank_timer: float = 0.0

# 1994 Power-up tiers (start lean — earn your power!)
var shot_level: int = 1
var bomb_level: int = 0
var arm_level: int = 0
var shield_hp: int = 0
var bh_bombs: int = 1

var autofire_enabled: bool = true
var scanlines_enabled: bool = true
var wingman_captured: bool = false

var _next_extra_life_score: int = 300000


func _ready() -> void:
	_build_28_zone_pyramid()
	_load_hiscore()


func _build_28_zone_pyramid() -> void:
	# [title, boss_type, boss_name, boss_sub, palette_id, tint_color]
	var specs := [
		# Stage 1 (1)
		["NEO-COLONY SEA",     "coelacanth", "IRON FOSSIL",       "COELACANTH BATTLESHIP", 0, Color(1.0, 1.0, 1.0)],
		# Stage 2 (2)
		["CRIMSON SOLAR SEA",  "anemone",    "ELECTRIC FAN",      "SEA ANEMONE FORTRESS",  1, Color(1.0, 1.0, 1.0)],
		["EMERALD TRENCH",     "urchin",     "CROWN OF THORNS",   "TIDAL MINE LAYER",    2, Color(0.72, 0.92, 1.18)],
		# Stage 3 (3)
		["ORBITAL REEF",       "lobster",    "DUAL SHEARS",       "GIANT ARMORED LOBSTER", 4, Color(1.0, 1.0, 1.0)],
		["SUNKEN CITADEL",     "coelacanth", "FATTY GLUTTON",     "GOLD COELACANTH",       1, Color(1.18, 0.96, 0.56)],
		["DEEP ABYSS RIFT",    "kraken",     "TITANIC LANCE",     "ABYSSAL NAUTILUS",      3, Color(1.0, 1.0, 1.0)],
		# Stage 4 (4)
		["SOLAR CANYON",       "leviathan",  "PRICKLY ANGLER",    "GOLDEN SAWSHARK",       1, Color(1.0, 1.0, 1.0)],
		["NEON CORRIDOR",      "kraken",     "NEON ILLUSION",     "PRISM NAUTILUS",        3, Color(1.15, 0.88, 1.20)],
		["VOLCANIC TRENCH",    "lobster",    "CRUSTY HAMMER",     "CRIMSON CRUSTACEAN",    4, Color(1.18, 0.80, 0.72)],
		["FROST NEBULA",       "manta",      "DEADLY CRESCENT",   "COBALT MANTA RAY",      2, Color(1.0, 1.0, 1.0)],
		# Stage 5 (5)
		["IRON RUINS",         "urchin",     "ANCIENT DOZER",     "BRONZE URCHIN",      4, Color(1.12, 0.88, 0.62)],
		["PLASMA FOUNDRY",     "anemone",    "DANGEROUS BUD",     "PLASMA ANEMONE",        3, Color(1.20, 0.72, 1.05)],
		["STARLIGHT GRAVE",    "coelacanth", "KING FOSSIL II",    "CHROME BIO-BATTLESHIP", 0, Color(0.86, 1.05, 1.18)],
		["ACID OCEAN",         "manta",      "ODIOUS TRIDENT",    "EMERALD MANTA",         2, Color(0.72, 1.18, 0.88)],
		["DARK MATTER SEA",    "kraken",     "VOID NAUTILUS",     "OBSIDIAN SOVEREIGN",    5, Color(0.82, 0.76, 1.16)],
		# Stage 6 (6)
		["RED GIANT ORBIT",    "leviathan",  "RISK STORAGE",      "CRIMSON SAWSHARK",      1, Color(1.24, 0.68, 0.68)],
		["CHROME MEGALOPOLIS", "manta",      "STORM CAUSER",      "TITANIUM MANTA",        0, Color(1.05, 1.05, 1.18)],
		["VIOLET SINGULARITY", "anemone",    "HYPER FAN",         "QUANTUM ANEMONE",       3, Color(1.12, 0.78, 1.24)],
		["HYPER TRENCH",       "lobster",    "DUAL SHEARS II",    "OBSIDIAN LOBSTER",      5, Color(0.88, 0.82, 1.12)],
		["SULFUR ABYSS",       "coelacanth", "IRON FOSSIL II",    "AMBER BATTLESHIP",      4, Color(1.22, 0.86, 0.54)],
		["ZERO-G SANCTUM",     "kraken",     "NEON ILLUSION II",  "HYPER NAUTILUS",        5, Color(1.18, 0.82, 1.25)],
		# Stage 7 — 7 Classic Darius Final Ending Zones! (V, W, X, Y, Z, Z', V')
		["FINAL ZONE: NOVA",   "leviathan",  "GREAT THING",       "ULTIMATE DREADNOUGHT",  5, Color(1.18, 1.06, 0.78)],
		["FINAL ZONE: STORM",  "manta",      "STORM CAUSER EX",   "APEX SKY MANTA",        0, Color(1.16, 0.92, 1.22)],
		["FINAL ZONE: ECLIPSE","urchin",     "ECLIPSE EYE",       "OMEGA MINE LAYER",    3, Color(1.22, 0.70, 0.92)],
		["FINAL ZONE: CRIMSON","lobster",    "VERMILION SHEARS",  "FINAL CRUSTACEAN",      1, Color(1.28, 0.62, 0.62)],
		["FINAL ZONE: ABYSS",  "kraken",     "ABYSSAL EMPEROR",   "FINAL NAUTILUS CORE",   5, Color(0.95, 0.78, 1.28)],
		["FINAL ZONE: CORE",   "coelacanth", "EMPEROR FOSSIL",    "ANCIENT OVERDRIVE",     4, Color(1.26, 0.80, 0.60)],
		["FINAL ZONE: OMEGA",  "leviathan",  "GREAT THING OMEGA", "TRUE FINAL BOSS",       5, Color(1.28, 0.78, 0.86)],
	]

	# Compute exact pyramid topology (round 1..7, row 0..round-1)
	var idx := 0
	for r in range(7):
		var round_num := r + 1
		var next_row_start := idx + round_num
		for k in range(round_num):
			var zid: String = ZONE_ORDER[idx]
			var sp: Array = specs[idx]
			var next_u := ZONE_ORDER[next_row_start + k] if r < 6 else ""
			var next_d := ZONE_ORDER[next_row_start + k + 1] if r < 6 else ""
			ZONES[zid] = {
				"index": idx,
				"round": round_num,
				"row_pos": k,
				"title": sp[0],
				"next_up": next_u,
				"next_down": next_d,
				"boss_type": sp[1],
				"boss_name": sp[2],
				"boss_sub": sp[3],
				"palette": int(sp[4]),
				"boss_tint": sp[5],
				"boss_hp": int(2550 + r * 665 + k * 65),
				"difficulty": 1.12 + float(r) * 0.19 + float(k) * 0.02,
				"duration": 240.0 * [66,68,64,72,66,70,76][r] / [176,184,168,192,178,186,200][r],
				"bgm": ZONE_MUSIC[idx],
				"boss_bgm": BOSS_MUSIC[sp[1]],
			}
			idx += 1


func reset_run() -> void:
	weapon = 0
	score = 0
	lives = 3
	credits = 3
	current_zone = "A"
	visited_zones = ["A"]
	rank = 2.0 if difficulty_mode == 1 else 1.0
	_rank_timer = 0.0
	shot_level = 1
	bomb_level = 0
	arm_level = 0
	shield_hp = 0
	bh_bombs = 1
	wingman_captured = false
	_next_extra_life_score = 300000
	hud_updated.emit()


func tick_rank(delta: float) -> void:
	chain_time -= delta
	if chain_time <= 0:
		chain = 0
	_rank_timer += delta
	var interval := 6.0 if difficulty_mode == 1 else 8.5
	if _rank_timer >= interval:
		_rank_timer = 0.0
		var gear_pressure := float(shot_level + bomb_level + arm_level) * 0.045
		rank = minf(16.0, rank + 0.55 + gear_pressure)
		hud_updated.emit()


func on_player_death_rank_drop() -> void:
	chain = 0
	deaths += 1
	rank = maxf(1.0, rank - 2.8)
	hud_updated.emit()


func get_effective_difficulty(zone_diff: float = 1.15) -> float:
	var mode_mult := 1.24 if difficulty_mode == 1 else 1.0
	var rank_bonus := (rank - 1.0) * 0.052
	return (zone_diff + rank_bonus) * mode_mult


func is_maniac() -> bool:
	return difficulty_mode == 1


func continue_run() -> bool:
	if credits <= 0:
		return false
	credits -= 1
	lives = 3
	score = (score / 10) * 10 + 1
	rank = maxf(1.0, rank - 3.5)
	bomb_level = maxi(0, bomb_level - 2)
	arm_level = 0
	shield_hp = 0
	bh_bombs = 1
	hud_updated.emit()
	return true


func add_credit() -> void:
	credits = mini(9, credits + 1)
	AudioManager.play_sfx("coin")
	hud_updated.emit()


func add_score(points: int, world_pos: Vector2 = Vector2.ZERO, show_popup: bool = false) -> void:
	score += points
	if not demo and score > hi_score:
		hi_score = score
	if score >= _next_extra_life_score:
		_next_extra_life_score += 450000
		lives = mini(5, lives + 1)
		AudioManager.play_sfx("zone_clear")
		if world_pos != Vector2.ZERO:
			floating_text_requested.emit(world_pos + Vector2(0, -8), "1UP!", Color(0.4, 1.0, 0.5))
	if show_popup and world_pos != Vector2.ZERO:
		floating_text_requested.emit(world_pos, str(points), Color(1.0, 0.92, 0.35))
	hud_updated.emit()


func collect_orb(orb_kind: String, world_pos: Vector2) -> void:
	AudioManager.play_sfx("powerup")
	rank = minf(16.0, rank + 0.32)
	match orb_kind:
		"red":
			if shot_level < 5:
				shot_level += 1
				floating_text_requested.emit(world_pos, "SHOT " + get_shot_tier_name(), Color(1.0, 0.45, 0.30))
			else:
				add_score(5000, world_pos, true)
		"green":
			if bomb_level < 8:
				bomb_level += 1
				floating_text_requested.emit(world_pos, "BOMB LV" + str(bomb_level), Color(0.38, 1.0, 0.48))
			else:
				bh_bombs = mini(4, bh_bombs + 1)
				floating_text_requested.emit(world_pos, "B.HOLE+1", Color(0.95, 0.45, 1.0))
		"blue":
			arm_level = mini(8, arm_level + 1)
			shield_hp = mini(get_max_shield_hp(), shield_hp + (2 if arm_level >= 4 else 1))
			floating_text_requested.emit(world_pos, "ARM UP!", Color(0.35, 0.92, 1.0))
		"gold":
			bh_bombs = mini(4, bh_bombs + 1)
			add_score(10000, world_pos, false)
			floating_text_requested.emit(world_pos, "10000 BH+", Color(1.0, 0.90, 0.25))
	hud_updated.emit()


func get_shot_tier_name() -> String:
	return WEAPONS[weapon]


func cycle_weapon() -> void:
	weapon = (weapon + 1) % WEAPONS.size()
	AudioManager.play_sfx(get_shot_tier_name(), 0.0)


func score_enemy(points: int, pos: Vector2) -> void:
	chain += 1
	chain_time = 1.65
	add_score(points * mini(5, 1 + int(chain / 5)), pos, points >= 1500)


func register_score(initials: String) -> void:
	records.append([initials, score])
	records.sort_custom(func(a, b): return a[1] > b[1])
	if records.size() > 10:
		records.pop_back()
	save_hiscore()


func get_shield_color() -> Color:
	if arm_level >= 6:
		return Color(1.0, 0.86, 0.25, 0.78)
	if arm_level >= 3:
		return Color(0.32, 0.88, 1.0, 0.78)
	return Color(0.32, 1.0, 0.52, 0.74)


func get_max_shield_hp() -> int:
	return 1 + mini(5, arm_level)


func get_zone_data(zone_id: String = "") -> Dictionary:
	var key := zone_id if zone_id != "" else current_zone
	return ZONES.get(key, ZONES["A"])


func set_zone(zone_id: String) -> void:
	if not ZONES.has(zone_id):
		return
	current_zone = zone_id
	if not visited_zones.has(zone_id):
		visited_zones.append(zone_id)
	zone_changed.emit(current_zone, str(ZONES[current_zone]["title"]))
	hud_updated.emit()


func save_hiscore() -> void:
	if demo:
		return
	var cfg := ConfigFile.new()
	cfg.set_value("arcade", "hi_score", hi_score)
	cfg.set_value("options", "autofire", autofire_enabled)
	cfg.set_value("options", "scanlines", scanlines_enabled)
	cfg.set_value("options", "difficulty_mode", difficulty_mode)
	cfg.set_value("arcade", "records", records)
	cfg.set_value("options", "speed", speed_index)
	cfg.set_value("options", "shake", shake)
	cfg.save(save_path)


func _load_hiscore() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(save_path) == OK:
		records = cfg.get_value("arcade", "records", [])
		speed_index = clampi(cfg.get_value("options", "speed", 1), 0, 2)
		shake = cfg.get_value("options", "shake", true)
		hi_score = maxi(1250000, int(cfg.get_value("arcade", "hi_score", 1250000)))
		autofire_enabled = bool(cfg.get_value("options", "autofire", true))
		scanlines_enabled = bool(cfg.get_value("options", "scanlines", true))
		difficulty_mode = clampi(int(cfg.get_value("options", "difficulty_mode", 0)), 0, 1)
