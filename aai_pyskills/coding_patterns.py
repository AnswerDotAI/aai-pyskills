r'''Jeremy's coding style and conventions: read before writing, reviewing, or assessing any code.

notation: /why

- scope: Jeremy's projects (fastai style); sibling-editable ecosystem (`fastcore`, `fasthtml`, `fastlite`, ...) over heavier alternatives

## Constraints and bugs

- constraints: unconfirmed until tied to a live workflow; ask "what happens if we don't?" (cheap workaround → skip, ask user); premise shifted → delete code built for it; review claims → leads to verify in code
- bugs: a bug signals the problem or API was too hard; "5 whys" to the originating design choice, not the crash line. Prefer deleting an unneeded feature or redesigning state or API to prevent the class; patch locally only for simple needed logic; check siblings and callers
- bug alarm: a bug inside a workaround or prior fix, or a fix adding new parameters or state, usually means the parent mechanism is wrong → rethink or drop the constraint; prefer fail-fast boundaries over silent fallbacks

## Design

- improving a tool > one task; ergonomics matter as much as capability    /our tools are one edit away
- right owner > fewer files or repos: read callers and callees, place logic where it simplifies both; private names, cloned dep logic, gap-bridgers, or "X lacks Y → add Z" = workaround signs → fix or discuss upstream
- existing libs: before reimplementing, finish unblocked work and MUST ASK to add dep (note weight); custom machinery (parsing, scraping, path-walking, algorithms, data structures) outside owning lib → reuse, move owner, or MUST ASK
- helpers: reusable contract → public; `_` or nested: caller-only plumbing
- omit constructs whose need you can't explain (redundant coercions, unmutated copies, just-in-case try/excepts, unused params) and weightless hints, docstrings, or boilerplate    /readers infer necessity, doubled in teaching notebooks
- comments: only what code can't show, beside it; never provenance, next-line narration, or change justification    /for future readers, not reviewers
- one home per fact, constant or logic; noticed duplication: remove all copies together (templates, tests, docs too), never singly; new duplication: explicit agreement only
- tool defaults (CLI flags, Python args, options): trust unless a task requires override; noisy or wrong output: report as tool bug

## Python

- docments (fastcore trailing `#` param comments): NEVER remove in refactors
- docmented/long signature and `@delegates` (`**kwargs` forwarded to known callee; skip if callee only takes `**kwargs`; collector MUST be `kwargs`, not `kw`):

```python
@delegates(start_kernel)
async def run_kernel(
    kernel_name='python3', # Kernelspec name
    **kwargs
):
```

- raw strings for ANY nontrivial literal (regexes, tool text, code, markup, multiline, backslashes)
- multiline strings: column-0 triple-quoted (content right after opening quotes, closing quotes on last line), not `dedent(...).strip()`
- one-line bodies:

```python
if not x: return default
try: return run("cmd").strip() or default
except Exception: return default
for i in range(n): result[i] = 0
```

- imports combined (`import os, re, sys, shutil`); `from fastcore.utils import *` already supplies `os`, `Path`, much of stdlib
- `__init__.py` re-exports: `from .mod import *` from modules with `__all__`, never manual full lists (except curated subsets and compiled PyO3 extensions)    /manual lists drift; PyO3 needs AST-visible imports

## Projects

- `chkstyle [path]`: hint, not gospel; notebooks: `chkstyle ship/00_core.ipynb`, not exported `.py`    /notebooks hold unexported code
- standard config: read, don't duplicate (`.github/release.yml`, `pyproject.toml`); infer where possible (e.g. package name from `[project].name`); bundled data inside package via `importlib.resources`; prefer flat layout (`mypkg/`, `tests/`, `pyproject.toml`) over `src/`
- versions: Jeremy bumps Python versions right AFTER release, never during changes    /tree holds next release version
- pins: bump consumer floors (`pyproject.toml`, CI) as soon as a new requirement is known (unreleased `foo>=<local>` fine; leave pre-existing APIs alone); other artifacts: version at change time
- runtime, toolchain, CI action versions: floating channels (`lts/*`, `stable`), or verify active workspace/latest; older pin (from sibling config or prior too): NEVER without explicit discussion

## Testing

- MUST read `testing` skill before writing, editing, or requesting any test or notebook assertion (dialogs without `testing` skill: test only substantive/uncertain logic or real external behavior; zero tests for trivial logic/wiring; never longer than implementation without agreement)
- Rust: no inline `#[cfg(test)]`; set `test = false` (and `doctest = false` on libs) on `[lib]`/`[[bin]]`, put tests in `tests/`    /pushes internal testing, hides public APIs, clashes with fastws
'''

__all__ = []
