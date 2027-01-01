extends Node

func _ready() -> void:
	GameState.save_path = "user://soak_test.cfg"
	GameState.records = []
	var main_scene := load("res://scenes/Main.tscn") as PackedScene
	var main := main_scene.instantiate()
	add_child(main)
	call_deferred("_run_soak", main)

func _run_soak(main: Node) -> void:
	assert(AudioManager._current_bgm == "title")
	assert(AudioManager._bgm_player.stream == AudioManager._bgm_streams.title)
	for cue in AudioManager.TRACKS:
		assert(AudioManager._bgm_streams[cue].resource_path == "res://assets/audio/bgm_%s.ogg" % cue)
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
	GameState.autofire_enabled = true
	main._start_new_game()
	var player: PlayerShip = main.player
	var pool: BulletPool = main.bullet_pool
	var director: StageDirector = main.stage_director
	player._process(0.6)
	player.invuln_timer = 0.0
	for k in range(16):
		pool.spawn_enemy_bullet(player.global_position, Vector2(-10.0, 0.0), "orange", 4.0)
	pool.step(1.0 / 60.0, player, [], null)
	assert(not player.alive and pool.enemy_bullets.is_empty())

	# Verify all music cues, stage lengths and weapon levels.
	assert(AudioManager._bgm_streams.size() == 42)
	assert(AudioManager.TRACKS.size() == AudioManager.NAMES.size())
	var zones := {}
	var bosses := {}
	for zone in GameState.ZONES.values():
		zones[zone.bgm] = true
		bosses[zone.boss_bgm] = true
		assert(AudioManager._bgm_streams.has(zone.boss_bgm))
	assert(zones.size() == 28 and bosses.size() == 7)
	for zd in GameState.ZONES.values():
		assert(absf(AudioManager._bgm_streams[zd.bgm].get_length()-zd.duration)<0.1)
	main._start_new_game()
	player.invuln_timer = 999.0
	for weapon in range(8):
		GameState.weapon = weapon
		assert(AudioManager._streams.has(GameState.get_shot_tier_name()))
		for level in range(1,6):
			GameState.shot_level = level
			pool.clear_all()
			player._fire_primary()
			assert(not pool.player_bullets.is_empty())
			pool.step(0.016,player,[],null)
	director._spawn_next_wave()
	for enemy in main.enemy_container.get_children():
		enemy.take_damage(9999,enemy.position)
	assert(GameState.formations == 1)
	for mode in [0,1]:
		GameState.difficulty_mode = mode
		director.start_zone("A")
		var drops := 0
		for second in range(90):
			director._elapsed = second
			if director._next_orb_color() != "":
				drops += 1
				assert(director._next_orb_color() == "")
		assert(drops == (4 if mode else 6))
	for kind in BioEnemy.REEF:
		var foe := BioEnemy.new()
		foe.bullet_pool = pool
		foe.setup(kind,Vector2(220,120))
		assert(foe._tex.get_width() == 144)
		foe._fire_weapon(Vector2(50,120))
		foe.free()
	# Run an entire scrolling stage, including the midboss and mine gates.
	main._start_new_game()
	player.invuln_timer = 999.0
	main.set_process(false)
	player.set_process(false)
	for frame in range(60*94):
		GameState.weapon = int(frame / 600) % 8
		player._process(1.0/60)
		director.step(1.0/60)
		pool.step(1.0/60,player,main.enemy_container.get_children(),director.get_active_boss())
		if frame % 30 == 0:
			await get_tree().process_frame
	assert(director._midboss_spawned and director._gate == 5)
	assert(director.get_active_boss() != null)
	main._enter_title()
	main._process(17)
	assert(GameState.demo)
	main._process(25)
	assert(not GameState.demo and main._mode == "title")
	# 3. Simulate all seven boss types across alternate routes!
	main._start_new_game()
	player.invuln_timer = 999.0
	var test_zones: Array[String] = ["A", "B", "C", "D", "H", "N", "Q", "V'"]
	for zid in test_zones:
		GameState.set_zone(zid)
		director.start_zone(zid)
		assert(AudioManager._current_bgm == GameState.get_zone_data(zid).bgm)
		director._begin_boss_warning()
		director._spawn_boss()
		assert(AudioManager._current_bgm == GameState.get_zone_data(zid).boss_bgm)
		var boss: BioBoss = director.get_active_boss()
		assert(boss != null)
		for f in range(130):
			player.invuln_timer = 999.0
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), boss)
		assert(boss._state == "fighting")
		var before := boss.hp
		assert(boss.check_bullet_hit(boss.position, 1, 100, false))
		assert(is_equal_approx(before-boss.hp, 60.0))
		for gun in boss._turrets:
			boss.check_bullet_hit(boss.position+gun.offset, 1, 9999, false)
		before = boss.hp
		boss.check_bullet_hit(boss.position, 1, 100, false)
		assert(is_equal_approx(before-boss.hp, 100.0))
		boss.take_damage(boss.max_hp * 0.55, boss.global_position)
		for f in range(20):
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), boss)
		boss.take_damage(boss.max_hp, boss.global_position)
		for f in range(200):
			director.step(1.0 / 60.0)
			pool.step(1.0 / 60.0, player, main.enemy_container.get_children(), director.get_active_boss())

	assert(main._mode == "results")
	main._show_route()
	assert(main._mode == "victory")
	assert(AudioManager._current_bgm == "ending")
	main.set_process(false)
	GameState.register_score("ACE")
	GameState.records = []
	GameState._load_hiscore()
	assert(GameState.records[0][0] == "ACE")
	AudioManager.stop_all()
	await get_tree().create_timer(0.65).timeout
	print("PASS: 28 zones, 7 stages, 7 boss types, 40 loadouts, 42 tracks, demo and records")
	get_tree().quit(0)
