# Journal de la session autonome : compagnon Android

Session cloud du 4 décembre 2026, sur la branche `feat/android-companion`,
selon `docs/internal/CADRAGE-ANDROID.md` (la fiche, qui fait foi) et
`docs/internal/MODE-AUTONOME.md`. Avant la fusion dans `main`, le contenu
durable de ce fichier passe dans `STATE.md`, l'ADR 0011 ou la ROADMAP, et
le fichier est retiré.

## 1. Reprise

- Étape en cours : A5 (dossier, permission, copie privée, relecture,
  passage du jour). A1 à A4 sont FAITES
- Lire la fiche, puis la section « Étapes » ci-dessous
- Contrôles : voir « Référence » ci-dessous, plus ceux du compagnon,
  depuis `android/`, dans un environnement où Flet est installé
  (`pip install --group android/pyproject.toml:build`) : `mypy`,
  `pytest --cov`

## 2. Étapes

### Référence (avant toute modification)

Sur `origin/main` (`2168c15`), Python 3.13.18, sous root :

- `ruff check .`, `ruff format --check .`, `mypy` : verts
- `pytest --cov --ignore=tests/ui` : 1289 réussis, 8 ignorés (tests de
  droits, sous root), couverture 99,86 % (`core/storage.py`, échec de la
  sauvegarde avant migration : écart attendu sous root, la CI couvre ces
  lignes)
- `msgfmt` manquait, installé par `apt-get install gettext` dans le
  conteneur de la session (aucun fichier du dépôt touché)

### Faits de la fiche, revérifiés le 4 décembre 2026

Le réseau de la session refuse `flet.dev`, `docs.flet.dev`,
`foldersync.io`, `rclone.org` et `filen.io`. Sources officielles
joignables utilisées à la place : PyPI, le dépôt `flet-dev/flet` (sa
documentation `website/docs` et le code des paquets publiés, commit du
30 novembre 2026), le dépôt `rclone/rclone`, les releases de Round Sync.

| Fait de la fiche | Résultat | Source |
|---|---|---|
| Flet 1.1.4, Apache-2.0, Python 3.10 et plus | Confirmé | PyPI (`flet`) |
| Date du 26 novembre 2026 | Confirmé (release GitHub `v1.1.4`) | `flet-dev/flet` |
| `flet build apk` installe le JDK 17 et le SDK Android | Confirmé ; il télécharge aussi le SDK Flutter | `website/docs/publish/android.md`, `publish/index.md` |
| Permissions dans `[tool.flet.android.permission]` | Confirmé | `publish/android.md` |
| Option `--split-per-abi` | Confirmé, aussi `[tool.flet.android].split_per_abi` | `publish/android.md` |
| Journal adapté à GitHub Actions | Confirmé : `FLET_CLI_LOG_FORMAT=github` | `publish/index.md` |
| CPython 3.14 par défaut depuis 0.86.0 ; 3.12 à 3.14 | Confirmé. Précision : `requires-python = ">=3.13"` donne 3.14 | `CHANGELOG.md`, `publish/index.md` |
| `--python-version`, `SERIOUS_PYTHON_VERSION` | Confirmé | `CHANGELOG.md` (0.86.0) |
| `flet-permission-handler` 1.1.4, `Permission.MANAGE_EXTERNAL_STORAGE` (Android 11 et plus), `open_app_settings()` | Confirmé, dépend de `flet==1.1.4` | PyPI, code du paquet |
| rclone : Filen depuis la 1.73 | Confirmé (`versionIntroduced: "1.73"`) | `rclone/rclone`, `docs/content/filen.md` |
| Round Sync : dernière version citant rclone, la 1.68 | Confirmé (v2.5.5, « Update rclone to 1.68.0 ») | releases de `newhinton/Round-Sync` |
| FolderSync : Filen, deux sens, conflit sans action par défaut | **Non revérifié** : `foldersync.io` refusé par le réseau | |
| Application Filen : pas de synchronisation de dossier sur mobile | **Non revérifié** : `filen.io` refusé par le réseau | |
| Le dépôt : `requires-python = ">=3.13"`, `%-d` dans `core/dates.py` | Confirmé | dépôt |

Les deux faits non revérifiés concernent l'outil que VertOurs règle sur
son téléphone (D2), pas le code : rien dans le dépôt n'en dépend. L'ADR
0011 le dit.

Appris au passage, utile aux étapes suivantes (même source) :

- Sans magasin de clés, un APK « release » est signé avec la clé de
  débogage (`publish/android.md`, « Signing an Android bundle ») : c'est
  l'APK de test de D9
- `FLET_APP_STORAGE_DATA` : dossier privé et inscriptible de
  l'application, qui est aussi son dossier de travail
  (`services/storagepaths.md`)
- `page.on_app_lifecycle_state_change` et `page.app_visible` pour le
  premier plan ; `FilePicker.get_directory_path()` pour choisir un dossier

### A1. ADR, spécification, roadmap : FAITE

- Commits : `3bf361a` (documents), `54eb504` (journal), puis les
  corrections de la relecture
- `docs/adr/0011-android-companion.md`, `SPECIFICATION.md` §2.10 et
  §3.18 (et les chaînes du compagnon en §3.8), `ROADMAP.md` (chantier 11
  redécoupé), `STATE.md`
- Hors de la liste de A1, par cohérence avec les addenda précédents : un
  addendum à l'ADR 0009, qui renvoie son « risque ouvert » à l'ADR 0011.
  Le risque est tranché, pas encore validé sur un téléphone
- Relecture indépendante : aucun bloquant, six « à corriger » et onze
  détails, tous traités. Le plus important : l'ADR et la spec disaient
  l'écriture atomique acquise sur Android alors que rien n'y a été
  essayé ; `os.replace`, `fsync` du dossier et `os.link` (sauvegarde avant
  migration) sont maintenant des limites à valider (§2.10, checklist)
- CI : premier passage en échec sur le job `ui`, panne connue du runner
  (« Invalid cross-device link » pendant la mise à jour de
  `org.gnome.Sdk`), sans rapport avec des documents ; jobs relancés une
  fois, comme le prévoit `MODE-AUTONOME.md` §4 : verts à la deuxième
  tentative. Même panne, même relance et même issue sur le commit des
  corrections (`b0e9301`, exécution `47361580499`)
- Où se retrouve chaque décision : D1 à D11 dans l'ADR 0011, section par
  section, dans l'ordre de la fiche ; D2, D3, D4, D10 et D11 aussi en
  §2.10 ; l'interface en §3.18

**DÉCISIONS À VALIDER** (cas que la fiche ne prévoit pas, tranchés par ses
trois règles) :

1. **Pas de journée vide depuis le téléphone** (§2.10). Devant un fichier
   illisible, disparu ou un dossier inaccessible, le compagnon n'écrit
   rien : `Try Again` et `Choose a Folder…` seulement. Option écartée :
   reprendre les sorties du bureau (« Start Empty », « Set Aside… »,
   « Save This Device's Data »), qui écrivent dans le dossier synchronisé
   depuis l'appareil le moins bien placé pour le faire, et demandent
   trois dialogues de plus
2. **Pas de suppression depuis la réserve** (§3.18). La fiche dit
   « supprimer avec annulation », et `core` n'annule que les suppressions
   de la journée. Option écartée : supprimer de la réserve sans
   annulation, comme le bureau
3. **Pas de bannière de copies de conflit** (§3.18). L'outil visé n'en
   crée pas, le bureau la montre, et le téléphone n'a pas de quoi « ouvrir
   le dossier ». Option écartée : la bannière sans son bouton
4. **Renommer et figer hors périmètre** (§2.10) : absents de la liste de
   D4. Une liste figée sur le bureau est respectée : saisie insensible,
   avec le texte `The list is frozen.`
5. **Le champ du chemin se saisit aussi à la main** (§3.18), en plus du
   sélecteur du système : rien ne garantit ici que le sélecteur rende un
   vrai chemin sur le téléphone de VertOurs. Option écartée : le
   sélecteur seul
6. **Date longue en anglais si Android ne fournit pas la locale**
   (§2.10, limites connues) : même repli que le bureau. Option écartée :
   traduire les noms de jour et de mois dans le catalogue (19 chaînes
   par langue, et un comportement différent du bureau)

7. **Android 11 au minimum** (§2.10). La permission de D3 n'existe pas
   avant. Option écartée : un autre accès aux fichiers pour Android 10 et
   moins, soit un second chemin de code à tester
8. **Version future et dossier inutilisable : un message qui reste, pas
   une fermeture** (§2.10, §3.18). Le bureau affiche une alerte puis
   quitte (§3.6 situations 1 et 4) ; le compagnon garde le message, avec
   `Try Again` et `Choose a Folder…`, sans rien écrire. Option écartée :
   fermer l'application, ce qu'Android déconseille et qui laisse l'écran
   sans explication
9. **Pas de dossier par défaut, choix gardé dans le stockage privé**
   (§2.10). Sans dossier choisi, rien n'est affiché ni écrit. Option
   écartée : un dossier local par défaut, donc des données locales à
   « rejoindre » ensuite (les dialogues de §3.17)
10. **`Send back to the reserve` dans le menu de ligne** (§3.18), un
    bouton de ligne sur le bureau : la ligne d'un téléphone ne garde qu'un
    bouton, celui qui raye
11. **Nouveau jour en message bref** (§3.18), une bannière à fermer sur le
    bureau
12. **`Data Folder…` dans un menu de l'en-tête** (§3.18), seule entrée
13. **Neuf chaînes nouvelles** (§3.8, lignes « Compagnon Android »), à
    traduire dans les six catalogues quand le code les portera :
    traductions à relire par VertOurs
14. **La langue suit celle du téléphone** (§2.10), là où le bureau suit
    `LANGUAGE` et `LC_MESSAGES`

### A2. `core` portable : FAITE

- Commits : `f5062ef` (dates), `edb7a9f` (dossier d'état), `cad9abc`
  (test de portabilité), `db61c66` (journal), puis les corrections de la
  relecture : `d75cff7`, `8f5ac34`, `a452f19`, `4a115ce`, `482ed23`
- CI : verte au premier passage sur `db61c66` (exécution `47364545880`)
  et sur `482ed23` (exécution `47365311885`), les sept jobs, `ui` et
  `flatpak` compris
- **Dates.** `%-d` n'existe plus dans `core`. Les deux motifs du catalogue
  nomment leurs parties entre accolades (`{weekday} {day} {month}`,
  `{day} {month} {year}`) ; `strftime` ne fournit plus que les noms et
  l'année, avec des codes du C standard. Les `msgid` changent donc dans
  les six catalogues, convertis à la main, traductions inchangées au mot
  près (aucune relecture de traduction à faire)
- **Preuve que le bureau affiche le même texte** : pour la source et pour
  le vrai catalogue de chacune des six langues, 731 jours consécutifs
  comparés à l'ancien format (`tests/test_core_dates.py`,
  `tests/test_translations.py`). Les tests de l'export texte, qui
  comparent à `strftime("%A %-d %B")`, passent sans avoir été touchés
- **Dossiers.** Le dossier de données était déjà un paramètre partout. Le
  dossier d'état (copie privée) le devient : `state_dir` sur les quatre
  fonctions de `storage` et sur `App.open` et `App.start_empty`. Sans
  lui, le dossier XDG comme avant : le bureau n'appelle rien autrement
- **Test de portabilité** (`tests/test_core_is_portable.py`) : `core`
  n'importe que lui-même et une courte liste de modules standard
  portables ; aucun code `strftime` à drapeau (`%-d`, `%_H`...)
- **Tests existants modifiés, et pourquoi** (D8 change ce qu'ils
  vérifient, la syntaxe des motifs du catalogue) :
  `tests/test_core_dates.py`, quatre tests qui injectaient un format
  `strftime` à la place du catalogue injectent le même motif en parties
  nommées, textes attendus inchangés ;
  `tests/test_translations.py::test_translated_date_formats_keep_the_source_codes`
  compare désormais les parties nommées au lieu des codes `strftime`.
  Aucun seuil touché, aucun test retiré
- Contrôles locaux : `ruff`, `mypy` verts ; 1310 tests réussis, 8 ignorés
  (root), couverture 99,86 %, même écart qu'à la référence
- **Relecture indépendante** : aucun bloquant, quatre « à corriger », tous
  traités, et onze détails.
  1. Le passage de `state_dir` par `App.start_empty` quand un fichier est
     arrivé entre-temps n'avait pas de test (une mutation passait) : test
     ajouté, la mutation échoue maintenant
  2. **Une raison fausse.** Le code, les tests et les documents disaient
     `%-d` absent de la bibliothèque C d'Android. C'est faux : bionic le
     connaît (`libc/tzcode/strftime.c`, lu le 4 décembre 2026). `%-d`
     reste une extension hors des normes C et POSIX, et la fiche (D8)
     demande son retrait : la décision tient, sa raison est reformulée
     partout. Le corps du commit `f5062ef` garde la phrase fausse
     (« which the C library of Android does not have ») : l'historique ne
     se réécrit pas
  3. La preuve « même texte qu'avant » exigeait une ligne par langue de
     `LINGUAS` : une septième langue aurait dû s'inventer un passé. Elle
     ne porte plus que sur les six langues du jour
  4. La checklist manuelle n'avait aucune ligne pour le bureau : ajoutée
- Détails traités : noms de tests qui promettaient « aucun code propre à
  GNU » alors qu'ils n'interdisent que les drapeaux ; `src/rature/__init__.py`
  ajouté aux fichiers lus par le test de portabilité ; l'ADR 0011 décrit
  les parties nommées ; « motif » et « Data paths » dans la spec et
  l'architecture
- Détails laissés : le test de portabilité recouvre
  `tests/test_core_has_no_gtk.py`, gardé parce que l'ADR 0002 le cite ;
  il cherche dans le texte brut, donc un `%-d` écrit dans un commentaire
  de `core` serait refusé (dit dans le test) ; `__import__` et `exec` le
  contournent, ce qui ne s'écrit pas par mégarde ; les tests de
  traduction appellent la fonction privée `dates._fill` ; le nom
  `test_translated_date_formats_keep_the_source_codes` est gardé pour ne
  pas renommer un test existant ; le commit `cad9abc` porte un
  paragraphe de `docs/ARCHITECTURE.md` qui relevait de `edb7a9f`
- À verrouiller en A5 : sans `state_dir`, `storage` se replie sur le
  dossier XDG sans rien dire ; un test de présentation doit prouver que
  le compagnon le passe toujours

**DÉCISION À VALIDER**

15. **Des parties nommées plutôt qu'un format `strftime` corrigé.** La
    fiche demande « un formatage portable ». Option écartée : garder
    `%A %-d %B` dans le catalogue et remplacer `%-d` à la main avant
    `strftime`, ce qui laissait `%-d` dans `core`, que le test de A2 doit
    interdire. Autre option écartée : `%A {day} %B`, qui mélange deux
    syntaxes pour les traducteurs. À savoir pour trancher : Android
    connaît `%-d` (relecture, point 2). Le changement des `msgid` dans
    les six catalogues découle donc de la fiche et du critère de A2, pas
    d'un plantage constaté

### A3. Squelette `android/` et première tranche Jour : FAITE

- `android/` : `pyproject.toml` (Flet 1.1.4, identifiant
  `io.github.vertours.rature`), `stage.py`, `src/main.py`,
  `src/rature_android/` (`companion.py`, `day.py`, `language.py`,
  `view.py`), `tests/`
- **Ce que fait la tranche** : ouvre les données, affiche la date longue
  et la liste (rayées au-dessus), ajoute, raye. Un échec ne reste jamais
  muet : bandeau d'échec d'écriture, message bref (geste refusé sur des
  données changées ailleurs), ou message bloquant avec `Try Again`
  (fichier illisible, disparu, version plus récente, dossier
  inutilisable). Une liste figée sur le bureau rend la saisie insensible.
  La langue est la première du téléphone, avec les catalogues du bureau
- **Partage du `core` (D6, « au choix de l'étape A3, justifié »)** : copie
  au moment de la construction, par `android/stage.py`. `flet build`
  n'empaquette que `android/src` ; une dépendance locale demandait un
  système de construction au `pyproject.toml` racine, qui n'en a pas
  exprès et ne doit pas changer. Justifié dans l'ADR 0011. Le script
  copie aussi `rature/i18n.py` (l'aide de locale du lanceur, sans `gi`),
  réutilisée plutôt que réécrite, et compile les six catalogues
- **Où vivent les données de la tranche** : dans le stockage privé de
  l'application (`FLET_APP_STORAGE_DATA`), parce que la file met le choix
  du dossier et la permission en A5. Ce n'est pas l'état final : la spec
  (§2.10) dit « pas de dossier par défaut », A5 le remplace. La copie
  privée va déjà dans le stockage privé (`state_dir`), testé
- **Aucune chaîne nouvelle** : les dix-sept textes de la tranche existent
  déjà dans les six catalogues. `po/POTFILES.in` liste les deux modules
  du compagnon qui appellent `_()` ; les références `#:` des catalogues
  ne sont pas retouchées à la main, le prochain
  `meson compile -C build rature-update-po` les ajoutera
- **Contrôles du compagnon** (Python 3.13, Flet 1.1.4 installé hors du
  dépôt) : `mypy` strict vert sur les six modules ; `pytest --cov` : 67
  tests, 100 % des branches hors `view.py`. La vue a ses tests aussi
  (chaque état se construit avec les bons textes, l'ajout, le démarrage),
  sans compter dans la couverture
- **Essai réel de la vue, en local** : lancée dans un navigateur (Flet
  en mode web, Chromium piloté par Playwright), elle affiche la date, la
  liste vide, ajoute deux tâches, en raye une ; `data.json` et la copie
  privée sont écrits ; avec un navigateur en français, le message
  bloquant d'un fichier illisible s'affiche en français. Ce n'est pas un
  téléphone : le rendu sur Android reste à contrôler (checklist)
- **Construction de l'APK** : pas dans cette session (ni Flutter ni SDK
  Android, comme la fiche le prévoit), ce sera la CI de A4
- **Test existant modifié, et pourquoi** : `tests/test_versions.py`
  compare une source de plus, `android/pyproject.toml`. Rien de retiré
- Commits : `805a8c0` (projet et `stage.py`), `2af6a4f` (`companion`),
  `fc90da8` (`day`), `96d9984` (`language`), `98202d2` (vue), `378e0da`
  (documents), `6a7aa2a` (journal), puis les corrections de la relecture :
  `76c3d96`, `ed520d4`, `ff660a2`, `219c1dc`, `853c3fa`, `5905189`,
  `0b5e37d`
- CI : verte au premier passage sur `0b5e37d` (exécution `47371954664`,
  les sept jobs). Sur `6a7aa2a` (exécution `47371447472`), le job `ui` a
  échoué sur la panne connue du runner (« Invalid cross-device link »
  pendant la mise à jour de `org.gnome.Sdk`, avant tout test) ; pas de
  relance, le commit suivant porte le même code et passe. La CI ne lance
  pas encore les tests du compagnon : c'est A4
- **Relecture indépendante** : aucun bloquant, quatre « à corriger » et
  neuf détails. Vingt-huit mutations essayées par le relecteur, vingt-cinq
  tuées ; les trois survivantes étaient dans la vue (point 2).
  1. Après un ajout qui tombe sur une lecture en échec, la vue demandait
     le focus à une zone de saisie que le message bloquant venait de
     remplacer : erreur ou attente sans fin côté Flet. Corrigé, avec son
     test
  2. Le geste « ajouter » de la vue et son démarrage n'avaient aucun
     test. Ajoutés : ajout, texte vide, lecture en échec, démarrage en
     français et sans langue
  3. Le stockage privé de la tranche n'était pas marqué comme provisoire.
     Il l'est maintenant dans le code (`companion.py`, `view.py`), dans
     `docs/ARCHITECTURE.md` et en décision 21
  4. Liste figée : la saisie devient insensible mais garde le texte
     `Add a task…`, là où §3.18 veut `The list is frozen.`. Reporté en
     A6, avec les autres chaînes nouvelles et leurs traductions. En A3
     une liste figée ne peut pas arriver (données privées, pas de verrou)
- Détails traités : `stage.py` refuse de copier vers `src/`, qu'il
  effacerait ; `mypy` lit le `core` depuis `src/` comme `pytest` ;
  `rature/i18n.py`, copié avec le `core`, est tenu à la bibliothèque
  standard par un test ; `android` ajouté aux portées de commit de
  `CONTRIBUTING.md`
- Détails laissés, avec leur étape : rien n'oblige à lancer `stage.py`
  avant `flet build` (A4 : le workflow le lance) ; la disposition `data/`
  et `state/` est écrite dans la vue (A5 : elle passe dans la
  présentation avec le choix du dossier) ; si l'appareil ne répond pas à
  `get_device_info()`, le démarrage attend (à voir sur le téléphone,
  checklist) ; tant que l'application reste ouverte, le jour ne passe
  pas à 04:00 (A5, relecture et passage du jour)

**DÉCISIONS À VALIDER**

16. **Le compagnon porte la version du bureau** (`2.3.0` aujourd'hui),
    dans `android/pyproject.toml`, et `tests/test_versions.py` l'exige.
    Une montée de version touche donc un fichier de plus. Option
    écartée : une version propre au compagnon, à faire correspondre à la
    main avec le format de données
17. **Un ajout dont l'écriture échoue reste dans la zone de saisie**,
    comme sur le bureau, alors que la tâche est déjà dans la liste à
    l'écran (`App` n'annule pas un geste dont l'écriture échoue). Un
    second appui sur Entrée l'ajouterait deux fois. Option écartée :
    vider la saisie, qui s'écarterait du bureau
18. **Une tâche rayée n'a pas de bouton** dans cette tranche : dérayer
    arrive en A6
19. **`flet[cli]`** (l'outil `flet build`) est déclaré dans un groupe
    `build` de `android/pyproject.toml`, à la même version que `flet`.
    La fiche (D7) nomme `flet` et `flet-permission-handler` ; l'outil de
    construction fait partie du même projet et D1 le suppose. Il n'entre
    pas dans l'APK
20. **`dependabot.yml` ne suit pas `android/pyproject.toml`**, et une
    session autonome ne peut pas le modifier. À ajouter par VertOurs s'il
    veut les montées de version de Flet en PR
21. **État provisoire de A3, contraire à §2.10 jusqu'à A5** : la tranche
    ouvre un dossier du stockage privé comme un premier lancement du
    bureau (dossier créé, journée vide née sur le téléphone). La file de
    la fiche met le choix du dossier et la permission en A5, et sans
    permission le stockage privé est le seul endroit inscriptible. Option
    écartée : avancer en A3 l'écran du dossier de A5, donc deux étapes en
    une. Sans danger pour la suite : une copie privée liée à ce dossier
    est ignorée dès qu'un autre dossier est ouvert

### A4. Workflow `android.yml`, APK de test : FAITE

- Fichier créé : `.github/workflows/android.yml`, le seul de `.github/`
  qu'une session peut créer. Deux jobs :
  - `companion` : `mypy` et `pytest --cov` du compagnon, depuis
    `android/`, avec le groupe `dev` de la racine et le groupe `build` du
    compagnon. Il ne s'appelle pas `test` : la règle de `main` exige un
    contrôle de ce nom venu de `ci.yml`
  - `apk` (après `companion`) : `python stage.py`, `flet build apk --yes
    --verbose`, contrôle que le dossier empaqueté contient le `core` et
    le catalogue de chaque langue de `po/LINGUAS`, taille, puis artefact
    `rature-android-test-apk` (`rature.apk` et sa somme SHA-1)
- Déclenchement : `pull_request` et `push` sur `main`, seulement quand un
  fichier dont l'APK est fait change (`android/`, le `core`,
  `rature/i18n.py`, `po/`, le `pyproject.toml` de la racine, le workflow),
  plus un lancement à la main (`workflow_dispatch`). Un test du
  compagnon (`android/tests/test_layout.py`) échoue si un chemin que
  `stage.py` copie manque à ce filtre
- Répétition avant de pousser : les commandes d'installation et de
  contrôle du job `companion` ont tourné ici dans un environnement neuf
  (pip 26.3) : `mypy` vert, 67 tests, 100 % des branches. La construction
  de l'APK ne peut pas se répéter ici (pas de SDK Flutter ni Android)
- Première exécution (47373249359, commit `0f59fe9`) : verte du premier
  coup. `companion` 38 s, `apk` 9 min 37 s. Python embarqué : 3.14.10,
  comme l'annonçait la fiche (`requires-python = ">=3.13"` donne 3.14).
  Lu dans son journal : `flet build` télécharge Flutter 3.47.9 et un
  JDK 17 (celui de l'image n'est qu'un JRE à ses yeux), et reprend le SDK
  Android de l'image
- Deuxième exécution (47375386776, commit `55ce02e`), avec le contrôle du
  dossier empaqueté : verte. Le dossier contient `main.pyc`,
  `rature/core`, `rature/i18n.pyc`, `rature_android` et `locale/` pour
  les six langues : `flet build` prend bien ce que git ignore
- **Taille : `rature.apk` 144 806 958 octets (145 Mo)**, pour les trois
  architectures (arm64-v8a, armeabi-v7a, x86_64) ; l'artefact compressé
  fait 65 Mo à télécharger. L'écart vient des bibliothèques natives,
  stockées sans compression dans l'APK (emballage moderne d'Android, noté
  par la documentation de Flet)
- Signature : sans clé fournie, l'APK de version est signé avec la clé de
  débogage (fait de la fiche, D9). Deux conséquences, à confirmer sur le
  téléphone :
  - très probable, non vérifié ici : une machine de CI neuve crée sa clé
    de débogage à chaque exécution, donc deux APK de test de deux
    exécutions n'ont pas la même signature. Android refuse alors
    d'installer l'un par-dessus l'autre : il faut désinstaller le
    précédent
  - de même, plus tard, pour passer de l'APK de test à un APK signé avec
    la vraie clé
  - désinstaller efface le stockage privé : le choix du dossier, la
    permission et la copie privée (ADR 0010). Les données, elles, sont
    dans le dossier synchronisé. Une clé de test stable éviterait cela,
    mais ce serait un secret du dépôt : décision de VertOurs, pas d'une
    session
- Avertissement lu dans le journal de construction, sans effet et hors de
  portée du dépôt : Flutter annonce la fin prochaine de la prise en charge
  du greffon Gradle 8.13.2 que le gabarit de Flet 1.1.4 utilise. À revoir
  à la prochaine version de Flet
- Non vérifié ici : le contenu de l'APK lui-même. La session ne peut pas
  télécharger l'artefact (l'hôte de stockage des artefacts est hors de la
  politique réseau, action refusée et non contournée). Le contrôle
  « core et catalogue présents » se fait donc dans le job, sur le dossier
  que la construction empaquette. L'installation et le lancement restent
  au test sur le téléphone
- Documents : `docs/ARCHITECTURE.md` et `CONTRIBUTING.md` décrivent le
  workflow, `STATE.md`, `ROADMAP.md`. `CHANGELOG.md` inchangé : rien ne
  change pour l'utilisateur, la ligne « Not distributed yet. » reste vraie
- Détail de A3 soldé : « rien n'oblige à lancer `stage.py` avant
  `flet build` » : le workflow le lance et vérifie son résultat
- Commits : `0730d41` (contrôles du compagnon), `0f59fe9` (APK),
  `55ce02e` (contrôle du dossier empaqueté), puis après la relecture
  `ffa52b0`, `8985b98`, `7e0a8aa`, `7d2e8c8` et les commits du journal
- Relecture par un sous-agent neuf (`git diff 3da2117..HEAD`) : aucun
  bloquant, aucun écart avec la fiche, l'ADR ou la spécification. Trois
  points à corriger, tous dans les documents, traités :
  1. `STATE.md` annonçait un lien que le journal ne portait pas : les
     exécutions sont maintenant citées par numéro
  2. Le journal disait A4 FAITE avant la relecture et la CI du dernier
     commit : l'étape n'est close qu'au commit de clôture, comme A3
  3. La clé de débogage change sans doute à chaque exécution : écrit dans
     « Signature » ci-dessus et dans la checklist
- Détails traités : le commentaire du workflow disait que `flet build`
  installe le JDK et le SDK Android, alors qu'il ne télécharge que ce qui
  manque ; le contrôle du dossier empaqueté cherchait le seul catalogue
  français sous un nom qui les promettait tous ; rien ne liait le filtre
  de chemins à `stage.SHARED` (un test le fait) ; `workflow_dispatch` et
  les conséquences du filtre manquaient à la décision 24 ;
  `CONTRIBUTING.md` et `docs/ARCHITECTURE.md` décrivaient le
  déclenchement à peu près ; documents publics et journal partageaient un
  commit, pas encore poussé, refait en deux
- Détails laissés : le contrôle porte sur le dossier que la construction
  empaquette, pas sur l'APK lui-même (voir « Non vérifié ici ») ; la
  rétention de l'artefact reste celle par défaut (section « Idées »)
- CI du commit `fdd2613`, après les corrections :
  - workflow « Android » (47377606610) : `companion` et `apk` verts, les
    six catalogues trouvés dans le dossier empaqueté. Artefact
    `rature-android-test-apk`, 65 Mo, gardé jusqu'au 4 mars 2027 :
    <https://github.com/VertOurs/Rature/actions/runs/47377606610>
  - workflow « CI » (47377606547) : `flatpak` et `ui` rouges au premier
    essai sur la panne connue de la machine (`Failed to update
    org.gnome.Sdk: Invalid cross-device link`, avant toute construction
    et tout test), verts après une relance des jobs en échec ; les autres
    jobs verts dès le premier essai
- Critère de la fiche : CI verte, APK téléchargeable (artefact
  ci-dessus), taille notée (145 Mo)

**DÉCISIONS À VALIDER**

22. **Un seul APK pour toutes les architectures** (145 Mo), qui
    s'installe sur n'importe quel téléphone sans rien choisir. Option
    écartée : `--split-per-abi`, trois APK d'un tiers de la taille
    environ, dont il faut prendre le bon (arm64-v8a pour presque tous les
    téléphones récents). À reprendre pour l'APK publié si la taille gêne
23. **`pip` plutôt que `uv`** dans le workflow. L'exemple de la
    documentation de Flet passe par `uv` et l'action `astral-sh/setup-uv` ;
    `flet-cli` n'exige pas `uv`, et `ci.yml` utilise déjà `pip install
    --group`. Pas de nouvelle action à épingler ni à suivre
24. **Filtre de chemins et lancement à la main** : une PR qui ne touche
    que la documentation ne reconstruit pas l'APK (10 minutes de machine).
    `workflow_dispatch`, que la fiche ne nomme pas, permet de construire
    un APK sans rien pousser. Conséquences à connaître :
    - un job `companion` rouge ne bloque pas la fusion : la règle de
      `main` n'exige que `test`. Une PR qui change `core` et casse le
      compagnon peut être fusionnée, il faut regarder le workflow
      « Android »
    - le workflow ne peut pas devenir un contrôle exigé tel quel : une PR
      hors de ces chemins l'attendrait sans fin
    - une montée de version Dependabot du `pyproject.toml` de la racine
      lance une construction d'APK

    Option écartée : le lancer sur toute PR
25. **Python 3.14 sur la machine de CI** pour les contrôles du compagnon :
    c'est la version que l'APK embarque. `ci.yml` teste le `core` en 3.13
    et 3.14

### Checklist du test manuel (à compléter d'étape en étape)

Reprise de la fiche, plus ce que la relecture de A1 a relevé. Rien de tout
cela n'est vérifiable dans une session cloud.

- [ ] **Sur le bureau, après A2** (seule étape qui touche le bureau) :
      en français puis dans une autre langue, les dates sont les mêmes
      qu'en `2.3.0` : titre du Jour, titre et barre latérale des
      archives, colonne Day des Statistiques, copie en texte. Les tests
      le prouvent jour par jour, mais ici en locale C seulement
- [ ] Télécharger l'artefact `rature-android-test-apk` de la dernière
      exécution du workflow « Android » sur la PR (connecté à GitHub ; un
      zip de 65 Mo), en extraire `rature.apk`, l'installer (source
      inconnue autorisée), accorder « Accès à tous les fichiers ». Si un
      APK de test d'une exécution précédente est déjà installé, le
      désinstaller d'abord (signature différente, voir A4)
- [ ] Installer et régler l'outil de synchro (D2) : un dossier du
      téléphone en deux sens avec le dossier Filen de Rature, conflit
      réglé sur « le plus récent », exclusion de `.*.tmp`, exemption
      d'économie de batterie
- [ ] Choisir ce dossier dans le compagnon : les tâches du bureau
      s'affichent
- [ ] Rayer sur le téléphone : la tâche est rayée sur le bureau après la
      synchro, et l'inverse
- [ ] L'écriture marche vraiment dans le dossier synchronisé : après un
      geste, pas de bandeau « Changes could not be saved to disk. », et
      aucun fichier `.data.json.*.tmp` ne reste dans le dossier
      (`os.replace` et `fsync` du dossier)
- [ ] La date de l'en-tête est celle du jour, dans quelle langue
- [ ] L'interface est dans la langue du téléphone (français attendu)
- [ ] La zone de saisie reste visible quand le clavier s'ouvre, et garde
      le focus après un ajout
- [ ] Noter la taille de l'APK et le délai de synchro observé
- Non testable cette fois : `os.link` (sauvegarde avant migration), qui ne
  sert qu'au prochain changement de format. À essayer avant celui-ci

## 3. Idées

Rien de codé (règle 9 de `CLAUDE.md`).

- Noms de jour et de mois pris au catalogue sur le téléphone, si la date
  en anglais gêne à l'usage (décision à valider 6)
- Cache de `pip` et du SDK Flutter dans `android.yml`, si les 10 minutes
  de construction gênent
- Un APK par architecture pour la version publiée (décision à valider 22)
- `retention-days` sur l'artefact de l'APK : 65 Mo gardés 90 jours à
  chaque exécution, comme le bundle du job `flatpak` de `ci.yml`
- Une clé de test stable pour l'APK de test (secret à créer par VertOurs),
  si désinstaller à chaque essai gêne

## 4. Fin de session

À écrire en fin de session.
