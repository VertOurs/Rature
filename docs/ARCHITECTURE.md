# Architecture

Where things live, and why. Updated whenever the structure changes.

A section number such as §3.2 refers to the product specification,
`docs/internal/SPECIFICATION.md`, an internal document in French.

---

## The rule that matters

**`core/` knows nothing about the graphical interface.** No file under
`core/` imports `gi`, GTK, Adw or Gdk. If a function needs GTK, it does not
belong in `core/`. The reasoning and its consequences are in
[`docs/adr/0002-core-ui-separation.md`](adr/0002-core-ui-separation.md).

---

## Layout

```text
rature/
├── src/meson.build             Fills config.py, installs the package
│                               under datadir (ADR 0006), the launcher
│                               under bindir
├── src/rature.in               Launcher, configured by Meson
├── src/rature/
│   ├── core/                   Business logic, zero GTK
│   │   ├── models.py           Task, PreparedTask, ReserveItem, RecurringItem, Deletion, Trace
│   │   ├── session.py          Rules: add, strike, day rollover
│   │   ├── merge.py            Merge two versions of the data, item by item
│   │   ├── recurrence.py       Which recurring templates apply on a date:
│   │   │                       weekly or monthly, skipped, paused
│   │   ├── storage.py          Data paths, atomic JSON writes, archiving
│   │   ├── validation.py       Strict type checks of the decoded files
│   │   ├── migrations.py       Version-to-version migration base
│   │   ├── app.py              Coordination: App, one Session, one clock
│   │   ├── dates.py            Displayed dates, format from the catalogue (§3.8)
│   │   ├── export.py           Render a day as plain text (§3.12)
│   │   ├── search.py           Case- and accent-insensitive archive search (§3.13)
│   │   └── stats.py            Per-day archive counters (§3.14)
│   ├── ui/                     Everything that touches GTK
│   │   ├── application.py      Adw.Application, actions, shortcuts
│   │   ├── window.py           Main window, App, timer, navigation
│   │   ├── data_folder.py      Dialogs to choose and join a data folder, §3.17
│   │   ├── preferences_dialog.py Preferences: the detailed log, §3.18
│   │   ├── day_view.py         Day view, SPECIFICATION.md §3.2
│   │   ├── task_row.py         Row shared by both Day-view blocks
│   │   ├── tomorrow_view.py    Tomorrow view, §3.16
│   │   ├── prepared_row.py     Prepared task row of the Tomorrow view
│   │   ├── tomorrow_recurring_row.py Row of the Tomorrow view's upper
│   │   │                       block: a recurring task, which can be
│   │   │                       skipped, or a scheduled item
│   │   ├── reserve_view.py     Reserve view, §3.3
│   │   ├── reserve_row.py      Reserve row: send button, drag source,
│   │   │                       scheduled date
│   │   ├── schedule_dialog.py  Calendar to schedule a reserve item, §3.3
│   │   ├── recurring_view.py   Recurring view, §3.4
│   │   ├── recurring_form.py   AdwDialog to create/edit a recurring task
│   │   ├── recurring_row.py    Recurring row: text, cadence subtitle,
│   │   │                       dimmed while paused
│   │   ├── archives_window.py  Archives window, §3.5, with search
│   │   ├── archive_date_row.py Sidebar date entry of the Archives window
│   │   ├── archive_task_row.py Read-only task row of the Archives window
│   │   ├── statistics_window.py Statistics window, §3.14
│   │   ├── statistics_row.py   One table row of the Statistics window
│   │   ├── editable_row.py     Base of the Day, Reserve and Tomorrow rows:
│   │   │                       rename, priority, delete, drag-and-drop
│   │   ├── inline_rename.py    In-place rename, shared by the list views
│   │   ├── list_helpers.py     GtkListBox plumbing shared by the views
│   │   ├── reorder.py          Where a drag-and-drop reorder lands (no gi)
│   │   └── weekdays.py         Locale weekday names via strftime (no gi)
│   ├── config.py.in            Build-time constants, filled by Meson
│   ├── i18n.py                 Launcher locale helpers (no gi)
│   ├── logging_setup.py        Stderr handler, RATURE_LOG_LEVEL, and the
│   │                           detailed log of a session (no gi)
│   └── main.py                 Process entry point
├── android/                    The Android companion (ADR 0011), built by Flet
│   ├── src/
│   │   ├── main.py             Entry point `flet build` looks for
│   │   └── rature_android/
│   │       ├── companion.py    The screen to show, the open data, the re-read
│   │       ├── day.py          The Day view without its widgets
│   │       ├── reserve.py      The Reserve view without its widgets
│   │       ├── settings.py     The chosen data folder, in the private storage
│   │       ├── language.py     The phone's language, the desktop's catalogues
│   │       ├── logging_setup.py  Stderr handler, for core's log too
│   │       └── view.py         The Flet view, the only module importing Flet
│   ├── stage.py                Copies core and the icon, compiles the catalogues, before a build
│   ├── smoke.py                Smoke test of the APK on an emulator, through adb
│   ├── tests/                  pytest, run from android/
│   └── pyproject.toml          Flet settings, dependencies, tool configuration
├── data/
│   ├── ui/                     One .ui per @Gtk.Template module, same name
│   ├── icons/
│   ├── *.desktop.in
│   ├── *.metainfo.xml.in
│   └── *.gschema.xml           Settings of the device: window geometry,
│                               data folder, detailed log
├── po/                         LINGUAS, POTFILES.in, one .po per language
├── tests/
│   ├── core/                   rature.core, imports no gi
│   ├── static/                 The rest of the product, without GTK:
│   │                           .ui wiring, translations, gi-free helpers
│   ├── repo/                   The repository's tooling: versions,
│   │                           packaging, lint, contrib/; left out of
│   │                           meson test
│   ├── ui/                     Real widgets under gtk4-broadwayd
│   └── data/formats/           Files written by released versions
├── build-aux/
│   ├── flatpak/                 Flatpak manifest, repo signing, landing page
│   ├── aur/                     PKGBUILD, .SRCINFO, checksum filler
│   ├── copr/                    Fedora .spec
│   └── mageia/                  Mageia .spec
├── contrib/
│   └── filen/                   Optional Filen setup script and NixOS
│                                module, not installed by Meson
├── docs/
├── meson.build
└── pyproject.toml              Project metadata, the development
                                dependency group, and the settings of
                                ruff, mypy, pytest and coverage
```

---

## What each layer does

### `core/models.py`
Pure data structures, no complex behaviour: `dataclass`es that serialise to
a dict and back, and validate their own invariants on construction. Nothing
else.

### `core/session.py`
The heart of the rules. Holds one day's state and the operations on it:
add, strike, unstrike, rename, delete, reorder, lock, send to the reserve,
draw from the reserve, roll over to the next day.

Drawing from the reserve is a move, never a copy. The item leaves the
reserve and the created task keeps a `ReserveSource` (the item's id and
creation date, one optional field in memory), so an unfinished task can be
put back at the next rollover.

Reads and writes no file. Takes and returns objects, and every operation
that needs the time takes `now`/`today` as a parameter.

The rollover reads no time at all (`roll_over_to`, to a given date): the
items it creates get identifiers derived by `uuid5` from a fixed namespace,
the date and their source, and the modification time of that source, so
that two devices rolling the same data over to the same date produce the
same items for the merge to recognise. What left the ending day (struck,
deleted, moved) leaves a trace on the reserve item it would have become.
The rules are in `docs/adr/0010-merge-across-devices.md`, "A deterministic
day rollover".

Since format 6 (`docs/adr/0012-schedule-and-recurring-options.md`) the
rollover also brings in the reserve items whose date has come
(`_inject_scheduled`, after the templates and before Tomorrow's tasks),
each as a task whose identifier `scheduled_task_id` derives from the date
and the item. A template that is paused or skips the date is not
injected and leaves a trace of the task it would have made. A gesture on
a task made from a scheduled item never dates it before its item
(`_date`), and a gesture on the item takes its older task out of the day
at once (`_outlive_its_scheduled_task`): both mirror the one rule the
merge applies across two lists, below.

### `core/merge.py`
Merges two versions of the data, like KeePass: `merge` for the main file,
`merge_days` for one day, the current one or an archive. Pure: it reads no
file and no clock, leaves both versions untouched, and gives the same
result whichever comes first. Each item keeps its latest version unless a
trace of its list is at least as recent; each list keeps the order of the
version reordered last; duplicate task numbers are renumbered. A version
of an older date is first rolled over to the other's date with
`Session.roll_over_to`; the day it ends comes back with the result, for
the caller to archive. `purged` drops the file-level traces older than 30
days before the day's date. The rules are in
`docs/adr/0010-merge-across-devices.md`; the tests check symmetry,
idempotence and convergence on random gestures from fixed seeds. For
`App`'s technical log, `changes` counts what a merge changed, item by item,
and `latest_time` gives the latest time a version holds, to note a device
clock set in the future.

One rule reads two lists (`_given_way_to_reserve_items`, ADR 0012): a task
the rollover made from a scheduled reserve item, not struck, gives way
when the merged reserve holds that item, or a trace of it, later than the
task. A device that rolled over on data it had not refreshed would
otherwise bring back an item handled elsewhere. The rule hands the merge
of the day a trace, so the order and the archives follow the usual rules.

### `core/storage.py`
Data paths, reading, atomic writing, archiving. The atomic-write procedure,
directory `fsync` included, is in
[`docs/adr/0003-single-json-file.md`](adr/0003-single-json-file.md).

`list_archives` returns the dates present in `archive/`, most recent first,
by reading file names only: it opens no content and cannot fail on a
damaged archive (a name shaped like a date but impossible, such as
`2026-02-30.json`, is skipped). `load_archive` reads, migrates and returns
a `Day`, letting the error propagate if the file is unreadable.
`archived_day` does the same for the merge before an archive is rewritten,
backup of an older format included, and `set_archive_aside` renames one that
does not load.

`keep_private_copy`, `read_private_copy` and `forget_private_copy` handle the
private copy (ADR 0010): `private-copy.json` in `xdg_state_dir()`, holding the
data folder's path, the time of the write and the data, written atomically
with mode `0o600`, its data migrated on reading like the main file's.

Every function of the module takes its folder as a parameter: `data_dir`, and
`state_dir` for the private copy. The XDG folders are only the defaults, the
desktop's. A device without them, the Android companion (ADR 0011), passes
its own, and `App.open` hands `state_dir` down.
`tests/core/test_core_is_portable.py` keeps `core` free of anything else that would tie it to the desktop: an
import outside a short list of portable standard modules, or a `strftime`
code with a flag, an extension outside the C and POSIX standards.

When `load` migrates the main file, it first keeps the file as it was on
disk, byte for byte, as `data.json.v<N>.bak`, `N` being the version read.
The copy goes through a temporary file and `os.link`, which never
overwrites: an existing backup is kept, and an interrupted copy leaves no
truncated one. On a storage that refuses hard links (ADR 0009, addendum of
2026-12-06; Android's shared storage, ADR 0011, addendum), the copy is
created exclusively and written through that handle: an existing backup is
still never replaced, but a process killed during the write can leave a
copy cut short. A failed copy raises `OSError`, so no migrated data is
written without a backup. An archive of an older format gets the same
backup before the merge rewrites it (`archived_day`, above).

### `core/migrations.py`
One function per version jump, each with its own test over a sample of the
previous version's data.

The format is born at version 1 with the reserve and the recurring
templates; the base existed from day one, because adding it later, over
real data, is far riskier. Version 2 adds `every_other_week_from` to each
recurring template, `null` for all of them on migration. Version 3 adds
`priority` to each task, deletion entry and reserve item, `false` for all of
them. Version 4 adds the `tomorrow` list to the main file, empty on
migration. Version 5 adds what the merge across devices needs
(`docs/adr/0010-merge-across-devices.md`): `modified` on every task,
prepared task, reserve item and template, the day's `removed`,
`order_modified` and `locked_modified`, and in the main file
`reserve_order_modified` and `tomorrow_order_modified`. Every time it adds
is 1 January 1970, UTC, written as fixed text, and every trace list is
empty: two devices migrating the same file get the same bytes. Archive
files go through the same chain; they carry no `recurring`, `reserve` or
`tomorrow` key, so only their tasks and deletion entries change, version 4
only bumps their number, and version 5 adds the day's fields and each
task's `modified`.

Version 6 adds `scheduled` to each reserve item, `null` on migration, and
`month_day`, `skipped` and `paused` to each template, `null`, empty and
`false` (`docs/adr/0012-schedule-and-recurring-options.md`); it changes no
`modified`, and an archive only changes its number.

### `core/app.py`
`App` coordinates a `Session` with `storage` behind a single injectable
clock (`clock`, a `Callable[[], datetime]`, the system clock by default).
It is the project's only clock seam: `session.py` and `storage.py` always
receive `now`/`today` as arguments and never read the time themselves.

`App.open` loads the file and never creates or replaces one. A data folder
that does not exist is a first launch, an empty day in memory: the folder and
`data.json` are born together with the first gesture. A folder without
`data.json` raises `DataFileMissingError`, a file that does not load raises
`DataFileUnreadableError`, and the interface blocks on a message: only the
user's confirmation, through `App.start_empty`, sets a file aside
(`storage.set_aside`) and writes an empty day, this folder's private copy
merged into it. The interface opens through `Opening`, which gives such a
file 30 seconds to arrive before either error goes up, and raises
`DataFileNotReadyError` meanwhile (ADR 0010, "Automatic re-read").
`App.open` lets
`migrations.FutureVersionError` pass through without building anything for a
future version. It also lets any other `OSError` pass through (folder or file
out of reach, backup impossible); the interface then alerts and quits, as for
a future version (`SPECIFICATION.md` §3.6). Before returning it always runs
`ensure_day`: the caller always gets an `App` already up to date and never has
to know a rollover happened.

`ensure_day` runs the rollover in memory and never writes. It returns the day
it rolled away from, or `None`, and keeps that day in a list of pending
archives, oldest first: more than one when the application stays open several
nights without a gesture. The first gesture writes them through `App._save`,
then the main file (`SPECIFICATION.md` §2.5). An archive leaves the list once
on disk, so a retry after a failed write writes only what is still missing.
`take_written_archives` tells the interface which dates to refresh.
`archives` and `read_archive` are the archive-reading passthroughs; `ui/` never calls `storage` directly.
`archive_matches`, `statistics`, `day_text` and `archived_day_text`
likewise wrap `core/search`, `core/stats` and `core/export` so `ui/`
imports only `rature.core.app`.

A per-mutation wrapper over `Session` (`add`, `strike`, `delete`,
`move_before`, `add_to_reserve`, ...) goes through `App._gesture`, which reads
the main file again, applies the gesture once and saves. `now`/`today` come
from `clock`. A file whose SHA-256 fingerprint changed since the last read or
write is merged with memory (`core/merge.py`, ADR 0010): the result is written
at once if it differs from the file, as data, not bytes, pending archives
first, and `take_reloaded` tells the interface to rebuild its views. A merge
equal to the file writes nothing, so two open devices settle after one
exchange. A merge write that fails keeps the merge in memory, sets
`write_failed` like a gesture's failed write, and is tried again at the next
read. Each merge that changes something logs its counts at `INFO`, never a
text. Writing an archive that already exists merges it first; one that does
not load is renamed aside, never overwritten, and one from a newer version
stops the write like the main file. An unchanged file leaves memory
alone. A gesture that no longer applies to fresh
data raises `GestureRefusedError` and leaves memory exactly as read, nothing
written. On unchanged data, business errors (`LockedError`, `KeyError`,
`ValueError`) propagate as-is; `App` does not swallow them. A save that fails
mid-mutation does not undo the in-memory mutation, a deliberate decision
documented on the class itself (`SPECIFICATION.md` §2.9).

A re-read that fails raises what `App.open` raises, and nothing is written. A
file missing or unreadable gets the same 30 seconds first, one wait held by
`App` for every read: the timer and the return of focus keep quiet, a gesture
raises `DataFileNotReadyError` and the window says so in a toast, and
`App.try_again` starts the wait again. Past it, the
interface shows the startup messages on the main window, with one difference:
memory holds the last successful read, so the way out is
`App.save_device_data`, which writes it, rather than an empty day. The same
`App` stays in place, since every view holds it (`SPECIFICATION.md` §3.6).
The one exception is a folder out of reach, whose way out is another folder:
there the window is left behind as Quit would leave it, and the chosen folder
opens through a new `App`, as at startup.

After every successful write, `App` keeps a private copy of what it wrote
(`storage.keep_private_copy`, in `$XDG_STATE_HOME/rature/`, never synced). At
startup, `App.open` merges it with the data file it loaded, when the copy
belongs to the same folder and is at most 30 days older than the file's day:
a change the sync tool overwrote while Rature was closed comes back.
`App.start_empty` merges it the same way into the day it writes, so a lost
data file never costs what this device wrote last. Joining a folder removes
the copy.

When the window regains focus, and every 5 seconds, focused or not, the
window calls `App.poll`: it reads the file again, merges it, and detects a
due rollover, in memory, with 30 seconds of patience for a file the sync
tool is still writing (ADR 0010, "Automatic re-read"). An unchanged file
with no rollover rebuilds nothing.
While a row's menu or rename is open, the catch-up waits for it to close, so
that no row is destroyed under the user's hands (ADR 0007, "Withdrawal"). The
timer skips its tick instead, as during a drag or behind a read-failure
message, and the next tick reads.

The data folder is the default one or a folder the user chose
(`SPECIFICATION.md` §2.9, §3.17, ADR 0009), kept in the `data-folder`
GSettings key and opened with `chosen=True`: a chosen folder that is gone is
out of reach, never a first launch, and its permissions are never changed.
Each read of the main file also looks for the conflict copies of Syncthing
(`*.sync-conflict-*`) and pCloud (names containing `conflicted`), which
`has_conflict_copies` reports; Rature never reads
or deletes them.

Joining a folder goes through two steps, so that the dialog says what will
happen before anything is written. `App.examine(folder)` writes nothing and
returns a `FolderPreview`: what the folder holds, the name the local
`data.json` will be copied under, and where local archives will stay; a
folder that cannot be joined raises `JoinRefusedError` with its reason,
the current folder included (`os.path.samefile`, since the portal hands out its
own path). `App.join(preview)` reads the previous folder again, like a
gesture, then examines the folder once more at the moment of the preview:
anything different raises `FolderChangedError` with the new preview or the
refusal, nothing written. A folder with a `data.json` is loaded from the
bytes just examined, and the local file is copied aside, never renamed:
the previous folder may be synchronised too (issue #235); a folder without one
receives memory, and the archives if it has no `archive/`. `has_local_data`
tells a first launch before any gesture apart, where the dialog offers an
empty day rather than a copy. With no `App` at all, a chosen folder out of
reach at startup, `examine_folder` and `confirm_folder` play the same two
steps, and the folder then opens through `App.open` or `App.start_empty`.

A graphical application can be written calling only `App`: no
product-behaviour decision is left to make in `ui/`.

### `logging_setup.py`
Every module logs through `logging.getLogger(__name__)`, a child of
`rature`. `configure`, called by the launcher before anything else,
attaches the stderr handler at the level of `RATURE_LOG_LEVEL` (`INFO` by
default). The detailed log of a session (`SPECIFICATION.md` §3.18) is a
second handler on the same logger, at `DEBUG`: `start_session_log` and
`stop_session_log`, which `RatureApplication` calls as the `detailed-log`
GSettings key changes, or `RATURE_DETAILED_LOG` from the launcher for a
problem at startup. It writes one private file per session in
`xdg_state_dir()/logs/`, hands over to a new file at 5 MB and keeps the
ten latest. The logger's own level follows its handlers, so the `debug`
calls of `core/` cost nothing while no detailed log runs.

What goes into that log is written where it happens, in `core/`: every
read and write with its size (`storage`), every gesture by its name and
the identifier it aims at, every merge and rollover (`App`), and the
system cause of every `OSError` (`storage.cause`). Never a task text:
`tests/core/test_core_detailed_log.py` plays every gesture and checks it.

### `ui/`
Holds no business rule. It shows the state `core/` provides and forwards
the user's actions, nothing more. A business condition you are tempted to
write in `ui/` belongs in `core/`.

Each `.ui` has the same name as the Python module that loads it
(`task_row.py` ↔ `data/ui/task_row.ui`), underscore included. Every
`@Gtk.Template` class sets its `__gtype_name__` explicitly, prefixed
`Rature`: GObject type names are a process-global namespace and a clash
only shows at launch.

`reorder.py`, `weekdays.py` and `rature/i18n.py` import no `gi` and are
unit tested directly. The rest of `ui/` is covered structurally
(`tests/static/test_ui_wiring.py`), by tests on real widgets under
`gtk4-broadwayd` (`tests/ui/`, run in the GNOME SDK), and by a human
looking at the running app for everything visual (`CLAUDE.md` §6).

### `android/`
The Android companion ([ADR 0011](adr/0011-android-companion.md)): the Day
and Reserve views on a phone, on the same `core` as the desktop, hence the
same rules and the same merge. It follows the split of `core/` and `ui/`:

- `companion.py`, `day.py`, `reserve.py`, `settings.py`, `language.py` and
  `logging_setup.py` are plain Python with no Flet import, tested at 100 %
  of their branches.
  `Companion` says which screen to show, one at a time: the permission,
  the folder, a blocking message, or the views. It opens the folder the
  user chose through `App.open(chosen=True)`, so it never creates that
  folder and never starts an empty day in it, runs every gesture, and
  keeps what the view must show afterwards: the write-failure banner, a
  brief message, or the message that takes the place of the views when a
  read fails. It also carries the re-read: `App.poll` every 5 seconds in
  the foreground, `App.catch_up` on the way back, nothing behind another
  application, and with them the day rollover. `DayPresenter` and
  `ReservePresenter` give each view its rows, what each row offers, and
  its gestures, every one of them a call to `App` through
  `Companion.perform`.
- The application's private storage holds what must never reach the
  synced folder: `settings.json`, the path of the chosen folder, and
  `state/`, the private copy of ADR 0010, passed to `App.open` as its
  state folder.
- `logging_setup.py` attaches one stderr handler to the loggers of `core`
  and of the companion, in the desktop's format: a merge leaves its line
  on a phone too (ADR 0010). A built Flet application keeps stderr in a
  `console.log` file of its cache folder.
- `view.py` is the only module that imports Flet. It asks Android for
  "All files access" through `flet-permission-handler`, runs the timer of
  the re-read, follows the application in and out of the foreground, and
  draws the state again when something changed; it decides nothing. A
  navigation bar leads to the Day and to the Reserve. The views keep
  their controls from one redraw to the next, each with its own entry, so
  a change that arrives while typing leaves the entry alone. Its tests
  build each state without a screen; how it looks is checked on a phone.

`core` has one home, `src/rature/core`. `flet build` packages the folder
`android/src` and nothing else, so `stage.py` copies `core` and
`rature/i18n.py` there before a build, and compiles the catalogues of
`po/` next to them: the companion shows the desktop's translations, in
the first language of the phone. It also copies the desktop's icon, as
`assets/icon.svg`, from which `flet build` draws every Android icon and
the launch screen; the colour behind them is set in
`android/pyproject.toml`. Git ignores those
copies, and the tests run `core` from `src/`.
`android/tests/test_layout.py` checks that Flet stays in the view, that
the companion imports nothing of the desktop beyond what `stage.py`
copies, and that each of its visible texts is in every catalogue.

`.github/workflows/android.yml` runs the companion's checks, then
`stage.py` and `flet build apk`, and attaches the APK to the run as an
artifact. It starts only when a file it depends on changes, or by hand; a
test ties its list of paths to what `stage.py` copies. That APK is signed
with the debug key: it is for testing on a phone, not for distribution.

A last job installs that APK on an emulator and runs `smoke.py`: a black
box, through `adb`, with no root and no test code in the APK (a last
step of the job, apart from the script, uses root to print the log of the
application). The script
writes a data file with `core` as the desktop does, in the format before
the current one, pushes it to the shared storage, grants "All files
access", starts the application, types the folder as a user would, and
waits for the task on screen, which it reads with `uiautomator`. It then
checks the backup before migration, adds a task, and reads the data file
back. It proves what no test on a computer can: that the packaged Python
starts on Android, and that `core` reads, backs up and writes a real file
on the shared storage, which makes no hard link (ADR 0011, addendum). How
the application looks is still checked on a phone.

---

## Data flow

```text
user -> ui -> app (core) -> session and storage (core) -> disk
                 |
                 v
             ui redraws
```

The interface never changes state directly. It calls an `app` method, then
asks `app` for the state to display again (`app.session`).

---

## Data model

One versioned file, in `$XDG_DATA_HOME/rature/` or in the folder the user
chose (`SPECIFICATION.md` §3.17).

```json
{
  "version": 6,
  "date": "2026-08-24",
  "counter": 12,
  "locked": false,
  "order_modified": "2026-08-24T08:10:00.250000+00:00",
  "locked_modified": "1970-01-01T00:00:00+00:00",
  "tasks": [
    {"id": "uuid", "num": 1, "text": "...", "done": true,
     "done_at": "2026-08-24T14:32:07+02:00",
     "origin": "day|reserve|recurring",
     "source_id": null, "source_created": null, "template_id": null,
     "priority": false, "modified": "2026-08-24T12:32:07.125000+00:00"}
  ],
  "reserve": [
    {"id": "uuid", "text": "...", "created": "2026-08-20", "priority": false,
     "scheduled": "2026-09-03",
     "modified": "2026-08-20T17:02:11.500000+00:00"}
  ],
  "reserve_order_modified": "1970-01-01T00:00:00+00:00",
  "tomorrow": [
    {"id": "uuid", "text": "...", "origin": "day|reserve",
     "source_id": null, "source_created": null, "priority": false,
     "modified": "2026-08-24T15:00:42.000750+00:00"}
  ],
  "tomorrow_order_modified": "1970-01-01T00:00:00+00:00",
  "recurring": [
    {"id": "uuid", "text": "...", "weekdays": [0,1,2,3,4],
     "every_other_week_from": null, "month_day": null,
     "skipped": ["2026-08-25"], "paused": false,
     "modified": "1970-01-01T00:00:00+00:00"}
  ],
  "removed": [
    {"id": "uuid", "list": "day|reserve|tomorrow|recurring",
     "at": "2026-08-24T09:15:00+00:00"}
  ],
  "deletions": [
    {"id": "uuid", "num": 4, "text": "...", "origin": "day", "index": 1,
     "source_id": null, "source_created": null, "template_id": null,
     "done": false, "done_at": null, "priority": false,
     "deleted_at": "2026-08-24T14:32:07+02:00"}
  ]
}
```

Task fields:

| Field | Role |
|---|---|
| `id` | uuid, present from version 1. Needed by undo-delete and the link back to the reserve |
| `num` | display label, immutable, independent of order |
| `done_at` | local ISO timestamp of the strike, `null` otherwise. A strike records what was done; when matters too |
| `origin` | `day`, `reserve` or `recurring` |
| `source_id` | uuid of the originating reserve item, `null` otherwise. It, not the text, drives the return to the reserve. Non-null if and only if `origin` is `reserve`: `core/models.py` rejects a task that breaks this either way, and a file holding only one of the two `source_` fields. In memory both form a single `ReserveSource` field; the two flat keys are only the file format |
| `source_created` | `created` date of the originating reserve item, copied at draw time, `null` otherwise. Read back at rollover to restore the item with its original date. Same constraint as `source_id` |
| `template_id` | uuid of the originating recurring template, `null` otherwise |
| `priority` | a visual marker only, never an order or a number. Reserve items carry it too, and it moves with the task through draws, send-backs and the rollover, see `SPECIFICATION.md` §2.5 and §2.7.8 |
| `modified` | when the task last changed, in UTC to the microsecond. Reserve items, prepared tasks and recurring templates carry it too. The merge across devices keeps the most recent version of an item (`docs/adr/0010-merge-across-devices.md`) |

A `deletions` entry adds two fields to the task fields of the same name
(`id`, `num`, `text`, `origin`, `source_id`, `source_created`,
`template_id`, plus `deleted_at`). It has no `modified`: its `deleted_at`
is the trace of the deletion, and undoing it dates the restored task after
it:

| Field | Role |
|---|---|
| `index` | the task's position in `day.tasks` when it was deleted, to reinsert it in the same place on undo |
| `done`, `done_at`, `priority` | state at deletion time, to restore the task as it was |

A `tomorrow` entry is a task prepared for the next day that starts, see
`SPECIFICATION.md` §2.5. It keeps the task fields of the same name (`id`,
`text`, `origin`, `source_id`, `source_created`, `priority`, same
constraints) and has no `num`, `done`, `done_at` or `template_id`: a number
is given only when the task enters a day, nothing is struck in Tomorrow,
and a recurring task never goes there, so `origin` is never `recurring`.
The list lives in the main file only, never in an archive.

A template is weekly or monthly, never both (`SPECIFICATION.md` §2.5,
ADR 0012). Weekly: `weekdays` is never empty, see `SPECIFICATION.md`
§2.7.2; Monday is 0, "every day" is `[0,1,2,3,4,5,6]`. Monthly:
`month_day` is its day of the month, 1 to 31, the last day in a shorter
month, and `weekdays` is empty. `skipped` holds the dates the template is
not injected on, sorted and unique; the rollover drops those before the
day that opens. `paused` stops the template until it is resumed, without
touching its days or its parity.

`scheduled`, on a reserve item, is the date the item enters the day by
itself, or `null`: not a deadline, nothing sorts by it, and the item
comes back without it (`SPECIFICATION.md` §2.5).

`every_other_week_from` is `null` for a template that applies every week.
Otherwise it is the Monday of one active week, and the template applies
when the number of weeks between that Monday and the Monday of the date is
even. Counting from a fixed Monday, never by ISO week number, keeps the
alternation across 53-week years, see `SPECIFICATION.md` §2.7.7. Only
`core/recurrence.py` knows that rule; `App` computes the Monday from the
reference date, the interface only sends a `Cadence`.

`removed` holds the traces of the items that left a list, each naming
its list, so that a merge never brings a removed item back. The day's
keys sit at the top level of the main file, so the day's own traces and
those of the reserve, Tomorrow and the templates share this one list; an
archive holds the day's traces only. `order_modified`,
`reserve_order_modified` and `tomorrow_order_modified` record the last
real reorder of each list, `locked_modified` the last real freeze or
unfreeze. The traces and the deletion journal are written by time,
whatever their order in memory. All the rules are in
`docs/adr/0010-merge-across-devices.md`.

`done_at` and `deleted_at` always carry their UTC offset, see
`SPECIFICATION.md` §2.7.6. `modified`, `at` and the list times are
always written in UTC. The `created` field of reserve items and the
`source_created` field of tasks stay plain dates, no time.

`deletions` is the deletion journal of `SPECIFICATION.md` §2.2. It keeps
the full entry, text included, so undo-delete can restore the task exactly.
It follows the current day and then leaves in its archive file. It is never
shown; the Statistics window reads only a count from it.

Archived days go to `<data>/archive/AAAA-MM-JJ.json`. The file name is the
archived day's own `date`, never the system date at archiving time, see
`SPECIFICATION.md` §2.7.5. Each archive file carries a `version` field like
the main file.

Archiving overwrites a file of the same date on purpose. The caller
archives first and saves second; a crash between the two replays the
rollover on the next launch and rewrites the same archive with the same
content. That idempotence backs the "no data is lost" guarantee of
`SPECIFICATION.md` §2.5. Since the rollover refuses to run until the
reference date has advanced, two distinct days can never share an archive
date.

---

## Day rollover rules

Specified in `SPECIFICATION.md` §2.5, including the reference date and the
04:00 boundary. Single source, not copied here. In code they live in
`core/session.py` and `core/recurrence.py`, and none of them reaches
`ui/`.

---

## Task lifecycle

Every transition. An arrow with no destination would flag a case the
specification has not settled.

```mermaid
stateDiagram-v2
    [*] --> Active : typed in (origin day)
    [*] --> Active : drawn from the reserve (origin reserve, a move)
    [*] --> Active : recurring template injected (origin recurring)
    [*] --> Active : scheduled reserve item, on its date (origin reserve)

    Active --> StruckThrough : strike, done_at stamped
    StruckThrough --> Active : unstrike, done_at back to null

    Active --> Deleted : delete
    StruckThrough --> Deleted : delete
    Deleted --> [*] : no trace, no return to the reserve

    Active --> ToReserve : rollover, origin day or reserve
    Active --> Dropped : rollover, origin recurring
    StruckThrough --> Archived : rollover

    ToReserve --> [*] : available for a later draw
    Dropped --> [*] : re-injected by its template on the day
    Archived --> [*] : kept in archive/AAAA-MM-JJ.json

    note right of Deleted
        Removed from every view.
        The full entry leaves in the
        deletions journal, never shown.
        Undo restores the task, then
        removes the entry.
    end note

    note right of ToReserve
        Back by source_id if the task
        came from the reserve, otherwise
        by normalised-text comparison.
    end note
```

An unstruck task is archived with the day at the same time as it goes to
the reserve or is dropped. The archive is a snapshot of the day, not an
exclusive destination.

---

## Deliberately absent

Simplicity decisions, not to be revisited without a strong reason.

- No due dates, tags or priority levels: priority is a single marker that
  never changes the order or the numbers, and the date of a scheduled
  reserve item only says when the item enters the day, see
  `SPECIFICATION.md` §2.5
- No sub-tasks
- No database; one JSON file is enough at this scale. See
  [`docs/adr/0003-single-json-file.md`](adr/0003-single-json-file.md)
- No network sync of its own: a tool that copies whole files, such as
  Syncthing, shares the data folder, and Rature only reads before it
  writes. See [`docs/adr/0009-sync-through-a-chosen-folder.md`](adr/0009-sync-through-a-chosen-folder.md)
- No full mobile application and no external capture file: the Android
  companion ([ADR 0011](adr/0011-android-companion.md)) stops at the Day
  and Reserve views. See `docs/internal/ROADMAP.md`, "Repoussé
  volontairement"
- No runtime dependency of the desktop beyond the GNOME runtime and the
  Python standard library. See `CLAUDE.md` §4 rule 6. The companion alone
  depends on Flet, see ADR 0011, "New dependencies"
