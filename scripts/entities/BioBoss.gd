extends Node2D
class_name BioBoss

## 6 Pre-Rendered Animated 3D Biomechanical Marine Bosses (Zero Runtime 3D Cost!):
## - coelacanth: IRON FOSSIL (chomping 3D jaw + flexing 3-thruster tail)
## - leviathan:  GREAT THING (spinning 3D chainsaw snout + aggressive lunges)
## - kraken:     NEON ILLUSION (waving 3D steel tentacles + galaxy bullet vortexes)
## - lobster:    DUAL SHEARS (snapping 3D mechanical claws + cross-fire walls)
## - anemone:    ELECTRIC FAN (rotating 3D 8-petal plasma turbine + windmill curtains)
## - manta:      STORM CAUSER (flapping 3D titanium wings + lightning swoops)

signal boss_defeated(boss_name: String)
signal request_escort_spawn(pos: Vector2)

const BOSS_FRAME_SIZES := {
	"urchin": Vector2(140,86),
	"coelacanth": Vector2(140.0, 86.0),
	"leviathan": Vector2(146.0, 82.0),
	"kraken": Vector2(136.0, 88.0),
	"lobster": Vector2(144.0, 86.0),
	"anemone": Vector2(132.0, 88.0),
	"manta": Vector2(142.0, 92.0),
}

var boss_type: String = "coelacanth"
var boss_name: String = "IRON FOSSIL"
var boss_tint: Color = Color.WHITE
var hp: float = 1500.0
var max_hp: float = 1500.0
var difficulty: float = 1.15

var bullet_pool: BulletPool
var backdrop: ParallaxAbyss

var _tex_sheet_3d: Texture2D
var _tex_turret: Texture2D
var _frame_size := Vector2(140.0, 86.0)

var _state: String = "entering"
var _phase: int = 0
var _age: float = 0.0
var _attack_timer: float = 0.0
var _spiral_timer: float = 0.0
var _pattern_idx: int = 0
var _hit_flash: float = 0.0
var _dying_timer: float = 0.0
var _dying_boom_cd: float = 0.0
var _base_pos := Vector2(244.0, 120.0)
var _lunge_phase: float = 0.0

var _turrets: Array[Dictionary] = []


func setup(zone_data: Dictionary) -> void:
	boss_type = str(zone_data["boss_type"])
	boss_name = str(zone_data["boss_name"])
	boss_tint = zone_data.get("boss_tint", Color.WHITE) as Color
	var hp_scale := 1.18 if GameState.is_maniac() else 1.0
	max_hp = float(zone_data["boss_hp"]) * hp_scale
	hp = max_hp
	difficulty = float(zone_data["difficulty"])

	_tex_sheet_3d = load("res://assets/sprites/boss_%s_3d.png" % boss_type)
	_tex_turret = load("res://assets/sprites/boss_turret.png")
	_frame_size = BOSS_FRAME_SIZES.get(boss_type, Vector2(140.0, 86.0))

	position = Vector2(395.0, 120.0)
	_base_pos = Vector2(244.0, 120.0)
	_state = "entering"
	_phase = 0
	_age = 0.0
	_attack_timer = 0.75
	_spiral_timer = 0.0
	_pattern_idx = 0

	var t_off_top := Vector2(-10.0, -26.0)
	var t_off_bot := Vector2(-6.0, 26.0)
	match boss_type:
		"leviathan":
			t_off_top = Vector2(-6.0, -20.0)
			t_off_bot = Vector2(4.0, 18.0)
		"kraken":
			t_off_top = Vector2(12.0, -24.0)
			t_off_bot = Vector2(12.0, 24.0)
		"lobster":
			t_off_top = Vector2(-2.0, -22.0)
			t_off_bot = Vector2(-22.0, 22.0)
		"anemone":
			t_off_top = Vector2(10.0, -28.0)
			t_off_bot = Vector2(10.0, 28.0)
		"manta":
			t_off_top = Vector2(-6.0, -32.0)
			t_off_bot = Vector2(-6.0, 32.0)

	_turrets = [
		{"offset": t_off_top, "hp": 235.0 * difficulty, "alive": true, "flash": 0.0, "cd": 1.1, "angle": PI},
		{"offset": t_off_bot, "hp": 235.0 * difficulty, "alive": true, "flash": 0.0, "cd": 1.5, "angle": PI},
	]

	GameState.boss_hud_updated.emit(true, boss_name, 1.0)


func check_bullet_hit(b_pos: Vector2, b_radius: float, dmg: float, is_wave: bool) -> bool:
	if _state != "fighting":
		return false

	for t in _turrets:
		if not bool(t["alive"]):
			continue
		var tpos := global_position + (t["offset"] as Vector2)
		if b_pos.distance_squared_to(tpos) <= (10.0 + b_radius) * (10.0 + b_radius):
			t["hp"] = float(t["hp"]) - dmg
			t["flash"] = 0.05
			AudioManager.play_sfx("hit", 0.06, -5.0)
			if float(t["hp"]) <= 0.0:
				t["alive"] = false
				AudioManager.play_sfx("explode_big", 0.06)
				if bullet_pool:
					bullet_pool.spawn_explosion(tpos, true)
				if backdrop:
					backdrop.add_shake(4.0)
				GameState.add_score(20000, tpos, true)
				GameState.floating_text_requested.emit(tpos + Vector2(-18, -10), "PART BREAK!", Color(1.0, 0.80, 0.25))
			return true

	var local := b_pos - global_position
	if absf(local.x) < 56.0 and absf(local.y) < 30.0:
		var mult := 1.10 if (local.x < -16.0 and absf(local.y) < 16.0) else 1.0
		# Each intact gun covers 20% of the hull. The front stays vulnerable.
		for gun in _turrets:
			if gun.alive:
				mult -= 0.20
		if is_wave:
			mult *= 1.06
		take_damage(dmg * mult, b_pos)
		return true
	return false


func take_damage(dmg: float, _hit_pos: Vector2) -> void:
	if _state != "fighting":
		return
	hp -= dmg
	_hit_flash = 0.04
	AudioManager.play_sfx("hit", 0.08, -6.5)

	var ratio := clampf(hp / max_hp, 0.0, 1.0)
	GameState.boss_hud_updated.emit(true, boss_name, ratio)

	if _phase == 0 and ratio <= 0.55:
		_phase = 1
		if bullet_pool:
			bullet_pool.spawn_explosion(global_position+Vector2(-15,-12), true)
		if backdrop:
			backdrop.set_boss_phase(1)
			backdrop.add_shake(5.0)
			backdrop.trigger_flash(0.35)
		AudioManager.play_sfx("warning", 0.02, -2.0)
		GameState.floating_text_requested.emit(global_position + Vector2(-36, -34), "PHASE 2!!", Color(1.0, 0.55, 0.20))
	elif _phase == 1 and ratio <= 0.22:
		_phase = 2
		if bullet_pool:
			bullet_pool.spawn_explosion(global_position+Vector2(-15,12), true)
		if backdrop:
			backdrop.set_boss_phase(2)
			backdrop.add_shake(6.5)
			backdrop.trigger_flash(0.55)
		AudioManager.play_sfx("warning", 0.08, -1.0)
		GameState.floating_text_requested.emit(global_position + Vector2(-42, -34), "FINAL OVERDRIVE!", Color(1.0, 0.22, 0.28))

	if hp <= 0.0:
		_begin_death_sequence()


func _begin_death_sequence() -> void:
	_state = "dying"
	_dying_timer = 2.2
	_dying_boom_cd = 0.0
	GameState.boss_hud_updated.emit(false, boss_name, 0.0)
	if bullet_pool:
		bullet_pool.clear_enemy_bullets(true)
	if backdrop:
		backdrop.set_boss_phase(0)
		backdrop.set_boss_alert(false)
		backdrop.add_shake(7.0)
		backdrop.trigger_flash(0.75)


func step(delta: float, player_node: Node2D) -> void:
	if _state == "dead":
		return
	_age += delta
	if _hit_flash > 0.0:
		_hit_flash = maxf(0.0, _hit_flash - delta)

	var p_pos := player_node.global_position if is_instance_valid(player_node) else Vector2(60.0, 120.0)

	if _state == "entering":
		position = position.lerp(_base_pos, clampf(delta * 2.4, 0.0, 1.0))
		if position.distance_to(_base_pos) < 3.5:
			_state = "fighting"
		queue_redraw()
		return

	if _state == "dying":
		_dying_timer -= delta * (0.45 if _dying_timer < 0.52 else 1.0)
		_dying_boom_cd -= delta
		position.x += 8.0 * delta
		position.y += sin(_age * 32.0) * 22.0 * delta
		if _dying_boom_cd <= 0.0:
			_dying_boom_cd = 0.14
			AudioManager.play_sfx("explode_big", 0.12, -1.0)
			if bullet_pool:
				var off := Vector2(randf_range(-48.0, 48.0), randf_range(-26.0, 26.0))
				bullet_pool.spawn_explosion(global_position + off, true)
			if backdrop:
				backdrop.add_shake(4.5)
		if _dying_timer <= 0.0:
			_state = "dead"
			AudioManager.play_sfx("explode_big", 0.02, 2.0)
			if backdrop:
				backdrop.trigger_flash(0.90)
			if bullet_pool:
				for i in range(6):
					var off := Vector2(randf_range(-42.0, 42.0), randf_range(-24.0, 24.0))
					bullet_pool.spawn_explosion(global_position + off, true)
			GameState.add_score(int(60000 * difficulty), global_position, true)
			boss_defeated.emit(boss_name)
			queue_free()
		queue_redraw()
		return

	var p_mult := 1.0 + float(_phase) * 0.32
	var tx := _base_pos.x + sin(_age * 1.05 * p_mult) * 22.0
	var ty := _base_pos.y + sin(_age * 1.65 * p_mult) * 44.0

	if boss_type == "urchin":
		tx = 219 + 41*cos(_age*1.45)
		ty = 120 + 49*sin(_age*1.1*p_mult)
	elif boss_type in ["leviathan", "lobster"]:
		_lunge_phase += delta * (1.2 + float(_phase) * 0.45)
		var surge := maxf(0.0, sin(_lunge_phase) - 0.55) * 2.2
		tx -= surge * 66.0
		if surge > 0.1:
			ty = lerpf(ty, p_pos.y, 0.45)
	elif boss_type == "manta":
		# Storm Causer sweeping figure-8 flight!
		tx = _base_pos.x - 16.0 + cos(_age * 1.5 * p_mult) * 32.0
		ty = _base_pos.y + sin(_age * 3.0 * p_mult) * 52.0
	elif _phase >= 2:
		tx -= 16.0

	position = position.lerp(Vector2(clampf(tx, 145.0, 266.0), clampf(ty, 62.0, 176.0)), clampf(delta * 5.0, 0.0, 1.0))

	var eff := GameState.get_effective_difficulty(difficulty)

	for t in _turrets:
		if not bool(t["alive"]):
			continue
		if float(t["flash"]) > 0.0:
			t["flash"] = maxf(0.0, float(t["flash"]) - delta)
		var tpos := global_position + (t["offset"] as Vector2)
		var aim := (p_pos - tpos).normalized()
		t["angle"] = aim.angle()
		t["cd"] = float(t["cd"]) - delta
		if float(t["cd"]) <= 0.0 and bullet_pool:
			t["cd"] = clampf((1.55 - float(_phase) * 0.25) / eff, 0.58, 1.6)
			var spd := 96.0 + eff * 24.0
			bullet_pool.spawn_enemy_bullet(tpos + aim * 6.0, aim * spd, "orange", 3.5)
			if _phase >= 1 or GameState.is_maniac():
				bullet_pool.spawn_enemy_bullet(tpos + aim * 6.0, aim.rotated(0.14) * (spd * 0.9), "cyan", 3.3)
				bullet_pool.spawn_enemy_bullet(tpos + aim * 6.0, aim.rotated(-0.14) * (spd * 0.9), "cyan", 3.3)

	if _phase >= 2 and bullet_pool:
		_spiral_timer -= delta
		if _spiral_timer <= 0.0:
			_spiral_timer = 0.22 if GameState.is_maniac() else 0.28
			var jaw := global_position + Vector2(-46.0, 2.0)
			for arm in range(3):
				var ang := _age * 3.4 + float(arm) * (TAU / 3.0)
				bullet_pool.spawn_enemy_bullet(jaw, Vector2(cos(ang), sin(ang)) * 106.0, "ring", 3.4)

	_attack_timer -= delta
	if _attack_timer <= 0.0 and bullet_pool:
		_execute_attack_pattern(p_pos, eff)

	if is_instance_valid(player_node) and player_node.can_be_hit():
		var local := p_pos - global_position
		if absf(local.x) < 52.0 and absf(local.y) < 25.0:
			player_node.take_hit(p_pos)

	queue_redraw()


func _execute_attack_pattern(p_pos: Vector2, eff: float) -> void:
	var spd := (96.0 + eff * 25.0) * (1.0 + float(_phase) * 0.12)
	var rate := (1.08 + float(_phase) * 0.27) * (1.18 if GameState.is_maniac() else 1.0)
	var jaw := global_position + Vector2(-50.0, 2.0)
	var aim := (p_pos - jaw).normalized()
	_pattern_idx = (_pattern_idx + 1) % 4

	match boss_type:
		"urchin":
			_attack_timer = 1.25 / rate
			if _pattern_idx % 2 == 0:
				for lane in range(5):
					if lane != (int(_age)+_phase)%5:
						bullet_pool.spawn_enemy_bullet(Vector2(position.x,44+lane*38),Vector2(-65,0),"mine",7)
			else:
				for i in range(9+_phase*2):
					var angle := -1.2 + i*2.4/(8+_phase*2)
					bullet_pool.spawn_enemy_bullet(jaw,aim.rotated(angle)*spd,"ring",3)
		"coelacanth":
			match _pattern_idx:
				0:
					_attack_timer = 1.15 / rate
					var n := 16 if (_phase >= 1 or GameState.is_maniac()) else 12
					for i in range(n):
						var ang := float(i) * (TAU / float(n)) + _age * 0.5
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(cos(ang), sin(ang)) * spd, "orange", 3.8)
					for i in range(n - 2):
						var ang := float(i) * (TAU / float(n - 2)) + 0.22
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(cos(ang), sin(ang)) * (spd * 0.72), "cyan", 3.5)
				1:
					_attack_timer = 0.85 / rate
					for s in [-0.46, -0.23, 0.0, 0.23, 0.46]:
						bullet_pool.spawn_enemy_bullet(jaw, aim.rotated(s) * (spd * 1.20), "orange", 3.6)
						bullet_pool.spawn_enemy_bullet(jaw, aim.rotated(s * 0.55) * (spd * 0.88), "cyan", 3.4)
				2:
					_attack_timer = 1.0 / rate
					for dy in [-22.0, -11.0, 0.0, 11.0, 22.0]:
						bullet_pool.spawn_enemy_bullet(jaw + Vector2(6, dy), Vector2(-spd * 1.28, dy * 0.6), "needle", 3.2)
					request_escort_spawn.emit(global_position + Vector2(-10.0, randf_range(-24.0, 24.0)))
				3:
					_attack_timer = 0.95 / rate
					var cnt := 11 if _phase >= 1 else 9
					for i in range(cnt):
						var sp := lerpf(-0.78, 0.78, float(i) / float(cnt - 1))
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(-1.0, 0.0).rotated(sp) * (spd * 1.05), "cyan" if i % 2 == 0 else "orange", 3.6)

		"leviathan":
			var core := global_position + Vector2(0.0, 2.0)
			match _pattern_idx:
				0:
					_attack_timer = 0.88 / rate
					var cnt := 16 if _phase >= 1 else 12
					for i in range(cnt):
						var ang := float(i) * (TAU / float(cnt)) + _age
						bullet_pool.spawn_enemy_bullet(core, Vector2(cos(ang), sin(ang)) * (spd * 0.95), "orange", 3.7)
				1:
					_attack_timer = 0.72 / rate
					for s in [-0.30, -0.15, 0.0, 0.15, 0.30]:
						bullet_pool.spawn_enemy_bullet(jaw, aim.rotated(s) * (spd * 1.36), "needle", 3.2)
				2:
					_attack_timer = 0.96 / rate
					for i in range(9):
						var s := lerpf(-0.72, 0.72, float(i) / 8.0)
						bullet_pool.spawn_enemy_bullet(jaw, aim.rotated(s) * (spd * 1.02), "cyan" if i % 2 == 0 else "orange", 3.6)
				3:
					_attack_timer = 0.92 / rate
					for i in range(12):
						var ang := PI + sin(float(i) * 0.9) * 0.75
						bullet_pool.spawn_enemy_bullet(core, Vector2(cos(ang), sin(ang)) * (spd * (0.65 + float(i) * 0.06)), "ring", 3.5)

		"kraken":
			var eye := global_position + Vector2(-16.0, 2.0)
			match _pattern_idx:
				0, 2:
					_attack_timer = 0.86 / rate
					for ti in range(6):
						var tip := global_position + Vector2(-56.0, -24.0 + float(ti) * 9.5)
						var dir := (p_pos - tip).normalized()
						bullet_pool.spawn_enemy_bullet(tip, dir * (spd * 1.12), "cyan" if ti % 2 == 0 else "orange", 3.5)
				1:
					_attack_timer = 1.02 / rate
					var arms := 18 if _phase >= 1 else 14
					for i in range(arms):
						var ang := _age * 1.8 + float(i) * (TAU / float(arms))
						bullet_pool.spawn_enemy_bullet(eye, Vector2(cos(ang), sin(ang)) * (spd * 0.88), "ring" if i % 2 == 0 else "cyan", 3.6)
				3:
					_attack_timer = 0.88 / rate
					for i in range(11):
						var ang := PI - 0.85 + float(i) * 0.17
						bullet_pool.spawn_enemy_bullet(eye, Vector2(cos(ang), sin(ang)) * (spd * 1.15), "orange", 3.6)

		"lobster":
			# DUAL SHEARS: Twin claw cross-fire scissor streams + heavy fireball pincers!
			var claw_top := global_position + Vector2(-54.0, -14.0)
			var claw_bot := global_position + Vector2(-54.0, 14.0)
			match _pattern_idx:
				0, 2:
					_attack_timer = 0.82 / rate
					for s in [-0.24, 0.0, 0.24]:
						bullet_pool.spawn_enemy_bullet(claw_top, Vector2(-1.0, 0.25).normalized().rotated(s) * (spd * 1.18), "orange", 3.7)
						bullet_pool.spawn_enemy_bullet(claw_bot, Vector2(-1.0, -0.25).normalized().rotated(s) * (spd * 1.18), "cyan", 3.7)
				1:
					_attack_timer = 0.90 / rate
					var dir_t := (p_pos - claw_top).normalized()
					var dir_b := (p_pos - claw_bot).normalized()
					for k in range(3):
						var m := 0.85 + float(k) * 0.22
						bullet_pool.spawn_enemy_bullet(claw_top, dir_t * (spd * m), "needle", 3.2)
						bullet_pool.spawn_enemy_bullet(claw_bot, dir_b * (spd * m), "needle", 3.2)
				3:
					_attack_timer = 1.05 / rate
					for i in range(14):
						var ang := float(i) * (TAU / 14.0)
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(cos(ang), sin(ang)) * (spd * 0.92), "orange", 3.6)

		"anemone":
			# ELECTRIC FAN: Iconic 8-petal rotating windmill bullet curtains + pink core nova!
			var core := global_position + Vector2(-18.0, 0.0)
			match _pattern_idx:
				0, 2:
					_attack_timer = 0.72 / rate
					var blades := 8
					for b in range(blades):
						var ang := _age * 2.2 + float(b) * (TAU / float(blades))
						bullet_pool.spawn_enemy_bullet(core, Vector2(cos(ang), sin(ang)) * (spd * 0.95), "cyan" if b % 2 == 0 else "ring", 3.6)
						if _phase >= 1:
							bullet_pool.spawn_enemy_bullet(core, Vector2(cos(ang + 0.14), sin(ang + 0.14)) * (spd * 0.70), "orange", 3.4)
				1:
					_attack_timer = 0.95 / rate
					for i in range(16 if _phase >= 1 else 12):
						var ang := float(i) * (TAU / float(16 if _phase >= 1 else 12)) + 0.15
						bullet_pool.spawn_enemy_bullet(core, Vector2(cos(ang), sin(ang)) * (spd * 1.05), "ring", 3.6)
				3:
					_attack_timer = 0.80 / rate
					for s in [-0.42, -0.21, 0.0, 0.21, 0.42]:
						bullet_pool.spawn_enemy_bullet(core, aim.rotated(s) * (spd * 1.25), "orange", 3.6)

		"manta":
			# STORM CAUSER: Twin wingtip lightning needles + sweeping double-wave cyan fans!
			var w_top := global_position + Vector2(-4.0, -34.0)
			var w_bot := global_position + Vector2(-4.0, 34.0)
			match _pattern_idx:
				0, 2:
					_attack_timer = 0.78 / rate
					var tips: Array[Vector2] = [w_top, w_bot]
					for tip in tips:
						var d: Vector2 = (p_pos - tip).normalized()
						for s in [-0.22, 0.0, 0.22]:
							bullet_pool.spawn_enemy_bullet(tip, d.rotated(s) * (spd * 1.24), "needle", 3.2)
				1:
					_attack_timer = 0.92 / rate
					for i in range(10):
						var sp := lerpf(-0.85, 0.85, float(i) / 9.0)
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(-1.0, 0.0).rotated(sp) * (spd * 1.08), "cyan", 3.6)
						bullet_pool.spawn_enemy_bullet(jaw, Vector2(-1.0, 0.0).rotated(sp * 0.75) * (spd * 0.78), "orange", 3.5)
				3:
					_attack_timer = 0.90 / rate
					for i in range(14):
						var ang := _age + float(i) * (TAU / 14.0)
						bullet_pool.spawn_enemy_bullet(global_position, Vector2(cos(ang), sin(ang)) * (spd * 0.95), "cyan" if i % 2 == 0 else "ring", 3.6)


func _draw() -> void:
	if not _tex_sheet_3d:
		return

	var tint := boss_tint
	if _hit_flash > 0.0:
		tint = Color(1.65, 1.55, 1.50)
	elif _phase >= 2:
		var p := 0.5 + 0.5 * sin(_age * 16.0)
		tint = boss_tint * Color(1.0 + 0.35 * p, 0.78 - 0.20 * p, 0.78 - 0.20 * p)
	elif _phase == 1:
		var p := 0.5 + 0.5 * sin(_age * 9.0)
		tint = boss_tint * Color(1.0 + 0.20 * p, 0.90 - 0.08 * p, 0.90 - 0.08 * p)

	# 4-frame Pre-Rendered 3D Animation (speeds up during Overdrive & Desperation!)
	var anim_fps := 6.5 + float(_phase) * 2.5
	var frame := int(_age * anim_fps) % 4
	var src := Rect2(float(frame) * _frame_size.x, 0.0, _frame_size.x, _frame_size.y)
	var dst := Rect2(-(_frame_size * 0.5).floor(), _frame_size)
	draw_texture_rect_region(_tex_sheet_3d, dst, src, tint)
	# Paired armor shutters detach at 55% and 22%, exposing the reactor.
	for side in [-1,1]:
		var p := Vector2(-15,side*12)
		draw_circle(p,7,Color("170e29"))
		draw_circle(p,4+sin(_age*12),Color("ff4928"))
		draw_circle(p,2,Color("fff498"))
		if _phase < (1 if side < 0 else 2):
			draw_rect(Rect2(p-Vector2(11,6),Vector2(22,12)),Color("273453"))
			draw_rect(Rect2(p-Vector2(10,5),Vector2(20,3)),Color("97cbdb"))
			for j in range(4):
				draw_rect(Rect2(p+Vector2(j*4-7,0),Vector2(2,4)),Color("10182c"))

	if _tex_turret:
		var ts := _tex_turret.get_size()
		for t in _turrets:
			if not bool(t["alive"]):
				continue
			var tpos: Vector2 = t["offset"]
			var tcol := Color(2.2, 2.2, 2.2) if float(t["flash"]) > 0.0 else Color.WHITE
			draw_set_transform(tpos, float(t["angle"]) - PI, Vector2.ONE)
			draw_texture(_tex_turret, -(ts * 0.5).floor(), tcol)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
