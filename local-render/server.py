# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["flask==3.1.2", "playwright==1.55.0", "imageio-ffmpeg==0.6.0"]
# ///
"""Serve the HTML creation studio and its local rendering API."""
import os
import subprocess
import sys
import tempfile
import uuid
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file, send_from_directory
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 1024**3
jobs = {}


@app.before_request
def local_requests_only():
    if request.host != address:
        abort(403)
    if request.method == "POST" and request.headers.get("Origin") != "http://" + address:
        abort(403)


@app.get("/")
@app.get("/<path:filename>")
def studio_file(filename="index.html"):
    if filename == "index.html":
        page = (SITE / filename).read_text(encoding="utf-8")
        return page.replace('<html lang="zh-CN">', '<html lang="zh-CN" data-local-studio>', 1)
    return send_from_directory(SITE, filename)


@app.get("/api/video-render/history")
def ready():
    return jsonify(code=0)


@app.post("/api/video-render/start")
def start():
    if any(process.poll() is None for process in jobs.values()):
        return jsonify(code=1, msg="请等待当前视频渲染完成。"), 409
    html, srt = request.files.get("html"), request.files.get("srt")
    if not html or not srt:
        return jsonify(code=1, msg="请选择 HTML 和 SRT 文件。"), 400
    task = uuid.uuid4().hex
    folder = Path(session_dir) / task
    folder.mkdir()
    html.save(folder / "input.html")
    srt.save(folder / "input.srt")
    audio = request.files.get("audio")
    if audio:
        audio.save(folder / "audio")
    cmd = [sys.executable, "-u", str(ROOT / "render_video_task.py"), str(folder / "input.html"),
           str(folder / "audio") if audio else "-", str(folder / "input.srt"), str(folder / "output.mp4"),
           "--start-page", request.form.get("start_page", "1"),
           "--page-ranges", request.form.get("page_ranges", "")]
    for flag in ("skip_cover", "show_html_subtitles", "show_subtitles"):
        if request.form.get(flag) == "1":
            cmd.append("--" + flag.replace("_", "-"))
    with (folder / "render.log").open("wb") as stream:
        jobs[task] = subprocess.Popen(cmd, cwd=folder, stdout=stream, stderr=stream,
                                      env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return jsonify(code=0, task_id=task)


@app.get("/api/video-render/status/<task>")
def status(task):
    if task not in jobs:
        return jsonify(code=1, msg="找不到渲染任务。"), 404
    folder = Path(session_dir) / task
    with (folder / "render.log").open("rb") as stream:
        stream.seek(max(0, (folder / "render.log").stat().st_size - 6000))
        log = stream.read().decode("utf-8", errors="replace")
    result = jobs[task].poll()
    done = result == 0 and (folder / "output.mp4").is_file()
    if result is not None and not done:
        return jsonify(code=1, msg=log[-1200:] or "渲染失败。")
    return jsonify(code=0, done=done, log=log, msg="渲染完成" if done else "渲染中…",
                   download_url="/api/video-render/download/" + task if done else "")


@app.get("/api/video-render/download/<task>")
def download(task):
    if task not in jobs or jobs[task].poll() != 0:
        abort(404)
    return send_file(Path(session_dir) / task / "output.mp4", as_attachment=True,
                     download_name="rendered-video.mp4")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="html-studio-") as session_dir:
        server = make_server("127.0.0.1", 0, app)
        address = f"127.0.0.1:{server.server_port}"
        url = "http://" + address + "/"
        print(url, flush=True)
        if "--no-browser" not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        finally:
            for process in jobs.values():
                if process.poll() is None:
                    process.terminate()
                    process.wait()
