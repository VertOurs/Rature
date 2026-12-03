# ADR 0010: merge the data across devices, like KeePass

- **Date**: 2026-12-03
- **Status**: accepted. Supersedes the "no merge engine" decision of
  ADR 0009 and its postponed "deterministic day rollover"; the rest of
  ADR 0009 stands.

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
time more than 5 minutes in its future.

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
  one microsecond
- file-level traces are kept 30 days, measured from the date of the merged
  day, never from the clock (rule 2)

The deletion journal (ADR 0005) does not change: it still feeds the
statistics and undo.

**Known limit**: an item changed on one device while it is moved on the
other can end up in both places (rule 1).

### Merging one item

- Same identifier on both sides: the greater `modified` wins. On a perfect
  tie, the smaller canonical JSON (sorted keys, no spaces) wins. The
  function is symmetric.
- An item is removed if a trace of its list has `at >= modified`. A trace
  whose item has `modified > at` is dropped: the item was changed after
  it left.
- Traces with the same identifier and list keep the greatest `at`.

### The order of the lists

Each list remembers when it was last reordered: `Day.order_modified`,
and at file level `reserve_order_modified` and `tomorrow_order_modified`.

- The base order is that of the version reordered last; on a tie, the
  version whose sequence of identifiers has the smaller canonical JSON.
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
- `locked`: the one with the greater `locked_modified`.
- Deletion journal: the union by `(id, deleted_at)`, minus the entries
  whose task is present with `modified > deleted_at` (the deletion was
  undone elsewhere), sorted by `(deleted_at, id)`.

**Known limit**: a task can change its number, once, right after a merge.

### A deterministic day rollover

The items the rollover creates get identifiers derived from the date and
their source, so that two devices rolling the same day over produce the
same items, and the more up-to-date previous day wins.

- Identifiers: `uuid5` with a fixed namespace, written once in the code
  and never changed, over `"<date>:recurring:<template id>"` for the day's
  recurring tasks and `"<date>:reserve:<task id>"` for a day task that
  becomes a new reserve item. Reserve-origin tasks already return under
  their `source_id`, and prepared tasks enter the day under their own
  identifier.
- `modified`: that of the source (the template, the returning task, the
  prepared task entering the day), with the return rule above.
- Derived traces, in the reserve's scope, for the new date: one per struck
  task (`at` = the task's `modified`), per entry of the deletion journal
  (`at` = `deleted_at`) and per trace of `Day.removed` (same `at`) of the
  ending day, each under the identifier of the reserve item that task
  would have created. A task struck, deleted or moved on the previous day
  therefore removes, on the other device, the reserve item it would have
  become there.
- What the rollover takes out of Tomorrow leaves a trace with `at` = the
  item's `modified`.
- The rollover can run to a given date (the other version's), not only to
  the clock's.

The duplicate check of `SPECIFICATION.md` §2.7.8 still compares against
each device's own reserve. **Known limit**: a duplicate in the reserve
remains possible, rarely.

### Two versions at different dates

The older version is rolled over first, up to the other's date, then the
two are merged. The day that ends becomes an archive to write. Writing an
archive that already exists merges with it, with the rules above, instead
of overwriting it.

**Known limit**: two devices writing the same archive at the same moment,
without seeing each other, keep only one version: the sync tool keeps
one, and archives have no private copy.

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

### When the merge writes

On each read of the file, if its fingerprint changed, Rature merges it
with what it holds. If the result differs from the file, it is written at
once, without waiting for a gesture, startup included, pending archives
first as today. If it is identical, nothing is written: two devices left
open never bounce writes between them. "Differs" compares the data
(`Store.to_dict`), not the bytes.

A gesture keeps its shape: read again (hence merge), apply, write. The
refused replay and its toast stay (ADR 0009): the target may have been
deleted elsewhere.

Consequence: the day rollover can be written with the first merge that
has something to write, before any gesture. This is safe because the
rollover is deterministic.

### Automatic re-read

Every 5 seconds while the window is open, focused or not, a timer in
`ui/` asks `App` to read the file again. No merge logic lives in `ui/`.
It never runs while a menu, a rename or a drag-and-drop is open: it waits
for them to close, like the reload on focus return (ADR 0009, ADR 0007).

A file found unreadable or missing by this timer is retried silently for
30 seconds, the time for the sync tool to finish writing, before the
blocking message of ADR 0009. The reads before a gesture and on focus
return do not change.

No file watching: notifications do not cross the Flatpak portal (spike of
31 October 2026, ADR 0009).

### Conflict copies

Unchanged. The banner stays for Syncthing and pCloud, whose conflict
copies Rature still never reads, merges or deletes. Filen creates none.

### Technical log

One `INFO` line per merge that changes something: the numbers of items
added, removed, replaced and renumbered. Never any task text.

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

## Open questions

Found by the independent review of the documents (step E1), on
3 December 2026. Not settled here: they reach beyond the framing, and
VertOurs decides. Step E3 is blocked on the first one.

- **A reserve item sent back by hand is removed by its own rollover
  trace.** A task drawn from item S is sent back at T: the day records
  the trace (X, T) and S returns dated T. At the rollover, the derived
  trace (reserve, S, T) is at least as recent as S, so the merge removes
  S, silently, even on one device (private copy). Two ways out: no
  derived trace for a task that left the day by a send-back, or the
  returned item dated strictly after the trace it leaves in the day
- **The date in `"<date>:reserve:<task id>"`.** After several days
  without opening, the date that ends and the date that opens differ;
  only the first gives the same identifier on two devices that rolled
  over through different intermediate dates
- **Times the rollover sets without a source**: `order_modified` and
  `locked_modified` of the new day, and the priority a duplicate hands to
  an existing reserve item (`SPECIFICATION.md` §2.7.8). The clock would
  break rule 2. Nor is there a tie-break for `locked` at equal
  `locked_modified`
- **Tomorrow into the day.** A prepared task deleted or sent back from
  Tomorrow on one device can come back into the next day through the
  other device's rollover: no derived trace covers it. No loss, but the
  "more up-to-date previous day wins" promise does not hold there
- **An archive rewritten by a merge** has no backup before migration
  (`SPECIFICATION.md` §2.7.10), and an open Archives or Statistics window
  is not refreshed when an existing date changes (§3.5, §3.14)
- **A merge write that fails outside a gesture** (startup, focus return,
  automatic re-read): `SPECIFICATION.md` §3.6 has no case for it, and at
  startup any `OSError` out of `App.open` quits today
- **"Start Empty" and "Save This Device's Data"** (§3.6, §3.8) promise to
  replace the data of the other devices, which their memory and private
  copy now merge back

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
- The work is split into steps E1 to E7 in `docs/internal/ROADMAP.md`,
  chantier 10, on one branch, `feat/merge-like-keepass`, with one draft
  pull request, squashed into `main` once everything is validated, after a
  test on two real computers. Issue #235 and the Filen script get their
  own pull requests, each from `main`
- The ADR planned for the Android companion becomes ADR 0011
- No release from an unattended session. The merge ships in `2.4.0`: the
  format changes, but major versions follow the milestones of
  `docs/internal/ROADMAP.md`, as the earlier migrations did, shipped as
  minor releases. `3.0.0` stays the end of chantier 11
- The README names Filen only after a real test on two computers
