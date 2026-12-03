"""The download pipeline shared by the GUI and the command line.

    link / saved file  ->  HTML  ->  Work  ->  story folder
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from .ao3 import AO3Error, extract_work_id, is_series_link, parse_work
from .bundle import BundleOptions, BundleResult, write_bundle
from .fetch import Fetcher

__all__ = ["Job", "parse_inputs", "run_job"]

StatusCallback = Callable[[str], None]


@dataclass
class Job:
    """One thing the user asked for: an AO3 work id, or a saved HTML file."""
    label: str
    work_id: Optional[str] = None
    file: Optional[Path] = None
    error: Optional[str] = None         # set when the input could not be understood


def parse_inputs(text: str) -> list[Job]:
    """Turn pasted text (links separated by white space) into jobs."""
    jobs: list[Job] = []
    seen: set[str] = set()
    for token in text.split():
        token = token.strip("<>\"',;")
        if not token:
            continue
        work_id = extract_work_id(token)
        if work_id:
            if work_id not in seen:
                seen.add(work_id)
                jobs.append(Job(label=f"work {work_id}", work_id=work_id))
        elif is_series_link(token):
            jobs.append(Job(label=token, error="Series links are not supported yet. Paste the "
                                               "links of the individual works instead."))
        else:
            jobs.append(Job(label=token, error="Not an AO3 work link."))
    return jobs


def run_job(job: Job, out_root: Path, options: BundleOptions, fetcher: Optional[Fetcher] = None,
            allow_adult: bool = False, on_status: Optional[StatusCallback] = None,
            on_progress: Optional[Callable[[int, int], None]] = None) -> BundleResult:
    """Download (or read) one work and write its story folder.

    Raises :class:`ao3psp.ao3.AO3Error` with a message fit to show the user.
    """
    say = on_status or (lambda msg: None)
    if job.error:
        raise AO3Error(job.error)

    if job.file is not None:
        say(f"Reading {job.file.name}...")
        try:
            html = job.file.read_bytes()
        except OSError as exc:
            raise AO3Error(f"Could not read {job.file.name}: {exc.strerror or exc}") from exc
        url = ""
    else:
        assert job.work_id is not None
        fetcher = fetcher or Fetcher(on_status=say)
        html, url = fetcher.get_work_html(job.work_id, allow_adult=allow_adult)

    say("Converting for the PSP...")
    work = parse_work(html, url)
    result = write_bundle(work, out_root, options, progress=on_progress)
    say(f"Saved “{result.title}” ({result.chapters} chapters, {result.words:,} words).")
    return result
