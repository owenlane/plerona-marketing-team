---
name: pdf-output
description: How to deliver scripts, plans and captions as chat, a PDF, or a visual web page, with fallbacks so the user always gets something. Use whenever a script, plan or document is delivered as a file.
---
# Delivering outputs (chat, PDF, visual page)

The user's choice is in `my-team/client-profile.md` ("Delivery format"). If they ask for a different format this time, use that.

## Always
1. Write the markdown first: `outputs/<type>/YYYY-MM-DD_<slug>.md` (`<type>` = `scripts`, `plans` or `captions`; slug = lowercase words joined by `-`, no spaces). Create the folder if needed.
2. Then convert as below. Use relative paths and quote them.
3. Tell the user the exact path and offer to open it: Mac `open "<path>"`, Windows `start "" "<path>"`, Linux `xdg-open "<path>"`. Only open it if they say yes.

## Chat
Paste the script in the reply (clean markdown, no code block). Still save the `.md` file and mention its path in one line.

## PDF
`python3 tools/make_pdf.py "outputs/scripts/<name>.md" "outputs/scripts/<name>.pdf" --title "<title>"`
- `python3` not found (common on Windows) → run the same with `python`.
- Success prints `PDF saved: <path>`.

## Visual page
`python3 tools/make_page.py "outputs/scripts/<name>.md" "outputs/scripts/<name>.html" --title "<title>"`
A single self-contained page (no internet needed) that looks good on a phone. They can print it or save it as a PDF.

## Fallback chain (never stop on an error)
1. `make_pdf.py` fails → run `make_page.py` and say: "The PDF didn't work, so here's a page instead. Open it and choose Print, then Save as PDF."
2. `make_page.py` fails too → keep the `.md` file in `outputs/`, paste the content in chat, and give the path.
3. Neither `python3` nor `python` exists → write the HTML page yourself with the Write tool: a complete `<!DOCTYPE html>` page with inline `<style>` (system fonts, max-width 760px, readable on a phone), no external links to fonts, scripts or images. Save it as `outputs/<type>/<name>.html` and give the path. Mention once: "Installing Python (free, python.org) lets me make real PDFs."

## A week of scripts
For the first week after the consult (or `/script week`), use the folder `outputs/scripts/week-NN/` (next unused number):
1. Write `01_<slug>.md`, `02_<slug>.md`, … (one per planned post, max 7).
2. Convert each one to the chosen format: `python3 tools/make_pdf.py "outputs/scripts/week-01/01_<slug>.md" "outputs/scripts/week-01/01_<slug>.pdf" --title "<title>"` (or `make_page.py` → `.html`), with the fallback chain above.
3. Write `outputs/scripts/week-NN/INDEX.md` from `templates/week-index.md` (number, date, day, title, delivered file, status "to film"). The Daily Assistant reads it to pull up scripts.
4. Check every file in INDEX.md exists before saying done.
