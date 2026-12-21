extends Node2D
class_name PlayerShip

## 1994 Silver Hawk (320x240 native) — tight arcade feel, ARM energy bubble,
## Vulcan -> Laser -> Twin Neon Wave, arcing missiles, Black Hole Bomb, captured wingman.

signal player_died
signal blackhole_launched
signal ship_destroyed_flash

const MOVE_SPEED := 142.0
const PLAY_MIN := Vector2(18.0, 28.0)
const PLAY_MAX := Vector2(302.0, 210.0)

var bullet_pool: BulletPool
var _tex_ship_3d: Texture2D
var _tex_wingman: Texture2D
var _bank: float = 0.0

var alive: bool = true
var controls_enabled: bool = true
var invuln_timer: float = 0.0
var respawn_timer: float = 0.0
var _shield_flash: float = 0.0
var _shot_cd: float = 0.0
var _missile_cd: float = 0.0
var _time: float = 0.0
var _vel := Vector2.ZERO
var _wingman_pos := Vector2.ZERO


func _ready() -> void:
	_tex_ship_3d = load("res://assets/sprites/player_ship_3d_sheet.png")
	_tex_wingman = load("res://assets/sprites/enemy_minnow.png")
	reset_for_stage()


func reset_for_stage() -> void:
	alive = true
	position = Vector2(46.0, 120.0)
	_wingman_pos = position + Vector2(-12.0, -18.0)
	invuln_timer = 1.8
	respawn_timer = 0.0
	_shot_cd = 0.0
	_missile_cd = 0.0
	visible = true


func can_be_hit() -> bool:
	return alive and invuln_timer <= 0.0 and controls_enabled


func take_hit(hit_pos: Vector2) -> void:
	if not can_be_hit():
		return
	if GameState.shield_hp > 0:
		GameState.shield_hp -= 1
		_shield_flash = 0.30
		invuln_timer = 0.72
		AudioManager.play_sfx("shield_hit", 0.05)
		if bullet_pool:
			bullet_pool.spawn_spark(hit_pos, GameState.get_shield_color(), 6)
		GameState.hud_updated.emit()
		return

	# Classic brutal 1994 instant arcade death!
	alive = false
	visible = false
	GameState.wingman_captured = false
	AudioManager.play_sfx("player_die", 0.03, 1.5)
	ship_destroyed_flash.emit()
	if bullet_pool:
		bullet_pool.spawn_explosion(global_position, true)
		bullet_pool.clear_enemy_bullets(false)

	# Authentic 1994 Darius power-down + Rank relief
	GameState.shot_level = maxi(1, GameState.shot_level - 3)
	GameState.bomb_level = maxi(0, GameState.bomb_level - 2)
	GameState.arm_level = maxi(0, GameState.arm_level - 2)
	GameState.shield_hp = 0
	GameState.on_player_death_rank_drop()
	GameState.lives -= 1
	GameState.hud_updated.emit()

	if GameState.lives > 0:
		respawn_timer = 1.35
	else:
		player_died.emit()


func _process(delta: float) -> void:
	_time += delta
	if _shield_flash > 0.0:
		_shield_flash = maxf(0.0, _shield_flash - delta)
	if invuln_timer > 0.0:
		invuln_timer = maxf(0.0, invuln_timer - delta)

	if not alive:
		if respawn_timer > 0.0:
			respawn_timer -= delta
			if respawn_timer <= 0.0:
				alive = true
				visible = true
				position = Vector2(44.0, 120.0)
				invuln_timer = 2.4
				GameState.hud_updated.emit()
		queue_redraw()
		return

	if not controls_enabled:
		queue_redraw()
		return

	if Input.is_action_just_pressed("toggle_autofire"):
		GameState.autofire_enabled = not GameState.autofire_enabled
		GameState.floating_text_requested.emit(
			global_position + Vector2(-18, -14),
			"AUTO ON" if GameState.autofire_enabled else "AUTO OFF",
			Color(0.45, 0.96, 1.0)
		)
		GameState.hud_updated.emit()

	var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	_vel = dir * MOVE_SPEED
	_bank = lerpf(_bank, clampf(dir.y, -1.0, 1.0), clampf(delta * 14.0, 0.0, 1.0))
	position += _vel * delta
	position.x = clampf(position.x, PLAY_MIN.x, PLAY_MAX.x)
	position.y = clampf(position.y, PLAY_MIN.y, PLAY_MAX.y)

	if GameState.wingman_captured:
		var target_w := position + Vector2(-10.0, -18.0 + sin(_time * 4.8) * 4.0)
		_wingman_pos = _wingman_pos.lerp(target_w, clampf(delta * 9.0, 0.0, 1.0))

	_shot_cd = maxf(0.0, _shot_cd - delta)
	_missile_cd = maxf(0.0, _missile_cd - delta)

	var want_fire := Input.is_action_pressed("fire_primary") or GameState.autofire_enabled
	if want_fire and bullet_pool:
		if _shot_cd <= 0.0:
			_fire_primary()
		if _missile_cd <= 0.0 and GameState.bomb_level > 0:
			_fire_missiles()

	if Input.is_action_just_pressed("fire_bomb") and bullet_pool:
		if GameState.bh_bombs > 0 and not bullet_pool.blackhole_active:
			GameState.bh_bombs -= 1
			invuln_timer = maxf(invuln_timer, 1.7)
			bullet_pool.trigger_blackhole(global_position)
			blackhole_launched.emit()
			GameState.hud_updated.emit()

	queue_redraw()


func _fire_primary() -> void:
	var lv := GameState.shot_level
	var nose := global_position + Vector2(16.0, 0.0)

	if lv <= 2:
		_shot_cd = 0.135 - lv * 0.01
		AudioManager.play_sfx("shot", 0.06, -3.5)
		bullet_pool.spawn_player_bullet(nose + Vector2(0, -3), Vector2(310, 0), "vulcan", 10.0, 3.0)
		bullet_pool.spawn_player_bullet(nose + Vector2(0, 3), Vector2(310, 0), "vulcan", 10.0, 3.0)
		if lv >= 2:
			bullet_pool.spawn_player_bullet(nose, Vector2(315, -34), "vulcan", 8.0, 2.8)
			bullet_pool.spawn_player_bullet(nose, Vector2(315, 34), "vulcan", 8.0, 2.8)
	elif lv <= 5:
		_shot_cd = 0.15 - (lv - 3) * 0.01
		AudioManager.play_sfx("laser", 0.05, -3.0)
		var dmg := 13.5 + (lv - 3) * 2.2
		bullet_pool.spawn_player_bullet(nose + Vector2(0, -3), Vector2(340, 0), "laser", dmg, 3.6, true)
		bullet_pool.spawn_player_bullet(nose + Vector2(0, 3), Vector2(340, 0), "laser", dmg, 3.6, true)
		if lv >= 4:
			bullet_pool.spawn_player_bullet(nose, Vector2(330, -44), "vulcan", 8.5, 2.8)
			bullet_pool.spawn_player_bullet(nose, Vector2(330, 44), "vulcan", 8.5, 2.8)
	else:
		_shot_cd = 0.14 - (lv - 6) * 0.008
		AudioManager.play_sfx("wave", 0.05, -2.5)
		var dmg := 15.5 + (lv - 6) * 2.6
		var amp := 7.0 + (lv - 6) * 1.4
		bullet_pool.spawn_player_bullet(nose + Vector2(0, -4), Vector2(280, 0), "wave", dmg, 4.4, true, 0.0, amp)
		bullet_pool.spawn_player_bullet(nose + Vector2(0, 4), Vector2(280, 0), "wave", dmg, 4.4, true, PI, amp)
		if lv >= 7:
			bullet_pool.spawn_player_bullet(nose, Vector2(345, 0), "laser", 11.5, 3.4, true)

	if GameState.wingman_captured:
		bullet_pool.spawn_player_bullet(_wingman_pos + Vector2(10, 0), Vector2(320, 0), "laser", 10.0, 3.0, true)


func _fire_missiles() -> void:
	var blv := GameState.bomb_level
	_missile_cd = clampf(0.62 - blv * 0.045, 0.24, 0.62)
	AudioManager.play_sfx("missile", 0.07, -5.0)
	var dmg := 15.0 + blv * 2.0
	bullet_pool.spawn_player_bullet(global_position + Vector2(-2, -7), Vector2(46.0, -96.0), "missile", dmg, 4.0)
	if blv >= 2:
		bullet_pool.spawn_player_bullet(global_position + Vector2(-2, 7), Vector2(46.0, 96.0), "missile", dmg, 4.0)
	if blv >= 6:
		bullet_pool.spawn_player_bullet(global_position + Vector2(4, 0), Vector2(100.0, randf_range(-40.0, 40.0)), "missile", dmg * 0.85, 3.8)


func _draw() -> void:
	if not alive:
		return
	if invuln_timer > 0.0 and int(_time * 24.0) % 2 == 0:
		return

	if GameState.wingman_captured and _tex_wingman:
		var local_w := _wingman_pos - position
		var ws := _tex_wingman.get_size()
		draw_set_transform(local_w, 0.0, Vector2(-0.78, 0.78))
		draw_texture(_tex_wingman, -ws * 0.5, Color(0.55, 0.95, 1.0))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# 1994 flickering pixel thruster plumes
	var flen := 7.0 + float(int(_time * 40.0) % 4) * 1.8
	for ey in [-3.0, 3.0]:
		draw_rect(Rect2(-18.0 - flen, ey - 1.0, flen + 3.0, 2.0), Color(1.0, 0.45, 0.10))
		draw_rect(Rect2(-16.0 - flen * 0.5, ey, flen * 0.5 + 1.0, 1.0), Color(1.0, 0.96, 0.72))

	# Draw 5-frame Pre-Rendered 3D Banking Silver Hawk (-32°..+32° real 3D roll!)
	if _tex_ship_3d:
		var frame := clampi(int(roundf((_bank + 1.0) * 2.0)), 0, 4)
		var fw := 42.0
		var fh := 26.0
		var src := Rect2(float(frame) * fw, 0.0, fw, fh)
		var dst := Rect2(-fw * 0.5, -fh * 0.5, fw, fh)
		draw_texture_rect_region(_tex_ship_3d, dst, src)

	# Crisp 2x2 white core hitbox dot when shield is down (classic arcade bullet-hell readability!)
	if GameState.shield_hp <= 0:
		draw_rect(Rect2(-1, -1, 2, 2), Color(1.0, 0.96, 0.50, 0.9))

	# Iconic Darius ARM Energy Shield Bubble
	if GameState.shield_hp > 0:
		var scol := GameState.get_shield_color()
		if _shield_flash > 0.0:
			scol = Color(1.0, 1.0, 1.0, 0.95)
		var pulse := 17.0 + sin(_time * 10.0) * 0.8
		draw_circle(Vector2.ZERO, pulse, Color(scol.r, scol.g, scol.b, 0.18 + _shield_flash * 0.4))
		draw_arc(Vector2.ZERO, pulse, 0.0, TAU, 24, Color(scol.r, scol.g, scol.b, 0.85), 1.3)
		draw_arc(Vector2.ZERO, pulse - 1.5, -2.4, -1.0, 10, Color(0.95, 1.0, 1.0, 0.75), 1.0)
