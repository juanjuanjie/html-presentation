"""Build the self-contained Windows x64 installer. Build tools: uv and .NET Framework csc."""
import hashlib
import os
import shutil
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
    work = Path(tmp)
    python_version = "3.12.13"
    subprocess.run(["uv", "python", "install", python_version], check=True)
    python = Path(subprocess.check_output(
        ["uv", "python", "find", "--managed-python", python_version], text=True).strip())
    packages = work / "packages"
    subprocess.run(["uv", "pip", "install", "--python", str(python), "--target", str(packages),
                    "--only-binary", ":all:", "-r", str(root / "server.py")], check=True)
    zip_path = work / "renderer.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        runtime = python.parent
        for path in [python, runtime / "LICENSE.txt", *runtime.glob("*.dll")]:
            archive.write(path, "runtime/" + path.name)
        for source_dir, destination in [(runtime / "DLLs", "runtime/DLLs"),
                                        (runtime / "Lib", "runtime/Lib"),
                                        (packages, "pkgs")]:
            for path in source_dir.rglob("*"):
                rel = path.relative_to(source_dir)
                if not path.is_file() or "__pycache__" in rel.parts or path.suffix == ".pyc":
                    continue
                if source_dir == runtime / "Lib" and rel.parts[0] in {
                        "site-packages", "test", "idlelib", "ensurepip", "tkinter", "turtledemo"}:
                    continue
                if source_dir == packages and (rel.parts[0] == "Scripts" or path.name in {"direct_url.json", "uv_cache.json"}):
                    continue
                archive.write(path, destination + "/" + rel.as_posix())
        archive.writestr("runtime/python312._pth", "Lib\nDLLs\n../pkgs\n..\n")
        for name in ("server.py", "page_ranges.py", "render_video_task.py"):
            archive.write(root / name, name)
        archive.write(site / "assets/hyperframes.js", "hyperframes.js")
        archive.writestr("render.html", page)
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    version = work / "version.txt"
    version.write_text(hashlib.sha256(zip_path.read_bytes()).hexdigest()[:24], encoding="ascii")
    command = [str(compiler), "/nologo", "/codepage:65001", "/target:exe", "/platform:x64",
               "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
               f"/resource:{version},version.txt"]
    starter = work / "start.exe"
    subprocess.run(command + [f"/out:{starter}", str(root / "Launcher.cs")], check=True)
    installer = work / target.name
    subprocess.run(command + [f"/resource:{zip_path},renderer.zip", f"/resource:{starter},start.exe",
                              f"/out:{installer}", str(root / "Launcher.cs")], check=True)
    shutil.copyfile(installer, target)
    print(f"Windows offline installer: {target.stat().st_size / 1024**2:.1f} MiB")
