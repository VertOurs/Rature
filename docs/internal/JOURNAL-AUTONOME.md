# Journal autonome : script d'installation de Filen

Session cloud du 4 décembre 2026, départ à 11 h 34 (heure de Paris), arrêt
au plus tard à 17 h 34. Fiche : `docs/internal/CADRAGE-FILEN.md`, validée.
Règles : `docs/internal/MODE-AUTONOME.md`. Ce fichier se retire avant la
fusion dans `main`.

## Reprise

- Branche `feat/filen-installer`, PR brouillon
  « feat: add a Filen setup script for synced folders ».
- G1 et G2 FAITES. G3 (documents) EN COURS.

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

### G1. Script et module : FAITE

Commits : `9d86476` (script et module), puis les corrections de la
relecture.

Contrôles : `shellcheck` et `shfmt -i 2 -ci -d` verts, `--help` et
`--version` répondent, option inconnue : usage sur stderr et code 2 ;
`ruff`, `mypy`, `pytest` verts (rien n'y change).

Relecture indépendante (sous-agent) : aucun bloquant, sept « à corriger »,
tous traités :

1. `filen` retiré des noms cherchés sur le `PATH` : c'est la CLI
2. AppImage copiée sous un nom temporaire puis renommée, et réutilisée
   seulement si elle est exécutable
3. une AppImage non exécutable trouvée dans le dossier personnel n'est
   plus prise pour une installation
4. sha512 du manifeste illisible : message et code 4, au lieu d'une
   sortie muette
5. ligne `Exec` : les deux niveaux d'échappement de la spécification
   Desktop Entry
6. bac à sable des tests : `PATH` fermé, décidé pour G2 (voir G2)
7. absence de `sudo` constatée avant le téléchargement

Détails traités au passage : liste de plusieurs fichiers étrangers
indentée, lien symbolique jamais suivi ni écrasé, variables globales
déclarées, `--uninstall` qui ne trouve rien le dit, options validées avant
`--help`, `HOME` absent, délai de connexion de `curl`, Fedora immuable
dans l'aide.

Détails laissés :

- `sudo` sans mémoire du mot de passe (`timestamp_timeout=0`) : une
  annulation à la seconde invite passe pour un refus du gestionnaire de
  paquets et déclenche le repli sur l'AppImage
- recherche d'une AppImage limitée à six niveaux sous le dossier
  personnel, caches et corbeille exclus
- pas de barre de progression pendant le téléchargement
- un fichier de démarrage étranger désactivé (`Hidden=true`) compte comme
  un fichier qui lance Filen ; `/etc/xdg/autostart` n'est pas regardé
- `mktemp -d` dans `/tmp` : un `/tmp` trop petit donne « download failed »
- le « comment désinstaller » ne couvre que le paquet `.rpm` ou `.deb`

CI : premier run 47318066582, job `flatpak` en échec sur « Invalid
cross-device link » (panne connue du runner, mise à jour du SDK), les six
autres verts. Non relancé : le push suivant relance tout.

**DÉCISIONS À VALIDER**

1. **Version du script** : `--version` affiche un numéro propre au
   script, `1.0.0`, pas celui de Rature. Écarté : lire la version de
   Rature, qui obligerait à toucher le script à chaque release.
2. **Noms et emplacements** : fichier de démarrage
   `~/.config/autostart/setup-filen.desktop`, marque
   `X-Setup-Filen-Managed=true`, AppImage rangée dans
   `~/.local/share/setup-filen/Filen.AppImage` (`XDG_CONFIG_HOME` et
   `XDG_DATA_HOME` respectés). Écarté : `~/Applications` ou
   `~/.local/bin`, où le script ne saurait pas ce qui est à lui.
3. **Un autre fichier de démarrage lance déjà Filen** (cas 13) : signalé,
   et le script n'écrit pas le sien, pour ne pas lancer Filen deux fois ;
   il installe quand même Filen s'il manque et sort en 0. Écarté : écrire
   le sien en plus (Filen refuse la deuxième instance, mais deux entrées
   prêtent à confusion).
4. **NixOS** (cas 14) : le script n'écrit rien du tout, même pas un
   fichier de démarrage quand Filen est déjà dans le profil Nix ; il
   renvoie au module, signale les restes et sort en 0. Écarté : écrire
   le fichier de démarrage, qui ferait doublon avec le module.
5. **Codes de sortie** : 0 fait, 1 échec imprévu, 2 option inconnue,
   3 lancé en root, 4 flux injoignable ou téléchargement raté, 5 sha512
   différent, 6 droits d'administration refusés ou `sudo` absent,
   7 architecture non prise en charge.
6. **Architecture** : `x86_64` et `aarch64`, la seconde par son propre
   manifeste `latest-linux-arm64.yml`. La fiche ne citait que les noms
   de fichiers.
7. **Fedora ou Debian sans `dnf` ni `apt-get`** : AppImage, comme une
   distribution inconnue.
8. **Variable `SETUP_FILEN_SYSROOT`** : réservée aux tests, elle déplace
   `/etc/os-release`, `/opt`, `/usr/bin/Filen`, `/run/ostree-booted` et
   `/snap/bin`. Écarté : une option par chemin.
9. **Snap** : repéré par un exécutable `filen*` dans `/snap/bin` ; le nom
   exact du Snap n'a pas été vérifié sur une source.
10. **Le script ne lance pas Filen** : il prépare le prochain démarrage
    de session, la fiche ne demande rien de plus.

Non vérifiable ici : une vraie installation, `sudo dnf` ou `apt-get`
réels, le module sur un vrai NixOS (Nix n'est pas installé dans la
session, `filen.nix` n'a même pas été évalué).

### G2. Tests : FAITE

Commits : `1b7dca6` (bogue trouvé par les tests), `f3e1fb4` (tests), puis
les compléments.

`tests/test_contrib_filen.py`, 79 tests à la fin de G2 : les 15 cas du prototype
(`test_01` à `test_15`), sha512 faux, manifeste sans sha512 lisible,
`--uninstall`, fichier marqué contre fichier non marqué, familles,
processeurs, Filen déjà présent, ligne `Exec`, aide et version,
`shellcheck` et `shfmt -i 2 -ci -d` sur `contrib/`.

Bac à sable (point 6 de la relecture de G1) : un dossier personnel
inventé, un dossier qui tient lieu de `/` (`SETUP_FILEN_SYSROOT`), et un
`PATH` fermé : des liens vers les seuls outils réels dont le script a
besoin, et de faux `id`, `uname`, `curl`, `sudo`, `dnf`, `apt-get`. Un
Filen installé sur le PC qui lance les tests reste invisible, rien n'est
installé, aucun accès réseau. Les tests tournent aussi bien en root (la
session cloud) qu'en utilisateur (la CI).

Bogue trouvé par les tests et corrigé (`1b7dca6`) : `sha512sum` échappe sa
sortie quand le nom du fichier contient une barre oblique inverse, la
comparaison échouait donc dans un dossier temporaire ainsi nommé. Le
fichier est maintenant lu sur l'entrée standard.

Mutations du script rejouées à la main (36, hors dépôt) : toutes
détectées après quatre tests ajoutés (reste d'un téléchargement
interrompu, `--proto =https`, dossier du paquet lisible par `apt`,
gestionnaire de paquets qui sort en 0 sans rien installer) et un test
resserré.

Relecture indépendante (sous-agent) : aucun bloquant, aucune fuite du bac
à sable trouvée, les 15 cas vérifient ce qu'ils disent. Quatre « à
corriger », tous traités :

1. les paquets (`build-aux/copr`, `mageia`, `aur`) lancent toute la suite
   sans le groupe `dev` : voir la décision 11 ci-dessous
2. `--uninstall` ne retire pas une AppImage que le script n'a pas rangée :
   test ajouté
3. relance sur une installation AppImage (aucun second téléchargement,
   fichier inchangé) : test ajouté
4. code mort retiré de la classe du bac à sable

Détails traités : contenu du fichier étranger vérifié sur NixOS, message
et nombre d'appels pour un fichier absent du manifeste, commentaire sur le
bogue de `sha512sum`, dossier temporaire vide après chaque sortie en
erreur, variables d'environnement passées par `Computer.run`, noms de
tests, codes de sortie vérifiés partout.

Détails laissés : `--uninstall` et `--help` lancés en root ne sont pas
testés ; le test de `filen.nix` compare trois lignes exactes, faute de Nix.

CI : run 47319906669 vert sur `ab147ce`, les sept jobs, sans relance.

**DÉCISION À VALIDER**

11. **`shellcheck` et `shfmt` absents** : les deux tests de contrôle sont
    ignorés quand l'outil n'est pas installé, sauf en CI (variable `CI`),
    où son absence est un échec. Raison : les paquets COPR, Mageia et AUR
    lancent toute la suite par `meson test` avec `pytest` pour seule
    dépendance de test, et la fiche (F1) ne dit rien de `build-aux/`.
    Écarté : ajouter les deux outils aux dépendances de construction des
    trois paquets (une dépendance de plus à valider, et `shfmt` n'est pas
    empaqueté partout). Ce n'est pas un `skip` pour passer au vert : la CI
    exécute toujours les deux contrôles.

Tests existants modifiés : aucun.

Non vérifiable ici : `filen.nix` n'est pas évalué (pas de Nix) ; un test
garde seulement ses trois lignes utiles.

### G3. Documents : EN COURS (barrière : relecture et CI à passer)

- `contrib/filen/README.md` : usage, ce qui est installé par famille,
  fichiers écrits, vérifications, codes de sortie, limites connues
  (Ubuntu 23.10 et suivantes), module NixOS, tests
- `README.md` : sous-section « Filen » de « Using Rature on several
  computers », avec le lien
- `CHANGELOG.md` : Unreleased, Added
- `docs/ARCHITECTURE.md` : `contrib/` dans l'arborescence (la structure
  du dépôt change)
- `ROADMAP.md` : G1 à G3 cochées ; `STATE.md` à jour
- Cinq tests de plus dans `tests/test_contrib_filen.py` (84 en tout) :
  les codes de sortie du README sont ceux de `--help`, aucun lien relatif
  mort dans les deux README, le README principal renvoie à l'outil, Meson
  n'installe rien de `contrib/` (F4)

Le README de l'outil dit ce que le sha512 ne garantit pas : il vient du
même serveur que le fichier, ce n'est pas une signature.

## Idées

(rien)

## Fin de session

(à écrire)
