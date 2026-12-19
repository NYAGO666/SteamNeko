"""Build the public Windows installer. No publishing or website changes."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

from publish import find_iscc, version_tuple
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neko.version import APP_VERSION


def package(stage, author):
    name = "SteamNeko-Author" if author else "SteamNeko"
    edition = "author" if author else "public"
    dist = stage / "dist"
    exe = dist / (name + ".exe")
    arc = CArchiveReader(str(exe))
    modules = arc.open_embedded_archive("PYZ.pyz").toc
    for module in ("neko.media.image.border_design", "neko.ui.widgets.artwork_panel",
                   "neko.ui.widgets.author_tools"):
        if (module in modules) != author:
            raise RuntimeError(f"{edition}: unexpected inclusion or exclusion of {module}")
    skin = "data/resource/workshop-skin.js"
    if arc.extract(os.path.normpath(skin)) != (ROOT / skin).read_bytes():
        raise RuntimeError("Workshop skin mismatch")
    # Test with a disposable copy of the runtime resources only.
    shutil.copytree(ROOT / "data", dist / "data", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("workshop-skin.js", "settings.json", "update.json", "update"))
    subprocess.run([str(exe), "--selftest-env", "--check-cutout"], cwd=dist,
                   check=True, timeout=150, creationflags=subprocess.CREATE_NO_WINDOW)
    report = (dist / "_selftest.txt").read_text(encoding="utf8")
    for expected in ("edition: " + edition, "ffmpeg external: True", "templates: OK",
                     "cutout: OK", "workshop skin: True", "child environment isolated: True"):
        if expected not in report:
            raise RuntimeError(report)
    print(edition, "self-test OK", flush=True)
    out = ROOT.parent / ("作者版" if author else "公开版")
    out.mkdir(exist_ok=True)
    cmd = [find_iscc(), "/Qp", f"/DBinaryDir={dist}", f"/O{out}",
           f"/DMyAppVersion={APP_VERSION}", f"/DMyAppVersionTuple={version_tuple(APP_VERSION)}"]
    if author:
        cmd.append("/DAuthorEdition")
    subprocess.run(cmd + ["installer/steamneko.iss"], cwd=ROOT, check=True)
    print(out / f"{name}-{APP_VERSION}-setup.exe")


if __name__ == "__main__":
    for author in (False,):
        with tempfile.TemporaryDirectory(prefix="SteamNeko-build-") as folder:
            stage = Path(folder)
            subprocess.run([sys.executable, "-B", "-m", "PyInstaller", "--clean", "--noconfirm",
                            "--workpath", str(stage / "work"), "--distpath", str(stage / "dist"),
                            "steamneko.spec"] + (["--", "--author"] if author else []),
                           cwd=ROOT, check=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                                                PYINSTALLER_CONFIG_DIR=str(stage / "config")))
            package(stage, author)
