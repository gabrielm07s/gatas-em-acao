#pragma once

#include <godot_cpp/variant/array.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/string.hpp>

namespace gatas_core {

inline godot::Dictionary find_by_id(const godot::Array &p_list, const godot::String &p_id) {
	for (int64_t i = 0; i < p_list.size(); i++) {
		const godot::Dictionary item = p_list[i];
		if (godot::String(item.get("id", "")) == p_id) {
			return item;
		}
	}
	return godot::Dictionary();
}

// JSON null, missing and non-numbers all read as the fallback.
inline double number(const godot::Dictionary &p_from, const char *p_key, double p_fallback = 0.0) {
	const godot::Variant value = p_from.get(p_key, godot::Variant());
	if (value.get_type() != godot::Variant::FLOAT && value.get_type() != godot::Variant::INT) {
		return p_fallback;
	}
	return double(value);
}

} // namespace gatas_core
