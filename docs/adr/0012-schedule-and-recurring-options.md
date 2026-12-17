# ADR 0012: data format 6, scheduled reserve items and recurring options

- **Date**: 2026-12-16
- **Status**: accepted. Extends [ADR 0010](0010-merge-across-devices.md):
  its rules apply unchanged to four new fields, and the merge gains one
  rule, for a task made from a scheduled item. Reopens an alternative
  [ADR 0008](0008-prepare-tomorrow.md) had rejected, "dated tasks in the
  reserve, which would move over at the day rollover", on VertOurs's
  decision of 16 December 2026, and extends its Tomorrow view. The
  number 0011 belongs to the Android companion, on its own branch

## Context

Four needs came out of daily use on several computers. VertOurs scoped
them on 16 December 2026, in one message that stands for the scoping
sheet; the decisions below restate it, under its own labels U1 to U4.

- **U1.** Something that only makes sense on a given day (an appointment
  to prepare, a renewal) sits in the reserve until then, and has to be
  remembered on the right morning.
- **U2.** Some recurring tasks come back once a month, not on weekdays.
- **U3.** A recurring task is sometimes not wanted tomorrow, once.
- **U4.** A recurring task stops for a while (holidays) and comes back.
  Today it has to be deleted and created again
  (`docs/internal/ROADMAP.md` had kept this one aside since October).

All four change `data.json`. They share one format bump, 5 to 6, so that
the devices move once.

U1 touches something set very early: the method is "without planning"
(`CLAUDE.md` §1). ADR 0008 set a weekly or monthly calendar aside
because dated tasks mean delays, which a calendar shows by construction,
and rejected dated tasks in the reserve by name, as a calendar let in
through the back door. VertOurs reopened that second point on
16 December 2026, after two months of use with the Tomorrow view. The
decision below keeps what the rejection protected: a date on a reserve
item is not a deadline, no view lists the items by date, and nothing
marks an item as late. The date only says on which morning the item
draws itself.

## Decision

### U1: a reserve item can carry the date it enters the day

A reserve item gains `scheduled`, a plain date or `null`.

- Setting it asks for a date after the reference date. Changing it and
  removing it are gestures like a rename: they set the item's `modified`.
  The reserve keeps its order: a date never sorts anything.
- At the rollover to a date D, every reserve item whose date is D or
  earlier leaves the reserve and enters the day after the recurring
  tasks, in reserve order, as a draw by hand would: the task is of
  reserve origin and keeps the item as its source. Not struck, it goes
  back to the reserve at the next rollover, **without a date**. A date
  that passed while Rature was closed is not lost: the item enters the
  first day that opens after it.
- Nothing marks an item as late. An item whose date has passed is in the
  day, or back in the reserve with no date. One exception lasts until
  the next rollover: an item that reached this device through a merge,
  after its rollover, with a date already reached. Its row shows that
  date like any other, with nothing added.
- The Tomorrow view lists, read-only, the items the next rollover would
  bring in if it happened tomorrow: those dated the day after the
  reference date or earlier.
- Drawing the item by hand, or moving it to Tomorrow, before its date is
  an explicit gesture: the task takes over, and the date goes with the
  item.

The order of the day that opens becomes: recurring tasks, scheduled
reserve items, then the tasks prepared in Tomorrow. The scoping says "at
the end of the day, after the recurring tasks, like a draw by hand" and
does not place them against the prepared tasks. Scheduled items come
first because the Tomorrow view shows them in its read-only block, above
the prepared tasks: the view keeps the order of the day it announces.
*To be validated by VertOurs.*

### U2: a recurring template is weekly or monthly

A template gains `month_day`, an integer from 1 to 31 or `null`.

- A template is one or the other. Weekly: `weekdays` is not empty and
  `month_day` is `null`, with or without `every_other_week_from`, as
  before. Monthly: `month_day` is set, `weekdays` is empty and
  `every_other_week_from` is `null`. `core` refuses anything else. The
  rule "weekdays is never empty" (`SPECIFICATION.md` §2.7.2) now holds
  for a weekly template; its reason stands: no state of a template means
  "every day" by accident.
- A monthly template is due on its day of the month, and on the last day
  of a month shorter than that.
- A day Rature is not opened is skipped, as for any template: only the
  templates due on the date that opens are injected
  (`SPECIFICATION.md` §2.5).

### U3: skip a recurring template for one date

A template gains `skipped`, a list of dates, sorted and without
duplicates.

- The only gesture skips the day after the reference date, from the
  Tomorrow view; "Restore" removes that date again. Both set the
  template's `modified`. The date is the one the row announced, which the
  view gives back: a click between the change of day and the rollover
  still means it. A skip is refused for a date the day in memory has
  reached, since the task is in the list by then.
- A template is not injected on a date it skips. Nothing else changes:
  neither its weekdays, nor its parity, nor the following times.
- The rollover to D drops the dates before D from every template, without
  touching `modified`: it reads no clock, and two devices rolling the
  same data over get the same lists. The date D itself stays until the
  next rollover, so that a device rolling over later still reads it.

### U4: pause a recurring template

A template gains `paused`, a boolean, with no end date.

- A paused template is neither injected nor shown in Tomorrow. Pausing
  and resuming set `modified` and nothing else: weekdays, cadence and the
  stored Monday of an every-other-week template stay as they are, so the
  parity does not move (`SPECIFICATION.md` §2.7.7).

### Merging the new fields

The unit of the merge is still the whole item (ADR 0010): each new field
travels with its item, and the version modified most recently wins whole.
`core` writes `skipped` sorted and without duplicates whatever it was
given, so that two equal lists are the same data.
No field is merged on its own. In particular the `skipped` lists of two
versions are never united: a date removed by "Restore", a date taken off
a reserve item and the end of a pause are changes like the others, dated
by `modified`, and win over an older version that still holds them.

**Known limit**, the one of ADR 0010: the same item changed on both
devices keeps only the most recent change. A template skipped on one
device and renamed on the other, each without the other's change, keeps
the rename and loses the skip, or the reverse.

### The rollover stays deterministic

The rollover still reads no clock: what it does with the new fields
depends on the data and on the date it rolls to.

- A scheduled item that enters the day becomes a task whose identifier is
  derived, with the fixed namespace of ADR 0010, from
  `"<date>:scheduled:<item id>"`, the date being that of the day that
  opens. The task takes the item's `modified`, with the return rule. The
  item leaves a trace in the reserve dated by its own `modified`: the
  same version of the item, on the other device, goes; a version changed
  since stays.
- Such a task that goes back to the reserve at the next rollover gives an
  item dated strictly after it, by one microsecond at least, whether the
  trace of its entry is still there or not: an item scheduled long ago
  leaves a trace old enough to be purged at the next write.
- A template due on the date that opens but paused, or skipping that
  date, is not injected, and leaves in the new day a trace of the task it
  would have made (the identifier derived from the date and the
  template), dated by the template's `modified`. A device that had not
  yet received the pause or the skip injects that task from its older
  version; at the merge the trace removes it. The reverse holds too: a
  template resumed or restored on one device is injected there, dated by
  that change, and outlives the trace the other device left. A task
  struck or changed in the day after the trace stays, as any item changed
  after its trace.
- These traces name tasks of recurring origin, which become nothing in
  the reserve. ADR 0010 reads any trace of the ending day whose task is
  not in Tomorrow as a task born in the day, and derives a reserve trace
  from it. The rollover therefore sets these apart: it derives nothing
  from a trace whose identifier is the one a template still present
  would give a task on the ending day. A template deleted in between
  leaves one such reserve trace, on an identifier nobody creates, for its
  30 days: without effect.

### One new rule in the merge: a task gives way to its item

The rollover of a scheduled item is the first one that takes something
out of the reserve by itself. A device that rolls over on data it has
not refreshed (it wakes before the sync tool has delivered the file,
common according to ADR 0009) therefore makes a task from an item the
other device has already handled: entered on the date and struck,
entered and gone back to the reserve, deleted, drawn by hand, or
relieved of its date. When the two devices rolled over to different
dates the two tasks have different identifiers, and no rule of ADR 0010
relates the second to what happened to the first.

So the merge, once the lists are merged, applies one rule across two
lists:

- it concerns a task of the merged day that is not struck, has a reserve
  source, and whose identifier is the one derived from the day's date
  and that source: a task the rollover made from a scheduled item, and
  no other;
- that task gives way when the merged reserve holds the item of its
  source in a version modified strictly after the task, or a trace of
  that item strictly later than the task: the item has lived on since
  the version the task was made from;
- the task then gets a trace of the day, and the merge of the day
  removes it like any task its trace outlived. A trace rather than a
  plain removal, so that the order of the day is settled on the tasks
  kept (ADR 0010, "The order of the lists") and an archive of that day
  agrees too. The trace is dated by the task itself, not by what
  outlived it: it removes that version and the older ones, never a
  strike made on another device since.

The rule reads the merged data only: it is symmetric, and merging the
result again changes nothing. A task struck in the day never gives way:
it records something done, and a duplicate is better than a silent loss
(rule 1). A task changed after the item (renamed, marked) stays as well,
like any item changed after its trace.

Two things keep a single device from undoing its own gestures at its
next merge, as ADR 0010 does when a derived trace removes an item "at
once, as the merge would":

- a gesture on such a task (strike, unstrike, rename, priority, a
  deletion undone, a return from Tomorrow) dates it after anything the
  reserve holds about its item, the trace of its own entry first of all,
  whatever this device's clock says. Every other task is dated by the
  clock, as before. Without this, a device whose clock is behind the one
  that scheduled the item would date a rename before that trace, and the
  merge would take the task out;
- a gesture on the item while such a task, older and not struck, is
  still in the day (the item is in both places after a merge: the task
  was changed on the late device after the item was changed elsewhere)
  takes the task out at once, with the same trace. Renaming, marking,
  dating, drawing or moving the copy in the reserve is the latest
  gesture on the item, and it wins whole, as between two devices;
- **deleting** the copy in the reserve is the exception: the task stays,
  dated after the deletion, and goes back to the reserve at the next
  rollover if it is not done. Deleting what looks like a duplicate must
  never remove both: nothing would be left of the item, and nothing to
  undo. The other way round follows ADR 0010 unchanged: deleting the
  task removes, at the next rollover, the item it came from.

Settled at step 3, on random runs outside the committed settings: two
devices whose clocks differ by minutes, hours or more than a day, 4000
seeds of the three properties of ADR 0010 (symmetry, idempotence,
convergence) with the new gestures, and 500 runs of two applications
behind a sync tool that overwrites whole files. The first runs found the
cases above (the slow clock, the order of the day, the item in both
places), and the review of the step two more (a strike removed by a
later trace, the deleted copy); none remains.

What the rule settles, each case replayed by a test on two versions of
the data:

- a date taken off, or changed, on one device while the other rolls over
  with the older version: the task goes, the item stays as it was left.
  A removal spreads as well as an addition;
- a device that skipped the date and rolls over later, on data from
  before it: its task goes when the other device struck or deleted the
  first one, sent it back, or let it return to the reserve;
- an item deleted from the reserve, or drawn by hand, before its date on
  the other device.

**Known limits**:

- Traces live 30 days (ADR 0010). A device that rolls over on data more
  than 30 days old can bring back a scheduled item struck or deleted
  elsewhere, as it can any item removed that long ago.
- The rule applies to the day the two versions share. A late device
  that passes a whole day before it receives anything archives that day
  with the task it made, not struck: the current data is right on both
  devices and both hold the same archive, but that archive keeps a task
  the same merge, a day earlier, would have removed.
- An item in both places, its copy in the reserve renamed, marked or
  dated: the task leaves the day and what was changed on it since
  (its own rename) is lost, as for one item changed on two devices.
- A task that gave way leaves, at the next rollover, a reserve trace on
  an identifier nobody creates, for its 30 days, like any trace of the
  day whose task is not in Tomorrow (ADR 0010): without effect.
- A task from a scheduled item struck on the late device, while the item
  was changed later on the other: both stay, the struck task in the day
  and the item in the reserve.
- An item scheduled, on a device whose day is behind, for a date another
  device has already opened enters the day when the first device rolls
  over, or at the other's next rollover. Until then its row in the
  reserve shows a date already reached.
- A template paused on a device whose day is behind, after the task of
  that day was struck on the other: the trace of the pause, later than
  the strike, removes the struck task at the merge. It takes two devices
  on different reference dates at the same moment, around 04:00 or in
  two time zones.
- The duplicate check of the rollover (`SPECIFICATION.md` §2.7.8) also
  sees scheduled items: an unfinished task of the day whose text is that
  of a scheduled item is dropped as its duplicate, and comes back on the
  item's date.

### Format version 6

- on each reserve item: `scheduled`, a date or `null`
- on each recurring template: `month_day`, an integer or `null`;
  `skipped`, a list of dates; `paused`, a boolean

The migration from version 5 gives every reserve item `"scheduled":
null` and every template `"month_day": null`, `"skipped": []` and
`"paused": false`. It changes no `modified`: two devices migrating the
same file get the same bytes, and the migrated items stay equal to what
they were for the merge. An archive holds neither reserve nor templates:
it only changes its version number. The backup before migration
(`SPECIFICATION.md` §2.7.10) is unchanged.

A version 5 application refuses to write a version 6 file
(`FutureVersionError`, ADR 0009). **Every device moves the same day**,
the Android companion included: it embeds the same `core`, and has to be
rebuilt with this one first.

## Alternatives rejected

- **A date on day tasks, or an agenda view.** Planning in the sense the
  method excludes, and lateness shown by construction (ADR 0008). Only a
  reserve item carries a date, and only to enter the day.
- **Merging `skipped` as a union of both versions.** A date removed by
  "Restore" would come back from the other device's older version. The
  whole item wins, as everywhere else.
- **Accepting a duplicate for a day** when a device rolls over with an
  older version of a scheduled item, as for an item "changed on one
  device while it is moved on the other" (ADR 0010). First retained,
  then set aside at the review of this ADR: a device that merely skipped
  the date brought back an item struck the day before, with no
  concurrent gesture at all, and deleting the duplicate removed the item
  the user had kept.
- **A removal trace for a date taken off an item.** The device that takes
  the date off no longer knows which day the other device may open with
  the older version: it would take a trace per reserve item and per day.
- **Handing the traces on from day to day**, as for the tasks prepared in
  Tomorrow. A prepared task keeps its identifier when it enters the day;
  a scheduled task's identifier depends on the date, and cannot be found
  again from a trace.
- **Purging a skip as soon as it is used.** The device that rolls over
  first would no longer hold the date the second needs to roll over the
  same way.
- **An end date for a pause.** Not asked for, and another date to carry
  and to merge.
- **One format bump per feature.** Four coordinated updates of every
  device instead of one.

## Consequences

- `docs/internal/SPECIFICATION.md` §2.4, §2.5, §2.7.2, §2.7.7, §2.9,
  §3.3, §3.4, §3.8 and §3.16 follow this ADR
- ADR 0008 gains an addendum: dated items in the reserve are no longer
  rejected, a calendar still is
- `core/` gains no dependency and still imports no GTK
- The four features ship together, in a release coordinated with a
  rebuilt Android companion. The detailed session log (U5 of the same
  scoping) changes no format and ships on its own
- `docs/ARCHITECTURE.md` describes the fields with the code
