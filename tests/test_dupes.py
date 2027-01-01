import os

import pytest

from dupe_finder import Stats, find_duplicates
from dupe_finder.cli import human, main


def names(groups):
    return [sorted(p.name for p in g) for g in groups]


def test_matches_content_not_name(tmp_path):
    (tmp_path / "a.txt").write_text("hello")
    (tmp_path / "b.md").write_text("hello")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub/a.txt").write_text("other")
    assert names(find_duplicates([tmp_path])) == [["a.txt", "b.md"]]


def test_same_size_and_same_start_but_different_end(tmp_path):
    head = b"x" * 10_000
    (tmp_path / "a").write_bytes(head + b"1")
    (tmp_path / "b").write_bytes(head + b"2")
    assert find_duplicates([tmp_path]) == []


def test_unique_sizes_are_never_read(tmp_path):
    for i in range(1, 6):
        (tmp_path / str(i)).write_bytes(b"z" * i * 1000)
    stats = Stats()
    find_duplicates([tmp_path], stats=stats)
    assert (stats.files, stats.bytes_read) == (5, 0)


def test_biggest_waste_first_and_oldest_kept(tmp_path):
    for n in ("s1", "s2"):
        (tmp_path / n).write_bytes(b"s" * 10)
    for n, t in (("new", 2_000_000_000), ("old", 1_000_000_000)):
        (tmp_path / n).write_bytes(b"L" * 9000)
        os.utime(tmp_path / n, (t, t))
    assert [[p.name for p in g] for g in find_duplicates([tmp_path])] == [["old", "new"], ["s1", "s2"]]


def test_ignores_empty_files_links_and_overlapping_roots(tmp_path):
    (tmp_path / "e1").touch(); (tmp_path / "e2").touch()
    (tmp_path / "real").write_text("data")
    try:
        os.link(tmp_path / "real", tmp_path / "hard")
        os.symlink(tmp_path / "real", tmp_path / "soft")
    except OSError:
        pytest.skip("links not supported here")
    assert find_duplicates([tmp_path, tmp_path]) == []


def test_move_to_keeps_one_copy_and_all_names(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    for d in ("1", "2", "3"):
        (src / d).mkdir(parents=True)
        (src / d / "f.txt").write_text("same")
    assert main([str(src), "--move-to", str(out)]) == 0
    assert len(list(src.rglob("*.txt"))) == 1
    assert sorted(p.name for p in out.iterdir()) == ["f (1).txt", "f.txt"]


def test_human():
    assert [human(n) for n in (5, 2048, 3 * 1024**2)] == ["5 B", "2.0 KB", "3.0 MB"]


def test_files_already_moved_aside_are_ignored(tmp_path):
    aside = tmp_path / "aside"
    aside.mkdir()
    (aside / "a").write_text("same")
    (tmp_path / "a").write_text("same")
    assert main([str(tmp_path), "--move-to", str(aside)]) == 0
    assert (tmp_path / "a").exists()
