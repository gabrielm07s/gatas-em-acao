extends Node

const Menu := preload("res://core/menus/main_menu.tscn")
const Pause := preload("res://core/menus/pause_menu.tscn")
const Map := preload("res://world_map/world_map.tscn")
const Stage := preload("res://gameplay/campaign_stage.tscn")
const Results := preload("res://ui/results/stage_results.tscn")
const Audio := preload("res://core/audio_director.gd")
const Coop := preload("res://net/coop_session.gd")
const PATHS := {
	"fase1_casa_araxa": "level1_casa_araxa",
	"fase2_casa_da_vo": "level2_casa_da_vo",
	"fase3_apartamento_moderno": "level3_apartamento",
	"fase4_casarao_antigo": "level4_casarao",
	"fase5_covil_da_rainha": "level5_covil_da_rainha",
}

var db := SpecDatabase.new()
var progress := ProgressManager.new()
var audio := Audio.new()
var coop := Coop.new()
var pause = Pause.instantiate()
var overlay := CanvasLayer.new()
var save_path := "user://save_v2.json"
var levels: Array
var screen
var stage
var results
var touch := OS.has_feature("mobile") or DisplayServer.is_touchscreen_available()
var profile := "mobile" if OS.has_feature("mobile") else "alto"
var arena_only := false
var notice := AcceptDialog.new()


func _ready() -> void:
	var path := "res://data"
	if not FileAccess.file_exists(path + "/levels.json"):
		path = ProjectSettings.globalize_path("res://../../specs/data").simplify_path()
	if not db.load_from(path) or not progress.setup(db):
		push_error(str(db.get_errors()))
		return
	levels = db.get_levels()
	add_child(audio)
	overlay.layer = 20
	overlay.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(overlay)
	overlay.add_child(pause)
	overlay.add_child(notice)
	add_child(coop)
	notice.title = "Gatas em Ação"
	pause.continuar_pedido.connect(resume)
	pause.voltar_pedido.connect(resume)
	pause.reiniciar_pedido.connect(restart)
	pause.mapa_pedido.connect(world_map)
	pause.perfil_escolhido.connect(graphics)
	pause.toque_alterado.connect(set_touch)
	graphics(profile)
	get_viewport().size_changed.connect(func(): graphics(profile))
	pause.define_toque(touch)
	if FileAccess.file_exists(save_path) and not progress.load_save(save_path):
		_message("Não foi possível ler o progresso salvo.")
	arena_only = "--arena" in OS.get_cmdline_user_args()
	if arena_only:
		arena()
	else:
		menu()


func _message(text: String) -> void:
	notice.dialog_text = text
	notice.popup_centered()


func _replace(next) -> void:
	resume()
	if results:
		results.queue_free()
		results = null
	if screen:
		remove_child(screen)
		screen.queue_free()
	screen = next
	stage = null
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	add_child(screen)


func menu() -> void:
	_replace(Menu.instantiate())
	audio.screen("menu_mapa")
	screen.jogar_solo_pedido.connect(world_map)
	screen.jogar_dupla_pedido.connect(coop.open_lobby)
	screen.opcoes_pedidas.connect(options)
	screen.sair_pedido.connect(get_tree().quit)


func world_map() -> void:
	arena_only = false
	_replace(Map.instantiate())
	audio.screen("menu_mapa")
	var medals := {}
	for info in levels:
		medals[info.id] = progress.get_petiscos(info.id)
	screen.set_progress(medals)
	screen.jogar_pressionado.connect(play)


func play(id: String, invited := false) -> void:
	if not invited and coop.refuses_play():
		return
	if not invited and not progress.is_unlocked(id):
		_message("Conclua a casa anterior para liberar esta fase.")
		return
	var file: String = PATHS[id]
	var path := "res://levels/%s/%s.tscn" % [file, file]
	if not ResourceLoader.exists(path):
		var prefix := file.get_slice("_", 0) + "_"
		for folder in DirAccess.get_directories_at("res://levels"):
			if folder.begins_with(prefix):
				path = "res://levels/%s/%s.tscn" % [folder, folder]
				break
	if not ResourceLoader.exists(path):
		_message("Esta casa ainda está em construção. Seu progresso está salvo.")
		return
	_open_stage(id, load(path))


func arena() -> void:
	arena_only = true
	_open_stage("fase5_covil_da_rainha", preload("res://gameplay/boss_arena.tscn"))


func _open_stage(id: String, scene: PackedScene) -> void:
	var next = Stage.instantiate()
	var info: Dictionary = levels.filter(func(f): return f.id == id).front()
	next.configure(scene, info, db, audio)
	next.completed.connect(_results)
	next.retry.connect(restart, CONNECT_DEFERRED)
	next.pause_requested.connect(options)
	_replace(next)
	stage = next
	set_touch(touch)
	audio.screen(id)


func _results(run: Dictionary) -> void:
	var id: String = stage.level_id
	var result: Dictionary = progress.evaluate(id, run) if arena_only else progress.record(id, run)
	if not arena_only and not progress.save(save_path):
		_message("Não foi possível gravar o progresso.")
	results = Results.instantiate()
	overlay.add_child(results)
	results.proxima_pedida.connect(world_map)
	results.repetir_pedido.connect(restart)
	results.petisco_revelado.connect(func(slot, earned):
		if earned:
			audio.cue("fanfarra_petisco_" + str(slot)))
	results.mostra(id, {"tempo_s":run.time_s, "dano":run.damage_taken, "baratas":run.kills}, result.petiscos)


func restart() -> void:
	if arena_only:
		arena()
	elif stage:
		play(stage.level_id)


func options() -> void:
	if stage and stage.locked:
		return
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	pause.abre(stage == null)


func resume() -> void:
	pause.fecha()
	get_tree().paused = false
	if stage and not stage.locked:
		stage.freeze_controls(false)


func graphics(id: String) -> void:
	profile = id
	pause.define_perfil(id)
	var height: float = {"alto":1080.0, "equilibrado":720.0, "mobile":540.0}[id]
	get_viewport().scaling_3d_scale = clampf(height / maxf(1, get_viewport().size.y), 0.4, 2.0)


func set_touch(enabled: bool) -> void:
	touch = enabled
	pause.define_toque(enabled)
	if stage:
		stage.hud.toque_ativo = enabled


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and stage and not results and not stage.locked:
		get_viewport().set_input_as_handled()
		options()
