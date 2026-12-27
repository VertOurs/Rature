# ADR 0010: merge the data across devices, like KeePass

- **Date**: 2026-12-03
- **Status**: accepted, supersedes part of
  [ADR 0009](0009-sync-through-a-chosen-folder.md): the "no merge
  engine" decision and the postponed deterministic day rollover; the
  rest of ADR 0009 stands

## Context

ADR 0009 shares one data folder between devices through a tool that copies
whole files, and relies on that tool's conflict copies when two devices
write without seeing each other. Rature itself never merges: when the file
changed, the fresh data replaces what is in memory and the gesture is
replayed on it.

Filen, the tool VertOurs now uses, never creates a conflict copy: the most
recent file overwrites the other. Changes are then lost without any trace,
and Rature, which replaces its memory with the file it reads again, loses
them too. On 1 December 2026 VertOurs decided to keep Filen and to do what
KeePass does with its database: merge. The scoping, decision by decision,
is recorded in French in `docs/internal/CADRAGE-FUSION.md`, validated on
3 December 2026. This ADR restates it.

## Principle

Each device keeps its own changes. When the file changed elsewhere, Rature
merges it with what it holds, item by item: the most recent change wins,
and nothing disappears without a removal trace.

Three rules settle any case this ADR does not foresee, in this order:

1. **Never a silent loss**: a duplicate is better than a lost change
2. **The same result on both devices**: the merge depends on the data
   only, never on the device or on the moment it runs
3. **The simplest** design that keeps 1 and 2

## Decision

### The unit is the whole item

An item is a day task, a task prepared in Tomorrow, a reserve item or a
recurring template. The version modified most recently wins whole, like a
KeePass entry. Fields are never merged one by one.

**Known limit**: the same task changed on both devices (renamed here,
struck there) keeps only the most recent change.

### A modification time per item

Every item carries `modified`, the time of its last change: UTC, to the
microsecond, serialised in ISO 8601 with its offset. Every gesture that
changes an item sets it: each `Session` method that creates or changes an
item takes `now` and sets `modified = now`. Reordering a list sets the
list's own time (`order_modified`), never the items'. Freezing or
unfreezing sets the day's `locked_modified`. Both list times change only
when the order or the lock really changes: a drag dropped back where it
started must not win over a real reorder made on the other device.

**Known limit**: everything rests on the devices' clocks, usually set
automatically. Rature writes a line in its technical log when it meets a
time more than 5 minutes in its future, and does not merge one more than a
day ahead ("Data from the future", below).

### Removals leave a trace

When an item leaves a list (deleted, drawn, sent back, moved to Tomorrow
or to the day, removed by the rollover), Rature keeps a trace: the item's
identifier, its list, and the time. A trace belongs to one list, because
the same identifier legitimately moves between lists and comes back: a day
task moves to Tomorrow and back with the same identifier (`move_to_tomorrow`,
`_enter_day`), and a reserve item returns under its `source_id`.

- each trace is `{id, list, at}`, with `list` among `day`, `reserve`,
  `tomorrow`, `recurring`
- in memory, the day's traces live in the day (`Day.removed`), the others
  at file level (`Session.removed`). On disk, the day's keys sit at the
  top level of the main file, next to the reserve and the other lists:
  the main file therefore holds a single `removed` list, where each trace
  names its list. An archive holds the day's traces only
- a task deleted from the day leaves no trace in `Day.removed`: its entry
  in the deletion journal, dated `deleted_at`, is its trace. A deletion
  entry carries no `modified`: undoing it dates the restored task after
  the deletion, whatever the clock says
- an item that comes back to a list where it has a trace takes a
  `modified` strictly later than that trace (the trace plus one
  microsecond if needed); otherwise its own trace would remove it. The
  trace has no use left and goes. This return rule also holds for the
  reserve item the day rollover gives back under its `source_id`: it
  takes the returning task's `modified`, and at least its draw trace plus
  one microsecond. In the day, the deletion journal is a trace too: a task
  that comes back into the day (from Tomorrow, by the rollover or by an
  undo) is dated after its entries, and they leave the journal, as the
  merge drops the entry of a task present and changed since. *To be
  validated by VertOurs* (step E4)
- file-level traces are kept 30 days, measured from the date of the day
  being written, never from the clock (rule 2). They are purged at every
  write, not only at a merge: otherwise a single device, which never
  merges, would keep them for ever

The deletion journal (ADR 0005) does not change: it still feeds the
statistics and undo.

**Known limit**: an item changed on one device while it is moved on the
other can end up in both places (rule 1). A gesture or a rollover that
then moves one of them into the list that holds the other keeps a single
version there, by the rule below: the same item, never two with one
identifier.

### Merging one item

- Same identifier on both sides: the greater `modified` wins. On a perfect
  tie, the smaller canonical JSON (sorted keys, no spaces) wins. The
  function is symmetric.
- For a day task, the tie leaves the number out of the canonical JSON,
  then keeps the higher number. Renumbering does not change `modified`
  (see "The day"): compared with its number, the renumbered task would
  get its old number back at the next merge with the version before it,
  then a third one, and the merge would not be idempotent. A number given
  by a merge is always the higher, so it stays.
- An item is removed if a trace of its list has `at >= modified`. A trace
  whose item has `modified > at` is dropped: the item was changed after
  it left.
- Traces with the same identifier and list keep the greatest `at`.

### The order of the lists

Each list remembers when it was last reordered: `Day.order_modified`,
and at file level `reserve_order_modified` and `tomorrow_order_modified`.

- The base order is that of the version reordered last; on a tie, the
  version whose sequence of identifiers has the smaller canonical JSON.
  The sequences compared hold the items the merge keeps, not those a
  trace removes: otherwise a version could win on an item it is about to
  lose, then lose to the merge's own result, and the next merge would turn
  the order back.
- The result is the kept items in the base order, then the items the base
  does not know, in the order of the other version.
- Recurring templates are never reordered: with no reorder time, they
  always follow the tie rule.

**Known limit**: the same list reordered on both devices keeps the most
recent reorder.

### The day

- `counter`: the greater of the two, and never below the highest number
  plus one.
- Task numbers: two tasks added at the same time on both devices can get
  the same number. The task with the smaller `(modified, id)` keeps it;
  the others, in that order, take `counter`, which is then incremented. A
  number is still never reused (`SPECIFICATION.md` §2.4), and renumbering
  does not change `modified`.
- `locked`: the one with the greater `locked_modified`; on a tie, not
  frozen, unless both versions are (two identical copies stay frozen).
  Taken word for word, the scoping sheet's first wording would unfreeze a
  frozen day merged with its own copy.
- Deletion journal: the union by `(id, deleted_at)`, minus the entries
  whose task is present with `modified > deleted_at` (the deletion was
  undone elsewhere), sorted by `(deleted_at, id)`. A task deleted on both
  devices at different times keeps one entry per device: the statistics
  count it twice, and undoing it restores the latest entry and removes
  them all.
- A task restored by an undo whose number another task now holds (two
  tasks added at the same time on both devices, one of them deleted)
  takes the counter, as the merge would give it.

**Known limit**: a task can change its number, once, right after a merge.

### A deterministic day rollover

The items the rollover creates get identifiers derived from the date and
their source, so that two devices rolling the same day over produce the
same items, and the more up-to-date previous day wins.

The rollover reads no clock: its result depends on the data and on the
date it rolls to, nothing else.

- Identifiers: `uuid5` with a fixed namespace, written once in the code
  and never changed, over `"<date>:recurring:<template id>"` for the day's
  recurring tasks, with the date of the day that opens, and
  `"<date>:reserve:<task id>"` for a day task that becomes a new reserve
  item, with the date of the day that ends. Two devices that roll over
  through different intermediate dates therefore get the same
  identifiers. Reserve-origin tasks already return under their
  `source_id`, and prepared tasks enter the day under their own
  identifier.
- `modified`: that of the source (the template, the returning task, the
  prepared task entering the day), with the return rule above.
- Times with no source: the new day's `order_modified` and
  `locked_modified` are 1 January 1970, UTC, as after the migration. A
  duplicate that hands its priority to an existing reserve item
  (`SPECIFICATION.md` §2.7.8) gives it the greater of the two `modified`.
- Derived traces, in the reserve's scope: one per struck task (`at` = the
  task's `modified`), per entry of the deletion journal (`at` =
  `deleted_at`) and per trace of `Day.removed` (same `at`) of the ending
  day. Each is set on the identifier the rollover would have created for
  that task: its `source_id` for a task drawn from the reserve, the
  derived identifier for a task born in the day. A task struck, deleted
  or moved on the previous day therefore removes, on the other device,
  the reserve item it would have become there. Recurring tasks become
  nothing and leave no derived trace.
- No derived trace when its identifier is already in the reserve with a
  `modified` at least equal to the trace's `at`: that item is back, given
  back by hand or changed on the other device. The rule reads the data
  only, never why the task left the day. A task born in the day and sent
  back by hand thus leaves its trace on the derived identifier, never on
  the item the send-back created: it prevents a duplicate and removes
  nothing.
- A derived trace more recent than an item
  still in the reserve removes that item at once, as the merge would;
  otherwise merging a version with itself would change it. Only a merge
  leaves such an item.
- A trace of `Day.removed` does not say
  where its task came from. The rollover takes the source of the task
  from Tomorrow when the task is there, and otherwise treats it as born
  in the day. A task drawn from the reserve and sent back by hand thus
  traces an identifier nobody creates, without effect: its item is back
  in the reserve anyway.
- An item that comes back to the reserve under an identifier already
  there (after a merge, the other device changed it since the draw, or
  drew it too) is one item: the merge's rule keeps one version, in place.
- What the rollover takes out of Tomorrow leaves a trace with `at` = the
  item's `modified`. The traces of Tomorrow set during the ending day or
  after also become traces of the new day, same identifier, same `at`: a
  prepared task deleted or sent back on one device does not come back
  through the other device's rollover, since a prepared task keeps its
  identifier when it enters the day. Which
  local day a UTC time falls in depends on a time zone the data does not
  hold, so the rollover hands on every trace of Tomorrow dated at most two
  days before the ending day, in UTC. The margin covers every time zone,
  and the day after next of a device that skipped a day, and hands a
  trace on three times at most; handing on every trace for its 30 days
  would add a derived reserve trace a day for each.
- The rollover can run to a given date (the other version's), not only to
  the clock's.

The duplicate check of `SPECIFICATION.md` §2.7.8 still compares against
each device's own reserve. **Known limits**: a duplicate in the reserve
remains possible, rarely. A task drawn from
the reserve, moved to Tomorrow and deleted there leaves no trace on its
reserve item, and the other device's rollover can give that item back
(rule 1). A new reserve item is still created on the date of the day that
opens (`SPECIFICATION.md` §2.5): two devices that rolled over through
different intermediate dates give it the same identifier but different
`created` dates, which the merge's tie-break settles the same way on both.

### Two versions at different dates

The older version is rolled over first, up to the other's date, then the
two are merged. The day that ends becomes an archive to write. Writing an
archive that already exists merges with it, with the rules above, instead
of overwriting it. An archive written in an older format gets the same
backup as before a migration (`SPECIFICATION.md` §2.7.10). An archive
that does not load, unreadable or holding another date than its name,
is renamed aside to `YYYY-MM-DD.json.unreadable.bak` (then `-2`, `-3`)
and the day is written in its place: never overwritten, never a reason
to stop the write. Rejected:
refusing the write, which would block every gesture on one damaged
archive. An archive from a newer version stops the write instead, like
the main file: an older version never writes over a newer format.

**Known limits**: two devices that each archive the same day before the
other's archive has reached them keep only one version: the sync tool
keeps one, and archives have no private copy. What only the other device
struck or added that day is then missing from the history; the data file
itself loses nothing. The window runs from each device's rollover to the
delivery of the archives, not only "at the same moment". Accepted by
VertOurs for `2.4.0` on 4 December 2026; a way to close it is noted in
`docs/internal/ROADMAP.md` and tracked in issue #242. An open Archives or Statistics
window is not refreshed when a merge rewrites an archive: the change shows
the next time it opens.

### A private copy on each device

After each successful write, Rature keeps a copy of what it wrote outside
the synchronised folder, in the application's state folder:
`$XDG_STATE_HOME/rature/`, or `~/.local/state/rature/` without it. That
folder belongs to the device, under Flatpak too; its behaviour inside the
sandbox is checked against the official Flatpak documentation when the
copy is implemented, not from memory.

- Content: the path of the data folder, the time of the write, and the
  data written. Atomic write, mode `0o600`. On reading, the data goes
  through the same migrations as `data.json`.
- At startup, Rature merges this copy with `data.json`: a change
  overwritten by the sync tool while Rature was closed comes back.
- The copy is ignored, with one log line, if it belongs to another data
  folder or is more than 30 days old (the life of a trace).
- Joining a folder starts the copy afresh.

Checked in the Flatpak documentation (`docs/conventions.rst` of
`flatpak/flatpak-docs`, December 2026): since Flatpak 1.13 the sandbox
always sets `XDG_STATE_HOME` to `~/.var/app/<app-id>/.local/state`. The
copy lives in `private-copy.json` there.

Settled at step E5:

- "More than 30 days old" counts from the date of the file's day, not
  from the clock: the same measure as the purge of the traces (rule 2),
  and exactly what keeps a removal made elsewhere after the copy from
  being undone. Rejected: the clock, which would also drop a recent copy
  against a file left untouched for a month.
- The copy merges only with a data file that loads. On a first launch, or
  a missing or unreadable file, "Start Empty" and "Save This Device's
  Data" keep their meaning; the copy waits for the next startup on a
  file. Rejected: restoring from the copy on its own, a new recovery path
  the scoping sheet does not ask for. *Amended on 11 December 2026, see
  below: the copy never reached that next startup.*
- A copy that does not load, or from a newer version, is ignored with a
  warning. A copy that cannot be written is logged and nothing more: the
  data file is written, only the next startup's safety net is missing.

Amended on 11 December 2026, after the code review of that day (finding
SY2): "the copy waits for the next startup on a file" did not hold. "Start
Empty" wrote the empty day, and that write, like every successful write,
replaced the copy with what it had just written: the changes this device
had not synced were gone before any file could load. VertOurs decided the
same day:

- "Start Empty" merges the copy into the day it writes, with the rules of
  a copy merged at startup (same folder, at most 30 days before that
  day's date). The new file is the next file the copy was waiting for.
  What this device wrote last comes back at once, a day that ended since
  goes to the archives, and the file another device still holds merges
  with the result when it arrives. A deletion made elsewhere after the
  copy comes back with that file's trace; until then the item may show
  again (rule 1).
- "Start Empty" therefore starts from an empty day only when there is no
  copy to merge: another folder's, too old, unreadable or absent. Its
  confirmation says that what this device last saved is brought back.
  The button keeps its name.
- "Save This Device's Data" needed no change: it writes memory, which
  already holds what the copy holds. A test now says so.
- Still rejected: opening from the copy without the user's confirmation.
  A missing or unreadable file stays a blocking message, and nothing is
  written before "Start Empty" is confirmed.

### When the merge writes

On each read of the file, if its fingerprint changed, Rature merges it
with what it holds. If the result differs from the file, it is written at
once, without waiting for a gesture, startup included, pending archives
first as today. If it is identical, nothing is written: two devices left
open never bounce writes between them. "Differs" compares the data
(`Store.to_dict`), not the bytes. The traces and the deletion journal are
written in a fixed order, by time, whatever their order in memory: two
versions holding the same ones are the same data.

A gesture keeps its shape: read again (hence merge), apply, write. The
refused replay and its toast stay (ADR 0009): the target may have been
deleted elsewhere.

Consequence: the day rollover can be written with the first merge that
has something to write, before any gesture. This is safe because the
rollover is deterministic.

A merge write that fails outside a gesture (startup, focus return,
automatic re-read) is handled like a gesture's failed write today
(`SPECIFICATION.md` §3.6): the merged data stays in memory, the failure
banner shows, and the next read tries again. At startup too: the
application does not quit.

Settled at step E5:

- "The next read tries again" holds on an unchanged file too: a merge
  that could not be written is written at the next read whatever the
  file. A gesture's own failed write is retried by the next gesture's
  write, as before, and not also by the read before it. A merge equal to
  the file is never written, even after a failure.
- A merge equal to the file, with no archive left to write, ends the
  failed state in `App`: nothing lives only in memory any more. The
  banner still lifts only with a gesture's write that reached disk
  (`SPECIFICATION.md` §3.6).
- A rollover due at the moment of a merge is applied after the merge is
  written: the merge writes what it merged, the day that a merge ends
  included, and a rollover of the clock waits for the next write, as
  before.
- The fresh data is checked for a time more than 5 minutes ahead of this
  device's clock, a warning in the log.

"Start Empty" and "Save This Device's Data" (`SPECIFICATION.md` §3.6,
§3.8) no longer promise to replace the data of the other devices: their
texts say that the other devices' changes come back at their next sync
(rule 1).

### Automatic re-read

Every 5 seconds while the window is open, focused or not, a timer in
`ui/` asks `App` to read the file again. No merge logic lives in `ui/`.
It never runs while a menu, a rename or a drag-and-drop is open: it waits
for them to close, like the reload on focus return (ADR 0009, ADR 0007).

A file found unreadable or missing by this timer is retried silently for
30 seconds, the time for the sync tool to finish writing, before the
blocking message of ADR 0009. The reads before a gesture and on focus
return do not change. *Amended on 11 December 2026, see "The same 30
seconds for every read" below: they wait too, and so does startup.*

No file watching: notifications do not cross the Flatpak portal (spike of
31 October 2026, ADR 0009).

Settled at step E6:

- The 30 seconds live in `App.poll`, not in the timer: the timer only
  calls it, and the rule is tested in `core/` with an injected clock
  (`CLAUDE.md` §6). They count from the first read that failed, by this
  device's clock. Any read that succeeds starts them again: the timer's,
  a gesture's, the one on focus return or Try Again.
- A menu, a rename or a drag in progress skips the tick, and the next
  tick, at most 5 seconds after it ends, reads the file with those 30
  seconds; a catch-up when a menu closes would have none. Focus return
  still waits only for a menu or a rename, and catches up when it closes,
  as before.
- No tick reads while a message of §3.6 about a failed read is open: as
  before the automatic re-read, nothing reads behind it, and the message
  reads again on its own terms (Try Again).
- A folder that refuses access to the timer shows no banner, as on focus
  return: no gesture was lost. The window logs it once, until a read
  succeeds again. The lines of `core/` about an unreadable or missing
  file, or a folder whose listing fails, still come at each read, every
  5 seconds while it lasts (noted in `docs/internal/ROADMAP.md`).
- A window closed while Rature keeps running, when another folder is
  chosen (`SPECIFICATION.md` §3.17), ends both its timers at their next
  tick. GTK lets go of a closed window, but their callbacks still hold
  it, so its "destroy" handler never runs: without this, it would go on
  reading the folder it showed.
- The timer of the day rollover, every minute, stays as it was. The re-read
  rolls over too, so it is mostly redundant: it still rolls over when a
  read fails or during a drag. Removing it is left for later (noted in
  `docs/internal/ROADMAP.md`).

#### The same 30 seconds for every read

Amended on 11 December 2026, after the code review of that day (finding
SY4). Only the timer waited. At startup, before a gesture, on focus return
and on Try Again, a file missing for an instant brought the blocking
message at once, and at startup that message offers "Start Empty". VertOurs
decided the same day: the same patience, with the same constant, for every
read, and the message only once it is over.

- While running, the 30 seconds are one wait, held by `App`. It starts at
  the first read that fails, whoever made it, and ends with a read that
  succeeds. The timer and the return of focus keep quiet meanwhile: both
  go through `App.poll`. This replaces the E6 note above that a catch-up
  when a menu closes has no 30 seconds.
- A gesture made during the wait is not written and not replayed: writing
  would replace a file that may be arriving. A toast says that the data
  file is not ready yet, and a text being added stays in its entry. In
  `core/` the gesture raises `DataFileNotReadyError`, and past the 30
  seconds the error it raised before, which brings the message. Rejected:
  queueing the gesture until the file is back, which would apply it to
  rows the user no longer sees as they were.
- Try Again starts the 30 seconds again: the user asks to wait once more.
  The message closes, and comes back if the file still does not load once
  they are over.
- At startup there is no `App` and no window yet. `Opening`, in `core/`,
  holds the same wait around `App.open`, behind the same injected clock.
  The interface calls it again every second from a GLib timeout, never a
  sleep, so the main loop stays free, and shows nothing meanwhile. A
  second launch during the wait starts nothing more. Try Again starts a
  new `Opening`.
- Not waited for, as before: a folder out of reach or that refuses
  access, and a file from a newer version. "Start Empty" and "Save This
  Device's Data" do not wait either: the user has decided.

**Known limit**: at startup, a data file that is really gone shows nothing
for 30 seconds, then the message. No waiting window was asked for.

### Data from the future

Added on 27 December 2026, after the code review of 11 December (finding
SY3). A date in the future was followed with no more than a line in the
log. One device with its clock 40 days ahead closed the day on all the
others, purged their removal traces from that date, and stopped any
rollover until it came. An item changed at such a time won over every
later change. Setting the clock right repaired nothing.

- A file is not merged when its day is later than this device's reference
  date plus one day, or when it holds a change, a trace, a deletion, a
  reorder or a freeze dated more than 24 hours after its clock. One day
  leaves room for time zones and for a day that has rolled over there and
  not here. The dates of ADR 0012 (`scheduled`, `skipped`) are plans, not
  times of a change: they never count.
- The guard lives in `App`, before the merge. The merge itself still reads
  no clock (rule 2).
- `App` raises `DataFromFutureError`, at startup, on every re-read and
  before a gesture. Nothing is written, and the 30 seconds of "Automatic
  re-read" do not apply: a valid file is not one still arriving. The
  message names both dates, since either clock can be the wrong one.
- The user decides. **Try Again**, once the clock is set. **Set aside**,
  with the existing ways out: the file keeps a dated name, and this
  device's data is written in its place, from memory while running, from
  the private copy at startup. **Use anyway**: the file merges, up to
  the dates the message showed and no further. Without this last one, data
  already dragged into the future could only be set aside.
- Once used anyway, data as far ahead of this device's clock merges for the
  rest of the session, since the other device's clock keeps moving. So the
  user answers once per session, and again at the next start until the
  date comes. Rejected: remembering the answer across starts, a setting
  that would outlive its reason.
- A private copy from the future is not merged into a file that is not.
  It is renamed `private-copy.json.<date>-<time>.bak` in the state folder,
  since the next write would replace it.
  If it cannot be renamed, no new copy is written over it.
- A private copy is not too old for being 30 days before the day of a file
  from the future: its age then counts up to this device's date. It may
  hold the only version of a change the sync tool overwrote.
- Memory can come from the future too: this device's clock was ahead, and
  was set right while Rature was running. On the next read, a file that is
  not from the future replaces memory, which is kept aside as a private
  copy. If the file is ahead as well, the message comes, as at startup.
- A device that holds nothing else, neither memory nor private copy, starts
  from an empty day when it sets the file aside. The confirmation says so.
- Only a file the message was about is set aside. One from the future that
  arrives behind the message of a missing file brings its own message.
- A folder whose data comes from the future cannot be joined.

**Known limits.** A device cannot tell that its own clock is ahead when
the file it reads is older: until the clock is set right, it rolls its day
over, and the others refuse its file. While a file from the future is in use, a change made here to an
item dated later than this device's clock still loses to that version on
the next merge.

### Conflict copies

Unchanged. The banner stays for Syncthing and pCloud, whose conflict
copies Rature still never reads, merges or deletes. Filen creates none.

### Technical log

One `INFO` line per merge that changes something: the numbers of items
added, removed, replaced and renumbered. Never any task text. A merge
that only reorders a list or freezes the day logs zeros.

### Format version 5

- `modified` on `Task`, `PreparedTask`, `ReserveItem` and `RecurringItem`,
  not on deletion entries
- on `Day`: `removed`, `order_modified`, `locked_modified`
- at file level: `reserve_order_modified`, `tomorrow_order_modified`, and
  the traces of the reserve, Tomorrow and the templates, which share the
  main file's single `removed` list with the day's own traces (see
  "Removals leave a trace")

The migration from version 4 gives every item and every list time the
date 1 January 1970, UTC, and empty traces. Two devices migrating the same
file get exactly the same result, and any real change wins over it. The
backup before migration (`SPECIFICATION.md` §2.7.10) is unchanged. Both
devices move to the new version the same day: a version 4 already refuses
to write a version 5 file (`FutureVersionError`, ADR 0009).

### Leaving a synchronised folder

Leaving a synchronised folder for another one never touches its
`data.json` again: setting it aside becomes a copy instead of a rename
(issue #235). Joining a folder that already holds data still takes that
data, without merging: merging while joining is out of scope.

## What does not change

- `core/` imports no GTK, opens no network connection, needs no account,
  and gains no dependency
- Joining a folder (`SPECIFICATION.md` §3.17), apart from issue #235
- `FutureVersionError`: an older version never writes a newer format
- Undo by identifier, limited to the deletions made on this device

## Decisions validated after the second review

The steps settled a number of cases the scoping sheet did not foresee,
each recorded above with the option set aside. A second, independent
review replayed them (two devices behind a sync tool that overwrites,
800 random runs, no loss in the data file). VertOurs validated them all
on 4 December 2026, the two that amend the letter of the scoping sheet
included: the tie on a day task ("Merging one item") and the tie on the
freeze ("The day").

## Questions settled after the first review

The independent review of the documents (step E1) found seven questions
this ADR left open. VertOurs settled them on 3 December 2026, in the
addendum A1 to A10 of `docs/internal/CADRAGE-FUSION.md`. Their answers
are in the sections above: the derived traces and the dates of the
rollover ("A deterministic day rollover"), an archive rewritten by a merge
("Two versions at different dates"), a failed merge write and the two
texts of `SPECIFICATION.md` §3.6 ("When the merge writes").

## Alternatives rejected

- **Keeping ADR 0009 as it is.** With Filen, every write made without
  seeing the other device's last one loses that device's changes, with no
  conflict copy to show it.
- **Changing tool for one that keeps conflict copies.** VertOurs keeps
  Filen. A conflict copy also only reports the loss: the user still has to
  merge by hand.
- **A field-by-field merge.** More precise for the same task changed on
  both devices, but every field would need its own time, and a task's
  fields are not independent (`done` and `done_at`, `origin` and its
  source). The whole item, as KeePass does, is the simplest rule that
  loses nothing silently.
- **Merging Syncthing's and pCloud's conflict copies.** Possible later on
  top of this merge; noted in `docs/internal/ROADMAP.md`.
- **File watching.** It does not cross the Flatpak portal.

## Consequences

- `docs/internal/SPECIFICATION.md` §2.5, §2.9, §3.1 and §3.17 follow this
  ADR
- The work is split into steps E1 to E7 in milestone 10 of the roadmap
  (`docs/internal/ROADMAP.md`, internal, in French), on one branch,
  `feat/merge-like-keepass`, with one draft pull request, squashed into
  `main` once everything is validated, after a test on two real
  computers. Issue #235 and the Filen script get their own pull requests,
  each from `main`
- The ADR planned for the Android companion becomes ADR 0011
- No release from an unattended session. The merge ships in `2.4.0`: the
  format changes, but major versions follow the milestones of
  `docs/internal/ROADMAP.md`, as the earlier migrations did, shipped as
  minor releases. `3.0.0` stays the end of milestone 11
- The README names Filen only after a real test on two computers
  (2026-12-06: that test has not taken place; the Filen section leaves
  the README for the syncing guide, which says so)
