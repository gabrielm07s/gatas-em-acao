#include "partner_ai.hpp"
#include <godot_cpp/core/class_db.hpp>
#include <algorithm>
#include <cmath>

using namespace godot;

namespace gatas_core::d1 {

void PartnerAI::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "settings"), &PartnerAI::configure);
	ClassDB::bind_method(D_METHOD("reset"), &PartnerAI::reset);
	ClassDB::bind_method(D_METHOD("follow", "position", "target", "clear_path", "delta"), &PartnerAI::follow);
	ClassDB::bind_method(D_METHOD("needs_recovery"), &PartnerAI::needs_recovery);
}

void PartnerAI::configure(const Dictionary &settings) {
	near_distance = settings["follow_min_m"];
	far_distance = settings["follow_max_m"];
	max_distance = settings["teleport_distance_m"];
	timeout = settings["teleport_when_stuck_s"];
	reset();
}

void PartnerAI::reset() {
	trail.clear();
	stalled = 0;
	recover = false;
}

Vector2 PartnerAI::follow(Vector3 position, Vector3 target, bool clear_path, double delta) {
	here = position;
	leader = target;
	clear = clear_path;
	return think(delta).move;
}

PetCommand PartnerAI::think(double dt) {
	// Retain the last visible corner when a wall or furniture cuts the line of sight.
	if (clear) trail.clear();
	if (trail.empty() || trail.back().distance_to(leader) > 0.24) trail.push_back(leader);
	if (trail.size() > 96) trail.pop_front();
	while (trail.size() > 1 && here.distance_to(trail.front()) < 0.28) trail.pop_front();

	const double distance = here.distance_to(leader);
	const bool waiting = distance < near_distance + 0.34 && std::abs(leader.y - here.y) < 0.7;
	if (waiting || here.distance_to(last_progress) > 0.18) {
		last_progress = here;
		stalled = 0;
	} else {
		stalled += dt;
	}
	recover = distance > max_distance || stalled >= timeout;
	PetCommand result;
	if (!waiting) {
		Vector3 diff = trail.front() - here;
		const double speed = std::clamp((distance - near_distance) / (far_distance - near_distance) * 2, 0.35, 1.0);
		result.move = Vector2(diff.x, diff.z).normalized() * speed;
	}
	return result;
}

} // namespace gatas_core::d1
