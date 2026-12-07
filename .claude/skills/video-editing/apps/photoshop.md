# Photoshop (thumbnails and photos)
**Automatic (plugin connected):** `mcp__photoshop__*` tools from the community `photoshop-mcp` package (newer and less proven than the Premiere/AE plugins; follow its README). Crop, resize, color, background, text only.
**Fallback (no plugin):**
1. Grab a frame: `ffmpeg -y -ss <time> -i "<final.mp4>" -frames:v 1 -q:v 2 "outputs/edits/<folder>/frame.jpg"`.
2. `python3 tools/make_adobe_jsx.py photoshop "<plan>" --frame "outputs/edits/<folder>/frame.jpg" --text "3 COSTS"`.
3. User: Photoshop > **File > Scripts > Browse…** > pick the `.jsx`. It makes a 1280x720 JPG with the text top-left (away from the duration badge) next to the plan.
No Photoshop at all: make the thumbnail with ffmpeg (crop/scale; text needs an ffmpeg with drawtext) or give CapCut/Canva steps.
**Hard rule:** never alter a face or body (no liquify, smoothing, reshaping, generative fill on people).
