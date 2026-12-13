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
# Only ship the public site. Local projects, generated presentations and the
# downloads directory must never become part of the local HTTP document root.
site_patterns = (
    "index.html", "component-lab.html", "README.md", "NOTICE.md", "LICENSE", "SKILL.md",
    "scripts/README.md", "docs/*.md", "docs/COPYING.GPLv3.txt", "templates/*.html", "frontend-slides/*.md",
    "frontend-slides/*.css", "themes/index.json", "themes/*.md", "themes/*/template.html",
    "themes/*/template.json", "themes/*/design.md", "themes/*/preview.md", "themes/*/*.png",
    "assets/*.css", "assets/*.js", "assets/avatar.png", "assets/juan-westie-mascot.png",
    "assets/series-character-cutout.png", "assets/juanjuanjie/*.svg", "assets/juanjuanjie/*.png",
    "assets/logos/*.svg", "assets/logos/*.png", "assets/logos/*.webp",
    "assets/previews/*.png", "assets/readme-previews/*.png",
    "assets/examples/hyperframes/presentation.html", "assets/examples/hyperframes/narration.wav",
    "assets/examples/hyperframes/subtitles.srt", "assets/examples/hyperframes/preview.mp4",
)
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
        for pattern in site_patterns:
            files = sorted(site.glob(pattern))
            if not files and "*" not in pattern:
                raise FileNotFoundError(site / pattern)
            for path in files:
                archive.write(path, "site/" + path.relative_to(site).as_posix())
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
    # Stage beside the destination so a failed build or interrupted copy keeps
    # the previous installer intact, including when TEMP is on another drive.
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as pending:
        staged = Path(pending.name)
    try:
        shutil.copyfile(installer, staged)
        os.replace(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    print(f"Windows offline installer: {target.stat().st_size / 1024**2:.1f} MiB")
