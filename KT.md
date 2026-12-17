# KT — Grove

> Last updated: 2026-12-17T12:55:19-08:00 | Trigger: manual | Staleness: Fresh

---

## 1. Project Overview
Grove is a Python CLI productivity suite (package `grove`, v2.0.0) that bundles three tools over shared infrastructure: **Manifest Manager** (hierarchical XML knowledge base, XPath queries, interactive shell; v3.5.0), **Smart Scheduler** (flat task manager with natural-language dates, status workflow, JSON/SQLite storage), and **text2ics** (free text to Google-Calendar-ready `.ics`; heuristic extractor by default, optional Claude-backed extractor). Manifest and Scheduler are integrated through `shared/manifest_bridge.py`.

Direction (2026-12-04): extend Manifest Manager from one XML tree to many submanifests (one root plus files per container/area/domain) consolidated in memory for search and viewing, with the purpose of **entropy reduction**: similar items in known places, found when needed. Spec: `docs/Implementation Brief - Consolidated Manifest.md`.
Current status: Active Development

## 2. Goals & Constraints
**Goals:**
- Single installable package exposing `manifest`/`mnft`, `scheduler`/`schd`, and `text2ics` commands.
- Manifest and Scheduler interoperate (export from manifest to scheduler and ICS calendar, shared IDs and status mapping).
- Every documented feature is implemented and tested (438 test functions under `tests/`; 521 cases once parametrized, all passing 2026-12-17).
- Household inventory and document locations: anything findable ("where's the roasting rack?", "where is Mom's will?"); measurable organization via misplaced-item and per-kind dispersion-entropy reports.

**Constraints:**
- Python >= 3.10 (`pyproject.toml`; `docs/README.md` still says 3.8+).
- Runtime deps: `lxml`, `py7zr`, `pyyaml`; `tzdata` on Windows; `anthropic` only via the optional `text2ics` extra.
- Commands live in `.venv`: use `uv run manifest` from the repo. A global install must be editable (`uv tool install --editable <repo>`), because `config/` is found relative to the source folder.
- Environment managed with uv (`uv.lock`); source under `src/`, tests under `tests/` with `pythonpath = ["src"]`.
- Behavior driven by `config/integration.yaml` and `config/shortcuts.yaml`.

**Non-goals:** *(inferred)* no GUI or web front end; no multi-user server. The consolidated manifest is never written to disk.

## 3. Prototypes & Examples
Prototypes in untracked `dev/`: `fts_index_prototype.py`, `synthesize_prototype.py`, `xml_to_relational_prototype.py`, plus sample data (`basic_manifest.txt`, `locations.odt`, a journal sqlite index). Inventory files live in `manifests/` (untracked; see Open Questions), as of 2026-12-17:
- `manifests.xml`: root manifest. `<submanifest>` pointers (paths relative to the file) to the area files, `<file>` entries for the schema, a source and a backup.
- `davis_ca.xml` (was `household.xml`): area `davis_ca` → house (address on the node) → rooms second_floor_bathroom (sink left drawer, id 3309fb55; 5 items), garage (bag B012, "OFF-SEASON AND OVERFLOW CLOTHING", provisional placement; 2 items); plus an empty `storage_unit`.
- `nlg_office.xml` (new 2026-12-17): room `office` → `closet` (id 8914fa7b, formerly `office_closet` in `davis_ca.xml`) → `top_shelf` → `tall_wicker_basket` (id c965c2fb; 18 items plus the Stickley bag with 2), and Box 1 (id 617263b8; 40 items plus a nested box of USB drives; its spot in the closet is not recorded). Closet, shelf and basket are containers. The house appears only in a `note` on `office`.
- `greensboro_vt.xml`: area `greensboro_vt` → lake_house → third_bedroom: 10 containers, 49 items, built by hand from the dictated `Third bedroom in the lake house.docx` (kept in the folder as the source); plus an empty `storage_unit`. A worked example and golden test for dictated intake.
- `manifest.xsd`: strict schema (unknown tag or attribute = error); all four XML files validate, with no duplicate ids across them. `household.xml.bak-20261209`, `davis_ca.xml.bak-20261217`: pre-edit backups.
Davis capture list `manifest_items.txt` (semicolon-separated, gitignored; backup `manifest_items.txt.bak`) is still in the repo root. Canonical usage lives in `docs/CHEATSHEET.md` and `docs/README.md`. `docs/SEARCH_DECISIONS.md` and the `search` implementation brief record the search design.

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
manifests/            # inventory data (root manifest, area and room files, schema); untracked, to move to Drive
```
Inventory file shape (`manifest.xsd`): `manifest` → `curation` (pending: `questions` the machine asks, `instructions` the human gives) → `location type=area` → `house | storage_unit` → `room` → `container` (nests) → `item` → `log` (settled `answer`s and executed `done`s, oldest first). Entries point at nodes with `about=` id lists. Every node has an 8-hex id, unique across all files. Files may start lower in the tree: `nlg_office.xml` starts at a room. Area files carry the area topic and house address in their content, never inferred from the file name.
Non-obvious: Manifest autoloads a file by path from a user config (`AppData\Roaming\manifest\config.yaml`); `shared/status_map.py` converts manifest status to scheduler `TaskStatus` (unmapped defaults to TODO). Documented counterpart `docs/ARCHITECTURE.html` exists on disk but is untracked/ignored.

## 5. Recent Decisions & Rationale
- 2026-12-17: Inventory moves from one file per area toward many smaller trees combined in memory. The office gets its own file, `nlg_office.xml`, with path `office > closet > top_shelf > tall_wicker_basket`; the whole office closet, including Box 1, moved there from `davis_ca.xml` with ids unchanged.
- 2026-12-17: text2ics and `parse_date` accept month names ("Jan 6") and short weekday names; a weekday beside an absolute date must agree with it, or the line raises; timed events with no end last 60 minutes (`--duration`), because Google Calendar imports them as zero-length otherwise. The heuristic extractor remains the default; the Claude extractor is optional.
- 2026-12-09: Inventory structure. One file per area (`davis_ca`, `greensboro_vt`; no longer the rule, see 2026-12-17), named to match the area topic inside it; content must be complete without its file name, since files may be merged. House level as in the brief, plus `storage_unit` sites. Dedicated root `manifests.xml` (not `todo2026.xml`) holds the pointers. Strict XSD so typos fail loudly. Pending work in a head `<curation>` block, settled work in a tail `<log>` (moved there, not deleted, when answered or executed); `<log>` records human decisions, distinct from the brief's machine `changes.jsonl`. Dictated captures keep the dictated phrase in `orig`; guesses are questions, never silent (a guessed "Hefty" was wrong).
- 2026-12-07: Intake and taxonomy. `qty` counts units (`pack` optional); only delivered items enter the manifest (orders stay in email); unplaced items live in per-merchant-group inboxes; locations start at the house; intake = JSONL base format + adapters (text2ics pattern); taxonomy seeded from Shopify's Standard Product Taxonomy (MIT) with a Grove extension branch; category derived from `kind`; coarse `contains`/`itemized` summaries for un-itemized containers.
- 2026-12-04: Submanifest design. Each submanifest is its own file; the root is an ordinary submanifest holding pointer nodes; the consolidated view exists only in memory and is read-only in Phase 1. Chosen over SQL for ease of construction; designed to convert to relational later (IDs → keys, parent → `parent_id`, attributes → key/value table).
- 2026-12-04: Physical location = the tree (single parent); virtual locations = `kind` tokens and `ref=` collections (multiple membership). Each kind has an ordered list of homes, because one location cannot hold all items of a kind.
- 2026-12-04: Items that change place are moved with their IDs kept, never deleted and re-added (melatonin and loratadine moved Box 1 → bathroom drawer). After placement, entries are removed from the capture list. Done by hand this time; to be automated (Next Steps).
- 2026-12-04: Reorganizing is propose → approve → physically move → apply; writes logged to `changes.jsonl` with intent/done entries for cross-file operations.

## 6. Open Questions & Blockers
1. `export-scheduler` is documented in CHEATSHEET.md and referenced in `shared/manifest_bridge.py`, but `do_export_scheduler` does not exist in `src/` (checked by grep). Tracked in `HIL_todo.md`. Added 2026-06-05; still open as of 2026-12-17.
2. Version labels disagree: `pyproject.toml` 2.0.0, Manifest `__version__` 3.5.0, commit messages say v3.6; `docs/README.md` says Manifest v3.5 and Python 3.8+ vs `requires-python >=3.10`. Needs a decision on which is authoritative.
3. `MANIFEST.txt` was regenerated 2026-12-08 and is stale again: `verify_install.py` reports a bundle mismatch (checked 2026-12-17). Regenerate before next delivery.
4. Working-tree clutter in repo root (see Next Steps).
5. v3.6 shell split is incomplete: `ManifestShell` in `manifest.py` still defines 20 `do_*` methods that shadow the mixin copies, so the mixin versions never run; `do_list`/`do_show` copies have already drifted (`--style email` only in `manifest.py`). Added 2026-12-04. Blocks the consolidation work (Phase 0 in the brief).
6. Open design questions for consolidation (pointer tag name, granularity, encrypted sources, multi-kind placement, permanent tag names, inbox per house or shared): see the brief's Open questions. Added 2026-12-04.
7. The consolidation brief is gitignored by the `.gitignore` pattern `*implement*` (line 10), so the spec is not versioned. Decide: force-add it, rename it, or narrow the pattern. Added 2026-12-04.
8. `manifests/` is untracked. Its `.xml` and `.docx` files are ignored, but the `.bak-*` files are not: `git add .` would publish home inventory and a street address to the GitHub remote. Recommended: add `*.bak*` to `.gitignore`, move the folder to Drive (data; currently has no git history), keep `manifest.xsd` in the repo (code contract). Added 2026-12-09, corrected 2026-12-17.
9. Storage sites near Boston and in CT, plus the Davis and Greensboro storage units: names, addresses, unit numbers; whether Boston/CT become their own area files. Logged in `manifests.xml`. Added 2026-12-09.
10. Schema vs brief: items currently require `category`; the brief migrates to `kind` with category derived. Update `manifest.xsd` when the kind migration starts. Added 2026-12-09.
11. Point `consolidation.root` at `manifests/manifests.xml` once Phase 1 exists. Added 2026-12-09.
12. How does the consolidated view place `office` inside the Davis house? The brief allows a pointer node anywhere in a tree, but `manifest.xsd` allows `submanifest` only at the top level. Added 2026-12-17.
13. File granularity (the brief's open question 2): is one file per room now the rule, so that the bathroom and garage leave `davis_ca.xml` too? Added 2026-12-17.

## 7. Next Steps
1. Review the consolidation brief and answer its open questions.
2. Phase 0: move the 20 shadowing `do_*` methods from `manifest.py` into their mixins; add the no-shadowing guard test; commit separately.
3. Phase 1: `consolidation.py` read-only view (`consolidate`, `--all`/`--from` on search/find/list/show), with tests.
4. Taxonomy: import and prune Shopify's taxonomy into `taxonomy.xml`; Grove extension branch; synonyms.
5. Category → kind migration (house level done 2026-12-09), then classifier, container summaries, and intake (JSONL base format, `semicolon_list`, `merchant_text` and a `dictated_inventory` adapter, importer, inboxes, `place`, capture-list reconcile). Intake learns locally from `<log>` answers (correction lexicon, category/kind scorer) before any LLM call; `greensboro_vt.xml` is the golden test for dictated intake. Order and detail in the brief.
6. Implement `do_export_scheduler` (delegate to `shared/manifest_bridge.py`); resolve the HIL item.
7. Reconcile version numbers and Python requirement; regenerate `MANIFEST.txt`.
8. Clean the repo root (`git`, `main` zero-byte files, `*.bak*` files, stray `.ics`/`.txt`/`schedule_*` backups); decide on `dev/`, `misc_docs/`; move `manifests/` to Drive and add its root to `named_files`.
9. Improve Manifest `search` (added 2026-12-17; proposed, not started). Do it after step 2: the live `do_search` is the `manifest.py` copy, which shadows the one in `shell_search.py` (Open Question 5); keep only the mixin version. Scoring and matching are in `full_text_search` in `manifest_core.py`. Motivating case: `search bag` gave 6 hits and `search clip` gave the 1 wanted, but `search bag clip` is rejected.
   - Multiple terms: `search bag clip` = AND, any order, each term in any field of the same entry; quotes still mean an exact phrase.
   - Case-insensitive by default, with a flag for exact case. Today a lowercase term silently misses capitalized text.
   - Ranking: `topic` matches first, then `keywords`, then everything else. Today every matching attribute scores 2 and text scores 1.
   - Include tests; update `docs/CHEATSHEET.md` and the `search` help text.
   - Workaround until then (both words in one field, any order): `search "(?i)(?=.*bag)(?=.*clip)" --regexp`
10. Data fix in `todo2026.xml` (added 2026-12-17): the `garage` entry (id b8120107) lists its contents in `location`. Split it into one entry per item with a short `location`, so each is found by name.
11. Reconcile `todo2026.xml` with `nlg_office.xml` (added 2026-12-17): bag clips (0c339276) are now recorded in both; vacuum bags (1ea2cea4) are in the office closet but only in `todo2026.xml`.
12. Rehome the wicker basket's contents (added 2026-12-17; suggestion, not decided): about 8 items are electronics, 4 belong in the garage, and travel items have no home yet. Box 1 is already full enough to need splitting first.

## 8. Last Updated
2026-12-17T12:55:19-08:00 | manual | Fresh | Recorded `nlg_office.xml` and the move of the office closet and Box 1, the text2ics date changes, and Open Questions 12-13; corrected Open Questions 3 and 8; added Next Steps 11-12. Sections 2-7 edited, none fully rewritten.
