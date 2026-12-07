#!/usr/bin/env python3
"""Download a PUBLIC Google Drive file link. Python standard library only.

Usage:
    python3 tools/fetch_drive.py "<google drive file link>" <output folder>

Works with links like:
    https://drive.google.com/file/d/<id>/view?usp=sharing
    https://drive.google.com/open?id=<id>
    https://drive.google.com/uc?id=<id>&export=download
Handles the "can't scan this file for viruses" page for big files.
The file must be shared as "Anyone with the link". Folders can't be
downloaded without signing in; send a link to each file instead.

Prints "Saved: <path>" on success. Exit code 0 = saved, 1 = not saved.
"""
import http.cookiejar
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; plerona-marketing-team fetch_drive)"
FALLBACK = ("Fallback: open the link in your browser, download the file, then drag it "
            "into the Claude window.")


class FetchError(Exception):
    pass


def parse_id(url):
    """Return (kind, id). kind is 'file', 'folder' or 'doc'."""
    u = url.strip().strip('"').strip("'").strip("<>")
    if re.search(r"/drive/(u/\d+/)?folders/|/folderview|/embeddedfolderview", u):
        return "folder", None
    if re.match(r"^[A-Za-z0-9_-]{25,}$", u):
        return "file", u
    parsed = urllib.parse.urlparse(u if "://" in u else "https://" + u)
    host = (parsed.netloc or "").lower()
    if not (host.endswith("drive.google.com") or host.endswith("docs.google.com")
            or host.endswith("drive.usercontent.google.com")):
        return None, None
    if host.endswith("docs.google.com") and re.search(r"/(document|spreadsheets|presentation|forms)/", parsed.path):
        return "doc", None
    m = re.search(r"/file/(?:u/\d+/)?d/([A-Za-z0-9_-]{10,})", parsed.path) or \
        re.search(r"/d/([A-Za-z0-9_-]{10,})", parsed.path)
    if m:
        return "file", m.group(1)
    q = urllib.parse.parse_qs(parsed.query)
    if q.get("id"):
        return "file", q["id"][0]
    return None, None


def filename_from(headers, fallback):
    cd = headers.get("Content-Disposition", "") or ""
    m = re.search(r"filename\*\s*=\s*(?:UTF-8|utf-8)''([^;]+)", cd)
    name = urllib.parse.unquote(m.group(1)) if m else None
    if not name:
        m = re.search(r'filename\s*=\s*"([^"]+)"', cd) or re.search(r"filename\s*=\s*([^;]+)", cd)
        name = m.group(1).strip() if m else None
    if name:
        try:  # servers sometimes send UTF-8 bytes as latin-1
            name = name.encode("latin-1").decode("utf-8")
        except Exception:
            pass
    name = name or fallback
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", os.path.basename(name)).strip(" .") or fallback
    return name[:180]


def unique_path(folder, name):
    path = os.path.join(folder, name)
    base, ext = os.path.splitext(name)
    n = 1
    while os.path.exists(path):
        path = os.path.join(folder, "%s (%d)%s" % (base, n, ext))
        n += 1
    return path


def is_html(resp):
    return "text/html" in (resp.headers.get("Content-Type", "") or "").lower()


def confirm_url(page, file_id):
    """Find the real download URL on Google's virus-scan warning page."""
    form = re.search(r'<form[^>]+id="download-form"[^>]*action="([^"]+)"(.*?)</form>', page, re.S)
    if form:
        action = form.group(1).replace("&amp;", "&")
        fields = dict(re.findall(r'<input[^>]+type="hidden"[^>]+name="([^"]+)"[^>]+value="([^"]*)"',
                                 form.group(2)))
        if not fields:
            fields = dict((b, a) for a, b in re.findall(
                r'<input[^>]+value="([^"]*)"[^>]+name="([^"]+)"', form.group(2)))
        fields.setdefault("id", file_id)
        return action + ("&" if "?" in action else "?") + urllib.parse.urlencode(fields)
    m = re.search(r'href="(/uc\?export=download[^"]+confirm=[^"]+)"', page)
    if m:
        return "https://drive.google.com" + m.group(1).replace("&amp;", "&")
    m = re.search(r"confirm=([0-9A-Za-z_-]+)", page)
    if m:
        return ("https://drive.google.com/uc?export=download&confirm=%s&id=%s"
                % (m.group(1), file_id))
    return None


def explain_html(page):
    low = page.lower()
    if "accounts.google.com" in low or "servicelogin" in low or "sign in" in low \
            or "you need access" in low or "request access" in low:
        raise FetchError("this file is private. In Google Drive, click Share and set "
                         "General access to \"Anyone with the link\", then send the link again.")
    if "too many users have viewed or downloaded" in low or "quota" in low:
        raise FetchError("Google says this file was downloaded too many times today "
                         "(download limit).")
    raise FetchError("Google didn't send the file (it may be private or removed). Set sharing to "
                     "\"Anyone with the link\" and try again.")


def download(file_id, out_dir):
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", UA)]
    url = "https://drive.google.com/uc?export=download&id=" + urllib.parse.quote(file_id)
    resp = None
    for _ in range(3):
        try:
            resp = opener.open(url, timeout=60)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise FetchError("this file is private. Set sharing to \"Anyone with the link\".")
            if e.code == 404:
                raise FetchError("Google can't find that file. Check the link, and set sharing to "
                                 "\"Anyone with the link\".")
            if e.code == 429:
                raise FetchError("Google is limiting downloads right now (too many requests).")
            raise FetchError("Google returned an error (HTTP %d)." % e.code)
        if not is_html(resp):
            break
        page = resp.read(2000000).decode("utf-8", "replace")
        nxt = confirm_url(page, file_id)
        if not nxt:
            explain_html(page)
        url = nxt
    else:
        raise FetchError("Google kept showing a warning page instead of the file.")

    if not os.path.isdir(out_dir):
        os.makedirs(out_dir)
    name = filename_from(resp.headers, "drive-file-%s" % file_id[:8])
    final = unique_path(out_dir, name)
    part = final + ".part"
    total = int(resp.headers.get("Content-Length") or 0)
    done, last = 0, 0.0
    try:
        with open(part, "wb") as f:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                now = time.time()
                if now - last > 0.5:
                    last = now
                    if total:
                        msg = "\rDownloading %s: %d%% (%.1f of %.1f MB)" % (
                            name, done * 100 // total, done / 1e6, total / 1e6)
                    else:
                        msg = "\rDownloading %s: %.1f MB" % (name, done / 1e6)
                    sys.stdout.write(msg)
                    sys.stdout.flush()
        sys.stdout.write("\rDownloading %s: done (%.1f MB)          \n" % (name, done / 1e6))
        if done == 0:
            raise FetchError("the download was empty.")
        if total and done < total:
            raise FetchError("the download stopped early (%d of %d bytes)." % (done, total))
        os.replace(part, final)
    finally:
        if os.path.exists(part):
            try:
                os.remove(part)
            except OSError:
                pass
    return final, done


def main(argv):
    usage = 'Usage: python3 tools/fetch_drive.py "<google drive file link>" <output folder>'
    if not argv or argv[0] in ("-h", "--help"):
        print(usage)
        return 0 if argv else 1
    url = argv[0]
    out_dir = argv[1] if len(argv) > 1 else "footage"
    kind, file_id = parse_id(url)
    if kind == "folder":
        print("Can't download a Google Drive FOLDER without signing in. Send me a link to each "
              "video file (right-click the file > Share > Copy link), or download the folder "
              "and drag the files into the Claude window.")
        return 1
    if kind == "doc":
        print("That's a Google Docs/Sheets/Slides link, not a video or photo file. "
              "Send a Google Drive file link, or download it and drag it in.")
        return 1
    if not file_id:
        print("That doesn't look like a Google Drive file link. It should look like "
              "https://drive.google.com/file/d/.../view. " + FALLBACK)
        return 1
    try:
        path, size = download(file_id, out_dir)
    except FetchError as e:
        print("Couldn't download: %s %s" % (e, FALLBACK))
        return 1
    except urllib.error.URLError as e:
        print("Couldn't reach Google Drive (%s). Check your internet connection. %s"
              % (getattr(e, "reason", e), FALLBACK))
        return 1
    except KeyboardInterrupt:
        print("\nDownload cancelled.")
        return 1
    except Exception as e:  # never show a traceback to the user
        print("Couldn't download (%s). %s" % (str(e) or type(e).__name__, FALLBACK))
        return 1
    print("Saved: %s (%.1f MB)" % (path, size / 1e6))
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:  # never crash on a console that can't show a character (e.g. Windows)
            _stream.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(main(sys.argv[1:]))
