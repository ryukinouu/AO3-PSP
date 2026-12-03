import os
import sys

import pytest

import fetch_ao3
from ao3psp import console, paths


def test_from_a_checkout_everything_stays_in_the_checkout():
    assert not paths.FROZEN
    assert (paths.CHECKOUT / "fetch_ao3.py").is_file()
    assert paths.default_library() == paths.CHECKOUT / "output"
    assert paths.downloads_root() == paths.CHECKOUT


def test_the_packaged_program_keeps_nothing_beside_its_code(monkeypatch, tmp_path):
    # packaged, CHECKOUT is a temporary folder that is deleted on exit
    monkeypatch.setattr(paths, "FROZEN", True)
    monkeypatch.setattr(paths, "documents_dir", lambda: tmp_path / "Documents")
    monkeypatch.setattr(paths, "settings_dir", lambda: tmp_path / "settings")
    assert paths.default_library() == tmp_path / "Documents" / "AO3 Stories"
    assert paths.downloads_root() == tmp_path / "settings"
    for folder in (paths.default_library(), paths.downloads_root()):
        assert folder != paths.CHECKOUT and paths.CHECKOUT not in folder.parents


def test_user_folders():
    assert paths.documents_dir().is_dir()
    assert paths.settings_dir().name == "AO3PSP"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows keeps preferences under %APPDATA%")
def test_settings_dir_follows_appdata(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert paths.settings_dir() == tmp_path / "AO3PSP"


def test_icon_is_an_ico_file():
    assert paths.ICON.read_bytes()[:4] == b"\0\0\1\0"


def test_borrow_console_leaves_a_normal_python_alone():
    before = (sys.stdout, sys.stderr)
    console.borrow_console()
    assert (sys.stdout, sys.stderr) == before


@pytest.mark.skipif(sys.platform != "win32", reason="uses the Windows process list")
def test_parent_of():
    assert console._parent_of(os.getpid()) == os.getppid()
    assert console._parent_of(0xFFFFFFF0) == 0          # no such process


def test_command_line_converts_a_saved_file(tmp_path, capsys):
    saved = paths.CHECKOUT / "tests" / "fixtures" / "download.html"
    assert fetch_ao3.main([str(saved), "-o", str(tmp_path)]) == 0
    assert (tmp_path / "The_Lighthouse_Letters" / "meta.txt").is_file()
    assert "The_Lighthouse_Letters" in capsys.readouterr().out
