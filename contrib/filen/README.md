# Filen at login

An optional helper for people who sync their Rature folder with
[Filen](https://filen.io/). Rature itself syncs nothing: it merges what
the sync tool brings
([ADR 0010](../../docs/adr/0010-merge-across-devices.md)), so the sync
tool has to be running. On Linux, Filen's own "launch at startup" setting
does nothing, and a Filen that was not started syncs nothing.

- `setup-filen.sh` installs the Filen desktop client if it is missing and
  starts it hidden at login.
- `filen.nix` does the same on NixOS, as a module.

Neither is part of the application: the Flatpak does not ship them.

## The script

```bash
./setup-filen.sh
```

It needs `bash` 4 or later, `curl`, and the GNU core utilities with
`find`, `grep`, `sed` and `awk`. Run it as yourself, never with `sudo`:
it asks for administrator rights itself when it installs a package.

A Filen that is already installed is reused: the official package, a
`filen-desktop` or `Filen` command on the `PATH` (the AUR, a Nix
profile), a Snap, or an executable AppImage named `Filen*.AppImage` kept
in your home folder, up to six folders deep. A Flatpak is not looked for.
Otherwise the script downloads Filen from its official release feed:

| Distribution | What is installed |
|---|---|
| Fedora, RHEL and derivatives, with `dnf` | the official `.rpm` |
| Immutable Fedora (Silverblue, Kinoite, Bazzite) | the AppImage |
| Debian, Ubuntu and derivatives, with `apt` | the official `.deb` |
| NixOS | nothing: use the module below |
| Any other distribution | the AppImage |

Then it writes an autostart file that starts Filen with `--hidden`, the
option Filen itself uses to start without a window. Running the script
again changes nothing.

| Option | Effect |
|---|---|
| `--appimage` | install the AppImage, which needs no administrator rights |
| `--uninstall` | remove what the script wrote |
| `--help` | show the usage and the exit statuses |
| `--version` | show the version of the script |

### What it writes

- `~/.config/autostart/setup-filen.desktop`, the autostart file. It
  carries the key `X-Setup-Filen-Managed=true`.
- `~/.local/share/setup-filen/Filen.AppImage`, when it installs the
  AppImage. It is started with `APPIMAGE_EXTRACT_AND_RUN=1`, so FUSE is
  not needed.

`XDG_CONFIG_HOME` and `XDG_DATA_HOME` are respected.

The script only rewrites or removes an autostart file that carries its
key. When another autostart file already starts Filen, it still installs
Filen if it is missing, reports that file, leaves it as it is, and writes
none of its own: remove the other file and run the script again to let
it take over.

`--uninstall` removes the two files above, and nothing else: not an
AppImage it found elsewhere and reused, and not a system package. For the
official `.rpm` or `.deb` it prints the command that removes it.

### What it checks

- Every download is compared with the sha512 the release feed publishes
  for it, over HTTPS. On a mismatch nothing is installed. This catches a
  damaged download; the checksum comes from the same server as the file,
  so it is not a signature.
- If administrator rights are refused, the script stops. If the package
  manager refuses the package, it falls back to the AppImage and says so.

### Exit status

| Status | Meaning |
|---|---|
| 0 | done, or nothing to do |
| 1 | unexpected failure |
| 2 | unknown option |
| 3 | run as root or with `sudo` |
| 4 | the Filen release feed cannot be reached or read, or a download failed |
| 5 | a download does not match the checksum of the feed |
| 6 | administrator rights refused or unavailable |
| 7 | unsupported processor architecture |

### Known limits

- Since Ubuntu 23.10, AppArmor can restrict unprivileged user namespaces,
  which the sandbox of an AppImage built on Electron relies on. Where it
  does, the Filen AppImage may refuse to start: prefer the `.deb`, which
  the script installs by default on Ubuntu.
- The script supports `x86_64` and `aarch64` only.
- The script does not start Filen. Filen starts at your next login; to
  sync right away, start it once yourself.

## The NixOS module

Copy `filen.nix` beside your configuration and import it:

```nix
imports = [ ./filen.nix ];
```

It takes no options. It installs `filen-desktop` from nixpkgs and an
autostart file in `/etc/xdg/autostart` that starts it with `--hidden`,
for every user. The script never changes a Nix configuration.

Filen is written for Electron 43. From NixOS 26.11, nixpkgs builds it
with a newer Electron, which no longer has a function Filen calls at
startup, and Filen stops at once. The module then builds it with the
prebuilt Electron 43 (`electron_43-bin`).

## Tests

[`tests/repo/test_contrib_filen.py`](../../tests/repo/test_contrib_filen.py) runs
the script in a sandbox: a made-up
home folder and distribution, and stand-ins for `curl`, `sudo`, `dnf` and
`apt-get`. Nothing is installed and no network is reached. The same file
runs `shellcheck` and `shfmt` on this folder. The module is not evaluated
by the tests.
