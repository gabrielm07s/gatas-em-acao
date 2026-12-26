#include "spec_database.hpp"

#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/hashing_context.hpp>
#include <godot_cpp/classes/json.hpp>
#include <godot_cpp/core/class_db.hpp>
#include <godot_cpp/variant/utility_functions.hpp>

using namespace godot;

namespace gatas_core {

namespace {

constexpr int SCHEMA_VERSION = 1;

PackedByteArray to_lf(const PackedByteArray &p_bytes) {
	PackedByteArray out;
	out.resize(p_bytes.size());
	const uint8_t *src = p_bytes.ptr();
	uint8_t *dst = out.ptrw();
	int64_t n = 0;
	for (int64_t i = 0; i < p_bytes.size(); i++) {
		if (src[i] == '\r' && i + 1 < p_bytes.size() && src[i + 1] == '\n') {
			continue;
		}
		dst[n++] = src[i];
	}
	out.resize(n);
	return out;
}

TypedArray<Dictionary> entries(const Dictionary &p_root, const char *p_key) {
	TypedArray<Dictionary> out;
	const Array list = p_root.get(p_key, Array());
	for (int64_t i = 0; i < list.size(); i++) {
		out.push_back(Dictionary(list[i]).duplicate(true));
	}
	return out;
}

int64_t list_size(const Dictionary &p_root, const char *p_key) {
	return Array(p_root.get(p_key, Array())).size();
}

} // namespace

void SpecDatabase::clear() {
	characters = Dictionary();
	enemies = Dictionary();
	levels = Dictionary();
	dialogues = Dictionary();
	data_hash = String();
	line_count = 0;
}

bool SpecDatabase::load_from(const String &p_dir) {
	clear();
	errors.clear();

	// Alphabetical order is part of the hash contract.
	const char *names[] = { "characters.json", "dialogues.json", "enemies.json", "levels.json" };
	Dictionary *targets[] = { &characters, &dialogues, &enemies, &levels };

	Ref<HashingContext> hasher;
	hasher.instantiate();
	hasher->start(HashingContext::HASH_SHA256);

	for (int i = 0; i < 4; i++) {
		const String path = p_dir.path_join(names[i]);
		Ref<FileAccess> file = FileAccess::open(path, FileAccess::READ);
		if (file.is_null()) {
			errors.push_back(vformat("%s: cannot open %s", names[i], path));
			continue;
		}
		const PackedByteArray bytes = to_lf(file->get_buffer(file->get_length()));
		if (bytes.is_empty()) {
			errors.push_back(vformat("%s: empty file", names[i]));
			continue;
		}
		hasher->update(bytes);

		Ref<JSON> json;
		json.instantiate();
		if (json->parse(bytes.get_string_from_utf8()) != OK) {
			errors.push_back(vformat("%s: line %d: %s", names[i], json->get_error_line(), json->get_error_message()));
			continue;
		}
		if (json->get_data().get_type() != Variant::DICTIONARY) {
			errors.push_back(vformat("%s: root must be an object", names[i]));
			continue;
		}
		*targets[i] = json->get_data();
		const Variant version = targets[i]->get("schema_version", Variant());
		if (version.get_type() != Variant::FLOAT || double(version) != SCHEMA_VERSION) {
			errors.push_back(vformat("%s: schema_version must be %d", names[i], SCHEMA_VERSION));
		}
	}

	if (errors.is_empty()) {
		check_entries(characters, "characters.json", "characters");
		check_entries(enemies, "enemies.json", "enemies");
		check_entries(enemies, "enemies.json", "bosses");
		check_entries(levels, "levels.json", "levels");
		line_count = count_lines();
	}

	if (!errors.is_empty()) {
		clear();
		return false;
	}
	data_hash = hasher->finish().hex_encode();
	return true;
}

void SpecDatabase::check_entries(const Dictionary &p_root, const char *p_file, const char *p_key) {
	const String where = vformat("%s: %s", p_file, p_key);
	const Variant list = p_root.get(p_key, Variant());
	if (list.get_type() != Variant::ARRAY || Array(list).is_empty()) {
		errors.push_back(vformat("%s must be a non-empty array", where));
		return;
	}
	const Array array = list;
	for (int64_t i = 0; i < array.size(); i++) {
		const String item = vformat("%s[%d]", where, i);
		if (array[i].get_type() != Variant::DICTIONARY) {
			errors.push_back(vformat("%s must be an object", item));
			continue;
		}
		const Variant id = Dictionary(array[i]).get("id", Variant());
		if (id.get_type() != Variant::STRING || String(id).is_empty()) {
			errors.push_back(vformat("%s.id must be a non-empty string", item));
		}
	}
}

// Lines live in scenes.*.lines, barks.*.variants (possibly nested) and cutscenes.*.steps of type "dialogue".
int64_t SpecDatabase::count_lines() {
	int64_t total = 0;
	const auto check_line = [this, &total](const Variant &p_line, const String &p_where) {
		if (p_line.get_type() != Variant::DICTIONARY || Dictionary(p_line).get("text", Variant()).get_type() != Variant::STRING) {
			errors.push_back(vformat("%s must be a line with text", p_where));
			return;
		}
		total++;
	};
	const char *sections[] = { "scenes", "barks", "cutscenes" };
	const char *fields[] = { "lines", "variants", "steps" };

	for (int s = 0; s < 3; s++) {
		const String where = vformat("dialogues.json: %s", sections[s]);
		const Variant section = dialogues.get(sections[s], Variant());
		if (section.get_type() != Variant::DICTIONARY) {
			errors.push_back(vformat("%s must be an object", where));
			continue;
		}
		const Dictionary blocks = section;
		const Array ids = blocks.keys();
		for (int64_t b = 0; b < ids.size(); b++) {
			const String at = vformat("%s.%s.%s", where, ids[b], fields[s]);
			const Variant block = blocks[ids[b]];
			const Variant list = block.get_type() == Variant::DICTIONARY ? Dictionary(block).get(fields[s], Variant()) : Variant();
			if (list.get_type() != Variant::ARRAY) {
				errors.push_back(vformat("%s must be an array", at));
				continue;
			}
			const Array array = list;
			for (int64_t i = 0; i < array.size(); i++) {
				const String item = vformat("%s[%d]", at, i);
				if (s == 1 && array[i].get_type() == Variant::ARRAY) {
					const Array exchange = array[i];
					for (int64_t j = 0; j < exchange.size(); j++) {
						check_line(exchange[j], vformat("%s[%d]", item, j));
					}
				} else if (s != 2 || (array[i].get_type() == Variant::DICTIONARY && Dictionary(array[i]).get("type", "") == Variant("dialogue"))) {
					check_line(array[i], item);
				}
			}
		}
	}
	return total;
}

TypedArray<Dictionary> SpecDatabase::get_characters() const { return entries(characters, "characters"); }
TypedArray<Dictionary> SpecDatabase::get_enemies() const { return entries(enemies, "enemies"); }
TypedArray<Dictionary> SpecDatabase::get_bosses() const { return entries(enemies, "bosses"); }
TypedArray<Dictionary> SpecDatabase::get_levels() const { return entries(levels, "levels"); }

int64_t SpecDatabase::get_character_count() const { return list_size(characters, "characters"); }
int64_t SpecDatabase::get_enemy_count() const { return list_size(enemies, "enemies") + list_size(enemies, "bosses"); }
int64_t SpecDatabase::get_level_count() const { return list_size(levels, "levels"); }

void SpecDatabase::_bind_methods() {
	ClassDB::bind_method(D_METHOD("load_from", "dir"), &SpecDatabase::load_from);
	ClassDB::bind_method(D_METHOD("get_errors"), &SpecDatabase::get_errors);
	ClassDB::bind_method(D_METHOD("get_data_hash"), &SpecDatabase::get_data_hash);
	ClassDB::bind_method(D_METHOD("get_characters"), &SpecDatabase::get_characters);
	ClassDB::bind_method(D_METHOD("get_enemies"), &SpecDatabase::get_enemies);
	ClassDB::bind_method(D_METHOD("get_bosses"), &SpecDatabase::get_bosses);
	ClassDB::bind_method(D_METHOD("get_levels"), &SpecDatabase::get_levels);
	ClassDB::bind_method(D_METHOD("get_character_data"), &SpecDatabase::get_character_data);
	ClassDB::bind_method(D_METHOD("get_enemy_data"), &SpecDatabase::get_enemy_data);
	ClassDB::bind_method(D_METHOD("get_level_data"), &SpecDatabase::get_level_data);
	ClassDB::bind_method(D_METHOD("get_dialogues"), &SpecDatabase::get_dialogues);
	ClassDB::bind_method(D_METHOD("get_character_count"), &SpecDatabase::get_character_count);
	ClassDB::bind_method(D_METHOD("get_enemy_count"), &SpecDatabase::get_enemy_count);
	ClassDB::bind_method(D_METHOD("get_level_count"), &SpecDatabase::get_level_count);
	ClassDB::bind_method(D_METHOD("get_dialogue_line_count"), &SpecDatabase::get_dialogue_line_count);
}

} // namespace gatas_core
