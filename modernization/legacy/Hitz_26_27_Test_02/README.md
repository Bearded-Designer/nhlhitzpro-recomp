# NHL Hitz Pro · 2026–27 exhibition test 02

Test 02 keeps the rosters from Test 01 and adds separate voices for the broadcast and the arena PA. Every new line is already encoded as game audio. Playback uses the existing sound engine and needs no speech model, API, or GPU inference. Listen to **Hitz_Test_02_Voices.mp3** for the new calls in isolation.

## Play on Windows

1. Close the game and extract the entire ZIP. Use your original US Xbox recomp install as the source. Keep the previous test folder if you want to compare. Allow about 2 GB for each new game folder plus space for any copied textures.
2. Double-click **Install.cmd**. It looks in `C:\Games\NHL Hitz Pro` and asks for the folder containing the EXE if necessary.
3. Choose a pair of clubs below. Option **2** includes Seattle and Vegas. Press **Enter** to include both sets of new calls. Choosing **N** keeps all the original audio, including legacy player names.
4. If the installer finds a local texture folder, press **Enter** to copy the images too. A complete pack needs around 5 GB extra. Choose **N** to skip that copy.
5. Open **nhl_hitz_pro_recomp.exe** in the new folder. For option 2 the usual path is `C:\Games\Hitz 26-27 Test 02 SEA-VGK`. Start a fresh offline **Exhibition**. The original shortcut still launches the standard game.

The installer checks the original game and selected patch files, then verifies both finished sound banks. It refuses to replace an existing destination. Your other installs, saves and graphics settings stay in place. Back up any test saves you want before deleting a test folder.

Install.cmd uses the Windows Python launcher when available and Windows PowerShell otherwise. If Windows restricts scripts, run `python install.py` with Python 3.9 or newer from the extracted folder. No pip packages are needed. A direct installation also works with `python install.py --game "D:\Games\NHL Hitz Pro" --profile SEA-VGK`. The direct command includes voices and available textures by default. Use `--rosters-only` or `--skip-textures` to omit either.

## Video on the RTX 4090

The Windows recomp renderer starts at 1× (640×480) without saved settings. Fullscreen can make that low-resolution picture fill your whole monitor. Test 02 starts at 5× (3200×2400 internal) with Auto aspect, stretching off, SMAA on, 16× anisotropic filtering, fullscreen, VSync and 60 fps. Use **F1 → Video** to change it or to apply the same settings in the standard game. If you see stutter, try 4× or 3×.

The [optional Revision 2 textures](https://github.com/dalves408/nhlhitzpro-recomp/releases/tag/textures-2) need recomp version 1.0.9 or later. Install them in the original game before running this test installer to make them available to both. The test installer checks `texture_pack` and `data\texture_pack` under the source install and copies local DDS, PNG and BMP files if selected. It does not download any images. You can install the pack directly in the test folder later too.

Use **Hi-res textures** with Render Scale **2× or above**. Check the ice markings, boards and jerseys during a match. A higher scale improves edge detail. Higher-resolution images improve painted surfaces. Models, geometry, menus and video cutscenes can still show their age.

## Choose the last two teams

All profiles have the same 28 returning clubs. The original game has 30 NHL slots. Two teams use the former Atlanta and Phoenix slots.

| Option | Atlanta slot | Phoenix slot |
|---|---|---|
| 1 | Winnipeg Jets | Utah Mammoth |
| 2 | Seattle Kraken | Vegas Golden Knights |
| 3 | Winnipeg Jets | Seattle Kraken |
| 4 | Winnipeg Jets | Vegas Golden Knights |
| 5 | Seattle Kraken | Utah Mammoth |
| 6 | Vegas Golden Knights | Utah Mammoth |

## What to listen for

- Turn up Broadcast and Announcer in Sound Options. Try Edmonton vs Pittsburgh and listen for McDavid (97) and Crosby (87) on passes. Lower Announcer Volume to isolate the broadcast.
- Choose option 2 and use Seattle at home against Vegas. Listen to the team introduction, then score a home goal. The arena voice uses a different full-name take for goals and routine announcements. The two voices in the MP3 come from a patched test installation. The preview arranges individual clips so you can compare them. The game controls the actual timing.
- Only the indexed player and selected team calls change. Other commentary and on-ice speech remain intact and may mention older teams or players. Expect a change in voice when an original line leads into a synthesized name. Unusual names may need pronunciation edits. For a wrong call, record which club, number, game event and name you heard.

## Scope

The 32-club data set contains 736 player slots. Each profile fields 690. Each club dresses twelve forwards, six defenders and a starting goalie, with a backup goalie and three additional reserves. The 2026–27 snapshot uses published December 16, 2026 roster information, with selected injured players restored for exhibition play. Lines, reserve choices and a few number assignments are editorial. The CSV lists every choice. The game reads the compiled database. Editing the CSV alone has no effect.

Names, initials, numbers, position categories and available size and shooting-hand data are patched. Empty physical fields in the CSV keep the original slot values. Ratings, faces, equipment, original IDs, schedule, uniforms, portraits, and slot-specific content remain from the old game. National, All-Star and a few franchise rosters share player IDs and may also show changed names. Test offline only. A modded database can desynchronize online games.

All 690 selected players in each profile have broadcast and arena entries. To cover 37 missing PA entries in the fixed-size table, the build reassigns keys absent from the supplied rosters, lineups and lines tables. Players outside those tables may lose a PA name if brought back through other modes or edits. Use fresh exhibition games for this test.

The Python installer passed all six lineup options using the supplied tables, broadcast and arena banks, a stand-in executable and a test XBE checksum. Checks covered texture copying with sample files, the graphics preset, roster-only installation, unchanged originals and rejected mismatched files. The shipped installer checks the actual USA XBE. Windows gameplay, the full texture pack and the PowerShell alternative have not been tested here.

## Sources and tools

The source folder includes a per-team list of [CBS Sports roster pages](https://www.cbssports.com/nhl/teams/ANA/anaheim-ducks/roster/), [injury information](https://www.cbssports.com/nhl/injuries/) and the [NHL opening roster announcement](https://www.nhl.com/news/nhl-announces-rosters-to-start-2026-2027-season). Additional number checks include [Detroit](https://detroithockey.net/2026/08/27/red-wings-new-jersey-numbers-set/) and [Washington](https://media.d3.nhle.com/image/private/fl_attachment/prd/xlf15tbpzdzmkxnaio2j.pdf). The stock data came from the supplied Xbox files. The new calls use the stock CMU Flite SLT broadcast voice and RMS arena voice, with custom pronunciation, pacing, equalization and simulated arena reflections. No model was trained on game recordings. Use this package privately with your own game.
