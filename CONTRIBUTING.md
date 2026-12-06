# Contributing to Rature

This file is the single home of the repository conventions. The agent working
on this repo follows it too; `CLAUDE.md` only points here.

## Scope

Rature reproduces one specific daily-list method. Requests that add planning,
categories, priorities, scoring, reminders, or any commentary on the user's
behaviour are out of scope by design. Open an issue to discuss anything else
before writing code.

## Architecture

- `src/rature/core/` holds the business logic and never imports `gi`, GTK,
  Adwaita or Gdk. It stays testable without a display.
- `src/rature/ui/` holds everything GTK. Interfaces are `.ui` files loaded
  through `Gtk.Template`; widgets are not built in Python.
- Business logic never lives in `ui/`. A condition that decides product
  behaviour belongs in `core/`.
- `android/` holds the Android companion, written with Flet on the same
  `core`. Only `android/src/rature_android/view.py` imports Flet; the
  modules beside it are plain Python, tested like `core/`.

The rule and its rationale: `docs/adr/0002-core-ui-separation.md`.

## Development setup

The venv is only for ruff, pytest and meson; running the app is handled by
`-Dpython` below, not by the venv seeing system packages.

```
python3 -m venv .venv
. .venv/bin/activate
pip install --group dev
meson setup build
meson compile -C build
meson test -C build
```

The installed launcher runs under the interpreter Meson picks at setup time.
On a host where that interpreter has no PyGObject, point it at one that does:

```
meson setup build -Dpython=/usr/bin/python3
```

## Running from a local install

`meson install` needs `sudo` under the default `/usr/local` prefix. To
iterate on the interface, build into a prefix under the source tree instead,
so every `ninja install` is a normal user operation:

```
meson setup build --prefix="$PWD/build/install" -Dpython=/usr/bin/python3
meson compile -C build
meson install -C build
./build/install/bin/rature
```

Re-run the last two lines after every change. Delete `build/install` along
with `build/` to start over; neither is tracked by git.

Once the window reads `Gio.Settings` (milestone 3), the schema must resolve
through `XDG_DATA_DIRS`, or the process dies on launch with no catchable
exception and no useful message:

```
XDG_DATA_DIRS="$PWD/build/install/share:$XDG_DATA_DIRS" ./build/install/bin/rature
```

## Checks before a pull request

```
ruff check .
ruff format --check .
mypy
pytest
```

CI runs these plus a metadata-validation job and a Flatpak build.

The Android companion has its own checks, run from `android/` with Flet
installed (`ruff` already covers it from the root):

```
pip install --group android/pyproject.toml:build
cd android
mypy
pytest --cov
```

CI runs them in a workflow of its own, `android.yml`, which then builds a
test APK, attaches it to the run, and starts it on an emulator
(`android/smoke.py`). It starts only when a file it depends on changes:
`android/`, what `android/stage.py` copies, `po/`, the root
`pyproject.toml` or the workflow itself. It can also be started by hand.

## Code style

- No comment that paraphrases the code. If a comment states what a line
  does, fix the name or the structure instead.
- A comment is expected when it carries something the code cannot: the
  reason for a counter-intuitive choice (a local import, a system call, a
  library workaround), a reference to the spec as `SPECIFICATION.md §2.7.1`,
  or the temporary nature of an element and the milestone that replaces it.
- One-line docstrings for modules, classes and functions. Longer only when
  the why fits nowhere else.
- Every user-visible string goes through `_()` and is marked translatable in
  `.ui` files.
- English everywhere in the repository: names, comments, commit messages. The
  documents under `docs/internal/` are in French, deliberately.

## Commits

[Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/).

```
<type>(<optional scope>): <imperative description>

<optional body: the why, not the what>

<optional footer: BREAKING CHANGE, Closes #12>
```

| Type | Use for |
|---|---|
| `feat` | a user-visible feature |
| `fix` | a bug fix |
| `refactor` | a behaviour-preserving rewrite |
| `test` | adding or fixing tests |
| `docs` | documentation only |
| `build` | Meson, Flatpak, packaging, dependencies |
| `ci` | continuous integration |
| `i18n` | translatable strings and catalogues |
| `chore` | misc work with no effect on shipped code |
| `release` | the version bump and its CHANGELOG entry, nothing else |

- Imperative present, English, no leading capital, no trailing period, at
  most 72 characters in the description.
- One intent per commit. If the description needs an "and", it is probably
  two commits.
- The body explains why; the diff already shows what.
- `BREAKING CHANGE:` in the footer for any data-format or behaviour break.
- Scopes follow the tree: `core`, `ui`, `storage`, `i18n`, `flatpak`,
  `meson`, `android`.

```
feat(core): add reserve list with day promotion

fix(ui): keep task numbering stable after deletion

refactor(core): extract day rollover from session

    Rollover logic was tangled with persistence, which made it impossible
    to test without touching the filesystem.

feat(storage): switch to atomic writes

    BREAKING CHANGE: data file layout changed, see migrations.py
```

## Branches and merging

- One branch per task, prefixed with the commit type: `feat/`, `fix/`,
  `refactor/`, `build/`, `ci/`, `docs/`, `test/`, `chore/`, `release/`.
- Merge through a pull request, never a direct push to `main`.
- Squash merge only, one commit per pull request. Merge commits and rebase
  merge are disabled in the repository settings, so the rule is enforced by
  the tool, not by memory.
- History stays linear, no merge commits.
- Commits are GPG-signed, for the "Verified" badge on GitHub.

## Versioning

Semantic versioning. The increment that applies to a merge is called out at
merge time.

- `fix` alone: patch, `0.1.0` to `0.1.1`.
- `feat`: minor, `0.1.1` to `0.2.0`.
- `BREAKING CHANGE`: major.
- Before 1.0, a break takes a minor bump only.

Majors are milestone-driven here: what `0.9.x`, `1.0.0` and `2.0.0` mean
for this project, and which milestones they close, is defined in
`docs/internal/ROADMAP.md`, which prevails over the increment rules above.

## Releases

One tag per version, one CHANGELOG entry in the Keep a Changelog format,
never a release without green CI. Tag form: `v` followed by the version,
e.g. `v0.2.0`, matching the tag a GitHub release publishes under.

The AUR files in `build-aux/aur/` keep `sha256sums` at `SKIP`: a tag's
archive contains them, so they cannot hold its checksum. The release
workflow attaches completed copies to the release (`rature-aur.tar.gz`).
Bump `pkgver` in both files with the version, never the checksum.

## Interface

Follow the GNOME Human Interface Guidelines and keyboard accessibility. Every
frequent action has a shortcut.

## Translations

gettext, catalogues in `po/`, French first. Regenerate the template, merge
new strings, and check completeness with:

```
meson compile -C build rature-pot
meson compile -C build rature-update-po
msgfmt --statistics po/fr.po -o /dev/null
```

## Reference commands

Beyond the setup and pre-PR checks above:

```bash
# Coverage gate: 100% with branch coverage on every module that imports no
# gi (core/ plus the gi-free helpers), listed in pyproject.toml's
# [tool.coverage.run]. Enforced in CI.
pytest --cov

# UI tests (tests/ui/): real widgets under gtk4-broadwayd, inside the GNOME
# SDK (flatpak install flathub org.gnome.Sdk//51). Skipped by plain pytest.
flatpak run --share=network --filesystem="$PWD" --cwd="$PWD" \
  --command=bash org.gnome.Sdk//51 build-aux/ui-tests.sh

# Metadata (appstreamcli reads the source; desktop-file-validate needs the
# merged .desktop, present after `meson compile`)
appstreamcli validate data/io.github.vertours.Rature.metainfo.xml.in
desktop-file-validate build/data/io.github.vertours.Rature.desktop
flatpak run --command=flatpak-builder-lint org.flatpak.Builder \
  manifest build-aux/flatpak/io.github.vertours.Rature.yml
```

Building and running the Flatpak: see `README.md`.

## License

By contributing you agree that your contributions are licensed under
GPL-3.0-or-later.
