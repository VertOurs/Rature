# Architecture decision records

Each record gives a context, the decisions taken and their consequences.
Dated addenda at its end add what was learned or decided later.

Some records refer to milestones: the numbered stages of the roadmap,
`docs/internal/ROADMAP.md`, an internal document in French.

| ADR | Title | Status | Date | Summary |
|---|---|---|---|---|
| [0001](0001-reject-flathub.md) | Reject Flathub, self-hosted Flatpak repository | accepted | 2026-08-24 | Neither Flathub, closed to AI-assisted work, nor GNOME Circle: a self-hosted Flatpak repository on GitHub Pages, a bundle per release, native packages. |
| [0002](0002-core-ui-separation.md) | Strict separation between core and ui | accepted | 2026-08-24 | No file in `core/` imports `gi`, GTK, Adw or Gdk, so the business logic is tested without a display. |
| [0003](0003-single-json-file.md) | A JSON file rather than a database | accepted | 2026-08-24 | One versioned JSON file and one file per archived day, written atomically, rather than SQLite. |
| [0004](0004-abandon-the-prototype.md) | Abandon the prototype | accepted | 2026-08-24 | The prototype is neither used, migrated, consulted nor copied: construction starts again from the specification. |
| [0005](0005-deletion-log.md) | Deletion log | accepted | 2026-08-24 | Each day keeps a log of its deletions, archived with it and never shown: the Statistics window counts them, and undo restores a task exactly. |
| [0006](0006-install-under-datadir.md) | Install the package under datadir | accepted | 2026-08-29 | The package lives under `<datadir>/rature/rature` and the launcher puts it on `sys.path`, so any prefix works. |
| [0007](0007-text-inbox.md) | Text inbox | abandoned on 2026-09-28 | 2026-09-22 | Text files dropped into a chosen folder joined the reserve; withdrawn after a week of use, the gesture being heavier than dictation. |
| [0008](0008-prepare-tomorrow.md) | Prepare tomorrow | accepted, one rejected alternative reopened by 0012 | 2026-10-12 | A Tomorrow view holds the next day's list, which enters the day at the rollover, after the recurring tasks. |
| [0009](0009-sync-through-a-chosen-folder.md) | Synchronisation through a chosen folder | accepted, partly superseded by 0010 | 2026-10-31 | The data folder, chosen through the portal, is shared by a tool that copies whole files; Rature reads the file again before every write. |
| [0010](0010-merge-across-devices.md) | Merge the data across devices, like KeePass | accepted, supersedes part of 0009 | 2026-12-03 | Rature merges the file it reads again with what it holds, item by item: the most recent change wins, and removals leave a trace. |
| [0012](0012-schedule-and-recurring-options.md) | Data format 6, scheduled reserve items and recurring options | accepted, extends 0010 | 2026-12-16 | A reserve item can carry the date it enters the day; a recurring template can be monthly, skip one date or be paused. Each field travels with its item in the merge, which gains one rule: a task made from a scheduled item gives way to a later version of that item. |

ADR 0011, the Android companion, lives on its own branch until it is
merged.
