extends SceneTree
# Headless check of the GDExtension against the real spec data.
# Run: python v2/gdextension/run_tests.py

const EXTENSION := "res://bin/gatas_core.gdextension"
const FILES := ["characters.json", "dialogues.json", "enemies.json", "levels.json"]

var _failures := 0


func _init() -> void:
	if not ClassDB.class_exists("SpecDatabase"):
		GDExtensionManager.load_extension(EXTENSION)
	if not ClassDB.class_exists("SpecDatabase"):
		printerr("FAIL: SpecDatabase is not registered")
		quit(1)
		return

	var spec_dir := ProjectSettings.globalize_path("res://").path_join("../../specs/data").simplify_path()
	var db: RefCounted = ClassDB.instantiate("SpecDatabase")
	_check(db.load_from(spec_dir), "load real spec: %s" % [db.get_errors()])
	_check(db.get_errors().is_empty(), "no errors")
	_check(db.get_character_count() == 2, "2 characters, got %d" % db.get_character_count())
	_check(db.get_enemy_count() == 6, "6 enemies and bosses, got %d" % db.get_enemy_count())
	_check(db.get_level_count() == 5, "5 levels, got %d" % db.get_level_count())
	_check(db.get_dialogue_line_count() == 120, "120 lines, got %d" % db.get_dialogue_line_count())
	_check(db.get_characters().size() == 2 and db.get_enemies().size() == 5 and db.get_bosses().size() == 1, "typed arrays")
	_check(db.get_levels()[0].has("id") and db.get_dialogues().has("scenes"), "data exposed")
	_check(db.get_data_hash() == _expected_hash(spec_dir), "hash matches LF SHA-256")

	var packaged: RefCounted = ClassDB.instantiate("SpecDatabase")
	_check(packaged.load_from("res://data") and packaged.get_data_hash() == db.get_data_hash(), "export data matches specs/data")

	# Same content with CRLF and with LF must give the same hash.
	for eol in ["\n", "\r\n"]:
		var dir := _copy(spec_dir, eol)
		var other: RefCounted = ClassDB.instantiate("SpecDatabase")
		_check(other.load_from(dir) and other.get_data_hash() == db.get_data_hash(), "hash ignores EOL %s" % eol.c_escape())

	# Broken data must fail with the field path and leave nothing loaded.
	var broken := _copy(spec_dir, "\n")
	var file := FileAccess.open(broken.path_join("levels.json"), FileAccess.WRITE)
	file.store_string('{"schema_version": 1, "levels": [{"order": 1}]}')
	file.close()
	var bad: RefCounted = ClassDB.instantiate("SpecDatabase")
	_check(not bad.load_from(broken), "broken data rejected")
	_check("levels.json: levels[0].id" in "\n".join(bad.get_errors()), "error names the field: %s" % [bad.get_errors()])
	_check(bad.get_character_count() == 0 and bad.get_data_hash() == "", "nothing kept after failure")

	print("RESULT: %s (%d failures)" % ["OK" if _failures == 0 else "FAIL", _failures])
	print("data_hash: %s" % db.get_data_hash())
	quit(1 if _failures else 0)


func _check(condition: bool, label: String) -> void:
	print(("ok   " if condition else "FAIL ") + label)
	if not condition:
		_failures += 1


func _expected_hash(dir: String) -> String:
	var text := ""
	for name in FILES:
		text += FileAccess.get_file_as_string(dir.path_join(name)).replace("\r\n", "\n")
	return text.sha256_text()


func _copy(from: String, eol: String) -> String:
	var to := OS.get_user_data_dir().path_join("spec_copy")
	DirAccess.make_dir_recursive_absolute(to)
	for name in FILES:
		var file := FileAccess.open(to.path_join(name), FileAccess.WRITE)
		file.store_string(FileAccess.get_file_as_string(from.path_join(name)).replace("\r\n", "\n").replace("\n", eol))
		file.close()
	return to
