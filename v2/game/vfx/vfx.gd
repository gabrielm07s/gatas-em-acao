extends Node3D
# Motor comum dos efeitos: relógio, partículas com atraso (meta "atraso"), peças de shader, stop e auto-limpeza.
# Uso: instanciar, posicionar, configura({...}) se precisar, play(). "terminado" avisa o fim.

signal terminado

@export var duracao := 1.0  ## s. Em loop, é o tempo que o jogo costuma deixar ligado.
@export var em_loop := false
@export var auto_play := true
@export var auto_limpa := true  ## false para reusar a mesma instância (pool)
@export var saida := 0.2  ## s de esvaecimento no fim ou depois do stop()
@export var raio_base := 0.0  ## raio ou alcance com que a cena está montada, 0 = não aceita "raio"

var tocando := false
var _t := 0.0
var _t_stop := -1.0
var _soltas := {}


func _ready() -> void:
	# animado em _process: com a interpolação de física do projeto, a escala sairia de 1 m a cada peça que acende
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	visible = false
	if auto_play:
		play()


func play() -> void:
	tocando = true
	visible = true
	_t = 0.0
	_t_stop = -1.0
	_soltas.clear()
	for p: CPUParticles3D in _particulas():
		p.emitting = false
	_avanca()


func stop() -> void:
	if not tocando or _t_stop >= 0.0:
		return
	_t_stop = _t
	for p: CPUParticles3D in _particulas():
		p.emitting = false


## Opções aceitas: raio (m), arco_deg, direcao (Vector3, no espaço do pai), espelhado, dourado.
func configura(opcoes: Dictionary) -> void:
	if opcoes.has("raio") and raio_base > 0.0:
		var k: float = opcoes.raio / raio_base
		raio_base = opcoes.raio
		for m: MeshInstance3D in _pecas():
			if m.segue_raio:
				m.de *= k
				m.ate *= k
		for p: CPUParticles3D in _particulas():
			if p.has_meta(&"segue_raio"):
				p.emission_ring_radius *= k
				p.initial_velocity_min *= k
				p.initial_velocity_max *= k
	if opcoes.has("arco_deg"):
		for m: MeshInstance3D in _pecas():
			(m.material_override as ShaderMaterial).set_shader_parameter(&"arco_deg", opcoes.arco_deg)
		for p: CPUParticles3D in _particulas():
			if p.has_meta(&"segue_raio"):
				p.spread = minf(opcoes.arco_deg * 0.5, 180.0)
	if opcoes.has("espelhado"):
		for m: MeshInstance3D in _pecas():
			(m.material_override as ShaderMaterial).set_shader_parameter(&"espelho", opcoes.espelhado)
	if opcoes.has("dourado"):
		for no: Node in get_children():
			if no.name.begins_with("extra"):
				if no is MeshInstance3D:
					no.ligada = opcoes.dourado
				else:
					no.set_meta(&"desligada", not opcoes.dourado)
	if opcoes.has("direcao"):
		var d: Vector3 = opcoes.direcao
		if Vector2(d.x, d.z).length() > 0.001:
			rotation = Vector3(0.0, atan2(d.x, d.z), 0.0)


func _process(delta: float) -> void:
	if not tocando:
		return
	_t += delta
	if not em_loop and _t >= duracao - saida:
		stop()
	_avanca()
	if _t_stop >= 0.0 and _t - _t_stop >= saida:
		tocando = false
		visible = false
		terminado.emit()
		if auto_limpa:
			queue_free()


func _avanca() -> void:
	var opacidade := 1.0
	if _t_stop >= 0.0:
		opacidade = clampf(1.0 - (_t - _t_stop) / maxf(saida, 0.001), 0.0, 1.0)
	else:
		for p: CPUParticles3D in _particulas():
			if not _soltas.has(p) and _t >= p.get_meta(&"atraso", 0.0) and not p.get_meta(&"desligada", false):
				_soltas[p] = true
				p.restart()
	for m: MeshInstance3D in _pecas():
		m.quadro(_t, opacidade)


func _particulas() -> Array[Node]:
	return find_children("*", "CPUParticles3D", false)


func _pecas() -> Array[Node]:
	return find_children("*", "MeshInstance3D", false)
