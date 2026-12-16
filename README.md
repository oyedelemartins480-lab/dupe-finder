<p align="center"><img src="assets/banner.svg" alt="dupe-finder" width="100%"></p>

[![CI](https://github.com/oyedelemartins480-lab/dupe-finder/actions/workflows/ci.yml/badge.svg)](https://github.com/oyedelemartins480-lab/dupe-finder/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/Python%203.10%2B-5eead4?style=flat&labelColor=0e131b) ![zero dependencies](https://img.shields.io/badge/zero%20dependencies-5eead4?style=flat&labelColor=0e131b) [![MIT](https://img.shields.io/badge/licence-MIT-8b98a9?style=flat)](LICENSE)

`IMG_2041.jpg`, `IMG_2041 (1).jpg` and `WhatsApp Image 2026.jpg` might all be the same photo. `dupes` compares what is inside files, not what they are called, and barely reads your disk to do it.

```console
$ dupes demo
3.2 MB x 3
  keep   demo/phone/IMG_2041.jpg
  extra  demo/laptop/IMG_2041 (1).jpg
  extra  demo/laptop/graduation.jpg
878.9 KB x 2
  keep   demo/phone/cv.pdf
  extra  demo/laptop/cv-final-final.pdf

Scanned 6 files (16.2 MB), read 11.5 MB.
3 extra copies are using 7.3 MB.
```

Look at the last lines. It scanned everything but read much less, because the 5 MB video had a unique size and never needed opening.

## Install

```bash
pip install git+https://github.com/oyedelemartins480-lab/dupe-finder
```

## Clean up

```console
$ dupes demo --move-to demo-extras | tail -1
3 extra copies are using 7.3 MB.
Moved 3 files to demo-extras/. Check them, then delete that folder.

$ ls demo-extras
IMG_2041 (1).jpg
cv-final-final.pdf
graduation.jpg
```

There is no delete option, on purpose. Extras get moved to a folder you can look through first. The oldest copy stays where it was.

| Flag | Meaning |
| --- | --- |
| `--min-kb 100` | Skip small files |
| `--move-to DIR` | Move the extra copies out |
| `--json` | Machine-readable groups |

You can pass several folders: `dupes ~/Pictures /media/usb`.

## Why it is fast

Hashing every file means reading every byte. Most files can be ruled out far sooner, so the work happens in three passes:

```
all files ── same size? ── same first 4 KB? ── same full hash? ── duplicates
              (no reads)     (tiny reads)        (full reads)
```

Two files with different sizes can't be identical, and asking the file system for a size costs almost nothing. Each pass only sees survivors from the one before.

## Edge cases covered by tests

- Files that share a size and their first 10 KB but differ at the end
- Hard links and symlinks, which look like copies but use no extra space
- The same folder passed twice, or one folder inside another
- Empty files, which are all "identical" and never worth reporting
- Files that vanish or can't be read during the scan

## Licence

MIT. See [LICENSE](LICENSE).

---

Built by [Martins Oyedele](https://wmars.live) in Lagos, Nigeria.
