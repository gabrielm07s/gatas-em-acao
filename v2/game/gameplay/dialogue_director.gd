extends Node

signal closed(id: String) ## the scene ended on every device

const Box := preload("res://ui/dialogue/dialogue_box.tscn")

var box
var audio
var stage
var next_swap := 0.0
var hints := {}
var _pending := []
# Co-op (MULTIPLAYER_SYNC 6): anyone moves to the next line. Skipping takes both, or 5 s.
const INTRO := "apresentacao" ## the boss presentation, which has no lines of its own
const SKIP_WAIT := 5.0
var _skipped := false
var _line := 0
var _vote := ""
var _voter := 0
var _wait := 0.0


func setup(host, director) -> void:
	stage = host
	audio = director
	box = Box.instantiate()
	stage.get_node("Overlay").add_child(box)
	box.linha_iniciada.connect(_voice)
	box.pulada.connect(func(_id): _skipped = true)
	box.terminada.connect(_advance)
	stage.switched.connect(_swap)
	stage.world.launched.connect(_prop)
	stage.world.unlatched.connect(func(): scene("fase1_porta_banheiro", "banter"))
	for cat in [stage.active, stage.partner]:
		cat.boosted.connect(func(id): bark("caixa_de_areia_" + id))


func _voice(_key: String, speaker: String, _emotion: String) -> void:
	if speaker in ["bilili", "ziluzinha"]:
		audio.cue("dialogo_blip_" + speaker)
	if box.modo == "cutscene" and box._indice > _line:
		_line = box._indice
		_tell("line", [box._id, _line])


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
	if stage.guest or stage.finished or not box.toca_bark(key):
		return false
	_tell("bark", [key, box._ultimo_bark[key]])
	return true


func scene(key: String, mode := "cutscene") -> void:
	if stage.guest:
		return
	if mode == "cutscene" and box.esta_tocando() and box.modo == "cutscene":
		_pending.append(key)
		return
	show_scene(key, mode)
	_tell("scene", [key, mode, 0])


func show_scene(key: String, mode: String, line := 0) -> void:
	if stage.combat.boss:
		stage.combat.boss.hurry()
	if mode == "cutscene":
		stage.freeze_controls(true)
	_vote = ""
	_line = line
	box.toca_cena(key, mode)
	if line > 0:
		box._mostra(line)


func shared() -> bool:
	return stage.coop != null and stage.coop.linked


func _tell(kind: String, data: Array) -> void:
	if shared():
		stage.coop.send(kind, data)


func _advance(id: String) -> void:
	var skipped := _skipped
	_skipped = false
	if box.modo != "cutscene":
		if not stage.guest:
			_after(id)
	elif not shared():
		_after(id)
	elif stage.guest:
		_tell("vote" if skipped else "end", [id])
	elif skipped:
		vote(id, 1)
	else:
		finish(id)


## The other device moved to a later line.
func follow_line(id: String, line: int) -> void:
	if box.esta_tocando() and box._id == id and line > box._indice and line < box._linhas.size():
		_line = line
		box._mostra(line)


func skip_intro() -> void:
	if not shared():
		stage.combat.boss.hurry()
	elif stage.guest:
		_tell("vote", [INTRO])
	else:
		vote(INTRO, 1)


## Host only. who: 1 or 2.
func vote(id: String, who: int) -> void:
	if who != 1 and not _open(id):
		return
	if _vote != id:
		_vote = id
		_voter = who
		_wait = SKIP_WAIT
		stage.coop.announce_skip(who)
	elif who != _voter:
		finish(id)


func _process(dt: float) -> void:
	if _vote == "":
		return
	_wait -= dt
	if _wait <= 0 or not shared():
		finish(_vote)


## The guest answers late: its scene may be over here already.
func _open(id: String) -> bool:
	if id == INTRO:
		return stage.combat.boss != null and stage.combat.boss.presenting
	return _vote == id or (box.esta_tocando() and box._id == id)


func guest_ended(id: String) -> void:
	if id != INTRO and _open(id):
		finish(id)


## Closes the scene on both devices.
func finish(id: String) -> void:
	_vote = ""
	if not stage.guest:
		_tell("finish", [id])
	if id == INTRO:
		stage.combat.boss.hurry()
		return
	if box.esta_tocando() and box._id == id:
		box._esconde()
	_after(id)


func _after(id: String) -> void:
	if not _pending.is_empty():
		scene(_pending.pop_front())
	elif stage.locked and not stage.finished:
		stage.freeze_controls(false)
		stage.dialogue_done(id)
	closed.emit(id)
