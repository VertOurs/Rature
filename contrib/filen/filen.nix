# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
#
# NixOS module: install the Filen desktop client and start it hidden at
# login, for every user. Filen's own "launch at startup" setting does
# nothing on Linux. No option: importing the module is enough.
#
#   imports = [ ./filen.nix ];
{ lib, pkgs, ... }:
let
  # Filen targets Electron 43 and calls app.isUnityRunning() at startup,
  # which Electron 44 removed. nixpkgs builds it with its default Electron,
  # 45 from NixOS 26.11, and Filen then stops at once with "isUnityRunning
  # is not a function". In that case, build it with the prebuilt Electron
  # 43, which never needs Electron to be compiled from source.
  filen =
    if lib.versionAtLeast pkgs.electron.version "44" && pkgs ? electron_43-bin then
      pkgs.filen-desktop.override { electron = pkgs.electron_43-bin; }
    else
      pkgs.filen-desktop;
in
{
  environment.systemPackages = [ filen ];

  environment.etc."xdg/autostart/filen-desktop.desktop".text = ''
    [Desktop Entry]
    Type=Application
    Name=Filen
    Comment=Start Filen hidden at login
    Exec=${lib.getExe filen} --hidden
    Terminal=false
  '';
}
