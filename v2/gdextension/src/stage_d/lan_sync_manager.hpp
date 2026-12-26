#pragma once

#include <godot_cpp/variant/string.hpp>

namespace gatas_core {

// Stage D contract (MULTIPLAYER_SYNC): host authoritative LAN session.
class LanSyncManager {
public:
	static constexpr int PROTOCOL_VERSION = 1;

	virtual ~LanSyncManager() = default;
	virtual bool host(const godot::String &p_data_hash) = 0;
	virtual bool join(const godot::String &p_address, const godot::String &p_data_hash) = 0;
	virtual void leave() = 0;
};

} // namespace gatas_core
