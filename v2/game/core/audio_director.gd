extends Node

var tracks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://audio/music/music_manifest.json")).tracks
var events: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://audio/sfx_manifest.json")).events
var current := ""
var zooming := false
var music: AudioStreamPlayer
var ambience: AudioStreamPlayer
var _streams := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	AudioServer.set_bus_layout(preload("res://audio/default_bus_layout.tres"))


func screen(key: String) -> void:
	current = key
	zooming = false
	var track: Dictionary = tracks[key]
	music = _transition(music, track.music, "Music", track.volume_db)
	ambience = _transition(ambience, track.ambience, "Ambience", track.ambience_volume_db)


func zoom(enabled: bool) -> void:
	if enabled == zooming or current == "":
		return
	zooming = enabled
	var track: Dictionary = tracks.zoomies if enabled else tracks[current]
	music = _transition(music, track.music, "Music", track.volume_db)


func _stream(path: String) -> AudioStream:
	if not _streams.has(path):
		_streams[path] = load(path) if ResourceLoader.exists(path) else AudioStreamWAV.load_from_file(path)
	return _streams[path]


func _transition(previous: AudioStreamPlayer, path, bus: String, volume) -> AudioStreamPlayer:
	if previous:
		if path and previous.stream == _stream(path):
			return previous
		var fade := previous.create_tween()
		fade.tween_property(previous, "volume_db", -55, 0.55)
		fade.tween_callback(previous.queue_free)
	if not path:
		return null
	var player := AudioStreamPlayer.new()
	player.stream = _stream(path)
	player.bus = bus
	player.volume_db = -55
	add_child(player)
	player.finished.connect(player.play)
	player.play()
	player.create_tween().tween_property(player, "volume_db", float(volume), 0.6)
	return player


func cue(key: String) -> void:
	var spec: Dictionary = events[key]
	var player := AudioStreamPlayer.new()
	player.bus = spec.bus
	player.stream = _stream(spec.files.pick_random())
	player.volume_db = spec.volume_db
	player.pitch_scale = randf_range(spec.pitch_scale[0], spec.pitch_scale[1])
	add_child(player)
	player.finished.connect(player.queue_free)
	player.play()
