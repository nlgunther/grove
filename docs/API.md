# Grove 2.0 — API Documentation

**Version**: 2.0.0  
**Last Updated**: April 2026

---

## Table of Contents

1. [Manifest Manager Commands](#manifest-manager-commands)
2. [Manifest Shortcut System](#manifest-shortcut-system)
3. [Manifest DataFrame Commands](#manifest-dataframe-commands)
4. [Smart Scheduler Commands](#smart-scheduler-commands)
5. [Natural Language Date Parsing](#natural-language-date-parsing)
6. [Cross-Tool Integration](#cross-tool-integration)
7. [Text-to-ICS Converter](#text-to-ics-converter)
8. [Shared Infrastructure](#shared-infrastructure)
9. [Python API](#python-api)
10. [Configuration](#configuration)

---

## Manifest Manager Commands

Start with `manifest` to enter the interactive shell, then `load <file>`.

---

### `load`

```
load <filename> [--autosc] [--rebuildsc]
```

| Option                                                                                                                                                                             | Description                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| `--autosc`                                                                                                                                                                         | Auto-create ID sidecar if missing |
| `filename` may be a literal path or a named alias defined in `config/integration.yaml` under `named_files`. When an alias is matched, the resolved path is printed before loading. |                                   |

| Option     | Description                       |
| ---------- | --------------------------------- |
| `--autosc` | Auto-create ID sidecar if missing |

| `--rebuildsc` | Force-rebuild sidecar from XML on load |

```bash
load myproject.xml --autosc
load basic                  # resolves via named_files in integration.yaml
load basic --autosc
load backup.7z              # prompts for password
```

---

### `save`

```
save [filename]
```

Encrypts when filename ends in `.7z`.

---

### `backup`

```
backup [filename] [--timestamp] [--force] [--no-sidecar]
```

Creates a backup of the current manifest. Also copies the global config file (`%APPDATA%\manifest\config.yaml` on Windows) alongside the backup as `<backup>.config.yaml`. If the config file is not found a warning is printed and the backup continues. The sidecar (`.ids`) is also copied unless `--no-sidecar` is passed.

| Option         | Description                                    |
| -------------- | ---------------------------------------------- |
| `filename`     | Custom backup path (default: `<file>.bkp.xml`) |
| `--timestamp`  | Use datestamp instead of `.bkp`                |
| `--force`      | Overwrite without prompting                    |
| `--no-sidecar` | Skip sidecar backup (config is still copied)   |

---

### `restore`

```
restore <filename>
```

Loads a backup into memory. Use `save <original>` afterward to persist.

---

### `add`

```
add <shortcut> ["Title"] [options]      # shortcut syntax
add --tag <n> [options]                  # full syntax
```

| Option                | Description                                       |
| --------------------- | ------------------------------------------------- |
| `--tag <n>`           | Tag name (required in full syntax)                |
| `--topic <text>`      | Topic / title attribute                           |
| `--status <value>`    | Status                                            |
| `--resp <n>`          | Responsible party                                 |
| `--due <date>`        | Due date — natural language or `YYYY-MM-DD`       |
| `-l / --location <s>` | Location string — shorthand for `-a location=<s>` |
| `--parent <selector>` | Parent XPath or ID prefix (default: `/*`)         |
| `--id <value>`        | Custom ID                                         |
| `--id False`          | Disable auto-ID                                   |
| `-a <key=value>`      | Custom attribute (repeatable) — see below         |

`--due` accepts all formats understood by `shared.dates.parse_date`: `today`, `tomorrow`, `+N`, weekday names (full or abbreviated: `wed`, `thurs`), month names (`jan 6`, `January 6, 2027`; no year → next occurrence), ISO, compact ISO (`YYYYMMDD`), and US format.

```bash
add task "Review PR"
add task "Deploy" --status active --resp alice --due tomorrow
add task "Deploy" --due +3
add task "Deploy" --due friday
add task "Board meeting" --location "Room 4B"
add task "Site visit" --due friday -l "123 Main St"
add --tag item --topic "Chair" -a colour=blue -a size=large
```

#### Custom attributes (`-a / --attr`)

Use `-a key=value` to set any XML attribute not covered by the named flags. The flag is repeatable — one `-a` per attribute.

| Rule                  | Detail                                                        |
| --------------------- | ------------------------------------------------------------- |
| Syntax                | `key=value` — the first `=` is the delimiter                  |
| `=` in the value      | Allowed: `-a expr=a=b` stores `expr="a=b"`                    |
| Repeatable            | Yes — each `-a` sets one attribute                            |
| Duplicate keys        | Last value wins — no error                                    |
| No `=` in item        | Silently ignored                                              |
| Named flags preferred | Use `--topic`, `--status`, `--resp`, `--due` for those fields |

```bash
# Multiple attributes at creation
add --tag item --topic "Chair" -a colour=blue -a size=large -a vendor=IKEA

# Value containing '='
add task "Config" -a expr=a=b+c          # stored as expr="a=b+c"

# Update (or add) a custom attribute
edit a3f7 -a priority=high

# Remove a custom attribute (empty string — XML has no null)
edit a3f7 -a priority=
```

**Querying custom attributes with XPath:**

```bash
list "//*[@priority]"                          # nodes that have the attribute
list "//*[@priority='high']"                   # exact value match
list "//*[contains(@colour,'bl')]"             # value contains substring
list "//task[@priority='high'][@status='active']"  # combine filters
```

**Viewing attributes:** `show <id>` always displays every attribute. `list` suppresses well-known attributes by default; run `verbose` to toggle them on.

---

### `edit`

```
edit <selector> [options]
```

| Option             | Description                                                                                |
| ------------------ | ------------------------------------------------------------------------------------------ |
| `--topic <text>`   | Update topic                                                                               |
| `--status <value>` | Update status                                                                              |
| `--resp <n>`       | Update responsible party                                                                   |
| `--due <date>`     | Update due date                                                                            |
| `--text <text>`    | Update body text                                                                           |
| `-a <key=value>`   | Add / update attribute (repeatable) — see [Custom attributes](#custom-attributes--a--attr) |
| `--delete`         | Delete matched node(s)                                                                     |
| `--id` / `--xpath` | Force interpretation                                                                       |

---

### `delete`

```
delete <selector> [--id] [--xpath]
```

Aliases: `del`, `remove`.

---

### `move`

```
move <src> <dest>
```

Both selectors accept ID prefix or XPath; each must match exactly one node.

---

### `show`

```
show <selector> [--id] [--xpath]
```

---

### `find`

```
find <prefix> [--tree] [--depth N]
```

Requires sidecar index (load with `--autosc`).

---

### `search`

```
search <term> [--regexp] [--scope <xpath>] [--expand]
```

Full-tree substring (or regexp) search across every attribute and text node. A backstop command — use it when targeted XPath or ID queries have failed. Reports which fields matched so you can follow up with a precise query. No sidecar required.

| Option            | Description                                                                                 |
| ----------------- | ------------------------------------------------------------------------------------------- |
| `term`            | Substring to find (required). Quote multi-word terms in the shell.                          |
| `--regexp`        | Treat `term` as a regular expression. Use `(?i)` inline flag for case-insensitive matching. |
| `--scope <xpath>` | Restrict walk to a subtree (e.g. `--scope //travel`). Default: full tree.                   |
| `--expand`        | Show matched node's children in output. Default: matched node only.                         |

Scoring: each matching attribute scores 2; text content scores 1. Results are printed in descending score order.

```bash
search vermont
search "Green Mountain" --expand
search "(?i)vermont" --regexp
search task --scope //travel
```

**Python API**: `ManifestRepository.full_text_search(term, scope_xpath=None, use_regexp=False) -> list[dict]`

Each dict contains: `score`, `breadcrumb`, `elem`, `matched_fields`, `elem_id`, `tag`.

---

### `list`

```
list [selector] [--style tree|table] [--depth N] [--id] [--xpath]
```

Output respects the current `verbose` setting.

---

### `grep`

```
grep <term> [--ignore-case]
```

Searches the loaded manifest in three passes, printing results for each:

| Pass       | What is searched                   | XPath equivalent                  |
| ---------- | ---------------------------------- | --------------------------------- |
| Tag names  | Element tag equals term (exact)    | `//*[local-name()='<term>']`      |
| Attributes | Any attribute value contains term  | `//*[@*[contains(.,'\<term>')]]`  |
| Text       | Element text content contains term | `//*[contains(text(),'\<term>')]` |

Each section prints a match count and a tree view of hits, or `(none)` if empty. Search is case-sensitive by default.

```bash
grep tax
grep "New York"          # quotes required for multi-word terms
grep todo --ignore-case  # -i short form also accepted
```

---

### `verbose`

```
verbose
```

Toggles display of hidden attributes (`topic`, `status`, `resp`, `last_modified`) in `list` and `find --tree` output. These attributes are suppressed by default because they already appear in the formatted line. Toggle on to audit raw attribute values such as `last_modified` dates.

```bash
verbose        # → "Verbose attrs: ON"
verbose        # → "Verbose attrs: OFF"
```

The toggle is session-only and resets to OFF on next `manifest` invocation. To inspect timestamps on specific nodes without toggling, use `show <id>` which always displays all attributes, or use `search`:

```bash
search //*[@last_modified='2026-04-15']
search //*[not(@last_modified)]        # nodes not yet touched since upgrade
search /manifest//*[not(@last_modified)]  # same, excluding the root element
```

---

### `export-calendar`

```
export-calendar <selector> <output.ics> [--name NAME] [--id] [--xpath]
```

Nodes must have a `due="YYYY-MM-DD"` attribute.

---

### `export-scheduler`

Export manifest nodes directly into the Smart Scheduler as tasks.

```
export-scheduler [selector] --project <slug> [--name <n>] [--engine json|sqlite]
```

| Option      | Description                                                                                               |
| ----------- | --------------------------------------------------------------------------------------------------------- |
| `selector`  | XPath or ID prefix. Defaults to `export_scheduler.default_xpath` in `integration.yaml`, or `//task[@due]` |
| `--project` | Scheduler project slug (required). Created if absent.                                                     |
| `--name`    | Project display name (used only when creating)                                                            |
| `--engine`  | `json` (default) or `sqlite`                                                                              |

Requires `paths.scheduler_data_dir` in `config/integration.yaml`.  
Status conversion requires `status_mapping.to_scheduler` to be configured; otherwise tasks arrive as `todo`.

```bash
export-scheduler --project q1-work
export-scheduler "//task[@due][@status='active']" --project q1-work
export-scheduler a3f7 --project q1-work
```

---

### `wrap`

```
wrap --root <tag>
```

---

### `merge`

```
merge <filename>
```

---

### `autoid`

```
autoid [--overwrite]
```

---

### `rebuild`

Rebuild the ID sidecar from current in-memory XML. Use after manual XML edits.

---

### `exit`

Warns on unsaved changes; run twice to force quit. `Ctrl+D` also exits.

---

## Manifest Shortcut System

```
add task "Title"
# expands to:
add --tag task --topic "Title"
```

Title must come immediately after the shortcut noun, before any flags.

**Default shortcuts**: `task`, `project`, `item`, `note`, `milestone`, `idea`, `location`, `contact`, `reference`, `resource`

**Config**: `config/shortcuts.yaml`

```yaml
shortcuts:
  - task
  - my_custom_tag    # add yours here

reserved_keywords:
  - help
  - exit
  - save
```

---

## Manifest DataFrame Commands

Requires `pandas`. Injected at startup; silently unavailable if pandas is not installed.

### `to_df`

```
to_df [xpath] [--save FILE] [--no-text]
```

### `find_df`

```
find_df <xpath> [--save FILE]
```

### `from_df`

```
from_df <file> [--parent XPATH] [--dry-run]
```

---

---

## Smart Scheduler Commands

Start with `scheduler` to enter the interactive shell.

---

### `list`

```
list
list --all [--show-done]
list projects
list tasks [<project_slug>] [--upcoming]
```

| Flag          | Description                                                                                                                                                           |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--all`       | Detailed hierarchical view                                                                                                                                            |
| `--show-done` | Include completed/cancelled tasks                                                                                                                                     |
| `--upcoming`  | Active tasks with no due date or a due date of today or later. Excludes done, cancelled, and overdue tasks. Results sorted by due date ascending, undated tasks last. |

```bash
list                        # project summary
list --all                  # all tasks, hides completed
list --all --show-done      # everything
list tasks work             # tasks in 'work' project
list tasks --upcoming       # active + future tasks across all projects
list tasks work --upcoming  # same, scoped to 'work'
```

---

### `show`

```
show <task_id>
show <contact_id>
show <project_slug>
```

---

### `search`

```
search <term> [--all] [--field <field>] [--project <slug>] [--regexp]
```

Full-text search across task fields. A backstop command — use it when you can't remember which project or field holds a piece of information. Reports which fields matched so you can follow up with targeted `list` filters. Search is always case-insensitive.

| Option             | Description                                                             |
| ------------------ | ----------------------------------------------------------------------- |
| `term`             | Substring or regexp pattern to find (required).                         |
| `--all`            | Include done/cancelled tasks. Default: active tasks only.               |
| `--field <field>`  | Restrict to one field: `title`, `notes`, `tags`, `outcome`, `assignee`. |
| `--project <slug>` | Restrict to one project. Default: all projects.                         |
| `--regexp`         | Treat `term` as a regular expression (matched case-insensitively).      |

Results are grouped by project. Each match shows the task line, which fields matched, and the matched field value (truncated at 120 chars).

```bash
search vermont
search "Green Mountain" --all
search water --field notes
search inn --project vermont
search "plumber|electrician" --regexp
```

**Python API**: `TaskService.search(term, include_inactive=False, field=None, project_slug=None, use_regexp=False) -> list[dict]`

Each dict contains: `project_slug`, `task`, `matched_fields`.

---

### `new`

```
new project <slug> <n> [--desc <text>]
```

---

### `add`

```
add task <project_slug> <title> [--due <date>] [--note <text>] [--tags <t1,t2>]
add contact <project_slug> <n> [--role <text>] [--email <email>] [--phone <phone>]
```

`--due` accepts all natural language formats.

---

### `edit`

```
edit <task_id> [options]
edit <project_slug> [options]
```

**Task options**: `--title`, `--due`, `--status`, `--note`, `--tags`  
**Project options**: `--name`, `--desc`  
**Valid statuses**: `todo` · `in_progress` · `waiting` · `done` · `cancelled`

No project slug needed — task ID is sufficient.

---

### `delete`

```
delete <task_id>
delete <project_slug>
```

Both prompt for confirmation.

---

### `cleanup`

```
cleanup                         # dry run
cleanup --done [--execute]
cleanup --cancelled [--execute]
cleanup --done --cancelled [--execute]
```

---

### `export`

```
export <task_id> ics
```

---

### `export-json`

```
export-json <task_id>
export-json <project_slug>
export-json --all [--output <filename>]
```

---

### `import-json`

```
import-json <file> [--to <project>] [--merge] [--dry-run]
```

---

### `import-manifest`

Import tasks from a Manifest Manager XML file.

```
import-manifest <file> --project <slug> [--xpath <expr>] [--engine json|sqlite]
```

| Option      | Description                                                                                         |
| ----------- | --------------------------------------------------------------------------------------------------- |
| `file`      | Path to manifest XML file                                                                           |
| `--project` | Target project slug (required). Created if absent.                                                  |
| `--name`    | Project display name (used only when creating)                                                      |
| `--xpath`   | Node selector. Defaults to `import_manifest.default_xpath` in `integration.yaml`, or `//task[@due]` |
| `--engine`  | `json` (default) or `sqlite`                                                                        |

```bash
import-manifest projects.xml --project q1-work
import-manifest projects.xml --project q1-work --xpath "//task[@due][@status='active']"
```

---

### `backup`

```
backup [--name <n>] [--compress] [--writable]
```

Backs up all scheduler data. Also copies the global manifest config (`%APPDATA%\manifest\config.yaml`) alongside the backup — as `config.yaml` inside a directory backup, or `<name>.config.yaml` next to a compressed one. Prints a warning if the config file is not found; backup continues either way. The config copy is informational and is not restored by the `restore` command — install it manually if needed.

---

### `restore`

```
restore <path>
```

Restores scheduler data from a backup directory or `.zip`. The global config copy (if present) is ignored — restore only touches the scheduler data directory.

---

### `config`

```
config
config location <new_path>
config reset
```

Data dir priority: `SCHEDULER_DATA_DIR` env var → config file → `~/.scheduler`.

---

### `maintenance`

```
maintenance --optimize
```

---

## Natural Language Date Parsing

Both tools resolve `--due` values through `shared.dates.parse_date`.

| Input               | Result                               |
| ------------------- | ------------------------------------ |
| `today`             | Current date                         |
| `tomorrow`          | +1 day                               |
| `yesterday`         | −1 day                               |
| `+N`                | +N days                              |
| `monday` … `sunday` | Next occurrence (never today)        |
| `2026-12-25`        | ISO passthrough                      |
| `12/25/2026`        | US format → ISO                      |
| `20261225`          | Compact ISO → ISO (exactly 8 digits) |
| anything else       | `None` (original value preserved)    |

Multi-word expressions require quotes: `--due "next friday"`.

---

---

## Cross-Tool Integration

### `export-scheduler` / `import-manifest`

Both commands use `shared.manifest_bridge` for conversion. The bridge:

1. Maps `topic` → `Task.title`, `due` → `Task.due_date`, `resp` → `Task.assignee`
2. Converts status via `shared.status_map` (returns `None` if not configured → task gets `todo`)
3. Stores the originating manifest node ID in `Task.notes` as `manifest:<id>` (configurable)
4. Locks the scheduler JSON file via `shared.locking` during write

Nodes without a `topic`/`title`/text, or without a `due` date (when `on_missing_due: skip`), are skipped and reported.

### `config/integration.yaml`

The single configuration file governing all cross-tool behaviour. Key sections:

```yaml
paths:
  scheduler_data_dir: "G:/My Drive/schedulers"

status_mapping:
  to_scheduler:      # manifest → scheduler
    active:    in_progress
    pending:   todo
    blocked:   waiting
  to_manifest:       # scheduler → manifest (for future use)
    in_progress: active

export_scheduler:
  default_xpath: ""          # fallback to //task[@due] if empty
  on_missing_due: skip       # skip | warn | export
  store_manifest_id: true

import_manifest:
  default_xpath: ""
  on_missing_due: skip
  store_manifest_id: true
```

All entries are opt-in. The file ships with everything commented out except `scheduler_data_dir`.

Config is resolved in order: `TASK_MANAGER_CONFIG` env var → `config/integration.yaml` → empty dict.  
Config is cached per-process; restart the shell after editing.

---

---

## Text-to-ICS Converter

Turns free text into a Google-Calendar-ready `.ics` file. A third CLI
alongside `manifest`/`scheduler`, installed from the same package.

```
text2ics [text] [-o OUTPUT] [--calendar-name NAME] [--tz TZ] [--extractor {heuristic,llm}] [--duration MINUTES]
```

| Option            | Description                                                                        |
| ----------------- | ---------------------------------------------------------------------------------- |
| `text`            | Event text. Omit to read from stdin (one event per line).                          |
| `-o, --output`    | Output `.ics` path. Omit to print to stdout.                                       |
| `--calendar-name` | `X-WR-CALNAME` shown in the calendar app's import dialog. Default: `text-to-ics`.  |
| `--tz`            | Reference timezone for resolving relative phrases. Default: `America/Los_Angeles`. |
| `--extractor`     | `heuristic` (default, no network) or `llm` (Claude-backed, handles messier text).  |
| `--duration`      | Length in minutes of timed events that give no end time. Default: `60`.            |

The **heuristic** extractor is offline and deterministic: one event per
non-blank input line, each line needs an explicit date phrase: an
absolute date (`Jan 6`, `Jan.6`, `January 6, 2027` — no year means the
next occurrence — or ISO, compact `YYYYMMDD`, US date) or a relative one
(`today`/`tomorrow`/`+N`/a weekday name spelled out in full). An absolute
date wins over a relative phrase. A weekday right beside an absolute date
(`Wed Jan.6`, `1/6/2027 (Wed)`) must agree with it or the line raises;
abbreviated weekdays are only recognized in that position, so `Sun` in
`Sun Valley trip tomorrow` stays in the title. The time is optional and defaults to 9:00 AM; it may be written as
12-hour (`3pm`, `9:30am`), 24-hour with a colon (`15:00`, `12:55`),
`noon`, or `midnight`. A bare number without a colon or am/pm is never
read as a time. A line with no recognizable date, or an invalid date or
time (`20271399`, `25:00`), raises rather than guessing.

The **llm** extractor calls the Claude API for free-form/multi-event text
that doesn't fit the one-line-per-event contract. Requires
`pip install "grove[text2ics]"` and `ANTHROPIC_API_KEY` set.

```bash
text2ics "dentist tomorrow at 3pm" -o dentist.ics
text2ics "Adam fundate Wed Jan.6 at 1:30pm" -o adam.ics

# One event per line, read from a file (works in cmd.exe and bash):
#   Dentist piscotta 20270419 12:55
#   Trial Vax blood draw 20261130 10:30
uv run text2ics -o scheduleitems.ics < scheduleitems.txt

text2ics -o week.ics <<EOF
dentist tomorrow at 3pm
team sync monday 9:30am
lunch with bob +2
EOF

text2ics --extractor llm "call mom sometime this weekend, and remind me to renew my passport before the Munich trip in June" -o events.ics
```

Time zones use `zoneinfo`; Windows has no system tz database, so grove
declares the `tzdata` package as a Windows-only dependency (installed
automatically by `uv sync` / `pip install`).

Each event's UID is a deterministic hash of title + start time (see
[`text_to_ics.adapter`](#text_to_icsadapter) below), so re-importing the
same `.ics` into Google Calendar updates the existing event rather than
duplicating it.

---

## Shared Infrastructure

### `shared.dates`

#### `parse_date(date_str)`

```python
from shared.dates import parse_date

parse_date("tomorrow")   # "2026-04-15"
parse_date("+3")         # "2026-04-17"
parse_date("monday")     # next Monday
parse_date("2026-06-15") # "2026-06-15"
parse_date("20260615")   # "2026-06-15" (compact form; exactly 8 digits)
parse_date(None)         # None
```

---

### `shared.status_map`

#### `to_scheduler_status(manifest_status)` / `to_manifest_status(scheduler_status)`

Both return `None` if the mapping is not configured in `integration.yaml`. The caller decides the fallback (typically `"todo"` / `"active"`).

```python
from shared.status_map import to_scheduler_status, to_manifest_status
from smart_scheduler.models import TaskStatus

s = to_scheduler_status("active")          # "in_progress" or None
task.status = TaskStatus(s) if s else TaskStatus.TODO

m = to_manifest_status(TaskStatus.WAITING) # "blocked" or None
```

---

### `shared.id_generator`

#### `generate_id(prefix="", length=8)`

```python
from shared.id_generator import generate_id, validate_id

generate_id()                       # "a3f7b2c1"
generate_id(prefix="t", length=5)   # "ta3f7b"
validate_id("ta3f7b", prefix="t")   # True
```

---

### `shared.locking`

#### `file_lock(filepath, timeout=5, stale_threshold=300)`

Context manager for exclusive file access. Raises `LockTimeout` if lock cannot be acquired.

```python
from shared.locking import file_lock, LockTimeout

with file_lock(Path("data.json"), timeout=10):
    save_data()
```

---

### `shared.calendar.ics_writer`

#### `CalendarEvent` / `ICSWriter`

```python
from shared.calendar.ics_writer import CalendarEvent, ICSWriter
from datetime import date

writer = ICSWriter("My Tasks")
writer.add_event(CalendarEvent(
    uid="t1a2b3",
    title="Annual review",
    start_date=date(2026, 9, 1),
    all_day=True,
    description="Prepare slides",
))
writer.write("tasks.ics")
content = writer.to_string()
```

---

---

## Python API

### `ManifestRepository`

| Method                                                    | Description                        |
| --------------------------------------------------------- | ---------------------------------- |
| `load(filepath, password, auto_sidecar, rebuild_sidecar)` | Load XML or 7z                     |
| `save(filepath, password)`                                | Save XML or 7z                     |
| `add_node(parent_xpath, spec, auto_id=True)`              | Add a node                         |
| `edit_node(xpath, spec, delete=False)`                    | Edit/delete by XPath               |
| `edit_node_by_id(elem_id, spec, delete=False)`            | Edit/delete by ID                  |
| `ensure_ids(overwrite=False)`                             | Assign IDs to nodes missing one    |
| `search(xpath)`                                           | Return list of matching elements   |
| `search_by_id_prefix(prefix)`                             | Return elements matching ID prefix |
| `wrap_content(new_root_tag)`                              | Wrap top-level nodes               |
| `merge_from(path, password)`                              | Merge another manifest             |

All methods return a `Result(success, message, data)`.

### `NodeSpec`

```python
from manifest_manager.manifest_core import NodeSpec

spec = NodeSpec(
    tag="task", topic="Review PR",
    status="active", resp="alice",
    due="2026-03-15", attrs={"priority": "high"},
)
spec = NodeSpec.from_args(args, attributes=extra_attrs)
```

### `TaskService`

```python
from smart_scheduler.services.task_service import TaskService

svc = TaskService(storage)
svc.create_project("work", "Work Tasks")
task = svc.add_task("work", "Deploy", due="tomorrow", tags=["urgent"])
svc.update_task("work", task.id, status="in_progress")

project, task = svc.find_task_by_id("t30b0a")   # cross-project lookup
svc.delete_task_by_id("t30b0a")
```

### `MaintenanceService`

```python
from smart_scheduler.services.maintenance_service import MaintenanceService

maint = MaintenanceService(storage)
backup_path = maint.backup("snap", compress=True)
maint.restore(str(backup_path))
```

### `text_to_ics.adapter`

```python
from text_to_ics.adapter import to_calendar_event
from text_to_ics.models import EventSpec
from datetime import datetime, timezone

spec = EventSpec(
    title="Dentist",
    start=datetime(2026, 6, 1, 15, 0, tzinfo=timezone.utc),
)
event = to_calendar_event(spec)   # a shared.calendar.ics_writer.CalendarEvent
```

### `text_to_ics.heuristic_extractor`

```python
from text_to_ics.heuristic_extractor import HeuristicExtractor
from datetime import datetime
from zoneinfo import ZoneInfo

reference = datetime.now(ZoneInfo("America/Los_Angeles"))
specs = HeuristicExtractor().extract("dentist tomorrow at 3pm", reference=reference)
```

### `manifest_bridge`

```python
from shared.manifest_bridge import build_tasks, push_tasks_to_scheduler

tasks, skipped = build_tasks(nodes)          # lxml elements → Task list
result = push_tasks_to_scheduler(
    tasks=tasks,
    project_slug="q1-work",
    project_name="Q1 Work",
    data_dir=Path("G:/My Drive/schedulers"),
)
print(result)   # "✓ Created 5 task(s). Skipped 2 node(s)."
```

---

## Configuration

### `pyproject.toml`

```toml
[project]
name = "grove"
version = "2.0.0"
requires-python = ">=3.8"
dependencies = ["lxml>=4.9.0", "py7zr>=0.20.0", "pyyaml>=6.0"]

[project.scripts]
manifest  = "manifest_manager.__main__:main"
scheduler = "smart_scheduler.__main__:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

### `config/shortcuts.yaml`

```yaml
shortcuts:
  - task
  - project
  - item
  - note
  - milestone
  - idea
  - location
  - contact
  - reference
  - resource

reserved_keywords:
  - help
  - exit
  - save
  - list
  - find
  - edit
  - delete
```

### `config/integration.yaml`

See [Cross-Tool Integration](#cross-tool-integration) above for full reference.

```yaml
paths:
  scheduler_data_dir: "G:/My Drive/schedulers"

named_files:
  basic: "G:/My Drive/manifests/todo2026.xml"
  work:  "G:/My Drive/manifests/work.xml"

status_mapping:
  to_scheduler:
    active:    in_progress
    pending:   todo
    blocked:   waiting
  to_manifest:
    in_progress: active

export_scheduler:
  default_xpath: ""
  on_missing_due: skip
  store_manifest_id: true

import_manifest:
  default_xpath: ""
  on_missing_due: skip
  store_manifest_id: true
```

### Scheduler config — `~/.scheduler/config.json`

```json
{
  "data_dir": "G:\\My Drive\\schedulers",
  "preferences": { "storage_engine": "json" }
}
```

Override with `SCHEDULER_DATA_DIR` environment variable.

---

*Last updated: April 2026*
