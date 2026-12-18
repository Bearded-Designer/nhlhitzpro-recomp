# Hitz Eras · 2026–27

This folder contains the offline Exhibition mod, lineup and ratings tools, rink art, and voice production tools for the US Xbox recomp. The base game and the recomp build at the repository root stay separate. The optional native effects are supplied as a patch for the revision pinned in the [Eras build guide](Hitz_Eras/README.md).

## Open a preview

After checkout, open [Hitz_Ratings_06.html](Hitz_Eras/Hitz_Ratings_06.html) locally to edit lines, choose goalies and compare 32 teams. [Hitz_Arenas_26_27.html](Hitz_Eras/Hitz_Arenas_26_27.html) shows the rink designs. These pages work without the game.

![Anaheim home ice concept](previews/Hitz_Anaheim_Home_Ice.png)

## Run Test 06 on Windows

Start in this `modernization` directory with Python 3.9 or newer and your own clean US recomp installation. Use a short, writable checkout path.

```bat
py -3 prepare_audio.py
cd Hitz_Eras
Eras.cmd
```

The first command joins the packaged audio parts into two local files and verifies their SHA-256 checksums. Allow about 90 MB for the joined audio. Run it once per fresh checkout. To keep the original voices, skip that command and run `Eras.cmd --stock-audio`.

Select the original installation when prompted. The launcher stages a separate game copy. Start a fresh offline Exhibition without a roster save. See the [Test 06 guide](Hitz_Eras/README.md) for controls, roster sources, experimental ratings, rink mapping and the optional F1 build. The arena artwork needs a local texture map for in-game display.

## Record a voice pack

[Overnight recording](Hitz_ComfyUI_Overnight/OVERNIGHT.txt) covers the Windows ComfyUI workflows, model setup and batch rendering. The installer checks nine original reference WAVs. If you have the private kit, run this from the modernization directory before installing. Adjust the ZIP path as needed.

```bat
py -3 prepare_audio.py --references "%USERPROFILE%\Downloads\Hitz_ComfyUI_Overnight.zip"
```

The script reads only the nine named WAVs from that ZIP, verifies each checksum and keeps them local. It also prepares the synthetic Eras audio. Without the ZIP, you can still play Test 06 and use the separate [Local Booth](Hitz_Local_Booth/START_HERE.txt).

## Check player calls without the game

Run these commands from `modernization` with Python 3.9 or newer.

```sh
python3 prepare_audio.py
python3 Hitz_Eras/Engine/test_audio.py
```

The check compares the voice kit’s player slots and scripts with the modern depth charts. It checks the seven broadcast and two PA calls per player plus 60 team calls for missing entries, overlapping addresses, malformed audio and flat sample values. Listen in Exhibition to check pronunciation and which calls actually play.

To test the optional recording tools, run `python3 Hitz_ComfyUI_Overnight/test_overnight.py` with NumPy and SciPy. It uses temporary test tones, recovers a truncated automatic take, keeps a damaged manual take for review and loads a playback ZIP in a separate standard-library-only Python process.

## Project history

- [Hitz_Eras](Hitz_Eras/) carries forward the picker, arenas and lineup changes from Tests 03–05 into Test 06.
- [Hitz_ComfyUI_Overnight](Hitz_ComfyUI_Overnight/) includes the earlier 4090 studio and ComfyUI workflows.
- [Previews](previews/) contains the earlier standalone editors, franchise audio check, roster CSV and synthetic voice samples.
- [Legacy](legacy/) preserves the Test 01 and 02 authoring and installer sources. Their generated game tables and audio patches are omitted. Follow the respective Source/AUTHORING.md files to build locally.

Original game files, voice recordings, mixed comparison audio, saves and model weights are excluded. Keep game files and capture reports private.
