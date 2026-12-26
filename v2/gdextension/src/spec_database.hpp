#pragma once

#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_string_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>

namespace gatas_core {

// Core layer: knows the shape of the four spec files, never the ids inside them.
class SpecDatabase : public godot::RefCounted {
	GDCLASS(SpecDatabase, godot::RefCounted)

public:
	// All or nothing: on any error nothing stays loaded and get_errors() names the field.
	bool load_from(const godot::String &p_dir);
	godot::PackedStringArray get_errors() const { return errors; }
	// SHA-256 of the four files in alphabetical order, CRLF normalized to LF (MULTIPLAYER_SYNC 3.1).
	godot::String get_data_hash() const { return data_hash; }

	godot::TypedArray<godot::Dictionary> get_characters() const;
	godot::TypedArray<godot::Dictionary> get_enemies() const;
	godot::TypedArray<godot::Dictionary> get_bosses() const;
	godot::TypedArray<godot::Dictionary> get_levels() const;
	godot::Dictionary get_character_data() const { return characters.duplicate(true); }
	godot::Dictionary get_enemy_data() const { return enemies.duplicate(true); }
	godot::Dictionary get_level_data() const { return levels.duplicate(true); }
	godot::Dictionary get_dialogues() const { return dialogues.duplicate(true); }

	int64_t get_character_count() const;
	int64_t get_enemy_count() const; // archetypes plus bosses
	int64_t get_level_count() const;
	int64_t get_dialogue_line_count() const { return line_count; }

protected:
	static void _bind_methods();

private:
	godot::Dictionary characters;
	godot::Dictionary enemies;
	godot::Dictionary levels;
	godot::Dictionary dialogues;
	godot::PackedStringArray errors;
	godot::String data_hash;
	int64_t line_count = 0;

	void clear();
	void check_entries(const godot::Dictionary &p_root, const char *p_file, const char *p_key);
	int64_t count_lines();
};

} // namespace gatas_core
