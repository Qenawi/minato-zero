import json
import os
import subprocess
import sys

PRUNE_DIRS = {"node_modules", ".git", ".svn", ".hg", "__pycache__", ".cache"}


def find_npm_projects(root_path):
    projects = []
    root_path = os.path.abspath(root_path)

    if not os.path.isdir(root_path):
        print(f"Error: Directory not found: {root_path}", file=sys.stderr)
        return projects

    for dirpath, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if d not in PRUNE_DIRS]
        if "package.json" in files:
            projects.append(dirpath)

    return projects


def get_global_modules_path():
    try:
        result = subprocess.run(
            ["npm", "root", "-g"],
            capture_output=True, text=True, timeout=15,
            stdin=subprocess.DEVNULL
        )
        if result.returncode == 0 and result.stdout.strip():
            path = result.stdout.strip()
            if os.path.isdir(path):
                return path
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    try:
        result = subprocess.run(
            ["npm", "prefix", "-g"],
            capture_output=True, text=True, timeout=15,
            stdin=subprocess.DEVNULL
        )
        if result.returncode == 0 and result.stdout.strip():
            path = os.path.join(result.stdout.strip(), "lib", "node_modules")
            if os.path.isdir(path):
                return path
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    print("Error: Could not find global npm modules. Is npm installed?", file=sys.stderr)
    sys.exit(1)


def _package_name_from_lockfile_path(pkg_path):
    parts = pkg_path.split("node_modules/")
    if len(parts) < 2:
        return None
    last = parts[-1]
    segments = last.rstrip("/").split("/")
    if not segments or not segments[0]:
        return None
    if segments[0].startswith("@") and len(segments) >= 2:
        return f"{segments[0]}/{segments[1]}"
    return segments[0]


def extract_deps_from_lockfile(project_path):
    lockfile = os.path.join(project_path, "package-lock.json")
    if not os.path.isfile(lockfile):
        return None

    try:
        with open(lockfile, "r") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None

    deps = set()
    version = data.get("lockfileVersion", 1)

    if version >= 2 and "packages" in data:
        for pkg_path in data["packages"]:
            if not pkg_path:
                continue
            name = _package_name_from_lockfile_path(pkg_path)
            if name:
                deps.add(name)
    elif "dependencies" in data:
        _collect_v1_deps(data["dependencies"], deps)

    return deps


def _collect_v1_deps(dep_dict, result):
    for name, info in dep_dict.items():
        result.add(name)
        if isinstance(info, dict) and "dependencies" in info:
            _collect_v1_deps(info["dependencies"], result)


def extract_deps_from_node_modules(project_path):
    nm_path = os.path.join(project_path, "node_modules")
    if not os.path.isdir(nm_path):
        return None

    deps = set()
    _walk_node_modules(nm_path, deps)
    return deps


def _walk_node_modules(nm_path, deps):
    try:
        entries = os.listdir(nm_path)
    except OSError:
        return

    for entry in entries:
        if entry.startswith("."):
            continue
        full = os.path.join(nm_path, entry)
        if not os.path.isdir(full):
            continue

        if entry.startswith("@"):
            try:
                scoped = os.listdir(full)
            except OSError:
                continue
            for sub in scoped:
                sub_full = os.path.join(full, sub)
                if os.path.isdir(sub_full) and os.path.isfile(os.path.join(sub_full, "package.json")):
                    deps.add(f"{entry}/{sub}")
                    nested = os.path.join(sub_full, "node_modules")
                    if os.path.isdir(nested):
                        _walk_node_modules(nested, deps)
        else:
            if os.path.isfile(os.path.join(full, "package.json")):
                deps.add(entry)
            nested = os.path.join(full, "node_modules")
            if os.path.isdir(nested):
                _walk_node_modules(nested, deps)


def scan_project(project_path):
    project_path = os.path.abspath(project_path)
    pkg_json = os.path.join(project_path, "package.json")

    name = os.path.basename(project_path)
    direct_count = 0

    try:
        with open(pkg_json, "r") as f:
            pkg = json.load(f)
        name = pkg.get("name", name)
        direct_deps = pkg.get("dependencies", {})
        dev_deps = pkg.get("devDependencies", {})
        direct_count = len(direct_deps) + len(dev_deps)
    except (json.JSONDecodeError, OSError):
        pass

    all_deps = extract_deps_from_lockfile(project_path)
    source = "lockfile"

    if all_deps is None:
        all_deps = extract_deps_from_node_modules(project_path)
        source = "node_modules"

    if all_deps is None:
        all_deps = set()
        source = "package.json"
        try:
            with open(pkg_json, "r") as f:
                pkg = json.load(f)
            for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                section = pkg.get(key, {})
                if isinstance(section, dict):
                    all_deps.update(section.keys())
        except (json.JSONDecodeError, OSError):
            pass

    return {
        "path": project_path,
        "name": name,
        "direct_dep_count": direct_count,
        "total_dep_count": len(all_deps),
        "all_deps": all_deps,
        "source": source,
    }


def scan_global():
    gpath = get_global_modules_path()
    results = []

    try:
        entries = os.listdir(gpath)
    except OSError:
        return results

    for entry in entries:
        if entry.startswith("."):
            continue
        full = os.path.join(gpath, entry)
        if not os.path.isdir(full):
            continue

        if entry.startswith("@"):
            try:
                scoped = os.listdir(full)
            except OSError:
                continue
            for sub in scoped:
                sub_full = os.path.join(full, sub)
                if os.path.isdir(sub_full) and os.path.isfile(os.path.join(sub_full, "package.json")):
                    result = scan_project(sub_full)
                    result["name"] = f"{entry}/{sub}"
                    results.append(result)
        else:
            if os.path.isfile(os.path.join(full, "package.json")):
                results.append(scan_project(full))

    return results
