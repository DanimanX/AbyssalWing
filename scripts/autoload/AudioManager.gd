extends Node

## Lightweight retro audio manager with pooled SFX channels & click-free Ogg looping.

var TRACKS: Array = ["title"] + GameState.ZONE_MUSIC + [
	"boss", "boss_anemone", "boss_urchin", "boss_lobster", "boss_kraken",
	"boss_manta", "final", "route", "warning", "continue", "gameover", "clear", "ending",
]
const NAMES := [
	"ABYSSAL WING",
	"A  STEEL HORIZON",
	"B  CRIMSON CURRENT", "C  GLASS TRENCH",
	"D  MECHANICAL DEPTHS", "E  FLOODED HALLS", "F  RIFT SIGNAL",
	"G  NEON GRAVEYARD", "H  AFTERIMAGE", "I  MAGMA RUN", "J  GLACIAL VEIL",
	"K  LEVIATHAN RISING", "L  PLASMA FORGE", "M  STARFALL", "N  ACID RAIN", "O  DARK TIDE",
	"P  BLACK OCEAN", "Q  CHROME SKYLINE", "R  VIOLET SHIFT", "S  HYPERDIVE",
	"T  SULFUR STORM", "U  SILENT ORBIT",
	"V  LAST DIVE", "W  GALE FORCE", "X  TOTAL ECLIPSE", "Y  REDLINE",
	"Z  ABYSSAL GATE", "Z' CORE BREACH", "V' OMEGA LIGHT",
	"TITANIUM FANGS", "PETAL CYCLONE", "BRIAR CROWN", "SCISSOR LOCK",
	"SPIRAL MAW", "LIGHTNING WINGS", "BIOLOGICAL NIGHTMARE",
	"FORKED CURRENT", "PREDATOR WARNING", "ONE MORE CREDIT", "SIGNAL LOST",
	"MISSION COMPLETE", "OCEAN OF VICTORY",
]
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
	sfx_map["coin"] = "res://assets/audio/sfx_coin.wav"
	for weapon in GameState.WEAPONS:
		sfx_map[weapon] = "res://assets/audio/voice_%s.wav" % weapon.to_lower()
	for key in sfx_map:
		var path: String = sfx_map[key]
		if ResourceLoader.exists(path):
			_streams[key] = load(path)

	for key in TRACKS:
		var stream := load("res://assets/audio/bgm_%s.ogg" % key) as AudioStreamOggVorbis
		stream.loop = key not in ["clear", "warning", "continue", "gameover"]
		_bgm_streams[key] = stream


func play_bgm(track_name: String, offset := 0.0) -> void:
	if track_name == _current_bgm and _bgm_player.playing:
		return
	_current_bgm = track_name
	if _bgm_streams.has(track_name):
		_bgm_player.stream = _bgm_streams[track_name]
		_bgm_player.play(offset)


var _resume_track := ""
var _resume_position := 0.0


func remember_music() -> void:
	_resume_track = _current_bgm
	_resume_position = _bgm_player.get_playback_position()


func resume_music() -> void:
	play_bgm(_resume_track, _resume_position)


func pause_music(paused: bool) -> void:
	_bgm_player.stream_paused = paused


func stop_bgm() -> void:
	_current_bgm = ""
	if is_instance_valid(_bgm_player):
		_bgm_player.stop()


func stop_all() -> void:
	stop_bgm()
	for p in _sfx_players:
		p.stop()


func _exit_tree() -> void:
	stop_all()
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
