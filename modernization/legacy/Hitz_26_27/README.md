# NHL Hitz Pro · 2026–27 exhibition test 01

This Windows add-on uses your installed US Xbox version of NHL Hitz Pro and the PC recompilation. It builds a separate copy with modern player names, jersey numbers, opening lines and optional synthetic broadcast calls. Allow about 2 GB per profile. Your original install, career saves and downloaded texture packs stay where they are.

## Play a game

1. Close the game. Extract the whole ZIP to a normal folder such as Downloads.
2. Double-click **Install.cmd**. It looks in `C:\Games\NHL Hitz Pro` and asks for the install folder if needed. Choose the folder containing the EXE.
3. Press **2** for Seattle and Vegas, or pick another pair below. Press **Enter** to include new broadcast calls. Choosing **N** keeps all stock audio, including old player names.
4. Open **nhl_hitz_pro_recomp.exe** in the folder the installer opens. For option 2 this is normally `C:\Games\Hitz 26-27 SEA-VGK`. Use that EXE for this test and your normal shortcut for the original.
5. Start a fresh **Exhibition** game. Use the team text when the old logos differ. In Sound Options turn Broadcast on. Turn down Announcer Volume to isolate broadcast calls from the separate arena PA.

The installer uses Python 3 when the Windows py launcher is present and Windows PowerShell otherwise. If Windows restricts scripts, run `python install.py` using Python 3.9 or newer from the extracted folder. No pip packages are needed. A nonstandard source path also works with `python install.py --game "D:\Games\NHL Hitz Pro" --profile SEA-VGK`.

Each install uses a new sibling folder. The installer checks original files, the selected payload and the final patched speech data. It refuses to overwrite an existing destination. To return to stock, open your original game. Back up any saves you want to keep before removing a test folder.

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

- Try Edmonton vs. Pittsburgh. Edmonton's first line includes Connor McDavid, Ryan Nugent-Hopkins and Zach Hyman. Look for number 97 and listen for McDavid on a pass. Pittsburgh's first center is Sidney Crosby, number 87.
- With option 2, try Seattle vs. Vegas and listen for the team introductions. The original jerseys, arena geometry and logos are still visible.
- The preview was decoded from a patched test copy of the broadcast bank. Calls are synthetic and will sound different from the original commentary. Unusual surnames can need phonetic adjustments. The game decides which clips play.
- For a wrong call, note the team, jersey number, expected name and what was said. An arena goal announcement and a play-by-play line use different sound banks.

## Scope

The 32-club data set contains 736 player slots. Each profile fields 690. Each club dresses twelve forwards, six defenders and a starting goalie, with a backup goalie and three additional reserves. The 2026–27 snapshot uses published December 16, 2026 roster information, with selected injured players restored for exhibition play. Lines, reserve choices and a few number assignments are editorial. The CSV lists every choice. It is a reference sheet, not a live link into the game.

Names, initials, numbers, position categories and available size and shooting-hand data are patched. Empty physical fields in the CSV keep the original slot values. Ratings, faces, equipment, original IDs, schedule, uniforms, portraits, and slot-specific content remain from the old game. National, All-Star and a few franchise rosters share player IDs and may also show changed names. Test offline only. A modded database can desynchronize online games.

This build updates the BaSpeech broadcast bank. The separate rink PA and player chatter can still use legacy audio. Pre-recorded commentary outside the indexed player or team calls can mention older players and teams. The optional high-resolution textures are not duplicated.

All six profiles passed database and speech-reference checks against the supplied USA files. The Python installer ran against test folders with the supplied tables and broadcast audio, a simulated executable, and a test substitute for the unavailable XBE checksum. The shipped installer checks the real XBE. Windows gameplay and the PowerShell fallback still need a live test.

## Sources and tools

The source folder includes a per-team list of [CBS Sports roster pages](https://www.cbssports.com/nhl/teams/ANA/anaheim-ducks/roster/), [injury information](https://www.cbssports.com/nhl/injuries/) and the [NHL opening roster announcement](https://www.nhl.com/news/nhl-announces-rosters-to-start-2026-2027-season). Additional number checks include [Detroit](https://detroithockey.net/2026/08/27/red-wings-new-jersey-numbers-set/) and [Washington](https://media.d3.nhle.com/image/private/fl_attachment/prd/xlf15tbpzdzmkxnaio2j.pdf). The stock data came from the supplied Xbox files. New calls use CMU Flite's US English RMS voice and original phonetic adjustments. Use this package privately with your own game.
