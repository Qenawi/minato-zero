import json
import os
import sys


def load_blacklist(filepath=None):
    if filepath is None:
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blacklist.json")

    if not os.path.isfile(filepath):
        print(f"Error: Blacklist file not found: {filepath}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(filepath, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in blacklist file: {e}", file=sys.stderr)
        sys.exit(1)

    packages = data.get("packages", {})
    if not isinstance(packages, dict):
        print("Error: 'packages' must be a dict in blacklist.json", file=sys.stderr)
        sys.exit(1)

    return packages


def check_dependencies(deps, blacklist):
    flagged = []
    for name in sorted(deps):
        if name in blacklist:
            flagged.append({"name": name, "reason": blacklist[name]})
    return flagged
