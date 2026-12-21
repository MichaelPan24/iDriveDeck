"""Build the simulator and run its offline and loopback suites before packaging."""
import argparse
import subprocess
import sys
import os
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
args = parser.parse_args()
if args.output.exists():
    raise FileExistsError(args.output)
for cmd in ((sys.executable,'build.py'),('node','test.cjs'),(sys.executable,'test_lan.py'),('node','test_clients.cjs')):
    subprocess.run(cmd, cwd=root, env=dict(os.environ, PYTHON=sys.executable),check=True)
with ZipFile(args.output,'x',compression=ZIP_DEFLATED) as z:
    for name in ('iDriveDeck-Simulator.html','lan.py','lan.js','LAN.md'):
        z.write(root/name, name)
    z.writestr('start-windows.cmd','@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>&1\r\nif errorlevel 1 (python lan.py) else (py -3 lan.py)\r\npause\r\n')
    mac = ZipInfo('start-mac.command')
    mac.create_system = 3
    mac.external_attr = 0o100755 << 16
    z.writestr(mac,'#!/bin/sh\ncd "$(dirname "$0")" || exit 1\nexec python3 lan.py\n')
with ZipFile(args.output) as archive:
    if archive.testzip():
        raise RuntimeError('Corrupt archive')
