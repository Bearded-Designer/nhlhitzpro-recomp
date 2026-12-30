# Reference notes for arena lighting

## Anaheim evidence used in this version

The [arena index](../../Arena_References/README.md) lists the sources. The browser bundle contains original procedural art and numeric camera settings. The photo and video files stay outside the source tree.

| Reference | Observation | Use in the preview |
| --- | --- | --- |
| ANA_01_Bowl, ANA_02_Ice, ANA_03_Ice | The upper end view has a comparatively narrow, tall center board. The playing surface stays bright during the power play. | [Upper bowl calibration](CAMERA.md), revised screen, neutral live ice, original center emblem. |
| ANA_04_Rafters, ANA_05_Display, ANA_06_Crowd | Exposed roof members, curved speaker arrays, two ribbon heights and varied seating illumination. | Higher teal trusses, staggered seat lighting, suspended stacks and a separate ribbon pair. Exact geometry is approximate. |
| ANA_07_Lighting, ANA_08_Lighting | A large graphic fills the sheet during a stoppage. Colored circles appear near the faceoff spots. | Original angular goalie mask and animated circles, restricted to intro and intermission. |

### Original phone recordings · elapsed seconds in each file

| Recording and sample | Visible change | Implementation |
| --- | --- | --- |
| ANA-CLIP-01 at 9.00, 9.50 and 10.50 s | Red and orange give way to blue and white, then a portrait with yellow edges. The center display keeps its frame. | A half-second red-to-blue sweep travels across the mask. The period of the loop and the artwork are design choices. |
| ANA-CLIP-02 at 7.10, 7.60, 8.10 and 8.60 s | Projected circles fade under white light before the orange bands settle. Closer samples show both orange by about 8.37 s. Phone exposure shifts visibly. | The last second of the intro returns to white ice. The ribbons regain brightness over the first 0.4 s of live play. No camera exposure spike is simulated. |
| ANA-CLIP-03 at 4.35–4.68 s | The header is red by 4.38 s, mixed blue and red strips are visible by 4.42 s, and the video image changes by 4.45 s. The ice stays bright. | To test independent controls, the power-play example borrows this order, with changes at 30, 65 and 100 ms. The clip alone does not establish a penalty. |

### ANA-01 · indexed observations from the condensed edit

At 05:48 Toronto has the advantage. At 05:53 the clock reaches 4:48. The 06:04 sample shows two solid orange bands and clapping spectators. A bright oval appears under a skater at 06:06. The prototype uses a programmed path near the glass. There is no player tracking. The stagger, brightness and 8.1-second duration are design choices. Cuts prevent measuring the complete response.

At 06:31 the power play remains active with 3:53 on the clock. Toronto scores at 06:35 and several fans remain seated at 06:36. The preview gives the visitor a score update while preserving home colors. The absence of any arena-wide visitor response has not been verified from a continuous wide shot.

The [phone-frame index](../../Arena_References/Honda_Center.csv), [condensed-video notes](../../Arena_References/Observations.csv) and [official period clock entries](../../Arena_References/Anaheim_game_clock.csv) use separate time bases. The scripted sequence tests visual behavior only. The native experiment uses audio reads, with no access to those game-clock states.

## Further calibration

For each useful shot, record the venue, game date, home team, event, source link and exact start and end times. Keep each camera angle separate. Describe observations and mark anything obscured or uncertain.

**Best first comparison** — a wide view of a home goal, including 3–5 seconds before the goal and 10–15 seconds after it. A visitor goal from the same seat shows how much the response differs. A steady live-play shot from that seat establishes normal exposure.

| Moment | What to record |
| --- | --- |
| Event | Choose a visible zero point such as puck crossing the line, first goal light, or whistle. Note which one you used. |
| First response | Record the first change on the top ribbon, lower ribbon, main screen, score strip, house lights and ice separately. Give times relative to zero. |
| Peak | Note the brightest seating sections, roof color, screen text or video, sweep direction and approximate seconds per loop. Do the markings and crease stay visible? |
| Recovery | Record when each area settles, when the projection clears and how long before play resumes. Flag rapid exposure changes or camera cuts. |

Also useful are the pregame introduction, power-play start **and end**, intermission, a big save and the end of a period. Separate cues from the home PA, goal horn and crowd. If footage cuts to a replay, leave the missing interval unknown.

For geometry, look for an uncropped image that includes all four end-zone faceoff dots, center ice and the suspended display. Include a second angle if possible. Note lens zoom, distortion and whether the display obscures any marks. Keep real reference images separate from the source repository.
