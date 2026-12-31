# Anaheim · Windows arena test

Run **[Anaheim-Test.cmd](../../Anaheim-Test.cmd)** in the extracted Hitz_Eras folder. It checks the kit and offers a menu. The [quick guide](../../Anaheim-test-guide.txt) covers installation. Keep a clean US recomp installation as the source. The test uses the Test 06 Exhibition working copy and builds its own executable from your game files.

## First game

1. Use a short writable extraction path. The first build needs 64-bit Python 3.12, Git, CMake with the VS 2022 generator, Visual Studio 2022 Desktop development with C++ and the Windows SDK. It needs internet for the pinned source, toolkit and Python dependencies. See the [Test 06 requirements](../../README.md#optional-in-game-eras-tab).
2. Choose **1**. The launcher stages modern Toronto away and modern Anaheim home. Select the same two clubs in a fresh offline Exhibition. The profile follows the launcher's home team. It cannot detect different selections inside the game.
3. Once on the ice, press **Ctrl+7**. Look for the event banner and moving color near the edges. Compare the home goal with the visiting goal. The 24-second visual test runs on real time, leaves the score alone and needs no mapping. **Ctrl+0** exits early. This is separate from the [browser show](../../Anaheim/README.md).
4. During play, compare F6 off and on from the same angle. Check the puck, bright ice, uniforms, menus and replays. Try F8 and watch for the home wash. Test an actual goal separately to check PA timing.
5. Press **F9** from two angles, allowing several frames after each. Close the game normally. The menu's **7** creates a local diagnostics ZIP. **5** opens the working data folder.

The ordinary Eras-F1.cmd and Eras.cmd launchers remain available. Their builds do not include this Anaheim module. Select **Original** in the optional picker or pass `--effects off` to disable the effects for the whole launch. Menu **6** skips reactive surface overrides and leaves the regular lighting test enabled.

### Controls during play

Use the top number row with Ctrl. The game must have focus. Close the F1 menu first.

| Control | Effect |
| --- | --- |
| F5 | Toggle forced activity if automatic cues are missing. Toggle again for automatic activation. |
| F6 / F7 | Toggle lighting and presentation / crowd mix independently. |
| F8 | Home goal test via the normal PA cue path. Allow over six seconds between tests. |
| F9 | Request one draw report for the next complete frame when reporting is enabled. |
| Ctrl+1 | Pregame lighting with a staged return to live ice. |
| Ctrl+2 / Ctrl+3 | Set Anaheim / visiting power play. End early with Ctrl+0. |
| Ctrl+5 / Ctrl+6 | Preview home pressure / visiting goal. |
| Ctrl+7 | Run the 24-second visual test. This replaces any current manual cue. |
| Ctrl+8 | Toggle the compact event banner. It starts on with menu 1 and off in capture mode. |
| Ctrl+0 | Clear manual effects and ignore earlier cue timestamps. New audio reads can trigger effects again. |
| Ctrl+4 | Optional intermission look. Omitted from the demo because play pauses. |

The demo starts with the introduction, clears the projection, then shows pressure, a visiting power play, a shorthanded home goal, the continuing advantage, a visiting goal and live play. The example follows the event order in [ANA-01](../../../Arena_References/Observations.csv) and the [period-two game log](../../../Arena_References/Anaheim_game_clock.csv). Its durations are compressed design values. The demo does not simulate crowd audio or update team statistics.

**Automatic events.** Player calls activate the house effect. Excited calls and home or visiting PA goal reads drive different responses. Reads may arrive early, be cached, or recur during replays. The six-second cooldown reduces repeat goal cues from one side. The live audio-driven look fades between 32 and 35 seconds of silence unless forced. For a cleaner test during play, hide the optional event banner with Ctrl+8.

**Manual advantage.** There is no verified penalty signal. Use Ctrl+2 or Ctrl+3 at the whistle. The selected advantage lasts up to 120 real seconds. A goal cue for the advantaged team ends it, and a shorthanded goal returns to the selected advantage. A fresh manual cue replaces the previous one. Press Ctrl+0 to correct the presentation after a replay, a reversed goal or a whistle. These are presentation rules only. There is no game clock reader.

## What needs a map

The lighting shader works on the rendered image. Its masks favor darker areas away from the center, the top and bottom HUD bands and bright ice. Other dark details can pick up color. The optional on-screen banner works independently of the in-arena screen. The table below describes additional effects only when suitable dedicated textures exist.

| Role | Supported source | Effect |
| --- | --- | --- |
| ribbon1, ribbon2 | Horizontal strips, 64–2048 pixels wide and 8–256 high, at least 4 times as wide as high | Moving wash, mixed bands for power plays and solid orange for a home goal. One ID can serve two physical levels if reused. |
| screen | One complete video face, 64–2048 pixels on each axis, ratio 1:3 to 3:1 | Original graphics for pressure, either goal, either power play and stoppages. Live play returns to the original face. |
| ice | One complete sheet with the same size limits as screen | Pregame faceoff rings and a home-goal oval on a preset path. Length runs along the longer texture dimension, or Y for a square. |

The screen does not stream video or read scores. The oval does not track a skater. A tiled ice layer, shared texture atlas, live render target or scoreboard built out of several draws may have no usable mapping. Leave those roles empty. Every use of a mapped ID can be affected. Full arena geometry, camera tracking and spectator replacement remain outside this build.

### Verify one surface at a time

1. Choose menu **2** for a capture game. This ignores the Anaheim map and saves private BMPs in the working copy's data/rink_capture folder. Expect extra disk activity and possible hitches. Capture two F9 reports from different angles during gameplay, then quit.
2. Use **5** to locate the files and **3** for [Review-Draws.html](Review-Draws.html). Add both reports and matching original BMPs. The reviewer checks actual BMP dimensions and IDs. A shared ID is a candidate only. Inspect the art, placement, repetition and other uses. Start with a single dedicated ribbon.
3. Confirm that role and save **Anaheim-surfaces.json** beside Anaheim-F1.cmd in Engine/AnaheimNative. Back up any older file. Choose **C** to check its format and **1** to retest. Compare F8 with F6 disabled, test a replay and take a new F9 report. Choose **6** to bypass the map if anything else changes.
4. Add another role only after verifying the first. The optional [Map-Rinks](../../README.md#make-a-map-locally) workflow in menu **4** handles static boards, center art and ads via rink_map.json beside Eras.cmd. Existing hi-res replacements have priority. Do not assign both systems the same ID.

The map has schema `anaheim.surfaces.v1` with any nonempty subset of ribbon1, ribbon2, screen and ice. IDs must be unique, 16 hex digits and neither all zero nor all F. An invalid map prevents that launch. No surface is selected by default. Each active texture keeps its dimensions, alpha, sampling, UVs and mip choice. Uploads are limited to one per 34 ms for ribbons and per 67 ms for the other roles, or 160 ms above one megapixel. State changes can update earlier. Restoring live ice bypasses the upload delay. Allocation failures leave the original view available.

## Reports

With `--draw-report` the data folder receives anaheim_cues_*.csv for presentation state changes and a heartbeat, capped at 7,200 rows. The advantage field uses 1 for home, −1 away and 0 for even. The selected_views bit mask records attempted bindings since the last row. Add 1 for the first ribbon, 2 for the second, 4 for the screen and 8 for ice. The interval and frame counters can reveal stalls. Capture overhead affects these numbers.

F9 writes anaheim_draws_*.csv with up to 4,096 prepared draws. CPU bounds can be absent for GPU processing. The width and height are render-target dimensions. Neither a chosen view nor a recorded draw guarantees visibility. Menu **7** includes the latest compatible cue log and up to four recent F9 reports by modification time, possibly across sessions, plus the current kit signature. It excludes captures and user paths. Nothing is uploaded. Keep reports and game assets outside Git.

## Advanced launch and verification

From the Hitz_Eras folder, try the following commands.

```bat
Anaheim-Test.cmd --check
Anaheim-Test.cmd --play --reduced-motion
Anaheim-Test.cmd --play --picker
Anaheim-Test.cmd --play --cues Anaheim\Anaheim-lights.json
Anaheim-Test.cmd --play --no-surfaces
Anaheim-Test.cmd --capture
```

Anaheim-F1.cmd in this folder launches the native picker directly. It accepts `--draw-report`, `--broadcast`, `--surfaces PATH` and `--no-surfaces`. One or two explicit `--ribbon-id HEX16` arguments replace the default map for that run. The preview's saved lighting profile supplies color, wash and timing values where supported. Its global camera, house and beam settings remain browser-only. Power-play timeout and demo timing are independent. The wrapper builds a combined patch and cache in its own ignored Native folder. The original Test 06 patch stays intact.

From Engine/AnaheimNative run these portable tests. The checkout must contain pinned commit 3d9d595. The C harness uses a C11 compiler and glslangValidator when available. The reviewer test uses Python Playwright with Chromium.

```sh
python3 test_tonight.py
python3 test_reviewer.py
python3 test_bridge.py /path/to/nhlhitzpro-recomp
cc -std=c11 -O2 test_art.c -lm -o test_art
./test_art
```

The combined patch applied and reversed against the pin. Portable tests used synthetic signals, stand-in D3D resources and generated images. The renderer compiled to a Windows x64 object against toolkit f0f8a46, and the shader entry points compiled to SPIR-V. Windows linking, Microsoft's runtime shader compiler, actual gameplay, surface IDs, replay behavior and frame times still require the local test.

See [the reference notes](../../Anaheim/REFERENCES.md) for observations and design choices. ANA-CLIP-02 at 7.10–8.60 s informed the ice-first recovery. ANA-CLIP-03 at 4.35–4.68 s informed the staggered display changes. ANA-01 at 06:04, 06:06 and 06:36 informed the orange bands, oval and restrained visitor response.
