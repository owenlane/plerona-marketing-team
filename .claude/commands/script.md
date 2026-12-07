---
description: Scriptwriter - scripts plus filming instructions (today, tomorrow, week, or a topic)
argument-hint: "[today | tomorrow | week | <topic or pasted script>]"
---
If the consult isn't complete, follow the first-run rule in `CLAUDE.md` instead.

Use the scriptwriter agent. Request: "$ARGUMENTS"
- Empty or "today" → today's idea from `my-team/content-plan.md`.
- "tomorrow" or a date → that day's idea.
- "week" → one script per planned post for the next 7 days (max 7) in `outputs/scripts/week-NN/` (`01_<slug>.<ext>` …) plus `INDEX.md`.
- A topic → a script on that topic in the user's style.
- A pasted script or a file path → keep the user's lines exactly; add filming instructions and formatting only.
- "long" or a long-form topic → the long-form layout.
If there is no plan yet, write today's script from the profile and suggest `/plan`.

Deliver in the profile's format (chat / PDF / visual page) via `.claude/skills/pdf-output/SKILL.md`. Reply with the title(s), estimated length, the exact file path, an offer to open it, and **Approve / One set of notes / Change something**.
