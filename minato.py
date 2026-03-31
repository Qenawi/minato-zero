#!/usr/bin/env python3
"""
Minato — npm Dependency Red-Flag Scanner

Scans npm projects for known-bad dependencies using a custom blacklist.
"""

import argparse
import sys

from blacklist import load_blacklist, check_dependencies
from scanner import find_npm_projects, scan_project, scan_global
from reporter import print_report, print_ioc_report, _c, _arrow, _info, _bullet, USE_COLOR
from ioc_checker import load_ioc_list, check_iocs


BANNER_ART = r"""
   __  __ _             _
  |  \/  (_)_ __   __ _| |_ ___
  | |\/| | | '_ \ / _` | __/ _ \
  | |  | | | | | | (_| | || (_) |
  |_|  |_|_|_| |_|\__,_|\__\___/
"""


def main():
    parser = argparse.ArgumentParser(
        prog="minato",
        description="Scan npm dependencies for red-flag libraries."
    )
    subparsers = parser.add_subparsers(dest="command")

    # scan command
    scan_parser = subparsers.add_parser("scan", help="Scan for flagged dependencies")
    scan_parser.add_argument(
        "path", nargs="?", default=".",
        help="Directory to scan for npm projects (default: current directory)"
    )
    scan_parser.add_argument(
        "-g", "--global", dest="scan_global", action="store_true",
        help="Scan globally installed npm modules"
    )
    scan_parser.add_argument(
        "-b", "--blacklist", default=None,
        help="Path to custom blacklist.json file"
    )
    scan_parser.add_argument(
        "--ioc", action="store_true",
        help="Check for indicators of compromise on this machine"
    )
    scan_parser.add_argument(
        "--ioc-file", default=None,
        help="Path to custom ioc.json file"
    )

    args = parser.parse_args()

    if not args.command:
        print(_c(BANNER_ART, "bold_cyan"))
        print(f"  {_c('npm dependency red-flag scanner', 'dim')}")
        print()
        parser.print_help()
        sys.exit(0)

    if args.command == "scan":
        run_scan(args)


def run_scan(args):
    print(_c(BANNER_ART, "bold_cyan"))
    print(f"  {_c('npm dependency red-flag scanner', 'dim')}")
    print()

    # Load blacklist
    bl = load_blacklist(args.blacklist)
    print(_arrow("Loading blacklist"))
    print(_bullet(f"{_c(str(len(bl)), 'bold_white')} packages loaded"))
    print()

    # Discover and scan
    if args.scan_global:
        print(_arrow("Scanning global npm modules"))
        print()
        results = scan_global()
    else:
        path = args.path
        print(_arrow(f"Scanning directory"))
        print(_bullet(_c(path, "bold_white")))
        print()
        projects = find_npm_projects(path)
        if not projects:
            from reporter import _warn
            print(_warn("No npm projects found in this directory."))
            print()
            sys.exit(0)
        print(_info(f"Found {_c(str(len(projects)), 'bold_white')} npm project(s). Analyzing dependencies..."))
        print()
        results = [scan_project(p) for p in projects]

    # Report
    total_flagged = print_report(results, bl)

    # IOC check
    ioc_count = 0
    if args.ioc:
        indicators = load_ioc_list(args.ioc_file)
        ioc_results = check_iocs(indicators)
        ioc_count = print_ioc_report(ioc_results)

    # Final status
    print()
    if total_flagged == 0 and ioc_count == 0:
        from reporter import _check
        print(_check(_c("All clear!", "bold_green")))
    else:
        from reporter import _cross
        issues = total_flagged + ioc_count
        print(_cross(_c(f"{issues} issue(s) found — review above.", "bold_red")))
    print()

    # Exit code
    sys.exit(1 if (total_flagged > 0 or ioc_count > 0) else 0)


if __name__ == "__main__":
    main()
