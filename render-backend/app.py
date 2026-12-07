import os, re, glob, shutil, tempfile
from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

ID_RE = re.compile(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([A-Za-z0-9_-]{11})")

# ---- Cookies ----
# 1) YT_COOKIES env var thiyenawa nam eka use karanawa
# 2) nathnam repo eke cookies.txt file eka (real cookies thiyenawa nam)
COOKIE_FILE = None
_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.txt")
_runtime = "/tmp/cookies.txt"  # yt-dlp cookie file ekata write karana nisa /tmp ekata copy karanawa

if os.environ.get("YT_COOKIES"):
    with open(_runtime, "w") as f:
        f.write(os.environ["YT_COOKIES"])
    COOKIE_FILE = _runtime
elif os.path.exists(_src):
    with open(_src) as f:
        content = f.read()
    # comment nowana line ekak thiyenawa nam withari use karanne
    if any(l.strip() and not l.startswith("#") for l in content.splitlines()):
        shutil.copy(_src, _runtime)
        COOKIE_FILE = _runtime


def base_opts():
    o = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "js_runtimes": {"node": {}},
    }
    if COOKIE_FILE:
        o["cookiefile"] = COOKIE_FILE
    return o


def get_id(url):
    m = ID_RE.search(url or "")
    return m.group(1) if m else None


@app.get("/")
def home():
    return "ok" + (" (cookies loaded)" if COOKIE_FILE else " (no cookies)")


@app.get("/info")
def info():
    vid = get_id(request.args.get("url"))
    if not vid:
        return jsonify(success=False, error="Link eka waradi bn"), 400
    yt_url = f"https://www.youtube.com/watch?v={vid}"
    try:
        with yt_dlp.YoutubeDL(base_opts()) as ydl:
            d = ydl.extract_info(yt_url, download=False)
    except Exception as e:
        return jsonify(success=False, error=str(e)[:300]), 502

    heights = {f["height"] for f in d.get("formats", [])
               if f.get("vcodec") not in (None, "none") and f.get("height")}
    wanted = [q for q in (360, 480, 720, 1080) if any(h >= q for h in heights)]
    if not wanted and heights:
        wanted = [max(heights)]

    base = request.host_url.rstrip("/").replace("http://", "https://")
    dl = lambda t, q="": f"{base}/download?id={vid}&type={t}" + (f"&quality={q}" if q else "")

    return jsonify(
        success=True,
        title=d.get("title"),
        author=d.get("uploader"),
        thumbnail=d.get("thumbnail"),
        videoId=vid,
        video=[{"label": f"{q}p MP4", "quality": f"{q}p", "download_url": dl("video", q)} for q in wanted],
        audio=[{"label": "MP3 Audio", "download_url": dl("audio")}],
    )


@app.get("/download")
def download():
    vid = request.args.get("id", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
        return "bad id", 400
    typ = request.args.get("type", "video")
    q = request.args.get("quality", "720")
    if not q.isdigit():
        return "bad quality", 400

    yt_url = f"https://www.youtube.com/watch?v={vid}"
    tmp = tempfile.mkdtemp()
    opts = base_opts()
    opts["outtmpl"] = os.path.join(tmp, "%(id)s.%(ext)s")

    if typ == "audio":
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
    else:
        opts["format"] = (f"bv*[height<={q}][ext=mp4]+ba[ext=m4a]/"
                          f"bv*[height<={q}]+ba/b[height<={q}]/b")
        opts["merge_output_format"] = "mp4"

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            d = ydl.extract_info(yt_url, download=True)
        files = glob.glob(os.path.join(tmp, f"{vid}.*"))
        if not files:
            raise RuntimeError("file not produced")
        path = files[0]
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        return jsonify(success=False, error=str(e)[:300]), 502

    @after_this_request
    def cleanup(resp):
        shutil.rmtree(tmp, ignore_errors=True)
        return resp

    safe = re.sub(r'[\\/:*?"<>|]+', "", d.get("title") or vid)[:100]
    ext = os.path.splitext(path)[1]
    return send_file(path, as_attachment=True, download_name=f"{safe}{ext}")
