extends Node

const Box := preload("res://ui/dialogue/dialogue_box.tscn")

var box
var audio
var stage
var next_swap := 0.0
var hints := {}
var _pending := []


func setup(host, director) -> void:
	stage = host
	audio = director
	box = Box.instantiate()
	stage.get_node("Overlay").add_child(box)
	box.linha_iniciada.connect(_voice)
	box.terminada.connect(_advance)
	stage.switched.connect(_swap)
	stage.world.launched.connect(_prop)
	stage.world.unlatched.connect(func(): scene("fase1_porta_banheiro", "banter"))
	for cat in [stage.active, stage.partner]:
		cat.boosted.connect(func(id): bark("caixa_de_areia_" + id))


func _voice(_key: String, speaker: String, _emotion: String) -> void:
	if speaker in ["bilili", "ziluzinha"]:
		audio.cue("dialogo_blip_" + speaker)


func _swap(cat) -> void:
	var config: Dictionary = stage.spec.world.swap
	if stage.elapsed >= next_swap and randf() < config.bark_chance:
		if bark("troca_para_" + cat.id):
			next_swap = stage.elapsed + config.bark_cooldown_s


func _prop(cat, _body) -> void:
	bark("derrubou_objeto_" + cat.id)


func hint(sheet: Dictionary) -> void:
	if sheet.has("hint_dialogue") and not hints.has(sheet.id):
		if bark(sheet.hint_dialogue):
			hints[sheet.id] = true


func bark(key: String) -> bool:
	return not stage.finished and box.toca_bark(key)


func scene(key: String, mode := "cutscene") -> void:
	if mode == "cutscene" and box.esta_tocando() and box.modo == "cutscene":
		_pending.append(key)
		return
	if mode == "cutscene":
		stage.freeze_controls(true)
	box.toca_cena(key, mode)


func _advance(_id: String) -> void:
	if not _pending.is_empty():
		scene(_pending.pop_front())
	elif stage.locked and not stage.finished:
		stage.freeze_controls(false)
		stage.dialogue_done(_id)
