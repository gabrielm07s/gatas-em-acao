#pragma once

#include "stage_d/partner_ai.hpp"
#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/vector3.hpp>
#include <deque>

namespace gatas_core::d1 {

class PartnerAI : public godot::RefCounted, public gatas_core::PartnerAI {
	GDCLASS(PartnerAI, godot::RefCounted)

	std::deque<godot::Vector3> trail;
	godot::Vector3 here, leader, last_progress;
	double near_distance = 0, far_distance = 0, max_distance = 0, timeout = 0, stalled = 0;
	bool clear = false, recover = false;

protected:
	static void _bind_methods();

public:
	void configure(const godot::Dictionary &settings);
	void reset();
	PetCommand think(double delta) override;
	godot::Vector2 follow(godot::Vector3 position, godot::Vector3 target, bool clear_path, double delta);
	bool needs_recovery() const { return recover; }
};

} // namespace gatas_core::d1
