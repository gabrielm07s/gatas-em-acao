#pragma once

#include "spec_database.hpp"

#include <godot_cpp/classes/ref.hpp>

namespace gatas_core {

// SPEC_V2 7.2: the three medals of each level, level unlocking and the save file.
class ProgressManager : public godot::RefCounted {
	GDCLASS(ProgressManager, godot::RefCounted)

public:
	bool setup(const godot::Ref<SpecDatabase> &p_db);
	// run: completed, time_s (dialogue excluded), damage_taken (human cats only), golden_found.
	godot::Dictionary evaluate(const godot::String &p_level_id, const godot::Dictionary &p_run) const;
	// evaluate() and keep the best of every slot.
	godot::Dictionary record(const godot::String &p_level_id, const godot::Dictionary &p_run);
	godot::Array get_petiscos(const godot::String &p_level_id) const;
	int64_t get_petisco_count(const godot::String &p_level_id) const;
	bool is_unlocked(const godot::String &p_level_id) const;

	godot::String to_json() const;
	// Keeps the current progress if the text is not a valid save.
	bool from_json(const godot::String &p_json);
	bool save(const godot::String &p_path) const;
	bool load_save(const godot::String &p_path);

protected:
	static void _bind_methods();

private:
	godot::Array levels;
	godot::Dictionary progress; // level id -> {petiscos: [bool, bool, bool]}
};

} // namespace gatas_core
