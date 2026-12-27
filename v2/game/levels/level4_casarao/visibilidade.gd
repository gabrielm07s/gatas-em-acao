extends Node
# Mostra só as malhas que se alcança com a vista a partir do cômodo da câmera. O corte por oclusão do Godot não descarta
# malhas do tamanho de um cômodo que passam por cima ou por baixo da câmera: sem isto, os três andares são desenhados sempre.
# Só apresentação: não mexe em colisores, luzes nem atores.

const COMODO := {
	"porao": ["arq_porao", "porao_moveis", "porao_leste"], "adega": ["arq_adega", "adega_moveis"], "hall_escadaria": ["arq_hall", "hall_escadaria"],
	"biblioteca": ["arq_biblioteca", "biblioteca", "biblioteca_estantes"], "sotao": ["arq_sotao", "sotao_moveis", "sotao_leste"],
}
# da biblioteca vê-se, pelo vão da escada, só a escada e as paredes do porão. Entre o hall e o sótão vê-se pelos degraus da escada recolhida
const VISTA := {"porao": ["porao", "adega", "hall_escadaria"], "adega": ["adega", "porao"], "hall_escadaria": ["hall_escadaria", "biblioteca", "porao", "arq_sotao"], "biblioteca": ["biblioteca", "hall_escadaria", "arq_porao"], "sotao": ["sotao", "hall_escadaria"]}
const ESPERA := 90  # quadros com tudo à mostra: as sondas de reflexo capturam uma face por quadro

var malhas := {}
var quadro := 0
var atual := ""
@onready var fase: Node3D = get_parent()
@onready var escada: Node3D = fase.get_node("mecanismos/escada_do_sotao")

func _ready():
	for m in fase.get_node("casa").find_children("*", "MeshInstance3D", true, false): malhas[String(m.name)] = m
	malhas["vidros_cortinas"] = fase.get_node("leves")

func _process(_d: float):
	quadro += 1
	var cam := get_viewport().get_camera_3d()
	if quadro < ESPERA or cam == null: return
	var p := cam.global_position
	var aqui := "sotao"
	if p.y < -.05: aqui = "porao" if p.x < 8.0 else "adega"
	elif p.y < 3.3: aqui = "hall_escadaria" if p.x < 7.0 else "biblioteca"
	var baixada := escada.rotation.z < -.1
	var chave := aqui + str(baixada)
	if chave == atual: return
	atual = chave
	var ve: Array = VISTA[aqui].duplicate()
	if baixada and aqui == "hall_escadaria": ve.append("sotao")
	for c in COMODO:
		for nome in COMODO[c]: malhas[nome].visible = c in ve or nome in ve
	malhas["vidros_cortinas"].visible = aqui != "adega"
