"""Build and test a deterministic source overlay, never an installable payload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import build_menus

ROOT = build_menus.ROOT
UI = Path("tools/desktop-installer")
NATIVE = Path("fullscreen/native")
LOC = Path("localization")


def check():
    required = {
        "NBTEVO_FRAMEWORKS_DIR": ["libAppFramework.A.so", "libCoreFramework.A.so"],
        "NBTEVO_RUNTIME_DIR": ["libscreen.so.1", "libsocket.so.3", "libm.so.2", "libstdc++.so.6"],
        "QNX_OPENSSL_DIR": ["include/openssl/evp.h", "lib/libcrypto.a"],
    }
    missing = []
    for key, names in required.items():
        for name in names:
            if not os.getenv(key) or not (Path(os.environ[key]) / name).is_file():
                missing.append(key + "/" + name)
    for tool in ("qcc", "go", "lipo"):
        if not shutil.which(tool):
            missing.append(tool)
    for name in ("payload", "installer-profiles.json", "template"):
        if not (ROOT / UI / name).exists():
            missing.append(str(UI / name))
    print(json.dumps({"missing": missing}, indent=2))
    return int(bool(missing))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(args):
    if args.output.exists():
        raise FileExistsError(args.output)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "source"
        inputs = build_menus.FILES + [
            LOC / name for name in ["build_menus.py", "build_font.py", "test_menus.py",
                                    "test_render.py", "zh-CN.json", "fullscreen-zh-CN.json",
                                    "dme-zh-CN.json"]
        ] + [UI / "index.html", UI / "installer_zh.test.cjs",
             NATIVE / "src/zh_text.h", NATIVE / "src/surface_draw.c",
             NATIVE / "generated/library_font.h", Path("native/src/common/boost_signals.def"),
             Path("native/src/common/dme_descriptions.h")]
        for path in inputs:
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, work / path)
        def run(*cmd):
            subprocess.run(cmd, cwd=work, check=True)
        run(sys.executable, LOC / "test_menus.py")
        run(sys.executable, LOC / "build_font.py", args.font.resolve(), "--index", str(args.index))
        run(sys.executable, LOC / "test_render.py")
        run("node", "--test", UI / "installer_zh.test.cjs")
        run("sh", "-n", ROOT / NATIVE / "build.sh")
        simulator = Path('prototypes/id6-simulator')
        if args.simulator:
            dest = Path(tmp) / simulator
            dest.mkdir(parents=True)
            for name in ('build.py', 'test.cjs', 'template.html'):
                shutil.copyfile(ROOT.parent / simulator / name, dest / name)
            run(sys.executable, dest / 'build.py')
            run("node", dest / 'test.cjs')
        stage = Path(tmp) / "overlay"
        run(sys.executable, LOC / "build_menus.py", stage)
        files = {"source/" + path.as_posix(): (stage / path).read_bytes()
                 for path in build_menus.FILES}
        for path in [UI / "index.html", NATIVE / "generated/zh_font.h"]:
            files["source/" + path.as_posix()] = (work / path).read_bytes()
        if args.simulator:
            files['preview/iDriveDeck-Simulator.html'] = (dest / 'iDriveDeck-Simulator.html').read_bytes()
        files["FONT-LICENSE.txt"] = args.license.read_bytes()
        if not files["FONT-LICENSE.txt"].strip():
            raise ValueError("Empty font license")
        files["README.txt"] = (ROOT / LOC / "BUNDLE.md").read_bytes()
        manifest = dict(locale="zh-CN", installable=False, target="NBT Evo ID6",
                        font_sha256=digest(args.font.read_bytes()), face=args.index,
                        sha256={name: digest(data) for name, data in files.items()})
        files["manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2).encode()
        archive = Path(tmp) / "resources.zip"
        with ZipFile(archive, "w") as out:
            for name, data in sorted(files.items()):
                out.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        with ZipFile(archive) as result:
            for name, data in files.items():
                if result.read(name) != data:
                    raise ValueError(name)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as out:
            out.write(archive.read_bytes())
        print(digest(archive.read_bytes()), args.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    bundle = sub.add_parser("resources")
    bundle.add_argument("--simulator", action="store_true", help="Build, test and include offline preview")
    bundle.add_argument("output", type=Path)
    bundle.add_argument("--font", required=True, type=Path)
    bundle.add_argument("--index", type=int, default=0)
    bundle.add_argument("--license", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "check":
        sys.exit(check())
    package(args)
