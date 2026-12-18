# Rebuild the roster test

The pack is compiled offline. Use the source folder in the Windows ZIP or tools/hitz_rosters in the checkout. The Python installer is in the root of the ZIP. Run the following from the source directory on Linux with Python 3.12, NumPy, SciPy, FFmpeg and the Flite shared libraries installed.

```bash
OPENBLAS_NUM_THREADS=1 python3.12 synth.py /tmp/hitz-new-clips
python3.12 build.py /path/to/game_files/FE /path/to/game_files/Sound /tmp/hitz-new-clips /tmp/hitz-build/Content
```

Use a fresh clip directory for each roster or pronunciation revision. The renderer caches existing player files by club and slot. Authoring requires the original USA players.db, teams.db, rosters.db, lineups.db, lines.db, BaSpeech.dat, BaSpeech.hdr, announcer.dat and announcer.hdr. Keep FE and Sound files in their respective folders or use a single flat folder for both. Place the resulting Content directory beside install.py, Install.cmd, Setup.ps1 and Graphics.ini. Use the Flite US English SLT and RMS voices for this version.

league.csv holds the snapshot. changes.csv is applied in order to fit the 23 slots and include selected injured players. depth.txt lists priority forwards, defenders and goalies, in that order. Underscores stand for spaces in surnames. The remaining spots are filled in file order. lineup.py checks all six club pairings. synth.py contains an editable pronunciation dictionary. Use 22,050 Hz mono Xbox ADPCM clips with the same 60-byte RIFF layout as the supplied bank to override specific rendered names.

The USA database stores 1,582 player records of 140 bytes and 61 team records of 216 bytes. The first 30 roster rows have 23 little-endian player IDs followed by padding, with 19 IDs per starting lineup. The compiler preserves IDs and all lineup references, including the original starting goalie and backup slots. The initial 140-byte player record is Daniel Alfredsson in the supplied file.

The broadcast header uses two 1,570-element player lookups. Thirty NHL IDs absent from the stock lookup take the place of unused silent keys. The compiler sorts the keys again and remaps associated cache entries. It writes seven synthesized variants per player across 13 call groups, plus seven team calls each for Anaheim and the two rotating clubs. The arena header uses a 706-element player lookup shared by two cache groups. The 37 missing NHL IDs use keys absent from the verified rosters.db, lineups.db and lines.db. The original 9999 fallback is protected. This can affect players outside the supplied rosters if later moved onto a team. Group 5 gets an emphatic full name and group 6 gets a routine full name. Groups 0 through 4 get two goal calls, penalty, goalie and timeout calls for Anaheim and the two rotating clubs.

There are 5,187 broadcast WAVs in the clip directory and 1,497 arena WAVs in its pa subdirectory, covering all 32 clubs. Each profile selects 30 clubs and shares the same two sparse data patches. The patches contain new audio and padding in sectors formerly used by NHL name clips. Unrelated indexed speech is compared byte for byte during the build. The stock PlSpeech files are left alone.

For installation testing, place the original FE and Sound input files together in one flat directory. Keep Graphics.ini beside install.py. From the Source folder, use `export PYTHONPATH=..` to find install.py at the top of the ZIP. Run `python3.12 verify.py /path/to/flat-input /tmp/hitz-build/Content`. This uses temporary folders, a stand-in executable and a placeholder for the unavailable XBE. It decodes the preview to raw signed 16-bit PCM at 22,050 Hz using FFmpeg. Use `ffmpeg -f s16le -ar 22050 -ac 1 -i /tmp/hitz-build/preview.raw -b:a 96k Hitz_Test_02_Voices.mp3` to listen.
