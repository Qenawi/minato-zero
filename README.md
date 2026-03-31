# Minato

npm dependency red-flag scanner. Scans npm projects for known-bad packages using a custom blacklist.

```
   __  __ _             _
  |  \/  (_)_ __   __ _| |_ ___
  | |\/| | | '_ \ / _` | __/ _ \
  | |  | | | | | | (_| | || (_) |
  |_|  |_|_|_| |_|\__,_|\__\___/
```

## Features

- Scans directories recursively to find all npm projects
- Scans globally installed npm modules
- Resolves full dependency tree (direct + transitive) via `package-lock.json` or `node_modules`
- Custom blacklist with reasons for each flagged package
- Color-coded terminal report
- Exit code 1 when flags found (CI-friendly)
- Zero external dependencies — Python stdlib only

## Installation

```bash
git clone <repo-url>
cd minato-zero
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

### Scan a directory

Recursively finds all npm projects under the given path and scans their dependencies:

```bash
python minato.py scan /path/to/directory
```

### Scan current directory

```bash
python minato.py scan .
```

### Scan global npm modules

```bash
python minato.py scan --global
```

### Use a custom blacklist

```bash
python minato.py scan /path/to/dir -b /path/to/custom-blacklist.json
```

## Blacklist Format

Edit `blacklist.json` to add or remove packages:

```json
{
    "packages": {
        "package-name": "Reason for flagging",
        "crossenv": "Typosquat of cross-env, steals environment variables"
    }
}
```

The default blacklist includes known supply-chain attacks, typosquats, and protestware.

## Example Output

```
  MINATO — Dependency Scan Report
  ==================================================

  +---------------------------------------------+---------+-----------+------------+
  | Project                                     |    Deps |   Flagged | Status     |
  +---------------------------------------------+---------+-----------+------------+
  | /home/user/app (my-app)                     |     142 |         0 | CLEAN      |
  | /home/user/site (my-site)                   |      87 |         2 | FLAGGED    |
  +---------------------------------------------+---------+-----------+------------+

  Scanned 2 project(s): 1 clean, 1 flagged

  FLAGGED DEPENDENCIES
  ----------------------------------------

  /home/user/site (my-site):
    ● event-stream — Known supply-chain attack (flatmap-stream incident)
    ● colors — Sabotaged by maintainer (infinite loop in v1.4.1)
```

## Project Structure

```
minato-zero/
├── minato.py          # CLI entry point
├── scanner.py         # Project discovery + dependency tree extraction
├── blacklist.py       # Blacklist loading + matching
├── reporter.py        # Terminal table rendering
├── blacklist.json     # Default blacklist (editable)
└── requirements.txt   # Python dependencies
```

## How It Works

1. **Discovery** — Walks the target directory, finds folders with `package.json` (skips `node_modules`)
2. **Extraction** — For each project, resolves the full dependency tree:
   - First tries `package-lock.json` (fastest, most accurate)
   - Falls back to walking `node_modules` directory
   - Last resort: reads `package.json` direct deps only
3. **Matching** — Checks every dependency name against the blacklist
4. **Report** — Prints a color-coded summary table with flagged details

## License

MIT
