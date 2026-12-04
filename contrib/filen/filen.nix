# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
#
# NixOS module: install the Filen desktop client and start it hidden at
# login, for every user. Filen's own "launch at startup" setting does
# nothing on Linux. No option: importing the module is enough.
#
#   imports = [ ./filen.nix ];
{ lib, pkgs, ... }:
{
  environment.systemPackages = [ pkgs.filen-desktop ];

  environment.etc."xdg/autostart/filen-desktop.desktop".text = ''
    [Desktop Entry]
    Type=Application
    Name=Filen
    Comment=Start Filen hidden at login
    Exec=${lib.getExe pkgs.filen-desktop} --hidden
    Terminal=false
  '';
}
