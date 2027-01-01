extends Node2D
class_name BioEnemy

## 1994 Arcade Biomechanical Sea Enemies (320x240 native) — high aggression,
## aimed sniper volleys, Rank-scaled speeds, and high-Rank revenge bullets!

signal defeated(enemy: BioEnemy, drop_orb: String)

const REEF := {
	"marlin": [23, 800, 8.0],
	"crab": [85, 3000, 12.0],
	"squid": [46, 1900, 10.0],
	"ray": [55, 2200, 11.0],
}

var kind: String = "minnow"
var hp: float = 20.0
var max_hp: float = 20.0
var formation: Dictionary = {}
var score_value: int = 500
var hit_radius: float = 9.0
var drop_orb: String = ""

var bullet_pool: BulletPool
var _tex: Texture2D
var _age: float = 0.0
var _origin_y: float = 120.0
var _phase: float = 0.0
var _hit_flash: float = 0.0
var _fire_cd: float = 0.85
var _speed_x: float = 75.0
var _difficulty: float = 1.15
var _midboss_state: int = 0
var _dead: bool = false
var _last_player_pos := Vector2(60.0, 120.0)


func setup(
	enemy_kind: String,
	start_pos: Vector2,
	difficulty: float = 1.15,
	orb: String = "",
	phase: float = 0.0
) -> void:
	kind = enemy_kind
	position = start_pos
	_origin_y = start_pos.y
	_difficulty = difficulty
	drop_orb = orb
	_phase = phase

	match kind:
		"marlin", "crab", "squid", "ray":
			_tex = load("res://assets/sprites/enemy_%s_sheet.png" % kind)
			max_hp = float(REEF[kind][0])*difficulty
			score_value = REEF[kind][1]
			hit_radius = REEF[kind][2]
			_fire_cd = 0.72 + absf(phase)*0.12
		"minnow":
			# Cyber-Barracuda school
			_tex = load("res://assets/sprites/enemy_minnow.png")
			max_hp = 14.0 * difficulty
			score_value = 400
			hit_radius = 9.0
			_speed_x = 84.0
			_fire_cd = randf_range(0.75, 1.45)
		"minnow_red":
			# Crimson-Gold Darius Captain Fish (powerup carrier!)
			_tex = load("res://assets/sprites/enemy_minnow_red.png")
			max_hp = 22.0 * difficulty
			score_value = 1000
			hit_radius = 10.0
			_speed_x = 74.0
			_fire_cd = 1.05
		"piranha":
			# Mechanical Seahorse Sniper Cannon!
			_tex = load("res://assets/sprites/enemy_piranha.png")
			max_hp = 42.0 * difficulty
			score_value = 1500
			hit_radius = 11.0
			_speed_x = 64.0
			_fire_cd = randf_range(0.55, 0.95)
		"nautilus":
			# Armored Steel Ammonite / Trilobite Radial Turret
			_tex = load("res://assets/sprites/enemy_nautilus.png")
			max_hp = 54.0 * difficulty
			score_value = 2000
			hit_radius = 11.0
			_speed_x = 42.0
			_fire_cd = 0.85
		"manta":
			# Cobalt Hammerhead-Stingray Interceptor
			_tex = load("res://assets/sprites/enemy_manta.png")
			max_hp = 64.0 * difficulty
			score_value = 2600
			hit_radius = 12.5
			_speed_x = 66.0
			_fire_cd = 0.80
		"jelly":
			# 8-frame Pre-Rendered 3D Spinning Biomechanical Gyro-Mine!
			_tex = load("res://assets/sprites/enemy_jelly_3d_sheet.png")
			max_hp = 38.0 * difficulty
			score_value = 1600
			hit_radius = 11.0
			_speed_x = 40.0
			_fire_cd = 1.05
		"midboss_hammerhead":
			# Heavy Bionic Hammerhead Mid-Boss with Capturable Magenta Control Orb!
			_tex = load("res://assets/sprites/midboss_hammerhead.png")
			max_hp = 680.0 * difficulty
			score_value = 20000
			hit_radius = 20.0
			_speed_x = 62.0
			_fire_cd = 0.72

	hp = max_hp


func get_hit_radius() -> float:
	return hit_radius


func take_damage(dmg: float, _hit_pos: Vector2) -> void:
	if _dead:
		return
	hp -= dmg
	_hit_flash = 0.05
	if hp > 0.0:
		AudioManager.play_sfx("hit", 0.08, -6.0)
		return

	_dead = true
	var is_big := kind in ["manta", "midboss_hammerhead"]
	AudioManager.play_sfx("explode_big" if is_big else "explode_small", 0.08, -1.0 if is_big else -3.5)
	if bullet_pool:
		bullet_pool.spawn_explosion(global_position, is_big)
		# True 1994 Arcade Revenge Bullet on high Rank or Maniac mode (armored enemies!)
		if kind in ["piranha", "nautilus", "manta", "jelly"] and (GameState.is_maniac() or GameState.rank >= 6.0):
			if global_position.distance_to(_last_player_pos) > 48.0:
				var aim := (_last_player_pos - global_position).normalized()
				bullet_pool.spawn_enemy_bullet(global_position, aim * 125.0, "needle", 3.2)

	if kind == "midboss_hammerhead":
		GameState.wingman_captured = true
		GameState.floating_text_requested.emit(
			global_position + Vector2(-28, -14),
			"CAPTURED!",
			Color(0.42, 0.96, 1.0)
		)
		drop_orb = "gold"

	GameState.score_enemy(score_value, global_position)
	defeated.emit(self, drop_orb)
	queue_free()


func step(delta: float, player_node: Node2D) -> bool:
	if _dead:
		return true
	_age += delta
	if _hit_flash > 0.0:
		_hit_flash = maxf(0.0, _hit_flash - delta)

	var p_pos := player_node.global_position if is_instance_valid(player_node) else Vector2(60.0, 120.0)
	_last_player_pos = p_pos

	match kind:
		"marlin":
			position.x -= (88 if _age < 1.15 else 185)*delta
			position.y = _origin_y+24*sin(_age*4+_phase)
		"crab":
			position.x -= (64 if position.x > 235 or _age > 4.5 else 12)*delta
			position.y = _origin_y + _phase*18*sin(_age*2.5)
		"squid":
			position.x -= (52+45*cos(_age*4))*delta
			position.y = _origin_y + sin(_age*3+_phase)*32
		"ray":
			position.x -= 98*delta
			if _age < 1.5:
				position.y = lerpf(position.y,p_pos.y,delta*1.2)
			else:
				position.y += cos(_phase*PI)*65*delta
		"minnow", "minnow_red":
			position.x -= _speed_x * delta
			position.y = _origin_y + sin(_age * 4.6 + _phase) * 24.0
		"piranha":
			# Seahorse Sniper holds mid-right column and tracks player Y!
			if position.x > 224.0 or _age > 5.5:
				position.x -= _speed_x * delta
			else:
				position.x -= 10.0 * delta
				position.y = lerpf(position.y, clampf(p_pos.y, 40.0, 198.0), clampf(delta * 2.4, 0.0, 1.0))
		"nautilus":
			if position.x > 230.0 or _age > 5.8:
				position.x -= _speed_x * delta
			else:
				position.x -= 8.0 * delta
				position.y = _origin_y + cos(_age * 2.8 + _phase) * 28.0
		"manta":
			# Fast lunging Hammerhead-Stingray
			if position.x > 190.0:
				position.x -= _speed_x * delta
				position.y = lerpf(position.y, p_pos.y, clampf(delta * 1.9, 0.0, 1.0))
			else:
				position.x -= _speed_x * 1.55 * delta
				position.y += sin(_age * 7.5 + _phase) * 32.0 * delta
		"jelly":
			position.x -= _speed_x * delta
			position.y = _origin_y + sin(_age * 3.4 + _phase) * 30.0
		"midboss_hammerhead":
			if _age > 11.0:
				position.x -= 145.0*delta
			elif position.x > 246.0:
				position.x -= 72.0 * delta
			else:
				position.x = 246.0 + sin(_age * 1.7) * 26.0
				position.y = clampf(120.0 + sin(_age * 2.2) * 58.0, 44.0, 192.0)

	position.y = clampf(position.y, 26.0, 212.0)

	_fire_cd -= delta
	if _fire_cd <= 0.0 and position.x < 308.0 and position.x > 36.0 and bullet_pool:
		_fire_weapon(p_pos)

	if is_instance_valid(player_node) and player_node.can_be_hit():
		var col_r := hit_radius * 0.78 + (10.5 if GameState.shield_hp > 0 else 2.8)
		if position.distance_squared_to(p_pos) <= col_r * col_r:
			player_node.take_hit(position)
			if kind != "midboss_hammerhead":
				take_damage(999.0, position)
				return true

	if position.x < -36.0:
		queue_free()
		return true

	queue_redraw()
	return false


func _fire_weapon(p_pos: Vector2) -> void:
	var eff := GameState.get_effective_difficulty(_difficulty)
	var bspd := 92.0 + eff * 28.0
	var aim := (p_pos - global_position).normalized()

	match kind:
		"marlin":
			_fire_cd = 5.0
			bullet_pool.spawn_enemy_bullet(position, aim*bspd*1.25, "needle", 3)
		"crab":
			_fire_cd = maxf(0.95,1.9/eff)
			for side in [-1,1]:
				for i in range(2 + int(GameState.is_maniac())):
					bullet_pool.spawn_enemy_bullet(position+Vector2(-10,side*8),aim.rotated(side*(0.16+i*0.18))*bspd,"orange")
		"squid":
			_fire_cd = 1.55
			bullet_pool.spawn_enemy_bullet(position,Vector2(-38,0),"mine",7)
		"ray":
			_fire_cd = 1.35
			for speed in [0.7,1.0,1.3]:
				bullet_pool.spawn_enemy_bullet(position,aim*bspd*speed,"cyan",3)
		"minnow", "minnow_red":
			_fire_cd = clampf(1.55 / eff, 0.65, 1.5)
			if randf() < clampf(0.45 * eff, 0.45, 0.92):
				bullet_pool.spawn_enemy_bullet(global_position + Vector2(-8, 0), aim * bspd, "orange", 3.2)
		"piranha":
			# Seahorse fires aggressive 2-way or 3-way aimed sniper volleys!
			_fire_cd = clampf(1.15 / eff, 0.52, 1.1)
			var spreads := [-0.18, 0.0, 0.18] if eff >= 1.35 else [-0.11, 0.11]
			for s in spreads:
				bullet_pool.spawn_enemy_bullet(global_position + Vector2(-10, -4), aim.rotated(s) * (bspd * 1.15), "orange", 3.4)
		"nautilus":
			# 8 to 12 way rotating radial barrage!
			_fire_cd = clampf(1.45 / eff, 0.68, 1.4)
			var count := 10 if eff >= 1.4 else 8
			for i in range(count):
				var ang := _age * 1.1 + float(i) * (TAU / float(count))
				bullet_pool.spawn_enemy_bullet(
					global_position,
					Vector2(cos(ang), sin(ang)) * (bspd * 0.80),
					"cyan" if i % 2 == 0 else "ring",
					3.4
				)
		"manta":
			# 3-way cyan fan + fast center sniper needle
			_fire_cd = clampf(1.25 / eff, 0.58, 1.2)
			for spread in [-0.26, 0.0, 0.26]:
				bullet_pool.spawn_enemy_bullet(global_position + Vector2(-12, 0), aim.rotated(spread) * (bspd * 1.05), "cyan", 3.5)
			if eff >= 1.3:
				bullet_pool.spawn_enemy_bullet(global_position + Vector2(-14, 0), aim * (bspd * 1.35), "needle", 3.0)
		"jelly":
			# Dense purple ring burst
			_fire_cd = clampf(1.4 / eff, 0.65, 1.35)
			var cnt := 7 if eff >= 1.4 else 5
			for i in range(cnt):
				var ang := PI * 0.55 + float(i) * (PI * 0.9 / float(cnt - 1))
				bullet_pool.spawn_enemy_bullet(global_position, Vector2(cos(ang), sin(ang)) * (bspd * 0.78), "ring", 3.4)
		"midboss_hammerhead":
			_fire_cd = clampf(0.85 / eff, 0.42, 0.85)
			_midboss_state = (_midboss_state + 1) % 3
			if _midboss_state == 0:
				for spread in [-0.36, -0.18, 0.0, 0.18, 0.36]:
					bullet_pool.spawn_enemy_bullet(global_position + Vector2(-22, 0), aim.rotated(spread) * (bspd * 1.08), "orange", 3.6)
			elif _midboss_state == 1:
				var ring_n := 12 if GameState.is_maniac() else 10
				for i in range(ring_n):
					var ang := _age * 1.2 + float(i) * (TAU / float(ring_n))
					bullet_pool.spawn_enemy_bullet(global_position + Vector2(-10, 0), Vector2(cos(ang), sin(ang)) * (bspd * 0.85), "cyan", 3.5)
			else:
				for dy in [-8.0, 0.0, 8.0]:
					bullet_pool.spawn_enemy_bullet(global_position + Vector2(-24, dy), aim * (bspd * 1.35), "needle", 3.2)


func _draw() -> void:
	if not _tex:
		return
	var tint := Color(2.2, 2.2, 2.2) if _hit_flash > 0.0 else Color.WHITE
	if drop_orb != "" and kind != "midboss_hammerhead":
		draw_arc(Vector2.ZERO,16,_age*4,_age*4+4.7,14,Color.GOLD)
	if kind in REEF:
		var tile := int(_age*9)%4
		draw_texture_rect_region(_tex,Rect2(-18,-16,36,32),Rect2(tile*36,0,36,32),tint)
	elif kind == "jelly":
		var frame := int(_age * 11.0) % 8
		draw_texture_rect_region(_tex, Rect2(-14.0, -14.0, 28.0, 28.0), Rect2(float(frame) * 28.0, 0.0, 28.0, 28.0), tint)
	else:
		draw_texture(_tex, -(_tex.get_size() * 0.5).floor(), tint)

	if kind == "midboss_hammerhead":
		var bw := 38.0
		var ratio := clampf(hp / max_hp, 0.0, 1.0)
		draw_rect(Rect2(-bw * 0.5, -24.0, bw, 3.0), Color(0.08, 0.05, 0.14))
		draw_rect(Rect2(-bw * 0.5 + 1, -23.0, (bw - 2) * ratio, 1.0), Color(1.0, 0.30, 0.72))
