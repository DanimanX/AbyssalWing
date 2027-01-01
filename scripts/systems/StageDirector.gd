extends Node
class_name StageDirector

## 1994 Darius Gaiden Stage Director (320x240 native):
## Relentless overlapping formations, Seahorse snipers, Red Captain orb carriers,
## Hammerhead Mid-Bosses, live Boss escort launches, and Boss WARNING sequence!

signal stage_cleared(zone_id: String, next_up: String, next_down: String)
signal boss_spawned(boss: BioBoss)

var enemy_container: Node2D
var boss_container: Node2D
var orb_container: Node2D
var bullet_pool: BulletPool
var backdrop: ParallaxAbyss
var player: PlayerShip

var active: bool = false
var _zone_id: String = "A"
var _zone_data: Dictionary = {}
var _elapsed: float = 0.0
# Opening, pursuit, armored line, midboss, solo, gauntlet and finale.
const SETS := ["061036", "173416", "218742", "064913", "380794", "219835", "574895"]
var _gate := 0
var _formation: Dictionary = {}
var _wave_cd: float = 0.9
var _wave_index: int = 0
var _midboss_spawned: bool = false
var _boss_phase: String = "waves"  # "waves", "warning", "boss", "cleared"
var _warning_timer: float = 0.0
var _active_boss: BioBoss = null

const SUPPLIES := ["red", "green", "blue", "red", "green", "blue"]
var _next_supply := 0.0
var _orb_cursor: int = 0


func start_zone(zone_id: String) -> void:
	_zone_id = zone_id
	_zone_data = GameState.get_zone_data(zone_id)
	GameState.chain = 0
	GameState.deaths = 0
	GameState.formations = 0
	_gate = 0
	_orb_cursor = 0
	_next_supply = 0.0
	_elapsed = 0.0
	_wave_cd = 0.85
	_wave_index = 0
	_midboss_spawned = false
	_boss_phase = "waves"
	_warning_timer = 0.0
	_active_boss = null
	active = true

	if backdrop:
		backdrop.set_zone(zone_id)
		backdrop.set_boss_alert(false)
		backdrop.set_boss_phase(0)
		backdrop.scroll_speed = 1.0

	GameState.boss_hud_updated.emit(false, "", 0.0)
	AudioManager.play_bgm(str(_zone_data.get("bgm", "stage1")))


func stop_all() -> void:
	active = false
	_active_boss = null
	for c in enemy_container.get_children():
		c.queue_free()
	if boss_container:
		for c in boss_container.get_children():
			c.queue_free()
	for c in orb_container.get_children():
		c.queue_free()


func get_active_boss() -> BioBoss:
	if is_instance_valid(_active_boss):
		return _active_boss
	return null


func step(delta: float) -> void:
	if not active:
		return

	GameState.tick_rank(delta)

	for e in enemy_container.get_children():
		if is_instance_valid(e) and e.has_method("step"):
			e.step(delta, player)

	for o in orb_container.get_children():
		if is_instance_valid(o) and o.has_method("step"):
			o.step(delta, player)

	if _boss_phase == "waves":
		_elapsed += delta
		var dur := float(_zone_data["duration"])

		if not _midboss_spawned and _elapsed >= dur * 0.375:
			_midboss_spawned = true
			_spawn_enemy("midboss_hammerhead", Vector2(352.0, 120.0), "gold", 0.0)
			# Classic 90s escort squad alongside the mid-boss!
			_spawn_enemy("minnow", Vector2(368.0, 62.0), "", 0.0)
			_spawn_enemy("minnow", Vector2(368.0, 178.0), "", PI)
			_wave_cd = 5.0

		if backdrop:
			backdrop.depth = _elapsed/dur
			backdrop.scroll_speed = 1.65 if _elapsed >= dur*0.5 else 1.0
		# Five mine gates alternate safe lanes during the breakdown.
		if _gate < 5 and _elapsed >= dur*(0.66 + _gate*0.035):
			var lane := (2*_gate + int(_zone_data.index))%5
			for row in range(7):
				if row < lane or row > lane+2:
					bullet_pool.spawn_enemy_bullet(Vector2(330,39+row*26),Vector2(-82,0),"mine",9)
			_gate += 1
		_wave_cd -= delta
		if _wave_cd <= 0.0 and _elapsed < dur - 2.0:
			_spawn_next_wave()

		if _elapsed >= dur:
			_begin_boss_warning()

	elif _boss_phase == "warning":
		_warning_timer -= delta
		if _warning_timer <= 0.0:
			_spawn_boss()

	elif _boss_phase == "boss":
		if is_instance_valid(_active_boss):
			_active_boss.step(delta, player)


func _next_orb_color() -> String:
	# Reserve one carrier per window. Losing the carrier costs the pickup.
	if _elapsed < _next_supply:
		return ""
	var limit := 4 if GameState.is_maniac() else 6
	if _orb_cursor >= limit:
		return ""
	var col: String = SUPPLIES[_orb_cursor]
	_orb_cursor += 1
	_next_supply = _elapsed + (20.0 if GameState.is_maniac() else 14.0)
	return col


func _spawn_next_wave() -> void:
	var eff := GameState.get_effective_difficulty(float(_zone_data["difficulty"]))
	var progress := _elapsed / float(_zone_data.duration)
	var section := int(progress*8.0)
	var sequence: String = SETS[mini(6,section)]
	var offset := int(_zone_data.index) * (section+1) + int(_zone_data.row_pos)
	var pattern := int(sequence[(_wave_index + offset) % sequence.length()])
	if _wave_index == 0 or _wave_index % 7 == 0:
		pattern = 0
	elif section == 7 and _wave_index % 2 == 0:
		pattern = 5
	_formation = {"left":0}
	_wave_index += 1

	match pattern:
		0:
			# Fast 6-fish Barracuda sine-wave school + Red Captain orb carrier!
			var base_y := randf_range(60.0, 174.0)
			for i in range(6):
				var is_cap := (i == 5)
				_spawn_enemy(
					"minnow_red" if is_cap else "minnow",
					Vector2(334.0 + float(i) * 18.0, base_y),
					_next_orb_color() if is_cap else "",
					float(i) * 0.48
				)
			# Overlapping Seahorse sniper on higher Rank / Maniac!
			if eff >= 1.35:
				_spawn_enemy("piranha", Vector2(342.0, 224.0 - base_y), "", 0.0)
			_wave_cd = clampf(2.25 / sqrt(eff), 1.35, 2.3)
		1:
			# Pincer Seahorse Snipers + diving Barracudas
			_spawn_enemy("piranha", Vector2(336.0, 58.0), _next_orb_color(), 0.0)
			_spawn_enemy("piranha", Vector2(354.0, 176.0), "", 1.2)
			for i in range(3):
				_spawn_enemy("minnow", Vector2(344.0 + float(i) * 18.0, 120.0), "", float(i) * 0.6)
			_wave_cd = clampf(2.45 / sqrt(eff), 1.45, 2.5)
		2:
			# Triple Armored Ammonite Radial Turret Battery!
			_spawn_enemy("nautilus", Vector2(336.0, 60.0), _next_orb_color(), 0.0)
			_spawn_enemy("nautilus", Vector2(356.0, 120.0), "", 2.0)
			_spawn_enemy("nautilus", Vector2(336.0, 180.0), "", 4.0)
			_wave_cd = clampf(2.65 / sqrt(eff), 1.60, 2.7)
		3:
			# Hammerhead-Stingray Interceptor Sweep (3 fighters!)
			var y0 := randf_range(64.0, 168.0)
			_spawn_enemy("manta", Vector2(338.0, y0), _next_orb_color(), 0.0)
			_spawn_enemy("manta", Vector2(364.0, 232.0 - y0), "", PI * 0.7)
			_spawn_enemy("manta", Vector2(390.0, 120.0), "", PI * 1.4)
			_wave_cd = clampf(2.55 / sqrt(eff), 1.55, 2.6)
		4:
			# Abyssal Medusa Curtain + Red Captain runner
			for i in range(4):
				_spawn_enemy(
					"jelly",
					Vector2(336.0 + float(i) * 24.0, 54.0 + float(i % 2) * 124.0),
					_next_orb_color() if i == 3 else "",
					float(i) * 1.1
				)
			_spawn_enemy("minnow_red", Vector2(362.0, 120.0), _next_orb_color(), 0.5)
			_wave_cd = clampf(2.45 / sqrt(eff), 1.50, 2.5)
		5:
			# Full 1994 Coin-Op Ambush: Seahorse + Manta + Ammonite + Red Captain!
			_spawn_enemy("minnow_red", Vector2(334.0, 120.0), _next_orb_color(), 0.0)
			_spawn_enemy("piranha", Vector2(350.0, 56.0), "", 0.4)
			_spawn_enemy("piranha", Vector2(350.0, 182.0), "", 1.4)
			_spawn_enemy("manta", Vector2(376.0, 96.0), "", 2.0)
			_spawn_enemy("nautilus", Vector2(382.0, 152.0), "", 3.0)
			_wave_cd = clampf(2.85 / sqrt(eff), 1.70, 2.9)
		6:
			for i in range(4):
				_spawn_enemy("marlin", Vector2(336+i*34,70+26*i), _next_orb_color() if i==2 else "", i*0.65)
			_wave_cd = 2.1
		7:
			for side in [-1,1]:
				_spawn_enemy("crab", Vector2(340,120+side*57), _next_orb_color(), side)
			_wave_cd = 2.8
		8:
			for i in range(3):
				_spawn_enemy("squid", Vector2(336+i*38,64+i*54), _next_orb_color() if i==1 else "", i*PI)
			_wave_cd = 2.6
		9:
			for i in range(3):
				_spawn_enemy("ray", Vector2(332+i*44,55+65*i), _next_orb_color() if i==0 else "", i)
			_wave_cd = 2.45
	_formation = {}
	if section == 7:
		_wave_cd *= 0.85


func _spawn_enemy(kind: String, pos: Vector2, orb: String, phase: float) -> void:
	var e := BioEnemy.new()
	if not _formation.is_empty():
		e.formation = _formation
		_formation.left += 1
	e.bullet_pool = bullet_pool
	e.setup(kind, pos, float(_zone_data["difficulty"]), orb, phase)
	e.defeated.connect(_on_enemy_defeated)
	enemy_container.add_child(e)


func _on_enemy_defeated(enemy: BioEnemy, drop_orb: String) -> void:
	if not enemy.formation.is_empty():
		enemy.formation.left -= 1
		if enemy.formation.left == 0:
			GameState.formations += 1
			GameState.add_score(2000,enemy.global_position,true)
	if drop_orb != "":
		var orb := PowerupOrb.new()
		orb.setup(drop_orb, enemy.global_position)
		orb_container.add_child(orb)


func _on_boss_escort_request(pos: Vector2) -> void:
	if enemy_container.get_child_count() < 4:
		_spawn_enemy("marlin" if _zone_data.round >= 3 else "minnow", pos, "", randf_range(0.0, TAU))


func _begin_boss_warning() -> void:
	_boss_phase = "warning"
	_warning_timer = 3.0
	for enemy in enemy_container.get_children():
		enemy.queue_free()
	bullet_pool.clear_enemy_bullets()
	if backdrop:
		backdrop.set_boss_alert(true)
		backdrop.scroll_speed = 1.9
	AudioManager.play_bgm("warning")
	GameState.warning_triggered.emit(
		str(_zone_data["boss_name"]),
		str(_zone_data["boss_sub"])
	)


func _spawn_boss() -> void:
	_boss_phase = "boss"
	if backdrop:
		backdrop.set_boss_alert(false)
		backdrop.scroll_speed = 1.35
	AudioManager.play_bgm("final" if _zone_data.round == 7 else "boss")

	var boss := BioBoss.new()
	boss.bullet_pool = bullet_pool
	boss.backdrop = backdrop
	boss.setup(_zone_data)
	boss.boss_defeated.connect(_on_boss_defeated)
	boss.request_escort_spawn.connect(_on_boss_escort_request)
	boss_container.add_child(boss)
	_active_boss = boss
	boss_spawned.emit(boss)


func _on_boss_defeated(_boss_name: String) -> void:
	_boss_phase = "cleared"
	_active_boss = null
	# Clear any leftover boss escorts cleanly
	for c in enemy_container.get_children():
		if is_instance_valid(c):
			c.queue_free()
	AudioManager.play_bgm("clear")
	if backdrop:
		backdrop.scroll_speed = 0.75
	GameState.save_hiscore()
	stage_cleared.emit(
		_zone_id,
		str(_zone_data["next_up"]),
		str(_zone_data["next_down"])
	)
