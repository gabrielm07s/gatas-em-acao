#!/usr/bin/env python
"""Reproducible checkout of godot-cpp plus the engine API dump. Run once before scons."""
import os
import shutil
import subprocess
import sys

COMMIT = "7d69bf214ce5f4bd2a75ce9047f606bdd536e679"  # validated against Godot 4.8.stable
URL = "https://github.com/godotengine/godot-cpp.git"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "godot-cpp")


def run(*cmd, cwd=HERE):
    subprocess.run(cmd, cwd=cwd, check=True)


if not os.path.isdir(os.path.join(REPO, ".git")):
    run("git", "init", "-q", REPO)
    run("git", "remote", "add", "origin", URL, cwd=REPO)
    run("git", "fetch", "-q", "--depth", "1", "origin", COMMIT, cwd=REPO)
run("git", "checkout", "-q", "--detach", COMMIT, cwd=REPO)

godot = os.environ.get("GODOT") or shutil.which("godot_console") or shutil.which("godot")
if not godot:
    sys.exit("godot_console not found: add it to PATH or set GODOT")
run(godot, "--headless", "--dump-extension-api")
if not os.path.isfile(os.path.join(HERE, "extension_api.json")):
    sys.exit("extension_api.json was not generated")
print("godot-cpp at " + COMMIT + ", extension_api.json ready")
