# VISTA source used by Gamebench

Upstream: <https://github.com/joshhhhhan/VISTA>

Commit: `c97c354f0a8948256545a3e8850a1848f8e5b8c1`.

This directory contains the complete upstream `src/` Python package and its
original LICENSE, README.md, and pyproject.toml (89 files). Deployment scripts,
Dockerfiles, and the demonstration GIF are not included. The MIT copyright and
license remain in [LICENSE](LICENSE).

GitHub clone/archive endpoints were unavailable during acquisition. Files were
obtained from the fixed-commit GitHub source pages (and the previously archived
fixed-commit files), reconstructed without changing their bytes, and checked
against each Git blob SHA in the previously recorded upstream tree. Every
unmodified file matches that tree. The upstream blob hashes and resulting
SHA256 values are in [GAMEBENCH.lock.json](GAMEBENCH.lock.json).

Only two upstream files have local changes, recorded in
[GAMEBENCH.patch](GAMEBENCH.patch):

- `profiles.py`: permit an explicitly named `api` transport.
- `runtime.py`: accept an optional task-context factory; the default remains
  the upstream TaskContext.

The factory lets `harness/vista_worker.py` add `observe_after_ms` to upstream
memory/inspection tools while calling the original handlers. It does not
replace the implementations of history, inspection, pixel sampling, notes,
runtime schema validation, acknowledgements, budgets, or evidence storage.

`harness/vista_backend.py` checks the source and patch fingerprints before
starting the runtime. Changes to this directory must be reviewed together with
an updated patch and source lock. Do not silently fall back to a different
installed `vista` package.

Gamebench loads this source in a dedicated Python 3.12 process with Pillow and
jsonschema. It does not install the full upstream ARC dependencies, old
Playwright, or official CLI runtimes into the native GPU environment. This is
an actual upstream-core integration with a custom API transport and realtime
task driver, not a reproduction of the official Codex/Claude CLI experiments.

See [the integration guide](../../docs/vista-backend.md) for running the three
native games and the exact behavior differences.
