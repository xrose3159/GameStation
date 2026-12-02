# Third-party software and assets

## Redistributed in this repository

| Component | Location | License |
| --- | --- | --- |
| VISTA | `third_party/vista` | MIT (see `third_party/vista/LICENSE`) |
| GameBench patches to VISTA | `third_party/vista/GAMEBENCH.patch` | MIT, same copyright holders |

## Redistributed in the Docker image (not in this repository)

| Component | How it is obtained | License |
| --- | --- | --- |
| osu!lazer client | Official GitHub release AppImage, SHA-256 pinned in `docker/Dockerfile` and `docker/games.lock.json` | MIT. Default bundled assets are CC BY-NC; they are used only to render the client, not redistributed separately. |
| Ubuntu packages (Xvfb, Mesa, Mono, JDK, …) | Distribution package manager during `docker build` | Their respective licenses, shipped with the packages. |

No beatmap, song, `.osz` archive or game asset is included in the repository or
the image. `scripts/fetch_osu_charts.py` downloads beatmaps from URLs recorded
in `integrations/native_osu/charts.json` and verifies the pinned SHA-256; the
music and chart remain the property of their authors.

## Not distributed: commercial games

The benchmark supports nine original desktop games. Eight are commercial and
are **not** distributed in any form:

- Baba Is You
- art of rally
- Terraria
- Kingdom Rush Frontiers
- Into the Breach
- Overcooked! 2
- Portal
- Slay the Spire

`docker/games.lock.json` records SHA-256 fingerprints of the Linux installers
used for the published numbers. A fingerprint identifies a build; it grants no
right to copy or redistribute it. The installer refuses unpinned archives unless
the operator passes `--allow-unpinned`, and it never downloads a game. Users must
obtain their own legally purchased copies.

## Model providers

The benchmark calls a model API only during `run`. No model weights, API keys or
provider SDK data are distributed here. Model outputs produced during an
evaluation belong to the operator and remain subject to the model provider's
terms.
