"""Importa v2/game/audio num projeto Godot temporário e confere tudo. Não toca no projeto real.

Uso: python v2/assets_src/audio/validate_godot.py [caminho do godot_console]
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AUDIO = Path(__file__).resolve().parents[2] / "game" / "audio"

CHECK = """extends SceneTree

func _init():
	var errors := 0
	var layout = load("res://audio/default_bus_layout.tres")
	AudioServer.set_bus_layout(layout)
	var buses := []
	for i in AudioServer.bus_count:
		buses.append(AudioServer.get_bus_name(i))
	if buses != ["Master", "SFX", "Ambience", "UI", "Voice"]:
		printerr("buses errados: ", buses)
		errors += 1
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://audio/sfx_manifest.json"))
	var count := 0
	for id in manifest.events:
		var event = manifest.events[id]
		if not buses.has(event.bus):
			printerr(id, ": bus desconhecido ", event.bus)
			errors += 1
		for path in event.files:
			var stream = load(path) as AudioStreamWAV
			count += 1
			if stream == null or stream.get_length() <= 0.0:
				printerr(path, ": não carregou")
				errors += 1
			elif (stream.loop_mode == AudioStreamWAV.LOOP_FORWARD) != event.loop:
				printerr(path, ": loop_mode ", stream.loop_mode)
				errors += 1
	print("CHECK: %d streams, buses %s, %d erros" % [count, buses, errors])
	quit(1 if errors or count == 0 else 0)
"""


def main():
    godot = (sys.argv[1] if len(sys.argv) > 1 else
             shutil.which("godot_console") or shutil.which("godot_console.cmd"))
    assert godot, "passe o caminho do godot_console como argumento"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(AUDIO, root / "audio", ignore=shutil.ignore_patterns("*.import"))
        (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        (root / "check.gd").write_text(CHECK, encoding="utf-8")
        for step in (["--import"], ["--script", "res://check.gd"]):
            run = subprocess.run([godot, "--headless", "--path", tmp, *step],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
            log = run.stdout + run.stderr
            bad = [line for line in log.splitlines() if "ERROR" in line or "WARNING" in line or line.startswith("CHECK")]
            print(f"godot {step[0]}: exit {run.returncode}", *bad, sep="\n")
            if run.returncode or "ERROR" in log:
                sys.exit(log)
        imported = len(list((root / "audio").rglob("*.wav.import")))
        total = len(list((root / "audio").rglob("*.wav")))
        assert imported == total, f"{imported}/{total} importados"
        print(f"{imported}/{total} WAV importados")


if __name__ == "__main__":
    main()
