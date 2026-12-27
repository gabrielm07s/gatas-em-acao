extends Node3D

signal sound_played(event: String)

const PERSONAL := ["zoomies_aura", "faro_bigodes"] ## each device draws these from the cat's state

var sounds: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://audio/sfx_manifest.json")).events
var effects: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://vfx/vfx_manifest.json")).effects
var _assets := {}
var outbox = null ## co-op host: what the other device still has to play. null when there is none
var actor ## cat whose own device already plays this, so it is not relayed


func _asset(path: String) -> Resource:
	if not _assets.has(path):
		# WAV import metadata isn't tracked. Also support direct runs from a worktree.
		if path.ends_with(".wav") and not ResourceLoader.exists(path):
			_assets[path] = AudioStreamWAV.load_from_file(path)
		else:
			_assets[path] = load(path)
	return _assets[path]


func sound(event: String, at: Vector3) -> void:
	var entry: Dictionary = sounds[event]
	var player := AudioStreamPlayer3D.new()
	player.stream = _asset(entry.files.pick_random())
	player.volume_db = entry.volume_db - 5.0
	player.max_db = -4.0
	player.pitch_scale = randf_range(entry.pitch_scale[0], entry.pitch_scale[1])
	if AudioServer.get_bus_index(entry.bus) >= 0:
		player.bus = entry.bus
	add_child(player)
	player.global_position = at
	player.finished.connect(player.queue_free)
	player.play()
	sound_played.emit(event)
	if outbox != null and actor == null:
		outbox.append([event, at])


func effect(event: String, cat: Node3D, attached := false, options := {}) -> Node3D:
	var entry: Dictionary = effects[event]
	var scene: PackedScene = _asset(entry.scene)
	var fx = scene.instantiate()
	fx.auto_play = false
	if attached:
		cat.add_child(fx)
	else:
		add_child(fx)
		fx.global_transform = cat.global_transform
	fx.configura(entry.get("config", options))
	fx.play()
	if outbox != null and actor == null and event not in PERSONAL:
		outbox.append([event, fx, cat, attached, options])
	return fx
