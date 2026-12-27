#pragma once

#include "spec_database.hpp"

#include <godot_cpp/classes/ref.hpp>

namespace gatas_core {

// SPEC_V2 5: damage = base * multiplier of the current defense state; transitions fire even on zero.
// Stateless after setup(): the caller owns the target dictionary and applies the result to it.
class CombatResolver : public godot::RefCounted {
	GDCLASS(CombatResolver, godot::RefCounted)

public:
	bool setup(const godot::Ref<SpecDatabase> &p_db);
	// {enemy_id, stage, state, hp, hits} at full health. Empty if the id or stage is unknown.
	godot::Dictionary make_target(const godot::String &p_enemy_id, int64_t p_stage) const;
	// hit: golpe (alias or ability id) | event, attacker, combo, distance_m, prop_type, impact_damage, zoomies.
	godot::Dictionary resolve(const godot::Dictionary &p_hit, const godot::Dictionary &p_target) const;

protected:
	static void _bind_methods();

private:
	godot::Dictionary abilities;
	godot::Array characters;
	godot::Array enemies;
	godot::Array bosses;
	godot::Dictionary prop_types;

	godot::Dictionary find_ability(const godot::String &p_golpe, const godot::String &p_attacker, godot::String &r_type) const;
	double base_damage(const godot::Dictionary &p_hit, const godot::Dictionary &p_ability, const godot::String &p_type,
			godot::String &r_error) const;
};

} // namespace gatas_core
