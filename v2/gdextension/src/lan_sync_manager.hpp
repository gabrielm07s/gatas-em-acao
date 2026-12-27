#pragma once

#include "stage_d/lan_sync_manager.hpp"

#include <godot_cpp/classes/node.hpp>
#include <godot_cpp/classes/packet_peer_udp.hpp>
#include <godot_cpp/classes/scene_multiplayer.hpp>
#include <godot_cpp/variant/dictionary.hpp>
#include <godot_cpp/variant/packed_byte_array.hpp>
#include <godot_cpp/variant/transform3d.hpp>
#include <godot_cpp/variant/typed_array.hpp>

#include <deque>
#include <map>
#include <unordered_map>

namespace gatas_core::d3 {

// MULTIPLAYER_SYNC 3 to 5: discovery, room code, handshake and seat, plus the math both ends share
// (100 ms interpolation, prediction error). It knows nothing about scenes: content uses the signals.
class LanSyncManager : public godot::Node, public gatas_core::LanSyncManager {
	GDCLASS(LanSyncManager, godot::Node)

public:
	static constexpr int GAME_PORT = 24560;
	static constexpr int LAST_GAME_PORT = 24569;
	static constexpr int DISCOVERY_PORT = 24570;

	LanSyncManager();

	bool host(const godot::String &p_data_hash) override;
	bool join(const godot::String &p_address, const godot::String &p_data_hash) override; // sweeps the game ports
	void leave() override;

	bool join_room(const godot::String &p_address, int64_t p_port, const godot::String &p_data_hash);
	bool join_code(const godot::String &p_code, const godot::String &p_data_hash);
	bool search(const godot::String &p_data_hash);
	void kick();
	void set_guest_timeout(int64_t p_msec); // host side: silence tolerated before the seat goes back to the AI
	godot::TypedArray<godot::Dictionary> get_rooms() const;

	godot::String get_mode() const;
	godot::String get_code() const;
	godot::String get_address() const { return address; }
	int64_t get_port() const { return port; }
	int64_t get_guest() const { return guest; }

	static godot::String local_address();
	static godot::String encode_code(const godot::String &p_ip);
	static godot::String decode_code(const godot::String &p_code, const godot::String &p_own_ip);

	void set_room_name(const godot::String &p_name) { room_name = p_name; }
	godot::String get_room_name() const { return room_name; }
	void set_level(const godot::String &p_level) { level = p_level; }
	godot::String get_level() const { return level; }
	void set_slot_free(const godot::String &p_slot) { slot_free = p_slot; }
	godot::String get_slot_free() const { return slot_free; }
	void set_device(const godot::String &p_device) { device = p_device; }
	godot::String get_device() const { return device; }

	// Guest side. Entities are drawn 100 ms in the past, between two states received from the host.
	void sync_clock(double p_host_time);
	void advance_clock(double p_delta) { clock += p_delta; }
	void push_state(int64_t p_key, double p_time, const godot::Vector3 &p_position, const godot::Quaternion &p_rotation);
	bool has_state(int64_t p_key) const { return states.count(p_key) > 0; }
	godot::Transform3D sample_state(int64_t p_key) const;
	void forget_state(int64_t p_key) { states.erase(p_key); }
	void clear_states();

	// Guest side. The guest's own pet runs ahead; the host's answer corrects it (MULTIPLAYER_SYNC 4.1).
	void remember(int64_t p_tick, const godot::Vector3 &p_position);
	int64_t reconcile(int64_t p_tick, const godot::Vector3 &p_host_position); // 0 keep, 1 smooth, 2 snap
	godot::Vector3 take_correction(double p_delta);

	void _enter_tree() override;
	void _exit_tree() override;
	void _process(double p_delta) override;

protected:
	static void _bind_methods();

private:
	enum Mode { IDLE, HOSTING, SEARCHING, JOINING, JOINED };
	struct Sample {
		double time;
		godot::Vector3 position;
		godot::Quaternion rotation;
	};
	struct Room {
		godot::Dictionary info;
		double age = 0.0;
	};

	Mode mode = IDLE;
	godot::Ref<godot::SceneMultiplayer> api;
	godot::Ref<godot::PacketPeerUDP> radio;
	godot::String data_hash, room_name, level, slot_free, device, address;
	int64_t port = 0;
	int64_t guest = 0;
	int64_t accepted = 0; // welcomed, not connected yet
	double announce_left = 0.0;

	godot::String seat_device; // last accepted guest, keeps the seat for a while after a drop
	uint64_t seat_until = 0;
	bool seat_kicked = false;

	int64_t first_port = 0, next_port = 0, last_port = 0;
	int rounds_left = 0;
	double attempt_left = 0.0;
	bool attempt_failed = false;
	bool host_dropped = false;
	godot::String refusal;

	std::map<godot::String, Room> rooms;
	std::unordered_map<int64_t, std::deque<Sample>> states;
	std::deque<std::pair<int64_t, godot::Vector3>> history;
	godot::Vector3 pending;
	double pending_left = 0.0;
	double clock = 0.0;
	bool clock_set = false;

	bool start_join(const godot::String &p_address, int64_t p_first, int64_t p_last, const godot::String &p_hash);
	void try_next_port();
	void fail_join(const godot::String &p_reason);
	void announce();
	void listen(double p_delta);
	void go_offline();
	void send_auth(int64_t p_id, const godot::Dictionary &p_message);
	void keep_all_packets(int64_t p_id);
	void apply_timeout(int64_t p_id, int64_t p_msec);

	void on_authenticating(int64_t p_id);
	void on_auth(int64_t p_id, const godot::PackedByteArray &p_data);
	void on_peer_connected(int64_t p_id);
	void on_peer_disconnected(int64_t p_id);
	void on_connected();
	void on_connection_failed();
	void on_server_disconnected();
};

} // namespace gatas_core::d3
