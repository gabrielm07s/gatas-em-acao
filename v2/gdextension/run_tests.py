#!/usr/bin/env python
"""Runs v2/game/tests/test_gdext.gd headless. Creates a throwaway project.godot if there is none."""
import os
import shutil
import subprocess
import sys

GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game")
project = os.path.join(GAME, "project.godot")
cache = os.path.join(GAME, ".godot")
made_project = not os.path.exists(project)
had_cache = os.path.exists(cache)

godot = os.environ.get("GODOT") or shutil.which("godot_console") or shutil.which("godot")
if not godot:
    sys.exit("godot_console not found: add it to PATH or set GODOT")

if made_project:
    with open(project, "w", encoding="utf-8") as f:
        f.write('config_version=5\n\n[application]\nconfig/name="gatas_gdext_test"\n')
try:
    code = subprocess.run([godot, "--headless", "--path", GAME, "--script", "res://tests/test_gdext.gd"]).returncode
finally:
    if made_project:
        os.remove(project)
        if not had_cache:
            shutil.rmtree(cache, ignore_errors=True)
sys.exit(code)
