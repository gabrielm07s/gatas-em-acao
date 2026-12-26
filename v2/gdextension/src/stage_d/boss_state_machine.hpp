#pragma once

namespace gatas_core {

// Stage D contract (SPEC_V2 6): boss stages, openings and checkpoints.
class BossStateMachine {
public:
	virtual ~BossStateMachine() = default;
	virtual void advance(double p_delta) = 0;
	virtual void apply_damage(float p_damage) = 0;
	virtual int get_stage() const = 0;
};

} // namespace gatas_core
