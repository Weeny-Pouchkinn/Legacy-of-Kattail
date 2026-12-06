"""(Re)create the "Legacy of Kattail Painter" shortcut next to painter_data.

    python -B legacy_of_kattail_painter/painter_data/make_shortcut.py

Windows shortcuts store absolute paths, so run this again after moving the mod folder or
reinstalling Python. The shortcut starts painter.py with pythonw (no console window) and
uses assets/painter_icon.ico. For a console with error output, use run_painter.bat instead.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINK = HERE.parent / "Legacy of Kattail Painter.lnk"
ICON = HERE / "assets" / "painter_icon.ico"


def pythonw() -> Path:
    exe = Path(sys.executable)
    candidate = exe.with_name("pythonw.exe")
    return candidate if candidate.is_file() else exe


def ps_quote(text: str) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def main() -> int:
    script = "\n".join([
        "$shell = New-Object -ComObject WScript.Shell",
        f"$link = $shell.CreateShortcut({ps_quote(LINK)})",
        f"$link.TargetPath = {ps_quote(pythonw())}",
        f"$link.Arguments = {ps_quote(chr(34) + '-B' + chr(34) + ' ' + chr(34) + str(HERE / 'painter.py') + chr(34))}",
        f"$link.WorkingDirectory = {ps_quote(HERE)}",
        f"$link.IconLocation = {ps_quote(str(ICON) + ',0')}",
        "$link.Description = 'Legacy of Kattail Painter'",
        "$link.Save()",
    ])
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], check=True)
    print(f"Wrote {LINK}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
