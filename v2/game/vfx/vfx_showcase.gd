extends Node3D
# Vitrine: chão, luz, câmera e um efeito por vez, com modelo de referência na escala real.
# Assistir:  godot --path v2/game res://vfx/vfx_showcase.tscn
# Gravar:    godot --path v2/game --write-movie C:/pasta/vfx.avi --fixed-fps 30 res://vfx/vfx_showcase.tscn -- --uma-vez

const ZILU := "res://characters/ziluzinha/ziluzinha.glb"
const BEL := "res://characters/bilili/bilili.glb"
const COMUM := "res://enemies/barata_comum.glb"
const CASCUDA := "res://enemies/barata_cascuda.glb"
const TOXICA := "res://enemies/barata_toxica.glb"
const CHEFA := "res://enemies/dona_baratona.glb"

# id: [título, segundos na tela, câmera, alvo, modelo, posição do efeito]
const ROTEIRO := {
	"barrigada": ["Barrigada Sísmica", 1.2, Vector3(0, 1.9, 2.5), Vector3(0, 0.1, 0), BEL, Vector3.ZERO],
	"arranhao": ["Arranhão", 0.8, Vector3(0.5, 1.3, 1.6), Vector3(0, 0.15, 0.2), ZILU, Vector3.ZERO],
	"coelhinho": ["Coelhinho", 1.2, Vector3(0.3, 0.6, 1.2), Vector3(0, 0.15, 0), COMUM, Vector3.ZERO],
	"bloqueio_carapaca": ["Bloqueio de Carapaça", 0.8, Vector3(0.3, 0.7, 1.2), Vector3(0, 0.15, 0), CASCUDA, Vector3(0, 0.17, 0.18)],
	"zoomies_aura": ["Zoomies", 1.8, Vector3(0, 1.7, 2.3), Vector3(0, 0.1, 0), ZILU, Vector3.ZERO],
	"areia_cavar": ["Caixa de Areia Rosa", 1.9, Vector3(1.2, 0.8, 1.1), Vector3(0, 0.15, 0.1), BEL, Vector3.ZERO],
	"miado_sonico": ["Miado Sônico", 1.2, Vector3(3.3, 3.4, 1.6), Vector3(0, 0, 1.4), ZILU, Vector3.ZERO],
	"faro_bigodes": ["Faro de Bigodes", 1.6, Vector3(0.4, 2.6, -1.9), Vector3(0, 0, 0.9), BEL, Vector3.ZERO],
	"nuvem_toxica": ["Nuvem tóxica", 1.8, Vector3(0, 2.3, 3.0), Vector3(0, 0.1, 0), TOXICA, Vector3.ZERO],
	"barata_abate": ["Barata abatida", 0.8, Vector3(0.3, 0.8, 1.2), Vector3(0, 0.15, 0), "", Vector3.ZERO],
	"baratona_quebra_estagio": ["Dona Baratona troca de estágio", 1.7, Vector3(0, 2.6, 4.0), Vector3(0, 0.4, 0), CHEFA, Vector3.ZERO],
	"petisco_coleta": ["Petisco", 0.9, Vector3(0.2, 0.7, 1.1), Vector3(0, 0.18, 0), "", Vector3.ZERO],
	"petisco_dourado": ["Petisco Dourado", 1.0, Vector3(0.3, 1.1, 1.8), Vector3(0, 0.15, 0), "", Vector3.ZERO],
}

var automatico := true
var _efeitos: Dictionary
var _camera := Camera3D.new()
var _titulo := Label.new()
var _modelo: Node3D
var _efeito: Node3D
var _correndo := false
var _t := 0.0


func _ready() -> void:
	_efeitos = JSON.parse_string(FileAccess.get_file_as_string("res://vfx/vfx_manifest.json")).effects
	_monta_palco()
	if automatico:
		_roda()


## Põe o efeito no palco (com o modelo de referência) e devolve a instância já tocando.
func dispara(id: String) -> Node3D:
	var r: Array = ROTEIRO[id]
	for velho: Variant in [_modelo, _efeito]:  # sem tipo: o efeito pode já ter se liberado
		if is_instance_valid(velho):
			velho.queue_free()
	_titulo.text = r[0]
	_camera.position = r[2]
	_camera.look_at(r[3])
	_modelo = null
	if r[4] != "":
		_modelo = (load(r[4]) as PackedScene).instantiate()
		add_child(_modelo)
		var anims := _modelo.find_children("*", "AnimationPlayer", true, false)
		if not anims.is_empty() and anims[0].has_animation("idle"):
			anims[0].play("idle")

	var e: Dictionary = _efeitos[id]
	_efeito = (load(e.scene) as PackedScene).instantiate()
	_efeito.auto_play = false
	_efeito.configura(e.get("config", {}))
	_efeito.position = r[5]
	_correndo = id == "zoomies_aura"
	_t = 0.0
	if _correndo and _modelo:  # a aura vai junto com a gata
		_modelo.add_child(_efeito)
	else:
		add_child(_efeito)
	if id == "faro_bigodes":
		_efeito.configura({"direcao": Vector3(0.35, 0, 1)})
	_efeito.play()
	return _efeito


func _roda() -> void:
	var uma_vez := "--uma-vez" in OS.get_cmdline_user_args()
	while true:
		for id: String in ROTEIRO:
			dispara(id)
			await get_tree().create_timer(ROTEIRO[id][1]).timeout
		if uma_vez:
			get_tree().quit()
			return


func _process(delta: float) -> void:
	if not _correndo or not is_instance_valid(_modelo):
		return
	_t += delta
	var a := _t * 3.6
	_modelo.position = Vector3(sin(a), 0, cos(a)) * 0.75
	_modelo.rotation.y = a + PI / 2.0


func _monta_palco() -> void:
	var ambiente := Environment.new()
	ambiente.background_mode = Environment.BG_COLOR
	ambiente.background_color = Color(0.13, 0.11, 0.16)
	ambiente.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ambiente.ambient_light_color = Color(0.75, 0.72, 0.85)
	ambiente.ambient_light_energy = 0.55
	ambiente.tonemap_mode = Environment.TONE_MAPPER_ACES  # mesmo das fases
	ambiente.tonemap_white = 6.0
	ambiente.glow_enabled = true
	ambiente.glow_intensity = 0.35
	ambiente.glow_bloom = 0.02
	ambiente.glow_hdr_threshold = 1.1
	var mundo := WorldEnvironment.new()
	mundo.environment = ambiente
	add_child(mundo)

	var sol := DirectionalLight3D.new()
	sol.rotation_degrees = Vector3(-52, 32, 0)
	sol.light_energy = 1.1
	sol.shadow_enabled = true
	add_child(sol)

	var piso := MeshInstance3D.new()
	var plano := PlaneMesh.new()
	plano.size = Vector2(24, 24)
	var madeira := StandardMaterial3D.new()
	madeira.albedo_color = Color(0.36, 0.27, 0.22)
	madeira.roughness = 0.9
	plano.material = madeira
	piso.mesh = plano
	add_child(piso)

	_camera.fov = 45
	add_child(_camera)
	_camera.current = true

	_titulo.add_theme_font_size_override("font_size", 26)
	_titulo.add_theme_color_override("font_outline_color", Color.BLACK)
	_titulo.add_theme_constant_override("outline_size", 8)
	_titulo.position = Vector2(20, 14)
	add_child(_titulo)
