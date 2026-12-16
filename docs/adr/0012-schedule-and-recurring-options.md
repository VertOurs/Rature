# ADR 0012: data format 6, scheduled reserve items and recurring options

- **Date**: 2026-12-16
- **Status**: accepted. Extends [ADR 0010](0010-merge-across-devices.md),
  whose merge rules it applies unchanged to four new fields, and
  [ADR 0008](0008-prepare-tomorrow.md) for the Tomorrow view. The number
  0011 belongs to the Android companion, on its own branch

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
(`CLAUDE.md` §1), and a weekly or monthly agenda was set aside because
dated tasks "show lateness by construction" (ADR 0008). The decision
below keeps that line: a date on a reserve item is not a deadline and is
never shown as late. It only says on which morning the item draws itself.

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
- Nothing ever shows an item as late. An item whose date has passed is in
  the day, or back in the reserve with no date.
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
  template's `modified`.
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
  the reserve: the next rollover derives no reserve trace from them.

**Known limits**:

- A date taken off a reserve item on one device, while another device,
  which has not received the change, rolls over on that date: the item
  stays in the reserve, without its date, and the task made from the
  older version stays in the day. Both for one day: at the next rollover
  the task returns into that same item, or removes it if it was struck.
  This is the limit of ADR 0010 ("an item changed on one device while it
  is moved on the other can end up in both places"), and its rule 1: a
  duplicate rather than a silent loss. *To be validated by VertOurs*; the
  option set aside is below.
- Two devices that roll over to different dates give a scheduled task
  different identifiers. The merge rolls the older version over to the
  other's date first, where the task has already gone back into its
  reserve item, so a single version remains.
- An item scheduled, on a device whose day is behind, for a date another
  device has already opened enters the day when the first device rolls
  over, or at the other's next rollover.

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
- **A removal trace for a date taken off an item.** The device that takes
  the date off no longer knows which day the other device may open with
  the older version. Covering it would take a trace per reserve item and
  per day, or a new cross-list rule in the merge (a task derived from an
  item gives way to a more recent version of that item). The second is
  possible later; the duplicate it avoids lasts a day and loses nothing.
- **Purging a skip as soon as it is used.** The device that rolls over
  first would no longer hold the date the second needs to roll over the
  same way.
- **An end date for a pause.** Not asked for, and another date to carry
  and to merge.
- **One format bump per feature.** Four coordinated updates of every
  device instead of one.

## Consequences

- `docs/internal/SPECIFICATION.md` §2.5, §2.7.2, §3.3, §3.4, §3.8 and
  §3.16 follow this ADR
- `core/` gains no dependency and still imports no GTK
- The four features ship together, in a release coordinated with a
  rebuilt Android companion. The detailed session log (U5 of the same
  scoping) changes no format and ships on its own
- `docs/ARCHITECTURE.md` describes the fields with the code
