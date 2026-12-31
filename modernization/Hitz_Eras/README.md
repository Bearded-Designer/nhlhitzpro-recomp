# Hitz Eras · Test 06
## Ratings and arena atmosphere

Extract the whole package to a new writable folder. Keep Test 05 separate. To reuse lineups, export them in your old picker and import the JSON in this one. Keep the original US recomp installation as the source. This is an offline Exhibition build.

| Start here | What you get |
|---|---|
| **Hitz_Ratings_06.html** | Offline stats, ratings, 32-team comparison and lineup editing in a browser. No installation needed. |
| **Eras.cmd** | The updated picker and modern player attributes in the separate exhibition copy. Requires Python 3.9+ and your installed US game. |
| **[Anaheim-Test.cmd](Anaheim-Test.cmd)** | Optional Windows lighting, presentation, capture and surface test. See the [test guide](Anaheim-test-guide.txt). |
| **Eras-F1.cmd** | Also builds the optional native arena effects and F1 menu. Requires Windows, 64-bit Python 3.12, Git, CMake and Visual Studio 2022 C++ with the Windows SDK. See the native build instructions below. |

### Try one game

1. Leave classic Anaheim away and modern Anaheim home. Open **Stats & ratings** on the modern card. Switch between the season totals and the model grades. Choose **32 teams** for comparisons. On small screens scroll the tables sideways.
2. Select the **Bench test** preset. The starting goalie should become Ville Husso and his rating should follow him. A team grade describes the club's default roster and season. A lineup swap leaves that grade in place.
3. Launch a fresh Exhibition. Select the clubs by the names shown in the picker. A roster save loaded in the game can override the test. Check a modern skater's attributes in the game's roster display if available.
4. With the native build choose **Lighting + crowd**. After the first name call compare F6 and F7 individually. F8 previews the home celebration once, without awarding a goal. If automatic effects are missing, press F5 once to keep the lighting and audio processing active. Press it again for automatic operation.

### Ratings

The roster stays on the Test 05 snapshot. NHL regular-season statistics cover the 2026–27 season through December 16, 2026. Skater figures include games for other clubs. Goalie totals were checked against the league goalie summary. Save percentage uses saves divided by shots against. Goals-against average uses recorded goals against and minutes played. The snapshot is offline.

The 736 custom player grades cover 725 current-season matches and nine players with 2025–26 results only. Marc Del Gaizo and Calle Rosen use depth estimates. A dash in the stats view means there was no matching figure. The Ratings tab lists the basis. The player model uses season rates, up to 16 equivalent previous-season games, and a position and depth baseline. Pace includes editorial estimates. Checking uses hits, blocks and size. Goalie grades use workload, saves and goals against with small-sample adjustments. These grades are estimates for this mod.

Team offense and defense blend roster grades and goal rates. The net grade weights the starter at 75 percent. Overall also factors in points percentage. The team comparison and season totals appear in the picker. No unverified team database fields or career records are overwritten.

The launcher writes selected skill values to modern players only. The five skater locations at offsets 58, 64, 67, 70 and 73 in each 140-byte player record were inferred from the original player distributions. The labels and four-value goalie mapping remain experimental until checked in the Windows game. The custom overall score is a picker summary. The game's own overall formula may differ. Other rating fields remain stock. Use **Eras.cmd --stock-ratings** or **Eras-F1.cmd --stock-ratings** for comparison. A new launch stages a fresh set of tables from the original. The game copy may retain the last staged player table between launches.

### Rink and crowd references

Use the [arena reference guide](../Arena_References/README.md) to locate the home rink, watch matched examples and compare the [proposed presentation tests](../Arena_References/Development_tests.csv) with a local run.

### Arena effects

The [Anaheim arena study](Anaheim/README.md) includes a standalone 3D preview, camera matching and a separate [Windows lighting test](Engine/AnaheimNative/README.md). The ordinary Test 06 launcher and build stay unchanged.

The optional Direct3D 11 pass adjusts ice highlights, contrast and light spill, with moving washes of home color concentrated around dark, detailed areas near the frame edges. It operates on the final image. Bright uniforms and interface elements can also pick up some of the grade. The existing arena models and spectators remain in place.

The audio mix adds stereo reflections and crowd swells. Player call reads activate the effects, excited calls raise the energy, and a home goal announcement produces a larger response than a visitor goal. A 35-second timeout returns to the original presentation after the last cue. Cached or prefetched clips may cause missed or early reactions. The response follows audio reads, so it can run during a replay. It does not read the scoreboard. No new AI, collision, rules, speed or simulation changes are included.

| Control | Native build |
|---|---|
| F5 | Keep effects active or return to automatic activation |
| F6 | Toggle lighting |
| F7 | Toggle crowd mix |
| F8 | Test the home goal response with a six-second cooldown |

Choosing **Original** disables the effects module and its hotkeys for that launch. Other choices allow the toggles during the session. The command line supports **--effects both**, **--effects lights**, **--effects crowd** and **--effects off**. No texture pack or rink map is required for these effects.

### Data and checks

- [NHL skaters](https://www.nhl.com/stats/skaters), [goalies](https://www.nhl.com/stats/goalies), [teams](https://www.nhl.com/stats/teams) and [December 16 standings](https://api-web.nhle.com/v1/standings/2026-12-16). Skater summary, bios and realtime reports came from api.nhle.com. Club summaries for both seasons came from api-web.nhle.com/v1/club-stats with game type 2. Roster sources are in Engine/sources.csv.
- Engine/season.json contains the offline inputs. Engine/ratings.py defines the formulas. Player_Ratings.csv and Team_Ratings.csv are reference exports. Changes to those exports do not edit the game.
- Tests covered 3,782 ordered matchups on both league settings, unchanged classic records, swaps and rollback. The browser preview was exercised at desktop and phone widths. The native patch applied to the pinned files. The shader passed an offline HLSL compile check and the portable C test exercised real audio headers, home and away cues, mixing and fade-out. Windows compilation, actual game attribute labels, and in-game rendering and timing remain unverified.

## Existing lineup and installation guide

## Try a new starting six

1. Extract this ZIP to a new writable folder. Run **Eras.cmd** inside **Hitz_Eras**. The first matchup is 2003–04 Anaheim away against 2026–27 Anaheim at home. You can also open **Hitz_Ratings_06.html** on its own to prepare a lineup anywhere.
2. On the modern Ducks card, switch the **Lineup** dropdown from **Default** to **1 · Bench test**. The classic team stays on its original lineup. Look for these three changes.

| Position | Default | Bench test |
|---|---|---|
| First line | #19 Troy Terry | #77 Frank Vatrano |
| First pair | #98 Pavel Mintyukov | #50 Stian Solberg |
| Starting goalie | #1 Lukas Dostal | #33 Ville Husso |

3. Choose **Launch game** and enter a fresh offline Exhibition. In the game, choose the Mighty Ducks of Anaheim as visitors and Anaheim Ducks '27 at home. The modern side borrows the Atlanta slot in this matchup. Select by team name, since original art can make the sides look different from the picker. Check the modern starter and the first five skaters. A saved roster loaded inside the game could override the test.
4. Quit the game and select **Default** to compare. Try another change with **Edit lines**. Keep the console open between games. Use the local launcher for playing.

## Edit, save and move lineups

- **Edit lines** shows all 23 players. Click a player and then a second eligible player to swap them. Pick the first player again to cancel. Forwards can trade places with any forward. Defensemen and goalies each stay within their own group. Any eligible reserve can dress.
- **Move to first** trades an entire line or pair with the starting unit. **Swap goalies** exchanges starter and backup. **Undo** reverses the last change. **Reset to default** resets the working order. The permanent **Default** option never changes.
- Select a slot and give it a name. **Save & use** stores and activates the current order. The **Lineup** dropdown on the team card loads saved orders. Each club and season has three independent slots, including both eras of the same club. The sample uses slot 1 for modern Anaheim only. To remove an active preset, edit it and choose **Delete active preset**.
- With **Eras.cmd**, changes go to **Hitz_Lineups.json** next to the launcher. The previous saved library is kept as **Hitz_Lineups.previous.json**. Active presets apply to the two selected teams, including after an optional F1 restart. Close the game to edit. A second browser tab with outdated settings must reload before saving.
- The standalone HTML keeps changes in browser storage when available. Always use **Export lineups** before closing or moving computers. It captures your matchup, league setting and every saved lineup in one JSON file. On the gaming PC, open **Eras.cmd** and use **Import lineups** to choose that file. Import replaces the current lineup library after confirmation. Export the existing library first if you want to keep both. No Internet service or account is involved.

## What the game receives

The original installation stays separate. The launcher reuses a compatible working folder made by Tests 03 or 04. It assigns seasonal rosters first, then translates the saved lineup positions to player IDs for the selected slots. It updates the 19 dressed players in FE/lineups.db and the corresponding starting six in FE/lines.db for edited teams. The stock order and the older starting-six table differ for some clubs. The default option leaves the original tables in place. A saved preset explicitly synchronizes both. Line changes keep player IDs and speech references intact. Faces and missing original audio calls can still follow the legacy data.

On normal game exit, the launcher restores both original lineup tables in the working folder. The saved presets stay on disk. If the session was interrupted, start Test 06 again and launch and exit normally before switching to an older release. The launcher refuses unrecognized changes to the working lineup tables. The advanced --prepare-only option leaves the chosen lineup staged until the next switch. Avoid online play, Franchise and roster saves with this exhibition setup.

## Jerseys and logos

Modern jerseys and official team logos are still pending. The picker jerseys are illustrations. **Map-Team-Art.cmd** is optional and scans just the logos and jerseys folders of the installed hi-res texture pack. It creates a local **Team_Art_Report.zip** containing an ID list, a contact sheet and small previews when decoding is available. Extract the report and open Team_Art.html to inspect it. The scanner may install Pillow in Engine/RinkTools for thumbnails. Use `Map-Team-Art.cmd --no-pip` to prevent downloads. The tool never uploads data or installs artwork. If those folders are missing, skip this step. It has no effect on the lineup editor.

## Included arena and launcher guide

## Home ice in Test 04

Open **Hitz_Arenas_26_27.html** to see all 32 concepts offline. Use the arrow keys or All 32 teams. **Artwork** shows the textures by themselves. The overhead rink illustrates possible placement and scale. It is a drawing, so the rink markings and camera can differ in the game.

**Eras.cmd** updates the venue and location text in each active modern team record. The separate art pack requires a local surface map. No texture IDs are guessed in this release. With no map, the game keeps the existing artwork. The stock building geometry, uniforms, faces and old commentary about buildings can remain in place.

### First step on the gaming PC

1. Extract the entire ZIP into a new writable folder. Close the game and double-click **Map-Rinks.cmd** inside **Hitz_Eras**. You can do this before launching the game or building anything. Select the original game installation when prompted.
2. Look for **Rink_Report.zip** next to Map-Rinks.cmd. Repeated runs use numbered filenames. Nothing is uploaded. Review the report and keep it private. To have a map made, share that report in your project. The game executable, saves, roster tables and speech archives are unnecessary.
3. With a hi-res pack, the report normally contains an index, small reference thumbnails and a local mapper. If Pillow is missing, the scanner tries to install it from PyPI under Engine/RinkTools for DDS decoding. Use `Map-Rinks.cmd --no-pip` for an offline run. If no thumbnails are available, the report includes the recognized US league stadium .xtp files from game_files/Stadium for offline analysis. These files can help identify packed artwork. They may still require a texture capture. The scanner never writes to the original installation.
4. When a map is available, put **rink_map.json** next to **Eras.cmd**. Reopen Eras.cmd, choose a modern home team and make the same selection in Exhibition. Keep **Hi-res textures** and **Rink** enabled at 2× render scale or higher. A home team from 2003–04 clears this mod’s graphics on that launch. A modern visitor alone does not change the home venue.

### Make a map locally

If the scanner found IDs it also opens **Rink_Mapper.html**. You can make a first map without sending anything. The mapper works offline. Pick the original home slot shown by **See all 30 slots**, then assign a role to a texture you can identify. Try a single board first. Save with **Export map** and move the resulting file beside Eras.cmd. Reopen the picker when editing the map. A new scan loads your last saved assignments. You can leave the original center logo in place and change only ads.

- Choose **All slots** only for confirmed common surfaces. A slot-specific assignment takes precedence. All 32 designs are indexed by the selected home club. For example, one mapped Atlanta rink can show either Seattle or Winnipeg. When that slot is occupied by classic Atlanta, check the Phoenix slot instead.
- The center decal is square at 1024 × 1024. The combined board strip and ribbon are 2048 × 256. The separate arena, local partner, Expedia and DoorDash panels are 1024 × 256. The pack includes 162 precompiled graphics with mipmaps. Smaller previews live in the HTML.
- Assign only complete textures with compatible proportions and orientation. The renderer can reuse an ID in multiple places. Skip composite sheets, lighting, glass, menu emblems and uniform art. The current tool replaces the whole image. Cropped, mirrored or shared surfaces may need a custom fit after inspection.
- To undo a mapping, remove the entry or move rink_map.json aside. Launch through Test 06 again to clear the working overrides. Test 06 reuses a compatible Test 03 or 04 working folder. Clear its overrides before returning to Test 03. Only the managed data/texture_pack/rink/Eras04 directory changes. Personal overrides with the same IDs block the change. The launcher stages the graphics and restores the previous set if the database switch fails.
- For additional logo candidates run `Map-Rinks.cmd --logos`. For the original 30 league stadium packs alongside any thumbnails, use `Map-Rinks.cmd --include-stadium`. A launcher at a different path can be selected with `Map-Rinks.cmd --game "D:\Games\NHL Hitz Pro"`.

### Optional capture if the pack lacks the surface

Use **Eras-F1.cmd --capture** only with the source-build requirements below. Run one exhibition, reach the faceoff and quit. The patched Windows renderer writes decoded game textures for the session to the working folder’s data/rink_capture directory. Capture can take space and cause hitches. It can include other textures shown during that session. Run Map-Rinks.cmd again for a new report. Restart normally without --capture for gameplay. The ordinary prebuilt launcher does not support this switch.

### Season references

The rink artwork uses original club initials and city motifs. The club panel draws on team partnerships, including helmet and jersey partners. The layouts are an artistic interpretation. They do not establish the in-arena placement of a sponsor, and the text treatments are custom.

- [2026–27 venue list and individual arena links](https://www.nhlschedule.net/blog/nhl-teams-map-cities-arenas) and [the NHL opener announcement](https://www.nhl.com/news/nhl-announces-home-openers-for-2026-27-season)
- [Calgary’s Saddledome farewell](https://www.nhl.com/flames/news/the-dome-farewell-season-logo-unveiled), [Philadelphia’s arena history](https://www.xfinitymobilearena.com/arena-info/arena-history), [Minnesota’s naming announcement](https://www.nhl.com/wild/news/minnesota-sports-entertainment-and-grand-casino-announce-arena-naming-rights-partnership-063025) and [Tampa Bay’s naming announcement](https://www.nhl.com/lightning/news/vinik-sports-group-benchmark-international-announce-multi-year-naming-rights-partnership)
- [NHL and Expedia](https://www.nhl.com/news/nhl-expedia-announce-partnership-in-us-canada), [NHL and DoorDash](https://www.nhl.com/news/nhl-doordash-announce-multiyear-partnership-across-canada-united-states) and [Blinkfire’s 2026–27 team sponsor survey](https://analyticsblog.blinkfire.com/blog/2026/11/04/2026-27-nhl-jersey-and-helmet-sponsors-prime-ice-real-estate/)

## Start with the existing recomp

1. Close the game. Extract the entire ZIP to a short writable path such as `C:\Games\Eras06`. You need Python 3.9 or newer on Windows. The regular picker uses the Python standard library.
2. Double-click **Eras.cmd**. It checks `C:\Games\NHL Hitz Pro`. If prompted, enter the clean US game folder that contains `nhl_hitz_pro_recomp.exe`. Use the standard installation as your source, even if you already have Test 01 or Test 02.
3. The first launch makes a separate **Hitz Eras** folder beside the original game. Allow about 2 GB plus another 5 GB if you choose to copy a full texture pack. The console shows a local address if your browser does not open automatically.
4. Pick the season and club on each side. **Full roster** lists all 23 players. **Other clubs** sets the era for the rest of the league. **See all 30 slots** shows the in-game names and the original slots. **Same club, two eras** pairs the first available returning club against its other season.
5. Click **Launch game** and keep the console and picker open. Start a fresh offline **Exhibition** in the game and select the two clubs named under the launch button. The picker loads the rosters. The game still handles the actual team selection, controllers, jerseys and rules.
6. Exit the game to change the matchup in the picker. Subsequent launches reuse one copy and switch the player, team and two audio lookup files. Close the picker when you are done. Your standard game, existing tests, and their saves stay separate.

For a quick check, choose Pittsburgh on both sides with different seasons. Look for Mario Lemieux, number 66, and Sidney Crosby, number 87. Try **Seattle vs Vegas** to check both additional clubs and their arena calls. For the original NHL tables, set both teams and Other clubs to 2003–04 and select Default for both lineups.

## How the 62 choices fit

The game has 30 NHL slots in its normal team list. The picker builds a league that includes your two choices each time. It keeps the other 31 team records, including the national and custom teams, in place. The in-game list shows 30 NHL clubs per boot. All 62 are available through the picker.

- Modern team names carry **'27**. Classic clubs keep their original names, players and audio references.
- Winnipeg, Utah, Seattle and Vegas use the Atlanta and Phoenix slots. If a selected classic team needs its slot, the new club moves to the other available one. In a same-club game the modern side borrows an extra slot. The slot list shows where to look if the original artwork is confusing.
- Uniforms, logos, arena geometry, portraits and player faces can follow the old slot. The jersey illustrations in the picker are lineup guides. The optional rink graphics use the selected home team for the whole session.
- The modern rosters use the Test 02 snapshot from December 16, 2026 with exhibition line choices and selected injured players restored. Modern data, sources and pronunciation-independent roster inputs are in Engine. The original roster comes from your own game.
- This is an offline Exhibition test. Other modes can reuse the same player IDs. Avoid loading a saved roster over these teams, starting a career with the rotating slots, or using them for online games.

## Sound and graphics

The game uses its original recordings for classic entries. Both original sound banks stay intact at the start of the working files. The installer appends 6,684 pre-rendered broadcast and PA clips for modern teams, then redirects the selected players and team calls by ID. There is no speech generation during play. Legacy commentary can still mention older players, and some original names had no recording. As in Test 02, unused PA keys can be reassigned for missing entries. All supplied rosters and lineups are excluded from that pool.

If the expanded audio files cause a problem, run `Eras.cmd --stock-audio` from a terminal in this folder. This creates a separate **Hitz Eras - Stock Audio** copy with the same roster picker and unchanged stock audio, including the old names. For a first install without copying textures, add `--skip-textures`. The video preset starts at 5×, SMAA, 16× filtering, Auto aspect, VSync and 60 fps. Change these in **F1 → Video**.

## Optional in-game ERAS tab

**Eras-F1.cmd** builds a modified Windows recomp from source on your PC. Use the regular **Eras.cmd** for a quick test without compiling. The ZIP includes the native source patch. No game executable, XBE, or original voice recordings are included.

1. Use a short extraction path. The source build needs Git, 64-bit Python 3.12, CMake 3.20 or newer on PATH, and Visual Studio 2022 with Desktop development with C++ and Windows SDK 10.0.26100. Allow extra disk space for the build tree and generated game code.
2. Run **Eras-F1.cmd**. The first build downloads the [recomp source](https://github.com/dalves408/nhlhitzpro-recomp) at commit `3d9d595`, its pinned xboxrecomp submodule and Capstone 5.0.7 in a private virtual environment. It reads your verified USA `game_files\default.xbe` locally. The build can take a long time. Keep your source files private. The generated executable has a separate name in the Eras folder.
3. Launch a matchup from the picker. Open **F1 → ERAS** using the mouse, Tab or controller. The tab replaces Online only when started in Eras mode. Change the two sides and Other clubs with the arrows. Select Restart and confirm a second time. This ends the current session, including unsaved play. The launcher reloads the chosen rosters and starts a fresh process. Select the clubs in Exhibition.
4. Use **Eras-F1.cmd** again to reuse the compiled build. **Eras.cmd** continues to launch the standard executable. The standard executable has the pregame picker only.

The optional build keeps its checkout and virtual environment under `Engine\Native\work`. The patch in `Engine\Native\eras.patch` also applies to an existing checkout at the pinned revision. The protocol is documented in the source alongside the native menu test.

## Command-line examples

From a terminal in the extracted folder, use the three-letter codes in the preview. C means original and M means modern. The final option chooses the background league.

```bat
Eras.cmd --match C-PIT M-PIT --base classic
Eras.cmd --match M-SEA M-VGK --base modern
Eras.cmd --game "D:\Games\NHL Hitz Pro" --match C-ATL M-WPG
```

If the local picker is unavailable, these commands start the chosen game directly. Add `--prepare-only` to prepare a matchup without starting the game. Close any running copy before doing this. The launcher checks hashes and refuses an unrelated destination. Back up any saves you want to keep before removing an Eras folder.

## Verification

The authoring tests checked the 32 venue fields, all 162 DDS files, a synthetic ID map, a home-team switch, a classic reset, personal overrides, failure recovery and both report formats. The real stadium files and texture IDs were unavailable during packaging. The in-game artwork and placement still need mapping and a Windows test.

The tests exercised the supplied USA data for 3,782 ordered matchups under both presets, 1,126 distinct league layouts, all new audio addresses, retained classic clips, restoration of original tables, rollback and the local picker protocol. Installer tests used stand-ins for the unavailable game executable and XBE, with real checks for the supplied databases and speech banks. The native menu and portable menu renderer were tested on Linux. The Windows build, gameplay, in-match audio and the timing of a full restart still need a Windows playtest.

## Artwork sources and offline build

Engine/arenas.csv lists every team, venue, featured partner, palette and motif. The compiled DDS files use zlib compression during storage. Engine/Authoring contains the drawing and preview source. To regenerate the kit on Linux, install NumPy, fontTools and librsvg-2. Set RINK_FONTS to the parent directory containing barlow-condensed/BarlowCondensed_700Bold.ttf, oswald/Oswald_700Bold.ttf and montserrat/Montserrat_700Bold.ttf. These are open fonts available through Google Fonts. From Engine/Authoring, run the following in a fresh build directory.

```sh
mkdir -p build/preview
python make_rinks.py build
python make_view.py build build/preview
python ../test_rinks.py build/Rinks
```

Compare the new HTML in build/preview with the original first. Keep a backup of Engine/Rinks if installing your own compiled graphics.
