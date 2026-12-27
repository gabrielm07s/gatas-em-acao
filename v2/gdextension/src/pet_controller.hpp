#pragma once

#include "stage_d/pet_controller.hpp"
#include <godot_cpp/classes/character_body3d.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/vector3.hpp>

namespace gatas_core::d1 {

class PetController : public godot::CharacterBody3D, public gatas_core::PetController {
	GDCLASS(PetController, godot::CharacterBody3D)

	godot::Dictionary stats, jump;
	godot::Vector3 velocity;
	double gravity = 0, coyote = 0, buffer = 0;
	double slam_time = 0, slam_duration = 0, slam_height = 0;
	bool grounded = false, boosted = false, jumping = false, launched = false;
	double speed_scale = 1;

protected:
	static void _bind_methods();

public:
	void configure(const godot::Dictionary &character, const godot::Dictionary &data);
	void apply_command(const PetCommand &command, double delta) override;
	godot::Vector3 step(godot::Vector2 move, double yaw, int buttons,
			bool zoomies, double scale, double delta);
	bool did_jump() const { return launched; }
};

} // namespace gatas_core::d1
