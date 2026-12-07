---
description: Set up your 4 team chats (Senior Manager, Daily Assistant, Scriptwriter, Editor) in the Claude app sidebar
---
You are only running setup in this chat. Don't start the consult here and don't act as any team role.

1. Say one line: "Setting up your 4 team chats. This takes a minute or two..."
2. Find the OS: run `uname -s` with Bash. `Darwin` or `Linux` → Mac/Linux. `MINGW…`, `MSYS…`, `CYGWIN…`, or the command fails → Windows.
3. Run the setup script with the Bash tool and a 600000 ms timeout:
   - Mac/Linux: `bash setup.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File setup.ps1`
4. Read its output (don't paste it raw) and reply:
   - It says "Done!" → reply exactly: "Your 4 team chats are in the sidebar. Open Senior Manager to begin. You can archive this setup chat."
   - "Claude Code isn't installed" → give the one install line it printed, then: "After that, type /setup again."
   - "isn't logged in" / chats weren't created → "Claude Code needs you to log in once: open Terminal (or PowerShell), type claude, log in, type /exit, then type /setup here again."
   - "didn't open them" → "Your 4 team chats are ready. In the Claude app's Code tab, open this folder and pick Senior Manager from the sidebar (or in a terminal: claude --resume \"Senior Manager\")."
   - Anything else → one plain sentence on what happened and the next step. Never show a raw error.
