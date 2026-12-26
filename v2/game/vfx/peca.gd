extends MeshInstance3D
# Uma peça animada de um efeito: cresce de "de" até "ate" (escala = raio em metros) e manda o progresso ao shader.

@export var atraso := 0.0
@export var vida := 0.5  ## s de um ciclo
@export var periodo := 0.0  ## > 0 repete o ciclo
@export var de := 0.1
@export var ate := 1.0
@export var segue_raio := true  ## acompanha configura({"raio": ...})
@export var ligada := true


func quadro(t: float, opacidade: float) -> void:
	var k := t - atraso
	if periodo > 0.0 and k >= 0.0:
		k = fmod(k, periodo)
	k /= vida
	visible = ligada and k >= 0.0 and k <= 1.0
	if not visible:
		return
	scale = Vector3.ONE * lerpf(de, ate, 1.0 - pow(1.0 - k, 3.0))
	var m := material_override as ShaderMaterial
	m.set_shader_parameter(&"progresso", k)
	m.set_shader_parameter(&"opacidade", opacidade)
