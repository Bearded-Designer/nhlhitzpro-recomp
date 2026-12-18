# Rebuild the roster test

The pack is compiled offline. Use the source folder in the Windows ZIP or tools/hitz_rosters in the checkout. The Python installer is in the root of the ZIP. Run the following from the source directory on Linux with Python 3.12, NumPy, SciPy, FFmpeg and the Flite shared libraries installed.

```bash
OPENBLAS_NUM_THREADS=1 python3.12 synth.py /tmp/hitz-new-clips
python3.12 build.py /path/to/game_files/FE /path/to/game_files/Sound /tmp/hitz-new-clips /tmp/hitz-build/Content
```

Use a fresh clip directory for each roster or pronunciation revision. The renderer caches existing player files by club and slot. For the provided broadcast-only version, put the original BaSpeech.dat, BaSpeech.hdr and announcer.hdr in a separate sound input directory. The optional announcer.dat authoring branch is experimental and should only be used after verifying the source PA contexts. Authoring takes raw local files, never ZIPs. Place the resulting Content directory beside the install scripts.

league.csv holds the snapshot. changes.csv is applied in order to fit the 23 slots and include selected injured players. depth.txt lists priority forwards, defenders and goalies, in that order. Underscores stand for spaces in surnames. The remaining spots are filled in file order. lineup.py checks all six club pairings. synth.py contains an editable pronunciation dictionary. Use 22,050 Hz mono Xbox ADPCM clips with the same 60-byte RIFF layout as the supplied bank to override specific rendered names.

The USA database stores 1,582 player records of 140 bytes and 61 team records of 216 bytes. The first 30 roster rows have 23 little-endian player IDs followed by padding, with 19 IDs per starting lineup. The compiler preserves IDs and all lineup references, including the original starting goalie and backup slots. The initial 140-byte player record is Daniel Alfredsson in the supplied file.

The broadcast header uses two 1,570-element player lookups. Thirty NHL IDs absent from the stock lookup take the place of unused silent keys. The compiler sorts the keys again and remaps associated cache entries. It writes seven synthesized variants per player across 13 call groups, plus seven team calls each for Anaheim and the two rotating clubs. The delta contains only new material, written to sectors formerly used by NHL name clips. Every unrelated referenced audio clip is compared byte for byte during the build.

For installation testing, place the original FE and Sound input files together in one flat directory. Put install.py in the same directory as verify.py or point PYTHONPATH to the installer directory. Run `python3.12 verify.py /path/to/flat-input /tmp/hitz-build/Content`. This uses temporary folders, a stand-in executable and a placeholder for the unavailable XBE. It decodes the preview to raw signed 16-bit PCM at 22,050 Hz using FFmpeg.
