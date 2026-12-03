#!/usr/bin/env python3
"""Developer helper: run the reader in PPSSPP under its autotest script.

Installs the freshly built EBOOT.PBP, a story and an autotest script into
PPSSPP's memory stick folder, starts the emulator, waits for the script to
finish, and collects the screenshots it took as PNG files.

    python tools/run_in_ppsspp.py --ppsspp C:/path/to/ppsspp_win
    python tools/run_in_ppsspp.py --ppsspp ... --story output/Some_Story --script my_script.txt
    python tools/run_in_ppsspp.py --convert-only psp_reader/build/shots/shots   # just BMP -> PNG

The autotest script is removed from the memory stick afterwards, so starting
the reader by hand in PPSSPP gives you the normal, interactive app.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ao3psp.library import APP_FOLDER, find_eboot  # noqa: E402

EXECUTABLES = ("PPSSPPWindows64.exe", "PPSSPPWindows.exe", "PPSSPPSDL", "ppsspp")


def convert_shots(shots: Path, out: Path, scale: int = 1) -> list[Path]:
    """Convert every BMP in `shots` to a PNG in `out`."""
    from PIL import Image

    out.mkdir(parents=True, exist_ok=True)
    written = []
    for bmp in sorted(shots.glob("*.bmp")):
        image = Image.open(bmp).convert("RGB")
        if scale != 1:
            image = image.resize((image.width * scale, image.height * scale), Image.NEAREST)
        target = out / (bmp.stem + ".png")
        image.save(target, optimize=True)
        written.append(target)
    return written


def find_executable(ppsspp: Path) -> Path:
    for name in EXECUTABLES:
        if (ppsspp / name).is_file():
            return ppsspp / name
    raise SystemExit(f"No PPSSPP executable found in {ppsspp}")


def install(app_dir: Path, eboot: Path, story: Path, script: Path) -> None:
    books = app_dir / "books"
    books.mkdir(parents=True, exist_ok=True)
    shutil.copy2(eboot, app_dir / "EBOOT.PBP")
    shutil.copy2(script, app_dir / "autotest.txt")

    target = books / story.name
    target.mkdir(exist_ok=True)
    for item in sorted(story.iterdir()):
        # like the downloader: never touch a bookmark that is already there
        if item.is_file() and item.name != "save.dat":
            shutil.copy2(item, target / item.name)

    shots = app_dir / "shots"
    if shots.is_dir():
        for old in shots.iterdir():
            if old.suffix.lower() in (".bmp", ".txt"):
                old.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ppsspp", type=Path, help="folder that contains the PPSSPP executable and memstick/")
    ap.add_argument("--story", type=Path, default=ROOT / "psp_reader" / "tests" / "sample_story")
    ap.add_argument("--script", type=Path, default=ROOT / "psp_reader" / "tests" / "autotest.txt")
    ap.add_argument("--out", type=Path, default=ROOT / "psp_reader" / "build" / "ppsspp_shots")
    ap.add_argument("--timeout", type=float, default=120.0, help="seconds to wait for the script to finish")
    ap.add_argument("--scale", type=int, default=1, help="enlarge the PNGs by this whole factor")
    ap.add_argument("--keep-open", action="store_true", help="leave PPSSPP running afterwards")
    ap.add_argument("--convert-only", type=Path, metavar="DIR",
                    help="only convert the BMP files in DIR to PNG (into --out)")
    args = ap.parse_args()

    if args.convert_only:
        for path in convert_shots(args.convert_only, args.out, args.scale):
            print(path)
        return 0

    if not args.ppsspp:
        ap.error("--ppsspp is required (or use --convert-only)")
    eboot = find_eboot(ROOT)
    if eboot is None:
        raise SystemExit("EBOOT.PBP not found: build the reader first (see README).")
    exe = find_executable(args.ppsspp)
    app_dir = args.ppsspp / "memstick" / "PSP" / "GAME" / APP_FOLDER
    install(app_dir, eboot, args.story, args.script)
    print(f"installed {eboot.name} and {args.story.name} into {app_dir}")

    done = app_dir / "shots" / "done.txt"
    process = subprocess.Popen([str(exe), str(app_dir / "EBOOT.PBP")], cwd=str(args.ppsspp))
    deadline = time.monotonic() + args.timeout
    try:
        while not done.exists():
            if process.poll() is not None:
                print(f"PPSSPP exited early with code {process.returncode}")
                break
            if time.monotonic() > deadline:
                print(f"timed out after {args.timeout:.0f} s waiting for {done.name}")
                break
            time.sleep(0.5)
    finally:
        time.sleep(0.5)                     # let the last file be flushed
        if not args.keep_open and process.poll() is None:
            process.terminate()
        (app_dir / "autotest.txt").unlink(missing_ok=True)

    log = app_dir / "shots" / "log.txt"
    if log.exists():
        print("--- log.txt")
        print(log.read_text(encoding="utf-8", errors="replace").rstrip())
    written = convert_shots(app_dir / "shots", args.out, args.scale)
    print(f"--- {len(written)} screenshots in {args.out}")
    return 0 if done.exists() and written else 1


if __name__ == "__main__":
    sys.exit(main())
