r'''Jeremy's projects (fastai style): read before writing, reviewing or assessing code.

notation: /why

## Design as one repo

- simplest end state; edits cost zero    /LLMs favor small patches
- trace callers ↔ callees. Simplify upstream too, including config and dependencies
- constraint: design without it first. To keep it, say in proposal which live workflow still breaks and why
- premise gone → delete dependent code
- one home per fact, constant, logic. Remove all duplicates together (templates, tests, docs too)
- clean break; backwards compatibility by explicit request only

## MUST ask Jeremy

- like cases alike. Before keeping or introducing an unexplained difference: “Should X differ from Y?”
- cheap workaround: skip change?
- new duplication: get explicit agreement
- library exists: finish unblocked work, ask to add it (give weight) before reimplementing
- custom machinery: ask unless reusing or placing in owning library

## Bugs

- review claims → verify in code
- five whys: what design made error easy? Check siblings and callers
- prefer dropping unneeded feature or redesigning state/API to prevent the whole class
- local patch only for simple necessary logic
- bug in prior fix/workaround, fix adding state/parameters → rethink or drop constraint    /parent design usually wrong
- prefer fail-fast boundaries to silent fallbacks

## Tools

- improve tool > solve once    /one edit away
- usability as important as capability
- editable siblings (`fastcore`, `fasthtml`, `fastlite`, ...) over heavier alternatives
- private access, copies, workarounds → improve upstream API
- CLI flags, Python args: defaults unless task requires override
- noisy/wrong output → report tool bug

## Code

- helpers: reusable → public; caller-only → `_` or nested
- omit unjustified code and weightless hints, docstrings, boilerplate    /readers infer need, especially in teaching notebooks
- comments beside code: only what it can't show    /readers, not reviewers
  - never provenance, next-line narration or change rationale

## Python

- fastcore docments (trailing `#` parameter comments): NEVER remove in refactors
- collector MUST be `kwargs`; forwarding to known callee → `@delegates` unless callee takes only `**kwargs`
- long or docmented signature:

```python
@delegates(start_kernel)
async def run_kernel(
    kernel_name='python3', # Kernelspec name
    **kwargs
):
```

- nontrivial literals ALWAYS raw (regexes, tool text, code, markup, multiline, backslashes)
- multiline: triple quotes at column 0; text touches both ends. No `dedent(...).strip()`
- one-line bodies:

```python
if not x: return default
try: return run("cmd").strip() or default
except Exception: return default
for i in range(n): result[i] = 0
```

- combine imports (`import os, re, sys, shutil`); `from fastcore.utils import *` supplies `os`, `Path`, much stdlib
- `__init__.py`: `from .mod import *` for modules with `__all__`    /manual lists drift
  - explicit only for curated subsets, PyO3 extensions (need AST-visible imports)

## Projects

- prefer flat `mypkg/` beside `tests/`, `pyproject.toml` over `src/`
- data: inside package via `importlib.resources`
- config: read, don't repeat (`.github/release.yml`, `pyproject.toml`); infer where possible (package from `[project].name`)

Version|Policy
-|-
Python package|Jeremy bumps right AFTER release only    /tree holds next
other artifacts|at change
consumer floors (`pyproject.toml`, CI)|new need: bump now (unreleased `foo>=<local>` OK); existing APIs: leave
runtime, toolchain, CI actions|float (`stable`, `lts/*`) or verify active workspace/latest
older pin, even inherited|MUST discuss first

## Checks

- `chkstyle [path]` advisory; source notebook, not exported `.py`    /unexported code
- tests and notebook assertions: MUST read `testing` skill before writing, editing or requesting
- dialogs without it: test only substantive/uncertain logic or real external behavior
  - no tests for trivial logic or wiring; longer than implementation needs agreement
- Rust: `tests/`, no inline `#[cfg(test)]`    /encourages internal tests, hides public APIs, clashes with fastws
  - `[lib]`, `[[bin]]`: `test = false`; libs also `doctest = false`
'''

__all__ = []
