# Hero stills for AI video generation (free-tier friendly)

1280x720 Cycles renders from the Blender scene — ready to drop into
image-to-video tools as starting frames:

| Free tool | Free tier | How |
|---|---|---|
| Kling AI (klingai.com) | ~66 daily credits | Image-to-Video → upload a still → prompt "slow cinematic camera dolly forward through a bright modern apartment corridor" |
| Hailuo AI (hailuoai.video) | daily free credits | Image-to-Video → same prompt style |
| Google Flow (labs.google/flow) | daily credits | Frames to Video with Veo |
| Luma Dream Machine | monthly free drafts | Add a still as start frame |

Suggested prompt template:
"Cinematic slow forward dolly, smooth camera, photorealistic interior,
warm daylight, keep architecture and layout exactly as shown, no morphing."

Stills: passage (5' corridor), core (stair + stretcher lift),
u01/u02/u05/u07/u08 living rooms and u01kit (kitchen).

Re-render or re-pose with `source/blender_scene.py` (mode `stills`).
