import os
import sys


USE_COLOR = sys.stdout.isatty()

# Brew-style color palette
COLORS = {
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "reset": "\033[0m",
    "bold_red": "\033[1;31m",
    "bold_green": "\033[1;32m",
    "bold_yellow": "\033[1;33m",
    "bold_blue": "\033[1;34m",
    "bold_cyan": "\033[1;36m",
    "bold_white": "\033[1;37m",
}


def _c(text, color):
    if not USE_COLOR:
        return text
    return f"{COLORS.get(color, '')}{text}{COLORS['reset']}"


def _arrow(text, color="bold_blue"):
    """Brew-style ==> header"""
    return f"{_c('==>', color)} {_c(text, 'bold_white')}"


def _check(text):
    """Green checkmark line"""
    return f"  {_c('✔', 'bold_green')} {text}"


def _cross(text):
    """Red cross line"""
    return f"  {_c('✘', 'bold_red')} {text}"


def _warn(text):
    """Yellow warning line"""
    return f"  {_c('⚠', 'bold_yellow')} {text}"


def _info(text):
    """Cyan info line"""
    return f"  {_c('ℹ', 'bold_cyan')} {text}"


def _bullet(text):
    """Dim bullet line"""
    return f"  {_c('→', 'dim')} {text}"


def print_report(results, blacklist):
    if not results:
        print()
        print(_warn("No npm projects found."))
        print()
        return 0

    flagged_projects = []
    total_flagged = 0

    print()
    print(_arrow("Dependency Scan Report"))
    print()

    from blacklist import check_dependencies
    for r in results:
        flags = check_dependencies(r["all_deps"], blacklist)
        flag_count = len(flags)
        total_flagged += flag_count

        label = _project_label(r)
        dep_info = _c(f"{r['total_dep_count']} deps", "dim")

        if flag_count > 0:
            flagged_projects.append((r, flags))
            print(_cross(f"{_c(label, 'bold_white')}  {dep_info}  {_c(f'{flag_count} flagged', 'bold_red')}"))
        else:
            print(_check(f"{_c(label, 'bold_white')}  {dep_info}"))

    # Summary
    print()
    clean_count = len(results) - len(flagged_projects)
    parts = [f"{_c(str(len(results)), 'bold_white')} project(s) scanned"]
    if clean_count > 0:
        parts.append(f"{_c(str(clean_count), 'bold_green')} clean")
    if flagged_projects:
        parts.append(f"{_c(str(len(flagged_projects)), 'bold_red')} flagged")
    print(_info(" · ".join(parts)))

    # Detailed flagged section
    if flagged_projects:
        print()
        print(_arrow("Flagged Dependencies", "bold_red"))
        print()
        for r, flags in flagged_projects:
            print(f"  {_c(_project_label(r), 'bold_white')}:")
            for f in flags:
                print(f"    {_c('●', 'red')} {_c(f['name'], 'bold_yellow')}  {_c('—', 'dim')}  {_c(f['reason'], 'white')}")
            print()

    return total_flagged


def print_ioc_report(ioc_results):
    print()
    print(_arrow("IOC System Check"))
    print()

    if not ioc_results:
        print(_check(f"No indicators of compromise found  {_c('— system looks clean', 'dim')}"))
        print()
        return 0

    print(_cross(f"{_c(str(len(ioc_results)), 'bold_red')} indicator(s) of compromise found!"))
    print()

    severity_icons = {
        "high": ("bold_red", "✘"),
        "medium": ("bold_yellow", "⚠"),
        "low": ("bold_cyan", "ℹ"),
    }

    for ioc in ioc_results:
        sev = ioc["severity"]
        color, icon = severity_icons.get(sev, ("bold_yellow", "⚠"))
        tag = _c(f"[{sev.upper()}]", color)
        print(f"  {_c(icon, color)} {tag} {_c(ioc['path'], 'bold_white')}")
        print(f"         {_c(ioc['description'], 'white')}")
        print()

    return len(ioc_results)


def _project_label(r):
    path = r["path"]
    name = r["name"]
    if name and name != os.path.basename(path):
        return f"{name} {_c(path, 'dim')}"
    return path
