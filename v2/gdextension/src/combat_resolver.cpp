#include "combat_resolver.hpp"
#include "spec_lookup.hpp"

#include <godot_cpp/core/class_db.hpp>

using namespace godot;

namespace gatas_core {

namespace {

// Game-wide hit names mapped to the damage types of characters.json.
struct Alias {
	const char *golpe;
	const char *type;
};
constexpr Alias ALIASES[] = {
	{ "ataque_basico", "scratch" },
	{ "barrigada", "slam" },
	{ "coelhinho", "grab_kick" },
	{ "bote_aereo", "pounce" },
	{ "miado_sonico", "sonic" },
	{ "dueto_sonico", "sonic" },
	{ "empurrao", "push" },
	{ "objeto_arremessado", "prop_impact" },
};

// Content ids of the audio and VFX manifests. An empty sound means "use the ability id or the prop sound".
struct Feedback {
	const char *type;
	const char *sound;
	const char *vfx;
};
constexpr Feedback FEEDBACK[] = {
	{ "scratch", "unhada_arranhao", "arranhao" },
	{ "slam", "barrigada_sismica", "barrigada" },
	{ "grab_kick", "coelhinho", "coelhinho" },
	{ "pounce", "bote_aereo", "" },
	{ "sonic", "", "miado_sonico" },
	{ "push", "empurrao_pesado", "" },
	{ "prop_impact", "", "" },
};
const char *BLOCK_EVENT = "bloqueio_carapaca";

// Naming conventions of the defense states in enemies.json.
bool is_airborne(const String &p_state) { return p_state.begins_with("voa"); }
bool is_cracked(const String &p_state) { return p_state.contains("quebrad") || p_state.contains("rachad"); }

// First transition triggered by (p_key == p_value); strong enough props only.
Dictionary find_transition(const Array &p_transitions, const char *p_key, const String &p_value, double p_base) {
	for (int64_t i = 0; i < p_transitions.size(); i++) {
		const Dictionary transition = p_transitions[i];
		if (String(transition.get(p_key, "")) == p_value && p_base >= number(transition, "min_prop_damage")) {
			return transition;
		}
	}
	return Dictionary();
}

Dictionary failure(const String &p_error) {
	Dictionary out;
	out["valido"] = false;
	out["erro"] = p_error;
	return out;
}

} // namespace

bool CombatResolver::setup(const Ref<SpecDatabase> &p_db) {
	ERR_FAIL_COND_V(p_db.is_null() || p_db->get_enemy_count() == 0, false);
	const Dictionary character_data = p_db->get_character_data();
	abilities = character_data.get("abilities", Dictionary());
	characters = character_data.get("characters", Array());
	const Dictionary enemy_data = p_db->get_enemy_data();
	enemies = enemy_data.get("enemies", Array());
	bosses = enemy_data.get("bosses", Array());
	prop_types = p_db->get_level_data().get("prop_types", Dictionary());
	return true;
}

Dictionary CombatResolver::make_target(const String &p_enemy_id, int64_t p_stage) const {
	Dictionary form = find_by_id(enemies, p_enemy_id);
	double hp = number(form, "hp");
	if (form.is_empty()) {
		const Array stages = find_by_id(bosses, p_enemy_id).get("stages", Array());
		if (p_stage < 1 || p_stage > stages.size()) {
			return Dictionary();
		}
		form = stages[p_stage - 1];
		hp = number(form, "hp");
	}
	Dictionary target;
	target["enemy_id"] = p_enemy_id;
	target["stage"] = p_stage;
	target["state"] = form.get("initial_defense_state", "");
	target["hp"] = hp;
	target["hits"] = Dictionary();
	return target;
}

// Sets r_type to the damage type; returns the ability that supplies the base damage.
Dictionary CombatResolver::find_ability(const String &p_golpe, const String &p_attacker, String &r_type) const {
	const Dictionary direct = abilities.get(p_golpe, Dictionary());
	if (direct.get("damage_type", Variant()).get_type() == Variant::STRING) {
		r_type = direct["damage_type"];
		Dictionary out = direct.duplicate();
		out["id"] = p_golpe;
		return out;
	}
	for (const Alias &alias : ALIASES) {
		if (p_golpe != alias.golpe) {
			continue;
		}
		r_type = alias.type;
		for (int64_t c = 0; c < characters.size(); c++) {
			const Dictionary character = characters[c];
			if (!p_attacker.is_empty() && String(character.get("id", "")) != p_attacker) {
				continue;
			}
			const Array owned = character.get("abilities", Array());
			for (int64_t a = 0; a < owned.size(); a++) {
				const Dictionary ability = abilities.get(owned[a], Dictionary());
				if (ability.get("damage_type", Variant()) == Variant(r_type)) {
					Dictionary out = ability.duplicate();
					out["id"] = owned[a];
					return out;
				}
			}
		}
		return Dictionary();
	}
	return Dictionary();
}

double CombatResolver::base_damage(const Dictionary &p_hit, const Dictionary &p_ability, const String &p_type,
		String &r_error) const {
	if (p_type == "prop_impact") {
		const String prop_id = p_hit.get("prop_type", "");
		if (prop_id.is_empty()) {
			const double impact = number(p_hit, "impact_damage", -1.0);
			if (impact < 0.0) {
				r_error = "prop hit needs prop_type or impact_damage";
			}
			return impact;
		}
		if (!prop_types.has(prop_id)) {
			r_error = "unknown prop_type " + prop_id;
			return 0.0;
		}
		return number(prop_types[prop_id], "impact_damage");
	}

	const Array by_hit = p_ability.get("damage_by_hit", Array());
	if (by_hit.is_empty()) {
		r_error = "ability has no damage";
		return 0.0;
	}
	// A basic attack lands one hit of its combo; a special without "combo" lands all of them.
	const bool basic = String(p_ability.get("category", "")) == "basic";
	const int64_t combo = int64_t(number(p_hit, "combo", basic ? 0.0 : -1.0));
	// A delayed kick must never clamp to (and repeat) the finisher.
	if (p_type == "grab_kick" && p_hit.has("combo") && (combo < 0 || combo >= by_hit.size())) {
		r_error = "invalid kick index";
		return 0.0;
	}
	if (combo >= 0) {
		return double(by_hit[CLAMP(combo, int64_t(0), by_hit.size() - 1)]);
	}
	double total = 0.0;
	for (int64_t i = 0; i < by_hit.size(); i++) {
		total += double(by_hit[i]);
	}

	// Area slam: full damage in the core, falling linearly to edge_damage at the rim.
	const Dictionary params = p_ability.get("params", Dictionary());
	if (params.has("edge_damage")) {
		const double core = number(params, "full_damage_radius_m");
		const double rim = number(params, "radius_m");
		const double t = CLAMP((number(p_hit, "distance_m") - core) / MAX(rim - core, 0.001), 0.0, 1.0);
		total = Math::lerp(total, number(params, "edge_damage"), t);
	}
	return total;
}

Dictionary CombatResolver::resolve(const Dictionary &p_hit, const Dictionary &p_target) const {
	const String enemy_id = p_target.get("enemy_id", "");
	const int64_t stage = int64_t(number(p_target, "stage", 1.0));
	const Dictionary fresh = make_target(enemy_id, stage);
	if (fresh.is_empty()) {
		return failure("unknown enemy " + enemy_id);
	}
	Dictionary enemy = find_by_id(enemies, enemy_id);
	Dictionary form = enemy;
	if (enemy.is_empty()) {
		form = Array(find_by_id(bosses, enemy_id)["stages"])[stage - 1];
	}

	const Dictionary states = form.get("defense_states", Dictionary());
	const String state = p_target.get("state", fresh["state"]);
	if (!states.has(state)) {
		return failure("unknown state " + state);
	}
	const Dictionary current = states[state];
	const Array transitions = current.get("transitions", Array());
	double hp = number(p_target, "hp", double(fresh["hp"]));
	Dictionary hits = Dictionary(p_target.get("hits", Dictionary())).duplicate();

	double damage = 0.0;
	bool blocked = false;
	bool duet = false;
	bool repelled = false;
	Dictionary retaliation;
	Dictionary transition;
	String sound;
	String vfx;

	const String event = p_hit.get("event", "");
	if (!event.is_empty()) {
		transition = find_transition(transitions, "on_event", event, 0.0);
	} else {
		const String golpe = p_hit.get("golpe", "");
		String type;
		const Dictionary ability = find_ability(golpe, p_hit.get("attacker", ""), type);
		if (type.is_empty() || (ability.is_empty() && type != "prop_impact")) {
			return failure("unknown golpe " + golpe);
		}
		String error;
		const double base = base_damage(p_hit, ability, type, error);
		if (!error.is_empty()) {
			return failure(error);
		}
		const Dictionary multipliers = current.get("multipliers", Dictionary());
		if (!multipliers.has(type)) {
			return failure("no multiplier for " + type);
		}
		const double multiplier = multipliers[type];
		damage = base * multiplier;
		blocked = multiplier == 0.0;
		duet = golpe == "dueto_sonico";

		if (duet) {
			transition = find_transition(transitions, "on_event", golpe, base);
		}
		if (transition.is_empty()) {
			transition = find_transition(transitions, "on_hit", type, base);
			const int64_t needed = int64_t(number(transition, "hits_needed", 1.0));
			if (needed > 1) {
				const int64_t count = int64_t(number(hits, type.utf8().get_data())) + 1;
				hits[type] = count;
				if (count < needed) {
					transition = Dictionary();
				}
			}
		}
		// A thrown prop is also a noise.
		if (transition.is_empty() && type == "prop_impact") {
			transition = find_transition(transitions, "on_event", "barulho_de_objeto", base);
		}

		// Retaliation with a radius is toxin; zoomies shrugs it off without touching the multipliers.
		const Array rules = enemy.get("retaliation", Array());
		for (int64_t i = 0; i < rules.size(); i++) {
			const Dictionary rule = rules[i];
			if (String(rule.get("in_state", "")) != state || !Array(rule.get("on_hit", Array())).has(type)) {
				continue;
			}
			const bool toxic = number(rule, "radius_m") > 0.0;
			if (toxic && bool(p_hit.get("zoomies", false))) {
				continue;
			}
			retaliation = rule.duplicate();
			repelled = toxic;
		}

		for (const Feedback &feedback : FEEDBACK) {
			if (type != feedback.type) {
				continue;
			}
			sound = feedback.sound;
			vfx = feedback.vfx;
		}
		const String id = ability.get("id", "");
		if (type == "sonic") {
			sound = duet ? golpe : id;
			if (duet) {
				vfx = golpe;
			} else if (id.ends_with("_grave")) {
				vfx = "miado_sonico_grave";
			}
		} else if (type == "prop_impact") {
			const Dictionary prop = prop_types.get(p_hit.get("prop_type", ""), Dictionary());
			const String material = prop.get("sound", "thud");
			sound = "prop_" + material;
		}
		if (blocked) {
			sound = BLOCK_EVENT;
			vfx = BLOCK_EVENT;
		}
	}

	String next = state;
	double duration = 0.0;
	if (!transition.is_empty()) {
		next = transition["to"];
		duration = number(states.get(next, Dictionary()), "duration_s");
		if (duet && transition.has("on_hit")) {
			duration *= 2.0; // characters.json: the duet doubles how long expose and wither last.
		}
		if (next != state) {
			hits = Dictionary();
		}
	}
	// The first voice may already have applied the status before the duet lands.
	const bool refresh = duet && next == state && (state == "exposta" || state == "murcha");
	if (refresh) {
		duration = 2.0 * number(current, "duration_s");
	}
	const bool changed = next != state;
	hp = MAX(hp - damage, 0.0);

	Dictionary out;
	out["valido"] = true;
	out["enemy_id"] = enemy_id;
	out["stage"] = stage;
	out["estado_anterior"] = state;
	out["estado_novo"] = next;
	out["duracao_estado_s"] = (changed || refresh) ? duration : 0.0;
	out["dano_aplicado"] = damage;
	out["hp"] = hp;
	out["morreu"] = hp <= 0.0;
	out["hits"] = hits;
	out["bloqueado"] = blocked;
	out["carapaca_quebrou"] = changed && is_cracked(next);
	out["atordoado"] = changed && duration > 0.0 && !is_airborne(next);
	out["derrubado_do_ar"] = changed && is_airborne(state) && !is_airborne(next);
	out["repelido_por_toxina"] = repelled;
	out["retaliacao"] = retaliation;
	out["evento_som"] = sound;
	out["evento_vfx"] = vfx;
	return out;
}

void CombatResolver::_bind_methods() {
	ClassDB::bind_method(D_METHOD("setup", "db"), &CombatResolver::setup);
	ClassDB::bind_method(D_METHOD("make_target", "enemy_id", "stage"), &CombatResolver::make_target, DEFVAL(1));
	ClassDB::bind_method(D_METHOD("resolve", "hit", "target"), &CombatResolver::resolve);
}

} // namespace gatas_core
