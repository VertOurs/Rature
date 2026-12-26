# ADR 0011: an Android companion for the day and the reserve

- **Date**: 2026-12-04
- **Status**: accepted. Reopens "Dedicated Android application" and
  "Mobile version", both set aside until the planning of version 3, in a
  limited form. Decides the "Open risk" of ADR 0009, which a test on a
  real phone still has to confirm. ADR 0010 stands unchanged. Amended on
  2026-12-06, after the first test on a phone: see the addendum.

## Context

ADR 0010 made the synchronisation safe between devices: each device merges
the data file instead of replacing it. A phone is then a device like any
other, provided it can read and write the same `data.json`.

VertOurs uses the method away from the computer too: adding a task when it
comes to mind, striking one when it is done. Chantier 11 of
`docs/internal/ROADMAP.md` gives the phone a companion limited to the Day
and Reserve views. The scoping, decision by decision, is recorded in French
in `docs/internal/CADRAGE-ANDROID.md`, validated on 4 December 2026. This
ADR restates it.

A complete mobile version stays rejected: two full interfaces to maintain
for life is too much for one person. What makes a companion affordable is
that `rature.core` is pure Python with no GTK import (ADR 0002): the phone
runs the same business logic, the same merge and the same day rollover, and
only a thin interface is new.

## Principle

The phone reads and writes the same `data.json` as the computers, in a
real local folder that a third-party tool keeps in sync with Filen. The
companion synchronises nothing itself (`SPECIFICATION.md` §2.9): it does
what the desktop does, with the same `core`, hence the same merge.

Three rules settle any case this ADR does not foresee, in this order:

1. **The desktop does not change**: no regression, no visible behaviour
   modified on the desktop
2. **Never a silent loss**, as in ADR 0010
3. **The simplest** design that keeps 1 and 2

## Decision

### The tool: Flet

The companion is written with [Flet](https://flet.dev) (Python on top of
Flutter), pinned to an exact version. `flet build apk` runs in GitHub
Actions, installs the JDK and the Android SDK by itself, and bundles
CPython: `rature.core`, which needs Python 3.13 or later, runs as it is.
The APK bundles CPython 3.14, the version of the GNOME runtime the desktop
ships on.

### Synchronisation on the phone: a real local folder

A third-party tool synchronises a local folder of the phone with Filen, in
both directions. The companion reads and writes that folder like the
desktop reads and writes its own. The candidate is FolderSync, whose list
of services names Filen and which offers a two-way synchronisation.
Choosing and setting up the tool is done on the phone by the user, never
in the code: Rature names no tool and talks to none.

### Access to the folder: "All files access"

The companion asks for the Android permission `MANAGE_EXTERNAL_STORAGE`
("All files access") at its first launch. It gives a real file path to a
folder another application writes: the atomic write (`os.replace`,
ADR 0003) and the private copy of ADR 0010 are then expected to work as
they do on the desktop. The permission exists on Android 11 and later,
which becomes the minimum version of the companion.

**To validate on a real phone.** Nothing was tested on Android when this
was decided, and ADR 0009 asked for that test before any commitment. On
the synchronised folder, `core` relies on three calls: `os.replace` for
every write, `fsync` on the folder after it, and `os.link` for the backup
before a migration (`SPECIFICATION.md` §2.7.10), which the phone meets at
the next change of format. Android's shared storage may refuse one of
them, hard links first. The first slice and the manual test exist to find
out. If one fails, this ADR is amended before anything is worked around.
The first test found one: hard links, see the addendum.

**Accepted consequence**: the Play Store restricts this permission. The
companion is distributed as an APK only, as the desktop stays out of
Flathub (ADR 0001).

### Scope

The Day and Reserve views. Gestures: add, strike, unstrike, delete with
undo; draw from the reserve, send back to the reserve; priority.

Out of scope: Tomorrow, editing the recurring tasks, archives, statistics,
drag and drop, and any setting other than the data folder.

The scoping sheet does not name every case. Those settled while writing
the specification wait for VertOurs's validation, and are listed in
`SPECIFICATION.md` §2.10: renaming and freezing are left out, nothing is
deleted from the reserve, and the companion never starts from an empty
day.

The day rollover runs on the phone as on the desktop (same `core`,
ADR 0010, "A deterministic day rollover"). It is an obligation, not an
option: a device that did not roll over would hand yesterday's list back
to the others.

### A first slice that is kept, not a throwaway prototype

The roadmap planned a throwaway prototype. It is replaced by a first slice
that works end to end (Day: read, add, strike), at the quality level of
the repository, kept and extended afterwards. What it must validate is
unchanged: `core` on Android, the date formats, the permission and the
size of the APK.

### Where it lives, and how `core` is shared

- A folder `android/` at the root of the repository holds the Flet
  application, its own `pyproject.toml` with its Android dependencies, and
  its tests.
- `core` is never copied into the repository: the build of the APK takes
  it from `src/rature/core`, by a copy at build time. `flet build`
  packages one folder, `android/src`; `android/stage.py` copies `core`
  there before a build, with `rature/i18n.py` (the locale helper of the
  launcher, which imports no `gi` either) and the compiled catalogues of
  `po/`. Git ignores the copies. A local dependency was the other way: it
  needs a build backend, which the root `pyproject.toml` deliberately
  does not have (Meson installs the desktop), and the desktop must not
  change for the phone. A test checks that the companion imports nothing
  of the desktop beyond what the script copies.
- The companion carries the version of the desktop, in
  `android/pyproject.toml`; `tests/repo/test_versions.py` keeps them equal.
- The Android identifier is `io.github.vertours.rature`.
- The logic of each screen lives in a presentation module in pure Python,
  with no Flet import, tested at 100 % of its branches. The Flet view
  stays thin, as `ui/` does on the desktop (ADR 0002).

### New dependencies

`flet` and `flet-permission-handler`, both under Apache-2.0, in exact
versions, in `android/pyproject.toml` only. Neither enters the Flatpak nor
the root `pyproject.toml`: the desktop gains no dependency.

### A portable `core`, with nothing changed on the desktop

- `%-d`, an extension of `strftime` outside the C and POSIX standards,
  used in `core/dates.py`, leaves `core`. The date patterns of the
  catalogues name their parts in braces (`{weekday} {day} {month}`)
  instead of carrying `strftime` codes, and `core` writes the day of the
  month itself. The desktop shows the same text in its six languages;
  tests compare it with the earlier formats, day by day. Android's C
  library, read on 4 December 2026, does know `%-d`: the change follows
  the scoping sheet and keeps `core` within the standards, it does not
  fix a crash.
- The data folder and the state folder (the private copy) are passed as
  parameters instead of depending on the XDG variables only. On the phone,
  the private copy goes to the application's private storage.
- Everything else in `core` stays as it is. A test checks that `core`
  imports nothing specific to the desktop.

### Distribution and version

- A new workflow, `.github/workflows/android.yml`, builds a test APK,
  signed with the debug key, and attaches it to the run as an artifact.
- A signed APK is attached to the GitHub releases later. The signing key
  is a secret VertOurs creates himself.
- The end of chantier 11 gives `3.0.0`
  (`docs/internal/ROADMAP.md`). Nothing is published before.

### Language

As on the desktop: an interface in English, every visible string through
`_()`, the same gettext domain, and an up-to-date French catalogue.

### Re-read and merge on the phone

The companion reads the data again every 5 seconds while it is in the
foreground, and when it comes back to the foreground. It does nothing in
the background. A file the sync tool is still writing gets the same 30
seconds as on the desktop (ADR 0010, "Automatic re-read").

## What does not change

- The desktop: code, behaviour, Flatpak, tests
- ADR 0010: the merge, the traces, the private copy, the day rollover
- No network, no account, no synchronisation in Rature

## Facts checked

On 4 December 2026, on the sources of the day: PyPI and the repository of
Flet (`flet-dev/flet`, its `website/docs` and the code of the released
packages), the repository of rclone and the releases of Round Sync.

- Flet 1.1.4 (26 November 2026, Apache-2.0, Python 3.10 or later).
  `flet build apk` installs JDK 17 and the Android SDK when they are
  missing, and downloads the Flutter SDK it needs. Android permissions are
  declared in `[tool.flet.android.permission]`. `--split-per-abi` builds
  one APK per architecture. `FLET_CLI_LOG_FORMAT=github` formats the log
  for GitHub Actions. Without a keystore, a release build is signed with
  the debug key.
- Bundled CPython: 3.14 by default since Flet 0.86.0; 3.12, 3.13 and 3.14
  available. The version follows `--python-version`, then
  `requires-python`: `>=3.13` resolves to 3.14.
- `flet-permission-handler` 1.1.4 (Apache-2.0, pinned to `flet==1.1.4`):
  `Permission.MANAGE_EXTERNAL_STORAGE`, on Android 11 and later, and
  `open_app_settings()`.
- rclone supports Filen since 1.73. The latest release of Round Sync that
  names its rclone is on 1.68.
- Taken from the scoping sheet, which records them as checked on the same
  day, and not checked again on their source here: FolderSync lists Filen
  among its services and offers a two-way synchronisation, with no action
  by default when both sides changed, adjustable per folder pair; the
  Filen application has no folder synchronisation on mobile.

## Alternatives rejected

- **BeeWare (Toga).** Credible, but less verified here than Flet.
- **Kotlin.** It would mean rewriting `core` and its merge: two code
  bases, and two merges that must give the same result for ever.
- **The Filen application.** No folder synchronisation on mobile, only
  the upload of photos and offline files.
- **Round Sync.** Its rclone is too old for Filen.
- **Talking to Filen's API.** Network and an account inside the
  application, against `SPECIFICATION.md` §2.9.
- **The Storage Access Framework.** No real path, hence no atomic write.
- **A throwaway prototype.** An unattended session writes at showcase
  level anyway: throwing the result away would be lost work.

## Consequences

- `docs/internal/SPECIFICATION.md` gains §2.10 (the companion) and §3.19
  (its interface)
- The work is split into steps A1 to A7 in `docs/internal/ROADMAP.md`,
  chantier 11, on one branch, `feat/android-companion`, with one draft
  pull request
- What cannot be verified without a phone (the application on a real
  device, the permission, the sync tool) is a manual test by VertOurs,
  listed in the pull request
- The criterion that closes chantier 11 is unchanged: a week of real use,
  phone and desktop on the same data, with no loss

## Addendum (2026-12-06): no hard links on the phone's shared storage

The first test on a real phone was run on 6 December 2026, the data
folder under `/storage/emulated/0`, kept in sync by FolderSync.
The `data.json` it held was in format 4, written by Rature 2.3.0. The
companion showed "Rature could not use its data folder.": opening a file
of an older format makes the backup before migration first
(`SPECIFICATION.md` §2.7.10), and that backup needs `os.link`.

Read the same day in the source of Android's MediaProvider, which serves
the shared storage through FUSE (`jni/FuseDaemon.cpp`, `master` branch of
the AOSP mirror): the table of operations leaves `link` commented out,
with `symlink`. `rename`, `fsync`, `fsyncdir` and `create` are there. The
error a refused hard link comes back with was not read anywhere, and the
phone did not show it. On the emulator of the smoke test (Android 14),
`ln` in the shared storage answers "Permission denied".

### Decision

Where `os.link` fails for any reason other than a name already taken, the
copy is created exclusively (`open(path, "xb")`), which refuses a name
already taken as `os.link` does, and its content is written and flushed
to disk through that one handle. The application's log keeps the reason
the system gave for the refusal.

What is kept: a file that exists is never replaced, the copy is byte for
byte, and a failed copy raises before any migrated data is written; what
a failed write leaves under the name is removed.

What is given up, on such a storage only: the content no longer appears
whole in one step. A process killed before the write ends leaves a backup
cut short, which the next start takes for the original and does not
replace; the `data.json` beside it is then still the untouched original.
ADR 0009 named this fallback and its cost when it found it was not needed
on the desktop.

Rejected: taking the name with an empty file, then renaming the complete
temporary file over it, so that the content appears whole. Between those
two calls a file the sync tool delivers under the same name would be
replaced, the one thing this copy must never do. A review found it after
the first version of the fallback was written that way.

Any refusal triggers the fallback, not one error code: the code depends
on the kernel and on the file system, and a real failure (no space, no
right to write) fails the exclusive creation too, with its own error.

### What it changes on the desktop

Nothing where `os.link` works, which is every folder the desktop was
tested on, the portal mount included (ADR 0009, addendum). A data folder
on a file system without hard links, a FAT key for instance, was never
tried: it would have refused to open a file of an older format, and
would now make its backup the same way. The two copies of "joining another folder"
(`SPECIFICATION.md` §3.17) go through the same function and gain the
same fallback.

### What the emulator proved, and what is left for the phone

The phone stopped at the backup, before its first write: `os.replace` and
the `fsync` of the folder were still unproven there. The smoke test of the
APK (`android/smoke.py`) now opens a format 4 file on the shared storage
of an Android 14 emulator, which refuses hard links as the phone does,
then adds a task. On 6 December 2026 the log of the application named the
refusal, the backup was the pushed file byte for byte, and the data file
came back in format 5 with the added task: the fallback, `os.replace` and
the `fsync` of the folder work there.

Left for the manual test: the same on a real device, with the sync tool
writing in the same folder.
