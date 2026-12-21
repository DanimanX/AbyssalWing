extends Node

func _ready() -> void:
	var main_scene := load("res://scenes/Main.tscn") as PackedScene
	var main := main_scene.instantiate()
	add_child(main)
	call_deferred("_run_soak", main)

func _run_soak(main: Node) -> void:
	# 1. Verify complete 28-zone / 7-stage Darius Pyramid topology!
	assert(GameState.ZONE_ORDER.size() == 28)
	assert(GameState.ZONES.size() == 28)
	for zid in GameState.ZONE_ORDER:
		var zd := GameState.get_zone_data(zid)
		if int(zd["round"]) < 7:
			assert(GameState.ZONES.has(zd["next_up"]))
			assert(GameState.ZONES.has(zd["next_down"]))
		else:
			assert(zd["next_up"] == "" and zd["next_down"] == "")

	# 2. Explicitly test player death inside active bullet curtain (regression test for BulletPool clear!)
	GameState.difficulty_mode = 1
	main._start_new_game()
	var player: PlayerShip = main.player
	var pool: BulletPool = main.bullet_pool
	var director: StageDirector = main.stage_director
	player.invuln_timer = 0.0
	for k in range(16):
		pool.spawn_enemy_bullet(player.global_position, Vector2(-10.0, 0.0), "orange", 4.0)
	pool.step(1.0 / 60.0, player, [], null)
	assert(not player.alive and pool.enemy_bullets.is_empty())

	# 3. Simulate full 7-stage path visiting all 6 distinct 3D boss classes!
	main._start_new_game()
	player.invuln_timer = 999.0
	var test_zones: Array[String] = ["A", "B", "D", "H", "N", "Q", "V'"]
	for zid in test_zones:
		GameState.set_zone(zid)
		director.start_zone(zid)
		director._begin_boss_warning()
		director._spawn_boss()
		var boss: BioBoss = director.get_active_boss()
		assert(boss != null)
		for f in range(130):
			player.invuln_timer = 999.0
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), boss)
		assert(boss._state == "fighting")
		boss.take_damage(boss.max_hp * 0.55, boss.global_position)
		for f in range(20):
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), boss)
		boss.take_damage(boss.max_hp, boss.global_position)
		for f in range(155):
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), director.get_active_boss())

	assert(main._mode == "victory")
	print("28-ZONE + 6x3D-BOSS SOAK TEST PASSED! Zones=", GameState.ZONES.size(), " Route=", GameState.visited_zones, " Score=", GameState.score)
	get_tree().quit(0)
