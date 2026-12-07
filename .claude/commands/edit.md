---
description: Editor - edit your footage. /edit <Google Drive link or file path> <goal> [style pack folder]
argument-hint: <drive link or file path> <goal> [style pack folder]
---
If the consult isn't complete, follow the first-run rule in `CLAUDE.md` instead.

Use the editor agent. Footage and goal: "$ARGUMENTS"

- Nothing given → ask: "Send me your footage: paste a Google Drive link (set to 'Anyone with the link'), or drag the video file into this window. Then tell me the goal, e.g. '30-second reel, fast, captions on'."
- A file path with spaces arrives as several words: treat everything up to the file extension (`.mov`, `.mp4`, `.m4v`, `.avi`, `.mkv`, `.jpg`, `.png`…) as the path, the rest as the goal.
- A style pack folder or reference video path/link anywhere in the arguments → use it for this edit (its specs win over saved preferences); if it's new, ask once "Save this as your default style?" and on yes update `my-team/editor-preferences.md` + `style-bible.md`. No pack → use the saved preferences (and the pack recorded there, if any).
- A Google Drive folder link → explain folders can't be downloaded without signing in; ask for a link to each file, or to download the folder and drag it in.

The editor follows `.claude/skills/video-editing/SKILL.md`, verifies the export with ffprobe (or the app) and returns the exact path. Reply in max 6 lines: what was done, the file path, duration + resolution, an offer to open it, and **Approve / One set of notes / Change something**. If no caption exists yet, offer `/caption` next.
