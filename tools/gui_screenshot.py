#!/usr/bin/env python3
"""Developer helper: open the desktop app, take a screenshot of it, and quit.

    python tools/gui_screenshot.py out.png [--dark] [--library DIR] [--folder-label TEXT]

Used to produce the README screenshots and to eyeball layout changes.  It runs
with throw-away settings, so it never touches your real preferences.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--dark", action="store_true")
    ap.add_argument("--library", type=Path, default=ROOT / "output")
    ap.add_argument("--links", default="", help="text to pre-fill in the links box")
    ap.add_argument("--folder-label", default="",
                    help="text to show as the library folder (keeps your real path out of screenshots)")
    args = ap.parse_args()

    from PIL import ImageGrab

    from ao3psp.gui import App, Settings

    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(Path(tmp) / "settings.json")
        settings.data.update(appearance="Dark" if args.dark else "Light",
                             output_dir=str(args.library))
        app = App(settings=settings)
        if args.links:
            app.links.insert("1.0", args.links)
        if args.folder_label:
            app.folder_label.configure(text=args.folder_label)

        def grab() -> None:
            app.update_idletasks()
            x, y = app.winfo_rootx(), app.winfo_rooty()
            box = (x, y, x + app.winfo_width(), y + app.winfo_height())
            ImageGrab.grab(bbox=box, all_screens=True).save(args.out)
            app.destroy()

        app.attributes("-topmost", True)
        app.after(1500, grab)
        app.mainloop()
    print(f"saved {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
