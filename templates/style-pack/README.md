# Style packs

A **style pack** is a folder that shows your Editor exactly how your videos should look and sound. Give its path in your consult (Question 13) or with an edit: `/edit <footage> <goal> <style pack folder>`. Your Senior Manager or Editor reads it and builds `my-team/style-bible.md` and `my-team/editor-preferences.md` from it. **What the pack says wins over the team's defaults**, and its path is saved in `editor-preferences.md` so every edit uses its LUT, sound kit and reference video.

## What can go in it (all optional)
```
my-style-pack/
  STYLE.md            the written spec (any .md works): pacing, captions, zooms, graphics, do/don't
  reference/          1-3 example videos (.mp4 / .mov) whose editing you want matched
  grade/look.cube     a LUT, plus grade-notes.md (e.g. "warm, lift shadows slightly")
  sound/music/        music you have the rights to use
  sound/sfx/          whooshes, pops, risers
  fonts/              caption and title fonts (.ttf / .otf), install them on your computer too
  captions.md         caption spec: font, size, color, highlight, words per line, position
```
If `STYLE.md` points to files somewhere else (e.g. "sound kit: ~/Music/my-kit"), the Editor follows those paths.

## Example STYLE.md (fictional)
```markdown
# Style: "Clean Kitchen" (Jordan Reyes, fictional real-estate agent)
- Format: 9:16, 25-40 s, one camera angle, no B-roll unless filmed
- Pacing: fast; cut every pause over 0.3 s; hook text in the first second
- Captions: bold white sans, 3 words at a time, key word in yellow, just above the bottom safe line
- Zooms: 110% punch-in on every key point, hard cut (no ease)
- Overlays (After Effects): full-frame takeover title card for each numbered point, 1.2 s
- Grade: grade/look.cube at 60%, then match skin tones to reference/example-1.mp4
- Sound: sound/music/ at -24 LUFS under voice; sound/sfx/whoosh.wav on each takeover
- Don't: no emoji in captions, no zoom-outs, no stock footage
```
Never put anyone else's footage, music or fonts in a pack unless you have the rights to use them.
