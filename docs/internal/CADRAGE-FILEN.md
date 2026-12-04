# Cadrage : script d'installation de Filen (`contrib/filen/`)

**Statut : validée par VertOurs le 4 décembre 2026.** Cette fiche fait foi
pour le script, son module NixOS et leurs tests. Elle ne se modifie pas
pendant une session autonome (`docs/internal/MODE-AUTONOME.md`).

## Pourquoi

La fusion de l'ADR 0010 suppose que Filen tourne sur chaque PC. Or son
option « démarrage automatique » ne fait rien sous Linux : sans lancement
à l'ouverture de session, rien ne se synchronise. Un prototype hors dépôt
(V3, 1er décembre 2026) l'a montré sur les deux PC de VertOurs.
On le réécrit ici au niveau vitrine, comme outil d'appoint facultatif.
Rature ne synchronise toujours rien elle-même (`SPECIFICATION.md` §2.9).

Le prototype n'est pas dans le dépôt et n'y entre pas : cette fiche décrit
le comportement attendu, le code repart de zéro.

---

## Décisions

### F1. Outils de contrôle
- `shellcheck` et `shfmt`, ajoutés au groupe `dev` de `pyproject.toml`
  par les paquets `shellcheck-py` et `shfmt-py`, en versions exactes comme
  les autres, tenus à jour par Dependabot.
- Les tests du script sont des tests `pytest` qui le lancent dans un bac
  à sable, pas des tests `bats` : un seul lanceur de tests, la même CI.
  `shellcheck` et `shfmt` tournent eux aussi depuis un test `pytest`, comme
  `tests/test_repo_lint.py`. Rien à changer dans `.github/`.

### F2. Langue
- Code, commentaires et messages du script en anglais, sans traduction :
  c'est un outil d'appoint. Erreurs et avertissements sur stderr.

### F3. Version
- Un `feat` : version mineure (`CONTRIBUTING.md`), celle qui suivra
  `2.4.0`. Aucune release pendant une session autonome.

### F4. Emplacement et noms
- Fichiers à créer : `contrib/filen/setup-filen.sh`,
  `contrib/filen/filen.nix`, `contrib/filen/README.md`.
- Le README de Rature, à côté de Syncthing et pCloud, gagne une section
  Filen qui renvoie à `contrib/filen/README.md`.
- Le Flatpak n'embarque pas `contrib/` : Meson ne l'installe pas.
- En-têtes SPDX et licence GPL-3.0-or-later, comme le reste du dépôt.

### F5. Fichiers créés par le script
- Le fichier de démarrage porte une marque, une clé `X-` propre au script
  dans le `.desktop`. Le script ne réécrit et ne retire que les fichiers
  qui la portent : jamais un fichier qu'il n'a pas créé.
- Un fichier de démarrage sans cette marque qui lance déjà Filen (celui
  du prototype, par exemple) est signalé, jamais modifié.

---

## Comportement attendu du script

- Usage : `setup-filen.sh [--appimage] [--uninstall] [--help] [--version]`.
  Option inconnue : message d'usage, code de sortie non nul.
- Refuse de tourner en root, `sudo` compris : le fichier de démarrage
  atterrirait chez root.
- Vérifie l'accès au flux officiel avant tout téléchargement, avec un
  message clair s'il manque.
- Filen déjà présent (paquet `.rpm` ou `.deb`, AUR, Snap, profil Nix,
  AppImage rangée n'importe où dans le dossier personnel) : réutilisé,
  rien d'installé en double.
- Familles :
  - Fedora et RHEL avec `dnf` : `.rpm` officiel
  - Fedora immuable (ostree : Silverblue, Kinoite, Bazzite…) : AppImage
  - Debian et Ubuntu avec `apt` : `.deb` officiel
  - NixOS : n'installe rien et ne modifie jamais une configuration Nix ;
    renvoie au module `filen.nix`
  - toute autre distribution : AppImage
- `--appimage` force l'AppImage, sans droits d'administration.
- `sudo` refusé ou annulé : arrêt, sans repli. Paquet refusé par le
  gestionnaire (dépendances) : repli sur l'AppImage, annoncé.
- Chaque fichier téléchargé est vérifié avec le sha512 de
  `latest-linux.yml` ; écart : refus, rien d'installé.
- Démarrage : un fichier XDG autostart dans `~/.config/autostart/` qui
  lance Filen avec `--hidden`. L'AppImage est lancée avec
  `APPIMAGE_EXTRACT_AND_RUN=1` (pas besoin de FUSE).
- Relançable sans effet de bord.
- `--uninstall` retire ce que le script a posé (fichier de démarrage
  marqué, AppImage qu'il a rangée) ; il ne désinstalle pas un paquet
  système et dit comment le faire.
- Codes de sortie documentés dans `--help` et dans
  `contrib/filen/README.md`.

## Module NixOS (`filen.nix`)

- Sans option : l'importer suffit. Il installe `filen-desktop` de nixpkgs
  et un fichier `/etc/xdg/autostart` qui le lance avec `--hidden`.

## Faits établis le 1er décembre 2026

À revérifier sur la source officielle du jour, jamais de mémoire.

- Flux officiel : `https://cdn.filen.io/@filen/desktop/release/latest/`.
  Fichiers `Filen_linux_x86_64.rpm`, `Filen_linux_amd64.deb`,
  `Filen_linux_x86_64.AppImage`, et leurs équivalents arm64 et aarch64.
  `latest-linux.yml` donne un sha512 par fichier.
- Le `.rpm` et le `.deb` installent `/opt/Filen/Filen` et le lien
  `/usr/bin/Filen`. Filen se met à jour lui-même, paquet comme AppImage.
- `--hidden` est l'option que Filen utilise lui-même au démarrage. Filen
  refuse une deuxième instance.
- AppImage : risque connu sur Ubuntu 23.10 et suivantes (restriction des
  espaces de noms utilisateur), à signaler dans le README.
- nixpkgs : paquet et binaire `filen-desktop` ; `/etc/xdg/autostart` est
  lu sur NixOS.
- La CLI de Filen est en fin de vie : on reste sur le client de bureau.

---

## File d'étapes (session autonome)

Les règles de `docs/internal/MODE-AUTONOME.md` s'appliquent (conduite,
barrière de qualité de la section 4, journal, PR), avec ces différences :
la fiche est celle-ci, la branche est `feat/filen-installer` depuis
`origin/main`, la PR brouillon s'intitule
`feat: add a Filen setup script for synced folders`, et la file est
celle-ci.

| Étape | Contenu | Critère de fin |
|---|---|---|
| G1 | `setup-filen.sh` et `filen.nix`, selon cette fiche | Contrôles verts, `--help` et `--version` répondent |
| G2 | Tests `pytest` dans un bac à sable : faux `/etc/os-release`, faux `dnf`, `apt`, `sudo`, `curl` en tête du `PATH`, faux dossier personnel, aucun accès réseau réel. `shellcheck` et `shfmt` sur `contrib/` | Les 15 cas ci-dessous, plus : sha512 faux, `--uninstall`, fichier marqué contre fichier non marqué |
| G3 | `contrib/filen/README.md`, section Filen du README de Rature, `CHANGELOG.md` (Unreleased, Added), `STATE.md` | Aucun lien mort, aucune donnée personnelle |

**Les 15 cas du prototype**, chacun un test :

1. Fedora neuf
2. Fedora, `sudo` raté
3. Fedora, pas d'accès au flux
4. Fedora, téléchargement abîmé
5. Lancé avec `sudo`
6. Fedora avec `--appimage`
7. Option inconnue
8. Ubuntu
9. Mint
10. aerynOS neuf
11. aerynOS, AppImage déjà rangée ailleurs
12. Arch avec Filen de l'AUR
13. Fedora avec un autre fichier de démarrage qui lance Filen
14. NixOS avec des restes du prototype (fichier de démarrage, Filen dans
    le profil Nix)
15. Relance sur un Fedora déjà installé

**Non vérifiable dans une session cloud**, à mettre en checklist dans la
PR : une vraie installation, le démarrage à l'ouverture de session, le
module sur un vrai NixOS.

## Test manuel par VertOurs

- PC sous Fedora : retirer le fichier de démarrage du prototype, lancer le
  script, fermer la session et la rouvrir : Filen tourne, sans fenêtre.
- PC sous NixOS : remplacer l'ancien `filen.nix` par celui du dépôt,
  rebuild, même vérification.
- PC sous Fedora : `--uninstall`, vérifier qu'il ne reste rien, puis réinstaller.

**Critère de fin** : sur les deux PC, Filen se lance seul et caché à
l'ouverture de session, posé par le script (Fedora) et par le module
(NixOS).
