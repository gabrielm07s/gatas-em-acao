#pragma once

#include "spec_database.hpp"

#include <godot_cpp/classes/ref.hpp>
#include <godot_cpp/templates/local_vector.hpp>

namespace gatas_core {

// SPEC_V2 6: intro, stages, attack rotation, openings and defeat. No scene: content listens to boss_event.
// Damage comes in as CombatResolver results computed against get_target().
class BossStateMachine : public godot::RefCounted {
	GDCLASS(BossStateMachine, godot::RefCounted)

public:
	bool setup(const godot::Ref<SpecDatabase> &p_db, const godot::String &p_boss_id);
	void start();
	void finish_intro(); // the cutscene ended or was skipped
	void step(double p_delta);
	bool apply_result(const godot::Dictionary &p_result);

	godot::Dictionary get_target() const;
	godot::String get_phase() const; // idle, intro, combat, transition, defeated
	int64_t get_stage() const { return stage_index + 1; }
	godot::String get_state() const { return state; }
	double get_hp() const { return hp; }
	double get_total_hp() const; // this stage plus the untouched ones, for the segmented bar

protected:
	static void _bind_methods();

private:
	enum Phase { IDLE, INTRO, COMBAT, TRANSITION, DEFEATED };

	godot::Dictionary boss;
	godot::Array stages;
	Phase phase = IDLE;
	int64_t stage_index = 0;
	godot::String state;
	double hp = 0.0;
	godot::Dictionary hits;

	double state_left = 0.0; // open window, 0 when the state has no timer
	double attack_left = 0.0; // telegraph or cooldown
	double transition_left = 0.0;
	bool telegraphing = false;
	int64_t attack_index = 0;
	godot::LocalVector<double> summon_left;

	godot::Dictionary stage_data() const { return stages[stage_index]; }
	bool is_open() const;
	void enter_stage(int64_t p_index);
	void enter_state(const godot::String &p_state, double p_duration, godot::Dictionary p_change);
	void begin_attack();
	void advance_attack();
	void emit(const char *p_type, godot::Dictionary p_data = godot::Dictionary());
};

} // namespace gatas_core
