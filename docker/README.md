# Docker: model-only GameBench runtime

The image provides the runtime for evaluating a model on the nine registered
games. It ships **no commercial game binaries** and **no playable desktop**: the
only bundled game client is osu!lazer (MIT), and every other game must be
installed from files you obtained legally.

## Build

```bash
docker build -f docker/Dockerfile -t gamebench:0.2 .
```

The build installs Ubuntu 22.04, Xvfb with software Mesa (llvmpipe), i386
userspace for Portal, Mono (for the Terraria and osu! observers), a JDK (for the
Slay the Spire judge), the Portal 32→64-bit GL bridge packages, and the pinned
osu!lazer AppImage. It runs the Mono and Portal runtime checks at build time, so
a broken toolchain fails the build rather than a scored run.

The build needs network access to download distribution packages and the osu!
AppImage; the resulting image does not contact the network except for the model
provider you configure and the optional osu! chart download.

## Install your games

Put the installers or archives you legally own in one host directory and mount
it read-only at `/games`:

```bash
docker run --rm \
  -v /path/to/installers:/games:ro \
  -v gamebench-cache:/opt/gamebench/games \
  gamebench:0.2 install
```

`install` matches each file against the SHA-256 recorded in
`docker/games.lock.json`, refuses anything else unless you pass
`--allow-unpinned`, extracts it into a private cache and writes `env.sh` with the
`*_GAME_DIR` variables. See the main README for the per-game installer formats.

Slay the Spire is installed as a directory (`--spire-dir`). osu!lazer is
already in the image at `$OSU_GAME_ROOT`; its beatmaps are not, because songs
and charts are not redistributable:

```bash
docker run --rm \
  -v gamebench-cache:/opt/gamebench/games \
  gamebench:0.2 charts
```

Each `.osz` is downloaded from the URL recorded in
`integrations/native_osu/charts.json` and verified against its pinned SHA-256.
Run this before `doctor`/`run` if you evaluate osu!mania: without the archive,
`doctor` reports the osu tasks as not ready. Charts are written to
`$OSU_DOWNLOADS_DIR` inside the mounted cache, so they survive the container.
To install charts offline, put the archives on a mounted directory and pass
`--offline /charts` (the volume must be writable).

If you keep the cache in a named volume, each `docker run` must mount it as
shown; alternatively bind-mount a host directory.

## Run an evaluation

The model profile is a JSON file (see `configs/model-profile.example.json`). Mount it
read-only and write episodes under `/results`:

```bash
docker run --rm \
  -v gamebench-cache:/opt/gamebench/games \
  -v "$PWD/profile.json:/profile.json:ro" \
  -v "$PWD/results:/results" \
  gamebench:0.2 run --profile /profile.json --output /results/run-01
```

`run` executes the full task bank (`integrations/run_bank.py`) and writes
`bank-result.json` next to the per-task episode directories. Use `--games`,
`--tasks`, `--repeats`, `--jobs` to scope it.

Other commands:

| command | purpose |
| --- | --- |
| `list` | registered tasks and their games |
| `doctor` | per-task prerequisites, assets and renderer |
| `verify` | which games are currently installed |
| `suite <list\|doctor\|smoke\|run\|score>` | single-task interface |
| `charts` | download/verify osu!mania charts |

`doctor` and `list` never call a model. `run` and `suite run` require a profile
with an API key; pass it with `-e` or a mounted env file, never bake it into the
image.

## Rendering

`BENCH_NATIVE_RENDERER=software` (the default) uses Xvfb plus llvmpipe. This is
enough for the 2-D and light 3-D games and for smoke tests. art of rally, Portal
and possibly others are slow or unusable without a GPU; see
`docs/gpu-rendering.md` for the VirtualGL/EGL path. Portal additionally needs the
32-bit Mesa → virgl bridge packages installed in the image and, in the current
harness, a 64-bit EGL stack.

## What the image deliberately does not do

- No VNC, RDP, SPICE, X11 TCP port or input forwarding is installed or exposed.
  `Xvfb` is started per episode with `-nolisten tcp` and dies with the episode.
- No game is started by the entrypoint. Only the benchmark's model loop starts a
  process, and it stops at the end of the episode.
- No game binary or chart is redistributed. The image only verifies and installs
  files supplied by the user, with the single exception of the MIT-licensed
  osu!lazer client.

## License

The benchmark code is Apache-2.0. VISTA is MIT (`third_party/vista`). osu!lazer
is MIT, but its bundled default assets are CC BY-NC; game names, installers,
songs and beatmaps remain the property of their owners and are not distributed
by this image. See `NOTICE` and `THIRD_PARTY_LICENSES.md`.
