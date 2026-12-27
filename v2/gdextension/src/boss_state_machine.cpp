#include "boss_state_machine.hpp"
#include "spec_lookup.hpp"

#include <godot_cpp/core/class_db.hpp>

using namespace godot;

namespace gatas_core {

namespace {
// A zero timer in the data would never let step() consume its delta.
constexpr double MIN_TIMER_S = 0.01;
constexpr double EPSILON_S = 1e-9;
} // namespace

bool BossStateMachine::setup(const Ref<SpecDatabase> &p_db, const String &p_boss_id) {
	ERR_FAIL_COND_V(p_db.is_null(), false);
	const Dictionary found = find_by_id(p_db->get_enemy_data().get("bosses", Array()), p_boss_id);
	if (Array(found.get("stages", Array())).is_empty()) {
		return false;
	}
	boss = found;
	stages = found["stages"];
	phase = IDLE;
	stage_index = 0;
	state = String();
	hp = 0.0;
	return true;
}

void BossStateMachine::start() {
	ERR_FAIL_COND(stages.is_empty());
	const Dictionary first = stages[0];
	phase = INTRO;
	stage_index = 0;
	state = first.get("initial_defense_state", "");
	hp = number(first, "hp");
	hits = Dictionary();

	Dictionary data;
	data["cutscene"] = boss.get("intro_cutscene", "");
	data["name"] = boss.get("name", "");
	data["title"] = boss.get("title", "");
	data["hp_total"] = boss.get("hp_total", 0);
	emit("intro_started", data);
}

void BossStateMachine::finish_intro() {
	if (phase == INTRO) {
		enter_stage(0);
	}
}

void BossStateMachine::enter_stage(int64_t p_index) {
	stage_index = p_index;
	const Dictionary stage = stage_data();
	phase = COMBAT;
	state = stage.get("initial_defense_state", "");
	hp = number(stage, "hp");
	hits = Dictionary();
	state_left = 0.0;
	attack_index = 0;

	summon_left.clear();
	const Array summons = stage.get("summons", Array());
	for (int64_t i = 0; i < summons.size(); i++) {
		summon_left.push_back(MAX(number(summons[i], "every_s"), MIN_TIMER_S));
	}

	Dictionary data;
	data["name"] = stage.get("name", "");
	data["dialogue"] = stage.get("start_dialogue", Variant());
	data["speed_mps"] = stage.get("speed_mps", 0);
	data["hp"] = hp;
	data["state"] = state;
	emit("stage_started", data);
	begin_attack();
}

bool BossStateMachine::is_open() const {
	return state != String(stage_data().get("initial_defense_state", ""));
}

void BossStateMachine::begin_attack() {
	const Array attacks = stage_data().get("attacks", Array());
	// A listener may have changed phase or opened the armor while handling the previous event.
	if (phase != COMBAT || attacks.is_empty() || is_open()) {
		return;
	}
	const Dictionary attack = attacks[attack_index % attacks.size()];
	telegraphing = true;
	attack_left = MAX(number(attack, "telegraph_s"), MIN_TIMER_S);
	Dictionary data;
	data["attack_id"] = attack.get("id", "");
	data["telegraph_s"] = attack_left;
	data["clips"] = attack.get("clips", Array());
	emit("attack_telegraph", data);
}

void BossStateMachine::advance_attack() {
	const Array attacks = stage_data().get("attacks", Array());
	const Dictionary attack = attacks[attack_index % attacks.size()];
	if (telegraphing) {
		telegraphing = false;
		attack_left = MAX(number(attack, "cooldown_s"), MIN_TIMER_S);
		Dictionary data;
		data["attack_id"] = attack.get("id", "");
		data["damage"] = attack.get("damage", 0);
		emit("attack_hit", data);
	} else {
		attack_index++;
		begin_attack();
	}
}

void BossStateMachine::enter_state(const String &p_state, double p_duration, Dictionary p_change) {
	const bool was_open = is_open();
	p_change["from"] = state;
	p_change["to"] = p_state;
	state = p_state;
	hits = Dictionary();
	state_left = p_duration;
	const bool open = is_open();
	if (open) {
		telegraphing = false;
		attack_left = 0.0; // the pending attack is cancelled
	}
	emit("state_changed", p_change);
	if (open) {
		Dictionary data;
		data["duration_s"] = p_duration;
		emit("window_opened", data);
	} else if (was_open) {
		emit("window_closed");
		attack_index++;
		begin_attack();
	}
}

void BossStateMachine::step(double p_delta) {
	if (!Math::is_finite(p_delta)) {
		return;
	}
	// Consume the delta one timer at a time, so the event order does not depend on the frame rate.
	while (p_delta > 0.0) {
		if (phase == TRANSITION) {
			const double used = MIN(p_delta, transition_left);
			p_delta -= used;
			transition_left -= used;
			if (transition_left <= EPSILON_S) {
				enter_stage(stage_index + 1);
			}
			continue;
		}
		if (phase != COMBAT) {
			return;
		}

		double used = p_delta;
		if (state_left > 0.0) {
			used = MIN(used, state_left);
		}
		if (attack_left > 0.0) {
			used = MIN(used, attack_left);
		}
		for (const double left : summon_left) {
			used = MIN(used, left);
		}
		p_delta -= used;

		const bool window_due = state_left > 0.0 && state_left - used <= EPSILON_S;
		const bool attack_due = attack_left > 0.0 && attack_left - used <= EPSILON_S;
		state_left = MAX(state_left - used, 0.0);
		attack_left = MAX(attack_left - used, 0.0);

		const Array summons = stage_data().get("summons", Array());
		LocalVector<int64_t> due;
		for (uint32_t i = 0; i < summon_left.size(); i++) {
			summon_left[i] -= used;
			if (summon_left[i] <= EPSILON_S) {
				summon_left[i] = MAX(number(summons[i], "every_s"), MIN_TIMER_S);
				due.push_back(i);
			}
		}
		for (const int64_t i : due) {
			emit("summon", Dictionary(summons[i]).duplicate());
		}

		if (window_due && phase == COMBAT) {
			const Dictionary current = Dictionary(stage_data()["defense_states"])[state];
			state_left = 0.0;
			enter_state(current.get("next", stage_data().get("initial_defense_state", "")), 0.0, Dictionary());
		} else if (attack_due && phase == COMBAT && !is_open()) {
			attack_left = 0.0;
			advance_attack();
		}
	}
}

bool BossStateMachine::apply_result(const Dictionary &p_result) {
	// Only a valid result computed against the current stage and state counts.
	if (phase != COMBAT || !bool(p_result.get("valido", false)) ||
			String(p_result.get("enemy_id", "")) != String(boss.get("id", "")) ||
			int64_t(number(p_result, "stage")) != get_stage() ||
			String(p_result.get("estado_anterior", "")) != state) {
		return false;
	}
	const double damage = MIN(number(p_result, "dano_aplicado"), hp);
	const String next = p_result.get("estado_novo", state);
	hp -= damage;
	hits = Dictionary(p_result.get("hits", Dictionary())).duplicate();

	if (bool(p_result.get("bloqueado", false))) {
		Dictionary data;
		data["evento_som"] = p_result.get("evento_som", "");
		data["evento_vfx"] = p_result.get("evento_vfx", "");
		emit("blocked", data);
	} else if (damage > 0.0) {
		Dictionary data;
		data["damage"] = damage;
		data["hp"] = hp;
		data["hp_total"] = get_total_hp();
		emit("damaged", data);
	}

	if (hp <= 0.0) {
		state_left = 0.0;
		attack_left = 0.0;
		telegraphing = false;
		if (stage_index + 1 >= stages.size()) {
			phase = DEFEATED;
			Dictionary data;
			data["dialogue"] = boss.get("defeat_dialogue", "");
			emit("defeated", data);
		} else {
			phase = TRANSITION;
			const Dictionary between = boss.get("between_stages", Dictionary());
			transition_left = MAX(number(between, "invulnerable_s"), MIN_TIMER_S);
			Dictionary data = between.duplicate();
			data["heals_cats_hp"] = between.get("heals_cats_hp", 0);
			emit("stage_broken", data);
		}
	} else if (next != state) {
		Dictionary change;
		change["carapaca_quebrou"] = p_result.get("carapaca_quebrou", false);
		change["derrubado_do_ar"] = p_result.get("derrubado_do_ar", false);
		enter_state(next, number(p_result, "duracao_estado_s"), change);
	}
	return true;
}

Dictionary BossStateMachine::get_target() const {
	Dictionary target;
	target["enemy_id"] = boss.get("id", "");
	target["stage"] = get_stage();
	target["state"] = state;
	target["hp"] = hp;
	target["hits"] = hits.duplicate();
	return target;
}

String BossStateMachine::get_phase() const {
	const char *names[] = { "idle", "intro", "combat", "transition", "defeated" };
	return names[phase];
}

double BossStateMachine::get_total_hp() const {
	double total = hp;
	for (int64_t i = stage_index + 1; i < stages.size(); i++) {
		total += number(stages[i], "hp");
	}
	return total;
}

void BossStateMachine::emit(const char *p_type, Dictionary p_data) {
	p_data["type"] = p_type;
	p_data["boss_id"] = boss.get("id", "");
	p_data["stage"] = get_stage();
	emit_signal("boss_event", p_data);
}

void BossStateMachine::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "db", "boss_id"), &BossStateMachine::setup);
	ClassDB::bind_method(D_METHOD("start"), &BossStateMachine::start);
	ClassDB::bind_method(D_METHOD("finish_intro"), &BossStateMachine::finish_intro);
	ClassDB::bind_method(D_METHOD("step", "delta"), &BossStateMachine::step);
	ClassDB::bind_method(D_METHOD("apply_result", "result"), &BossStateMachine::apply_result);
	ClassDB::bind_method(D_METHOD("get_target"), &BossStateMachine::get_target);
	ClassDB::bind_method(D_METHOD("get_phase"), &BossStateMachine::get_phase);
	ClassDB::bind_method(D_METHOD("get_stage"), &BossStateMachine::get_stage);
	ClassDB::bind_method(D_METHOD("get_state"), &BossStateMachine::get_state);
	ClassDB::bind_method(D_METHOD("get_hp"), &BossStateMachine::get_hp);
	ClassDB::bind_method(D_METHOD("get_total_hp"), &BossStateMachine::get_total_hp);
	ADD_SIGNAL(MethodInfo("boss_event", PropertyInfo(Variant::DICTIONARY, "event")));
}

} // namespace gatas_core
