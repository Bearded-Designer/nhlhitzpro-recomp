# Anaheim arena study

Open **[Anaheim.html](Anaheim.html)** in a WebGL 2 browser. **Run show** plays a 44.5-second lighting study. Drag its orange playhead to pause at a specific instant. To see how light travels, try **Home goal** in the end zone, then switch to the club corner. **Rinkside** shows what a player sees under the suspended screen.

The browser draws an original full 3D venue. Its scale follows an NHL rink with estimated seating, trusses, suites, speaker clusters and screen dimensions. The reference photos and phone recordings informed the separate ribbon bands, end-zone view, neutral live ice, changing power-play displays and intermission projection. The screen during the power play shows an extra camera rendering the same 3D rink. The study has no players, game feed, broadcast audio or live connection.

The [optional Windows test](../Engine/AnaheimNative/README.md) adds lighting to the original arena and supports two verified ribbon textures, a dedicated screen and a full-sheet ice texture. Start with **[Anaheim-Test.cmd](../Anaheim-Test.cmd)** for the separate 24-second in-game demo. Full replacement of the game's geometry, camera synchronization and live score detection remain open work.

## Replay the Toronto sequence

Select **End zone** for the full rink or **Upper bowl** for the 3:4 angle estimated from ANA_01_Bowl. Press **Run show**. The intro and intermission bookend a series of edited snapshots from the second period. The small score panel uses game time. The first column shows elapsed preview time at default settings.

| Preview starts | Period 2 remaining | ANA–TOR | What to check |
| --- | --- | --- | --- |
| 5.0 s | — | — | The four projected circles fade, the ice brightens, then both orange bands return. |
| 12.3 s | 5:08 | 1–3 | Toronto begins a two-minute power play. Watch the red header, mixed ribbons and rink camera switch separately. |
| 17.3 s | 4:48 | 2–3 | Anaheim scores shorthanded. The home reaction takes over the lights while Toronto retains 1:40 of the penalty. |
| 25.4 s | 3:53 | 2–3 | Toronto still has 45 seconds of advantage. |
| 30.4 s | 3:49 | 2–4 | Toronto scores. The advantage clears and the home crowd stays seated. |
| 38.5 s | — | — | The projected mask changes from warm to cool while the main display keeps its layout. |

The scores come from [game-clock records](../../Arena_References/Anaheim_game_clock.csv) and [indexed video observations](../../Arena_References/Observations.csv). The remaining penalty is calculated from the minor. The score panel holds each snapshot until the next cut. Retime the light cues without changing the game events. The [source notes](REFERENCES.md) distinguish observations from artistic choices.

## Controls

- Use the camera menu for five movable starting positions and one fixed photo angle. Drag to orbit and tilt. Use a wheel or pinch to zoom. The circular arrow resets the selected camera. The camera icon saves a clean PNG.
- Press **1** through **7** in the order shown, or select a cue. A manual cue stops the automatic show. Pause freezes time while retaining camera and control access. Press the space bar when focus is off a control.
- **Lighting** adjusts venue-wide brightness, color intensity, movement and reflections. Turn off reflections if rendering is slow. **Hold goal & pressure cues** keeps one-shot effects visible for comparison. **Reduced motion** fixes the sweep pattern and reduces beams. Timed cue changes continue.
- In **Lighting → Edit individual cues**, choose a cue and change its color, duration, audience wash, house level, beam strength and speed. **Save cues** exports all seven cue recipes. **Load cues** reads that JSON locally. The browser starts with the defaults on each fresh load. The file leaves out the global sliders, camera and simulation state. To try matching colors and timing in the optional Windows test, use its `--cues` option. Only the subset described in the [native guide](../Engine/AnaheimNative/README.md) transfers.

| Cue | Initial appearance | Duration in the show | Native test |
| --- | --- | --- | --- |
| Live play | Cool roof, orange trim and legible rink markings | 4 s, then 3 s reprises | Existing audio activity or F5 |
| Pressure | Moving amber pools over seating | 2.3 s | Home or away excited calls with different colors |
| Power play | Red header, mixed bands, bright ice and an inset rink camera | 5 s twice | Manual Ctrl+2 / Ctrl+3 |
| Home goal | Two solid orange bands, staggered cheering and an oval of light near the glass | 8.1 s | Home goal announcement or F8 |
| Away goal | Score update with normal home ribbons | 5.1 s | Visitor goal announcement |
| Intermission | Original mask over a red and blue-white sweep | 6 s | Optional Ctrl+4 |
| Team intro | Colored faceoff circles, crossing beams and a staged return to white ice | 6 s | Manual Ctrl+1 |

Pressure and goal buttons return to live play. Other manual cues remain active until changed. Manual goals advance an independent illustrative score. The automatic show can be scrubbed or replayed without counting the same goal again. The camera mirror pass changes reflections as the viewer moves. The painted lines, glass and rink-aligned projection stay in world space.

## Match new references

The [reference notes](REFERENCES.md) list observed timings and open questions. To estimate a camera, open **[CameraFit.html](CameraFit.html)**, mark a full-rink image and check the overlay. Try the built-in example before using a real photo. Export the camera JSON and load it under **Lighting → Match a reference camera** in the preview. The matched view preserves the source aspect ratio and locks orbit. Switch to a preset to resume navigation. See [camera assumptions](CAMERA.md).

## Return to the Windows PC

The add-on targets Hitz Eras Test 06, based on the `hitz-eras-2026-27` branch at `8b0dd44`. Use a fresh copy of the full Anaheim test ZIP and keep the existing `Engine/Native/eras.patch` intact. The kit omits the installed US game, private captures and build dependencies. The [base project](https://github.com/Bearded-Designer/nhlhitzpro-recomp/tree/8b0dd447d52fc90d5845d3d44f605856946f6269/modernization) includes setup and audio instructions.

1. Follow the [native setup](../Engine/AnaheimNative/README.md) and choose modern Anaheim at home. Test F6 and F8 from the same angle. Compare gameplay, replays and the F1 overlay.
2. Launch with `--draw-report` and press F9 at two camera angles. The [draw reviewer](../Engine/AnaheimNative/Review-Draws.html) compares the two CSVs alongside captured BMPs. It includes a synthetic example.
3. If a dedicated ribbon surface is identifiable, start with one measured ID. Add the second only after verifying it independently. The renderer leaves stock resources in place unless a matching strip qualifies. Keep Original available for comparison.
4. Before replacing geometry, establish that one component can be isolated without affecting the rink, players or menus. Verify camera pose, depth occlusion and scale through gameplay and replay camera cuts. Single-frame fitting alone cannot demonstrate this.

## Rebuild and verify

The HTML bundles Three.js and Barlow locally. Licenses are embedded in the page. From this folder with Node 20 or newer, run the following.

```sh
npm ci
npm run build
npm test
python tests/browser.py
```

The browser smoke test uses Python Playwright with Chromium. Set the CHROMIUM environment variable for a custom browser path. Test pages are served from memory. Query options such as `?cue=home&cam=corner&pause=1&time=1.5&verify` select a repeatable still and check geometry for nonfinite coordinates. Cue IDs are live, pressure, power, home, away, break and intro. Camera IDs are end, corner, broadcast, ice, center and photo. Use `?show=1&pause=1&time=20` to jump to the shorthanded goal.

The Windows developer tests are documented separately. Offline checks do not validate frame rate, exact dimensions, native audio timing or final Windows linking.
