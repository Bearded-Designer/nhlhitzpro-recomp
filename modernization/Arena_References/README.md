# Arena references for 2026–27

Start with [Teams.csv](Teams.csv). Look up the **home team** by its three-letter code from [Engine/arenas.csv](../Hitz_Eras/Engine/arenas.csv). The code stays the same across the photo atlas, the video list and the rink artwork, even if a venue changes names. For example, both SAP Center labels use `SJS`.

The public indexes work without a Google account. The project’s photos, phone recordings and offline viewers live in a private Google Drive folder. Nothing here requires a new game installation.

## Find the media in Google Drive

With the project owner’s connected Drive, open **Hockey stuff → NHL Arena References 2026-27**. Search for that exact subfolder name if starting in another chat. Open `START HERE - Arena references.txt` or look up an ID in `Drive_files.csv` for the private link. Paths below start inside that subfolder.

| What you need | Where to look |
| --- | --- |
| A single rink photo | Filter [Photos.csv](Photos.csv) by team and view. Follow `drive_path` under `Rink photos/<division>/`. |
| The original Anaheim image | Find the matching photo ID in the private index and follow its `original_url`. The eight atlas photos are reduced copies. |
| A phone recording | Filter [Honda_Center.csv](Honda_Center.csv) by `clip_id`. Look up that ID in the private index under `Honda Center originals`. |
| A sampled phone frame | Follow the Honda Center row’s `drive_path` to `Video references/Honda Center frames/`. |
| A public video | In [Videos.csv](Videos.csv), open `url`. Check `supportUrl` for the game log or related report, and `pair` for a comparison. |
| An offline viewer | Download `NHL_Arena_Atlas.html` or `NHL_Arena_Reactions.html` and open it locally. The overview image is `NHL_Rink_Overview.jpg`. |
| A full package | Download `Reference packs/NHL_Rink_References_2026-27.zip` or `Reference packs/NHL_Reaction_References.zip`. Extract before opening the guide. |

The rink archive preserves a team directory between the division and filename. Use `archive_path` for that layout. The Drive photo folders use flat filenames prefixed with the team code. The reaction package includes a review log, nine frame samples and a linked watchlist. Third-party footage stays on the publishers’ sites. Check availability before relying on a clip.

If Drive is unavailable, use the public source pages and season galleries here. Flag any cue that still needs the original file. Keep camera originals, private links, folder IDs, credentials and downloads outside Git. Preserve the folder’s existing sharing settings. Use these references to inform original presentation work.

## Choose a starting point

| Task | First pass |
| --- | --- |
| Bowl geometry or signage | Match the wide angle first. Use a second view to check sightlines, ribbon height and board scale. Check the team gallery for sponsor and season changes. |
| Home and away scoring | Start with `ANA-01` at 05:48 and 06:31 in the condensed replay. Use [Anaheim_game_clock.csv](Anaheim_game_clock.csv) for the separate period clock. |
| Lighting and screens | Compare `ANA-CLIP-02` at 7.10 and 8.60 seconds with `ANA-CLIP-03` at 4.35 and 4.68 seconds. Phone exposure changes affect apparent brightness. |
| Review and reversal | Compare `CAR-04` at 00:42 and 04:39 with `CAR-01`, the confirmed winner. Keep provisional celebrations reversible. |
| Home win or title | Compare the Anaheim team camera in `ANA-09` with `FLA-01` at 00:05, 00:10 and 00:20. Reserve the trophy presentation for the championship. |
| Crowd variation | Compare the home and visiting power-play goals in `NYR-01` and `NYR-02`. Check reactions in the same seating areas. |

## Interpret and maintain the indexes

- [Teams.csv](Teams.csv) has 32 rink records, one season gallery per team and the associated video IDs. [Photos.csv](Photos.csv) has 194 views. A partial or blank photo date indicates limited dating evidence. Venue graphics can change between games.
- [Videos.csv](Videos.csv) has 100 external references. Filter the pipe-separated `tags` for overlapping events. `dateType` distinguishes game dates from post dates. `basis` summarizes the source and `focus` suggests a viewing task.
- [Observations.csv](Observations.csv) records 20 sampled moments from three NHL videos. The other 97 references were checked at source-page or indexed-description level. A chapter time can come from a publisher. Check the player before treating a cue as observed.
- Video timestamps measure elapsed time in the indicated edit after ads. The game clock counts down. Phone samples use decimal seconds from the individual file. Restart elapsed-time measurements after any cut. Screen graphics added by a broadcaster can differ from physical boards, ribbons and in-arena projections.
- [Development_tests.csv](Development_tests.csv) lists ten proposed checks. Check the [Test 06 guide](../Hitz_Eras/README.md#arena-effects) before testing. Compare live play, replays and an effects-off baseline. Keep presentation changes separate from gameplay.
- Keep each existing ID stable. Add rows for new footage, record source and verification level, and update the team totals and private index together. In the owner’s Drive, keep former uploads in `Hockey stuff` distinct from the indexed set. Report what was observed, what remains to check and which reference IDs you used.
