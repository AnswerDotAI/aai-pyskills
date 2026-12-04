r'''Review and improve existing fastship notebooks with chkstyle. Read with `doc(chkstyle.skill)` first.

notation: /why

- read first: `chkstyle.skill`, `fastship.notebooks`, `testing` skill, `aai_pyskills.coding_patterns`; `aai_pyskills.write_docs` for prose
- aim: clarity and maintainability, not zero warnings; one coherent change set (simplify, add/move lessons, drop dead code/tests, or convert to pure `.py`)
- pragmas: NEVER add `# chkstyle:` without explicit user agreement (`chkstyle.skill` owns placement/scope)

### Triage and mechanical fixes

- dirty tree: snapshot scoped notebooks + generated files to temp dir; diff against snapshot AND git    /separates pre-existing work
- triage: `chkstyle --summary`, `Issues.view()` on notebooks; unknown rule → README; missing finding → config
- `--fix`: read target sections (examples too) first; on formatting test inputs or style-contrast files: skip, `--fix-rule`, hand-edit, or propose pragma; elsewhere try `chkstyle --fix --fix-rule all` first → check git/snapshot diff before further edits → fix `chkstyle` bugs/gaps at source before reverting hunks; revert only broken dynamic imports or intentional layouts
- judgment calls (structure, breaking deletions, pragmas): separate from mechanical fixes; per file, batch all with code and plain-English reasons (no bare rule IDs), holding edits until settled
- dead/unused: check repo refs for `_`-prefixed or unreferenced notebooks (`ship-test` skips `_`) and unused broken exports; propose delete vs repair

### Structure and refactors

- findings: questions, not cell quotas; judge readability apart from scores; read existing md+code pairs (valid pairs can still teach nothing)
- `long-implementation-run`: unhide blocking `#| hide` example; tighten or drop obsolete `requires-python` backports (audit callers); split clear helper/`@patch`/API and teach; coherent ops can exceed limit (small private helpers need no lesson; cell merges don't change score); unresolved → show code and discuss
- pure `.py` (`fastship.guidance`): short module with narrow public API behind cohesive private internals → consider literate `.py` over forced splits or ignores
- split/example rules (`long-exported-cell`, `too-many-defs`, `long-example-cell`, `example-run`): split by concept when each part teaches, not by line count or empty prose; keep coherent examples when splitting obscures cleanup or point
- imports (`mixed-imports`, `exported-import-nonexport`): check downstream imports and re-exports in `.py` AND notebooks before moving/dropping    /local usage hides compat imports
- refactor: preserve signatures, docments, decorators, async, behavior (`@patch`: receiver annotation; 0-arg `super()` → `super(Cls, self)`); extract coherent decisions or reusable public logic, not state-shuttling wrappers or checker-invented APIs    /shorter ≠ clearer
- exported `def`/`class` prose: after def, scoped to that symbol (not earlier constants/helpers)    /`show_doc` starts at def
- bugs & contracts: fix clear local bugs (pre-existing too) and superseded idioms; unreachable/fallback-masked fixes → verify callers and sibling contracts; failing new assertion → check existing behavior and callers first; raise repo-wide migration leftovers with user
- hidden tests & gaming: avoid `#| hide` inline tests (use `pytest` for setup-heavy checks instead); never `#| hide` substantive code or lessons to silence checks, pad toward zero warnings, or silently weaken rules; relocated passing checks verify before AND after without manufactured failure    /moving ≠ new behavior

### Execute and validate

- external ops: inspect unfamiliar notebooks before running; review never authorizes messages, remote mutations, or credentials
- mixed safe + auth/mutating cells: select safe cells + prerequisites explicitly; save only executed outputs; partial run ≠ full pass
- verify: reread changed sections in order (stored outputs + stderr; trace moved display-method deps and calls)    /rich reprs can fail despite clean runs
- finish: regenerate exports, run changed notebooks and relevant pytests (and `ship-docs --strict` if docs or module placement changed; rerun dependent checks in fresh processes after parallel exports), rerun `chkstyle`, inspect final diff including generated files
'''
