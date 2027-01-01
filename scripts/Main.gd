extends Node2D

## Main 1994 arcade coordinator for Abyssal Wing (320x240 native -> 2x 640x480 H700).

@onready var backdrop: ParallaxAbyss = $ParallaxAbyss
@onready var enemy_container: Node2D = $Enemies
@onready var boss_container: Node2D = $BossContainer
@onready var orb_container: Node2D = $Orbs
@onready var player: PlayerShip = $PlayerShip
@onready var bullet_pool: BulletPool = $BulletPool
@onready var stage_director: StageDirector = $StageDirector
@onready var hud: ArcadeHUD = $HUDLayer/ArcadeHUD

var _idle := 0.0
var _result_timer := 0.0
var _next_up := ""
var _next_down := ""
var _banked_credits := 3
var _mode: String = "title"
var _input_lock: float = 0.25
var _hitstop_timer: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	backdrop.process_mode = Node.PROCESS_MODE_PAUSABLE
	enemy_container.process_mode = Node.PROCESS_MODE_PAUSABLE
	boss_container.process_mode = Node.PROCESS_MODE_PAUSABLE
	orb_container.process_mode = Node.PROCESS_MODE_PAUSABLE
	player.process_mode = Node.PROCESS_MODE_PAUSABLE
	bullet_pool.process_mode = Node.PROCESS_MODE_PAUSABLE
	stage_director.process_mode = Node.PROCESS_MODE_PAUSABLE
	hud.process_mode = Node.PROCESS_MODE_ALWAYS

	player.bullet_pool = bullet_pool
	player.player_died.connect(_on_player_died)
	player.blackhole_launched.connect(_on_blackhole_launched)
	player.ship_destroyed_flash.connect(_on_ship_destroyed_flash)

	stage_director.enemy_container = enemy_container
	stage_director.boss_container = boss_container
	stage_director.orb_container = orb_container
	stage_director.bullet_pool = bullet_pool
	stage_director.backdrop = backdrop
	stage_director.player = player
	stage_director.stage_cleared.connect(_on_stage_cleared)

	_enter_title()


func _enter_title() -> void:
	get_tree().paused = false
	AudioManager.pause_music(false)
	if GameState.demo:
		GameState.credits = _banked_credits
	GameState.demo = false
	_idle = 0.0
	hud.warning_timer = 0
	_mode = "title"
	hud.mode = "title"
	_input_lock = 0.25
	stage_director.stop_all()
	bullet_pool.clear_all()
	player.visible = false
	player.controls_enabled = false
	backdrop.set_zone("A")
	backdrop.set_boss_alert(false)
	backdrop.set_boss_phase(0)
	backdrop.scroll_speed = 0.85
	AudioManager.play_bgm("title")


func _start_new_game() -> void:
	_idle = 0.0
	_hitstop_timer = 0
	_banked_credits = maxi(3, GameState.credits)
	GameState.reset_run()
	GameState.credits = _banked_credits
	bullet_pool.clear_all()
	stage_director.stop_all()
	player.reset_for_stage()
	player.controls_enabled = true
	_mode = "playing"
	hud.mode = "playing"
	GameState.set_zone("A")
	player.launch()
	stage_director.start_zone("A")


func _start_next_zone(zone_id: String) -> void:
	bullet_pool.clear_all()
	stage_director.stop_all()
	player.controls_enabled = true
	player.invuln_timer = 1.6
	_mode = "playing"
	hud.mode = "playing"
	GameState.set_zone(zone_id)
	player.launch()
	stage_director.start_zone(zone_id)


func _on_blackhole_launched() -> void:
	backdrop.add_shake(5.0)
	backdrop.trigger_flash(0.45)


func _on_ship_destroyed_flash() -> void:
	backdrop.add_shake(6.0)
	backdrop.trigger_flash(0.60)
	_hitstop_timer = 0.055  # Crisp 3-frame 1994 arcade hitstop!


func _on_player_died() -> void:
	player.controls_enabled = false
	GameState.save_hiscore()
	if GameState.credits > 0:
		_mode = "continue"
		hud.mode = "continue"
		hud.continue_timer = 9.9
		AudioManager.remember_music()
		AudioManager.play_bgm("continue")
		_input_lock = 0.35
	else:
		_mode = "gameover"
		hud.mode = "gameover"
		_input_lock = 0.5
		AudioManager.play_bgm("gameover")


func _on_stage_cleared(_zone_id: String, next_up: String, next_down: String) -> void:
	player.controls_enabled = false
	bullet_pool.clear_enemy_bullets(true)
	hud.bonus = 30000 + (50000 if GameState.deaths == 0 else 0)
	GameState.add_score(hud.bonus)
	GameState.save_hiscore()

	_next_up = next_up
	_next_down = next_down
	_mode = "results"
	hud.mode = _mode
	_result_timer = 4.15


func _show_route() -> void:
	if _next_up == "" and _next_down == "":
		AudioManager.play_bgm("ending")
		_mode = "victory"
		hud.mode = "victory"
		_input_lock = 0.6
	else:
		AudioManager.play_bgm("route")
		_mode = "zone_select"
		hud.mode = "zone_select"
		hud.branch_up = _next_up
		hud.branch_down = _next_down
		hud.branch_choice = 0
		_input_lock = 0.45


func _process(delta: float) -> void:
	if _input_lock > 0.0:
		_input_lock = maxf(0.0, _input_lock - delta)

	var confirm := Input.is_action_just_pressed("fire_primary") or Input.is_action_just_pressed("pause_game")
	var horizontal := int(Input.is_action_just_pressed("move_right")) - int(Input.is_action_just_pressed("move_left"))
	var vertical := int(Input.is_action_just_pressed("move_down")) - int(Input.is_action_just_pressed("move_up"))
	var coin := Input.is_action_just_pressed("insert_credit")
	if GameState.demo:
		_idle += delta
		if confirm or coin or horizontal or vertical or Input.is_action_just_pressed("cycle_weapon") or Input.is_action_just_pressed("fire_bomb") or _idle >= 24.0:
			_enter_title()
			if coin:
				GameState.add_credit()
			return
	if coin:
		GameState.add_credit()

	match _mode:
		"results":
			_result_timer -= delta
			if _result_timer <= 0 or (confirm and _result_timer < 3.5):
				_show_route()
		"sound":
			if horizontal or vertical:
				hud.track = wrapi(hud.track+horizontal+vertical,0,AudioManager.TRACKS.size())
				AudioManager.play_bgm(AudioManager.TRACKS[hud.track])
			if confirm:
				_enter_title()
		"initials":
			hud.cursor = wrapi(hud.cursor+horizontal,0,3)
			if vertical:
				hud.initials[hud.cursor] = char(wrapi(hud.initials.unicode_at(hud.cursor)-vertical,65,91))
			if confirm:
				GameState.register_score(hud.initials)
				_mode = "records"
				hud.mode = _mode
		"records":
			if confirm:
				_enter_title()
		"title":
			_idle = 0.0 if horizontal or vertical or coin or confirm else _idle+delta
			if _idle >= 16.0:
				GameState.demo = true
				_start_new_game()
				player.invuln_timer = 999
				return
			if vertical:
				_mode = "sound" if vertical < 0 else "records"
				hud.mode = _mode
				hud.track = 0
				return
			if Input.is_action_just_pressed("move_left") or Input.is_action_just_pressed("move_right"):
				GameState.difficulty_mode = 1 - GameState.difficulty_mode
				GameState.save_hiscore()
				AudioManager.play_sfx("hit")
			elif _input_lock <= 0.0 and (Input.is_action_just_pressed("fire_primary") or Input.is_action_just_pressed("pause_game")):
				AudioManager.play_sfx("powerup")
				_start_new_game()

		"playing":
			if Input.is_action_just_pressed("pause_game"):
				_mode = "paused"
				hud.mode = "paused"
				hud.pause_index = 0
				player.controls_enabled = false
				get_tree().paused = true
				AudioManager.pause_music(true)
				return
			if _hitstop_timer > 0.0:
				_hitstop_timer = maxf(0.0, _hitstop_timer - delta)
				return
			stage_director.step(delta)
			bullet_pool.step(delta, player, enemy_container.get_children(), stage_director.get_active_boss())

		"zone_select":
			if _input_lock > 0.0:
				return
			if Input.is_action_just_pressed("move_up"):
				hud.branch_choice = 0
				AudioManager.play_sfx("hit")
			elif Input.is_action_just_pressed("move_down"):
				hud.branch_choice = 1
				AudioManager.play_sfx("hit")
			elif Input.is_action_just_pressed("fire_primary") or Input.is_action_just_pressed("pause_game"):
				AudioManager.play_sfx("powerup")
				var chosen := hud.branch_up if hud.branch_choice == 0 else hud.branch_down
				_start_next_zone(chosen)

		"paused":
			if Input.is_action_just_pressed("move_up"):
				hud.pause_index = (hud.pause_index + 6) % 7
				AudioManager.play_sfx("hit")
			elif Input.is_action_just_pressed("move_down"):
				hud.pause_index = (hud.pause_index + 1) % 7
				AudioManager.play_sfx("hit")
			elif Input.is_action_just_pressed("pause_game"):
				_resume_from_pause()
			elif Input.is_action_just_pressed("fire_primary"):
				_activate_pause_item()

		"continue":
			hud.continue_timer -= delta
			if _input_lock <= 0.0 and (Input.is_action_just_pressed("fire_primary") or Input.is_action_just_pressed("pause_game")):
				if GameState.continue_run():
					AudioManager.resume_music()
					AudioManager.play_sfx("powerup")
					bullet_pool.clear_enemy_bullets(false)
					player.reset_for_stage()
					player.controls_enabled = true
					_mode = "playing"
					hud.mode = "playing"
			elif hud.continue_timer <= 0.0:
				_mode = "gameover"
				hud.mode = "gameover"
				_input_lock = 0.4
				AudioManager.play_bgm("gameover")

		"gameover", "victory":
			if _input_lock <= 0.0 and (Input.is_action_just_pressed("fire_primary") or Input.is_action_just_pressed("pause_game")):
				hud.initials = "AAA"
				hud.cursor = 0
				_mode = "initials" if GameState.records.size()<10 or GameState.score>GameState.records.back()[1] else "records"
				hud.mode = _mode


func _resume_from_pause() -> void:
	get_tree().paused = false
	AudioManager.pause_music(false)
	_mode = "playing"
	hud.mode = "playing"
	player.controls_enabled = true


func _activate_pause_item() -> void:
	AudioManager.play_sfx("powerup")
	match hud.pause_index:
		0:
			_resume_from_pause()
		1:
			GameState.autofire_enabled = not GameState.autofire_enabled
			GameState.save_hiscore()
		2:
			GameState.scanlines_enabled = not GameState.scanlines_enabled
			GameState.save_hiscore()
		3:
			GameState.speed_index = (GameState.speed_index+1)%3
			GameState.save_hiscore()
		4:
			GameState.shake = not GameState.shake
			GameState.save_hiscore()
		5:
			_enter_title()
		6:
			GameState.save_hiscore()
			_mode = "quitting"
			AudioManager.stop_all()
			await get_tree().create_timer(0.25).timeout
			get_tree().quit()
