---
description: Senior Manager - build or refresh your content plan (day, week, month, quarter or year)
argument-hint: "[week | month | quarter | year]"
---
If the consult isn't complete, follow the first-run rule in `CLAUDE.md` instead.

Use the senior-manager agent to build or refresh `my-team/content-plan.md` (layout: `templates/content-plan.md`). Horizon: "$ARGUMENTS" if given, otherwise the horizon in `my-team/client-profile.md`. Use real calendar weeks, months and quarters in the user's time zone; detail the next 7-14 days with a hook for each idea; longer horizons get themes and milestones. Keep anything the user already approved; log any results they mentioned.

Then reply in max 8 lines: the goal(s), the pillars, the cadence, the next 3 ideas with their hooks, and ask **Approve / One set of notes / Change something**. Next step: "/script week" to write this week's scripts.
