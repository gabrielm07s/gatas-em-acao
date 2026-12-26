#pragma once

#include "pet_controller.hpp"

namespace gatas_core {

// Stage D contract (SPEC_V2 4.3): drives the pet nobody controls, host side only.
class PartnerAI {
public:
	virtual ~PartnerAI() = default;
	virtual PetCommand think(double p_delta) = 0;
};

} // namespace gatas_core
