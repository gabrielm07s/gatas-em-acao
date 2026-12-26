#pragma once

#include <godot_cpp/variant/vector2.hpp>

namespace gatas_core {

// Stage D contract (SPEC_V2 2.1): movement of one playable pet. No logic yet.
struct PetCommand {
	godot::Vector2 move; // length <= 1, the host normalizes it (MULTIPLAYER_SYNC 4.2)
	float camera_yaw = 0.0f;
	uint32_t buttons = 0;
	uint32_t tick = 0;
};

class PetController {
public:
	virtual ~PetController() = default;
	virtual void apply_command(const PetCommand &p_command, double p_delta) = 0;
};

} // namespace gatas_core
