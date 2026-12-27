# ADR 0009: synchronisation through a chosen folder

- **Date**: 2026-10-31
- **Status**: accepted, partly superseded by
  [ADR 0010](0010-merge-across-devices.md) on 2026-12-03: the "no merge
  engine" decision and the postponed deterministic day rollover

## Context

Milestone 10 of the roadmap (`docs/internal/ROADMAP.md`, internal, in
French) makes the same data usable from several devices: two desktop
machines first, the phone of milestone 11 as the reference case.
Decisions already taken on 30 October 2026 (same document, milestone
10):

- no merge engine and no exclusive lock: a phone stays open all the time,
  a lock would never be released
- before every write, read the file again; if it changed, reload and
  replay the gesture on the fresh data
- the phone is the reference case, not a late addition

The scoping session held with VertOurs on 31 October 2026 settled the
rest, recorded in French in the same document. This ADR restates it and
adds the result of the portal spike.

The data stays what ADR 0003 describes: one `data.json`, one file per
archived day in `archive/`, atomic writes. What changes is where that
folder lives and who else writes into it.

## Decision

### The tool

Rature is designed for any tool that synchronises whole files, and is
tested and documented with **Syncthing** only. Only Syncthing's conflict
files are recognised. Its Android client is checked in milestone 11, not
assumed from memory.

### The folder: chosen through the portal

The user chooses the data folder with `Gtk.FileDialog.select_folder`. The
Flatpak manifest does not change: no `--filesystem` in `finish-args`. The
path returned by the portal is stored in GSettings, outside the data
folder, so that the choice never travels to another machine.

Rature only changes the permissions of its own files (`0o600`) and of its
own `archive/` folder (`0o700`), never those of the chosen folder:
`restrict_data_dir_permissions` keeps applying to the default data
folder, not to a chosen one.

### Conflicts

Files matching `*.sync-conflict-*` next to `data.json` or in `archive/`
raise a banner for as long as one exists, with an "Open Folder" action
(`Gtk.FileLauncher`). No merge, no resolution inside the application, and
Rature never deletes them.

Only names of the exact shape `YYYY-MM-DD.json` are read as archived
days, which `list_archives` already enforces: a conflict copy in
`archive/` is never read as a day.

### Day rollover is never written on its own

The rollover is applied in memory at load time and written with the first
real gesture, which reads the file again first. Otherwise a laptop waking
from sleep rolls the day over before Syncthing has delivered the
morning's file, and the morning's tasks end up in conflict at every wake.

**Known limit**: a gesture in the minute after waking, before Syncthing
has delivered, produces two genuinely different edits. The conflict is
reported, nothing more.

**Known limit**: a delivery that lands between the check before writing
and the `os.replace` is overwritten without any conflict file, since
Syncthing takes Rature's write for the next version of the one it has
just delivered. A window of a few milliseconds, accepted.

### Archives

Synchronised: the synchronised folder is the whole data folder. Nothing
specific to one machine lives there (window state and folder choice in
GSettings, logs on stderr). The temporary files of the atomic write stay
as they are; at startup Rature removes its own ones left behind by a
crash, matching the exact pattern `.<name>.<pid>.tmp` and ignoring
symbolic links. The user documentation gives a `.stignore` pattern for
those files, so that a crash on one machine does not spread its
leftovers to the others.

### Unreadable or missing file

Never an empty day written by default, never a `.bad-*` rename: renaming
a file that is arriving is already writing. A blocking message offers
"Try Again" and an explicit way out: set the file aside if it exists,
then start from an empty day, after confirmation. The confirmation says
that the empty day will also reach the other devices. The user decides to
write. `data.json` is only created when joining a folder, never
implicitly at startup.

A first launch is told apart from a vanished file by the data folder
itself: first launch if the folder does not exist, vanished file if it
exists without `data.json`. Not by a GSettings flag, which does not
follow the data when the folder changes, and would block every test
launch on a fresh throwaway `XDG_DATA_HOME`, which shares the host's
dconf.

A chosen folder whose portal grant has gone (permissions reset, folder
moved or deleted) falls into the same blocking message, with nothing
written.

### Joining a folder

If the chosen folder already holds a `data.json`, that file is taken and
the local file is set aside as a backup, without merging. The dialog says
plainly where the local file goes. If the folder is empty, the local data
is copied into it.

- **Empty** ignores Syncthing's own entries (`.stfolder`, `.stignore`,
  `.stversions`). Otherwise no Syncthing folder would ever be empty
- For an empty folder, the dialog asks to wait until Syncthing has
  finished its first synchronisation before joining it. Joining too early
  would copy the local data over a folder that is about to receive the
  other device's
- If the folder holds other visible files, the dialog says so
- Local archives stay in the previous folder, and the dialog says so

### Two versions of Rature on the same folder

A `FutureVersionError` on reading again forbids any write and asks for an
update. Without this check, an older version would overwrite the newer
format.

### Stale display

`data.json` is read again when the window regains focus, with no file
watching. The fingerprint is the SHA-256 of the content, not the
modification time, which Syncthing copies from the device the change came
from. The fingerprint held in memory is updated after each of Rature's own
writes, so that a focus return with no outside change reloads nothing.
Rows are rebuilt only if the file's fingerprint changed, and
never while a "⋯" menu or a rename is open: the reload waits until it
closes. This is the lesson of ADR 0007's withdrawal, where a rebuild on
focus return destroyed a row under its open menu.

### A replayed gesture that no longer applies

A gesture is replayed on the fresh data once. If the replay is refused
(its target no longer exists, or the business rules refuse it on the
fresh data), the gesture is dropped: nothing is written, the fresh data
is shown, and a toast says the task changed on another device. This is
neither a conflict nor an error: no banner, and one log line without
task text.

The refusal takes its own path. The generic handling of `LockedError`,
`KeyError` and `ValueError` in the window treats them as bugs, logged
with a full trace and never shown (`SPECIFICATION.md` §3.6, "Refus
métier"). A refused replay is expected: `App` raises a dedicated
exception, caught before that generic case.

This is not a rare case. The day rollover gives new identifiers to some
of the items it creates: the recurring tasks of the new day, and the
unstruck day tasks that return to the reserve as new items. The same task
then has a different identifier on each device that rolled the day over.
A gesture made just before the other device's file arrives targets an
identifier that no longer exists. Tasks prepared in Tomorrow keep their
identifier when they enter the day, and reserve items drawn into the day
get their own back when they return.

Gestures name their target by identifier, never by position: a position
replayed on different data would silently hit another task.

### Undo targets a local deletion

Undo only covers deletions (ADR 0005). Today it restores the last entry
of the deletion journal, with no identifier. Replayed on fresh data, it
would undo the last deletion in the file, which may have been made on
the other device.

Undo therefore targets a deletion by identifier. Rature keeps in memory
a stack of the identifiers of the deletions made on this device since
launch. The header button and `Ctrl+Z` undo the most recent one, so that
several deletions in a row can still be undone one after the other.

An undo is a gesture like any other: the file is read again before
writing, the undo is replayed on the fresh data, and it is refused with
the toast of a refused replay if its entry is no longer in the journal
(for instance, the other device has rolled the day over). On each reload
with a changed fingerprint, the identifiers missing from the fresh
journal leave the stack, so that the button and `Ctrl+Z` reflect what can
still be undone.

The stack is not cleared on a reload: clearing it on every change from
elsewhere would disable undo as soon as the phone adds a task.

The journal on disk is never cleared: it carries the counts of §2.6
(ADR 0005).

Undo is no longer offered after a restart: the stack lives in memory
only. Today, the journal allows undoing the day's last deletion even
after a relaunch. Accepted: keeping it would need a "device" field in the
format, hence a migration.

An undo never undoes the day rollover, even when the deletion it restores
was the first gesture of the day, written together with the rollover.

### Strict type validation on load

Field by field. Done first, independently of the rest
(#213): `"done": "yes"` or `"text": 42` no longer pass `Task.from_dict`.

### No synchronised mode

The day rollover written with the first gesture, the blocking message for
an unreadable file and the reload on focus return carry no risk locally.
They apply always: no setting, no second code path, no risk of forgetting
to enable a mode.

Visible cost locally: the previous day only shows in Archives, Statistics
and the export after the first gesture of the day. Accepted.

## The portal spike

Run on 31 October 2026, outside the repository, inside the installed
Rature Flatpak, on a throwaway folder chosen through the portal, before
and after a reboot.

| Check | Result |
|---|---|
| `os.replace`, new file and replacement | OK |
| `fsync` of the file and of the folder | OK |
| `0o600` on Rature's file, `0o700` on its `archive/` folder | OK |
| Atomic write and `fsync` inside `archive/` | OK |
| `stat` and content fingerprint | OK |
| A file written from the host, seen on reading again | OK |
| `Gtk.FileLauncher` on the folder | OK, the file manager opens |
| Access after a reboot, same path, no dialog | OK |
| File notifications for writes from the host | **none**, as expected |

The missing notifications change nothing: the design reads again on
focus return and before every write, and never relies on watching.

Not covered by the spike, to check at implementation:

- `os.link`, used by the backup before migration (§2.7.10), on the
  portal mount. If it fails, an `os.open` with `O_CREAT | O_EXCL` keeps
  the same guarantee: an existing backup is never overwritten
- a real Syncthing delivery into the folder: covered by the end
  criterion of milestone 10, two machines for a week of real use

## Open risk

The spike covers the desktop only. On Android, reaching a folder written
by another application goes through the Storage Access Framework, with no
known atomic replacement, or through access to all files. To validate in
milestone 11, before any commitment on the phone. A half-written file is
already covered: it is unreadable, and falls into the blocking message.

## Alternatives rejected

- **Plan B: Syncthing on the host syncs the application's own data
  folder** (`~/.var/app/io.github.vertours.Rature/data/rature` under
  Flatpak). No portal, no FUSE, no permission. Written before the spike as
  the fallback if the portal failed, not as a degraded solution. Not
  chosen, since the portal spike passed: it loses the join dialog, joining
  becomes a written instruction to follow in Syncthing (empty folder on
  the second machine), and the folder stays hidden in `~/.var`.
- **A `--filesystem` permission** in the manifest. Rejected: it breaks
  the sandbox, for a need the portal meets.
- **A merge engine.** Rejected on 30 October 2026: the replay of the
  gesture on fresh data covers the normal case, and a real conflict is
  shown to the user, never resolved behind their back.
- **A deterministic day rollover** (identifiers derived from the date and
  the source, no run timestamp, stable serialisation). With the deferred
  write it would only protect `archive/<D>.json`, and only when
  `data.json` is already in conflict. Postponed on 31 October 2026, then
  taken up by ADR 0010 on 3 December 2026.

## Consequences

- `docs/internal/SPECIFICATION.md` is updated before any code: §3.6
  (unreadable file: blocking message instead of the automatic set-aside),
  §2.5 (rollover written with the first gesture), the folder choice, the
  join dialog with the additions above, the conflict banner, the refused
  replay and its toast, and undo by identifier instead of "the last
  entry", with the local stack in memory
- A GSettings key holds the chosen folder; without it, the default data
  folder is used, unchanged
- `App` reads `data.json` again before each write and on focus return,
  and replays the gesture if the fingerprint changed
- The implementation is split according to this ADR in
  `docs/internal/ROADMAP.md`

## Addendum (2026-11-01)

Joining a folder without `data.json` now copies `archive/` along with
`data.json`, VertOurs's decision while writing
`docs/internal/SPECIFICATION.md` §3.17, as long as the chosen folder has no
`archive/` of its own. The decision above left local archives in the
previous folder in every case. Since no button leads back to the default
folder (`SPECIFICATION.md` §3.6), archives left behind would become
invisible in Archives and Statistics.

If the chosen folder already has an `archive/`, nothing is copied into it:
during the first synchronisation the tool delivers files in any order, and
the other device's archives may arrive before its `data.json`. Copying
would overwrite them. Local archives then stay in the previous folder, as
they do when the folder already holds `data.json`, and the dialog says so.

## Addendum (2026-11-01): `os.link` on the portal mount

The check the spike left open was run on 1 November 2026, inside the
installed `2.1.1` Flatpak, on a throwaway folder chosen through the portal.
`os.link` works there: a new name is created, an existing name is refused
with `FileExistsError`, and the target survives the removal of its source.
The real `_back_up_before_migration` gives an identical copy in mode
`0o600`, keeps the original backup on a second call and leaves no temporary
file. The host sees the same mode and content.

The `O_CREAT | O_EXCL` fallback is not needed, and the backup code does not
change. That fallback would only have kept half of the guarantee: an
existing backup is never overwritten, but an interrupted copy could leave a
truncated backup, which would then never be replaced.

Superseded on 6 December 2026: a real synced folder refused the link. See
the addendum of that date, below.

## Addendum (2026-11-01): the way out while running

The section "Unreadable or missing file" offers an empty day in every case.
That stays true at startup, when memory holds nothing. While the application
runs, memory holds the last successful read: reserve, recurring tasks,
Tomorrow and the day. An empty day would throw all of that away, so the way
out writes memory instead, after a confirmation saying it will also replace
the data on the other devices. An unreadable file is set aside first, as
before. At worst this loses what the other device changed, which an empty day
loses too.

Quitting discards that copy, so it takes a deliberate click: Escape means Try
Again while running, and still means Quit at startup. For the same reason, a
refused set-aside while running returns to the message instead of quitting.

## Addendum (2026-11-17): pCloud

VertOurs runs the week of real use with pCloud rather than Syncthing.
Rature is therefore tested and documented with both, and recognises
pCloud's conflict copies too: names containing `conflicted`, seen as
`data.json.conflicted` and `data [conflicted].json`. Nothing else in this
decision changes: no merge, and Rature never reads or deletes these copies.

pCloud is used through its Sync feature, which keeps a real local folder.
Its virtual drive `~/pCloudDrive` is not a supported data folder: it is a
network file system whose files are fetched on demand, which the
read-before-write and atomic-write rules were never designed for.

## Addendum (2026-12-03): merge

Filen, the tool VertOurs now uses, keeps no conflict copy: the most recent
file overwrites the other, and a change can be lost without any trace.
Rature now merges the file it reads again with what it holds, item by item,
instead of replacing its memory, and the day rollover becomes
deterministic. See [ADR 0010](0010-merge-across-devices.md). The rest of
this decision stands: the chosen folder, reading again before every write,
the conflict banner, the blocking message, joining a folder, undo by
identifier.

## Addendum (2026-12-06): a synced folder that refuses hard links

`2.4.0` is the first version to change the data format since folders can be
chosen, so its first launch is the first backup before migration made in a
real synced folder. On the day of its release, on such a folder reached
through the document portal, `os.link` raised `PermissionError` (`EPERM`),
and the application stopped at "Rature could not use its data folder."
Nothing was written: the backup comes before any migrated data.

The check of 1 November 2026 ran on a throwaway folder, not on a synced
one. The portal does implement the link (`xdp_fuse_link` in
`document-portal-fuse.c` of xdg-desktop-portal, read on 6 December 2026):
it hands it to the file system underneath, and answers `EPERM` itself in a
few cases. Which of the two refused here is not known, and the code does
not depend on it.

### Decision

Where `os.link` is refused for any reason other than an existing name, the
copy is created exclusively (`open(path, "xb")`) and written through that
one handle. Exclusive creation never replaces a name either, so the rule
that matters holds: an existing backup, the true original, is never
overwritten. The same goes for the two other copies made this way, the
file set aside when joining a folder and the archives copied with it.

The cost is the one the first addendum named. A write that does not end, a
process killed above all, leaves a backup cut short, which the next launch
takes for the original and does not replace. The data file is then still
the intact original, in its old format, since nothing migrated is written
before the backup is whole. But that next launch migrates it, and the
first change rewrites it: from then on no whole copy of the old file is
left. No task is lost, only the safety copy.

What a failed write leaves is removed, as long as the name still leads to
the file Rature created: a file the sync tool delivered under that name in
the meantime is not Rature's to remove.

Not tried yet on the folder that refused the link: the fallback is proven
by tests, and on the shared storage of an Android emulator, which refuses
hard links too. Exclusive creation goes through the portal the way the
temporary file does, and that one was created.

Where the link works, nothing changes: the fallback is not called.

Rejected: taking the name with an empty file, then renaming the temporary
file over it. Between the two calls, a file the sync tool delivers under
that name would be replaced. Rejected too: an error code or a platform
singled out for the fallback, since the code depends on the kernel and on
the file system.

## Addendum (2026-12-27): joining from a lost folder

"Choose a Folder…" in the message of an unreachable data folder joined the
new folder with nothing from this device: `App.join` reads the previous
folder again first, which is what has just failed. The day, the reserve and
the templates were dropped, and the private copy with them (code review of
December 2026, UI2).

### Decision

- Joining from that message never reads the previous folder. While running,
  memory goes to the chosen folder. At startup, the private copy does (ADR
  0010), if it belongs to the lost folder and is 30 days old at most.
  Without one, the join stays as it was, down to the confirmed empty day.
- A folder with no `data.json` receives this device's data. A folder that
  has one is taken as is, by the rule above, and this device's data is kept
  beside it as `data.json.<stamp>.bak`, since the previous folder can no
  longer hold the copy. The dialog names it first. In a synced folder, that
  file reaches the other devices, which ignore it.
- Days rolled over in memory and not archived yet are archived in the chosen
  folder, merged with an archive of the same day. The other archives stay in
  the lost folder, and the dialog always says so: whether there are any can
  no longer be known.
- A `data.json` the sync tool delivers while the join writes is never
  replaced: the file is created exclusively, and the dialog opens again on
  what the folder holds now.
- Copied into a folder with no `data.json`, this device's data gets a new
  private copy at once. After an ordinary join the previous folder still
  holds the data. Here nothing would, if the folder's first sync wrote over
  the copy before the first gesture.
- Memory changes only once everything is written: a failure leads back to
  the message, with nothing lost, to choose another folder.

Rejected: merging this device's data with the `data.json` of the chosen
folder. It may be a stranger to this one, and "joining does not merge" (ADR
0010) would then depend on where the user came from.
