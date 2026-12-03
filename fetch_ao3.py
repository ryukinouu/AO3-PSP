#!/usr/bin/env python3
"""AO3 -> PSP: download Archive of Our Own stories for the PSP reader.

Run with no arguments to open the desktop app:

    python fetch_ao3.py

or give it links (or files saved with AO3's Download > HTML button) to work
from the command line:

    python fetch_ao3.py https://archiveofourown.org/works/61971136
    python fetch_ao3.py saved_story.html --send-to E:\\

The same program is also packaged as a single executable that needs no Python
(AO3PSP.exe; see fetch_ao3.spec).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ao3psp.console import borrow_console
from ao3psp.paths import default_library


def _cli(args: argparse.Namespace) -> int:
    from ao3psp.ao3 import AO3Error
    from ao3psp.bundle import BundleOptions
    from ao3psp.fetch import DEFAULT_USER_AGENT, Fetcher
    from ao3psp.library import resolve_books_dir, send_to_psp
    from ao3psp.pipeline import Job, parse_inputs, run_job

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    jobs: list[Job] = []
    for item in args.links:
        path = Path(item)
        if path.is_file():
            jobs.append(Job(label=path.name, file=path))
        else:
            jobs += parse_inputs(item)

    last = [""]

    def status(message: str) -> None:
        # countdown messages overwrite each other instead of scrolling
        end = "\r" if "Retrying in" in message else "\n"
        pad = " " * max(0, len(last[0]) - len(message))
        print("  " + message + pad, end=end, flush=True)
        last[0] = message if end == "\r" else ""

    fetcher = Fetcher(user_agent=args.user_agent or DEFAULT_USER_AGENT, on_status=status)
    options = BundleOptions(include_notes=not args.no_notes, ascii_punctuation=args.ascii)
    out_root = Path(args.output)
    books = resolve_books_dir(Path(args.send_to)) if args.send_to else None

    failures = 0
    for job in jobs:
        print(f"[{job.label}]")
        try:
            result = run_job(job, out_root, options, fetcher=fetcher,
                             allow_adult=args.adult, on_status=status)
        except AO3Error as exc:
            failures += 1
            print(f"  FAILED: {exc}")
            continue
        except KeyboardInterrupt:
            print("\n  Cancelled.")
            return 130
        print(f"  -> {result.path}")
        for warning in result.warnings:
            print(f"  note: {warning}")
        if books is not None:
            dest = send_to_psp(result.path, books)
            print(f"  copied to {dest}")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    borrow_console()
    parser = argparse.ArgumentParser(
        description="Download AO3 stories into the PSP reader's format. "
                    "With no links, opens the desktop app.")
    parser.add_argument("links", nargs="*",
                        help="AO3 work links / ids, or .html files saved with AO3's Download button")
    parser.add_argument("-o", "--output", default=str(default_library()),
                        help="library folder to write stories into (default: %(default)s)")
    parser.add_argument("--adult", action="store_true",
                        help="confirm you are willing to view works AO3 marks as adult content")
    parser.add_argument("--ascii", action="store_true",
                        help="flatten curly quotes, dashes and ellipses to plain ASCII")
    parser.add_argument("--no-notes", action="store_true",
                        help="leave out author's notes and chapter summaries")
    parser.add_argument("--send-to", metavar="DIR",
                        help="also copy each story to this memory stick (or PPSSPP memstick folder)")
    parser.add_argument("--user-agent", help="override the User-Agent sent to AO3")
    # opens the app and closes it again: the check CI makes on the packaged program
    parser.add_argument("--self-test", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.self_test:
        try:
            from ao3psp.gui import self_test
            return self_test()
        except Exception:                                             # noqa: BLE001
            # report and exit: the packaged program would otherwise put up an
            # error dialog and wait for someone to close it
            import traceback
            traceback.print_exc()
            return 1
    if not args.links:
        from ao3psp.gui import run
        return run(Path(args.output))
    return _cli(args)


if __name__ == "__main__":
    sys.exit(main())
