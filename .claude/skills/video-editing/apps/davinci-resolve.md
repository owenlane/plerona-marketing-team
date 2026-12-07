# DaVinci Resolve
**Studio (paid) — scripting API:** Preferences > System > General > **External scripting using: Local**. Then from the project folder:
```python
import sys, os
# Mac: /Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules
# Windows: %PROGRAMDATA%\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules
# Linux: /opt/resolve/Developer/Scripting/Modules
import DaVinciResolveScript as dvr
resolve = dvr.scriptapp("Resolve")          # None = Resolve isn't open or scripting isn't allowed
pm = resolve.GetProjectManager(); project = pm.CreateProject("<slug>") or pm.GetCurrentProject()
mp = project.GetMediaPool()
mp.ImportTimelineFromFile("<abs path>.fcpxml")   # or .xml / .edl from the generators
project.SetRenderSettings({"TargetDir": "<abs work folder>", "CustomName": "<slug>_final"})
project.AddRenderJob(); project.StartRendering()
```
(Set `RESOLVE_SCRIPT_API` / `RESOLVE_SCRIPT_LIB` / `PYTHONPATH` per Blackmagic's README in that Developer folder.) Verify the render with ffprobe.
**Free version:** external scripts are refused (Studio only; recent free releases also restrict console Python). So use import:
1. `python3 tools/make_fcpxml.py "<plan>"` (best: cuts, zooms, titles, markers, audio) — or `make_xmeml.py` / `make_edl.py` (cuts only). Plus `make_srt.py` for captions.
2. User: **File > Import > Timeline…** > pick the file (keep "Automatically import source clips into media pool" ticked; set the project to the plan's resolution/fps first: File > Project Settings).
3. Captions: File > Import > Subtitle… > the `.srt`, drag to the timeline. Grade: Color page > LUTs > the pack's `.cube`. Fairlight > normalize to -14 LUFS.
4. Deliver page: MP4/H.264 at the plan size into the work folder. The Editor verifies it.
**Optional:** if `opentimelineio` is installed (`pip install opentimelineio`; `tools.json` shows `"opentimelineio": true`), `otioconvert -i "<file>.xml" -o "<file>.otio"` gives an OTIO file Resolve 18.5+ can import.
