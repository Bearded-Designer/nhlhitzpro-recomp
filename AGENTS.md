# Codex guide for NHL Hitz Pro · Hitz Eras

## Start here

The active project is **Hitz Eras Test 06** on `hitz-eras-2026-27` in this fork. Check the current branch and working tree before editing. Keep work on the Eras branch or a descendant unless directed otherwise. The repository root contains the upstream PC recomp of the **US Xbox** game. Our offline Exhibition mod lives in [modernization](modernization/README.md). Read the [Test 06 guide](modernization/Hitz_Eras/README.md) before changing game data or native code. Earlier demos in `previews/` and installers in `legacy/` are historical.

Preserve the original arcade gameplay. Focus on modern rosters, player calls, presentation and lineup control. Leave AI, collisions, rules, speed and simulation logic alone unless explicitly requested. Keep the classic era playable. The rotating slots are designed for fresh offline Exhibition games. Avoid using them in Franchise, online play or saved rosters.

## Arena reference material

For rink, lighting, celebration or crowd work, open the [arena reference guide](modernization/Arena_References/README.md) first. Match the home code in [Teams.csv](modernization/Arena_References/Teams.csv) to the photo and video indexes. Use the owner’s connected Google Drive under `Hockey stuff/NHL Arena References 2026-27` and look up the reference ID in `Drive_files.csv`. Keep private media and Drive links out of this public fork. Cite IDs and timestamps when reporting observations. Separate video time, game time and proposed behavior.

## What exists and where to edit

Paths below are relative to `modernization/Hitz_Eras/Engine/` unless stated otherwise.

- **Team selection.** `eras.py` fits 30 classic and 32 modern choices into 30 physical slots. Atlanta and Phoenix rotate for Winnipeg, Utah, Seattle, Vegas and same-franchise matchups. Keep the picker and native F1 team indices in sync. Test classic Anaheim against modern Anaheim as well as two expansion teams.
- **Roster and ratings.** The 2026–27 snapshot through December 16, 2026 has 736 roster slots. `lineup.py` consumes `league.csv`, `changes.csv` and `depth.txt`. `ratings.py` uses `season.json`. Keep the player order, stats, IDs, pronunciation data and call keys aligned. Update `sources.csv` when refreshing inputs. The ratings CSVs are exports. Attribute offsets and goalie mappings still need in-game confirmation.
- **Lineups.** `play_eras.py`, `picker.html`, `line_editor.js`, `stats.js` and `profiles.py` handle the browser picker, saved presets, JSON transfer, starters and goalie swaps. `eras_game.py` stages a separate copy. Preserve rollback, interrupted-session recovery and restoration of both lineup tables on normal exit. Check the standalone HTML separately when changing the picker.
- **Arenas.** `arenas.csv`, `Authoring/`, `Rinks/` and `rink.py` provide 32 concepts and 162 compiled graphics. The offline previews show intended artwork. In-game placement needs a confirmed local map. `team_art.py` inventories jersey and logo textures only.
- **Native presentation.** `arena.py` supplies audio cues. `Native/eras.patch` adds the F1 restart menu, capture, lighting and crowd mix. Effects react to audio reads and can trigger during replays. They do not replace the spectator models. `build_f1.py` checks out upstream revision `3d9d595` and a pinned toolkit under `Native/work/`. Edits to the root native tree alone will not reach this build. Maintain the patch against its pin and check that it applies cleanly.
- **Anaheim renderer.** [Anaheim-Test.cmd](modernization/Hitz_Eras/Anaheim-Test.cmd) stages modern Toronto at Anaheim by default. Read [the native guide](modernization/Hitz_Eras/Engine/AnaheimNative/README.md) and [browser guide](modernization/Hitz_Eras/Anaheim/README.md). The separate Windows build layers reactive lighting, an optional event banner, Ctrl+7 demo and F9 reports onto Test 06. No IDs ship. A local verified map can target two ribbons, one screen and a full ice sheet. Power plays require manual signals. Keep local maps, captures and diagnostics ZIPs out of Git. The patch, cross-compile, portable native and browser checks passed. Windows linking, runtime shader compilation, cue timing, actual surfaces and performance remain unverified. The 3D preview bowl and camera fit are separate.
- **Audio.** `Content/media.json` indexes 6,684 synthetic broadcast and PA clips. `speech.py` handles speech tables. Separate [ComfyUI workflows](modernization/Hitz_ComfyUI_Overnight/OVERNIGHT.txt) support two casts, including Len and Gus. Generate WAVs locally ahead of play on the RTX 4090. Keep playback independent of ComfyUI and inference. [Local Booth](modernization/Hitz_Local_Booth/START_HERE.txt) is a separate audition tool.

## Next work

Use the user's current task first. For open-ended work, start with the first applicable item below. Treat these as pending until verified.

1. **Validate Test 06 on Windows.** Launch a fresh Exhibition with classic Anaheim away and modern Anaheim home. Use the Bench test preset and confirm Vatrano, Solberg and Husso start. Check the names actually heard, save and reload the lineup, then restore Default. Compare with `--stock-ratings` and `--stock-audio` separately. Verify player attributes in-game and confirm the classic side stays intact.
2. **Finish the audio pass.** Check mismatched or silent names and PA calls. For the optional casts, run workflows 00 and 06 before the full 07 batch. Check pronunciation, coverage, resume behavior and packaged playback with ComfyUI closed. Track the original custom-team silence separately using `modernization/previews/Hitz_Franchise_Check.html`. That diagnostic does not establish a fix.
3. **Map and verify art.** Run `Map-Rinks.cmd` locally, identify one board first and export `rink_map.json` beside `Eras.cmd`. Verify home-team changes, rotating slots and a classic reset before expanding coverage. Use `Map-Team-Art.cmd` for jersey and logo IDs. Modern uniforms and official logos remain pending. Preserve personal overrides and leave unknown IDs unmapped.
4. **Check the native build and visual quality.** Build with `Eras-F1.cmd` on Windows using the documented toolchain. Test F1 restart, F5 automatic/forced activation, F6 lighting, F7 crowd and F8 celebration. Compare the same scene with effects off and on. Watch for washed-out ice, affected UI, missed cues, replay triggers and frame-time regressions.

## Verification and local data

From the repository root, these checks need no game installation. Use Python 3.9+ for the launcher. Substitute `py -3` on Windows.

```sh
python3 modernization/prepare_audio.py
cd modernization/Hitz_Eras/Engine
python3 test_rinks.py
python3 -c "from lineup import clubs; from ratings import season; teams = season(clubs()); assert len(teams) == 32 and all(len(t['players']) == 23 for t in teams.values())"
```

The first command joins the tracked parts and checks both audio hashes. The rink test uses synthetic IDs. For private-data tests, stay in the Engine directory and set `HITZ_FIXTURES` to an absolute path outside Git containing the nine unmodified files listed in `Content/media.json` under `originals`, all in one flat folder. The examples use shell syntax.

```sh
python3 test_eras.py "${HITZ_FIXTURES:?Set HITZ_FIXTURES}" Content
python3 test_eras_picker.py "$HITZ_FIXTURES"
python3 test_lines.py "$HITZ_FIXTURES" Content
python3 test_arena.py "$HITZ_FIXTURES"
```

- Keep the clean installation read-only. Preserve hash checks, stock fallbacks and user saves. Never commit game dumps, extracted databases, original audio, private reference WAVs, texture captures, scan reports, generated game code, models or local paths to this public fork. Check the staged diff before committing.
- The optional ComfyUI installer verifies nine private clips. See [audio setup](modernization/README.md#record-a-voice-pack) for local restoration. The standard Eras launcher works without those references.
- If private files, Windows or GPU access are missing, run relevant portable checks and report what remains untested. Distinguish file validation, preview results and in-game results. Update this guide when a milestone changes or a pending item is verified.
