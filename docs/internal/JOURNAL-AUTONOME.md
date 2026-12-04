# Journal autonome : script d'installation de Filen

Session cloud du 4 décembre 2026, départ à 11 h 34 (heure de Paris), arrêt
au plus tard à 17 h 34. Fiche : `docs/internal/CADRAGE-FILEN.md`, validée.
Règles : `docs/internal/MODE-AUTONOME.md`. Ce fichier se retire avant la
fusion dans `main`.

## Reprise

- Branche `feat/filen-installer`, PR brouillon
  « feat: add a Filen setup script for synced folders ».
- G1 EN COURS. Ensuite G2 (tests), G3 (documents).

## Référence avant toute modification

Sur `f5fae5c` (`origin/main`) : `ruff check`, `ruff format --check`, `mypy`
verts ; `pytest --cov --ignore=tests/ui` : 1201 passés, 8 ignorés (droits
sous root, attendus). `shellcheck` 0.11.0 et `shfmt` 3.14.1 installés par
le groupe `dev`.

## Faits de la fiche, revérifiés le 4 décembre 2026

`cdn.filen.io` et `filen.io` ne sont pas joignables depuis la session
cloud (hôtes hors de la liste du réseau). **Le flux lui-même n'a donc pas
été lu.** Vérifié à la place sur les sources officielles joignables :

- **Fichiers et sommes** : publication GitHub `v3.0.55` de
  `FilenCloudDienste/filen-desktop` (24 novembre 2026). `latest-linux.yml`
  liste `Filen_linux_x86_64.AppImage`, `Filen_linux_amd64.deb`,
  `Filen_linux_x86_64.rpm`, chacun avec un `sha512` en base64 (88
  caractères). `latest-linux-arm64.yml` liste `Filen_linux_arm64.AppImage`,
  `Filen_linux_arm64.deb`, `Filen_linux_aarch64.rpm`. Conforme à la fiche,
  avec une précision : arm64 a son propre manifeste.
- **Adresse du flux** : `package.json` de Filen publie vers
  `https://cdn.filen.io/@filen/desktop/release/latest/` (fournisseur
  `generic` d'electron-builder), `artifactName` `Filen_${os}_${arch}.${ext}`.
  Conforme.
- **`/opt/Filen/Filen` et `/usr/bin/Filen`** : `productName` et
  `executableName` valent `Filen`, sans script d'installation propre ; le
  modèle `after-install.tpl` d'electron-builder pose
  `/opt/${sanitizedProductName}/${executable}` et le lien
  `/usr/bin/${executable}`. Conforme, par déduction (aucun paquet ouvert).
- **Mise à jour automatique** : `electron-updater` dans `package.json`,
  `src/lib/updater.ts` traite `.deb`, `.rpm` et AppImage. Conforme.
- **`--hidden`** : `src/ipc/index.ts` appelle `app.setLoginItemSettings`
  avec `args: ["--hidden"]`, et `src/index.ts` n'ouvre pas de fenêtre avec
  ce drapeau. Conforme.
- **Une seule instance** : `app.requestSingleInstanceLock()` dans
  `src/index.ts`, sortie sinon. Conforme.
- **Ubuntu 23.10** : billet d'Ubuntu du 9 octobre 2023 sur la restriction
  des espaces de noms utilisateur non privilégiés par AppArmor. Conforme
  pour 23.10 ; le réglage par défaut des versions suivantes n'a pas été
  relu.
- **nixpkgs** : `pkgs/by-name/fi/filen-desktop/package.nix`, version
  3.0.53, `mainProgram = "filen-desktop"`, plateformes `x86_64-linux` et
  `aarch64-linux`. Conforme. « `/etc/xdg/autostart` est lu sur NixOS » n'a
  pas été revérifié sur une source.
- **CLI de Filen** : le README de `filen-cli` annonce son arrêt
  (« We're sunsetting the Filen CLI »), au profit d'une réécriture.
  Conforme.

## Étapes

### G1. Script et module : EN COURS

## Idées

(rien)

## Fin de session

(à écrire)
