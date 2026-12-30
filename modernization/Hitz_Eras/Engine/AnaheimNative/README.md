# Anaheim lighting test · Windows D3D11

This optional [Test 06](../../README.md) build follows the **modern Anaheim home team** selected in the Eras picker, even in a borrowed slot. Home goal cues bring up a steady orange wash at the frame edges. With verified texture IDs, the same cue turns up to two dedicated arena ribbons solid orange. Visiting goal cues preserve the house colors. The central play area, brightest ice, top and bottom HUD bands, and the F1 overlay are protected by screen-space masks. Dark equipment or in-game menus near the edge may still pick up color.

## What the references show

| Indexed observation | Native design choice |
| --- | --- |
| [ANA-01](../../../Arena_References/Observations.csv) at 06:04 in the condensed video shows two solid orange ribbon bands behind clapping fans. [ANA_05_Display](../../../Arena_References/Photos.csv) identifies two ribbon levels. | The built-in preset targets `#ff580e`. It rises over 350 ms, holds through 6.075 seconds, then fades through 8.1 seconds. Color and timing are design values. One ID can serve both levels if the game reuses it. Separate surfaces can use two IDs. |
| ANA-01 at 06:36 shows visiting skaters turning into the corner and several spectators behind the glass still seated. | A visiting PA cue releases any previous home hold. A faint accent in a small left-edge mask suggests a local response. The mask does not identify seats or alter spectators. |
| [ANA-CLIP-03](../../../Arena_References/Honda_Center.csv) at 4.35 and 4.68 seconds shows bright ice as the displays change. [ANA_02_Ice](../../../Arena_References/Photos.csv) identifies a neutral white surface. | The final-image pass adds light to darker edges. It leaves the bright ice alone and applies no global dimming. There is no projection or skater tracking. |

The times above refer to the edits and phone clips. The [game clock](../../../Arena_References/Anaheim_game_clock.csv) records the goals at 04:48 and 03:49 remaining in period two. Those clock values are reference points only. The renderer listens for audio reads and F8. It never derives a score, penalty, advantage, result or game clock from them.

## Try it

1. Use a short, writable checkout on the gaming PC. Follow the [Eras setup and audio instructions](../../../README.md). Use a clean US recomp installation and the Windows source-build tools listed in the [F1 instructions](../../README.md#optional-in-game-eras-tab).
2. From this folder, start **Anaheim-F1.cmd**. Choose Lighting + crowd, set modern Anaheim at home, then select the same teams in a fresh offline Exhibition. The first build downloads the pinned code and toolkit and compiles against your local XBE.
3. At the same camera angle, alternate **F6** for lighting and **F7** for crowd audio. Press **F8** once for a home goal preview without scoring. Allow over six seconds before repeating. **F5** switches between automatic and forced activation. Check puck contrast, menu colors, replay timing and frame rate.
4. For a calmer test, run the first command below. It fixes the pattern in place and reduces cue intensity. Choose **Original** to disable the effects and their hotkeys. Start the regular **Eras-F1.cmd** or **Eras.cmd** for the existing build.

```bat
Anaheim-F1.cmd --reduced-motion
Anaheim-F1.cmd --effects lights --match C-ANA M-ANA
Anaheim-F1.cmd --draw-report
```

The wrapper keeps its own generated patch and build cache in the ignored `AnaheimNative/Native/` directory. Test 06 continues to stage its separate working game, verify files, restore lineups and name each build by patch digest. Other home teams use the existing Test 06 presentation. The profile follows launcher selection. Choosing different teams inside the game cannot update it.

## Use the preview's light settings

Choose **Lighting → Edit individual cues → Save cues** in the browser. Place the exported JSON beside the Windows launcher and run the following from this folder. The kit also contains a starting profile at `..\..\Anaheim\Anaheim-lights.json`.

```bat
Anaheim-F1.cmd --cues Anaheim-lights.json --draw-report
```

The optional import uses the live base color and the wash, duration and colors for pressure and goals. Home goal color takes priority on the ribbons. A home wash below 1 leaves some source art visible. The imported away tint is confined to the faint peripheral accent, including for excited visitor calls. The original audio envelopes, goal cooldown and 35-second inactivity limit remain in place. Lighting tapers differently from the simulation and long responses can end early at timeout. The house, beams, speed, projections and show-only cues stay in the browser. Omit `--cues` for the built-in native palette.

## Inspect one frame

Open **[Review-Draws.html](Review-Draws.html)** and choose **Try an example** for a synthetic example without a game or installation.

- Run with `--draw-report`, select modern Anaheim at home with effects enabled and press **F9** at a faceoff. After the following frame boundary, look for `data/anaheim_draws_*.csv` inside the Eras working game. Allow another frame for the report to finish. A write may cause a brief hitch.
- Open that CSV in the reviewer. A texture ID can appear in several draws. Select one to see related IDs, counts and CPU bounds. GPU vertex processing has no projected CPU bounds here. The graph normalizes render targets of different sizes, including offscreen work. The report records up to 4,096 prepared draws before submission. It cannot establish final visibility or isolate a particular mesh.
- To compare art, the existing `--capture` option can be used alongside `--draw-report`. It can write many private BMPs into `data/rink_capture`. Pick matching files in the reviewer. Confirm one candidate using [Map-Rinks](../../README.md#make-a-map-locally) and a second camera angle before expanding a map. Keep CSVs and captures private. F9 alone writes no images or vertices.

## Light the rink ribbons

The default lighting operates on the final image. To add light on a real surface, first identify a **dedicated horizontal ribbon** with a capture and the reviewer. Check the same ID in two camera angles. Skip shared atlases, masks, uniforms, menus, glass and uncertain IDs. Every use of a selected ID can change.

1. Take the 16 hex digits at the start of its captured BMP filename. The renderer's ID includes the original pixel dimensions. Supported originals are 64–2048 pixels wide, 8–256 pixels high and at least four times as wide as high.
2. Start `Anaheim-F1.cmd --ribbon-id HEX16 --draw-report`, substituting the measured ID for `HEX16`. For two verified, distinct surfaces, use `Anaheim-F1.cmd --ribbon-id LOWER_ID --ribbon-id UPPER_ID --draw-report`, replacing both placeholders with measured IDs. Supply a shared ID only once. No ID is preselected. Existing pack and personal replacements have priority. If this ID already has a replacement, temporarily turn off **Hi-res textures** under F1 for the test, then restore the setting.
3. Once lighting is active, use **F8** and compare with **F6** off. Press **F9** and open the CSV. The reviewer highlights how often the renderer selected the reactive view. Check its placement on screen as well. The report only describes attempted draws.
4. Omit `--ribbon-id` on the next launch to return to the regular surface.

The optional path makes a private in-memory copy of each selected texture. In live play a subdued orange pattern follows the strip. A full home hold replaces it with solid color. Visiting cues leave the ribbon pattern intact. Both the basic and combiner draw paths keep the original dimensions, alpha, UVs, sampler and mip setting. The original resource stays intact. Each strip uploads at most once per 34 ms and reuses the solid hold. Reduced motion freezes travel and softens the response. A missing match, unsupported shape, active replacement, allocation failure or disabled lighting leaves the existing view in place.

## Scope and checks

This build leaves meshes, spectators, simulation and controls for play unchanged. It reacts to the existing audio-read cues, which can arrive early, be cached or recur in replays. Excited calls decay over 2.3 seconds, visitor goals over 5.1 and home goals over 8.1. Automatic mode fades after 32 seconds without cues and clears by 35 seconds. No scoreboard integration is assumed.

Run these commands from this folder to create a combined patch or test it. The test needs a Git checkout containing the exact commit pinned by `build_f1.py`, Python and a C11 compiler named `cc`. It reads pristine blobs into a temporary directory. With `glslangValidator` on PATH it also checks all three HLSL entry points. The export command refuses to overwrite a file.

```sh
python3 launch.py --export-patch anaheim-test.patch
python3 test_bridge.py /path/to/nhlhitzpro-recomp
```

The patch applied and reverse-checked at `3d9d595`. Portable tests exercised five synthetic cues, cooldown and fade, profile selection, Original, F6 state and bounded reports. Synthetic BGRA strips and stand-in D3D calls covered two IDs, solid color and alpha on both levels, unchanged visitor ribbons, preset colors, throttling, mip generation and independent fallback on allocation failure. The modified renderer cross-compiled to a Windows x64 object with Zig/Clang against toolkit `f0f8a46`. All three shader entry points compiled to SPIR-V. The final Windows build, D3D shader compiler, gameplay visuals, live F9 reports, a confirmed dedicated ribbon ID and timing still require a local test.
