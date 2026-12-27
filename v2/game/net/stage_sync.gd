extends Node
## One match on two devices. The host simulates and sends; the guest sends commands, predicts its own cat
## and draws the rest 100 ms late (MULTIPLAYER_SYNC 4 and 5). This node outlives the stages, so a late
## packet always finds its path; `number` tells which stage it was for.

const CATS := ["bilili", "ziluzinha"]
const BOSS := 65535
const ENEMY_KEY := 100
const PROP_KEY := 100000
const RESEND := 8 ## commands per packet: a tap survives 7 lost packets in a row
const MAX_AHEAD := 12 ## commands the host may run in advance, so nobody plays faster than 60 Hz
const SILENCE_S := 1.0
const GUEST_TIMEOUT_MSEC := 5000

var lan: LanSyncManager
var session
var stage
var number := 0
var linked := false ## the other device is in this stage and up to date
var tick := 0

# host
var _entry := -1.0 ## time left waiting for the AI's cat to land before handing it over
var _queue := [] ## [tick, move, yaw, held]
var _done_tick := 0 ## last command simulated, returned to the guest
var _last_queued := 0
var _credit := 0
var _starved := 0
var _held := 0
var _holds := {}
var _seen := {} ## enemy id -> [hp, state]
var _poses := {} ## enemy id -> [position, yaw, clip, sends skipped]
var _awake := {}
var _world := []
var _won := false

# guest
var in_control := false
var _sent := []
var _silence := 0.0
var _spent_tick := 0
var _shown := {}
var _foes := {}
var _gas := []


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE
	process_physics_priority = 100 # after the stage


func bind(next, id: int) -> void:
	release()
	stage = next
	stage.coop = self
	number = id
	stage.tree_exiting.connect(func(): if stage == next: release())


func release() -> void:
	stage = null
	linked = false
	in_control = false
	_entry = -1
	lan.clear_states()
	lan.set_guest_timeout(30000) # a phone may take a while to load the next house


## Host: a reliable fact for the guest. Guest: a request to the host.
func send(kind: String, data: Array) -> void:
	if stage.guest:
		_request.rpc_id(1, number, kind, data)
	elif lan.get_guest():
		_fact.rpc_id(lan.get_guest(), number, kind, data)


func ask_swap() -> bool:
	return session.ask_swap()


func announce_skip(who: int) -> void:
	session.tell(3 - who, "O Jogador %d quer pular. Pule também, ou espere 5 s." % who)


# ---- host: seat ------------------------------------------------------------------------

@rpc("any_peer", "call_remote", "reliable")
func _request(id: int, kind: String, data: Array) -> void:
	if multiplayer.get_remote_sender_id() != lan.get_guest() or stage == null or stage.guest or id != number:
		return
	if kind == "ready":
		_link()
		return
	if not linked or data.is_empty() or not data[0] is String:
		return
	match kind:
		"line":
			if data.size() == 2 and data[1] is int:
				stage.dialogue.follow_line(data[0], data[1])
		"end":
			stage.dialogue.guest_ended(data[0])
		"vote":
			stage.dialogue.vote(data[0], 2)


func _link() -> void:
	if stage.finished:
		return
	linked = true
	_won = false
	_seen.clear()
	_poses.clear()
	_awake.clear()
	for enemy in stage.combat.enemies:
		_seen[enemy.net_id] = [enemy.target.hp, enemy.target.state]
	_world = stage.world.summary()
	send("state", [_snapshot()])
	stage.fx.outbox = []
	var boss = stage.combat.boss
	if boss and not boss.acted.is_connected(_boss_acted):
		boss.acted.connect(_boss_acted)
	if not stage.completed.is_connected(_completed):
		stage.completed.connect(_completed)
	_entry = 1.0


func _boss_acted(event: Dictionary) -> void:
	if linked:
		send("boss", [event])


func _completed(run: Dictionary) -> void:
	if linked:
		send("done", [run])


## AI -> P2. The cat keeps its place, health, energy and effects.
func _hand_over() -> void:
	_entry = -1
	_give_cat()
	stage.remote = true
	stage.hud.define_modo_parceira("P2")
	watch_guest()
	session.say("Jogador 2 entrou: %s." % stage.partner.sheet.name)


func _give_cat() -> void:
	_queue.clear()
	_holds.clear()
	_held = 0
	_credit = 0
	_starved = 0
	send("control", [stage.partner.id, stage.partner.cooldown])


func watch_guest() -> void:
	if stage and stage.remote:
		lan.set_guest_timeout(GUEST_TIMEOUT_MSEC)


## P2 -> AI, for a goodbye or 5 s of silence.
func guest_left() -> void:
	linked = false
	_entry = -1
	_done_tick = 0
	_last_queued = 0
	if stage == null:
		return
	stage.fx.outbox = null
	if stage.remote:
		stage.remote = false
		stage.ai.reset()
		stage.hud.define_modo_parceira("IA")
		session.say("Jogador 2 saiu. A IA cuida da %s." % stage.partner.sheet.name)


## Both agreed to trade cats.
func trade() -> bool:
	if not stage.remote or stage.locked or stage.active.down > 0 or stage.partner.down > 0:
		return false
	stage.exchange()
	stage.fx.sound("troca_personagem", stage.active.global_position)
	_give_cat()
	return true


# ---- host: commands of the other player ---------------------------------------------------

@rpc("any_peer", "call_remote", "unreliable", 5)
func _commands(bytes: PackedByteArray) -> void:
	if stage == null or stage.guest or not stage.remote or multiplayer.get_remote_sender_id() != lan.get_guest():
		return
	var count := (bytes.size() - 6) / 5
	if count < 1 or count > RESEND or bytes.size() != 6 + count * 5:
		return
	if bytes[0] != number & 255 or bytes[1] != CATS.find(stage.partner.id):
		return
	var newest := bytes.decode_u32(2)
	for i in count:
		var at := newest - count + 1 + i
		if at > _last_queued:
			_last_queued = at
			_queue.append(_unpack(bytes, 6 + i * 5, at))


## Quantized before use on both sides, so they simulate the same thing.
func _unpack(bytes: PackedByteArray, at: int, id: int) -> Array:
	var move := Vector2(bytes.decode_s8(at), bytes.decode_s8(at + 1)) / 127.0
	return [id, move.limit_length(), bytes.decode_s16(at + 2) * PI / 32767.0, bytes[at + 4]]


## Called by the stage in place of the AI.
func drive_partner(dt: float) -> void:
	var cat = stage.partner
	_credit = mini(_credit + 1, MAX_AHEAD)
	stage.fx.actor = cat
	if _queue.size() > 20:
		_queue = _queue.slice(-6)
	var turns := mini(_credit, 2 if _queue.size() > 3 else 1)
	if _queue.is_empty():
		_starved += 1
		# A short gap is made up later. A long one lets the cat stop and land.
		if _starved > MAX_AHEAD:
			_held = 0
			_holds.clear()
			stage.drive(cat, Vector2.ZERO, 0, 0, 0, _holds, dt)
	for i in turns:
		if _queue.is_empty():
			break
		var command: Array = _queue.pop_front()
		var held: int = command[3]
		stage.fx.actor = cat
		stage.drive(cat, command[1], command[2], held & ~_held, _held & ~held, _holds, dt)
		_held = held
		_done_tick = command[0]
		_credit -= 1
		_starved = 0
	stage.fx.actor = null


# ---- host: state out -------------------------------------------------------------------------

func _physics_process(dt: float) -> void:
	if stage == null or stage.guest:
		return
	tick += 1
	if not linked:
		return
	if _entry >= 0 and not stage.remote:
		_entry -= dt
		if _entry <= 0 or (stage.partner.is_on_floor() and stage.partner.action == ""):
			_hand_over()
	_send_changes()
	_send_effects()
	if tick % 2 == 0:
		_cat_states.rpc_id(lan.get_guest(), _pack_cats())
	if tick % 3 == 0:
		_send_props()
	if tick % 4 == 0:
		_send_enemies()


func _pack_cats() -> PackedByteArray:
	var out := StreamPeerBuffer.new()
	out.put_u8(number & 255)
	out.put_u32(tick)
	out.put_float(stage.elapsed)
	out.put_u32(_done_tick)
	for id in CATS:
		var cat = _cat(id)
		_put_vector(out, cat.global_position)
		for axis in 3:
			out.put_half(cat.velocity[axis])
		out.put_16(_angle(cat.rotation.y))
		out.put_u8(_clip(cat.sheet, cat.animation))
		out.put_u8(cat.casts)
		for value in [cat.hp, cat.energy, cat.zoomies, cat.down]:
			out.put_half(value)
	return out.data_array


func _send_enemies() -> void:
	var out := StreamPeerBuffer.new()
	out.put_u8(number & 255)
	out.put_u32(tick)
	var before := out.get_size()
	for enemy in stage.combat.enemies:
		_put_pose(out, enemy.net_id, enemy)
	if stage.combat.boss:
		_put_pose(out, BOSS, stage.combat.boss)
	if out.get_size() > before:
		_enemy_poses.rpc_id(lan.get_guest(), out.data_array)


## Still ones are repeated once a second, in case the last pose was lost.
func _put_pose(out: StreamPeerBuffer, id: int, enemy) -> void:
	var pose := [enemy.global_position, _angle(enemy.rotation.y), _clip(enemy.sheet, enemy.anim), 0]
	var last: Array = _poses.get(id, [])
	if last and last[3] < 15 and pose[2] == last[2] and absi(pose[1] - last[1]) < 100 and pose[0].distance_squared_to(last[0]) < 0.000004:
		last[3] += 1
		return
	_poses[id] = pose
	out.put_u16(id)
	_put_vector(out, pose[0])
	out.put_16(pose[1])
	out.put_u8(pose[2])


func _send_props() -> void:
	var out := StreamPeerBuffer.new()
	out.put_u8(number & 255)
	out.put_u32(tick)
	var before := out.get_size()
	for id in stage.world.bodies:
		var body: RigidBody3D = stage.world.bodies[id]
		if not body.freeze and not body.sleeping:
			_awake[id] = true
			out.put_u16(id)
			_put_vector(out, body.global_position)
			var turn := body.global_basis.get_rotation_quaternion()
			for value in [turn.x, turn.y, turn.z, turn.w]:
				out.put_half(value)
		elif _awake.erase(id):
			send("rest", [id, tick, body.global_position, body.global_basis.get_rotation_quaternion()])
	if out.get_size() > before:
		_prop_poses.rpc_id(lan.get_guest(), out.data_array)


func _send_changes() -> void:
	var gone := _seen.duplicate()
	for enemy in stage.combat.enemies:
		var now := [enemy.target.hp, enemy.target.state]
		gone.erase(enemy.net_id)
		if not _seen.has(enemy.net_id):
			send("spawn", [enemy.net_id, enemy.sheet.id, enemy.global_position])
		if _seen.get(enemy.net_id) != now:
			_seen[enemy.net_id] = now
			send("enemy", [enemy.net_id] + now)
	for id in gone:
		_seen.erase(id)
		_poses.erase(id)
		send("dead", [id])
	var world: Array = stage.world.summary()
	if world != _world:
		_world = world
		send("world", world)
	if stage.finished and not _won:
		_won = true
		send("win", [])


func _send_effects() -> void:
	if stage.fx.outbox.is_empty():
		return
	var list := []
	for entry in stage.fx.outbox:
		if entry.size() == 5:
			if not is_instance_valid(entry[1]):
				continue
			entry = [entry[0], entry[1].global_transform, entry[2].id if entry[3] else "", entry[4]]
		if entry[0] == "dueto_sonico": # The one moment both must see and hear.
			send("effects", [[entry]])
		else:
			list.append(entry)
	stage.fx.outbox.clear()
	for start in range(0, list.size(), 6): # stays under one network packet
		_effects.rpc_id(lan.get_guest(), number, list.slice(start, start + 6))


func _snapshot() -> Dictionary:
	var state := {"elapsed": stage.elapsed, "locked": stage.locked, "world": _world, "enemies": [], "props": [],
		"cats": [], "gas": [], "scene": [], "boss": {}}
	for id in CATS:
		var cat = _cat(id)
		state.cats.append([cat.global_position, cat.rotation.y, cat.hp, cat.energy, cat.zoomies, cat.down])
	for enemy in stage.combat.enemies:
		state.enemies.append([enemy.net_id, enemy.sheet.id, enemy.global_position, enemy.rotation.y, enemy.target.hp, enemy.target.state])
	for id in stage.world.bodies:
		var body: RigidBody3D = stage.world.bodies[id]
		if not body.freeze:
			state.props.append([id, body.global_position, body.global_basis.get_rotation_quaternion()])
	for cloud in stage.combat.clouds:
		state.gas.append([cloud.pos, cloud.radius])
	var box = stage.dialogue.box
	if box.esta_tocando() and box.modo == "cutscene":
		state.scene = [box._id, box._indice]
	var boss = stage.combat.boss
	if boss:
		state.boss = {"phase": boss.machine.get_phase(), "stage": boss.machine.get_stage(), "state": boss.machine.get_state(),
			"hp": boss.machine.get_total_hp(), "hits": boss.machine.get_target().hits, "presenting": boss.presenting,
			"position": boss.global_position}
	return state


# ---- guest: state in ----------------------------------------------------------------------------

@rpc("authority", "call_remote", "reliable")
func _fact(id: int, kind: String, data: Array) -> void:
	if stage == null or not stage.guest or id != number or (not linked and kind != "state"):
		return
	match kind:
		"state":
			_restore(data[0])
		"control":
			_take_control(data[0], data[1])
		"enemy":
			if _foes.has(data[0]):
				_foes[data[0]].mirror_state(data[1], data[2])
		"spawn":
			_spawn(data[0], data[1], data[2])
		"dead":
			_remove(data[0], true)
		"world":
			stage.world.mirror(data)
		"rest":
			_place(data[0], data[1] / 60.0, data[2], data[3])
		"effects":
			_play(data[0])
		"boss":
			stage.combat.boss._event(data[0])
		"bark":
			stage.dialogue.box.toca_bark(data[0], data[1])
		"scene":
			stage.dialogue.show_scene(data[0], data[1])
		"line":
			stage.dialogue.follow_line(data[0], data[1])
		"finish":
			stage.dialogue.finish(data[0])
		"win":
			stage.win()
		"done":
			session.finish_stage(data[0])


func _restore(state: Dictionary) -> void:
	lan.clear_states()
	_foes.clear()
	_shown.clear()
	_gas.clear()
	_sent.clear()
	_silence = 0
	in_control = false
	stage.elapsed = state.elapsed
	stage.hud.define_modo_parceira("P1")
	for i in CATS.size():
		var cat = _cat(CATS[i])
		var data: Array = state.cats[i]
		cat.global_position = data[0]
		cat.rotation.y = data[1]
		cat.hp = data[2]
		cat.energy = data[3]
		cat.mirror_zoomies(data[4])
		cat.down = data[5]
		cat.reset_physics_interpolation()
	var alive := {}
	for data in state.enemies:
		alive[data[0]] = data
	for enemy in stage.combat.enemies.duplicate():
		_foes[enemy.net_id] = enemy
		if not alive.has(enemy.net_id):
			_remove(enemy.net_id, false)
	for id in alive:
		var data: Array = alive[id]
		if not _foes.has(id):
			_spawn(id, data[1], data[2])
		_foes[id].mirror_state(data[4], data[5])
		_foes[id].global_position = data[2]
		_foes[id].rotation.y = data[3]
		_foes[id].reset_physics_interpolation()
	stage.hud.define_baratas(stage.combat.enemies.size())
	stage.world.mirror(state.world)
	for data in state.props:
		if not stage.world.bodies.has(data[0]): # bottle caps thrown by the boss
			stage.world._body_serial = data[0]
			stage.combat.boss._cap(data[1])
		stage.world.bodies[data[0]].global_transform = Transform3D(Basis(data[2]), data[1])
		stage.world.bodies[data[0]].reset_physics_interpolation()
	for data in state.gas:
		_play([["nuvem_toxica", Transform3D(Basis.IDENTITY, data[0]), "", {"raio": data[1]}]])
	linked = true
	if state.boss:
		_restore_boss(state.boss)
	if state.scene:
		stage.dialogue.show_scene(state.scene[0], "cutscene", state.scene[1])
	elif not state.locked:
		stage.freeze_controls(false)


func _restore_boss(state: Dictionary) -> void:
	var boss = stage.combat.boss
	boss.global_position = state.position
	if state.presenting:
		boss.present()
	if state.phase in ["idle", "intro"]:
		return
	boss.stance = state.state
	boss.parts(state.state, state.stage)
	boss.bar.mostra_barra(0)
	boss.bar.define_vida(state.hp)
	boss.bar.define_defesa(state.state)
	for key in state.hits:
		boss.bar.define_golpes(key, state.hits[key])


func _take_control(id: String, cooldown: Dictionary) -> void:
	lan.clear_states()
	_sent.clear()
	stage._holds.clear()
	if stage.active.id != id:
		stage.exchange()
	stage.active.cooldown = cooldown
	stage._focus()
	in_control = true


func _spawn(id: int, enemy_id: String, pos: Vector3) -> void:
	var enemy = stage.combat.spawn(enemy_id, pos)
	enemy.net_id = id
	_foes[id] = enemy


func _remove(id: int, dies: bool) -> void:
	var enemy = _foes.get(id)
	if enemy == null:
		return
	_foes.erase(id)
	lan.forget_state(ENEMY_KEY + id)
	stage.combat.enemies.erase(enemy)
	if dies:
		enemy.fade()
	else:
		enemy.queue_free()
	if not stage.combat.boss:
		stage.hud.define_baratas(stage.combat.enemies.size())


func _header(bytes: PackedByteArray) -> StreamPeerBuffer:
	if not linked or stage == null or not stage.guest or bytes[0] != number & 255:
		return null
	var stream := StreamPeerBuffer.new()
	stream.data_array = bytes
	stream.seek(1)
	return stream


@rpc("authority", "call_remote", "unreliable_ordered", 1)
func _cat_states(bytes: PackedByteArray) -> void:
	var stream := _header(bytes)
	if stream == null:
		return
	_silence = 0
	var time := stream.get_u32() / 60.0
	lan.sync_clock(time)
	stage.elapsed = stream.get_float()
	var answered := stream.get_u32()
	for i in CATS.size():
		var cat = _cat(CATS[i])
		var pos := _get_vector(stream)
		var speed := Vector3(stream.get_half(), stream.get_half(), stream.get_half())
		var yaw := stream.get_16() * PI / 32767.0
		var clip := stream.get_u8()
		var casts := stream.get_u8()
		var hp := stream.get_half()
		var energy := stream.get_half()
		var zoomies := stream.get_half()
		var down := stream.get_half()
		if in_control and cat == stage.active:
			var woke: bool = down <= 0 and cat.down > 0
			if lan.reconcile(answered, pos) == 2 or woke:
				cat.global_position = pos
				cat.velocity = speed
				cat.reset_physics_interpolation()
			if answered >= _spent_tick:
				cat.energy = energy
			if down > 0 and cat.down <= 0:
				cat.action = ""
				cat.animation.play("faint")
			elif down <= 0 and hp < cat.hp - 0.05:
				cat.animation.play("hurt", 0.05)
		else:
			lan.push_state(i, time, pos, Quaternion(Vector3.UP, yaw))
			cat.velocity = speed
			cat.energy = energy
			if clip < 255 and _shown.get(cat) != [clip, casts]:
				_shown[cat] = [clip, casts]
				cat.animation.stop(true)
				cat.animation.play(cat.sheet.animation_clips[clip], 0.085)
		cat.hp = hp
		cat.down = down
		cat.mirror_zoomies(zoomies)


@rpc("authority", "call_remote", "unreliable_ordered", 2)
func _enemy_poses(bytes: PackedByteArray) -> void:
	var stream := _header(bytes)
	if stream == null:
		return
	var time := stream.get_u32() / 60.0
	while stream.get_available_bytes() > 0:
		var id := stream.get_u16()
		var pos := _get_vector(stream)
		var yaw := stream.get_16() * PI / 32767.0
		var clip := stream.get_u8()
		var enemy = stage.combat.boss if id == BOSS else _foes.get(id)
		if enemy == null:
			continue
		lan.push_state(ENEMY_KEY + id, time, pos, Quaternion(Vector3.UP, yaw))
		if clip < 255:
			enemy.set_meta("clip", enemy.sheet.animation_clips[clip])


@rpc("authority", "call_remote", "unreliable_ordered", 3)
func _prop_poses(bytes: PackedByteArray) -> void:
	var stream := _header(bytes)
	if stream == null:
		return
	var time := stream.get_u32() / 60.0
	while stream.get_available_bytes() > 0:
		var id := stream.get_u16()
		var pos := _get_vector(stream)
		_place(id, time, pos, Quaternion(stream.get_half(), stream.get_half(), stream.get_half(), stream.get_half()).normalized())


func _place(id: int, time: float, pos: Vector3, turn: Quaternion) -> void:
	if stage.world.bodies.has(id):
		if not lan.has_state(PROP_KEY + id): # Starts from where it was standing.
			var body: RigidBody3D = stage.world.bodies[id]
			lan.push_state(PROP_KEY + id, time - 0.05, body.global_position, body.global_basis.get_rotation_quaternion())
		lan.push_state(PROP_KEY + id, time, pos, turn)


@rpc("authority", "call_remote", "unreliable", 4)
func _effects(id: int, list: Array) -> void:
	if linked and stage and stage.guest and id == number:
		_play(list)


func _play(list: Array) -> void:
	for entry in list:
		if entry.size() == 2:
			stage.fx.sound(entry[0], entry[1])
			continue
		var holder: Node3D = _cat(entry[2]) if entry[2] else stage
		var node: Node3D = stage.fx.effect(entry[0], holder, entry[2] != "", entry[3])
		if not entry[2]:
			node.global_transform = entry[1]
		if entry[0] == "nuvem_toxica":
			_gas.append(node)
		elif entry[0] == "dueto_sonico": # It blows the gas away.
			for gas in _gas:
				if is_instance_valid(gas) and gas.global_position.distance_to(node.global_position) <= stage.spec.status_effects.dueto_sonico.radius_m:
					gas.stop()
			_gas = _gas.filter(func(gas): return is_instance_valid(gas))


# ---- guest: every tick ------------------------------------------------------------------------------

## Called by the stage in place of its own simulation.
func mirror(dt: float) -> void:
	if _silence <= SILENCE_S and _silence + dt > SILENCE_S:
		session.say("Esperando o Jogador 1…")
	_silence += dt
	if _silence > SILENCE_S:
		return
	lan.advance_clock(dt)
	stage.elapsed += dt
	if in_control:
		_predict(dt)
	for i in CATS.size():
		var cat = _cat(CATS[i])
		if lan.has_state(i) and not (in_control and cat == stage.active):
			cat.global_transform = lan.sample_state(i)
	for id in _foes:
		if lan.has_state(ENEMY_KEY + id):
			_foes[id].mirror(lan.sample_state(ENEMY_KEY + id), _foes[id].get_meta("clip", "idle"))
	var boss = stage.combat.boss
	if boss and lan.has_state(ENEMY_KEY + BOSS):
		boss.global_transform = lan.sample_state(ENEMY_KEY + BOSS)
		boss.play(boss.get_meta("clip", "idle"))
	for id in stage.world.bodies:
		if lan.has_state(PROP_KEY + id):
			stage.world.bodies[id].global_transform = lan.sample_state(PROP_KEY + id)


func _predict(dt: float) -> void:
	var cat = stage.active
	var held := 0
	for key in stage.BITS:
		held |= stage.BITS[key] if Input.is_action_pressed(key) or Input.is_action_just_pressed(key) else 0
	if Input.is_action_just_pressed("swap"):
		stage.swap()
	tick += 1
	var move: Vector2 = stage.read_move() * 127.0
	var bytes := PackedByteArray()
	bytes.resize(5)
	bytes.encode_s8(0, roundi(move.x))
	bytes.encode_s8(1, roundi(move.y))
	bytes.encode_s16(2, _angle(stage.rig.yaw))
	bytes[4] = held
	var before: int = _sent.back()[4] if _sent else 0
	_sent.append(bytes)
	if _sent.size() > RESEND:
		_sent.pop_front()
	var packet := PackedByteArray([number & 255, CATS.find(cat.id), 0, 0, 0, 0])
	packet.encode_u32(2, tick)
	for sent in _sent:
		packet.append_array(sent)
	_commands.rpc_id(1, packet)

	var command := _unpack(bytes, 0, tick)
	var casts: int = cat.casts
	cat.global_position += lan.take_correction(dt)
	stage.drive(cat, command[1], command[2], held & ~before, before & ~held, stage._holds, dt)
	if cat.casts != casts:
		_spent_tick = tick
	lan.remember(tick, cat.global_position)


# ---- wire helpers ---------------------------------------------------------------------------------------

func _cat(id: String):
	return stage.active if stage.active.id == id else stage.partner


func _angle(value: float) -> int:
	return roundi(wrapf(value, -PI, PI) / PI * 32767.0)


func _clip(sheet: Dictionary, player: AnimationPlayer) -> int:
	return sheet.animation_clips.find(player.current_animation) & 255


func _put_vector(out: StreamPeerBuffer, value: Vector3) -> void:
	for axis in 3:
		out.put_float(value[axis])


func _get_vector(stream: StreamPeerBuffer) -> Vector3:
	return Vector3(stream.get_float(), stream.get_float(), stream.get_float())
