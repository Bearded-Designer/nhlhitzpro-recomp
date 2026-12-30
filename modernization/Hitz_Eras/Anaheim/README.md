# Anaheim arena study

Open **[Anaheim.html](Anaheim.html)** in a WebGL 2 browser. **Run show** cycles through all seven cues. To see how light travels, try **Home goal** in the end zone, then switch to the club corner. **Rinkside** shows what a player sees under the suspended screen.

The browser draws an original full 3D venue. Its scale follows an NHL rink with estimated seating, trusses, suites, speaker clusters and screen dimensions. The Honda Center reference notes informed the two LED bands, high end view, neutral live ice, red power play and intermission projection. The graphics and example scoreboard are illustrative. This study has no players, game feed, broadcast audio or live connection.

The [optional Windows test](../Engine/AnaheimNative/README.md) adds lighting to the original arena and can animate one confirmed horizontal texture. Full replacement of the game's geometry, camera synchronization and live score detection remain open work.

## Controls

- Use the camera menu for five starting positions. Drag to orbit and tilt. Use a wheel or pinch to zoom. The circular arrow resets the selected camera. The camera icon saves a clean PNG.
- Press **1** through **7** in the order shown, or select a cue. A manual cue stops the automatic show. Pause freezes time while retaining camera and control access. Press the space bar when focus is off a control.
- **Lighting** adjusts venue-wide brightness, color intensity, movement and reflections. Turn off reflections if rendering is slow. **Hold goal & pressure cues** keeps one-shot effects visible for comparison. **Reduced motion** fixes the sweep pattern and reduces beams. Timed cue changes continue.
- In **Lighting → Edit individual cues**, choose a cue and change its color, duration, audience wash, house level, beam strength and speed. **Save cues** exports all seven cue recipes. **Load cues** reads that JSON locally. The browser starts with the defaults on each fresh load. The file leaves out the global sliders, camera and simulation state. To try matching colors and timing in the optional Windows test, use its `--cues` option. Only the subset described in the [native guide](../Engine/AnaheimNative/README.md) transfers.

| Cue | Initial appearance | Duration in the show | Native test |
| --- | --- | --- | --- |
| Live play | Cool roof, orange trim and legible rink markings | 4 s, then 3 s reprises | Existing audio activity or F5 |
| Pressure | Moving amber pools over seating | 2.3 s | Home or away excited calls with different colors |
| Power play | Red ribbons and crown, bright ice | 5 s | Manual preview only |
| Home goal | Orange and gold, brighter crowd and crossing beams | 8.1 s | Home goal announcement or F8 |
| Away goal | Restrained blue response | 5.1 s | Visitor goal announcement |
| Intermission | Stationary original mask projection, pink wash | 6 s | Manual preview only |
| Team intro | Lower house lights, orange fan of moving lights | 6 s | Manual preview only |

Pressure and goal buttons return to live play. Other manual cues remain active until changed. Goals advance the sample score, and the automatic show resets it on each loop. Countdown and score are examples. The camera mirror pass changes reflections as the viewer moves. The painted lines, glass and rink-aligned projection stay in world space.

## Match new references

A short [reference checklist](REFERENCES.md) gives the next chat the details that matter for timing. To estimate a camera, open **[CameraFit.html](CameraFit.html)**, mark a full-rink image and check the overlay. Try the built-in example before using a real photo. Export the camera JSON and load it under **Lighting → Match a reference camera** in the preview. The matched view preserves the source aspect ratio and locks orbit. Switch to a preset to resume navigation. See [camera assumptions](CAMERA.md).

## Return to the Windows PC

The add-on targets Hitz Eras Test 06, based on the `hitz-eras-2026-27` branch at `fd4abea`. In a fresh copy of Test 06, add the two folders `Hitz_Eras/Anaheim` and `Hitz_Eras/Engine/AnaheimNative` from the kit. Keep the existing `Engine/Native/eras.patch` intact. The kit omits Test 06 itself, game data, private captures and build dependencies. The [base project](https://github.com/Bearded-Designer/nhlhitzpro-recomp/tree/fd4abea239587df99426daf68f149bfdc3e1a278/modernization) includes setup and audio instructions.

1. Follow the [native setup](../Engine/AnaheimNative/README.md) and choose modern Anaheim at home. Test F6 and F8 from the same angle. Compare gameplay, replays and the F1 overlay.
2. Launch with `--draw-report` and press F9 at two camera angles. The [draw reviewer](../Engine/AnaheimNative/Review-Draws.html) accepts the resulting CSVs one at a time. It includes a synthetic example.
3. If a dedicated ribbon surface is identifiable, test only that measured ID. The renderer leaves stock resources in place unless a matching strip qualifies. Keep Original available for comparison.
4. Before replacing geometry, establish that one component can be isolated without affecting the rink, players or menus. Verify camera pose, depth occlusion and scale through gameplay and replay camera cuts. Single-frame fitting alone cannot demonstrate this.

## Rebuild and verify

The HTML bundles Three.js and Barlow locally. Licenses are embedded in the page. From this folder with Node 20 or newer, run the following.

```sh
npm ci
npm run build
npm test
python tests/browser.py
```

The browser smoke test uses Python Playwright with Chromium. Set the CHROMIUM environment variable for a custom browser path. Test pages are served from memory. Query options such as `?cue=home&cam=corner&pause=1&time=1.5&verify` select a repeatable still and check geometry for nonfinite coordinates. Cue IDs are live, pressure, power, home, away, break and intro. Camera IDs are end, corner, broadcast, ice and center.

The Windows developer tests are documented separately. Offline checks do not validate frame rate, exact dimensions, native audio timing or final Windows linking.
