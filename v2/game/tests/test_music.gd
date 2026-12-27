extends SceneTree
# Teste da trilha e dos ambientes: manifest, pico, costura do loop, tamanho, determinismo e importação.
# A importação roda num projeto temporário, então não depende do cache nem toca no projeto real.
# Teste:  godot_console --headless --path v2/game -s tests/test_music.gd   (precisa de "python" no PATH)

const MANIFEST := "res://audio/music/music_manifest.json"
const GERADOR := "res://../assets_src/audio_music/generate_music.py"
const IDS := ["menu_mapa", "fase1_casa_araxa", "fase2_casa_da_vo", "fase3_apartamento_moderno",
	"fase4_casarao_antigo", "fase5_covil_da_rainha", "zoomies"]
const TETO_DBFS := -3.0
const COSTURA_MAX := 0.02
const TAMANHO_MAX := 6 * 1024 * 1024
const CHECK := """extends SceneTree

func _init():
	var erros := 0
	AudioServer.set_bus_layout(load("res://audio/default_bus_layout.tres"))
	var faixas = JSON.parse_string(FileAccess.get_file_as_string("res://audio/music/music_manifest.json")).tracks
	for id in faixas:
		var f = faixas[id]
		for par in [[f.music, f.bus], [f.ambience, f.ambience_bus]]:
			if par[0] == null:
				continue
			var s := load(par[0]) as AudioStreamWAV
			var quadros := 0 if s == null else roundi(s.get_length() * s.mix_rate)
			if s == null or s.loop_mode != AudioStreamWAV.LOOP_FORWARD or s.loop_begin != 0 or absi(s.loop_end - quadros) > 1:
				printerr(id, ": loop errado em ", par[0])
				erros += 1
			if AudioServer.get_bus_index(par[1]) < 0:
				printerr(id, ": bus desconhecido ", par[1])
				erros += 1
	print("CHECK %d" % erros)
	quit(1 if erros else 0)
"""

var _falhas := 0


func _initialize() -> void:
	var faixas: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST)).get("tracks", {})
	_ok(faixas.size() == IDS.size() and faixas.has_all(IDS), "manifest mapeia menu, 5 fases e zoomies")
	var arquivos := {}
	for id in faixas:
		var f: Dictionary = faixas[id]
		_ok(f.loop == true, "%s em loop" % id)
		for caminho in [f.music, f.ambience]:
			if caminho != null:
				arquivos[caminho] = true

	var total := 0
	for caminho in arquivos:
		total += _confere_wav(caminho)
	_ok(total < TAMANHO_MAX, "total %.2f MB < 6 MB" % (total / 1048576.0))

	_confere_determinismo(arquivos.keys() + [MANIFEST])
	_confere_importacao()

	print("test_music: %s" % ("OK" if _falhas == 0 else "%d FALHA(S)" % _falhas))
	quit(1 if _falhas else 0)


func _ok(condicao: bool, nome: String) -> void:
	if condicao:
		print("  ok  ", nome)
	else:
		_falhas += 1
		printerr("  FALHOU  ", nome)


func _confere_wav(caminho: String) -> int:
	var b := FileAccess.get_file_as_bytes(caminho)
	if b.size() < 44 or b.slice(36, 40).get_string_from_ascii() != "data":
		_ok(false, "%s existe e tem cabeçalho do gerador" % caminho)
		return 0
	var n := b.decode_u32(40) / 2
	var pico := 0
	for i in n:
		pico = maxi(pico, absi(b.decode_s16(44 + i * 2)))
	var dbfs := linear_to_db(pico / 32767.0)
	var inicio := b.decode_s16(44) / 32767.0
	var fim := b.decode_s16(44 + (n - 1) * 2) / 32767.0
	var nome := caminho.get_file()
	_ok(dbfs < TETO_DBFS, "%s pico %.2f dBFS" % [nome, dbfs])
	_ok(absf(inicio - fim) < COSTURA_MAX and absf(inicio) < COSTURA_MAX and absf(fim) < COSTURA_MAX,
		"%s costura %.4f (início %.4f, fim %.4f)" % [nome, absf(inicio - fim), inicio, fim])
	return b.size()


func _confere_determinismo(caminhos: Array) -> void:
	var tmp := OS.get_temp_dir().path_join("gatas_music_det")
	var saida: Array = []
	var codigo := OS.execute("python", [ProjectSettings.globalize_path(GERADOR), "--out", tmp], saida, true)
	_ok(codigo == 0, "gerador roda de novo (%s)" % ("" if codigo == 0 else str(saida)))
	for caminho in caminhos:
		var novo := FileAccess.get_file_as_bytes(tmp.path_join(caminho.trim_prefix("res://audio/")))
		var atual := FileAccess.get_file_as_bytes(caminho)
		# o manifest passa por conversão de fim de linha no git; compara o texto
		var igual: bool = atual.get_string_from_utf8().replace("\r", "") == novo.get_string_from_utf8() \
			if caminho.ends_with(".json") else atual == novo
		_ok(not novo.is_empty() and igual, "%s idêntico ao regerar" % caminho.get_file())


func _confere_importacao() -> void:
	var tmp := OS.get_temp_dir().path_join("gatas_music_import")
	_apaga(tmp)
	for pasta in ["music", "ambience"]:
		DirAccess.make_dir_recursive_absolute(tmp.path_join("audio").path_join(pasta))
		for nome in DirAccess.get_files_at("res://audio/" + pasta):
			if nome.get_extension() in ["wav", "json"]:
				var rel := "audio/%s/%s" % [pasta, nome]
				DirAccess.copy_absolute(ProjectSettings.globalize_path("res://" + rel), tmp.path_join(rel))
	DirAccess.copy_absolute(ProjectSettings.globalize_path("res://audio/default_bus_layout.tres"),
		tmp.path_join("audio/default_bus_layout.tres"))
	FileAccess.open(tmp.path_join("project.godot"), FileAccess.WRITE).store_string("config_version=5\n")
	FileAccess.open(tmp.path_join("check.gd"), FileAccess.WRITE).store_string(CHECK)
	for passo in [["--import"], ["--script", "res://check.gd"]]:
		var saida: Array = []
		var codigo := OS.execute(OS.get_executable_path(), ["--headless", "--path", tmp] + passo, saida, true)
		var log_texto := "".join(saida)
		var ruins: Array = Array(log_texto.split("\n")).filter(
			func(l: String) -> bool: return "ERROR" in l or "WARNING" in l)
		_ok(codigo == 0 and ruins.is_empty() and (passo[0] == "--import" or "CHECK 0" in log_texto),
			"godot %s sem erros nem avisos %s" % [passo[0], "\n".join(ruins)])


func _apaga(pasta: String) -> void:
	if not DirAccess.dir_exists_absolute(pasta):
		return
	var d := DirAccess.open(pasta)
	d.include_hidden = true
	for sub in d.get_directories():
		_apaga(pasta.path_join(sub))
	for nome in d.get_files():
		DirAccess.remove_absolute(pasta.path_join(nome))
	DirAccess.remove_absolute(pasta)
