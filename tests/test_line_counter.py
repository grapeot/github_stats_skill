"""Tests for the line counter."""

from pathlib import Path

from github_stats_skill.collector import _is_binary, count_lines


def test_count_lines_basic(tmp_path: Path):
    (tmp_path / "a.py").write_text("line1\nline2\nline3\n")
    (tmp_path / "b.txt").write_text("hello\n")
    assert count_lines(tmp_path) == 4


def test_count_lines_empty_dir(tmp_path: Path):
    assert count_lines(tmp_path) == 0


def test_count_lines_skips_git(tmp_path: Path):
    (tmp_path / "a.py").write_text("line1\n")
    git_dir = tmp_path / ".git"
    git_dir.mkdir()
    (git_dir / "config").write_text("x\ny\nz\n")
    assert count_lines(tmp_path) == 1


def test_count_lines_skips_node_modules(tmp_path: Path):
    (tmp_path / "app.js").write_text("console.log('hi')\n")
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "dep.js").write_text("x\ny\nz\nw\n")
    assert count_lines(tmp_path) == 1


def test_count_lines_skips_vendor(tmp_path: Path):
    (tmp_path / "main.py").write_text("x\n")
    v = tmp_path / "vendor"
    v.mkdir()
    (v / "lib.py").write_text("a\nb\nc\n")
    assert count_lines(tmp_path) == 1


def test_count_lines_nested(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("a\nb\n")
    (tmp_path / "src" / "utils").mkdir()
    (tmp_path / "src" / "utils" / "helper.py").write_text("c\n")
    assert count_lines(tmp_path) == 3


def test_is_binary_text_file(tmp_path: Path):
    f = tmp_path / "text.txt"
    f.write_text("hello world")
    assert not _is_binary(f)


def test_is_binary_binary_file(tmp_path: Path):
    f = tmp_path / "binary.dat"
    f.write_bytes(b"\x00\x01\x02\x03")
    assert _is_binary(f)


def test_count_lines_crlf(tmp_path: Path):
    (tmp_path / "crlf.txt").write_bytes(b"line1\r\nline2\r\n")
    assert count_lines(tmp_path) == 2


def test_count_lines_empty_file(tmp_path: Path):
    (tmp_path / "empty.py").write_text("")
    assert count_lines(tmp_path) == 0
