#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
#
# Install the Filen desktop client if it is missing, and start it hidden at
# login. Filen's own "launch at startup" setting does nothing on Linux, and a
# sync tool that is not running syncs nothing. See contrib/filen/README.md.
set -euo pipefail

readonly VERSION=1.0.0
readonly PROGRAM=setup-filen.sh
readonly FEED=https://cdn.filen.io/@filen/desktop/release/latest
# The key that marks the files this script wrote. It never rewrites or
# removes a file without it.
readonly MARK=X-Setup-Filen-Managed
readonly AUTOSTART_NAME=setup-filen.desktop

readonly EXIT_FAILURE=1
readonly EXIT_USAGE=2
readonly EXIT_ROOT=3
readonly EXIT_FEED=4
readonly EXIT_CHECKSUM=5
readonly EXIT_SUDO=6
readonly EXIT_ARCH=7

# For the tests only: a folder that stands for "/", so that they can give
# the script another /etc/os-release and another /opt.
readonly SYSROOT=${SETUP_FILEN_SYSROOT:-}

autostart_dir=${XDG_CONFIG_HOME:-$HOME/.config}/autostart
autostart_file=$autostart_dir/$AUTOSTART_NAME
appimage_dir=${XDG_DATA_HOME:-$HOME/.local/share}/setup-filen
appimage_file=$appimage_dir/Filen.AppImage
work=

usage() {
  cat <<EOF
Usage: $PROGRAM [--appimage] [--uninstall] [--help] [--version]

Install the Filen desktop client if it is missing, and start it hidden at
login. A Filen that is already installed is reused.

  --appimage   install the AppImage, which needs no administrator rights
  --uninstall  remove what this script wrote
  --help       show this help
  --version    show the version of this script

Without an option, Fedora and RHEL get the official .rpm, Debian and Ubuntu
the official .deb, and any other distribution the AppImage. On NixOS the
script installs nothing: import contrib/filen/filen.nix instead.

Exit status:
  0  done, or nothing to do
  $EXIT_FAILURE  unexpected failure
  $EXIT_USAGE  unknown option
  $EXIT_ROOT  run as root or with sudo
  $EXIT_FEED  the Filen release feed cannot be reached, or a download failed
  $EXIT_CHECKSUM  a download does not match the checksum of the feed
  $EXIT_SUDO  administrator rights refused or unavailable
  $EXIT_ARCH  unsupported processor architecture
EOF
}

info() {
  printf '%s\n' "$*"
}

warn() {
  printf '%s: warning: %s\n' "$PROGRAM" "$*" >&2
}

die() {
  local status=$1
  shift
  printf '%s: error: %s\n' "$PROGRAM" "$*" >&2
  exit "$status"
}

cleanup() {
  if [[ -n $work ]]; then
    rm -rf "$work"
  fi
}

# The value of a key of /etc/os-release, without its quotes.
os_release() {
  local file=$SYSROOT/etc/os-release
  [[ -r $file ]] || return 0
  sed -n "s/^$1=//p" "$file" | head -n 1 | tr -d "\"'"
}

# rpm, deb, appimage or nixos.
family() {
  local ids
  ids=" $(os_release ID) $(os_release ID_LIKE) "
  case $ids in
    *' nixos '*)
      echo nixos
      ;;
    *' fedora '* | *' rhel '*)
      if [[ -e $SYSROOT/run/ostree-booted ]] || ! command -v dnf >/dev/null; then
        echo appimage
      else
        echo rpm
      fi
      ;;
    *' debian '* | *' ubuntu '*)
      if command -v apt-get >/dev/null; then
        echo deb
      else
        echo appimage
      fi
      ;;
    *)
      echo appimage
      ;;
  esac
}

# The name of the file of the feed for a package format, and of the
# manifest that lists it, for this processor.
feed_names() {
  local format=$1 machine
  machine=$(uname -m)
  case $machine in
    x86_64)
      manifest=latest-linux.yml
      case $format in
        rpm) package=Filen_linux_x86_64.rpm ;;
        deb) package=Filen_linux_amd64.deb ;;
        *) package=Filen_linux_x86_64.AppImage ;;
      esac
      ;;
    aarch64 | arm64)
      manifest=latest-linux-arm64.yml
      case $format in
        rpm) package=Filen_linux_aarch64.rpm ;;
        deb) package=Filen_linux_arm64.deb ;;
        *) package=Filen_linux_arm64.AppImage ;;
      esac
      ;;
    *)
      die "$EXIT_ARCH" "Filen is not published for $machine processors."
      ;;
  esac
}

# The launcher of a Filen that is already there, or nothing. An AppImage is
# printed as its path, which ends in .AppImage.
existing_filen() {
  local candidate name
  for candidate in "$SYSROOT/usr/bin/Filen" "$SYSROOT/opt/Filen/Filen"; do
    if [[ -x $candidate ]]; then
      echo "${candidate#"$SYSROOT"}"
      return
    fi
  done
  # The AUR and nixpkgs call it filen-desktop; a Snap puts it in /snap/bin,
  # a Nix profile in ~/.nix-profile/bin, both on the PATH.
  for name in filen-desktop Filen filen; do
    if candidate=$(command -v "$name"); then
      echo "$candidate"
      return
    fi
  done
  for candidate in "$HOME/.nix-profile/bin/filen-desktop" "$SYSROOT"/snap/bin/filen*; do
    if [[ -x $candidate ]]; then
      echo "${candidate#"$SYSROOT"}"
      return
    fi
  done
  if [[ -f $appimage_file ]]; then
    echo "$appimage_file"
    return
  fi
  # An AppImage kept anywhere in the home folder, caches and bins aside.
  find "$HOME" -maxdepth 6 \
    \( -name .cache -o -name Trash -o -name node_modules \) -prune -o \
    -type f -iname 'filen*.appimage' -print 2>/dev/null | sort | head -n 1 ||
    true
}

# The autostart files this script did not write and that start Filen.
foreign_autostart_files() {
  local file
  [[ -d $autostart_dir ]] || return 0
  for file in "$autostart_dir"/*.desktop; do
    [[ -f $file ]] || continue
    if grep -q "^$MARK=" "$file"; then
      continue
    fi
    if grep -qi '^Exec=.*filen' "$file"; then
      echo "$file"
    fi
  done
}

# An argument of the Exec key of a desktop entry, quoted by its rules.
desktop_quote() {
  local argument=$1
  argument=${argument//\\/\\\\}
  argument=${argument//\"/\\\"}
  argument=${argument//\`/\\\`}
  argument=${argument//\$/\\\$}
  printf '"%s"' "${argument//%/%%}"
}

autostart_entry() {
  local launcher=$1 exec_line
  exec_line="$(desktop_quote "$launcher") --hidden"
  if [[ ${launcher,,} == *.appimage ]]; then
    # Extract and run: the AppImage then needs no FUSE.
    exec_line="env APPIMAGE_EXTRACT_AND_RUN=1 $exec_line"
  fi
  cat <<EOF
[Desktop Entry]
Type=Application
Name=Filen
Comment=Start Filen hidden at login (written by $PROGRAM)
Exec=$exec_line
Terminal=false
$MARK=true
EOF
}

write_autostart() {
  local launcher=$1 entry foreign
  foreign=$(foreign_autostart_files)
  if [[ -n $foreign ]]; then
    warn "another autostart file already starts Filen, and is left as it is:"
    printf '  %s\n' "$foreign" >&2
    warn "remove it and run $PROGRAM again to let this script start Filen."
    return
  fi
  if [[ -e $autostart_file ]] && ! grep -q "^$MARK=" "$autostart_file"; then
    warn "$autostart_file was not written by this script, and is left as it is."
    return
  fi
  entry=$(autostart_entry "$launcher")
  if [[ -f $autostart_file && $(<"$autostart_file") == "$entry" ]]; then
    info "Filen already starts at login: $autostart_file"
    return
  fi
  mkdir -p "$autostart_dir"
  printf '%s\n' "$entry" >"$autostart_file"
  info "Filen now starts hidden at login: $autostart_file"
}

fetch() {
  curl --fail --silent --show-error --location --proto '=https' \
    --output "$2" "$FEED/$1"
}

# Download a file of the feed and check it against the sha512 of the
# manifest, which is in base64.
download() {
  local name=$1 expected actual
  fetch "$manifest" "$work/$manifest" ||
    die "$EXIT_FEED" "cannot reach the Filen release feed ($FEED)." \
      "Check the network and try again."
  expected=$(awk -v name="$name" '
    $1 == "-" && $2 == "url:" { found = ($3 == name) }
    found && $1 == "sha512:" { print $2; exit }
  ' "$work/$manifest" | base64 --decode 2>/dev/null | od -An -vtx1 | tr -d ' \n')
  [[ -n $expected ]] ||
    die "$EXIT_FEED" "the release feed does not list $name."
  info "Downloading $name..."
  fetch "$name" "$work/$name" ||
    die "$EXIT_FEED" "the download of $name failed."
  actual=$(sha512sum "$work/$name" | cut -d ' ' -f 1)
  [[ $actual == "$expected" ]] ||
    die "$EXIT_CHECKSUM" "$name does not match the checksum of the release" \
      "feed. Nothing was installed."
}

install_appimage() {
  feed_names appimage
  download "$package"
  mkdir -p "$appimage_dir"
  mv "$work/$package" "$appimage_file"
  chmod +x "$appimage_file"
  info "Filen AppImage installed: $appimage_file"
  launcher=$appimage_file
}

# Install the .rpm or the .deb. A package the package manager refuses falls
# back on the AppImage; refused administrator rights do not.
install_package() {
  local format=$1
  local -a command
  feed_names "$format"
  download "$package"
  # apt reads the file as its own unprivileged user.
  chmod 755 "$work"
  if [[ $format == rpm ]]; then
    command=(dnf install -y "$work/$package")
  else
    command=(apt-get install -y "$work/$package")
  fi
  command -v sudo >/dev/null ||
    die "$EXIT_SUDO" "sudo is needed to install the .$format." \
      "Run $PROGRAM --appimage to install without administrator rights."
  info "Installing $package (administrator rights needed)..."
  sudo -v ||
    die "$EXIT_SUDO" "administrator rights were refused. Nothing was" \
      "installed. Run $PROGRAM --appimage to install without them."
  if sudo "${command[@]}" && [[ -x $SYSROOT/opt/Filen/Filen ]]; then
    launcher=/opt/Filen/Filen
    if [[ -x $SYSROOT/usr/bin/Filen ]]; then
      launcher=/usr/bin/Filen
    fi
    info "Filen installed: $launcher"
  else
    warn "the package manager refused $package: falling back on the AppImage."
    install_appimage
  fi
}

install() {
  local force_appimage=$1 kind
  kind=$(family)
  if [[ $kind == nixos ]]; then
    info "NixOS: this script installs nothing and changes no configuration."
    info "Import contrib/filen/filen.nix in your configuration instead: it"
    info "installs filen-desktop and starts it hidden at login."
    local foreign
    foreign=$(foreign_autostart_files)
    if [[ -n $foreign ]]; then
      warn "an autostart file already starts Filen, and is left as it is:"
      printf '  %s\n' "$foreign" >&2
      warn "remove it once the module is in place."
    fi
    return
  fi
  launcher=$(existing_filen)
  if [[ -n $launcher ]]; then
    info "Filen is already installed: $launcher"
  else
    command -v curl >/dev/null || die "$EXIT_FAILURE" "curl is needed."
    work=$(mktemp -d)
    if [[ $force_appimage == yes || $kind == appimage ]]; then
      install_appimage
    else
      install_package "$kind"
    fi
  fi
  write_autostart "$launcher"
}

uninstall() {
  local owner
  if [[ -f $autostart_file ]] && grep -q "^$MARK=" "$autostart_file"; then
    rm -f "$autostart_file"
    info "Removed $autostart_file"
  elif [[ -e $autostart_file ]]; then
    warn "$autostart_file was not written by this script, and is left as it is."
  fi
  if [[ -f $appimage_file ]]; then
    rm -f "$appimage_file"
    rmdir "$appimage_dir" 2>/dev/null || true
    info "Removed $appimage_file"
  fi
  if [[ -x $SYSROOT/opt/Filen/Filen ]]; then
    info "Filen itself is a system package, which this script does not remove."
    if command -v dnf >/dev/null; then
      owner="\$(rpm -qf --queryformat '%{NAME}' /opt/Filen/Filen)"
      info "To remove it: sudo dnf remove \"$owner\""
    elif command -v apt-get >/dev/null; then
      owner="\$(dpkg-query -S /opt/Filen/Filen | cut -d : -f 1)"
      info "To remove it: sudo apt-get remove \"$owner\""
    else
      info "Remove it with your package manager."
    fi
  fi
}

main() {
  local action=install force_appimage=no option
  for option in "$@"; do
    case $option in
      --appimage) force_appimage=yes ;;
      --uninstall) action=uninstall ;;
      --help)
        usage
        return
        ;;
      --version)
        info "$PROGRAM $VERSION"
        return
        ;;
      *)
        printf '%s: unknown option: %s\n' "$PROGRAM" "$option" >&2
        usage >&2
        exit "$EXIT_USAGE"
        ;;
    esac
  done
  if [[ $(id -u) -eq 0 ]]; then
    die "$EXIT_ROOT" "do not run this script as root or with sudo: the" \
      "autostart file would land in root's home. It asks for administrator" \
      "rights itself when it needs them."
  fi
  trap cleanup EXIT
  "$action" "$force_appimage"
}

main "$@"
