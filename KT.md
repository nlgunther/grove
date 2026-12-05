# KT — Grove

> Last updated: 2026-12-04T18:42:00-08:00 | Trigger: manual | Staleness: Fresh

---

## 1. Project Overview
Grove is a Python CLI productivity suite (package `grove`, v2.0.0) that bundles three tools over shared infrastructure: **Manifest Manager** (hierarchical XML knowledge base, XPath queries, interactive shell; v3.5.0), **Smart Scheduler** (flat task manager with natural-language dates, status workflow, JSON/SQLite storage), and **text2ics** (free text to Google-Calendar-ready `.ics`; heuristic extractor by default, optional Claude-backed extractor). Manifest and Scheduler are integrated through `shared/manifest_bridge.py`.

Direction (2026-12-04): extend Manifest Manager from one XML tree to many submanifests (one root plus files per container/area/domain) consolidated in memory for search and viewing, with the purpose of **entropy reduction**: similar items in known places, found when needed. Spec: `docs/Implementation Brief - Consolidated Manifest.md`.
Current status: Active Development

## 2. Goals & Constraints
**Goals:**
- Single installable package exposing `manifest`/`mnft`, `scheduler`/`schd`, and `text2ics` commands.
- Manifest and Scheduler interoperate (export from manifest to scheduler and ICS calendar, shared IDs and status mapping).
- Every documented feature is implemented and tested (428 test functions under `tests/`).
- Household inventory and document locations: anything findable ("where's the roasting rack?", "where is Mom's will?"); measurable organization via misplaced-item and per-kind dispersion-entropy reports.

**Constraints:**
- Python >= 3.10 (`pyproject.toml`; `docs/README.md` still says 3.8+).
- Runtime deps: `lxml`, `py7zr`, `pyyaml`; `tzdata` on Windows; `anthropic` only via the optional `text2ics` extra.
- Environment managed with uv (`uv.lock`); source under `src/`, tests under `tests/` with `pythonpath = ["src"]`.
- Behavior driven by `config/integration.yaml` and `config/shortcuts.yaml`.

**Non-goals:** *(inferred)* no GUI or web front end; no multi-user server. The consolidated manifest is never written to disk.

## 3. Prototypes & Examples
Prototypes in untracked `dev/`: `fts_index_prototype.py`, `synthesize_prototype.py`, `xml_to_relational_prototype.py`, plus sample data (`basic_manifest.txt`, `locations.odt`, a journal sqlite index). `household.xml` (repo root, gitignored by `*.xml`, 2026-12-04): first inventory in the proposed `location → container → item` shape with `category`/`qty`/`orig`/`expires` attributes — office closet Box 1 (id 617263b8; 40 items plus a nested box of USB drives) and second-floor bathroom sink left drawer (id 3309fb55; 5 items). Intended to move to Drive. Its capture list is `manifest_items.txt` (semicolon-separated, gitignored; backup `manifest_items.txt.bak`). Canonical usage lives in `docs/CHEATSHEET.md` and `docs/README.md`. `docs/SEARCH_DECISIONS.md` and the `search` implementation brief record the search design.

## 4. Architecture & Key Files
```
src/
  manifest_manager/   # XML tree KB, v3.5.0
    manifest.py       # shell entry; assembled from mixin modules (split in v3.6 refactor)
    manifest_core.py  # core tree/XPath operations
    shell_base.py / shell_file.py / shell_node.py / shell_export.py / shell_search.py   # shell command mixins
    storage.py, config.py, id_sidecar.py, calendar.py, verify_package.py
    dataframe_commands.py, dataframe_conversion.py
  smart_scheduler/    # flat task manager
    cli.py + cli_tasks / cli_data / cli_maintenance / cli_help   # CLI split into domain modules (v2.1)
    models.py, config.py
    services/         # task_service, calendar_service, maintenance_service
    storage/          # base, factory, json_store, sqlite_store
  shared/             # dates, id_generator, locking, status_map, integration_config,
                      # manifest_bridge (manifest -> scheduler), calendar/ics_writer
  text_to_ics/        # cli, adapter, extractor, heuristic_extractor, llm_extractor, models
tests/                # flat manifest tests + smart_scheduler/, shared/, text_to_ics/, integration/
docs/                 # README, API, CHEATSHEET, TEST_GUIDE, SPLIT_REVIEW, SCHEDULER_SPLIT_REVIEW, SEARCH_DECISIONS;
                      # Implementation Brief - Consolidated Manifest.md (gitignored, see Open Questions)
config/               # integration.yaml (incl. named_files autoload), shortcuts.yaml
```
Non-obvious: Manifest autoloads a file by path from a user config (`AppData\Roaming\manifest\config.yaml`); `shared/status_map.py` converts manifest status to scheduler `TaskStatus` (unmapped defaults to TODO). Documented counterpart `docs/ARCHITECTURE.html` exists on disk but is untracked/ignored.

## 5. Recent Decisions & Rationale
- 2026-12-04: Submanifest design. Each submanifest is its own file; the root is an ordinary submanifest holding pointer nodes; the consolidated view exists only in memory and is read-only in Phase 1. Chosen over SQL for ease of construction; designed to convert to relational later (IDs → keys, parent → `parent_id`, attributes → key/value table).
- 2026-12-04: Physical location = the tree (single parent); virtual locations = `kind` tokens and `ref=` collections (multiple membership). Each kind has an ordered list of homes, because one location cannot hold all items of a kind.
- 2026-12-04: Items that change place are moved with their IDs kept, never deleted and re-added (melatonin and loratadine moved Box 1 → bathroom drawer). After placement, entries are removed from the capture list. Done by hand this time; to be automated (Next Steps).
- 2026-12-04: Reorganizing is propose → approve → physically move → apply; writes logged to `changes.jsonl` with intent/done entries for cross-file operations.
- Recent: text2ics accepts YYYYMMDD dates and 24-hour times (c22bc06); heuristic extractor added as default backend, Claude extractor optional (5a10f3d, 39782da).
- Added `--style email` flag affecting two manifest modules (a4177c4).
- Split `smart_scheduler/cli.py` into domain modules (v2.1) and `manifest.py` into shell mixins (v3.6) to keep modules reviewable (5509412, 86d4261).
- Search capability added with tests; design in `docs/SEARCH_DECISIONS.md` (18325f5).
- 2026-11-24: Git and Vim cheatsheets moved out of the repo to the Drive code folder; first KT.md committed (cd38b8f).

## 6. Open Questions & Blockers
1. `export-scheduler` is documented in CHEATSHEET.md and referenced in `shared/manifest_bridge.py`, but `do_export_scheduler` does not exist in `src/` (checked by grep). Tracked in `HIL_todo.md`. Added 2026-06-05; still open as of 2026-11-24.
2. Version labels disagree: `pyproject.toml` 2.0.0, Manifest `__version__` 3.5.0, commit messages say v3.6; `docs/README.md` says Manifest v3.5 and Python 3.8+ vs `requires-python >=3.10`. Needs a decision on which is authoritative.
3. `MANIFEST.txt` last modified 2026-09-17, before many later commits; likely stale hashes. Regenerate before next delivery.
4. Working-tree clutter in repo root (see Next Steps).
5. v3.6 shell split is incomplete: `ManifestShell` in `manifest.py` still defines 20 `do_*` methods that shadow the mixin copies, so the mixin versions never run; `do_list`/`do_show` copies have already drifted (`--style email` only in `manifest.py`). Added 2026-12-04. Blocks the consolidation work (Phase 0 in the brief).
6. Open design questions for consolidation (pointer tag name, granularity, encrypted sources, multi-kind placement, permanent tag names): see the brief's Open questions. Added 2026-12-04.
7. The consolidation brief is gitignored by the `.gitignore` pattern `*implement*` (line 10), so the spec is not versioned. Decide: force-add it, rename it, or narrow the pattern. Added 2026-12-04.

## 7. Next Steps
1. Review the consolidation brief and answer its open questions.
2. Phase 0: move the 20 shadowing `do_*` methods from `manifest.py` into their mixins; add the no-shadowing guard test; commit separately.
3. Phase 1: `consolidation.py` read-only view (`consolidate`, `--all`/`--from` on search/find/list/show), with tests.
4. `kind` vocabulary + `kinds.xml` with home lists; then `where`, misplaced and entropy reports.
5. Capture-list tooling: an importer (semicolon list → `container` with `item` nodes, `qty` from a leading number, `orig` kept, IDs from `shared.id_generator`), and a reconcile step that removes placed entries from the capture list. Both were done by hand on 2026-12-04.
6. Implement `do_export_scheduler` (delegate to `shared/manifest_bridge.py`); resolve the HIL item.
7. Reconcile version numbers and Python requirement; regenerate `MANIFEST.txt`.
8. Clean the repo root (`git`, `main` zero-byte files, stray `.ics`/`.txt`/`schedule_*` backups); decide on `dev/`, `misc_docs/`; move `household.xml` to Drive and add it to `named_files`.

## 8. Last Updated
2026-12-04T18:42:00-08:00 | manual | Fresh | Recorded the bathroom-drawer inventory and the moves out of Box 1, the keep-IDs-on-move decision, capture-list tooling as a next step, and that the brief and `household.xml` are gitignored. No section substantially rewritten.
