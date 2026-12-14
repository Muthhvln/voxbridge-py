#!/usr/bin/env bash
cd "$HOME/project/voxbridge-py" || exit 1
exec nix-shell --run "source .venv/bin/activate && python main.py"
