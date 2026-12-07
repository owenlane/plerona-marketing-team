# Plerona Marketing Team — your free AI social media marketing team

Four AI agents, each with its own chat in the Claude app, that do what a social media agency charging thousands a month does: a **Senior Manager** who learns your business and builds your strategy, a **Daily Assistant** who tells you exactly what to do today, a **Scriptwriter** who writes your scripts, filming instructions, captions and hashtags, and an **Editor** who turns your raw footage into finished videos. You film. They do the rest.

## What you need
1. **A free GitHub account** — only to download this. Email + password, free.
2. **Claude (claude.ai) with Claude Code** — the **$20/month Pro plan** is the minimum and works fine to start. The **$100/month Max plan is recommended** if you're serious and post a lot. (The free plan doesn't include Claude Code.) Plus the free Claude desktop app, where your 4 team chats live.
3. **Optional: an editing app** — only if you want the team to edit your videos. Recommended: **Premiere Pro ($22.99/month)**. DaVinci Resolve (the free version works), Final Cut Pro or CapCut also work. You don't need to know how to edit; the Editor does it. Without an editing app the team still does everything else (strategy, plans, scripts, filming instructions, captions, hashtags), and basic cuts still run through ffmpeg if it's installed.

**Recommended setup: $20 + $22.99 = $42.99/month.**

I'm not sponsored by or affiliated with Anthropic or Adobe. I recommend Claude because it's the best tool for this.

## Setup (a couple of minutes)
1. **Get Claude Pro or Max** at [claude.ai](https://claude.ai), and **download the Claude desktop app** at [claude.ai/download](https://claude.ai/download). Sign in.
2. **Install Claude Code** (one line; skip if you have it). Open Terminal (Mac) or PowerShell (Windows) and paste:
   - Mac: `curl -fsSL https://claude.ai/install.sh | bash`
   - Windows (PowerShell): `irm https://claude.ai/install.ps1 | iex`
3. **Download this team:** on this GitHub page click the green **Code** button → **Download ZIP**, then unzip it. Put the folder wherever you like, e.g. your Desktop. (Free GitHub account if it asks.)
4. **Open Terminal (Mac) or PowerShell (Windows)**, type `cd ` (with a space), drag the folder into the window, press Enter.
5. **Run setup:**
   - Mac: `bash setup.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File setup.ps1`
6. **The Claude app opens with your 4 team chats in the sidebar.** Click **Senior Manager** and say **"Let's go."**

**Prefer to stay in the app?** Open the folder in the Claude app's **Code** tab and type `/setup`. Your 4 team chats appear in the sidebar; open Senior Manager to begin.

## What happens next
Your Senior Manager runs a quick consult: 14 questions, one at a time, 5–20 minutes. Rough, talk-to-text answers are fine, and you can say "skip" to anything. Then your team absorbs your answers and builds your strategy: profile, style, editing preferences, a content plan, and personal settings for each agent.

Your Senior Manager then offers your first week of short-form scripts. Say yes, and your Scriptwriter writes them, with filming instructions, into `outputs/scripts/week-01/`. After that, ask your Daily Assistant things like **"pull up one of my scripts for this week"** or **"what's my script today?"**

## Everyday use
Each agent has its own chat in the Claude app sidebar.
| Chat | What it does | What to say |
|---|---|---|
| Senior Manager | Your consult, strategy and content plan | "let's go", `/plan`, `/consult` to redo, "here's how last week went" |
| Daily Assistant | Opens today's script, tells you what's due | "what's my script today?", "pull up one of my scripts for this week" |
| Scriptwriter | Scripts + filming instructions (chat, PDF or visual page), captions, hashtags | "write next week's scripts", `/script <topic>`, `/caption` |
| Editor | Edits your footage into a finished video | `/edit <Google Drive link or file> <goal>` |

Example: `/edit footage/tuesday.mov 30-second reel, fast cuts, captions on`. You can also just talk normally. `/team` shows your team, `/help` shows the cheat sheet.

## Editing (optional)
- **Premiere Pro** (best), **DaVinci Resolve**, **Final Cut Pro**: the Editor plans the cut and either drives the app or gives you a ready-made edit file plus exact steps.
- **CapCut**: step-by-step instructions (CapCut has no automation).
- **No app**: if ffmpeg is installed, the Editor does basic cuts, vertical crops, zooms and sound leveling automatically. If not, you get the full edit plan and instructions.
- **Hands-free Premiere Pro + After Effects (+ Photoshop), Mac and Windows:** setup finds your Adobe apps and asks "Connect Premiere Pro to your Editor? (installs a free plugin)". Say **y** and your Editor drives Premiere (cut, color, captions, sound, export) and After Effects (animated overlays), one Adobe app at a time. It needs Node.js (free, nodejs.org). Plugins: `adobe-premiere-pro-mcp`, `@kumoproductions/mcp-aftereffects`, and the newer community `photoshop-mcp`. Run `bash tools/setup_editing.sh` anytime to connect later.
  - One-time in Premiere: Preferences > Plugins > enable UXP developer mode, restart, then Window > Extensions > **MCP Bridge (CEP)** > **Start Bridge**.
  - One-time in After Effects: Preferences > Scripting & Expressions > turn on **Allow Scripts to Write Files and Access Network**.
- **Style packs:** give your Editor a folder with your style (a written spec, reference videos, a LUT, music and sound effects, fonts). See `templates/style-pack/README.md`. Use it in your consult (Question 13) or per edit: `/edit <link or file> <goal> <style pack folder>`.

To send footage: drag the video file into the Editor chat, or paste a Google Drive link set to "Anyone with the link".

## Privacy
Your answers and files live only in the `my-team/` and `outputs/` folders on your computer. They're never uploaded to GitHub or committed. (Claude processes what you type, like any chat with Claude.)

## Troubleshooting
- **"claude: command not found"** → close the terminal, open a new one, and run setup again.
- **Setup says "log in"** → type `claude`, log in, type `/exit`, then run setup again.
- **The 4 chats aren't in the sidebar** → open the Claude app's **Code** tab, pick this folder and type `/setup`. Or open a chat in the terminal: `claude --resume "Senior Manager"`.
- **Commands like `/setup` don't show up** → make sure you opened this exact folder (the one with `setup.sh` in it).
- **The PDF didn't work** → you'll get a visual page instead. Open it and choose Print → Save as PDF.
- **A Drive link won't download** → in Google Drive set sharing to "Anyone with the link", or download the file and drag it into the Editor chat.
- **"Out of usage"** → Pro has usage limits that reset after a few hours. Max is recommended if you hit them often.
- **Start over** → run `bash setup.sh --reset` (Windows: `powershell -ExecutionPolicy Bypass -File setup.ps1 -Reset`) for fresh chats, and type `/consult` in Senior Manager to redo your answers.

## Want the done-for-you version?
Plerona builds and runs this for your business. Visit **https://plerona.com** and book a call.

I'm not sponsored by or affiliated with Anthropic or Adobe. I recommend Claude because it's the best tool for this.

MIT License — free to use, change and share. See [LICENSE](LICENSE).
