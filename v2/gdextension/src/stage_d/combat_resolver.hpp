#pragma once

#include <godot_cpp/variant/string_name.hpp>

namespace gatas_core {

// Stage D contract (SPEC_V2 5): final damage = base * multiplier of the current defense state.
// The state transition happens even when the multiplier is 0.
struct HitResult {
	float damage = 0.0f;
	godot::StringName next_state;
};

class CombatResolver {
public:
	virtual ~CombatResolver() = default;
	virtual HitResult resolve(const godot::StringName &p_damage_type, float p_base_damage,
			const godot::StringName &p_defense_state) const = 0;
};

} // namespace gatas_core
