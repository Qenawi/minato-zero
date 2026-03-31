import json
import os
import sys
import platform


def load_ioc_list(filepath=None):
    if filepath is None:
        filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ioc.json")

    if not os.path.isfile(filepath):
        print(f"Error: IOC file not found: {filepath}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(filepath, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in IOC file: {e}", file=sys.stderr)
        sys.exit(1)

    return data.get("indicators", [])


def get_current_platform():
    system = platform.system().lower()
    if system == "darwin":
        return "darwin"
    elif system == "linux":
        return "linux"
    elif system == "windows":
        return "windows"
    return "unknown"


def check_iocs(indicators=None):
    if indicators is None:
        indicators = load_ioc_list()

    current_platform = get_current_platform()
    found = []

    for ioc in indicators:
        ioc_platform = ioc.get("platform", "all")
        if ioc_platform != "all" and ioc_platform != current_platform:
            continue

        path = os.path.expanduser(ioc["path"])
        if os.path.exists(path):
            found.append({
                "path": path,
                "description": ioc.get("description", "Unknown indicator"),
                "severity": ioc.get("severity", "medium"),
            })

    return found
