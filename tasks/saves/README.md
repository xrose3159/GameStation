# Starting fixtures

`baba-out-at-sea` contains the native profile produced at the untouched original puzzle. The original level bytes stay in the user's installation; the setup-only level selector chooses `142level` before handoff. These files do not contain a solution or a completed-puzzle flag.

`rally-finland-groupb-rain/season.json` is serialized by the original game's `JsonUtility` from a fixed Time Attack season. Every episode restores that season, validates its stage, direction, weather and car, and loads it through the original `RallyManager.LoadFirstStage`. No car input is applied during setup. The agent takes over at the native pre-start countdown, simulation paused and score timer zero.

Each fixture has a `manifest.json` with task ID and SHA-256 of every component. Launch rejects missing or altered files. Profiles are copied into isolated episode directories; source fixtures are never written by a game.

Terraria's `terraria-master-twins` contains original 1.4.5.6 `.wld` and encrypted `.plr` saves, created with the native serializer and loaded in a fresh GPU session. The manifest locks both save hashes and the original assembly version. A three-layer lit arena and fixed pre-mechanical loadout start at 19:30; the agent must use the Mechanical Eye. Rebuild with `scripts/build_terraria_fixture.py` under the native Python runtime.

Portal's `portal-advanced18/bootstrap.json` locks the original advanced chamber 18 BSP and Source binary hashes, native 60 Hz clock, 300-tick setup and fixed entrance. It uses an original map bootstrap rather than a fabricated `.sav`. The native map grants both portals; the private entity lump adds only an observer to the existing completion output. Every launch verifies the paused entrance. Rebuild explicitly with `scripts/build_portal_fixture.py`; changing hashes requires repeating native validation.
