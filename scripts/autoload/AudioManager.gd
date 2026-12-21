extends Node

## Lightweight retro audio manager with pooled SFX channels & click-free WAV looping.

const SFX_CHANNELS := 10

var _bgm_player: AudioStreamPlayer
var _sfx_players: Array[AudioStreamPlayer] = []
var _sfx_cursor: int = 0
var _streams: Dictionary = {}
var _bgm_streams: Dictionary = {}
var _current_bgm: String = ""
var _last_play_ms: Dictionary = {}

const SFX_COOLDOWN_MS := {
	"shot": 55,
	"laser": 65,
	"wave": 75,
	"missile": 90,
	"hit": 45,
	"explode_small": 50,
}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_bgm_player = AudioStreamPlayer.new()
	_bgm_player.bus = &"Music"
	add_child(_bgm_player)

	for i in range(SFX_CHANNELS):
		var p := AudioStreamPlayer.new()
		p.bus = &"SFX"
		add_child(p)
		_sfx_players.append(p)

	_preload_audio()


func _preload_audio() -> void:
	var sfx_map := {
		"shot": "res://assets/audio/sfx_shot.wav",
		"laser": "res://assets/audio/sfx_laser.wav",
		"wave": "res://assets/audio/sfx_wave.wav",
		"missile": "res://assets/audio/sfx_missile.wav",
		"hit": "res://assets/audio/sfx_hit.wav",
		"explode_small": "res://assets/audio/sfx_explode_small.wav",
		"explode_big": "res://assets/audio/sfx_explode_big.wav",
		"powerup": "res://assets/audio/sfx_powerup.wav",
		"shield_hit": "res://assets/audio/sfx_shield_hit.wav",
		"blackhole": "res://assets/audio/sfx_blackhole.wav",
		"warning": "res://assets/audio/sfx_warning.wav",
		"player_die": "res://assets/audio/sfx_player_die.wav",
		"zone_clear": "res://assets/audio/sfx_zone_clear.wav",
	}
	for key in sfx_map:
		var path: String = sfx_map[key]
		if ResourceLoader.exists(path):
			_streams[key] = load(path)

	var bgm_map := {
		"title": "res://assets/audio/bgm_title.wav",
		"stage": "res://assets/audio/bgm_stage.wav",
		"stage_b": "res://assets/audio/bgm_stage_b.wav",
		"boss": "res://assets/audio/bgm_boss.wav",
	}
	for key in bgm_map:
		var path: String = bgm_map[key]
		if ResourceLoader.exists(path):
			var stream := load(path)
			if stream is AudioStreamWAV:
				var wav := stream.duplicate() as AudioStreamWAV
				wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
				wav.loop_begin = 0
				wav.loop_end = int(wav.data.size() / 2)
				_bgm_streams[key] = wav
			else:
				_bgm_streams[key] = stream


func play_bgm(track_name: String) -> void:
	if track_name == _current_bgm and _bgm_player.playing:
		return
	_current_bgm = track_name
	if _bgm_streams.has(track_name):
		_bgm_player.stream = _bgm_streams[track_name]
		_bgm_player.play()


func stop_bgm() -> void:
	_current_bgm = ""
	if is_instance_valid(_bgm_player):
		_bgm_player.stop()


func _exit_tree() -> void:
	stop_bgm()
	if is_instance_valid(_bgm_player):
		_bgm_player.stream = null
	for p in _sfx_players:
		if is_instance_valid(p):
			p.stop()
			p.stream = null
	_streams.clear()
	_bgm_streams.clear()


func play_sfx(name: String, pitch_jitter: float = 0.04, volume_db: float = 0.0) -> void:
	if not _streams.has(name):
		return
	var now := Time.get_ticks_msec()
	var cd: int = int(SFX_COOLDOWN_MS.get(name, 20))
	if now - int(_last_play_ms.get(name, 0)) < cd:
		return
	_last_play_ms[name] = now

	var player := _sfx_players[_sfx_cursor]
	_sfx_cursor = (_sfx_cursor + 1) % SFX_CHANNELS
	player.stream = _streams[name]
	player.volume_db = volume_db
	player.pitch_scale = 1.0 + randf_range(-pitch_jitter, pitch_jitter)
	player.play()
