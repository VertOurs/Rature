<div align="center">

# Rature

<img src="data/icons/hicolor/scalable/apps/io.github.vertours.Rature.svg" width="96" height="96" alt="Rature icon">

**A support, not a coach.**

[![CI](https://github.com/VertOurs/Rature/actions/workflows/ci.yml/badge.svg)](https://github.com/VertOurs/Rature/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/VertOurs/Rature)](https://github.com/VertOurs/Rature/releases)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)

</div>

## Why another todo app

Dozens of task managers already exist; I tried a fair number of them
before writing this one. Most assume a working memory and a motivation
system that ADHD and depression do not reliably provide: a plan to hold
in mind, priorities to keep straight, a backlog to catch up on, a streak
to protect. Those are exactly the mechanisms that make a list stop
working when executive function or motivation is the part that is
missing, turning a task manager into one more source of guilt. Rature
removes them instead of managing around them: nothing to plan, nothing
to prioritize, nothing to fall behind on, nothing scored.

A struck task stays visible in its block instead of disappearing: a
small, precious hit of "I did that" in a context where it does not come
easily otherwise. Unfinished work does not carry over as a growing
backlog on the next day's list either; it returns to the reserve
instead, and it is up to me, the next day, to decide what goes on the
list according to whatever energy I actually have.

## What it is

Rature keeps one numbered list for the day. You add tasks one by one, in no
particular order, and strike them through as the day goes. Struck tasks stay
visible in a block at the top, as a trace of what got done. There is no
planning, no categories, no scoring, no encouragement. Rature is a support,
not a coach.

The method it reproduces:

- Tasks are dictated one at a time, in bulk, with no imposed order.
- Each task joins a numbered list, without comment.
- Striking a task bars it and moves it to a "Struck" block at the top.
- Deleting a task removes it without a visible trace. It is distinct from
  striking: an abandonment, not an achievement. The two actions are never
  merged.
- The list can be frozen to end the composition of the day while striking,
  renaming and reordering stay possible.

## Screenshots

![The Day view](data/screenshots/day.png)
![The Tomorrow view](data/screenshots/tomorrow.png)
![The Reserve view](data/screenshots/reserve.png)
![The Recurring view](data/screenshots/recurring.png)
![The Archives window](data/screenshots/archives.png)
![The Statistics window](data/screenshots/statistics.png)

## Features

- **Day view** — add, strike, unstrike, rename in place, delete, reorder by
  drag-and-drop, freeze the list. `Shift+Enter` logs a task already struck.
- **Tomorrow** — prepare the next day's list the evening before. Day tasks
  and reserve items move there from their row menu or by drag-and-drop;
  the list enters the day when the next day starts, after the recurring
  tasks. Prepared tasks get their numbers only then.
- **Reserve** — an undated list you draw from in the morning, reordered by
  drag-and-drop; unfinished day tasks return to it at the day rollover, or
  right away with the arrow at the start of a Day view row.
- **Recurring** — task templates tied to weekdays, every week or every two
  weeks, injected automatically each new day.
- **Priority** — a single marker on a task or a reserve item. It never
  changes the order or the numbers.
- **Archives window** — every past day, read-only, with a search over task
  text.
- **Statistics window** — a plain table of counts per archived day, no
  chart and no judgement.
- **Data folder** — keep the data in a folder of your choice, such as one
  a sync tool shares between computers (see below).
- **Undo the last deletion**, **copy a day as plain text**, keyboard
  shortcuts with a help window, a full French translation, and
  Spanish, German, Brazilian Portuguese, Russian and Esperanto machine
  translations.

## Installing

From the self-hosted Flatpak repository, with automatic updates:

```
flatpak remote-add --if-not-exists rature \
  https://vertours.github.io/Rature/io.github.vertours.Rature.flatpakrepo
flatpak install rature io.github.vertours.Rature
```

A standalone `.flatpak` bundle is attached to each
[release](https://github.com/VertOurs/Rature/releases) for a one-off
install without adding the repository.

AUR, COPR and Mageia packages are prepared (`build-aux/`) but not yet
submitted. Flathub is deliberately not a target
([`docs/adr/0001-reject-flathub.md`](docs/adr/0001-reject-flathub.md)).

## Using Rature on several computers

Rature syncs nothing itself: no account, no server, no network. It keeps
its data in one folder, and a tool that copies whole files between
computers can share that folder. Rature is tested with
[Syncthing](https://syncthing.net/) and with [pCloud](https://www.pcloud.com/)
through its **Sync** feature, which keeps a real local folder. Do not use the
virtual drive `~/pCloudDrive`. Any tool that copies whole files should work,
but only the conflict copies of these two are recognized.

On the first computer, the one that already holds your data:

1. Share an empty folder with your sync tool, for example `~/Sync/rature`.
   With pCloud, add it as a sync pair in the **Sync** tab.
2. In Rature, open **Data Folder…** in the main menu, choose **Choose a
   Folder…** and pick that folder.
3. Confirm **Copy Data Here**. Your data, and your archives, are copied
   into it.

On each other computer:

1. Share the same folder on this computer (in Syncthing, accept it; in
   pCloud, add the same sync pair) and **wait until its first sync has
   finished**: `data.json` must be in the folder before you go on. A
   folder still empty at this point would start this computer on an
   empty day.
2. In Rature, choose the same folder through **Data Folder…**, then
   **Use This Folder**. If this computer already had data, its data file
   is copied under a dated name and left where it was, never deleted, and
   its archives stay in its previous folder.

Keep the temporary files a crash may leave behind on the computer where it
happened. With Syncthing, add this line to the folder's `.stignore`. With
pCloud, add it to the list of excluded files in pCloud's settings, on each
computer: that setting stays on the computer where it is made.

```
.*.tmp
```

Rature reads the data again before every change, and every 5 seconds while
its window is open, and merges what another computer wrote with what it
holds, task by task: the most recent change to each one wins, and a
change the sync tool overwrote comes back, even one made while Rature was
closed. The design is in
[ADR 0010](docs/adr/0010-merge-across-devices.md). When both computers
change the data before the sync tool has carried it across, a tool that
keeps both versions creates a conflict copy, and Rature shows a banner
until you remove it; it never reads, merges or deletes a conflict copy.
Which folder is used stays a setting of each computer: it never travels
with the data ([ADR 0009](docs/adr/0009-sync-through-a-chosen-folder.md)).

### Filen

[Filen](https://filen.io/) keeps a real local folder too, and creates no
conflict copy: the merge above is what keeps both computers' changes. Its
desktop client does not start by itself on Linux, and a sync tool that is
not running syncs nothing. [`contrib/filen/`](contrib/filen/README.md)
holds an optional script that installs Filen if it is missing and starts
it hidden at login, and a NixOS module that does the same.

## Status

Version 2 is complete, in daily use, and updates itself from the repository
above. Version 3 is under way; [CHANGELOG.md](CHANGELOG.md) lists every release.

## Engineering

- **Business logic apart from the interface.** `core/` never imports GTK,
  and a test fails if it does
  ([ADR 0002](docs/adr/0002-core-ui-separation.md)). It is type-checked
  with `mypy --strict` and covered at 100%, branches included.
- **Interface tested on real widgets.** The UI tests drive the installed
  application under `gtk4-broadwayd`, inside the GNOME SDK it ships on,
  with any GTK critical failing the run.
- **Data that survives a crash.** One JSON file, written atomically: temp
  file, `fsync`, rename, then `fsync` of the folder
  ([ADR 0003](docs/adr/0003-single-json-file.md)).
- **A versioned format.** Each migration is tested on crafted files, the
  data file is backed up before one runs, and a file written by a newer
  version is refused rather than overwritten.
- **Signed releases.** The Flatpak repository and every release tag are
  GPG-signed, and every commit on `main` since the first pull request
  carries a verified signature.
- **A pinned CI.** Actions by commit hash and development tools by exact
  version, both bumped by Dependabot; the container image by digest,
  bumped by hand.

Built with AI assistance (Claude Code); I write the specification,
review every change, and merge it.

Design decisions are recorded in [`docs/adr/`](docs/adr/); the roadmap
lives under `docs/internal/` (in French). The architecture is
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Building from source

Requires Meson, GTK 4, libadwaita, GLib and the gettext tools, and Python
3.13 or newer.

```
meson setup build
meson compile -C build
meson install -C build
```

Run the checks:

```
meson test -C build
pip install --group dev   # pip 25.1 or newer
pytest --cov
```

The full list, lint and UI tests included, is in
[CONTRIBUTING.md](CONTRIBUTING.md).

### Flatpak

```
flatpak-builder --user --install --force-clean build-flatpak \
  build-aux/flatpak/io.github.vertours.Rature.yml
flatpak run io.github.vertours.Rature
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Sponsoring

If Rature is useful to you, sponsoring is welcome through the "Sponsor"
button at the top of this repository, or directly on
[GitHub Sponsors](https://github.com/sponsors/VertOurs). Entirely
optional: the app, its updates and its packages stay free regardless.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
