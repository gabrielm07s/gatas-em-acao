#!/usr/bin/env python
"""Co-op over the real network stack: separate headless Godot 4.8 processes on this PC.

    python v2/game/tests/test_d3_coop_lan.py            all scenarios
    python v2/game/tests/test_d3_coop_lan.py campaign   one of them
"""
import os
import random
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

GAME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SCENARIOS = {
    # campaign: discovery, refusal, lobby, hit, duet, killed guest -> AI, new guest -> P2, results
    "campaign": ["host", "refused", "guest", "second"],
    # boss: cutscene, votes to skip, three stages and defeat seen by the guest
    "boss": ["boss_host", "boss_guest"],
    # cycles: in and out ten times, same stage (MULTIPLAYER_SYNC 8.3)
    "cycles": ["cycle_host", "cycle_guest"],
    # busy: the host freezes for 6.5 s, longer than one attempt to connect
    "busy": ["busy_host", "busy_guest"],
    # lag: the guest plays through a proxy with 100 ms and 3% of loss (MULTIPLAYER_SYNC 8.5)
    "lag": ["lag_host", "lag_guest"],
}


def find_godot():
    exe = os.environ.get("GODOT") or shutil.which("godot_console") or shutil.which("godot")
    if not exe:
        sys.exit("godot_console not found: add it to PATH or set GODOT")
    # The winget .cmd wrapper would survive the kill: use the .exe next to it.
    if exe.lower().endswith(".cmd"):
        folder = os.path.dirname(exe)
        exe = next(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith("_win64.exe"))
    return exe


def bad_network(folder, alive, port=24569, delay=0.05, loss=0.03):
    """UDP relay: `delay` each way, `loss` of the packets gone."""
    while not os.path.exists(folder + "/room"):
        if not alive():
            return
        time.sleep(0.05)
    with open(folder + "/room", encoding="utf-8") as f:
        host = ("127.0.0.1", int(re.search(r'"port": (\d+)', f.read())[1]))
    dice = random.Random(3)
    front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    front.bind(("127.0.0.1", port))
    back = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    back.bind(("127.0.0.1", 0))
    guest, line = None, []
    with open(folder + "/proxy", "w") as f:
        f.write("{}")
    while alive():
        for sock in select.select([front, back], [], [], 0.002)[0]:
            try:
                data, sender = sock.recvfrom(4096)
            except ConnectionError:
                continue
            if sock is front:
                guest = sender
            if dice.random() >= loss:
                line.append((time.perf_counter() + delay, sock is front, data))
        while line and line[0][0] <= time.perf_counter():
            _, to_host, data = line.pop(0)
            if to_host:
                back.sendto(data, host)
            elif guest:
                front.sendto(data, guest)
    front.close()
    back.close()


def run(name, godot, limit=150):
    folder = tempfile.mkdtemp(prefix="gatas_d3_").replace("\\", "/")
    logs, procs, readers = {}, {}, []
    for role in SCENARIOS[name]:
        procs[role] = subprocess.Popen(
            [godot, "--headless", "--path", GAME, "-s", "res://tests/test_d3_coop.gd", "--", "role=" + role, "dir=" + folder],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        logs[role] = []
        reader = threading.Thread(target=lambda r=role: logs[r].extend(iter(procs[r].stdout.readline, b"")), daemon=True)
        reader.start()
        readers.append(reader)
    if name == "lag":
        alive = lambda: any(p.poll() is None for p in procs.values())
        threading.Thread(target=bad_network, args=(folder, alive), daemon=True).start()
    killed = set()
    start = time.time()
    while any(p.poll() is None for p in procs.values()) and time.time() - start < limit:
        if "guest" in procs and "guest" not in killed and os.path.exists(folder + "/kill_me"):
            procs["guest"].kill()  # no goodbye packet: same as losing the Wi-Fi
            killed.add("guest")
        time.sleep(0.05)
    failures = 0
    for role, proc in procs.items():
        if proc.poll() is None:
            proc.kill()
            print("FAIL [%s] still running after %d s" % (role, limit))
            failures += 1
    for reader in readers:
        reader.join(5)
    report = []
    for role, lines in logs.items():
        text = b"".join(lines).decode("utf-8", "replace")
        report.append("\n".join(l for l in text.splitlines() if re.match(r"ok |FAIL|RESULT|ERRORS|SCRIPT ERROR|ERROR|\s+at:", l)))
        result = re.search(r"RESULT \[\w+\] (\d+) verificações, (\d+) falhas", text)
        if not result or int(result[2]) or (role not in killed and procs[role].returncode != 0) or "SCRIPT ERROR" in text:
            failures += 1
            report.append("FAIL [%s] exit %s" % (role, procs[role].returncode))
    report.append("%s: %s in %.0f s" % (name, "OK" if not failures else "FAIL", time.time() - start))
    print("\n".join(report), flush=True)
    shutil.rmtree(folder, ignore_errors=True)
    return failures


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    exe = find_godot()
    with ThreadPoolExecutor() as pool:  # each scenario has its own room
        results = list(pool.map(lambda name: run(name, exe), sys.argv[1:] or SCENARIOS))
    sys.exit(1 if sum(results) else 0)
