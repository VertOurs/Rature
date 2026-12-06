# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Filen setup script (contrib/filen/setup-filen.sh), in a sandbox.

Each test gives the script a made-up computer: a home folder, a folder
that stands for "/" (SETUP_FILEN_SYSROOT) with its /etc/os-release, and a
closed PATH. That PATH holds links to the few real tools the script needs
and stand-ins for id, uname, curl, sudo, dnf and apt-get, so nothing is
installed, no network is reached, and a Filen installed on the computer
that runs the tests stays out of sight.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

CONTRIB = Path(__file__).parent.parent / "contrib"
SCRIPT = CONTRIB / "filen" / "setup-filen.sh"
MARK = "X-Setup-Filen-Managed=true"

# The real tools the script may call, linked into the closed PATH.
TOOLS = (
    "awk",
    "base64",
    "basename",
    "cat",
    "chmod",
    "cp",
    "cut",
    "dirname",
    "find",
    "grep",
    "head",
    "mkdir",
    "mktemp",
    "mv",
    "od",
    "rm",
    "rmdir",
    "sed",
    "sha512sum",
    "sort",
    "tr",
)

# The files of the release feed, per manifest.
FEED = {
    "latest-linux.yml": (
        "Filen_linux_x86_64.AppImage",
        "Filen_linux_amd64.deb",
        "Filen_linux_x86_64.rpm",
    ),
    "latest-linux-arm64.yml": (
        "Filen_linux_arm64.AppImage",
        "Filen_linux_arm64.deb",
        "Filen_linux_aarch64.rpm",
    ),
}

FAKE_ID = """#!/bin/sh
cat "$SANDBOX/uid"
"""

FAKE_UNAME = """#!/bin/sh
cat "$SANDBOX/machine"
"""

# Serves the files of $SANDBOX/feed, whatever the host of the address.
FAKE_CURL = """#!/bin/sh
output=
for argument in "$@"; do
  if [ "$previous" = --output ]; then
    output=$argument
  fi
  previous=$argument
  url=$argument
done
echo "curl $url" >>"$SANDBOX/calls"
echo "$*" >>"$SANDBOX/curl-arguments"
if [ -e "$SANDBOX/offline" ]; then
  echo "curl: (6) Could not resolve host" >&2
  exit 6
fi
cp "$SANDBOX/feed/$(basename "$url")" "$output"
"""

FAKE_SUDO = """#!/bin/sh
echo "sudo $*" >>"$SANDBOX/calls"
if [ -e "$SANDBOX/sudo-refuses" ]; then
  echo "sudo: a password is required" >&2
  exit 1
fi
if [ "$1" = -v ]; then
  exit 0
fi
exec "$@"
"""

# dnf and apt-get: "install" the package as the real one does, a binary in
# /opt/Filen and its link in /usr/bin.
FAKE_PACKAGE_MANAGER = """#!/bin/sh
echo "$(basename "$0") $*" >>"$SANDBOX/calls"
if [ -e "$SANDBOX/package-refused" ]; then
  echo "Error: nothing provides a dependency" >&2
  exit 1
fi
if [ -e "$SANDBOX/package-does-nothing" ]; then
  exit 0
fi
# apt reads the package as an unprivileged user of its own.
for last in "$@"; do :; done
find "$(dirname "$last")" -maxdepth 0 -perm -o+rx >>"$SANDBOX/readable-by-others"
root=$SETUP_FILEN_SYSROOT
mkdir -p "$root/opt/Filen" "$root/usr/bin"
for target in "$root/opt/Filen/Filen" "$root/usr/bin/Filen"; do
  echo "#!/bin/sh" >"$target"
  chmod +x "$target"
done
"""

FAKE_FILEN = "#!/bin/sh\n"


@dataclass
class Run:
    status: int
    out: str
    err: str


@dataclass
class Computer:
    """A made-up computer the script runs on."""

    root: Path

    def __post_init__(self) -> None:
        self.home = self.root / "home"
        self.sysroot = self.root / "sysroot"
        self.sandbox = self.root / "sandbox"
        self.bin = self.root / "bin"
        self.feed = self.sandbox / "feed"
        for folder in (self.home, self.sysroot / "etc", self.bin, self.feed):
            folder.mkdir(parents=True)
        for tool in TOOLS:
            # The system's own tool first: a shell may put a wrapper
            # ahead of it on the PATH.
            real = shutil.which(tool, path="/usr/bin:/bin") or shutil.which(tool)
            assert real is not None, tool
            (self.bin / tool).symlink_to(real)
        self.command("id", FAKE_ID)
        self.command("uname", FAKE_UNAME)
        self.command("curl", FAKE_CURL)
        self.command("sudo", FAKE_SUDO)
        (self.sandbox / "uid").write_text("1000\n")
        (self.sandbox / "machine").write_text("x86_64\n")
        (self.sandbox / "calls").write_text("")
        for manifest, names in FEED.items():
            lines = ["version: 3.0.55", "files:"]
            for name in names:
                content = f"the bytes of {name}\n".encode()
                (self.feed / name).write_bytes(content)
                lines += [
                    f"  - url: {name}",
                    f"    sha512: {_sha512(content)}",
                    f"    size: {len(content)}",
                ]
            # As electron-builder writes it: the first file again, alone.
            first = (self.feed / names[0]).read_bytes()
            lines += [
                f"path: {names[0]}",
                f"sha512: {_sha512(first)}",
                "releaseDate: '2026-11-24T21:43:01.393Z'",
            ]
            (self.feed / manifest).write_text("\n".join(lines) + "\n")

    # What the computer is.

    def command(self, name: str, text: str) -> Path:
        path = self.bin / name
        path.write_text(text)
        path.chmod(0o755)
        return path

    def distribution(self, name: str, like: str = "") -> None:
        text = f"NAME=Made-up\nID={name}\n"
        if like:
            text += f'ID_LIKE="{like}"\n'
        (self.sysroot / "etc" / "os-release").write_text(text)

    def fedora(self) -> None:
        self.distribution("fedora")
        self.command("dnf", FAKE_PACKAGE_MANAGER)

    def ubuntu(self) -> None:
        self.distribution("ubuntu", "debian")
        self.command("apt-get", FAKE_PACKAGE_MANAGER)

    def flag(self, name: str) -> None:
        (self.sandbox / name).write_text("")

    # What the script finds and leaves.

    @property
    def autostart_dir(self) -> Path:
        return self.home / ".config" / "autostart"

    @property
    def autostart(self) -> Path:
        return self.autostart_dir / "setup-filen.desktop"

    @property
    def appimage(self) -> Path:
        return self.home / ".local" / "share" / "setup-filen" / "Filen.AppImage"

    @property
    def package_installed(self) -> bool:
        return (self.sysroot / "opt" / "Filen" / "Filen").exists()

    @property
    def calls(self) -> list[str]:
        return (self.sandbox / "calls").read_text().splitlines()

    def exec_line(self) -> str:
        lines = self.autostart.read_text().splitlines()
        (line,) = [line for line in lines if line.startswith("Exec=")]
        return line.removeprefix("Exec=")

    def foreign_autostart(self, name: str = "filen.desktop") -> Path:
        self.autostart_dir.mkdir(parents=True, exist_ok=True)
        path = self.autostart_dir / name
        path.write_text(
            "[Desktop Entry]\nType=Application\nName=Filen\n"
            "Exec=/opt/Filen/Filen --hidden\n"
        )
        return path

    def files_written(self) -> list[str]:
        """Every file under the home folder, as relative paths."""
        return sorted(
            path.relative_to(self.home).as_posix()
            for path in self.home.rglob("*")
            if not path.is_dir()
        )

    def run(self, *args: str, **changes: str | None) -> Run:
        """Run the script; ``changes`` set a variable, or unset it with None."""
        bash = shutil.which("bash")
        assert bash is not None
        env: dict[str, str | None] = {
            "PATH": str(self.bin),
            "HOME": str(self.home),
            "SETUP_FILEN_SYSROOT": str(self.sysroot),
            "SANDBOX": str(self.sandbox),
            "TMPDIR": str(self.sandbox),
            **changes,
        }
        done = subprocess.run(
            [bash, str(SCRIPT), *args],
            env={name: value for name, value in env.items() if value is not None},
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        return Run(done.returncode, done.stdout, done.stderr)


def _sha512(content: bytes) -> str:
    return base64.b64encode(hashlib.sha512(content).digest()).decode()


@pytest.fixture
def computer(tmp_path: Path) -> Computer:
    return Computer(tmp_path)


# The fifteen cases of the prototype (docs/internal/CADRAGE-FILEN.md).


def test_01_a_fresh_fedora_gets_the_rpm_and_an_autostart_file(
    computer: Computer,
) -> None:
    computer.fedora()

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.package_installed
    (install,) = [call for call in computer.calls if call.startswith("dnf")]
    assert install.startswith("dnf install -y ")
    assert install.endswith("/Filen_linux_x86_64.rpm")
    assert computer.exec_line() == '"/usr/bin/Filen" --hidden'
    assert MARK in computer.autostart.read_text().splitlines()
    assert computer.files_written() == [".config/autostart/setup-filen.desktop"]


def test_02_on_fedora_a_refused_sudo_stops_without_falling_back(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.flag("sudo-refuses")

    run = computer.run()

    assert run.status == 6
    assert "administrator rights were refused" in run.err
    assert not computer.package_installed
    assert computer.files_written() == []


def test_03_on_fedora_an_unreachable_feed_is_reported_and_nothing_is_installed(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.flag("offline")

    run = computer.run()

    assert run.status == 4
    assert "cannot reach the Filen release feed" in run.err
    assert not any(call.startswith(("sudo", "dnf")) for call in computer.calls)
    assert computer.files_written() == []


def test_04_on_fedora_a_damaged_download_is_refused(computer: Computer) -> None:
    computer.fedora()
    (computer.feed / "Filen_linux_x86_64.rpm").write_bytes(b"half a pack")

    run = computer.run()

    assert run.status == 5
    assert "does not match the checksum" in run.err
    assert not any(call.startswith(("sudo", "dnf")) for call in computer.calls)
    assert not computer.package_installed
    assert computer.files_written() == []


def test_05_run_with_sudo_it_refuses_to_do_anything(computer: Computer) -> None:
    computer.fedora()
    (computer.sandbox / "uid").write_text("0\n")

    run = computer.run()

    assert run.status == 3
    assert "do not run this script as root or with sudo" in run.err
    assert computer.calls == []
    assert computer.files_written() == []


def test_06_on_fedora_the_appimage_option_needs_no_administrator_rights(
    computer: Computer,
) -> None:
    computer.fedora()

    run = computer.run("--appimage")

    assert run.status == 0, run.err
    assert (
        computer.appimage.read_bytes() == b"the bytes of Filen_linux_x86_64.AppImage\n"
    )
    assert computer.appimage.stat().st_mode & 0o100
    assert not any(call.startswith(("sudo", "dnf")) for call in computer.calls)
    assert computer.exec_line() == (
        f'env APPIMAGE_EXTRACT_AND_RUN=1 "{computer.appimage}" --hidden'
    )
    assert computer.files_written() == [
        ".config/autostart/setup-filen.desktop",
        ".local/share/setup-filen/Filen.AppImage",
    ]


def test_07_an_unknown_option_shows_the_usage_and_fails(computer: Computer) -> None:
    computer.fedora()

    run = computer.run("--frobnicate")

    assert run.status == 2
    assert "unknown option: --frobnicate" in run.err
    assert "Usage: setup-filen.sh" in run.err
    assert run.out == ""
    assert computer.calls == []


def test_08_ubuntu_gets_the_deb(computer: Computer) -> None:
    computer.ubuntu()

    run = computer.run()

    assert run.status == 0, run.err
    (install,) = [call for call in computer.calls if call.startswith("apt-get")]
    assert install.startswith("apt-get install -y ")
    assert install.endswith("/Filen_linux_amd64.deb")
    assert computer.exec_line() == '"/usr/bin/Filen" --hidden'


def test_09_mint_gets_the_deb_as_an_ubuntu_derivative(computer: Computer) -> None:
    computer.distribution("linuxmint", "ubuntu debian")
    computer.command("apt-get", FAKE_PACKAGE_MANAGER)

    run = computer.run()

    assert run.status == 0, run.err
    assert any(call.endswith("/Filen_linux_amd64.deb") for call in computer.calls)
    assert computer.package_installed


def test_10_a_fresh_aerynos_gets_the_appimage(computer: Computer) -> None:
    computer.distribution("aerynos")

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()
    assert not any(call.startswith("sudo") for call in computer.calls)
    assert computer.exec_line().startswith("env APPIMAGE_EXTRACT_AND_RUN=1 ")


def test_11_on_aerynos_an_appimage_kept_elsewhere_is_reused(
    computer: Computer,
) -> None:
    computer.distribution("aerynos")
    kept = computer.home / "Apps" / "Filen_linux_x86_64.AppImage"
    kept.parent.mkdir()
    kept.write_bytes(b"an earlier download")
    kept.chmod(0o755)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.calls == []
    assert not computer.appimage.exists()
    assert computer.exec_line() == f'env APPIMAGE_EXTRACT_AND_RUN=1 "{kept}" --hidden'


def test_12_on_arch_the_filen_of_the_aur_is_reused(computer: Computer) -> None:
    computer.distribution("arch")
    installed = computer.command("filen-desktop", FAKE_FILEN)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.calls == []
    assert computer.exec_line() == f'"{installed}" --hidden'


def test_13_on_fedora_another_autostart_file_is_reported_and_left_alone(
    computer: Computer,
) -> None:
    computer.fedora()
    foreign = computer.foreign_autostart()
    before = foreign.read_bytes()

    run = computer.run()

    assert run.status == 0
    assert "another autostart file already starts Filen" in run.err
    assert str(foreign) in run.err
    assert foreign.read_bytes() == before
    assert not computer.autostart.exists()
    assert computer.package_installed


def test_14_on_nixos_nothing_is_written_and_the_leftovers_are_reported(
    computer: Computer,
) -> None:
    computer.distribution("nixos")
    foreign = computer.foreign_autostart()
    profile = computer.home / ".nix-profile" / "bin" / "filen-desktop"
    profile.parent.mkdir(parents=True)
    profile.write_text(FAKE_FILEN)
    profile.chmod(0o755)
    before = computer.files_written()
    content = foreign.read_bytes()

    run = computer.run()

    assert run.status == 0
    assert "contrib/filen/filen.nix" in run.out
    assert str(foreign) in run.err
    assert computer.calls == []
    assert computer.files_written() == before
    assert foreign.read_bytes() == content


def test_15_run_again_on_an_installed_fedora_it_changes_nothing(
    computer: Computer,
) -> None:
    computer.fedora()
    assert computer.run().status == 0
    written = computer.autostart.read_bytes()
    calls = computer.calls

    run = computer.run()

    assert run.status == 0, run.err
    assert "Filen is already installed: /usr/bin/Filen" in run.out
    assert "Filen already starts at login" in run.out
    assert computer.autostart.read_bytes() == written
    assert computer.calls == calls


def test_run_again_on_an_installed_appimage_it_changes_nothing(
    computer: Computer,
) -> None:
    # The data folder outside the home folder: the AppImage is found as the
    # one the script stored, not by the search of the home folder.
    computer.distribution("aerynos")
    data = computer.root / "data"
    assert computer.run(XDG_DATA_HOME=str(data)).status == 0
    written = computer.autostart.read_bytes()
    calls = computer.calls

    run = computer.run(XDG_DATA_HOME=str(data))

    assert run.status == 0, run.err
    assert f"Filen is already installed: {data}/setup-filen/Filen.AppImage" in run.out
    assert computer.autostart.read_bytes() == written
    assert computer.calls == calls


# The checksum of the feed.


def test_a_wrong_sha512_in_the_feed_refuses_the_download(computer: Computer) -> None:
    computer.distribution("aerynos")
    manifest = computer.feed / "latest-linux.yml"
    wrong = _sha512(b"another file altogether")
    right = _sha512(b"the bytes of Filen_linux_x86_64.AppImage\n")
    manifest.write_text(manifest.read_text().replace(right, wrong))

    run = computer.run()

    assert run.status == 5
    assert "Nothing was installed" in run.err
    assert computer.files_written() == []


@pytest.mark.parametrize("sha512", ["not base64 at all!", "c2hvcnQ="])
def test_a_feed_without_a_usable_sha512_is_refused(
    computer: Computer, sha512: str
) -> None:
    computer.distribution("aerynos")
    manifest = computer.feed / "latest-linux.yml"
    right = _sha512(b"the bytes of Filen_linux_x86_64.AppImage\n")
    manifest.write_text(manifest.read_text().replace(right, sha512))

    run = computer.run()

    assert run.status == 4
    assert "gives no sha512 for Filen_linux_x86_64.AppImage" in run.err
    assert computer.calls == [
        "curl https://cdn.filen.io/@filen/desktop/release/latest/latest-linux.yml"
    ]
    assert computer.files_written() == []


def test_a_file_the_feed_does_not_list_is_refused(computer: Computer) -> None:
    computer.fedora()
    manifest = computer.feed / "latest-linux.yml"
    manifest.write_text(manifest.read_text().replace("x86_64.rpm", "x86_64.rpm.old"))

    run = computer.run()

    assert run.status == 4
    assert "gives no sha512 for Filen_linux_x86_64.rpm" in run.err
    assert len(computer.calls) == 1
    assert not computer.package_installed


def test_the_feed_is_read_over_https_before_any_download(computer: Computer) -> None:
    computer.distribution("aerynos")

    assert computer.run().status == 0

    feed = "https://cdn.filen.io/@filen/desktop/release/latest"
    assert computer.calls == [
        f"curl {feed}/latest-linux.yml",
        f"curl {feed}/Filen_linux_x86_64.AppImage",
    ]


def test_a_download_that_fails_midway_is_reported(computer: Computer) -> None:
    computer.distribution("aerynos")
    (computer.feed / "Filen_linux_x86_64.AppImage").unlink()

    run = computer.run()

    assert run.status == 4
    assert "the download of Filen_linux_x86_64.AppImage failed" in run.err
    assert computer.files_written() == []


# Uninstalling.


def test_uninstall_removes_the_appimage_and_the_autostart_file(
    computer: Computer,
) -> None:
    computer.distribution("aerynos")
    assert computer.run().status == 0

    run = computer.run("--uninstall")

    assert run.status == 0, run.err
    assert computer.files_written() == []
    assert not computer.appimage.parent.exists()


def test_uninstall_keeps_an_appimage_the_script_did_not_store(
    computer: Computer,
) -> None:
    computer.distribution("aerynos")
    kept = computer.home / "Apps" / "Filen_linux_x86_64.AppImage"
    kept.parent.mkdir()
    kept.write_bytes(b"an earlier download")
    kept.chmod(0o755)
    assert computer.run().status == 0

    run = computer.run("--uninstall")

    assert run.status == 0, run.err
    assert computer.files_written() == ["Apps/Filen_linux_x86_64.AppImage"]
    assert kept.read_bytes() == b"an earlier download"


def test_uninstall_keeps_a_system_package_and_says_how_to_remove_it(
    computer: Computer,
) -> None:
    computer.fedora()
    assert computer.run().status == 0

    run = computer.run("--uninstall")

    assert run.status == 0, run.err
    assert not computer.autostart.exists()
    assert computer.package_installed
    assert "which this script does not remove" in run.out
    assert "sudo dnf remove" in run.out
    assert not any("remove" in call for call in computer.calls)


def test_uninstall_says_how_to_remove_a_deb(computer: Computer) -> None:
    computer.ubuntu()
    assert computer.run().status == 0

    run = computer.run("--uninstall")

    assert run.status == 0, run.err
    assert "sudo apt-get remove" in run.out
    assert computer.package_installed


def test_uninstall_names_no_command_without_a_known_package_manager(
    computer: Computer,
) -> None:
    computer.fedora()
    assert computer.run().status == 0
    (computer.bin / "dnf").unlink()

    run = computer.run("--uninstall")

    assert run.status == 0, run.err
    assert "Remove it with your package manager." in run.out


def test_uninstall_with_nothing_to_remove_says_so(computer: Computer) -> None:
    computer.fedora()

    run = computer.run("--uninstall")

    assert run.status == 0
    assert "Nothing to remove" in run.out
    assert computer.calls == []


def test_uninstall_can_be_followed_by_a_new_installation(computer: Computer) -> None:
    computer.distribution("aerynos")
    assert computer.run().status == 0
    assert computer.run("--uninstall").status == 0

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()
    assert computer.autostart.exists()


# A marked file against one that is not.


def test_a_marked_file_with_another_content_is_rewritten(computer: Computer) -> None:
    computer.fedora()
    assert computer.run().status == 0
    computer.autostart.write_text(f"[Desktop Entry]\nExec=/old/Filen\n{MARK}\n")

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.exec_line() == '"/usr/bin/Filen" --hidden'


def test_an_unmarked_file_under_the_name_the_script_uses_is_never_rewritten(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.autostart_dir.mkdir(parents=True)
    computer.autostart.write_text("[Desktop Entry]\nExec=/usr/bin/true\n")

    run = computer.run()

    assert run.status == 0
    assert "was not written by this script" in run.err
    assert computer.autostart.read_text() == "[Desktop Entry]\nExec=/usr/bin/true\n"


def test_an_unmarked_file_is_never_removed(computer: Computer) -> None:
    computer.fedora()
    foreign = computer.foreign_autostart()
    computer.autostart.write_text("[Desktop Entry]\nExec=/usr/bin/true\n")

    run = computer.run("--uninstall")

    assert run.status == 0
    assert "was not written by this script" in run.err
    assert foreign.exists()
    assert computer.autostart.exists()


def test_a_link_under_the_name_the_script_uses_is_never_followed(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.autostart_dir.mkdir(parents=True)
    target = computer.home / "elsewhere.desktop"
    target.write_text(f"[Desktop Entry]\n{MARK}\n")
    computer.autostart.symlink_to(target)

    install = computer.run()
    uninstall = computer.run("--uninstall")

    assert install.status == uninstall.status == 0
    assert target.read_text() == f"[Desktop Entry]\n{MARK}\n"
    assert computer.autostart.is_symlink()


def test_several_foreign_files_are_all_listed(computer: Computer) -> None:
    computer.fedora()
    first = computer.foreign_autostart("a.desktop")
    second = computer.foreign_autostart("b.desktop")
    computer.autostart_dir.joinpath("other.desktop").write_text("Exec=/usr/bin/true\n")

    run = computer.run()

    assert f"  {first}\n  {second}\n" in run.err
    assert "other.desktop" not in run.err


# Families.


@pytest.mark.parametrize("name", ["rhel", "centos", "rocky"])
def test_rhel_and_its_derivatives_get_the_rpm(computer: Computer, name: str) -> None:
    computer.distribution(name, "" if name == "rhel" else "rhel centos fedora")
    computer.command("dnf", FAKE_PACKAGE_MANAGER)

    run = computer.run()

    assert run.status == 0, run.err
    assert any(call.endswith("/Filen_linux_x86_64.rpm") for call in computer.calls)


def test_an_immutable_fedora_gets_the_appimage(computer: Computer) -> None:
    computer.fedora()
    (computer.sysroot / "run").mkdir()
    (computer.sysroot / "run" / "ostree-booted").write_text("")

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()
    assert not any(call.startswith(("sudo", "dnf")) for call in computer.calls)


@pytest.mark.parametrize("name", ["fedora", "debian"])
def test_a_known_family_without_its_package_manager_gets_the_appimage(
    computer: Computer, name: str
) -> None:
    computer.distribution(name)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()
    assert not any(call.startswith("sudo") for call in computer.calls)


def test_a_computer_without_os_release_gets_the_appimage(computer: Computer) -> None:
    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()


def test_debian_gets_the_deb(computer: Computer) -> None:
    computer.distribution("debian")
    computer.command("apt-get", FAKE_PACKAGE_MANAGER)

    run = computer.run()

    assert run.status == 0, run.err
    assert any(call.endswith("/Filen_linux_amd64.deb") for call in computer.calls)


def test_a_package_the_package_manager_refuses_falls_back_to_the_appimage(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.flag("package-refused")

    run = computer.run()

    assert run.status == 0, run.err
    assert "falling back to the AppImage" in run.err
    assert not computer.package_installed
    assert computer.appimage.exists()
    assert computer.exec_line().startswith("env APPIMAGE_EXTRACT_AND_RUN=1 ")


def test_a_package_manager_that_installs_nothing_falls_back_to_the_appimage(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.flag("package-does-nothing")

    run = computer.run()

    assert run.status == 0, run.err
    assert "falling back to the AppImage" in run.err
    assert str(computer.appimage) in computer.exec_line()


def test_the_package_is_handed_over_in_a_folder_others_can_read(
    computer: Computer,
) -> None:
    computer.ubuntu()

    computer.run()

    (folder,) = (computer.sandbox / "readable-by-others").read_text().splitlines()
    assert folder.startswith(str(computer.sandbox))


def test_curl_is_held_to_https(computer: Computer) -> None:
    computer.distribution("aerynos")

    computer.run()

    arguments = (computer.sandbox / "curl-arguments").read_text().splitlines()
    assert len(arguments) == 2
    assert all("--fail" in line and "--proto =https" in line for line in arguments)


def test_a_package_installed_without_its_usr_bin_link_is_started_from_opt(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.command(
        "dnf",
        FAKE_PACKAGE_MANAGER + 'rm "$SETUP_FILEN_SYSROOT/usr/bin/Filen"\n',
    )

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.exec_line() == '"/opt/Filen/Filen" --hidden'
    assert "Filen is already installed: /opt/Filen/Filen" in computer.run().out


def test_without_sudo_the_package_is_not_even_downloaded(computer: Computer) -> None:
    computer.fedora()
    (computer.bin / "sudo").unlink()

    run = computer.run()

    assert run.status == 6
    assert "--appimage" in run.err
    assert computer.calls == []


def test_without_curl_it_stops(computer: Computer) -> None:
    computer.fedora()
    (computer.bin / "curl").unlink()

    run = computer.run()

    assert run.status == 1
    assert "curl is needed" in run.err


# Processors.


@pytest.mark.parametrize(
    ("family", "package"),
    [
        ("fedora", "Filen_linux_aarch64.rpm"),
        ("ubuntu", "Filen_linux_arm64.deb"),
        ("aerynos", "Filen_linux_arm64.AppImage"),
    ],
)
def test_an_arm_computer_reads_its_own_manifest(
    computer: Computer, family: str, package: str
) -> None:
    (computer.sandbox / "machine").write_text("aarch64\n")
    if family == "fedora":
        computer.fedora()
    elif family == "ubuntu":
        computer.ubuntu()
    else:
        computer.distribution(family)

    run = computer.run()

    assert run.status == 0, run.err
    feed = "https://cdn.filen.io/@filen/desktop/release/latest"
    assert computer.calls[:2] == [
        f"curl {feed}/latest-linux-arm64.yml",
        f"curl {feed}/{package}",
    ]


def test_another_processor_is_refused(computer: Computer) -> None:
    computer.fedora()
    (computer.sandbox / "machine").write_text("riscv64\n")

    run = computer.run()

    assert run.status == 7
    assert "not published for riscv64" in run.err
    assert computer.files_written() == []


# A Filen that is already there.


def test_a_filen_from_a_snap_is_reused(computer: Computer) -> None:
    computer.ubuntu()
    snap = computer.sysroot / "snap" / "bin" / "filen-desktop"
    snap.parent.mkdir(parents=True)
    snap.write_text(FAKE_FILEN)
    snap.chmod(0o755)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.calls == []
    assert computer.exec_line() == '"/snap/bin/filen-desktop" --hidden'


def test_a_filen_in_the_nix_profile_of_another_distribution_is_reused(
    computer: Computer,
) -> None:
    computer.fedora()
    profile = computer.home / ".nix-profile" / "bin" / "filen-desktop"
    profile.parent.mkdir(parents=True)
    profile.write_text(FAKE_FILEN)
    profile.chmod(0o755)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.calls == []
    assert computer.exec_line() == f'"{profile}" --hidden'


def test_the_appimage_option_reuses_a_filen_already_installed(
    computer: Computer,
) -> None:
    computer.fedora()
    assert computer.run().status == 0

    run = computer.run("--appimage")

    assert run.status == 0, run.err
    assert not computer.appimage.exists()
    assert computer.exec_line() == '"/usr/bin/Filen" --hidden'


def test_the_command_line_client_is_not_taken_for_the_desktop_one(
    computer: Computer,
) -> None:
    computer.distribution("arch")
    computer.command("filen", FAKE_FILEN)

    run = computer.run()

    assert run.status == 0, run.err
    assert computer.appimage.exists()
    assert str(computer.appimage) in computer.exec_line()


@pytest.mark.parametrize(
    "where", ["Downloads", ".cache/somewhere", ".local/share/Trash"]
)
def test_an_appimage_that_cannot_run_or_sits_in_a_cache_is_not_reused(
    computer: Computer, where: str
) -> None:
    computer.distribution("aerynos")
    found = computer.home / where / "Filen_linux_x86_64.AppImage"
    found.parent.mkdir(parents=True)
    found.write_bytes(b"a download")
    found.chmod(0o644 if where == "Downloads" else 0o755)

    run = computer.run()

    assert run.status == 0, run.err
    assert str(computer.appimage) in computer.exec_line()


def test_among_several_appimages_the_first_by_path_is_reused(
    computer: Computer,
) -> None:
    computer.distribution("aerynos")
    for folder in ("zeta", "beta", "alpha", "gamma"):
        kept = computer.home / folder / "Filen.AppImage"
        kept.parent.mkdir()
        kept.write_bytes(b"an earlier download")
        kept.chmod(0o755)

    run = computer.run()

    assert run.status == 0, run.err
    assert f'"{computer.home}/alpha/Filen.AppImage"' in computer.exec_line()


def test_a_leftover_of_an_interrupted_download_is_cleared(
    computer: Computer,
) -> None:
    computer.distribution("arch")
    computer.command("filen-desktop", FAKE_FILEN)
    leftover = computer.appimage.with_name("Filen.AppImage.part")
    leftover.parent.mkdir(parents=True)
    leftover.write_bytes(b"half")

    run = computer.run()

    assert run.status == 0, run.err
    assert not leftover.exists()


def test_an_appimage_left_unfinished_is_downloaded_again(computer: Computer) -> None:
    computer.distribution("aerynos")
    computer.appimage.parent.mkdir(parents=True)
    computer.appimage.write_bytes(b"half")
    computer.appimage.with_name("Filen.AppImage.part").write_bytes(b"half")

    run = computer.run()

    assert run.status == 0, run.err
    assert (
        computer.appimage.read_bytes() == b"the bytes of Filen_linux_x86_64.AppImage\n"
    )
    assert computer.files_written() == [
        ".config/autostart/setup-filen.desktop",
        ".local/share/setup-filen/Filen.AppImage",
    ]


# The autostart file.


def test_the_autostart_file_is_a_desktop_entry_that_starts_filen_hidden(
    computer: Computer,
) -> None:
    computer.fedora()
    computer.run()

    assert computer.autostart.read_text() == (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Filen\n"
        "Comment=Start Filen hidden at login (written by setup-filen.sh)\n"
        'Exec="/usr/bin/Filen" --hidden\n'
        "Terminal=false\n"
        f"{MARK}\n"
    )


def test_a_path_with_special_characters_is_quoted_by_the_desktop_entry_rules(
    tmp_path: Path,
) -> None:
    # The backslash also reaches the temporary folder: sha512sum escapes its
    # output for such a name, and the download must still be accepted.
    computer = Computer(tmp_path / 'a "home" of 100% $USER `x` \\ here')
    computer.distribution("aerynos")

    run = computer.run()

    assert run.status == 0, run.err
    # Inside quotes, a backslash before " ` $ and \, then every backslash
    # doubled as in any string value, and % doubled as a field code.
    quoted = (
        str(computer.appimage)
        .replace("\\", "\\\\\\\\")
        .replace('"', '\\\\"')
        .replace("`", "\\\\`")
        .replace("$", "\\\\$")
        .replace("%", "%%")
    )
    assert computer.exec_line() == (
        f'env APPIMAGE_EXTRACT_AND_RUN=1 "{quoted}" --hidden'
    )


def test_the_xdg_folders_of_the_user_are_respected(computer: Computer) -> None:
    computer.distribution("aerynos")
    config, data = computer.home / "my-config", computer.home / "my-data"

    run = computer.run(XDG_CONFIG_HOME=str(config), XDG_DATA_HOME=str(data))

    assert run.status == 0, run.err
    assert (config / "autostart" / "setup-filen.desktop").exists()
    assert (data / "setup-filen" / "Filen.AppImage").exists()


@pytest.mark.parametrize("failure", ["none", "sudo-refuses", "package-refused"])
def test_nothing_is_left_in_the_temporary_folder(
    computer: Computer, failure: str
) -> None:
    computer.fedora()
    computer.flag(failure)
    before = {path.name for path in computer.sandbox.iterdir()}

    computer.run()

    logs = {"curl-arguments", "readable-by-others"}
    after = {path.name for path in computer.sandbox.iterdir()}
    assert after - before - logs == set()


def test_a_refused_download_leaves_nothing_in_the_temporary_folder(
    computer: Computer,
) -> None:
    computer.distribution("aerynos")
    (computer.feed / "Filen_linux_x86_64.AppImage").write_bytes(b"half")
    before = {path.name for path in computer.sandbox.iterdir()}

    assert computer.run().status == 5

    after = {path.name for path in computer.sandbox.iterdir()}
    assert after - before == {"curl-arguments"}


# Help and version.


def test_help_documents_the_options_and_every_exit_status(computer: Computer) -> None:
    run = computer.run("--help")

    assert run.status == 0
    assert run.err == ""
    for option in ("--appimage", "--uninstall", "--help", "--version"):
        assert option in run.out
    for status in range(8):
        assert f"\n  {status}  " in run.out
    assert computer.calls == []


def test_version_answers_even_as_root(computer: Computer) -> None:
    (computer.sandbox / "uid").write_text("0\n")

    run = computer.run("--version")

    assert run.status == 0
    assert run.out == "setup-filen.sh 1.0.0\n"


def test_an_unknown_option_wins_over_help(computer: Computer) -> None:
    assert computer.run("--help", "--frobnicate").status == 2


def test_without_a_home_folder_it_stops(computer: Computer) -> None:
    run = computer.run(HOME=None)

    assert run.status != 0
    assert "HOME is not set" in run.err
    assert computer.files_written() == []


# The files of contrib/.


def _tool(name: str) -> str:
    """A linter of the development group, installed beside the interpreter.

    A distribution building its package runs the tests without that group:
    there the check is skipped. On CI a missing linter is a failure.
    """
    beside = Path(sys.executable).parent / name
    found = str(beside) if beside.exists() else shutil.which(name)
    if found is None:
        assert "CI" not in os.environ, f"{name} is missing: pip install --group dev"
        pytest.skip(f"{name} is not installed (pip install --group dev)")
    return found


def _shell_scripts() -> list[Path]:
    return sorted(CONTRIB.rglob("*.sh"))


def test_contrib_has_shell_scripts_to_check() -> None:
    assert SCRIPT in _shell_scripts()


def test_shellcheck_finds_nothing_in_contrib() -> None:
    done = subprocess.run(
        [_tool("shellcheck"), *map(str, _shell_scripts())],
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stdout


def test_shfmt_would_change_nothing_in_contrib() -> None:
    done = subprocess.run(
        [_tool("shfmt"), "-i", "2", "-ci", "-d", *map(str, _shell_scripts())],
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stdout


def test_the_script_is_executable_and_carries_its_licence() -> None:
    assert SCRIPT.stat().st_mode & 0o111
    for path in (SCRIPT, SCRIPT.with_name("filen.nix")):
        head = path.read_text().splitlines()[:3]
        assert "# SPDX-License-Identifier: GPL-3.0-or-later" in head
        assert "# SPDX-FileCopyrightText: 2026 VertOurs" in head


def test_the_nixos_module_installs_filen_and_starts_it_hidden() -> None:
    # Not evaluated here (no Nix in the test environment): a guard on what
    # the module must say, the real check is manual.
    module = SCRIPT.with_name("filen.nix").read_text()

    assert "environment.systemPackages = [ filen ];" in module
    assert 'environment.etc."xdg/autostart/filen-desktop.desktop"' in module
    assert "Exec=${lib.getExe filen} --hidden" in module


def test_the_nixos_module_keeps_filen_on_the_electron_it_targets() -> None:
    # Electron 44 removed app.isUnityRunning(), which Filen calls at startup:
    # a newer Electron stops it at once, so the module pins Electron 43.
    module = SCRIPT.with_name("filen.nix").read_text()

    assert 'lib.versionAtLeast pkgs.electron.version "44"' in module
    assert "pkgs.filen-desktop.override { electron = pkgs.electron_43-bin; }" in module


# The documents.

README = SCRIPT.with_name("README.md")
ROOT = CONTRIB.parent
LINK = re.compile(r"\]\(([^)#]+)(?:#[^)]*)?\)")


def test_the_readme_documents_the_exit_statuses_of_the_help(
    computer: Computer,
) -> None:
    usage = computer.run("--help").out
    in_help = dict(re.findall(r"^  (\d)  (.+)$", usage, flags=re.MULTILINE))
    in_readme = dict(re.findall(r"^\| (\d) \| (.+) \|$", README.read_text(), re.M))

    assert len(in_help) == 8
    assert {k: v.replace("`", "") for k, v in in_readme.items()} == in_help


@pytest.mark.parametrize(
    "document", [README, ROOT / "README.md", ROOT / "docs" / "SYNCING.md"]
)
def test_no_relative_link_of_the_documents_is_dead(document: Path) -> None:
    links = [link for link in LINK.findall(document.read_text()) if "://" not in link]

    assert links
    for link in links:
        assert (document.parent / link).exists(), link


def test_the_syncing_page_points_at_the_helper() -> None:
    syncing = ROOT / "docs" / "SYNCING.md"

    assert "(../contrib/filen/README.md)" in syncing.read_text()


def test_meson_installs_nothing_from_contrib() -> None:
    build_files = [ROOT / "meson.build"]
    for folder in ("src", "data", "po"):
        build_files += (ROOT / folder).rglob("meson.build")

    assert len(build_files) > 3
    for build_file in build_files:
        assert "contrib/" not in build_file.read_text(), build_file
