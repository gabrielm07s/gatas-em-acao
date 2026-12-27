#include "progress_manager.hpp"
#include "spec_lookup.hpp"

#include <godot_cpp/classes/dir_access.hpp>
#include <godot_cpp/classes/file_access.hpp>
#include <godot_cpp/classes/json.hpp>
#include <godot_cpp/core/class_db.hpp>

using namespace godot;

namespace gatas_core {

namespace {

constexpr int SAVE_VERSION = 1;
constexpr int SLOTS = 3;
const char *DEFAULT_PATH = "user://save_v2.json";

// A missing number in the run earns nothing.
bool within(const Dictionary &p_run, const char *p_key, double p_limit) {
	const double value = number(p_run, p_key, -1.0);
	return value >= 0.0 && value <= p_limit;
}

bool goal_met(const Dictionary &p_goal, const Dictionary &p_run) {
	const String type = p_goal.get("type", "");
	if (type == "conclusao") {
		return true;
	}
	if (type == "tempo_alvo") {
		return within(p_run, "time_s", number(p_goal, "max_seconds"));
	}
	if (type == "dano_maximo") {
		return within(p_run, "damage_taken", number(p_goal, "max_damage_taken"));
	}
	if (type == "petisco_dourado") {
		return bool(p_run.get("golden_found", false));
	}
	const Array any_of = p_goal.get("any_of", Array());
	for (int64_t i = 0; i < any_of.size(); i++) {
		if (goal_met(any_of[i], p_run)) {
			return true;
		}
	}
	return false;
}

int64_t count_true(const Array &p_slots) { return p_slots.count(true); }

} // namespace

bool ProgressManager::setup(const Ref<SpecDatabase> &p_db) {
	ERR_FAIL_COND_V(p_db.is_null() || p_db->get_level_count() == 0, false);
	levels = p_db->get_level_data().get("levels", Array());
	progress = Dictionary();
	return true;
}

Dictionary ProgressManager::evaluate(const String &p_level_id, const Dictionary &p_run) const {
	const Dictionary level = find_by_id(levels, p_level_id);
	Array earned;
	earned.resize(SLOTS);
	earned.fill(false);
	if (!level.is_empty() && bool(p_run.get("completed", false))) {
		const Array goals = level.get("petiscos", Array());
		for (int64_t i = 0; i < goals.size(); i++) {
			const Dictionary goal = goals[i];
			const int64_t slot = int64_t(number(goal, "slot")) - 1;
			if (slot >= 0 && slot < SLOTS) {
				earned[slot] = goal_met(goal, p_run);
			}
		}
	}
	Dictionary out;
	out["valido"] = !level.is_empty();
	out["petiscos"] = earned;
	out["total"] = count_true(earned);
	return out;
}

Dictionary ProgressManager::record(const String &p_level_id, const Dictionary &p_run) {
	const Dictionary result = evaluate(p_level_id, p_run);
	if (bool(result["valido"])) {
		const Array earned = result["petiscos"];
		Array best = get_petiscos(p_level_id);
		for (int i = 0; i < SLOTS; i++) {
			best[i] = bool(best[i]) || bool(earned[i]);
		}
		Dictionary entry;
		entry["petiscos"] = best;
		progress[p_level_id] = entry;
	}
	return result;
}

Array ProgressManager::get_petiscos(const String &p_level_id) const {
	if (progress.has(p_level_id)) {
		return Array(Dictionary(progress[p_level_id])["petiscos"]).duplicate();
	}
	Array none;
	none.resize(SLOTS);
	none.fill(false);
	return none;
}

int64_t ProgressManager::get_petisco_count(const String &p_level_id) const {
	return count_true(get_petiscos(p_level_id));
}

bool ProgressManager::is_unlocked(const String &p_level_id) const {
	const Dictionary level = find_by_id(levels, p_level_id);
	if (level.is_empty()) {
		return false;
	}
	const Variant after = level.get("unlock_after", Variant());
	return after.get_type() != Variant::STRING || bool(get_petiscos(after)[0]);
}

String ProgressManager::to_json() const {
	Dictionary root;
	root["version"] = SAVE_VERSION;
	root["levels"] = progress;
	return JSON::stringify(root, "\t");
}

bool ProgressManager::from_json(const String &p_json) {
	Ref<JSON> json;
	json.instantiate();
	if (json->parse(p_json) != OK || json->get_data().get_type() != Variant::DICTIONARY) {
		return false;
	}
	const Dictionary root = json->get_data();
	const Variant saved = root.get("levels", Variant());
	if (number(root, "version") != SAVE_VERSION || saved.get_type() != Variant::DICTIONARY) {
		return false;
	}
	// Ids unknown to this build are kept, so an older game does not erase newer levels.
	const Dictionary entries = saved;
	const Array ids = entries.keys();
	for (int64_t i = 0; i < ids.size(); i++) {
		const Variant entry = entries[ids[i]];
		if (entry.get_type() != Variant::DICTIONARY) {
			return false;
		}
		const Variant slots = Dictionary(entry).get("petiscos", Variant());
		if (slots.get_type() != Variant::ARRAY || Array(slots).size() != SLOTS) {
			return false;
		}
		for (int s = 0; s < SLOTS; s++) {
			if (Array(slots)[s].get_type() != Variant::BOOL) {
				return false;
			}
		}
	}
	progress = entries;
	return true;
}

// Write to a temporary file and swap, so a killed app never leaves half a save (SPEC_V2 2.3).
bool ProgressManager::save(const String &p_path) const {
	const String temp = p_path + String(".tmp");
	{
		Ref<FileAccess> file = FileAccess::open(temp, FileAccess::WRITE);
		ERR_FAIL_COND_V_MSG(file.is_null(), false, vformat("cannot write %s", temp));
		file->store_string(to_json());
		file->flush();
		ERR_FAIL_COND_V_MSG(file->get_error() != OK, false, vformat("write failed %s", temp));
	}
	return DirAccess::rename_absolute(temp, p_path) == OK;
}

bool ProgressManager::load_save(const String &p_path) {
	if (!FileAccess::file_exists(p_path)) {
		return false;
	}
	if (from_json(FileAccess::get_file_as_string(p_path))) {
		return true;
	}
	// The next save() overwrites the file: keep the unreadable one.
	DirAccess::copy_absolute(p_path, p_path + String(".bak"));
	return false;
}

void ProgressManager::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "db"), &ProgressManager::setup);
	ClassDB::bind_method(D_METHOD("evaluate", "level_id", "run"), &ProgressManager::evaluate);
	ClassDB::bind_method(D_METHOD("record", "level_id", "run"), &ProgressManager::record);
	ClassDB::bind_method(D_METHOD("get_petiscos", "level_id"), &ProgressManager::get_petiscos);
	ClassDB::bind_method(D_METHOD("get_petisco_count", "level_id"), &ProgressManager::get_petisco_count);
	ClassDB::bind_method(D_METHOD("is_unlocked", "level_id"), &ProgressManager::is_unlocked);
	ClassDB::bind_method(D_METHOD("to_json"), &ProgressManager::to_json);
	ClassDB::bind_method(D_METHOD("from_json", "json"), &ProgressManager::from_json);
	ClassDB::bind_method(D_METHOD("save", "path"), &ProgressManager::save, DEFVAL(DEFAULT_PATH));
	ClassDB::bind_method(D_METHOD("load_save", "path"), &ProgressManager::load_save, DEFVAL(DEFAULT_PATH));
}

} // namespace gatas_core
