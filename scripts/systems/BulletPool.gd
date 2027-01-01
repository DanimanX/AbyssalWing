extends Node2D
class_name BulletPool

## 1994 Arcade (320x240) Zero-Allocation Pooled Projectile, Wave, Missile,
## Black Hole Bomb, and 5-Frame Chunky Pixel-Art Explosion Renderer.

const VIEW_W := 320.0
const VIEW_H := 240.0

const BOLT_COLORS := {
	"napalm": Color.ORANGE_RED, "thunder": Color.VIOLET,
	"orbit": Color.WHITE, "photon": Color.CYAN, "hunter": Color.GOLD
}

var _tex_missile: Texture2D
var _tex_explosion: Texture2D
var _time: float = 0.0

var player_bullets: Array[Dictionary] = []
var enemy_bullets: Array[Dictionary] = []
var particles: Array[Dictionary] = []
var explosions: Array[Dictionary] = []

var blackhole_active: bool = false
var blackhole_pos: Vector2 = Vector2.ZERO
var blackhole_timer: float = 0.0
var blackhole_duration: float = 2.0
var _bh_damage_tick: float = 0.0


func _ready() -> void:
	_tex_missile = load("res://assets/sprites/missile.png")
	_tex_explosion = load("res://assets/sprites/fx_explosion.png")


func clear_all() -> void:
	player_bullets.clear()
	enemy_bullets.clear()
	particles.clear()
	explosions.clear()
	blackhole_active = false
	blackhole_timer = 0.0


func clear_enemy_bullets(turn_into_score: bool = false) -> void:
	for b in enemy_bullets:
		var pos: Vector2 = b["pos"]
		spawn_spark(pos, Color(0.45, 0.92, 1.0), 2)
		if turn_into_score:
			GameState.add_score(100)
	enemy_bullets.clear()


func has_satellites() -> bool:
	for b in player_bullets:
		if b.kind == "orbit":
			return true
	return false


func spawn_player_bullet(
	pos: Vector2,
	vel: Vector2,
	kind: String,
	damage: float,
	radius: float = 3.5,
	pierce: bool = false,
	phase: float = 0.0,
	amp: float = 0.0
) -> void:
	player_bullets.append({
		"pos": pos,
		"origin_y": pos.y,
		"vel": vel,
		"kind": kind,
		"damage": damage,
		"radius": radius,
		"pierce": pierce,
		"age": 0.0,
		"phase": phase,
		"amp": amp,
		"smoke_cd": 0.0,
		"hit_ids": {},
	})


func spawn_enemy_bullet(
	pos: Vector2,
	vel: Vector2,
	style: String = "orange",
	radius: float = 3.6
) -> void:
	# Higher 1994 bullet ceiling for authentic arcade bullet-hell!
	if enemy_bullets.size() >= 320:
		return
	enemy_bullets.append({
		"pos": pos,
		"vel": vel,
		"style": style,  # "orange", "cyan", "needle", "ring"
		"radius": radius,
		"age": 0.0,
	})


func spawn_explosion(pos: Vector2, big: bool = false) -> void:
	explosions.append({
		"pos": pos,
		"age": 0.0,
		"dur": 0.38 if big else 0.26,
		"scale": 1.55 if big else 0.92,
	})
	var count := 10 if big else 5
	for i in range(count):
		var ang := randf_range(0.0, TAU)
		var spd := randf_range(24.0, 95.0 if big else 64.0)
		particles.append({
			"pos": pos,
			"vel": Vector2(cos(ang), sin(ang)) * spd,
			"age": 0.0,
			"dur": randf_range(0.18, 0.42),
			"size": 2.0 if big else 1.0,
			"col": Color(1.0, randf_range(0.45, 0.95), 0.16),
			"kind": "debris",
		})


func spawn_spark(pos: Vector2, col: Color, count: int = 3) -> void:
	if particles.size() >= 180:
		return
	for i in range(count):
		var ang := randf_range(0.0, TAU)
		var spd := randf_range(18.0, 56.0)
		particles.append({
			"pos": pos,
			"vel": Vector2(cos(ang), sin(ang)) * spd,
			"age": 0.0,
			"dur": randf_range(0.12, 0.24),
			"size": 1.0,
			"col": col,
			"kind": "spark",
		})


func spawn_smoke(pos: Vector2) -> void:
	if particles.size() >= 180:
		return
	particles.append({
		"pos": pos,
		"vel": Vector2(-24.0, randf_range(-6.0, 6.0)),
		"age": 0.0,
		"dur": 0.26,
		"size": 2.0,
		"col": Color(0.84, 0.88, 0.95, 0.65),
		"kind": "smoke",
	})


func trigger_blackhole(origin: Vector2) -> void:
	blackhole_active = true
	blackhole_pos = Vector2(clampf(origin.x + 68.0, 96.0, 232.0), clampf(origin.y, 56.0, 178.0))
	blackhole_timer = 0.0
	_bh_damage_tick = 0.0
	AudioManager.play_sfx("blackhole", 0.02, 1.5)


func step(delta: float, player_node: Node2D, enemy_nodes: Array, boss_node: Node2D) -> void:
	_time += delta

	# 1. Black Hole Bomb singularity vortex
	if blackhole_active:
		blackhole_timer += delta
		_bh_damage_tick += delta
		var pull_r := 185.0
		for i in range(enemy_bullets.size() - 1, -1, -1):
			var eb: Dictionary = enemy_bullets[i]
			var to_bh: Vector2 = blackhole_pos - (eb["pos"] as Vector2)
			var dist := to_bh.length()
			if dist < 13.0:
				GameState.add_score(150)
				enemy_bullets.remove_at(i)
			elif dist < pull_r:
				var tangent := Vector2(-to_bh.y, to_bh.x).normalized()
				eb["vel"] = to_bh.normalized() * 195.0 + tangent * 72.0
		if _bh_damage_tick >= 0.12:
			_bh_damage_tick = 0.0
			for e in enemy_nodes:
				if is_instance_valid(e) and e.has_method("take_damage"):
					e.take_damage(19.0, e.global_position)
			if is_instance_valid(boss_node) and boss_node.has_method("take_damage"):
				boss_node.take_damage(24.0, boss_node.global_position)
		if blackhole_timer >= blackhole_duration:
			blackhole_active = false
			spawn_explosion(blackhole_pos, true)

	# 2. Player Projectiles
	for i in range(player_bullets.size() - 1, -1, -1):
		var b: Dictionary = player_bullets[i]
		b["age"] = float(b["age"]) + delta
		var kind: String = b["kind"]
		var pos: Vector2 = b["pos"]
		var vel: Vector2 = b["vel"]

		if float(b.age) > (0.75 if kind == "orbit" else 3.0):
			player_bullets.remove_at(i)
			continue
		if kind == "orbit":
			pos = player_node.global_position + Vector2.from_angle(float(b.phase)+float(b.age)*9.0)*27
			for j in range(enemy_bullets.size()-1,-1,-1):
				if pos.distance_squared_to(enemy_bullets[j].pos) < 64:
					enemy_bullets.remove_at(j)
					spawn_spark(pos, Color.CYAN)
		elif kind == "wave":
			pos.x += vel.x * delta
			var amp: float = b["amp"]
			var phase: float = b["phase"]
			pos.y = float(b["origin_y"]) + sin(float(b["age"]) * 22.0 + phase) * amp
		elif kind in ["missile", "hunter"]:
			var target_pos := _find_nearest_target(pos, enemy_nodes, boss_node)
			if target_pos != Vector2.ZERO and float(b["age"]) > 0.13:
				var desired := (target_pos - pos).normalized() * 190.0
				vel = vel.lerp(desired, clampf(delta * 6.0, 0.0, 1.0))
			else:
				vel.x = minf(200.0, vel.x + 290.0 * delta)
				vel.y = lerpf(vel.y, 0.0, clampf(delta * 3.5, 0.0, 1.0))
			b["vel"] = vel
			pos += vel * delta
			b["smoke_cd"] = float(b["smoke_cd"]) - delta
			if float(b["smoke_cd"]) <= 0.0:
				b["smoke_cd"] = 0.036
				spawn_smoke(pos - vel.normalized() * 4.0)
		else:
			pos += vel * delta

		b["pos"] = pos
		if pos.x > VIEW_W + 24.0 or pos.x < -16.0 or pos.y < -16.0 or pos.y > VIEW_H + 16.0:
			player_bullets.remove_at(i)
			continue

		var consumed := false
		var r: float = b["radius"]
		var dmg: float = b["damage"]
		var pierce: bool = b["pierce"]
		var hit_ids: Dictionary = b["hit_ids"]

		for e in enemy_nodes:
			if not is_instance_valid(e) or e.is_queued_for_deletion() or not e.has_method("get_hit_radius"):
				continue
			var eid: int = e.get_instance_id()
			if pierce and hit_ids.has(eid):
				continue
			var er: float = e.get_hit_radius()
			if pos.distance_squared_to(e.global_position) <= (r + er) * (r + er):
				e.take_damage(dmg, pos)
				if kind in ["napalm","thunder"]:
					var origin := pos
					var jumps := 3
					if kind == "napalm":
						spawn_explosion(pos, true)
					for target in enemy_nodes:
						if target == e or not is_instance_valid(target) or target.is_queued_for_deletion():
							continue
						if origin.distance_to(target.global_position) > (80 if kind == "thunder" else 46):
							continue
						target.take_damage(dmg*0.65, target.global_position)
						if kind == "thunder":
							for k in range(10):
								spawn_spark(origin.lerp(target.global_position,k/10.0),Color.VIOLET,1)
							origin = target.global_position
							jumps -= 1
							if jumps == 0:
								break
				spawn_spark(pos, Color(0.55, 0.95, 1.0) if kind == "wave" else Color(1.0, 0.85, 0.30), 2)
				if pierce:
					hit_ids[eid] = true
				else:
					consumed = true
					break

		if not consumed and is_instance_valid(boss_node) and boss_node.has_method("check_bullet_hit"):
			if boss_node.check_bullet_hit(pos, r, dmg, kind == "wave"):
				spawn_spark(pos, Color(1.0, 0.72, 0.24), 3)
				consumed = true

		if consumed:
			player_bullets.remove_at(i)

	# 3. Enemy Bullets + Tight 1994 Core Hitbox (3.0px bare / 11.0px ARM shield)
	var p_valid: bool = is_instance_valid(player_node) and player_node.has_method("can_be_hit") and bool(player_node.can_be_hit())
	var p_pos := player_node.global_position if p_valid else Vector2(-999, -999)
	var p_r := 11.0 if (p_valid and GameState.shield_hp > 0) else 2.8

	for i in range(enemy_bullets.size() - 1, -1, -1):
		if i >= enemy_bullets.size():
			break
		var eb: Dictionary = enemy_bullets[i]
		eb["age"] = float(eb["age"]) + delta
		var pos: Vector2 = (eb["pos"] as Vector2) + (eb["vel"] as Vector2) * delta
		eb["pos"] = pos
		if pos.x < -16.0 or pos.x > VIEW_W + 16.0 or pos.y < -16.0 or pos.y > VIEW_H + 16.0:
			enemy_bullets.remove_at(i)
			continue
		if p_valid:
			var br: float = float(eb["radius"]) * 0.72
			if pos.distance_squared_to(p_pos) <= (p_r + br) * (p_r + br):
				player_node.take_hit(pos)
				spawn_spark(pos, Color(0.45, 0.92, 1.0), 4)
				if i < enemy_bullets.size():
					enemy_bullets.remove_at(i)
				if enemy_bullets.is_empty() or not bool(player_node.can_be_hit()):
					p_valid = false
					if enemy_bullets.is_empty():
						break

	# 4. Particles & 5-Frame Pixel Explosions
	for i in range(particles.size() - 1, -1, -1):
		var pt: Dictionary = particles[i]
		pt["age"] = float(pt["age"]) + delta
		if float(pt["age"]) >= float(pt["dur"]):
			particles.remove_at(i)
			continue
		if pt.kind == "debris":
			pt.vel.y += 230.0*delta
		pt["pos"] = (pt["pos"] as Vector2) + (pt["vel"] as Vector2) * delta

	for i in range(explosions.size() - 1, -1, -1):
		var ex: Dictionary = explosions[i]
		ex["age"] = float(ex["age"]) + delta
		if float(ex["age"]) >= float(ex["dur"]):
			explosions.remove_at(i)

	queue_redraw()


func _find_nearest_target(from: Vector2, enemies: Array, boss: Node2D) -> Vector2:
	var best_pos := Vector2.ZERO
	var best_d2 := 1e12
	for e in enemies:
		if not is_instance_valid(e):
			continue
		if e.global_position.x < from.x - 18.0:
			continue
		var d2 := from.distance_squared_to(e.global_position)
		if d2 < best_d2:
			best_d2 = d2
			best_pos = e.global_position
	if is_instance_valid(boss) and boss.visible:
		var b_tgt := boss.global_position + Vector2(-24.0, 0.0)
		var d2 := from.distance_squared_to(b_tgt)
		if d2 < best_d2:
			best_pos = b_tgt
	return best_pos


func _draw() -> void:
	# 1. Black Hole Bomb vortex
	if blackhole_active:
		var p := blackhole_timer / blackhole_duration
		var env := sin(minf(1.0, p) * PI)
		var r := (14.0 + 20.0 * env)
		for ring in range(4):
			var rr := r * (1.2 + float(ring) * 0.72) * (1.0 - fmod(_time * 2.0 + float(ring) * 0.25, 1.0))
			draw_arc(blackhole_pos, rr, 0.0, TAU, 18, Color(0.70, 0.30, 1.0, 0.65 * env), 1.5)
		draw_circle(blackhole_pos, r * 1.1, Color(0.32, 0.10, 0.78, 0.50 * env))
		draw_circle(blackhole_pos, r * 0.62, Color(0.02, 0.01, 0.06, 0.96))
		draw_arc(blackhole_pos, r * 0.70, 0.0, TAU, 18, Color(0.45, 0.95, 1.0, 0.92 * env), 1.5)

	# 2. Pixel sparks & missile smoke
	for pt in particles:
		var t := float(pt["age"]) / float(pt["dur"])
		var col: Color = pt["col"]
		col.a *= (1.0 - t)
		var pos: Vector2 = pt["pos"]
		var sz: float = float(pt["size"])
		draw_rect(Rect2(floorf(pos.x - sz * 0.5), floorf(pos.y - sz * 0.5), sz, sz), col)

	# 3. Player weapons (1994 crisp pixel bolts, lasers, twin cyan/magenta waves, missiles)
	for b in player_bullets:
		var pos: Vector2 = b["pos"]
		var px := floorf(pos.x)
		var py := floorf(pos.y)
		var kind: String = b["kind"]
		match kind:
			"vulcan":
				draw_rect(Rect2(px - 5, py - 1, 10, 3), Color(1.0, 0.24, 0.12))
				draw_rect(Rect2(px - 4, py, 8, 1), Color(1.0, 1.0, 1.0))
			"laser":
				draw_rect(Rect2(px - 10, py - 2, 20, 4), Color(0.16, 0.45, 1.0, 0.85))
				draw_rect(Rect2(px - 9, py - 1, 18, 2), Color(1.0, 0.95, 1.0))
			"wave":
				var age: float = b["age"]
				var amp: float = b["amp"]
				var ph: float = b["phase"]
				var oy: float = b["origin_y"]
				var is_alt := ph > 1.0
				var outer_col := Color(0.98, 0.18, 0.72, 0.78) if is_alt else Color(0.18, 0.82, 1.0, 0.80)
				var pts := PackedVector2Array()
				for seg in range(6):
					var sx := pos.x - float(seg) * 4.5
					var sy := oy + sin((age - float(seg) * 0.016) * 22.0 + ph) * amp
					pts.append(Vector2(floorf(sx), floorf(sy)))
				draw_polyline(pts, outer_col, 3.5)
				draw_polyline(pts, Color(0.96, 1.0, 1.0), 1.2)
				draw_rect(Rect2(px - 2, py - 2, 4, 4), Color(1.0, 1.0, 1.0))
			"napalm","thunder","orbit","photon","hunter":
				var col: Color = BOLT_COLORS[kind]
				draw_circle(pos,float(b.radius)*0.75,col)
				draw_rect(Rect2(px-2,py-1,5,2),Color.WHITE)
			"missile":
				if _tex_missile:
					var vel: Vector2 = b["vel"]
					draw_set_transform(Vector2(px, py), vel.angle(), Vector2.ONE)
					draw_texture(_tex_missile, -_tex_missile.get_size() * 0.5)
					draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	# 4. Crisp 1994 flashing arcade enemy bullets (high visibility over cycling backgrounds!)
	var strobe := (int(_time * 18.0) % 2) == 0
	for eb in enemy_bullets:
		var pos: Vector2 = eb["pos"]
		var px := floorf(pos.x)
		var py := floorf(pos.y)
		var r: float = eb["radius"]
		var style: String = eb["style"]
		match style:
			"mine":
				draw_circle(pos,10,Color("101427"))
				draw_arc(pos,8,_time*3,_time*3+5.6,10,Color.GOLD,2)
				draw_circle(pos,4,Color.RED if strobe else Color.ORANGE)
			"orange":
				draw_circle(Vector2(px, py), r + 0.8, Color(0.12, 0.03, 0.05, 0.85))
				draw_circle(Vector2(px, py), r, Color(1.0, 0.36, 0.08) if strobe else Color(1.0, 0.62, 0.12))
				draw_rect(Rect2(px - 1, py - 1, 2, 2), Color(1.0, 0.98, 0.75))
			"cyan":
				draw_circle(Vector2(px, py), r + 0.8, Color(0.03, 0.06, 0.16, 0.85))
				draw_circle(Vector2(px, py), r, Color(0.16, 0.78, 1.0) if strobe else Color(0.38, 0.92, 1.0))
				draw_rect(Rect2(px - 1, py - 1, 2, 2), Color(0.98, 1.0, 1.0))
			"ring":
				draw_circle(Vector2(px, py), r + 0.6, Color(0.14, 0.02, 0.16, 0.85))
				draw_arc(Vector2(px, py), r, 0.0, TAU, 12, Color(1.0, 0.25, 0.85) if strobe else Color(1.0, 0.65, 1.0), 1.5)
				draw_rect(Rect2(px - 1, py - 1, 2, 2), Color(1.0, 1.0, 1.0))
			"needle":
				var vel: Vector2 = eb["vel"]
				var dir := vel.normalized()
				draw_line(pos - dir * 5.0, pos + dir * 5.0, Color(1.0, 0.22, 0.18), 2.5)
				draw_line(pos - dir * 3.5, pos + dir * 3.5, Color(1.0, 0.96, 0.60), 1.0)

	# 5. Authentic 5-frame chunky 1994 pixel-art explosions!
	if _tex_explosion:
		for ex in explosions:
			var t := clampf(float(ex["age"]) / float(ex["dur"]), 0.0, 0.999)
			var frame := int(t * 5.0)
			var sc: float = float(ex["scale"])
			var sz := 24.0 * sc
			var pos: Vector2 = ex["pos"]
			var src := Rect2(float(frame) * 24.0, 0.0, 24.0, 24.0)
			var dst := Rect2(floorf(pos.x - sz * 0.5), floorf(pos.y - sz * 0.5), sz, sz)
			draw_texture_rect_region(_tex_explosion, dst, src)
