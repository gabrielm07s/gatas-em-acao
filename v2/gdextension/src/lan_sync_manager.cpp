#include "lan_sync_manager.hpp"

#include <godot_cpp/classes/e_net_multiplayer_peer.hpp>
#include <godot_cpp/classes/e_net_packet_peer.hpp>
#include <godot_cpp/classes/ip.hpp>
#include <godot_cpp/classes/json.hpp>
#include <godot_cpp/classes/offline_multiplayer_peer.hpp>
#include <godot_cpp/classes/time.hpp>
#include <godot_cpp/core/class_db.hpp>

#include <algorithm>

using namespace godot;

namespace gatas_core::d3 {

namespace {

const char *MAGIC = "GEA2";
const char *BASE32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"; // Crockford
constexpr double ANNOUNCE_S = 1.0;
constexpr double ROOM_EXPIRES_S = 3.0;
constexpr double SWEEP_S = 1.0; // per port, when the port is unknown
constexpr int ROUNDS = 3; // the host answers nobody while it loads a house
constexpr double CONNECT_S = 5.0;
constexpr uint64_t SEAT_MSEC = 60000;
constexpr int64_t HOST_SILENCE_MSEC = 30000; // the host may load a level or sit in the background
// One guest plays (see on_auth). The spare connections are for attempts the guest gave up on: a host that
// was busy still finds them in its queue, and with a single one they would lock the real guest out.
constexpr int CONNECTIONS = 8;
constexpr double AUTH_S = 10.0;
constexpr int64_t MAX_MESSAGE = 1024;
constexpr size_t MAX_ROOMS = 16;
constexpr double DELAY_S = 0.1;
constexpr size_t MAX_SAMPLES = 24;
constexpr size_t HISTORY_TICKS = 60;
constexpr double KEEP_M = 0.05, SNAP_M = 0.5, SMOOTH_S = 0.1;

// Everything from the network is untrusted text.
Dictionary parse(const PackedByteArray &p_bytes) {
	if (p_bytes.is_empty() || p_bytes.size() > MAX_MESSAGE) {
		return Dictionary();
	}
	Ref<JSON> json;
	json.instantiate();
	if (json->parse(p_bytes.get_string_from_utf8()) != OK || json->get_data().get_type() != Variant::DICTIONARY) {
		return Dictionary();
	}
	return json->get_data();
}

String text(const Dictionary &p_from, const char *p_key, int64_t p_limit) {
	const Variant value = p_from.get(p_key, String());
	return value.get_type() == Variant::STRING ? String(value).left(p_limit) : String();
}

int64_t integer(const Dictionary &p_from, const char *p_key) {
	const Variant value = p_from.get(p_key, -1);
	return value.get_type() == Variant::FLOAT || value.get_type() == Variant::INT ? int64_t(value) : -1;
}

bool parse_ip(const String &p_ip, int64_t r_octets[4]) {
	const PackedStringArray parts = p_ip.split(".");
	if (parts.size() != 4) {
		return false;
	}
	for (int i = 0; i < 4; i++) {
		if (!parts[i].is_valid_int() || parts[i].to_int() < 0 || parts[i].to_int() > 255) {
			return false;
		}
		r_octets[i] = parts[i].to_int();
	}
	return true;
}

int64_t check_nibble(int64_t p_third, int64_t p_fourth) {
	return (p_third >> 4) ^ (p_third & 15) ^ (p_fourth >> 4) ^ (p_fourth & 15);
}

} // namespace

LanSyncManager::LanSyncManager() {
	set_process_mode(PROCESS_MODE_ALWAYS); // a paused match keeps its connection
}

void LanSyncManager::_enter_tree() {
	if (api.is_valid()) {
		return; // back in the tree: still connected
	}
	api = get_multiplayer();
	ERR_FAIL_COND(api.is_null());
	api->set_auth_callback(callable_mp(this, &LanSyncManager::on_auth));
	api->set_auth_timeout(AUTH_S);
	api->connect("peer_authenticating", callable_mp(this, &LanSyncManager::on_authenticating));
	api->connect("peer_connected", callable_mp(this, &LanSyncManager::on_peer_connected));
	api->connect("peer_disconnected", callable_mp(this, &LanSyncManager::on_peer_disconnected));
	api->connect("connected_to_server", callable_mp(this, &LanSyncManager::on_connected));
	api->connect("connection_failed", callable_mp(this, &LanSyncManager::on_connection_failed));
	api->connect("server_disconnected", callable_mp(this, &LanSyncManager::on_server_disconnected));
}

void LanSyncManager::_exit_tree() {
	leave(); // the signals go with the object
}

// ---- session ------------------------------------------------------------------------

bool LanSyncManager::host(const String &p_data_hash) {
	ERR_FAIL_COND_V(api.is_null() || p_data_hash.is_empty(), false);
	leave();
	for (int64_t candidate = GAME_PORT; candidate <= LAST_GAME_PORT; candidate++) {
		// Asking first keeps a taken port from being logged as an engine error.
		Ref<PacketPeerUDP> probe;
		probe.instantiate();
		if (probe->bind(candidate) != OK) {
			continue;
		}
		probe->close();
		Ref<ENetMultiplayerPeer> peer;
		peer.instantiate();
		if (peer->create_server(candidate, CONNECTIONS) != OK) {
			continue;
		}
		api->set_multiplayer_peer(peer);
		radio.instantiate();
		radio->set_broadcast_enabled(true);
		data_hash = p_data_hash;
		address = local_address();
		port = candidate;
		mode = HOSTING;
		announce_left = 0.0;
		return true;
	}
	return false;
}

bool LanSyncManager::join(const String &p_address, const String &p_data_hash) {
	return start_join(p_address, GAME_PORT, LAST_GAME_PORT, p_data_hash);
}

bool LanSyncManager::join_room(const String &p_address, int64_t p_port, const String &p_data_hash) {
	return start_join(p_address, p_port, p_port, p_data_hash);
}

bool LanSyncManager::join_code(const String &p_code, const String &p_data_hash) {
	const String found = decode_code(p_code, local_address());
	return !found.is_empty() && join(found, p_data_hash);
}

bool LanSyncManager::start_join(const String &p_address, int64_t p_first, int64_t p_last, const String &p_hash) {
	int64_t octets[4];
	ERR_FAIL_COND_V(api.is_null() || p_hash.is_empty(), false);
	if (!parse_ip(p_address, octets) || p_first < GAME_PORT || p_last > LAST_GAME_PORT) {
		return false;
	}
	leave();
	data_hash = p_hash;
	address = p_address;
	first_port = next_port = p_first;
	rounds_left = ROUNDS;
	last_port = p_last;
	refusal = String();
	mode = JOINING;
	try_next_port();
	return true;
}

void LanSyncManager::try_next_port() {
	attempt_failed = false;
	while (next_port <= last_port || --rounds_left > 0) {
		if (next_port > last_port) {
			next_port = first_port;
		}
		port = next_port++;
		Ref<ENetMultiplayerPeer> peer;
		peer.instantiate();
		if (peer->create_client(address, port) == OK) {
			api->set_multiplayer_peer(peer);
			attempt_left = first_port == last_port ? CONNECT_S : SWEEP_S;
			return;
		}
	}
	fail_join("sem_resposta");
}

void LanSyncManager::fail_join(const String &p_reason) {
	go_offline();
	mode = IDLE;
	emit_signal("join_failed", p_reason);
}

void LanSyncManager::go_offline() {
	if (api.is_valid()) {
		const Ref<MultiplayerPeer> old = api->get_multiplayer_peer();
		if (old.is_valid()) {
			old->close();
		}
		Ref<OfflineMultiplayerPeer> offline;
		offline.instantiate();
		api->set_multiplayer_peer(offline);
	}
	if (radio.is_valid()) {
		radio->close();
		radio.unref();
	}
}

void LanSyncManager::leave() {
	const bool was_idle = mode == IDLE;
	mode = IDLE;
	guest = 0;
	accepted = 0;
	port = 0;
	seat_device = String();
	seat_until = 0;
	seat_kicked = false;
	host_dropped = false;
	rooms.clear();
	clear_states();
	if (!was_idle) {
		go_offline();
	}
}

void LanSyncManager::kick() {
	if (mode == HOSTING && guest != 0) {
		seat_kicked = true;
		api->disconnect_peer(guest);
	}
}

// ENet drops unreliable packets on its own when the round trip varies, which on Wi-Fi is always.
void LanSyncManager::keep_all_packets(int64_t p_id) {
	const Ref<ENetMultiplayerPeer> peer = api->get_multiplayer_peer();
	if (peer.is_valid() && api->get_peers().has(p_id)) {
		peer->get_peer(p_id)->throttle_configure(5000, 2, 0);
	}
}

void LanSyncManager::apply_timeout(int64_t p_id, int64_t p_msec) {
	const Ref<ENetMultiplayerPeer> peer = api->get_multiplayer_peer();
	if (peer.is_valid() && api->get_peers().has(p_id)) {
		peer->get_peer(p_id)->set_timeout(0, p_msec, p_msec);
	}
}

void LanSyncManager::set_guest_timeout(int64_t p_msec) {
	if (mode == HOSTING && guest != 0) {
		apply_timeout(guest, p_msec);
	}
}

void LanSyncManager::_process(double p_delta) {
	switch (mode) {
		case HOSTING:
			announce_left -= p_delta;
			if (announce_left <= 0.0 && guest == 0) {
				announce();
			}
			break;
		case SEARCHING:
			listen(p_delta);
			break;
		case JOINING:
			attempt_left -= p_delta;
			if (!refusal.is_empty()) {
				fail_join(refusal);
			} else if (attempt_failed || attempt_left <= 0.0) {
				try_next_port();
			}
			break;
		case JOINED:
			if (host_dropped) {
				leave();
				emit_signal("host_left");
			}
			break;
		default:
			break;
	}
}

// ---- discovery ----------------------------------------------------------------------

void LanSyncManager::announce() {
	announce_left = ANNOUNCE_S;
	Dictionary out;
	out["magic"] = MAGIC;
	out["protocol"] = PROTOCOL_VERSION;
	out["data_hash"] = data_hash;
	out["code"] = get_code();
	out["port"] = port;
	out["host"] = room_name;
	out["level"] = level;
	out["slot_free"] = slot_free;
	const PackedByteArray bytes = JSON::stringify(out).to_utf8_buffer();
	// Loopback too: two copies on one PC still meet when the network card is down.
	for (const char *to : { "255.255.255.255", "127.0.0.1" }) {
		if (radio->set_dest_address(to, DISCOVERY_PORT) == OK) {
			radio->put_packet(bytes);
		}
	}
}

bool LanSyncManager::search(const String &p_data_hash) {
	ERR_FAIL_COND_V(api.is_null(), false);
	leave();
	data_hash = p_data_hash;
	mode = SEARCHING;
	radio.instantiate();
	radio->set_broadcast_enabled(true); // on Android this also takes the Wi-Fi multicast lock, needed to hear one
	// Without the port there is no list, but the code and the IP still work.
	return radio->bind(DISCOVERY_PORT) == OK;
}

void LanSyncManager::listen(double p_delta) {
	bool changed = false;
	for (auto it = rooms.begin(); it != rooms.end();) {
		it->second.age += p_delta;
		if (it->second.age > ROOM_EXPIRES_S) {
			it = rooms.erase(it);
			changed = true;
		} else {
			++it;
		}
	}
	while (radio->is_bound() && radio->get_available_packet_count() > 0) {
		const PackedByteArray bytes = radio->get_packet();
		const String from = radio->get_packet_ip();
		const Dictionary in = parse(bytes);
		const int64_t room_port = integer(in, "port");
		if (text(in, "magic", 8) != MAGIC || room_port < GAME_PORT || room_port > LAST_GAME_PORT) {
			continue;
		}
		const String key = vformat("%s:%d", text(in, "code", 4), room_port);
		if (!rooms.count(key) && rooms.size() >= MAX_ROOMS) {
			continue;
		}
		Room &room = rooms[key];
		Dictionary info;
		info["host"] = text(in, "host", 32);
		info["code"] = text(in, "code", 4);
		info["level"] = text(in, "level", 48);
		info["slot_free"] = text(in, "slot_free", 32);
		info["port"] = room_port;
		info["compativel"] = integer(in, "protocol") == PROTOCOL_VERSION && text(in, "data_hash", 64) == data_hash;
		// The same room arrives by broadcast and by loopback: keep the address heard first.
		info["address"] = room.info.is_empty() ? from : String(room.info["address"]);
		changed = changed || room.info != info;
		room.info = info;
		room.age = 0.0;
	}
	if (changed) {
		emit_signal("rooms_changed", get_rooms());
	}
}

TypedArray<Dictionary> LanSyncManager::get_rooms() const {
	TypedArray<Dictionary> out;
	for (const auto &entry : rooms) {
		out.push_back(entry.second.info.duplicate());
	}
	return out;
}

String LanSyncManager::get_mode() const {
	const char *names[] = { "idle", "hosting", "searching", "joining", "joined" };
	return names[mode];
}

String LanSyncManager::get_code() const { return encode_code(address); }

// A PC has virtual cards and a phone has mobile data: neither reaches the other player.
String LanSyncManager::local_address() {
	const char *unreachable[] = { "vethernet", "virtual", "vmware", "wsl", "hyper-v", "docker", "loopback", "tailscale",
		"bluetooth", "rmnet", "ccmni", "tun", "ppp" };
	String best = "127.0.0.1";
	int best_score = 0;
	const TypedArray<Dictionary> cards = IP::get_singleton()->get_local_interfaces();
	for (int64_t i = 0; i < cards.size(); i++) {
		const Dictionary card = cards[i];
		const String name = (String(card.get("friendly", "")) + String(" ") + String(card.get("name", ""))).to_lower();
		const PackedStringArray addresses = card.get("addresses", PackedStringArray());
		for (int64_t a = 0; a < addresses.size(); a++) {
			int64_t ip[4];
			if (!parse_ip(addresses[a], ip)) {
				continue;
			}
			int score = 0;
			if (ip[0] == 192 && ip[1] == 168) {
				score = 13;
			} else if (ip[0] == 10) {
				score = 12;
			} else if (ip[0] == 172 && ip[1] >= 16 && ip[1] < 32) {
				score = 11;
			}
			for (const char *bad : unreachable) {
				if (score > 10 && name.contains(bad)) {
					score -= 10;
				}
			}
			if (score > best_score) {
				best_score = score;
				best = addresses[a];
			}
		}
	}
	return best;
}

String LanSyncManager::encode_code(const String &p_ip) {
	int64_t ip[4];
	if (!parse_ip(p_ip, ip)) {
		return String();
	}
	const int64_t value = (ip[2] << 12) | (ip[3] << 4) | check_nibble(ip[2], ip[3]);
	String out;
	for (int shift = 15; shift >= 0; shift -= 5) {
		out += String::chr(BASE32[(value >> shift) & 31]);
	}
	return out;
}

String LanSyncManager::decode_code(const String &p_code, const String &p_own_ip) {
	int64_t own[4];
	const String code = p_code.to_upper().replace("I", "1").replace("L", "1").replace("O", "0");
	if (code.length() != 4 || !parse_ip(p_own_ip, own)) {
		return String();
	}
	int64_t value = 0;
	for (int i = 0; i < 4; i++) {
		const int64_t digit = String(BASE32).find(code.substr(i, 1));
		if (digit < 0) {
			return String();
		}
		value = (value << 5) | digit;
	}
	const int64_t third = value >> 12, fourth = (value >> 4) & 255;
	if ((value & 15) != check_nibble(third, fourth)) {
		return String();
	}
	return vformat("%d.%d.%d.%d", own[0], own[1], third, fourth);
}

// ---- handshake: runs in the engine's authentication step, before anyone counts as connected ----------

void LanSyncManager::send_auth(int64_t p_id, const Dictionary &p_message) {
	api->send_auth(p_id, JSON::stringify(p_message).to_utf8_buffer());
}

void LanSyncManager::on_authenticating(int64_t p_id) {
	if (mode != JOINING) {
		return;
	}
	attempt_left = CONNECT_S;
	Dictionary hello;
	hello["protocol"] = PROTOCOL_VERSION;
	hello["data_hash"] = data_hash;
	hello["device"] = device;
	send_auth(p_id, hello);
}

void LanSyncManager::on_auth(int64_t p_id, const PackedByteArray &p_data) {
	const Dictionary in = parse(p_data);
	if (mode == JOINING) {
		if (bool(in.get("welcome", false))) {
			api->complete_auth(p_id);
		} else {
			refusal = text(in, "reject", 32);
			if (refusal.is_empty()) {
				refusal = "sem_resposta";
			}
		}
		return;
	}
	if (mode != HOSTING) {
		return;
	}
	const String who = text(in, "device", 64);
	Dictionary answer;
	if (integer(in, "protocol") != PROTOCOL_VERSION) {
		answer["reject"] = "protocolo";
	} else if (text(in, "data_hash", 64) != data_hash) {
		answer["reject"] = "dados";
	} else if (guest != 0 || (accepted != 0 && api->get_authenticating_peers().has(accepted))) {
		answer["reject"] = "lotada";
	} else if (Time::get_singleton()->get_ticks_msec() < seat_until && who != seat_device) {
		answer["reject"] = "reservada";
	} else {
		answer["welcome"] = true;
		seat_device = who;
		accepted = p_id;
	}
	send_auth(p_id, answer);
	// A refused guest leaves by itself; the engine's authentication timeout covers one that does not.
	if (answer.has("welcome")) {
		api->complete_auth(p_id);
	}
}

void LanSyncManager::on_peer_connected(int64_t p_id) {
	if (mode != HOSTING) {
		return;
	}
	guest = p_id;
	accepted = 0;
	seat_until = 0;
	seat_kicked = false;
	apply_timeout(guest, HOST_SILENCE_MSEC);
	keep_all_packets(guest);
	emit_signal("guest_joined");
}

void LanSyncManager::on_peer_disconnected(int64_t p_id) {
	if (mode != HOSTING || p_id != guest) {
		return;
	}
	guest = 0;
	announce_left = 0.0;
	seat_until = seat_kicked ? 0 : Time::get_singleton()->get_ticks_msec() + SEAT_MSEC;
	emit_signal("guest_left");
}

void LanSyncManager::on_connected() {
	if (mode != JOINING) {
		return;
	}
	mode = JOINED;
	apply_timeout(1, HOST_SILENCE_MSEC);
	keep_all_packets(1);
	emit_signal("joined");
}

// The peer is replaced in _process: never from inside its own poll.
void LanSyncManager::on_connection_failed() { attempt_failed = true; }

void LanSyncManager::on_server_disconnected() {
	if (mode == JOINING) {
		attempt_failed = true;
	} else if (mode == JOINED) {
		host_dropped = true;
	}
}

// ---- interpolation and prediction -----------------------------------------------------

void LanSyncManager::sync_clock(double p_host_time) {
	const double error = p_host_time - clock;
	if (!clock_set || std::abs(error) > 0.25) {
		clock = p_host_time;
		clock_set = true;
	} else {
		clock += error * 0.1;
	}
}

void LanSyncManager::push_state(int64_t p_key, double p_time, const Vector3 &p_position, const Quaternion &p_rotation) {
	std::deque<Sample> &line = states[p_key];
	if (!line.empty()) {
		const Sample last = line.back();
		if (p_time <= last.time) {
			return;
		}
		// Still entities send nothing: hold the old pose until just before the new one.
		if (p_time - last.time > DELAY_S * 2) {
			line.push_back({ p_time - DELAY_S * 0.5, last.position, last.rotation });
		}
	}
	line.push_back({ p_time, p_position, p_rotation });
	while (line.size() > MAX_SAMPLES) {
		line.pop_front();
	}
}

Transform3D LanSyncManager::sample_state(int64_t p_key) const {
	const auto found = states.find(p_key);
	if (found == states.end()) {
		return Transform3D();
	}
	const std::deque<Sample> &line = found->second;
	const double at = clock - DELAY_S;
	for (size_t i = line.size() - 1; i > 0; i--) {
		const Sample &a = line[i - 1];
		const Sample &b = line[i];
		if (at < a.time) {
			continue;
		}
		const double k = std::clamp((at - a.time) / (b.time - a.time), 0.0, 1.0);
		if (a.position.distance_to(b.position) > 1.5) { // teleport
			const Sample &pose = k < 1.0 ? a : b;
			return Transform3D(Basis(pose.rotation), pose.position);
		}
		return Transform3D(Basis(a.rotation.slerp(b.rotation, k)), a.position.lerp(b.position, k));
	}
	return Transform3D(Basis(line.front().rotation), line.front().position);
}

void LanSyncManager::clear_states() {
	states.clear();
	history.clear();
	pending = Vector3();
	pending_left = 0.0;
	clock_set = false;
}

void LanSyncManager::remember(int64_t p_tick, const Vector3 &p_position) {
	history.push_back({ p_tick, p_position });
	if (history.size() > HISTORY_TICKS) {
		history.pop_front();
	}
}

int64_t LanSyncManager::reconcile(int64_t p_tick, const Vector3 &p_host_position) {
	const auto at = std::find_if(history.begin(), history.end(), [p_tick](const auto &e) { return e.first == p_tick; });
	if (at == history.end()) {
		return 0;
	}
	const Vector3 error = p_host_position - at->second;
	if (error.length() <= KEEP_M) {
		pending_left = 0.0;
		return 0;
	}
	if (error.length() > SNAP_M) {
		history.clear();
		pending_left = 0.0;
		return 2;
	}
	pending = error;
	pending_left = SMOOTH_S;
	return 1;
}

Vector3 LanSyncManager::take_correction(double p_delta) {
	if (pending_left <= 0.0) {
		return Vector3();
	}
	const Vector3 part = pending * std::min(1.0, p_delta / pending_left);
	pending -= part;
	pending_left -= p_delta;
	// Past positions move with it, so the next answer does not correct the same error twice.
	for (auto &entry : history) {
		entry.second += part;
	}
	return part;
}

void LanSyncManager::_bind_methods() {
	ClassDB::bind_method(D_METHOD("host", "data_hash"), &LanSyncManager::host);
	ClassDB::bind_method(D_METHOD("join", "address", "data_hash"), &LanSyncManager::join);
	ClassDB::bind_method(D_METHOD("join_room", "address", "port", "data_hash"), &LanSyncManager::join_room);
	ClassDB::bind_method(D_METHOD("join_code", "code", "data_hash"), &LanSyncManager::join_code);
	ClassDB::bind_method(D_METHOD("search", "data_hash"), &LanSyncManager::search);
	ClassDB::bind_method(D_METHOD("leave"), &LanSyncManager::leave);
	ClassDB::bind_method(D_METHOD("kick"), &LanSyncManager::kick);
	ClassDB::bind_method(D_METHOD("set_guest_timeout", "msec"), &LanSyncManager::set_guest_timeout);
	ClassDB::bind_method(D_METHOD("get_rooms"), &LanSyncManager::get_rooms);
	ClassDB::bind_method(D_METHOD("get_mode"), &LanSyncManager::get_mode);
	ClassDB::bind_method(D_METHOD("get_code"), &LanSyncManager::get_code);
	ClassDB::bind_method(D_METHOD("get_address"), &LanSyncManager::get_address);
	ClassDB::bind_method(D_METHOD("get_port"), &LanSyncManager::get_port);
	ClassDB::bind_method(D_METHOD("get_guest"), &LanSyncManager::get_guest);
	ClassDB::bind_static_method("LanSyncManager", D_METHOD("local_address"), &LanSyncManager::local_address);
	ClassDB::bind_static_method("LanSyncManager", D_METHOD("encode_code", "ip"), &LanSyncManager::encode_code);
	ClassDB::bind_static_method("LanSyncManager", D_METHOD("decode_code", "code", "own_ip"), &LanSyncManager::decode_code);

	const char *texts[] = { "room_name", "level", "slot_free", "device" };
	ClassDB::bind_method(D_METHOD("set_room_name", "value"), &LanSyncManager::set_room_name);
	ClassDB::bind_method(D_METHOD("get_room_name"), &LanSyncManager::get_room_name);
	ClassDB::bind_method(D_METHOD("set_level", "value"), &LanSyncManager::set_level);
	ClassDB::bind_method(D_METHOD("get_level"), &LanSyncManager::get_level);
	ClassDB::bind_method(D_METHOD("set_slot_free", "value"), &LanSyncManager::set_slot_free);
	ClassDB::bind_method(D_METHOD("get_slot_free"), &LanSyncManager::get_slot_free);
	ClassDB::bind_method(D_METHOD("set_device", "value"), &LanSyncManager::set_device);
	ClassDB::bind_method(D_METHOD("get_device"), &LanSyncManager::get_device);
	for (const char *name : texts) {
		ADD_PROPERTY(PropertyInfo(Variant::STRING, name), String("set_") + name, String("get_") + name);
	}

	ClassDB::bind_method(D_METHOD("sync_clock", "host_time"), &LanSyncManager::sync_clock);
	ClassDB::bind_method(D_METHOD("advance_clock", "delta"), &LanSyncManager::advance_clock);
	ClassDB::bind_method(D_METHOD("push_state", "key", "time", "position", "rotation"), &LanSyncManager::push_state);
	ClassDB::bind_method(D_METHOD("has_state", "key"), &LanSyncManager::has_state);
	ClassDB::bind_method(D_METHOD("sample_state", "key"), &LanSyncManager::sample_state);
	ClassDB::bind_method(D_METHOD("forget_state", "key"), &LanSyncManager::forget_state);
	ClassDB::bind_method(D_METHOD("clear_states"), &LanSyncManager::clear_states);
	ClassDB::bind_method(D_METHOD("remember", "tick", "position"), &LanSyncManager::remember);
	ClassDB::bind_method(D_METHOD("reconcile", "tick", "host_position"), &LanSyncManager::reconcile);
	ClassDB::bind_method(D_METHOD("take_correction", "delta"), &LanSyncManager::take_correction);

	BIND_CONSTANT(PROTOCOL_VERSION);
	BIND_CONSTANT(GAME_PORT);
	BIND_CONSTANT(LAST_GAME_PORT);
	BIND_CONSTANT(DISCOVERY_PORT);

	ADD_SIGNAL(MethodInfo("rooms_changed", PropertyInfo(Variant::ARRAY, "rooms")));
	ADD_SIGNAL(MethodInfo("guest_joined"));
	ADD_SIGNAL(MethodInfo("guest_left"));
	ADD_SIGNAL(MethodInfo("joined"));
	ADD_SIGNAL(MethodInfo("join_failed", PropertyInfo(Variant::STRING, "reason")));
	ADD_SIGNAL(MethodInfo("host_left"));
}

} // namespace gatas_core::d3
