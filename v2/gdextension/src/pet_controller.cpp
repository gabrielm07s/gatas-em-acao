#include "pet_controller.hpp"
#include <godot_cpp/core/class_db.hpp>
#include <algorithm>
#include <cmath>

using namespace godot;

namespace gatas_core::d1 {

void PetController::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "character", "data"), &PetController::configure);
	ClassDB::bind_method(D_METHOD("step", "move", "yaw", "buttons", "zoomies", "scale", "delta"), &PetController::step);
	ClassDB::bind_method(D_METHOD("did_jump"), &PetController::did_jump);
}

void PetController::configure(const Dictionary &character, const Dictionary &data) {
	stats = character["stats"];
	gravity = Dictionary(data["world"])["gravity_mps2"];
	Dictionary abilities = data["abilities"];
	jump = Dictionary(abilities["pulo"])["params"];
	Dictionary slam = Dictionary(abilities["barrigada_sismica"])["params"];
	slam_height = slam["hop_height_m"];
	Dictionary events = character["clip_events"];
	Array impact = Dictionary(events["special_attack"])["impact"];
	slam_duration = impact[0];
}

Vector3 PetController::step(Vector2 move, double yaw, int buttons,
		bool zoomies, double scale, double delta) {
	velocity = get_velocity();
	grounded = is_on_floor();
	boosted = zoomies;
	speed_scale = scale;
	apply_command({move.limit_length(), float(yaw), uint32_t(buttons)}, delta);
	return velocity;
}

void PetController::apply_command(const PetCommand &command, double dt) {
	constexpr unsigned PRESS = 1, RELEASE = 2, SLAM = 4;
	Dictionary motion = boosted ? Dictionary(stats["zoomies"]) : stats;
	Vector2 target = command.move.rotated(-command.camera_yaw) * (double(motion["speed_mps"]) * speed_scale);
	double accel = stats[grounded ? "ground_accel_mps2" : "air_accel_mps2"];
	Vector2 planar = Vector2(velocity.x, velocity.z).move_toward(target, accel * dt);
	velocity.x = planar.x;
	velocity.z = planar.y;
	launched = false;
	if (dt <= 0) return;

	if (grounded && (command.buttons & SLAM)) slam_time = slam_duration;
	if (slam_time > 0) {
		// Integrate the exact arc between ticks. Its last sample coincides with impact.
		auto height = [&](double remaining) {
			double t = remaining / slam_duration;
			return 4 * slam_height * t * (1 - t);
		};
		double previous = height(slam_time);
		slam_time = std::max(0.0, slam_time - dt);
		velocity.y = (height(slam_time) - previous) / dt;
		coyote = buffer = 0;
		jumping = false;
		return;
	}

	coyote = grounded ? double(jump["coyote_time_s"]) : std::max(0.0, coyote - dt);
	buffer = (command.buttons & PRESS) ? double(jump["input_buffer_s"]) : std::max(0.0, buffer - dt);
	if (grounded) jumping = false;
	if (buffer > 0 && coyote > 0 && !jumping) {
		// The velocity passed to move_and_slide is the mean over this tick.
		velocity.y = std::sqrt(2 * gravity * double(motion["jump_height_m"])) - gravity * dt / 2;
		buffer = coyote = 0;
		launched = jumping = true;
	} else if (!grounded) {
		velocity.y -= gravity * dt;
	} else {
		velocity.y = 0;
	}
	if (jumping && velocity.y > 0 && (command.buttons & RELEASE) && bool(jump["variable_height"])) {
		velocity.y *= 0.48;
	}
}

} // namespace gatas_core::d1
