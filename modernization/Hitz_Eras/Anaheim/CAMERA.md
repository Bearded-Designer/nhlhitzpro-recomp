# Anaheim camera fitting

Open `CameraFit.html` offline. Use a single uncropped perspective frame showing both ends. Remove black bars first. Click one end's left and right faceoff dots, then the opposite pair in clockwise order. The fifth click is center ice. It checks the solution independently. Inspect the cyan markings before exporting. The orange wireframe shows the estimated outer crown of the center display. The box spans X ±3.95 m, Z ±6.32 m and Y 12.0–20.7 m above the ice. Its 7.9 m width is a frontal estimate. The 12.64 m depth is assumed.

The four dots represent (−22, −69), (22, −69), (22, 69) and (−22, 69) feet on the XZ plane. The solver estimates a homography, recovers focal length using orthogonal equal-length rotation columns, and minimizes pixel residuals over those four dots. Fixed vertical FOV mode omits focal length optimization.

## Honda Center reference

The fit for [ANA_01_Bowl](../../Arena_References/Photos.csv) used the 1080 × 1440 portrait frame. The four end dots gave a 0.14 px RMS error. A skater obscured the logo center, so the fifth point came from the intersection of the diagonals joining opposite neutral-zone dots. That independent check missed by 0.31 px.

The estimated camera sits 20.84 m above the ice, 59.56 m horizontally from center, at an angle of 3.28° from +Z toward +X. The vertical field of view is 70.37°. These figures describe one photograph. The small pixel errors describe the plane of the ice only. A second view would help verify the depth and height of the suspended display.

## camera-fit.json

| Field | Meaning |
| --- | --- |
| `schema` | `anaheim.camera.v1` |
| `width`, `height`, `aspect` | Input width, height in pixels and their ratio |
| `fov`, `lensMode` | Vertical degrees, either estimated or fixed |
| `position` | Three.js world XYZ in metres, origin at center ice and +Y upward |
| `quaternion` | Three.js camera world orientation in XYZW order, local forward −Z |
| `rmsPx` | Root mean squared Euclidean error over the four dots |
| `checkPx` | Center-ice holdout error in pixels |
| `warnings`, `example` | Diagnostic strings and a flag for the synthetic example |
| `points` | Five input pixel pairs in click order, measured from upper left |

Apply position and quaternion directly, retain source aspect and update the projection matrix. No photo is included. The camera describes only one view. Near-overhead, orthographic, stretched, cropped or distorted images can return misleading results. A good planar fit cannot validate camera motion or elevated geometry. Use a known vertical FOV if available and verify several independent views before approximating any in-game behavior.

Run `node tests/camera.test.mjs` with Node.js 18 or newer from this folder.
