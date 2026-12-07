#!/usr/bin/env python3
"""Turn a markdown file into a single self-contained HTML "visual page".

Usage:
    python3 tools/make_page.py <input.md> <output.html> [--title "Title"]

No internet needed: all styling is inline, no external fonts, scripts or
images. Mobile-friendly and print-friendly (open it, then Print -> Save as PDF).
Python standard library only.
"""
import html
import os
import re
import sys

CSS = """
:root{--ink:#16181d;--muted:#5b6270;--line:#e4e7ec;--accent:#2457d6;--soft:#f4f6fb}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--soft);color:var(--ink);overflow-wrap:break-word;
 font:17px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:760px;margin:24px auto;background:#fff;padding:36px 40px;border-radius:16px;
 box-shadow:0 2px 14px rgba(20,30,60,.08)}
h1{font-size:2rem;line-height:1.2;margin:0 0 .4em;padding-bottom:.35em;border-bottom:4px solid var(--accent)}
h2{font-size:1.35rem;margin:1.6em 0 .5em;padding:.35em .7em;background:var(--soft);border-left:5px solid var(--accent);border-radius:6px}
h3{font-size:1.1rem;margin:1.3em 0 .4em;color:var(--accent)}
h4,h5,h6{font-size:1rem;margin:1.1em 0 .3em}
p{margin:.55em 0}
ul,ol{padding-left:1.4em;margin:.5em 0}
li{margin:.3em 0}
li.task{list-style:none;margin-left:-1.3em}
li.task input{margin-right:.5em;transform:scale(1.2)}
blockquote{margin:1em 0;padding:.6em 1em;border-left:4px solid var(--line);color:var(--muted);background:#fafbfc;border-radius:4px}
code{font-family:ui-monospace,Menlo,Consolas,monospace;background:var(--soft);padding:.1em .35em;border-radius:4px;font-size:.92em}
pre{background:#0f172a;color:#e5e7eb;padding:14px 16px;border-radius:10px;overflow-x:auto}
pre code{background:none;padding:0;color:inherit}
hr{border:0;border-top:1px solid var(--line);margin:1.8em 0}
table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.95em;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:.5em .7em;text-align:left;vertical-align:top}
th{background:var(--soft)}
a{color:var(--accent);word-break:break-word}
strong{font-weight:700}
footer{max-width:760px;margin:0 auto 32px;color:var(--muted);font-size:.8rem;text-align:center}
@media (max-width:600px){body{font-size:16px}main{margin:0;border-radius:0;padding:22px 18px}h1{font-size:1.6rem}}
@media print{body{background:#fff}main{box-shadow:none;margin:0;padding:0;max-width:none}footer{display:none}
 h2{break-after:avoid}li,blockquote,table{break-inside:avoid}}
"""


def inline(text):
    """Escape HTML then apply inline markdown (code, bold, italic, links)."""
    codes = []

    def keep_code(m):
        codes.append("<code>%s</code>" % html.escape(m.group(1)))
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", keep_code, text)
    text = html.escape(text, quote=True)

    def link(m):
        label, url = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:|#)", url, re.I):
            return '<a href="%s">%s</a>' % (url, label)
        return "%s (%s)" % (label, url)

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"<strong>\2</strong>", text)
    text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<![\w_])_([^_\n]+)_(?![\w_])", r"<em>\1</em>", text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)
    return text


def convert(md):
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, para, lists = [], [], []   # lists: stack of (tag, indent)
    i, n = 0, len(lines)

    def flush_para():
        if para:
            out.append("<p>%s</p>" % inline(" ".join(s.strip() for s in para)))
            del para[:]

    def close_lists(to_indent=-1):
        while lists and lists[-1][1] > to_indent:
            out.append("</li></%s>" % lists.pop()[0])

    while i < n:
        line = lines[i].rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_para()
            close_lists()
            code = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(code)))
            i += 1
            continue
        if not stripped:
            flush_para()
            i += 1
            continue
        if stripped in ("<!-- pagebreak -->", "\\pagebreak", "\\newpage"):
            flush_para()
            close_lists()
            out.append('<div style="break-after:page"></div>')
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", stripped)
        if m:
            flush_para()
            close_lists()
            lvl = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
            i += 1
            continue
        if re.match(r"^(\*\s*\*\s*\*[\s*]*|-\s*-\s*-[\s-]*|_\s*_\s*_[\s_]*)$", stripped):
            flush_para()
            close_lists()
            out.append("<hr>")
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|?[\s:|-]+\|?$", lines[i + 1].strip()) \
                and "-" in lines[i + 1]:
            flush_para()
            close_lists()
            head = [c.strip() for c in stripped.strip("|").split("|")]
            rows = []
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (
                "".join("<th>%s</th>" % inline(c) for c in head),
                "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)))
            continue
        if stripped.startswith(">"):
            flush_para()
            close_lists()
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(quote)))
            continue
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", line)
        if m:
            flush_para()
            indent = len(m.group(1).replace("\t", "    "))
            tag = "ol" if m.group(2)[0].isdigit() else "ul"
            body = m.group(3)
            if lists and indent > lists[-1][1]:
                out.append("<%s>" % tag)
                lists.append((tag, indent))
            else:
                close_lists(indent)
                if lists and lists[-1][0] == tag:
                    out.append("</li>")
                else:
                    close_lists(indent - 1)
                    out.append("<%s>" % tag)
                    lists.append((tag, indent))
            t = re.match(r"^\[([ xX])\]\s+(.*)$", body)
            if t:
                checked = " checked" if t.group(1).lower() == "x" else ""
                out.append('<li class="task"><input type="checkbox" disabled%s>%s'
                           % (checked, inline(t.group(2))))
            else:
                out.append("<li>%s" % inline(body))
            i += 1
            continue
        if lists and line.startswith("  "):
            out.append(" " + inline(stripped))  # continuation of a list item
            i += 1
            continue
        close_lists()
        if stripped.startswith("**") or stripped.startswith("__"):
            # a line that starts in bold ("**Say:** ...") stands on its own line
            flush_para()
            out.append("<p>%s</p>" % inline(stripped))
            i += 1
            continue
        para.append(stripped)
        i += 1
    flush_para()
    close_lists()
    return "\n".join(out)


def build(md, title):
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n<main>\n%s\n</main>\n"
            "<footer>Made by your Plerona Marketing Team. To save as PDF: Print, then Save as PDF."
            "</footer>\n</body>\n</html>\n") % (html.escape(title), CSS, convert(md))


def main(argv):
    usage = "Usage: python3 tools/make_page.py <input.md> <output.html> [--title \"Title\"]"
    title, files, i = None, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--title" and i + 1 < len(argv):
            title = argv[i + 1]
            i += 2
            continue
        if a.startswith("--title="):
            title = a.split("=", 1)[1]
        elif a in ("-h", "--help"):
            print(usage)
            return 0
        elif a == "--title":
            print("Error: --title needs a value. " + usage)
            return 1
        else:
            files.append(a)
        i += 1
    if len(files) != 2:
        print("Error: I need an input .md file and an output .html path. " + usage)
        return 1
    src, dst = files
    if not os.path.isfile(src):
        print("Error: can't find the input file '%s'. Check the path and try again." % src)
        return 1
    try:
        with open(src, "r", encoding="utf-8", errors="replace") as f:
            md = f.read()
        if title is None:
            m = re.search(r"^#\s+(.+)$", md, re.M)
            title = m.group(1).strip() if m else os.path.splitext(os.path.basename(src))[0]
        out_dir = os.path.dirname(dst)
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir)
        with open(dst, "w", encoding="utf-8") as f:
            f.write(build(md, title))
    except Exception as e:  # never show a traceback to the user
        print("Error: couldn't make the page (%s). Fallback: save the markdown in outputs/ "
              "and paste it in chat." % (str(e) or type(e).__name__))
        return 1
    print("Page saved: %s (open it in any browser; Print -> Save as PDF for a PDF)" % dst)
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:  # never crash on a console that can't show a character (e.g. Windows)
            _stream.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(main(sys.argv[1:]))
