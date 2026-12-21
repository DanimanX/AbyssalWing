extends Node2D
class_name PowerupOrb

## 1994 Darius Gaiden Powerup Orb (320x240 native).

var orb_kind: String = "red"
var _tex: Texture2D
var _age: float = 0.0
var _vel := Vector2(-34.0, 0.0)
var _collected: bool = false


func setup(kind: String, start_pos: Vector2) -> void:
	orb_kind = kind
	position = start_pos
	_tex = load("res://assets/sprites/orb_%s_3d.png" % kind)
	_vel = Vector2(-32.0, randf_range(-16.0, 16.0))


func step(delta: float, player_node: Node2D) -> bool:
	if _collected:
		return true
	_age += delta
	_vel.y = lerpf(_vel.y, sin(_age * 5.0) * 16.0, clampf(delta * 3.0, 0.0, 1.0))

	if is_instance_valid(player_node) and player_node.alive:
		var to_p := player_node.global_position - global_position
		var dist := to_p.length()
		if dist < 13.0:
			_collected = true
			GameState.collect_orb(orb_kind, global_position)
			queue_free()
			return true
		elif dist < 44.0:
			position += to_p.normalized() * 110.0 * delta
		else:
			position += _vel * delta
	else:
		position += _vel * delta

	position.y = clampf(position.y, 28.0, 208.0)
	if position.x < -14.0:
		queue_free()
		return true

	queue_redraw()
	return false


func _draw() -> void:
	if int(_age * 14.0) % 2 == 0:
		var halo_col := Color(1.0, 0.35, 0.25, 0.35)
		match orb_kind:
			"green":
				halo_col = Color(0.28, 1.0, 0.45, 0.35)
			"blue":
				halo_col = Color(0.28, 0.85, 1.0, 0.35)
			"gold":
				halo_col = Color(1.0, 0.90, 0.25, 0.40)
		draw_circle(Vector2.ZERO, 7.5, halo_col)
	if _tex:
		var frame := int(_age * 12.0) % 8
		var src := Rect2(float(frame) * 14.0, 0.0, 14.0, 14.0)
		draw_texture_rect_region(_tex, Rect2(-7.0, -7.0, 14.0, 14.0), src)
