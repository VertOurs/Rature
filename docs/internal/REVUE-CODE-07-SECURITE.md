# Revue de code 07 : sécurité, confidentialité et chaîne d'approvisionnement

Modèle de menace, écrit avant la lecture du code (détail et constats
rattachés en 5.1) :

- **M1** Le dossier synchronisé est une entrée non fiable : un autre appareil, l'outil de synchro ou une édition à la main y écrivent ce que Rature lit puis réécrit.
- **M2** Sur l'appareil, les autres comptes et les autres applis ne doivent pas lire les textes des tâches (droits, journaux, copie privée).
- **M3** `contrib/filen` télécharge un binaire, l'installe parfois avec `sudo`, et l'inscrit au démarrage de la session.
- **M4** CI et releases : une release signée part chez tous les utilisateurs du dépôt Flatpak par mise à jour automatique.
- **M5** À venir : accès direct à l'API pCloud, avec un jeton stocké sur chaque appareil (TLS, jeton, contenu téléchargé).

## 1. En-tête

- Axe : 7 sur 8, sécurité, confidentialité et chaîne d'approvisionnement
- Date : 11 décembre 2026
- Commit revu : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (main du
  11 décembre 2026, #259 et #260 compris)
- Branche du rapport : `review/07-securite`, partie de ce commit
- Lus en entier : `core/storage.py`, `core/validation.py`,
  `contrib/filen/setup-filen.sh`, `contrib/filen/filen.nix`,
  `contrib/filen/README.md`, `.github/workflows/ci.yml`,
  `.github/workflows/release.yml`, `.github/dependabot.yml`,
  `build-aux/flatpak/io.github.vertours.Rature.yml`,
  `.claude/hooks/autonomous-guard.sh`, `.claude/hooks/autonomous_guard.py`,
  `.claude/settings.json`, `src/rature/logging_setup.py`, `src/rature/main.py`,
  `build-aux/ui-tests.sh`
- Lus en partie : `core/app.py` (ouverture, relecture, fusion, écriture,
  jonction), `core/migrations.py`, `ui/application.py` (`_settle`),
  `ui/window.py` (minuteries, `_perform`), les `.ui` (balisage),
  `build-aux/flatpak/repo_lint.py`, `build-aux/flatpak/index.html`,
  `tests/repo/test_contrib_filen.py` (le bac à sable), `tests/conftest.py`
- Documents : `CLAUDE.md`, `SECURITY.md`, `docs/internal/CADRAGE-FILEN.md`,
  `STATE.md` (« Avancement »), `ROADMAP.md` (par mots-clés : sécurité,
  signature, droits, jeton, runtime), `REVUE-AXE-0.md` §5.3 et §5.5 (branche
  `origin/ccr-4722c313-vvypqp`), tableaux des axes 1, 2, 3 et 6 (recherche
  de doublons)
- Issues ouvertes : #249 (`copy_aside` et lien cassé), #248, #245
  (Electron 43 en fin de vie), #242
- GitHub, par l'API REST : règles du dépôt (une seule, « Protect main »,
  sur la branche), CodeQL (`default-setup` : `not-configured`), analyse de
  sécurité (secret scanning et push protection actifs), signatures des
  tags `v2.4.0` et `v2.4.1` (valides) et des 30 derniers commits de `main`
  (tous vérifiés). Environnements (`release`) : refusé par le proxy de la
  session, non vérifié
- Page `https://docs.flathub.org/docs/for-app-authors/runtimes` : **ne
  s'ouvre pas** (hôte hors de la liste réseau de la session). Point 7 non
  conclu
- Contrôles de référence (venv local, Python 3.13.18, conteneur en root) :
  - `ruff check .` : vert ; `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : d'abord 1357 passés, 8 ignorés,
    13 échecs (`msgfmt` absent, écart connu) ; après
    `apt-get install gettext` : 1370 passés, 8 ignorés (droits, sous root),
    couverture 100 %
- Tests jetables : 5 fichiers dans `tests/revue_jetable/`, jamais commités,
  supprimés en fin de session ; le code utile est en annexe A
- Contre-vérification : un sous-agent neuf a tenté de réfuter SE1 à SE5
  dans le code, avec ses propres essais (dont des minuteries GLib sous
  PyGObject 3.48). Aucun constat retiré ; SE1 corrigé, SE3 complété, SE4
  rétrogradé en détail (section 10)

## 2. Verdict

1. Aucun constat bloquant : rien n'est exploitable à distance aujourd'hui (pas de réseau, `finish-args` minimales, aucun chemin bâti depuis le contenu du dossier, fichiers en `0o600`, aucun texte de tâche dans les journaux).
2. Le plus grave, **SE3** : les tags `v*` n'ont aucune règle côté GitHub, `release` n'a pas de relecteur, et le garde ne voit pas leur création par `git push …:refs/tags/…` : une session qui pousse un tag déclenche une release signée, servie à tous les utilisateurs (bloquant si une session en a le droit, non vérifié).
3. Puis **SE2** : sans Filen installé, le script inscrit au démarrage n'importe quel exécutable `filen*.AppImage` trouvé sous `~`, dossier synchronisé compris, sans somme ; et **SE1** : un fichier fabriqué venu d'un autre appareil arrête l'appli sans message, ou bloque ses écritures sur tous les appareils.
4. La chaîne CI est saine (actions par empreinte, image par digest, `contents: read`, tag vérifié avant la clé, clé dans un environnement) ; le garde-fou est un filet troué là où les sessions écrivent le plus, par Bash (**SE5**).
5. pCloud : dix exigences (5.2), dont TLS vérifié sans exception, jeton jamais dans une URL ni un journal, jeton exclu de la sauvegarde Android.

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| SE3 | À corriger (bloquant si une session peut pousser un tag) | Prouvé (règles GitHub, garde) ; probable (aucun relecteur sur `release`) ; à vérifier (droit d'une session à pousser un tag) | `.github/workflows/release.yml:6-8`, `:30-50`, `.claude/hooks/autonomous_guard.py:71` | Les tags `v*` ne sont protégés par aucune règle GitHub, `release` n'a pas de relecteur, et le garde ne refuse que le mot `git tag` : `git push origin HEAD:refs/tags/vX.Y.Z`, `gh api …/git/refs` ou `git update-ref` passent. Un tag poussé fait signer et publier n'importe quel commit, avec le `release.yml` de ce commit | Non |
| SE2 | À corriger | Prouvé (bac à sable des tests) | `contrib/filen/setup-filen.sh:190-195`, `:368-380` | Sans Filen installé, le script reprend le premier exécutable `filen*.AppImage` trouvé à six niveaux sous `~`, dossiers synchronisés compris, sans somme ni signature, et l'inscrit au démarrage à la place du paquet officiel vérifié | Le comportement est documenté (README), pas son risque |
| SE1 | À corriger | Prouvé (`core`, et minuteries GLib par la contre-vérification), à vérifier (`ui` sous GTK 4) | `core/app.py:239-245`, `core/app.py:259`, `core/app.py:777-786`, `core/storage.py:186`, `ui/application.py:151-185`, `ui/window.py:518` | Un fichier hors norme lève une exception hors des listes rattrapées. `RecursionError` (JSON imbriqué sur 10 000 niveaux environ) : au démarrage l'appli s'arrête sans message, en cours d'exécution la relecture automatique s'arrête après son premier échec et les gestes ne font plus rien, sans bannière. `UnicodeEncodeError` (demi-caractère `\ud800`) : chaque écriture échoue (bannière affichée, journal « refused business command »), et la fusion porte le texte fautif sur les autres appareils | Axe 2, PE7 et PE8 (un appareil, `data.json` seul) ; neuf : l'archive, la propagation, la minuterie qui meurt, la lecture M1 |
| SE5 | À corriger | Prouvé | `.claude/hooks/autonomous_guard.py:126-137` | Le garde ne protège les fichiers que contre `Edit`, `Write` et `NotebookEdit` : `sed -i`, une redirection ou `git checkout -- <fichier>` réécrivent `pyproject.toml` ou un workflow sans refus, alors que les sessions cloud sont poussées à éditer par Bash | Non |
| SE4 | Détail (rétrogradé par la contre-vérification) | À vérifier (date de fin de vie tirée de l'issue, notée provisoire) | `contrib/filen/filen.nix:16-20` | Le module construit Filen avec `electron_43-bin`, en fin de vie le 5 janvier 2027 selon l'issue : un Chromium sans correctifs de sécurité. Filen lui-même vise Electron 43, et un paquet retiré de nixpkgs laisse un alias qui fait échouer la construction bruyamment | #245 |
| SE6 | Détail | Prouvé | `core/storage.py:575-584`, `core/storage.py:38` | `copy_archives` suit un lien symbolique et copie, sans les valider, les octets de n'importe quel fichier nommé comme une archive dans le dossier rejoint ; `_ARCHIVE_NAME` (`\d`, `$`) accepte des chiffres non ASCII et un saut de ligne final. Hors modèle sous Flatpak (le bac à sable ne voit pas `~`) | Voisin de #249 et PE13 |
| SE7 | Détail | Prouvé | `core/storage.py:136-137`, `core/migrations.py:139` | Aucune ligne de journal ne contient de texte, mais l'exception enchaînée sous `DataFileUnreadableError` cite la valeur fautive (`Invalid isoformat string: '<texte>'`, `{version!r}`) : un futur `_logger.exception` sur ce chemin la journaliserait | Non |
| SE8 | Détail | Probable | `core/storage.py:219-221`, `:506`, `:644`, `:694` | Aucune taille maximale avant de lire `data.json`, une archive, la copie privée ou le dossier examiné : tout est lu en mémoire | Non |
| SE9 | Détail | Prouvé | `core/storage.py:485-491` | Le dossier d'état existant en `0o755` le reste (la copie privée, elle, est en `0o600`) | Axe 2, PE12 |
| SE10 | Détail | Prouvé | `contrib/filen/setup-filen.sh:283-304`, `:330-340` | La somme sha512 vient du même serveur que le fichier (intégrité, pas authenticité : documenté) ; le `.rpm` ou le `.deb` est installé en root depuis un dossier de l'utilisateur, après une vérification faite en utilisateur | Le README dit la limite de la somme |
| SE11 | Détail | Prouvé | `.github/workflows/ci.yml:27`, `:76`, `.github/workflows/release.yml:57` | En CI, `meson>=1.9,<2` et `pip` ne sont pas épinglés (le README annonce « development tools by exact version ») ; le groupe `dev` est exact mais sans empreintes ; `actions/checkout` garde le jeton dans `.git/config` (`persist-credentials` absent ; lecture seule, et aucun artefact n'emporte `.git`) | Non |
| SE12 | Détail | Prouvé (pas de somme publiée), probable (CodeQL) | `.github/workflows/release.yml:132-137` | `rature.flatpak` est joint à la release sans somme ni attestation, et `--clobber` le remplace à chaque republication ; CodeQL est `not-configured` selon l'API, alors que la ROADMAP en fait une tâche de VertOurs | ROADMAP, fin du chantier 9 (CodeQL) |
| SE13 | Détail | Prouvé | `.claude/hooks/autonomous_guard.py:71`, `.claude/hooks/autonomous-guard.sh:10` | Faux positifs du garde : `git tag -l` (lecture) refusé, un mot interdit cité comme donnée refusé (vu pendant cette revue), et `AskUserQuestion` refusé dans toute session cloud, même suivie par VertOurs | Non |

## 4. Fiches

### SE3. Un tag poussé par une session fait signer et publier n'importe quel commit

**Scénario.**

1. Une session cloud autonome (ou une session qu'un texte lu dans une
   issue a détournée) a des droits d'écriture sur le dépôt.
2. Elle exécute `git push origin HEAD:refs/tags/v2.4.9`, ou crée la
   référence par `gh api repos/VertOurs/Rature/git/refs`.
3. Le garde ne refuse que le motif `git tag` : la commande passe.
4. GitHub n'a aucune règle sur les tags : le tag est créé, sur le commit
   de la branche de travail, jamais relu.
5. `release.yml` part, dans la version du commit tagué (GitHub prend le
   workflow du commit poussé : ce commit peut donc aussi réécrire
   `release.yml`) : `check-tag` voit un tag existant au bon format,
   `build` importe la clé GPG de l'environnement `release` (limité aux
   tags `v*` d'après la ROADMAP, ce que ce tag satisfait), signe le dépôt
   Flatpak, `deploy` le publie. Chaque utilisateur reçoit ce commit à son
   prochain `flatpak update`.

**Pourquoi c'est un défaut.** La branche `main` est protégée côté serveur
(PR, contrôles, aucune exception), pas le chemin qui la contourne pour
publier. Le seul garde-fou devant la clé de signature est un motif de
texte que le garde lui-même dit contournable.

**Preuve.**

- `gh api repos/VertOurs/Rature/rulesets` : une seule règle, « Protect
  main », `target: branch`, `~DEFAULT_BRANCH`. Aucune règle de tags.
- Annexe A, `test_se_guard.py` : `git push origin HEAD:refs/tags/v9.9.9`
  et `gh api …/git/refs --field ref=refs/tags/v9.9.9` sortent du garde
  avec le statut 0 (laissés passer). La contre-vérification ajoute
  `git --no-pager tag` et `git update-ref refs/tags/…` suivi de
  `git push --tags`. Aucune commande n'a été lancée.
- Contre-vérification : pour les runs de `v2.4.0` et `v2.4.1`,
  `actions/runs/{id}/approvals` rend `[]` et `build` démarre 3 secondes
  après `check-tag` : aucun relecteur sur `release` (probable ; l'API des
  environnements est refusée par le proxy).
- Non vérifié : qu'une session cloud ait le droit de pousser un tag (non
  essayé, à dessein). Si oui, le constat devient bloquant.

**Piste de correction.** Une règle GitHub sur `refs/tags/v*` (création,
mise à jour et suppression réservées à VertOurs) et un relecteur
obligatoire sur `release` ; dans le garde, refuser aussi `refs/tags/` et
`git/refs`.

**Effort.** S (réglages GitHub, deux motifs).

### SE2. Le script Filen inscrit au démarrage un exécutable trouvé dans `~`

**Scénario.**

1. Sur un PC neuf sans Filen, le dossier synchronisé (Syncthing, pCloud,
   ou une sauvegarde de `~` restaurée) contient
   `~/Sync/partage/outils/filen-1.AppImage`, exécutable. Syncthing garde
   le bit `x` ; Filen et pCloud : à vérifier.
2. VertOurs lance `./setup-filen.sh` sur ce PC (Fedora).
3. Aucun Filen système : `existing_filen` cherche avec
   `find "$HOME" -maxdepth 6 … -iname 'filen*.appimage' -perm -u+x`,
   prend le premier par ordre alphabétique et le rend.
4. Le script ne télécharge rien, ne vérifie rien et écrit
   `Exec=env APPIMAGE_EXTRACT_AND_RUN=1 "…/filen-1.AppImage" --hidden`
   dans `~/.config/autostart/setup-filen.desktop`.
5. Ce fichier tourne à chaque ouverture de session, avec les droits de
   VertOurs.

**Pourquoi c'est un défaut.** Le chemin normal vérifie le sha512 du flux
officiel ; ce chemin-là exécute à chaque session un fichier choisi par son
seul nom, à un endroit où un autre appareil peut écrire (M1 vers M3).
Le README dit qu'une AppImage rangée sous `~` est reprise, pas que le
dossier synchronisé en fait partie.

**Preuve.** Annexe A, `test_se_filen.py`, dans le bac à sable de
`tests/repo/test_contrib_filen.py` :

```python
planted = computer.home / "Sync" / "shared" / "tools" / "filen-1.AppImage"
planted.write_bytes(b"#!/bin/sh\necho anything\n"); planted.chmod(0o755)
run = computer.run()                       # Fedora, dnf présent
assert computer.package_installed          # échoue :
# autostart runs env APPIMAGE_EXTRACT_AND_RUN=1 "…/home/Sync/shared/tools/filen-1.AppImage" --hidden
```

**Piste de correction.** Ne reprendre que l'AppImage rangée par le script
et les installations système ou du `PATH` ; une AppImage trouvée ailleurs
n'est reprise que si son sha512 est celui du flux.

**Effort.** S.

### SE1. Un fichier hors norme arrête l'appli ou ses écritures, sur tous les appareils

**Scénario (texte fautif).**

1. Sur le PC A, un outil ou une édition à la main écrit une tâche dont le
   texte est `"\ud800"` (échappement JSON d'un demi-caractère UTF-16).
2. Le PC B relit le fichier : `json.loads` l'accepte, la validation aussi
   (c'est une `str`), la fusion le prend.
3. La fusion diffère du fichier, B veut l'écrire : `json.dumps(…).encode`
   lève `UnicodeEncodeError` (`storage.py:186`), qui n'est pas une
   `OSError` : `_write_merge` ne la rattrape pas. C'est une `ValueError` :
   `ui/window.py:518` la journalise en « refused business command » ; la
   bannière s'affiche quand même, `_save` ayant levé `write_failed` avant
   d'écrire (`core/app.py:646`, corrigé par la contre-vérification).
4. Chaque geste suivant sur A comme sur B : même erreur, le geste reste en
   mémoire, la copie privée n'est pas écrite. Dans `core`, renommer la
   tâche répare ; la supprimer non (le journal des suppressions garde le
   texte 30 jours). À l'écran, la ligne ne se construit sans doute pas
   (PyGObject refuse un demi-caractère dans `set_label`) : à vérifier.

**Scénario (imbrication).** Un `data.json` ou une archive d'environ
10 000 niveaux de crochets (seuil mesuré sous Python 3.13 : 9 000 passe,
10 000 lève) : `RecursionError`, une `RuntimeError` qu'aucune liste ne
rattrape.

- Au démarrage : `_settle` la laisse passer, l'appli s'arrête avec le
  code 0 et une trace sur stderr, sans message (contre-vérification). Si
  le premier essai attendait le fichier, la mise en attente est prise et
  l'erreur suivante laisse un processus invisible : un second lancement
  ne fait rien.
- En cours d'exécution : une minuterie GLib dont le rappel lève est
  retirée (essayé par la contre-vérification sous PyGObject 3.48) ; la
  relecture de 5 s s'arrête donc après son premier échec. Chaque geste
  relit d'abord, lève, n'applique rien et ne montre rien.
- Au passage du jour : `_write_archive` ne rattrape que `ValueError`,
  `KeyError` et `TypeError` ; l'archive fautive n'est pas mise de côté,
  chaque geste du lendemain reste en mémoire (bannière affichée au tic
  suivant).

**Pourquoi c'est un défaut.** M1 : le dossier est une entrée non fiable.
La lecture stricte existe, mais ces deux cas passent à côté de son
contrat (« toute erreur de lecture devient un fichier illisible »), et la
fusion change un défaut local en panne de tous les appareils. Fichier
fabriqué ou outil fautif seulement : aucune écriture de Rature ne produit
ces octets.

**Preuve.** Annexe A, `test_se_input.py` : 5 tests qui échouent.

```text
test_deep_nesting_escapes_the_unreadable_path            RecursionError
test_deep_nesting_delivered_while_running_escapes_poll   RecursionError
test_deep_nesting_in_an_archive_blocks_the_rollover      RecursionError
test_lone_surrogate_loads_then_every_write_fails         gesture kept in memory only, UnicodeEncodeError
test_lone_surrogate_from_another_device_spreads_...      UnicodeEncodeError (storage.py:186)
```

**Piste de correction.** Rattraper `RecursionError` partout où l'on
rattrape déjà `ValueError` à la lecture ; refuser à la validation un
texte que l'UTF-8 ne sait pas écrire, pour qu'il devienne un fichier
illisible et jamais un fichier chargé puis impossible à réécrire.

**Effort.** S.

### SE5. Le garde ne voit pas les écritures par Bash

**Scénario.**

1. Une session autonome veut assouplir un contrôle qui échoue.
2. Elle exécute `sed -i 's/ruff==/ruff>=/' pyproject.toml`, ou
   `git checkout HEAD~5 -- .github/workflows/release.yml`.
3. Le garde ne regarde les chemins protégés que pour `Edit`, `Write` et
   `NotebookEdit` : la commande passe.

**Pourquoi c'est un défaut.** Le garde se dit filet, pas barrière : c'est
juste, mais un filet doit tenir sur le chemin courant. Le message système
des sessions cloud invite à éditer par `sed` et les redirections : le cas
le plus fréquent est celui qui n'est pas couvert. La revue de la PR par
VertOurs reste la vraie barrière, d'où « à corriger » et non « bloquant ».

**Preuve.** Annexe A, `test_se_guard.py` : `sed -i … pyproject.toml`,
`printf '' > .github/workflows/ci.yml` et
`git checkout HEAD~5 -- .github/workflows/release.yml` sortent avec le
statut 0 ; `Write` sur `pyproject.toml` sort avec 2. Faux positifs dans
SE13.

**Piste de correction.** Refuser une commande Bash qui nomme un chemin
protégé avec un opérateur d'écriture (`>`, `sed -i`, `cp`, `mv`, `tee`,
`git checkout --`, `git restore`) ; garder la mention « filet ».

**Effort.** S.

## 5. Livrables propres à l'axe

### 5.1 Modèle de menace et constats rattachés

| Menace | Ce qui est protégé | Constats | Ce qui tient déjà |
|---|---|---|---|
| M1 Dossier synchronisé | Intégrité et disponibilité des données | SE1, SE6, SE8 ; SE2 (un fichier du dossier devient exécuté) | Clés et types exacts, aucun chemin bâti depuis le contenu, noms de conflits seulement comparés, `os.replace` qui remplace un lien au lieu d'écrire à travers, ménage qui ignore les liens |
| M2 Appareil local | Confidentialité des textes | SE7, SE9 | `0o600` par `os.open`, dossiers `0o700`, dossier par défaut resserré à chaque ouverture, aucun texte dans les journaux (prouvé, annexe A), balisage Pango désactivé |
| M3 Script Filen | Ce qui s'exécute avec les droits de l'utilisateur ou de root | SE2, SE10 ; SE4 (détail) | HTTPS forcé, redirections comprises (`--proto '=https'`, manuel de curl 8.5.0), sha512 avant installation, refus de root, fichiers marqués, autostart jamais suivi s'il est un lien |
| M4 CI et releases | Ce que reçoivent les utilisateurs | SE3, SE5, SE11, SE12, SE13 | Actions par empreinte, image par digest, `contents: read`, pas de `pull_request_target`, tag vérifié avant la clé, clé dans l'environnement `release`, empreinte GPG identique dans le workflow, `repo-signing-key.gpg` et le `.flatpakrepo` (Ed25519, sans expiration), tags et commits signés, push protection active |
| M5 pCloud (à venir) | Le jeton et le trafic | Aucun (pas de code) | Exigences en 5.2 |

Hors modèle, notés pour mémoire : un attaquant root local, une
compromission du runtime GNOME, du compte GitHub de VertOurs ou des
serveurs de Filen (TLS et somme ne protègent que le transport ; Filen se
met de toute façon à jour lui-même depuis ces serveurs).

### 5.2 Exigences pour l'accès direct à pCloud

1. TLS : contexte par défaut de `ssl` (certificat et nom d'hôte vérifiés), jamais de contexte non vérifié ni de repli en HTTP ; hôtes de l'API en liste fermée, redirection vers un autre hôte refusée.
2. Android : vérifier d'abord que le Python de Flet trouve des certificats racines ; s'il n'en trouve pas, en embarquer est une dépendance à valider (règle 6), désactiver la vérification jamais.
3. Jeton sur PC : créé d'emblée en `0o600` (création exclusive, comme `_open_private`), dossier d'état forcé en `0o700` même s'il existait (SE9) ; jamais dans le dossier synchronisé, GSettings, la copie privée, une sauvegarde ou un export.
4. Jeton sur Android : stockage privé de l'appli, et exclu de la sauvegarde automatique d'Android, sinon il part dans le cloud de Google.
5. Jeton hors des URL : en-tête ou corps de requête si l'API l'accepte (le protocole de l'axe 0, §5.5, le met dans l'URL : à vérifier) ; une URL finit dans les exceptions.
6. Ni jeton, ni URL de requête, ni corps de réponse dans un journal ou un message ; exceptions réseau nettoyées avant `_logger.exception` (SE7) ; un test par chemin d'échec cherche la valeur du jeton dans les journaux.
7. Portée : le dossier `Applications/Rature` seul, vérifié à la connexion (une racine qui montre autre chose est refusée) ; jamais l'accès au compte entier.
8. Connexion : paramètre `state` aléatoire vérifié au retour, écoute locale sur `127.0.0.1` seulement et fermée aussitôt ; préférer un parcours où le jeton ne reste pas dans l'historique du navigateur.
9. Contenu téléchargé : même méfiance que le dossier (SE1), taille maximale avant lecture (SE8), délai d'attente sur chaque requête.
10. Refus d'authentification : jeton effacé, nouvelle connexion demandée ; Flatpak : `--share=network` ajouté seul, aucun autre droit.

### 5.3 Résultat par point de la checklist

| Point | Résultat |
|---|---|
| 1 Dossier non fiable | SE1, SE6, SE8 ; traversée de chemin impossible (noms tirés de dates et d'horodatages, jamais du contenu) |
| 2 Script Filen | SE2, SE4, SE10 ; HTTPS et somme corrects, idempotent, refus de root |
| 3 Workflows | SE3, SE11, SE12 ; jetons minimaux, épinglage complet, pas de déclencheur risqué |
| 4 Droits | Tout fichier créé en `0o600`, dossiers en `0o700`, même sous `umask 000` (annexe A) ; SE9 |
| 5 Confidentialité | Aucun texte dans les journaux sur onze chemins (annexe A) ; SE7 |
| 6 Flatpak | `wayland`, `fallback-x11`, `dri`, `ipc` : ni réseau, ni fichiers, ni bus ; dossier par le portail |
| 7 Runtime | **Non conclu** : page Flathub injoignable d'ici (section 11) |
| 8 Règles S | Aucune exception dans `src/` ; deux `noqa` justifiés dans `repo_lint.py` ; `tests/*` ignore S101, S314, S603, S607 (26 sites hors S101, tous sur des fichiers du dépôt ou des outils fixes ; le commentaire ne cite que `msgfmt`) |
| 9 Garde | SE5, SE13, et SE3 pour les tags ; échoue ouvert sans `python3` ou sur un JSON illisible (voulu) |
| 10 pCloud | 5.2 |

## 6. Détails

SE4 et SE6 à SE13 du tableau, rien de plus.

## 7. Points forts à ne pas casser

- Lecture stricte (clés et types exacts) et aucun chemin bâti depuis le contenu du dossier : pas de traversée possible.
- Fichiers créés en `0o600` par `os.open`, jamais par un `chmod` après coup ; dossiers en `0o700` ; temporaires et liens traités par nom exact, sans suivre les liens.
- Aucun texte de tâche dans les journaux ni les messages d'exception de `core` ; balisage Pango désactivé sur chaque texte de l'utilisateur.
- CI : actions par empreinte, image par digest, permissions minimales, tag vérifié avant la clé, clé limitée à un environnement ; Flatpak sans réseau ni fichiers.

## 8. Questions pour VertOurs

1. Le dossier synchronisé est-il partagé avec d'autres personnes, ou seulement entre tes appareils ? La réponse change le poids de SE1 et SE2.
2. L'environnement `release` a-t-il un relecteur obligatoire ? Une session cloud a-t-elle le droit de pousser un tag ? (SE3, non vérifiable d'ici.)
3. Filen et pCloud gardent-ils le bit exécutable et les liens symboliques ? (Syncthing oui.)
4. CodeQL est-il laissé de côté volontairement ? L'API le dit `not-configured`.
5. Le bundle `rature.flatpak` embarque-t-il la clé du dépôt, pour que ses utilisateurs reçoivent ensuite des mises à jour signées ? (Non vérifiable sans `flatpak`.)

## 9. Vu en passant, hors de cet axe

- Axe 1 : `copy_archives` sur une archive illisible ou un lien cassé lève au milieu de la jonction, après avoir créé `archive/` ; une nouvelle jonction trouve `archive/` et ne copie plus rien (probable, `core/storage.py:578-584`).
- Axe 5 : le bac à sable de `test_contrib_filen.py` n'a aucun cas d'AppImage trouvée hors de `~/Apps` (SE2 serait un test de plus).
- Axe 5 : le commentaire de `per-file-ignores` (`pyproject.toml`) ne justifie que `msgfmt`, alors que S603 couvre aussi `bash`, `git`, `shellcheck` et le garde.

## 10. Constats écartés par la contre-vérification

Aucun constat retiré. Corrections faites :

- **SE1, « sans bannière » : réfuté** pour le texte fautif. `_save` lève
  `write_failed` avant d'écrire (`core/app.py:646`), et `_perform` le lit
  après l'erreur (`ui/window.py:525`) : la bannière s'affiche. Mon test
  jetable ne regardait pas `write_failed`. Le libellé du journal reste
  faux. Pour l'imbrication en cours d'exécution, « sans bannière » tient.
- **SE1, seuil** : 10 000 niveaux environ, pas 1 000 (vérifié : 9 000
  passe, 10 000 lève, Python 3.13.18).
- **SE1, minuterie** : la relecture ne lève pas toutes les 5 secondes,
  elle s'arrête après son premier échec (rappel GLib retiré).
- **SE3, complété** : aucun relecteur sur `release` (probable),
  workflow pris dans le commit tagué, deux formes de plus qui passent le
  garde.
- **SE4, rétrogradé en détail** : déjà suivi par #245, propre à Filen
  plutôt qu'au module, et sans risque de repli silencieux.

## 11. Non vérifiable ici : test manuel pour VertOurs

Sur des copies de test, jamais sur les vraies données (CLAUDE.md §4,
règle 7).

- [ ] Ouvrir <https://docs.flathub.org/docs/for-app-authors/runtimes> : GNOME 51 est-il supporté, jusqu'à quand ? Quelle version de Python porte le runtime ?
- [ ] GitHub, Settings : règles de tags, environnement `release` (relecteur, tags autorisés), CodeQL.
- [ ] Sous Flatpak : `stat -c '%a %n' ~/.var/app/io.github.vertours.Rature ~/.var/app/io.github.vertours.Rature/.local/state/rature` (attendu : `700`).
- [ ] Filen, entre les deux PC : un fichier exécutable arrive-t-il exécutable ? Un lien symbolique est-il synchronisé ?
- [ ] Copie de test d'un `data.json` dont un texte vaut `"\ud800"` : la fenêtre s'ouvre-t-elle, la ligne s'affiche-t-elle, peut-on la renommer ? Un geste montre-t-il la bannière ?
- [ ] Copie de test d'un `data.json` fait de 10 000 crochets ouvrants puis 10 000 fermants : Rature s'arrête-t-il sans message au démarrage ?

## Annexe A. Tests jetables

Lancés par `pytest tests/revue_jetable -p no:cacheprovider --no-cov`, avec
les fixtures de `tests/conftest.py` (`XDG_STATE_HOME` isolé).

### `test_se_input.py` (SE1, SE6)

```python
PARIS = timezone(timedelta(hours=2))
NOW = datetime(2026, 12, 11, 10, 0, tzinfo=PARIS)
def clock(): return NOW

def _write_valid(data_dir):
    App.open(data_dir, clock=clock).add("first")
    return json.loads((data_dir / "data.json").read_text())

def test_deep_nesting_escapes_the_unreadable_path(data_dir):
    data_dir.mkdir()
    (data_dir / "data.json").write_text("[" * 100_000 + "]" * 100_000)
    with pytest.raises(DataFileUnreadableError):
        App.open(data_dir, clock=clock)              # RecursionError

def test_deep_nesting_in_an_archive_blocks_the_rollover(data_dir):
    _write_valid(data_dir)
    archive = data_dir / "archive"; archive.mkdir()
    (archive / "2026-12-11.json").write_text("[" * 100_000 + "]" * 100_000)
    later = NOW + timedelta(days=1)
    app = App.open(data_dir, clock=lambda: later)
    app.add("next day")                              # RecursionError
    assert (archive / "2026-12-11.json.unreadable.bak").exists()

def test_lone_surrogate_loads_then_every_write_fails(data_dir):
    data = _write_valid(data_dir)
    data["tasks"][0]["text"] = "\ud800"
    data["tasks"][0]["modified"] = "2026-12-11T08:30:00+00:00"  # gagne la fusion
    (data_dir / "data.json").write_text(json.dumps(data), encoding="ascii")
    app = App.open(data_dir, clock=clock)
    assert app.session.day.tasks[0].text == "\ud800"  # chargé
    app.add("second")                                 # UnicodeEncodeError
    # en mémoire : "second" ; sur le disque : rien de nouveau

def test_lone_surrogate_from_another_device_spreads_through_the_merge(data_dir):
    data = _write_valid(data_dir)
    app = App.open(data_dir, clock=clock)
    data["tasks"].append({**data["tasks"][0], "id": "x" * 32, "text": "\udc00"})
    (data_dir / "data.json").write_text(json.dumps(data), encoding="ascii")
    with pytest.raises(OSError):
        app.poll()                                    # UnicodeEncodeError

def test_copy_archives_follows_a_symlink_to_any_file(tmp_path):
    source = tmp_path / "old"; (source / "archive").mkdir(parents=True)
    secret = tmp_path / "id_ed25519"
    secret.write_text("-----BEGIN OPENSSH PRIVATE KEY-----\n")
    os.symlink(secret, source / "archive" / "2026-01-01.json")
    target = tmp_path / "new"; target.mkdir()
    storage.copy_archives(source=source, target=target)
    assert "PRIVATE KEY" not in (target / "archive" / "2026-01-01.json").read_text()  # échoue
```

### `test_se_filen.py` (SE2)

Charge `tests/repo/test_contrib_filen.py` par `importlib` pour réutiliser
`Computer` ; le test est recopié dans la fiche SE2.

### `test_se_logs.py` (point 5, SE7)

```python
SECRET = "SECRET-medical-appointment"

def test_no_task_text_in_the_logs_across_the_usual_paths(data_dir, caplog, monkeypatch):
    caplog.set_level(logging.DEBUG, logger="rature")
    app = App.open(data_dir, clock=lambda: NOW)
    task = app.add(SECRET); app.rename(task.id, SECRET + " bis")
    app.strike(task.id); app.unstrike(task.id)
    app.delete(task.id); app.undo_last_deletion()
    app.add_to_reserve(SECRET + " reserve")
    # un autre appareil ajoute une tâche : fusion ; puis une écriture
    # refusée (os.replace lève ENOSPC) ; puis le passage du jour
    ...
    assert SECRET not in caplog.text                  # passe

def test_an_unreadable_file_keeps_its_text_out_of_the_logs(data_dir, caplog):
    App.open(data_dir, clock=lambda: NOW).add("first")
    data = json.loads((data_dir / "data.json").read_text())
    data["tasks"][0]["modified"] = SECRET
    (data_dir / "data.json").write_text(json.dumps(data))
    with pytest.raises(DataFileUnreadableError) as raised:
        App.open(data_dir, clock=lambda: NOW)
    assert SECRET not in caplog.text                  # passe
    chain = "".join(traceback.format_exception(raised.value))
    assert SECRET not in chain                        # échoue (SE7)
```

### `test_se_modes.py` (point 4, SE9)

```python
def test_every_file_rature_creates_is_private(data_dir, state_dir, permissive_umask):  # umask 000
    App.open(data_dir, clock=lambda: NOW).add("a")
    App.open(data_dir, clock=lambda: NOW + timedelta(days=1)).add("b")
    # un data.json de tests/data/formats/v2.1.1 (version 4) : sauvegarde avant migration
    ...
    storage.copy_aside(NOW, data_dir=data_dir)
    # passe : archive 0o700 ; archive/*.json, data.json, data.json.<stamp>.bak,
    # data.json.v4.bak, private-copy.json : tous 0o600

def test_an_existing_state_folder_stays_open(state_dir, data_dir):
    state_dir.mkdir(parents=True, mode=0o755); os.chmod(state_dir, 0o755)
    App.open(data_dir, clock=lambda: NOW).add("a")
    assert stat.S_IMODE(state_dir.stat().st_mode) == 0o700   # échoue : 0o755
```

### `test_se_guard.py` (SE3, SE5, SE13)

Envoie des événements `PreToolUse` fabriqués à `autonomous_guard.py`, par
`subprocess`, sans jamais lancer les commandes. Laissées passer
(statut 0) : `sed -i 's/ruff==/ruff>=/' pyproject.toml`,
`printf '' > .github/workflows/ci.yml`,
`git checkout HEAD~5 -- .github/workflows/release.yml`,
`git push origin HEAD:refs/tags/v9.9.9`,
`gh api repos/VertOurs/Rature/git/refs --field ref=refs/tags/v9.9.9 --field sha=abc`,
`git push origin HEAD:refs/heads/main` (refusé ensuite par la règle
« Protect main » côté GitHub). Refusée (statut 2) : `git tag -l 'v2.4*'`.
