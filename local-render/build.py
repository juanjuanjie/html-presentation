"""Build the website's Windows download using the .NET Framework compiler."""
import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
site = root.parent
source = (site / "index.html").read_text(encoding="utf-8")
form = source[source.index('<form id="render-form"'):source.index("</section>", source.index('<form id="render-form"'))]
page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>HyperFrames 本地视频渲染</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:760px;margin:auto;padding:20px}
fieldset,label{display:grid;gap:8px}fieldset{gap:14px;padding:20px;border:1px solid #aaa;border-radius:12px}
.render-option{display:flex}input,button{font:inherit}button{padding:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
[hidden]{display:none!important}</style><main><h1>HyperFrames 本地视频渲染</h1>
<p>选择素材后开始渲染。请在关闭启动窗口前下载 MP4。</p><div id="render-local" hidden></div>""" + form + '</main><script src="/hyperframes.js"></script></html>'
target = site / "downloads" / "HTML-Studio-Setup.exe"
target.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    zip_path = Path(tmp) / "renderer.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("server.py", "page_ranges.py", "render_video_task.py"):
            archive.write(root / name, name)
        archive.write(site / "assets/hyperframes.js", "hyperframes.js")
        archive.writestr("render.html", page)
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(compiler), "/nologo", "/codepage:65001", "/target:exe", "/platform:x64",
                    "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
                    f"/resource:{zip_path},renderer.zip", f"/out:{target}", str(root / "Launcher.cs")], check=True)
