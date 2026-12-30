# Anaheim camera fitting

Open `CameraFit.html` offline. Use a single uncropped perspective frame showing both ends. Remove black bars first. Click one end's left and right faceoff dots, then the opposite pair in clockwise order. The fifth click is center ice. It checks the solution independently. Inspect the cyan markings before exporting. The orange wireframe predicts a 13.44 m square display between 10.2 and 18.9 m above the ice.

The four dots represent (−22, −69), (22, −69), (22, 69) and (−22, 69) feet on the XZ plane. The solver estimates a homography, recovers focal length using orthogonal equal-length rotation columns, and minimizes pixel residuals over those four dots. Fixed vertical FOV mode omits focal length optimization.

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
