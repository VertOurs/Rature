# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html),
with one exception: major versions close the project's milestones (the
numbered stages of its roadmap, an internal document in French) rather
than follow every breaking change. A data format change that older
versions cannot read therefore shipped as a minor release (`1.6.0` to
`1.8.0`). See "Versioning" in [CONTRIBUTING.md](CONTRIBUTING.md).

## [Unreleased]

### Added

- An Android companion, in `android/` (ADR 0011): the Day and Reserve
  views on a phone, on the same code as the desktop. It asks for "All
  files access", opens the folder you choose, the one your sync tool
  keeps up to date, and reads it again every 5 seconds while it is on
  screen. In the day: add, strike and undo the strike, mark as priority,
  send back to the reserve, delete and undo the deletion. In the reserve:
  add, send to the day, mark as priority. It never starts an empty day by
  itself: the data is born on the desktop. Not distributed yet.

### Changed

- The date patterns of the translation catalogues name their parts in
  braces (`{weekday} {day} {month}`) instead of carrying `strftime` codes:
  the code for a day without its leading zero is an extension outside
  the C and POSIX standards. The dates on screen are the same in every
  language. This prepares the Android companion, which runs the same code
  (ADR 0011).

## [2.6.0] - 2026-12-26

A reserve item can be scheduled for a date, and a recurring task can run
once a month, skip tomorrow or be paused. The data format moves to
version 6: update every device on the same day.

### Added

- A reserve item can be scheduled: "Schedule…" in its row menu opens a
  calendar, and the date shows on the row. On that date the item enters
  the day by itself, after the recurring tasks, as if it had been drawn by
  hand. Unfinished, it returns to the reserve without a date. "Change
  date…" and "Remove date" are in the same menu, and the Tomorrow view
  lists the items the next day will bring in.
- A recurring task can run once a month, on a day from 1 to 31. In a
  shorter month it runs on the last day.
- "Skip Tomorrow", on each recurring task listed in the Tomorrow view,
  keeps it out of the next day and of that day only. The row stays in
  place, dimmed, with "Restore".
- A recurring task can be paused from its form. It is then neither
  injected nor listed in Tomorrow, its row is dimmed, and it keeps its
  days and its cadence for when it resumes.

### Changed

- The data format moves to version 6 (ADR 0012): a reserve item can carry
  a date, and a recurring task a day of the month, the days it skips and
  whether it is paused. Opening a version 5 file migrates it, after the
  usual backup. A version 5 build refuses to write a version 6 file:
  update every device on the same day.
- The merge across devices follows the new fields, removals included: a
  date removed, a skip restored or a pause ended on one device wins over
  an older copy that still carries it (ADR 0012). A task made from a
  scheduled item gives way to a later change of that item made on another
  device.

## [2.5.0] - 2026-12-26

A detailed log, off by default, to trace a problem after the fact,
switched on from a new Preferences window. No change to the data format.

### Added

- A detailed log, for troubleshooting: switched on from the new
  Preferences window (`Ctrl+,`) or with `RATURE_DETAILED_LOG=1` when
  Rature does not start, it writes one file per session with every read
  and write of the data, every merge, every change by its identifier and
  every error with its system cause. It never holds the text of a task.
  The ten latest files are kept, 5 MB each at most, and "Open Log Folder"
  shows them. Off by default.

### Changed

- A log line about a folder or a file Rature cannot use now gives the
  system cause, such as `EACCES (13): Permission denied`, whether the
  detailed log is on or not.

## [2.4.2] - 2026-12-13

Two fixes for a data file that is missing or cannot be read: "Start
Empty" no longer loses what this computer had not synced yet, and a
short absence no longer brings the error message at once. No change to
the data format.

### Fixed

- "Start Empty" no longer discards what this computer had not synced yet.
  When the data file was missing or unreadable at startup, choosing "Start
  Empty" wrote an empty day and replaced the computer's private copy with
  it, so its latest changes were lost for good. The private copy is now
  merged into the day "Start Empty" writes, and the confirmation says so.
- A data file that is missing or cannot be read for a moment no longer
  brings the error message at once. Only the automatic re-read waited 30
  seconds for the sync tool to finish; Rature now waits the same 30 seconds
  at startup, before a change, when its window regains focus and on "Try
  Again". A change made meanwhile is not saved, and a short notice says
  that the data file is not ready yet.

## [2.4.1] - 2026-12-06

Rature 2.4.0 could not start in a synced folder that refuses hard links.
No change to the data format.

### Fixed

- Rature 2.4.0 could not open a version 4 data file in a synced folder
  that refuses hard links, and stopped at "Rature could not use its data
  folder.": the backup before migration needed one. Where the link is
  refused, the backup is now created without it. An existing backup is
  still never replaced.

## [2.4.0] - 2026-12-06

Rature now merges the data of several devices instead of replacing one
file with another, and reads it again every 5 seconds. The data format
moves to version 5: update every device on the same day.

### Added

- Rature merges the data across devices, like KeePass (ADR 0010): a data
  file changed by another computer is merged with what Rature holds, task
  by task, instead of replacing it, and the result is written at once. The
  most recent change to each item wins, and a change the sync tool
  overwrote comes back. Each computer also keeps a private copy of what it
  last wrote, outside the synced folder, and merges it at startup: a
  change overwritten while Rature was closed comes back too. An archive
  written on both computers is merged rather than overwritten.
- While its window is open, focused or not, Rature reads the data again
  every 5 seconds: a change made on another computer shows within seconds
  of its arrival. A data file the sync tool is still writing gets 30
  seconds before the error message.
- An optional helper for folders synced with Filen, outside the
  application (`contrib/filen/`): `setup-filen.sh` installs the Filen
  desktop client if it is missing, checked against the sha512 of its
  release feed, and starts it hidden at login; `filen.nix` does the same
  on NixOS. Filen's own "launch at startup" setting does nothing on Linux.

### Changed

- "Start Empty" and "Save This Device's Data" no longer warn that the data
  of the other synced devices will be replaced: with the merge, their
  changes come back at their next sync.
- The data format moves to version 5, which the merge needs (ADR 0010):
  every task, prepared task, reserve item and recurring task now records
  when it last changed, and an item that leaves a list by a gesture leaves
  a trace there (a deleted day task is traced by the deletion journal it
  already had). Opening a version 4 file migrates it, after the usual
  backup. Nothing changes on screen, and a version 4 build refuses to
  write a version 5 file: update every device on the same day.
- The day rollover no longer depends on the moment it runs: two devices
  rolling the same day over create the same tasks and reserve items, under
  the same identifiers, for the merge to recognise them (ADR 0010). A
  change to a recurring task that another device's rollover drew again is
  now applied, instead of being refused with "This task changed on another
  device."

### Fixed

- A window closed when another data folder is chosen no longer goes on
  checking the day of the folder it showed, once a minute.
- Leaving a synced folder for one that already holds data no longer
  renames the previous folder's `data.json`: Rature now keeps a dated copy
  beside it. The rename reached every other device syncing that folder,
  which then lost its data file (#235).

## [2.3.0] - 2026-11-17

pCloud joins Syncthing as a tested sync tool. No change to the data format.

### Added

- pCloud's conflict copies are now recognized, next to Syncthing's: the
  banner shows for a name containing `conflicted`, such as
  `data.json.conflicted` or `data [conflicted].json`. The README explains
  the setup with pCloud's Sync feature.

## [2.2.0] - 2026-11-13

Closes milestone 10 (sync between devices). Several computers can now share
the same data through a tool that copies whole files, such as Syncthing:
Rature reads the data again before every change, never writes an empty day
or renames a file on its own, and reports the conflict copies a sync tool
keeps. No change to the data format.

### Added

- Temporary files left behind by a crash during a save are now removed at
  startup. Only Rature's own exact names are touched: a sync tool's
  temporary files and conflict copies in the same folder stay in place.
- Rature now reads its data file again before every change, so that it never
  overwrites what another device wrote. A change applies to the fresh data. If
  its task no longer exists there, the change is dropped and a message says
  that the task changed on another device.
- If the data file vanishes or can no longer be read while Rature is open, a
  message on the window offers to try again, or to save this device's data
  after confirmation. An unreadable file is set aside first. A file saved by a
  newer version of Rature shows an alert, then Rature quits, without writing.
  A data folder that refuses access before a change shows a message that
  offers to try again, to choose another folder, or to quit, rather than
  reporting a failed save.
- Changes from another device now show when the window regains focus, and a
  day that passed during sleep shows on waking. Nothing is rebuilt under an
  open menu or rename: the reload waits until it closes.
- When a sync tool leaves a conflict copy of the data, a banner says that both
  versions were kept and offers to open the data folder. It stays until no
  copy remains. Rature never reads, merges or deletes these copies. Syncthing's
  names are recognized.
- Data Folder… in the main menu shows where the data lives and lets you
  choose another folder, such as one a sync tool shares between devices.
  Before anything is written, a dialog says what will happen: a folder that
  already holds data is used as is, and your current data file is set aside
  under a dated name; an empty folder receives a copy of your data, and of
  your archives if it has none. Archives left in the previous folder are
  named. A folder whose data cannot be read, or was saved by a newer
  version, is refused. A second computer with no data yet can join the
  shared folder directly, once its first sync has finished, which the
  dialog reminds. The README explains the setup with Syncthing. The choice is kept on each device, never in the
  shared folder. Without Flatpak file system permissions: the folder is
  picked through the desktop portal.

### Changed

- Undo now follows the deletions made on this device since launch, most
  recent first, rather than the last entry of the day's journal, which may
  come from another device. A relaunch therefore leaves nothing to undo,
  even when the day's journal holds entries.
- Rature no longer writes anything at startup. A first launch creates its
  data folder with the first change. A data file that cannot be read, or
  that has vanished, is no longer replaced by an empty day on its own: it may
  still be arriving from another device. A message offers to try again, or
  to start from an empty day after confirmation, which sets an unreadable
  file aside as `data.json.<date>.bak`.
- A new day is now written with the first change of the day, not as soon as
  it is detected. Until then the previous day does not show in Archives,
  Statistics or the export. Otherwise a laptop waking from sleep would pass
  the day before a sync tool has delivered the morning's file.

### Fixed

- A data file or an archive with a value of the wrong type (`"done":
  "yes"`, a number where text belongs, an object instead of a list), an
  unknown key, or a missing list is now refused when it is read, instead
  of loading and failing later in the window or losing data at the next
  save. A refused data file follows the existing path for an unreadable
  file. Files written by every earlier release still load, migration
  included.

## [2.1.1] - 2026-10-30

Closes milestone 9 (cleanup and hardening). One fix you can see, two new
screenshots, and under the hood strict typing on the business logic and
UI tests on real widgets. No change to the data format.

### Changed

- Each GitHub release carries `rature-aur.tar.gz`: the AUR `PKGBUILD` and
  `.SRCINFO` with the checksum of that release's source archive, computed
  by the release workflow. The copies in the repository keep `SKIP`, since
  a tag's archive cannot hold its own checksum.
- Screenshots of the Tomorrow and Reserve views in the README, the
  project page and the software centre listing, with captions in every
  language.

### Fixed

- An Archives window left open overnight now lists the day that was just
  archived. The day you are reading stays selected, and a search in
  progress is kept.

## [2.1.0] - 2026-10-30

First release of milestone 9 (cleanup and hardening): your data is kept
before a format migration, and an unusable data folder is reported
instead of failing silently. No change to the data format.

### Added

- Before its data format is migrated, the data file is kept as it was in
  `data.json.v<N>.bak`, next to it in the data folder, `N` being its old
  version. An existing backup is never overwritten, and Rature never
  deletes it.
- When the data folder cannot be used at startup (no permission, full or
  read-only disk), Rature shows an alert with the folder's path and quits,
  instead of failing without a word. Translated in every language.

### Security

- A security policy (`SECURITY.md`): report vulnerabilities privately
  through GitHub, with an acknowledgement within seven days. Only the
  latest release is supported.
- The release workflow only builds and signs an existing `vX.Y.Z` tag,
  never a branch or a bare commit.

## [2.0.0] - 2026-10-29

Version 2: milestone 8 closes with five more interface languages, after
milestones 6 (observability and native packaging) and 7 (capture and
reserve). No change to the data format.

### Added

- Spanish translation. It is a machine translation, not yet reviewed by a
  native speaker, and says so in its catalogue header.
- German, Brazilian Portuguese, Russian and Esperanto translations,
  machine translations too, marked the same way.

### Changed

- The long date (Day view and Archives titles, the Statistics Day column,
  the copied text) takes its format from the translation, so each
  language can order the weekday, day and month its own way. A
  single-digit day loses its leading zero ("Thursday 5 November",
  "jeudi 5 novembre").
- The dates in the Archives sidebar follow the translation the same way
  ("5 de octubre de 2026" in Spanish) and lose their leading zero too.

### Fixed

- Dates follow the interface language again when it differs from the
  system locale (for example `LANGUAGE=es` on a French system): GTK's
  start-up reset the date language to the system's.

## [1.9.0] - 2026-10-25

Accessibility and a live Statistics window, milestones 8.2 and 8.3. No
change to the data format.

### Added

- Every icon-only button now has an accessible name, so a screen reader
  announces what it does instead of just "button". The row menu buttons
  and the main menu button also gain a tooltip ("More options", "Main
  menu").

### Changed

- An open Statistics window now updates when a new day starts: the day
  just archived appears at the top and the totals follow, with nothing
  highlighted and no jump in the scroll position.

## [1.8.0] - 2026-10-25

The Tomorrow view, milestone 7.3. The data file moves to format version
4. Milestone 7 is closed: milestone 8 remains before `2.0.0`
(`docs/internal/ROADMAP.md`).

### Added

- A Tomorrow view, second in the sidebar, to prepare the next day's
  list. A day task or a reserve item moves there from its row menu
  ("Move to tomorrow") or by dropping it on the Tomorrow entry, even on
  a frozen day. The view shows the recurring tasks due tomorrow, read
  only, above the prepared tasks. Prepared tasks have no number and cannot be struck;
  they can be added, renamed, marked as priority, reordered, deleted for
  good, sent back to the reserve, or moved to today from their row menu
  ("Move to today") or by dropping them on the Day entry. At the next
  day's start, they enter the day after the recurring tasks, in their
  order, even after several days unopened.

### Changed

- Ctrl+2 now shows the Tomorrow view; the Reserve view moves to Ctrl+3
  and the Recurring view to Ctrl+4, following the sidebar order.
- The data file moves to format version 4, which adds the list prepared
  for the next day. Version 1 to 3
  files, archives included, are migrated on open with no loss: the list
  starts empty. Once a file has been written in version 4, earlier
  Rature versions refuse to open it.

## [1.7.1] - 2026-10-12

Runtime update only: no new feature and no change to the data format.

### Changed

- The Flatpak now runs on the GNOME 51 runtime instead of GNOME 50.

## [1.7.0] - 2026-10-12

Priority, the last step of milestone 7.2. The data file moves to format
version 3. Milestone 7 is not closed: 7.3 remains
(`docs/internal/ROADMAP.md`).

### Added

- A Day view task or a reserve item can be marked as priority from its
  row menu ("Mark as priority", "Remove priority"), including on a
  frozen list or a struck task. A marked row shows a star in the accent
  colour before the menu button. It is a marker only: the order and the
  numbers never change. The priority follows the task when it is drawn,
  sent back, returned by the rollover or restored by undo; a marked
  duplicate dropped by the rollover marks the existing reserve item.

### Changed

- The data file moves to format version 3. Version 1 and 2 files,
  archives included, are migrated on open with no loss: nothing is
  marked. Once a file has been written in version 3, earlier Rature
  versions refuse to open it.

## [1.6.0] - 2026-10-12

Recurring tasks every two weeks, decided outside the planned steps of
milestone 7. The data file moves to format version 2: the first real
migration, applied on open. Milestone 7 is not closed: priority and its
data migration, then 7.3, remain (`docs/internal/ROADMAP.md`).

### Added

- A recurring task can apply every two weeks. Under the days, the form
  has an "Every two weeks" check box, unchecked by default, and two
  toggles to pick the active week: this week or next week. The row
  subtitle shows the cadence and whether the current week is active.
  Weeks alternate without exception across years with 53 ISO weeks,
  such as 2026.

### Changed

- The data file moves to format version 2. Version 1 files, archives
  included, are migrated on open with no loss: every existing recurring
  task stays weekly. Once a file has been written in version 2, earlier
  Rature versions refuse to open it.

## [1.5.0] - 2026-10-05

Two more steps of milestone 7.2, both by drag-and-drop. Milestone 7 is not
closed: priority and its data migration, then 7.3, remain
(`docs/internal/ROADMAP.md`). No change to the data format.

### Added

- A Day view task can be sent back to the reserve by dragging it onto
  the Reserve entry of the sidebar, the same move as the left-arrow
  button. The entry refuses struck and recurring tasks, which have no
  arrow either.
- Reserve items can be reordered by drag-and-drop within the Reserve
  view, with the same rules as the Day view. Dragging an item onto the
  Day entry of the sidebar still draws it into the day.

## [1.4.1] - 2026-10-05

Fixes the row alignment broken by the send-back arrow in `1.4.0`.

### Fixed

- In the Day view, struck and recurring tasks had their number and text
  shifted left, out of line with the other rows: the send-back arrow
  added in `1.4.0` was hidden without keeping its space.

## [1.4.0] - 2026-10-05

First step of milestone 7.2: a Day view task can be sent back to the
reserve. Milestone 7 is not closed: the rest of 7.2 and 7.3 have not
started (`docs/internal/ROADMAP.md`).

### Added

- A left-arrow button at the start of each Day view task sends it back
  to the end of the reserve. A task drawn from the reserve returns as
  its original item, renamed text included; a task created during the
  day becomes a new item. Not offered on struck or recurring tasks.
  Works on a frozen list. (Milestone 7.2, first step.)

### Fixed

- Sending a reserve item to the day threw focus back to the first row
  and scrolled the list to its top. The Day and Reserve views now keep
  your place whenever their rows are rebuilt: after any row action, and
  on the timer that checks for a new day every minute.

## [1.3.0] - 2026-09-28

Withdraws milestone 7.1 (capture from a synced folder), shipped in
`1.2.0`, and fixes the task menu regression it caused. Milestone 7 is not
closed: 7.2 and 7.3 have not started (`docs/internal/ROADMAP.md`).

### Removed

- Capture from a synced folder, added in `1.2.0`: the Capture Folder…
  menu entry, the `capture-folder` setting and its two banners are gone.
  Dropping a text file turned out not to fit daily use, and phone sync
  is postponed indefinitely (`docs/adr/0007-text-inbox.md`,
  "Retrait"). Nothing already imported is touched: items stay in the
  reserve, files stay in `processed/`.

### Fixed

- The "⋯" menu on a Day view task stopped working: Rename and Delete
  did nothing. Opening the menu changed the window's focus state, which
  triggered a capture-folder read and rebuilt every row, destroying the
  one whose menu was open. Removing the capture folder removes the
  trigger.

## [1.2.0] - 2026-09-24

Milestone 7.1 (capture from a synced folder) ships for the first
time. Its own code went through a targeted bug/security review before
this release (`docs/adr/0007-text-inbox.md`'s addendum), and
two of its findings turned out to affect code already published in
`1.1.0` as well, fixed here too. Milestone 7 is not closed: 7.2 and 7.3
have not started (`docs/internal/ROADMAP.md`).

### Added

- Capture from a synced folder (ROADMAP milestone 7.1, `docs/adr/0007-text-inbox.md`):
  a folder chosen through the file portal (Capture Folder… in the main
  menu) is read at startup and on window focus, never continuously. A
  text file named `inbox-*.txt` becomes one reserve entry per non-empty
  line, then moves to `processed/`, never deleted. An unreadable file or
  an inaccessible capture folder shows a banner instead of losing
  anything; a crash between saving and moving a file reimports it,
  producing a duplicate reserve entry rather than a loss.

### Fixed

- A recurring item's title (`recurring_row.ui`) and the drop-box banner
  (`day_view.ui`) could interpret Pango markup in text the user, or a
  dropped file's own name, controls. Both now disable it explicitly, and
  a structural test guards every `AdwActionRow`/`AdwBanner`/
  `AdwExpanderRow` in the interface against the same mistake.
- `data.json`, its archives and their directory were readable by anyone
  on the machine (`0o644`/`0o755`, the umask-masked default), even
  though they hold the user's own task text. New writes land at
  `0o600`/`0o700`, and the data directory is narrowed to `0o700` on
  every launch, which alone also protects files written before this fix
  without touching them individually.

## [1.1.0] - 2026-09-15

Milestone 6 (observability and finishing) is complete: logging is in
place and confirmed live via `journalctl`, native packaging (AUR, COPR,
Mageia) is prepared and verified but not yet submitted, and the README
and project page are refreshed (`docs/internal/ROADMAP.md`).

### Added

- Structured logging (ROADMAP milestone 6): stdlib `logging`, one logger
  per module, a single stderr handler set up by `src/rature.in` before
  anything else runs, level controlled by `RATURE_LOG_LEVEL` (`INFO` by
  default). Instrumented: startup and the data directory, an unreadable
  data file being quarantined, a day rolling over, an archive being
  written, a write failure, and an applied migration. No task or reserve
  text is logged at the default level, since that text is personal data.
- A GitHub Sponsors link (`.github/FUNDING.yml`), entirely optional: the
  app, its updates and its packages stay free regardless.

## [1.0.0] - 2026-09-08

Milestone 5 (publication) is complete: Rature installs and updates itself
from the self-hosted Flatpak repository, verified on a clean machine. This
closes version 1 (ROADMAP.md).

### Changed

- AUR and COPR packages move to milestone 6, in version 2; they no longer
  gate this release. The `PKGBUILD` written for milestone 5 stays in
  `build-aux/aur/PKGBUILD`.

## [0.10.1] - 2026-09-03

### Added

- A self-hosted Flatpak repository and a standalone `.flatpak` bundle as
  install channels (ROADMAP §5.2, §5.3). A Release workflow builds the
  Flatpak on a `v*` tag or a manual dispatch, signs the repository and the
  bundle with a dedicated GPG key, and deploys the repository, its
  `.flatpakrepo` and a landing page to GitHub Pages; the bundle is
  attached to the GitHub release.

### Fixed

- The interface stayed in English on a French system when run as a
  Flatpak. The launcher bound only Python's gettext domain, not the C
  domain GTK uses to translate the `.ui` templates, and the compiled
  catalogue was split into a locale extension that a `--user` install and
  the standalone bundle never pulled. The C text domain is now bound and
  the catalogue ships inside the app (`separate-locales: false`).

## [0.10.0] - 2026-09-03

### Added

- French translation (SPECIFICATION.md §3.8): the interface is fully
  translated. Day and month names, the header dates and the interface
  strings stay in one language: the launcher realigns `LC_TIME` with the
  message language, so a machine with `LANGUAGE=fr` and `LC_TIME=en_US`
  no longer shows French text with English dates.
- A Statistics window (SPECIFICATION.md §3.14): a new Statistics menu
  entry opens a read-only table, one row per archived day most recent
  first, counting tasks added, struck, deleted and sent to the reserve,
  with a Total row. Numbers only, no chart, no average, no trend, no
  colour. "To reserve" is the unfinished non-recurring tasks of the day,
  an approximation before the rollover de-duplicates. Deleted tasks are
  counted from the journal, never their text.
- Search the archives (SPECIFICATION.md §3.13): a search entry in the
  Archives window sidebar filters the date list as you type, keeping only
  the days that hold a task whose text matches. Matching is case- and
  accent-insensitive. The deletions journal is never searched. No count,
  no preview, no match highlighting; a blank query restores the full
  list, and "No matching days." shows when nothing matches.
- Copy a day as plain text (SPECIFICATION.md §3.12): a Copy as text button
  in the Day view and the Archives window header puts the shown day on the
  clipboard: the long-form date, then one `[x]`/`[ ]` line per task in the
  on-screen order. Deleted tasks never appear. No file, no dialog, no
  confirmation.
- Keyboard shortcuts and a help window (SPECIFICATION.md §3.11):
  Ctrl+1/2/3 switch to the Day, Reserve and Recurring views, Ctrl+Z undoes
  the last deletion, and Ctrl+? or F1 open an `AdwShortcutsDialog` listing
  every shortcut, also reachable from the new Keyboard Shortcuts menu
  item.
- Add a task already struck (SPECIFICATION.md §3.2): Shift+Enter in the
  Day view entry logs the task straight into the struck block in one
  gesture instead of add-then-strike, for retroactive logging. Same
  numbering as a normal add, the list scrolls up to the new task, and it
  is refused while the list is frozen like any add.
- Undo the last deletion (SPECIFICATION.md §3.2): a header button in the
  Day view restores the most recently deleted task of the current day at
  its original position and number, struck if it was struck, then drops
  its journal entry so the deletion count stays exact. Insensitive when
  nothing has been deleted today, active even while the list is frozen,
  and it shows no message. A task drawn from the reserve and restored
  this way returns to the reserve at the next day rollover if left
  unstruck.

### Fixed

- A data file (or an archived day) whose top-level JSON is not an object,
  such as a bare list or string, now lands on the corrupted-file recovery
  path instead of crashing: `migrate` rejected it with an `AttributeError`
  that neither startup nor the Archives window caught.

## [0.9.0] - 2026-09-02

### Added

- The main window adapts to narrow widths (SPECIFICATION.md §3.7): an
  `AdwBreakpoint` collapses the `AdwNavigationSplitView` under 500 units
  wide, turning the sidebar into its own page with a back button. The
  Day view's entry bar and a task's full, unwrapped-into-ellipsis text
  stay reachable in that layout, already true by construction. The
  Reserve-to-Day sidebar drag is unavailable while collapsed, since the
  sidebar entry it targets is off screen; the Reserve view's send
  button already covers that case. Completes milestone 3.

### Fixed

- The sidebar list now always navigates to the selected page on click,
  including re-selecting the row already active after using the back
  button: `AdwNavigationSplitView.show-content` needs setting on every
  activation, since `GtkListBox` does not re-emit `row-selected` for a
  click that does not change the selection.

## [0.8.0] - 2026-09-02

### Added

- The Archives window (SPECIFICATION.md §3.5): a read-only secondary
  window opened from the main menu, listing every archived date most
  recent first in a sidebar and showing the matching day's content on
  the right, struck above active with the same numbers as the Day view.
  `App.archived_session` wraps a loaded archived day in a `Session` so
  the struck/active split is never recomputed in the interface. A row
  carries no button, menu, or drag-and-drop, per spec. An archive that
  fails to load (corrupted, or written by a future version) shows a
  neutral message and never blocks the other dates.

## [0.7.0] - 2026-08-31

### Added

- The Recurring view: an `AdwActionRow` per template, text as title and
  the weekdays as subtitle, Monday first. A header `+` button opens a
  form; the row menu offers Edit (the same form, prefilled) and Delete.
  The form is an `AdwDialog` with a text field and seven weekday toggles;
  Save stays insensitive until there is text and at least one day
  (SPECIFICATION.md §2.7.2), and only closes on a successful write so a
  disk failure never discards the typed text. It keeps the template id,
  not the object, so a rollover between opening and Save cannot misdirect
  the write. Weekday names, in the subtitle and on the toggles, are
  derived from the locale with `strftime`, not catalogue strings.
  Completes milestone 3.
- Drag a reserve row onto the Day entry in the sidebar to draw it into
  the day. The drop goes through the same `RatureWindow.send_to_day` as
  the row's send button, never a second path. The action is `COPY`: the
  row leaves the reserve as a consequence of `draw_from_reserve`, not a
  drag-and-drop move. A frozen day list refuses the drop in the `accept`
  callback, so the entry never highlights while the list is frozen
  (SPECIFICATION.md §3.3). Unavailable in the collapsed narrow layout
  where the entry is off screen; the send button covers that case
  (SPECIFICATION.md §3.7).

### Fixed

- The launcher now adopts the environment's locale, so the Day view's
  date title shows day and month names in the user's language instead of
  always in English.

## [0.6.0] - 2026-08-31

### Added

- The Reserve view: a single list plus an entry bar, the same shape as the
  Day view. Add (Enter, keeps focus, scrolls to the new row, never
  de-duplicated per SPECIFICATION.md §2.7.4), rename in place, delete (row
  menu only), and a per-row send button that draws the item into the day
  through `RatureWindow.send_to_day`, the one method the sidebar drop
  target will share in step 7. The send button is insensitive while the day
  list is frozen. The `created` date is never shown. Empty-reserve status
  page. Completes milestone 3 step 6.

## [0.5.0] - 2026-08-31

### Added

- Drag-and-drop reordering in the Day view: a row is dragged within its own
  block and dropped before or after another row, calling `App.move_before`.
  A drop onto the other block is refused with no "drop here" cue, since
  `Session.view()` always lifts struck tasks above active ones and the move
  would not show. Reordering stays available while the list is frozen
  (SPECIFICATION.md §2.1 point 3). Completes milestone 3 step 5.

## [0.4.0] - 2026-08-31

### Added

- The Day view, read-only: struck tasks in a block on top, active tasks
  below, in `Session.view()` order, numbers never recalculated. Empty-day
  status page. A single `AdwBanner` covers three cases with a strict
  priority (write failure, then quarantine, then new day), each closable
  and never returning once closed; a 60-second timer calls `App.ensure_day`
  through the one OSError-catching wrapper every future action will reuse.
- Editing in the Day view: strike/unstrike, rename in place (Enter or
  losing focus commits, Escape discards), delete (row menu only, never a
  line button, no confirmation), an entry to add a task (Enter, keeps
  focus, scrolls to it), and freezing the list. Business errors the
  interface should have made impossible (a locked list, an unknown task)
  are logged to stderr and never shown. Drag-and-drop reordering is
  milestone 3 step 5, still to come.

## [0.3.0] - 2026-08-31

### Added

- `core/storage.py`: `list_archives`, listing archived days most recent
  first without opening any file's content, and `load_archive`, reading
  one back. `App.archives`/`App.read_archive` are the matching pass-throughs;
  `App.ensure_day` now returns the day it archived, or `None`.
- The main window: sidebar navigation (Day, Reserve, Recurring, with
  placeholder content until each view's own PR), window size and
  maximized state persisted through GSettings, an About Rature dialog.
  `RatureApplication` now owns the single `App` instance for the
  process, built once, and shows an unrecoverable-error dialog if the
  data file was written by a newer version of Rature. First visible
  feature: this is the version this bump belongs to.

## [0.2.0] - 2026-08-31

### Added

- Python package skeleton with the `core` and `ui` split, plus ruff and
  pytest configuration.
- Meson build: configured launcher, gresource bundle, translated desktop and
  metainfo files, icon install, and a `meson test` target.
- gettext plumbing with a French catalogue.
- An empty main window built from a `.ui` template.
- Flatpak manifest building against the GNOME 50 runtime.
- Continuous integration on every pull request: four jobs covering ruff,
  pytest, metadata validation with meson, and a Flatpak build.
- A PEP 735 development dependency group in `pyproject.toml`.
- Repository conventions, including a code-style rule.
- Business logic in `core/`: the day list with its operations, the reserve
  and recurring models, atomic JSON storage with day archiving, and the
  migration base. No GUI. CI gates `core/` coverage at 90%.
- Reserve and recurring logic in `core/`: reserve editing and the draw into
  the day, recurring templates and which apply on a weekday, and the day
  rollover with the 04:00 reference date, the reserve return, text
  de-duplication, and the multi-day catch-up. Still no GUI.
- `Session.move_before`, an explicit "place this task before that one, or at
  the end" reorder, built on the existing `reorder` permutation check.
- The deletion journal (`Deletion`) now carries everything needed to
  restore a deleted task exactly: its position in the day, whether it was
  struck and when, and where it came from.
- `App`, in `core/app.py`: the application coordination layer, behind a
  single injectable clock. `App.open` loads the data file or creates one on
  first launch, quarantines it and starts fresh if it is unreadable, and
  rejects a future data version outright. It always returns an App whose
  day already matches today, running the rollover/archive/save sequence
  itself. A mutation wrapper for every `Session` operation supplies the
  clock and saves after. A GUI can now be written calling only `App`. Still
  no GUI.

### Changed

- `Task` refuses a reserve-origin task built without both `source_id` and
  `source_created`, closing a crash path that used to only surface at
  serialisation.
- `Session.add_to_reserve`, `strike` and `delete` now require the caller to
  supply the reference date or timestamp explicitly. `core/` never reads
  the system clock.

[Unreleased]: https://github.com/VertOurs/Rature/compare/v2.6.0...HEAD
[2.6.0]: https://github.com/VertOurs/Rature/releases/tag/v2.6.0
[2.5.0]: https://github.com/VertOurs/Rature/releases/tag/v2.5.0
[2.4.2]: https://github.com/VertOurs/Rature/releases/tag/v2.4.2
[2.4.1]: https://github.com/VertOurs/Rature/releases/tag/v2.4.1
[2.4.0]: https://github.com/VertOurs/Rature/releases/tag/v2.4.0
[2.3.0]: https://github.com/VertOurs/Rature/releases/tag/v2.3.0
[2.2.0]: https://github.com/VertOurs/Rature/releases/tag/v2.2.0
[2.1.1]: https://github.com/VertOurs/Rature/releases/tag/v2.1.1
[2.1.0]: https://github.com/VertOurs/Rature/releases/tag/v2.1.0
[2.0.0]: https://github.com/VertOurs/Rature/releases/tag/v2.0.0
[1.9.0]: https://github.com/VertOurs/Rature/releases/tag/v1.9.0
[1.8.0]: https://github.com/VertOurs/Rature/releases/tag/v1.8.0
[1.7.1]: https://github.com/VertOurs/Rature/releases/tag/v1.7.1
[1.7.0]: https://github.com/VertOurs/Rature/releases/tag/v1.7.0
[1.6.0]: https://github.com/VertOurs/Rature/releases/tag/v1.6.0
[1.5.0]: https://github.com/VertOurs/Rature/releases/tag/v1.5.0
[1.4.1]: https://github.com/VertOurs/Rature/releases/tag/v1.4.1
[1.4.0]: https://github.com/VertOurs/Rature/releases/tag/v1.4.0
[1.3.0]: https://github.com/VertOurs/Rature/releases/tag/v1.3.0
[1.2.0]: https://github.com/VertOurs/Rature/releases/tag/v1.2.0
[1.1.0]: https://github.com/VertOurs/Rature/releases/tag/v1.1.0
[1.0.0]: https://github.com/VertOurs/Rature/releases/tag/v1.0.0
[0.10.1]: https://github.com/VertOurs/Rature/releases/tag/v0.10.1
[0.10.0]: https://github.com/VertOurs/Rature/releases/tag/v0.10.0
[0.9.0]: https://github.com/VertOurs/Rature/releases/tag/v0.9.0
[0.8.0]: https://github.com/VertOurs/Rature/releases/tag/v0.8.0
[0.7.0]: https://github.com/VertOurs/Rature/releases/tag/v0.7.0
[0.6.0]: https://github.com/VertOurs/Rature/releases/tag/v0.6.0
[0.5.0]: https://github.com/VertOurs/Rature/releases/tag/v0.5.0
[0.4.0]: https://github.com/VertOurs/Rature/releases/tag/v0.4.0
[0.3.0]: https://github.com/VertOurs/Rature/releases/tag/v0.3.0
[0.2.0]: https://github.com/VertOurs/Rature/releases/tag/v0.2.0
