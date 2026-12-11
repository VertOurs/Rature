# Revue de code, axe 5 sur 8 : tests, CI et build

**EN COURS** : checklist 1 à 8 faite. Reste : contre-vérification par un
sous-agent neuf, version finale.

## 1. En-tête

- **Axe** : 5 sur 8, tests, CI et build
- **Date** : 11 décembre 2026
- **Commit** : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (main, #259 et #260 compris)
- **Branche** : `review/05-tests`
- **Fichiers lus** : `CLAUDE.md`, `CONTRIBUTING.md`, `pyproject.toml`,
  `meson.build`, `src/meson.build`, `data/meson.build`,
  `.github/workflows/ci.yml`, `.github/workflows/release.yml`,
  `.github/dependabot.yml`, `core/merge.py`, `core/storage.py` en entier ;
  `core/app.py` par extraits ; `tests/conftest.py`, `tests/ui/conftest.py`,
  `build-aux/ui-tests.sh`, `build-aux/aur/PKGBUILD` et `.SRCINFO`,
  `build-aux/copr/rature.spec`, `build-aux/mageia/rature.spec`, manifeste
  Flatpak ; dans `tests/`, les fichiers cités plus bas (en entier pour
  `test_core_merge.py`, `test_core_has_no_gtk.py`, `test_core_export.py`,
  `test_versions.py`, `test_packaging.py`, par extraits ailleurs) ;
  `STATE.md` (section « Avancement »), `ROADMAP.md` (par mots-clés),
  `MODE-AUTONOME.md` §2. Les 120 tests d'interface sont recensés par leur
  nom, pas lus un par un
- **Contrôles de référence** (conteneur Ubuntu, Python 3.13.18, sous root) :
  - `ruff check .` : aucun défaut ; `ruff format --check .` : 131 fichiers conformes
  - `mypy` : aucun défaut, 13 fichiers
  - `pytest --cov --ignore=tests/ui` : sans `msgfmt`, 13 échecs (tous dans
    `tests/static/test_translations.py`, écart connu) ; `gettext` installé par
    apt, puis **1370 passés, 8 ignorés (droits sous root), couverture 100 %**
    (1832 instructions, 376 branches), six fois de suite. Les 8 tests ignorés
    passent sous un utilisateur ordinaire (231 passés sur leurs 4 fichiers)
  - `meson setup`, `compile`, `test` sur l'archive du commit (comme un
    paquet) : 4 tests sur 4, dont `pytest` (11 s)
- **CI du commit** : 7 jobs verts (`lint`, `test-python` 3.13 et 3.14,
  `test`, `meson`, `flatpak`, `ui`)

## 2. Verdict

Suite solide : 6 mutants sur 10 tués par des tests précis, aucun test
dépendant de l'ordre, du fuseau ou de la locale, format disque verrouillé
par des échantillons de chaque version publiée. Aucun constat bloquant.
Les trois plus graves : `conftest.py` n'isole pas `XDG_DATA_HOME` (un test
qui oublie `data_dir=` écrit dans les vraies données, TE1) ; la durabilité
`fsync` de l'ADR 0003 n'est vérifiée par aucun test (TE2) ; une règle de
fusion (trace contre journal) peut régresser sans test rouge (TE3).

## 3. Tableau des constats

| ID | Gravité | Confiance | fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| TE1 | À corriger | prouvé | `tests/conftest.py:10` | Seul `XDG_STATE_HOME` est isolé : sans `data_dir=`, un test lit et écrit `~/.local/share/rature` | Non |
| TE2 | À corriger | prouvé | `src/rature/core/storage.py:192`, `:201` | Retirer l'un ou l'autre `fsync` de l'écriture atomique ne fait échouer aucun test (mutants S1, S2) | Non |
| TE3 | À corriger | prouvé | `src/rature/core/merge.py:185` | `max` devient `min` entre trace du jour et journal : aucun test rouge, alors qu'une tâche se retrouve dans Jour et Demain (mutant M2) | Non |
| TE4 | À corriger | prouvé | `src/rature/core/merge.py:362`, `tests/core/test_core_app_merge.py:182` | Règle « le plus ancien `(modified, id)` garde son numéro » non verrouillée ; tuée une fois sur deux, au hasard des `uuid4` | Non |
| TE5 | À corriger | prouvé | `tests/core/test_core_app_merge.py:231` | Deux PC aux horloges décalées : seul le message de journal est testé ; un PC en avance d'un jour clôt la journée de l'autre, sans test | Non |
| TE6 | À corriger | probable | `.github/workflows/release.yml:30` | La release signe et publie tout tag `vX.Y.Z` existant sans lancer de test ni lire l'état de la CI ; aucun ruleset de tags | Non |
| TE7 | À corriger | prouvé | `.github/workflows/ci.yml:79`, `meson.build:35` | La cible Meson `pytest`, celle que lancent les `%check` des paquets, ne tourne jamais en CI | Non |
| TE8 | À corriger | prouvé | `.github/workflows/ci.yml:118` | Jobs exigés `ui` et `flatpak` tombés 10 fois sur 66 exécutions pour Flathub (redirections, `--or-update` sur un SDK déjà installé) | Non |

## 4. Fiches des constats

### TE1. Le dossier de données réel n'est pas isolé des tests

- **Scénario** : un contributeur (ou l'agent) écrit un test qui appelle
  `storage.save(store)` ou `App.open()` sans `data_dir=`. `xdg_data_dir()`
  lit `XDG_DATA_HOME`, non défini par `conftest.py`, et retombe sur
  `~/.local/share/rature`. Le test remplace le `data.json` de la personne
  qui lance `pytest`.
- **Pourquoi** : l'auteur utilise l'application ; `CLAUDE.md` §5.5 interdit
  de toucher à ces données. La protection repose sur la discipline de
  chaque appel ; la fixture autouse existe déjà pour l'état privé, pas pour
  les données. Aujourd'hui, aucun test n'écrit là (seuls deux tests de
  chemin passent par `xdg_data_dir`, relevé par contexte de couverture).
- **Preuve** : `test_env_a_test_without_data_dir_reaches_the_real_data_folder`
  (annexe A) : `AssertionError: PosixPath('/root/.local/share/rature/data.json')`.
- **Piste** : faire pointer aussi `XDG_DATA_HOME` (et par prudence `HOME`)
  vers un dossier jetable dans la fixture autouse.
- **Effort** : S

### TE2. La durabilité de l'écriture atomique n'est pas testée

- **Scénario** : un refactoring retire `os.fsync(handle.fileno())`
  (`storage.py:192`) ou `_fsync_dir(path.parent)` (`storage.py:201`). Les
  581 tests qui passent par là restent verts. Après une coupure de courant,
  `data.json` peut être vide ou revenir à l'ancienne version.
- **Pourquoi** : l'ADR 0003 promet « flush, fsync du fichier, replace, fsync
  du dossier ». Rien ne le vérifie ; les seuls bouchons de `os.fsync`
  (`test_core_no_hard_link.py:122`, `:188`) servent à simuler un disque
  plein. Même raisonnement, non prouvé, pour les `_fsync_dir` de
  `storage.py:300`, `:560`, `:585` et `:586` (confiance : probable).
- **Preuve** : mutants S1 et S2 survivants (section 5.1) ; le test jetable
  `test_s1_s2_save_syncs_the_file_before_the_rename_and_the_folder_after`
  enregistre la séquence `fsync(tmp)`, `replace(main)`, `fsync(dossier)` et
  tue les deux mutants.
- **Piste** : un test qui enveloppe `os.fsync` et `os.replace` et vérifie
  l'ordre des appels, pour `save`, `archive`, la copie privée et la
  sauvegarde avant migration.
- **Effort** : S

### TE3. Trace du jour contre entrée du journal : règle non verrouillée

- **Scénario** : appareil A supprime `t` à midi, puis fusionne avec C qui
  l'avait envoyée vers Demain le soir : A porte l'entrée du journal (midi)
  et la trace du jour (soir). B, qui n'a vu ni l'un ni l'autre, renomme `t`
  à 15 h. Fusion de A et B : la trace du soir doit l'emporter. Avec `min`
  au lieu de `max` (`merge.py:185`), `t` revient dans le jour **et** reste
  dans Demain.
- **Pourquoi** : une régression sur cette ligne duplique une tâche sans
  qu'aucun des 439 tests concernés ne le voie. Les tests T1 à T3
  (symétrie, idempotence, convergence) passent avec n'importe quelle règle
  déterministe.
- **Preuve** : mutant M2 survivant ; `test_m2_a_later_trace_beats_an_earlier_deletion_entry`
  (annexe A) passe sur le code réel et échoue sur le mutant.
- **Piste** : ajouter ce scénario aux tests R5 de `test_core_merge.py`.
- **Effort** : S

### TE4. Renumérotation : règle non verrouillée, tuée par hasard

- **Scénario** : la clé de tri de `_renumber` (`merge.py:362`) passe de
  `(modified, id)` à `(id, modified)`. Dans `test_core_merge.py`, les deux
  tests de numéros (`:403`, `:416`) ont des identifiants rangés comme leurs
  heures (`"e"` avant `"l"`, ou heures égales) : aucun ne voit la
  différence. Seul `test_a_merge_is_logged_with_counts_and_no_text`
  (`test_core_app_merge.py:182`) la voit, quand les `uuid4` tirés par `App`
  tombent dans le mauvais ordre.
- **Pourquoi** : règle de l'ADR 0010 (« The day ») visible par
  l'utilisateur (la tâche n° 3 depuis le matin devient n° 4). Plus
  largement, les tests de niveau `App` empruntent des chemins différents
  d'une exécution à l'autre : un échec y serait difficile à reproduire.
- **Preuve** : sur 8 exécutions du test de journal contre le mutant, 5
  échecs et 3 succès. `test_m4_the_earlier_task_keeps_a_shared_number_whatever_its_id`
  (annexe A : `"z"` à 8 h, `"a"` à 11 h) tue le mutant à chaque fois.
- **Piste** : ce test dans `test_core_merge.py` ; pour les tests `App`,
  envisager la fixture `seeded_ids` déjà utilisée par les tests aléatoires.
- **Effort** : S

### TE5. Horloges décalées entre deux PC : chemin sans test

- **Scénario** : PC A à la bonne date (lundi), PC B réglé par erreur sur
  mardi. B ajoute une tâche. A relit : la fusion fait passer la journée de
  A au mardi. Lundi est archivé (tâches rayées), la tâche non rayée part en
  réserve, et ce que A ajoute ensuite, lundi, tombe dans le jour de mardi.
- **Pourquoi** : c'est le comportement prévu par l'ADR 0010 (« Two versions
  at different dates »), mais seul le message « time in the future »
  (4, 5, 6 minutes) est testé. Ni ce cas de date, ni le décalage de
  quelques heures (dernière modification réelle perdue face à une plus
  ancienne mieux datée) ne sont épinglés : une évolution de la fusion
  pourrait changer ce comportement sans test rouge.
- **Preuve** : `test_path_a_device_whose_date_is_a_day_ahead_closes_the_others_day`
  (annexe A), sortie : `day: 2026-12-08 archives: [2026-12-07]`,
  `tasks: [('from the wrong clock', False), ('added on Monday, after the merge', False)]`,
  `reserve: ['still to do']`.
- **Piste** : un ou deux tests « deux appareils » qui figent le
  comportement voulu, une fois la question 1 (section 8) tranchée.
- **Effort** : M

### TE6. La release ne vérifie ni tests ni CI

- **Scénario** : un tag `v2.4.2` poussé par erreur sur un commit hors de
  `main`, ou dont la CI est rouge. `check-tag` vérifie la forme et
  l'existence du tag, puis `build` construit, signe avec la clé du dépôt
  Flatpak et publie sur Pages ; aucun job ne lance de test (le module
  Flatpak n'a pas `run-tests`).
- **Pourquoi** : « never a release without green CI » (`CONTRIBUTING.md`)
  ne tient qu'à la mémoire. L'API ne montre qu'un ruleset, de cible
  `branch` (`~DEFAULT_BRANCH`) : les tags ne sont pas protégés. Les
  protections de l'environnement `release` (relecteurs, branches
  autorisées) n'ont pas pu être lues (API refusée par le proxy) : d'où
  « probable ».
- **Preuve** : `gh api repos/VertOurs/Rature/rulesets` : un seul ruleset,
  `"target":"branch"` ; `release.yml:30-45` et `:47-112` sans étape de test.
- **Piste** : refuser dans `check-tag` un commit qui n'est pas dans `main`
  ou dont les check runs exigés ne sont pas verts ; ou un ruleset de tags.
- **Effort** : S

### TE7. Le chemin `%check` des paquets n'est pas exercé en CI

- **Scénario** : les specs COPR et Mageia lancent `%meson_test`, le
  `PKGBUILD` `meson test` ; donc la cible `pytest` de `meson.build:35-43`
  (`pytest -q tests/core tests/static`). Le job `meson` ne lance que les
  trois validations de métadonnées (`ci.yml:79-81`) et n'installe pas
  pytest. Un test de `tests/static` qui demanderait un outil absent des
  `BuildRequires`, ou une option de pytest plus récente que celle des
  distributions, casserait les paquets sans alerte.
- **Pourquoi** : les constructions en conteneur datent du 15 septembre 2026
  (`ROADMAP.md`, chantier 6) ; depuis, `tests/static` a changé. Aujourd'hui
  la cible passe (constat local), mais rien ne le garantit à la prochaine
  PR.
- **Preuve** : lecture de `ci.yml:71-81` ; essai local sur l'archive du
  commit : `4/4 rature:pytest OK 11.44s`.
- **Piste** : installer pytest dans le job `meson` et laisser
  `meson test` lancer toutes ses cibles.
- **Effort** : S

### TE8. Jobs exigés fragiles face à Flathub

- **Scénario** : `ui` (`ci.yml:118-122`) relance `flatpak remote-add` depuis
  `dl.flathub.org` puis `flatpak install --or-update org.gnome.Sdk//51`,
  alors que l'image épinglée contient déjà ce SDK : dès que Flathub publie
  une mise à jour, la mise à jour échoue dans le conteneur. L'action
  `flatpak-builder` du job `flatpak` fait de même.
- **Pourquoi** : ces jobs sont exigés pour fusionner ; un échec
  d'infrastructure bloque la fusion d'un correctif et pousse à relancer à
  la main.
- **Preuve** : sur les 66 exécutions de CI du 4 au 11 décembre, 13
  échecs, dont 10 d'infrastructure : 5 PR du 4 décembre (`Number of
  redirects hit maximum amount`), 1 autre PR du 4 décembre et 4 pushes sur
  `main` du 6 décembre (`Error: Failed to update org.gnome.Sdk: Invalid
  cross-device link`, et une segmentation de `xvfb-run` dans le job
  `flatpak`). Les 3 autres échecs sont de vrais
  écarts de version attrapés par `test_versions.py`.
- **Piste** : ne pas mettre à jour un SDK déjà présent (n'installer que
  s'il manque), et suivre le digest de l'image au rythme des mises à jour
  du SDK. Remède non vérifié ici (pas de Flatpak dans le conteneur).
- **Effort** : S

## 5. Livrables propres à l'axe

### 5.1 Tableau des mutations

Méthode : une mutation à la fois, remplacement exact vérifié unique, puis
seuls les fichiers de tests qui exécutent la ligne mutée (relevés par
`pytest --cov-context=test` sur `tests/core`), `pytest -x`, puis
`git checkout -- <fichier>`. Chaque exécution avec un cache de bytecode neuf
(`PYTHONPYCACHEPREFIX`) : un mutant de même longueur que l'original, écrit
dans la même seconde qu'un `.pyc` en cache, faisait tourner l'ancien
bytecode (piège rencontré au premier passage, résultats refaits). Script en
annexe B.

| ID | fichier:ligne | Mutation | Tests lancés | Résultat |
|---|---|---|---|---|
| M1 | `core/merge.py:296` | `gone[id] < item.modified` devient `<=` | 12 fichiers | Tuée (`test_a_trace_at_least_as_recent_removes_the_item[trace_at0]`) |
| M2 | `core/merge.py:185` | journal contre trace du jour : `max` devient `min` | 7 fichiers, 439 tests | **Survivante** (TE3) |
| M3 | `core/merge.py:224` | purge : `>= since` devient `> since` | 13 fichiers | Tuée (`test_a_trace_leaves_the_file_thirty_days_after_its_date[30-True]`) |
| M4 | `core/merge.py:362` | renumérotation : clé `(modified, id)` devient `(id, modified)` | 12 fichiers | **Survivante en pratique** : tuée 5 fois sur 8, au hasard des `uuid4` ; survit à `test_core_merge.py` (TE4) |
| M5 | `core/merge.py:199` | égalité de verrou : `and` devient `or` | 12 fichiers | Tuée (`test_a_lock_tie_is_not_frozen_unless_both_are`) |
| S1 | `core/storage.py:192` | `os.fsync` du fichier temporaire retiré | 16 fichiers, 581 tests | **Survivante** (TE2) |
| S2 | `core/storage.py:201` | `_fsync_dir` après `os.replace` retiré | 16 fichiers, 581 tests | **Survivante** (TE2) |
| S3 | `core/storage.py:231` | sauvegarde avant migration : `<` devient `<=` | 15 fichiers | Tuée (`test_start_empty_never_replaces_a_file_delivered_in_the_meantime`) |
| S4 | `core/storage.py:629` | `list_archives` : tri croissant au lieu de décroissant | 7 fichiers | Tuée (`test_two_nights_without_a_gesture_write_both_archives_oldest_first`) |
| S5 | `core/storage.py:365` | `_remove_if_still` : condition `samestat` supprimée | 1 fichier | Tuée (`test_a_file_delivered_during_a_failed_copy_is_kept`) |

Bilan : 6 tuées, 4 survivantes (M2, M4, S1, S2). Après les dix : `git diff`
vide, suite complète relancée (1370 passés, 100 %). Les tests jetables de
l'annexe A tuent les quatre survivantes (vérifié mutant réappliqué, cache
neuf).

### 5.2 Ce que couvrent les tests d'interface

120 tests sous `gtk4-broadwayd`, sur le paquet installé (pas `src/`),
`GSETTINGS_BACKEND=memory`, `G_DEBUG=fatal-criticals`.

| Zone | Couvert |
|---|---|
| Vue Jour : ajout, rayer, renommer, priorité, supprimer, annuler, glisser (moitiés haute et basse, bloc refusé) | Oui (17) |
| Réserve, Demain, dépôts sur la barre latérale | Oui (6, 6, 6) |
| Relecture automatique, retour du focus, attente de 30 s, menu ou glisser ou renommage ouverts | Oui (10, 15) |
| Messages d'échec de lecture, démarrage, dossier de données, bandeau de conflit | Oui (18, 20, 14, 8) |
| Vue Récurrentes : création, formulaire, jours (`recurring_form`) | Non, sauf deux rafraîchissements dans `test_focus_return.py` |
| Fenêtre Statistiques : contenu affiché | Non (seulement ouverte, `test_focus_return.py:257`) |
| Fenêtre Archives : navigation, recherche | Non (seulement ouverte ou fermée) |
| Raccourcis clavier (`shortcuts.ui`), copie du jour dans le presse-papiers | Non |
| Rendu, alignements, redimensionnement, contraste | Jamais (CLAUDE.md §6) |

### 5.3 CI et ce que chaque commande lance

| Job | Lance | Exigé |
|---|---|---|
| `lint` (3.14) | `ruff check`, `ruff format --check`, `mypy` (strict, `core/`) | Oui |
| `test-python` (3.13, 3.14) | `pytest --cov` sur `tests/` : `core`, `static`, `repo` ; `tests/ui` sauté (`importorskip("gi")`) ; plancher 100 % avec branches sur `core/` et les quatre modules sans gi | Via `test` |
| `test` | synthèse : réussit si les deux branches réussissent (`if: always()`) | Oui |
| `meson` | `setup`, `compile`, trois validations (`desktop-file-validate`, `appstreamcli`, `glib-compile-schemas`) ; **pas** la cible `pytest` (TE7) | Oui |
| `flatpak` | `flatpak-builder-lint` du manifeste, construction, lint du dépôt construit ; pas de test (`run-tests` absent) | Oui |
| `ui` | `build-aux/ui-tests.sh` dans le SDK GNOME 51 | Oui |

- Ruleset « Protect main » : PR obligatoire, historique linéaire, pas de
  suppression ni de force-push, les 5 checks exigés en mode strict
  (branche à jour) ; aucun acteur de contournement visible
- Actions épinglées par SHA avec la version en commentaire ; image de
  conteneur épinglée par digest (suivi manuel, non couvert par Dependabot) ;
  Dependabot mensuel sur `github-actions` et `pip`
- Permissions : `contents: read` au niveau du workflow ; écriture seulement
  dans `deploy` et `aur` de la release
- `meson test` (paquets) : `pytest -q tests/core tests/static` +
  validations si leurs outils existent ; `pytest --cov` (CI) : tout `tests/`
  sauf `ui`

### 5.4 Robustesse de la suite

| Essai | Résultat |
|---|---|
| `TZ=Pacific/Kiritimati`, `TZ=America/Los_Angeles`, `LANG=C` | 1370 passés à chaque fois |
| Ordre inversé, puis trois ordres mélangés (graines 1, 2, 3) | 1370 passés à chaque fois |
| `-W error` | 1370 passés : aucun avertissement |
| Six relances avec couverture | 100 % à chaque fois |
| Utilisateur non root (tests de droits) | 231 passés, 0 ignoré |
| Tests qui lisent l'horloge réelle | 21 (`App.open` sans `clock=`), relevés par contexte de couverture de `core/app.py:170` ; aucun ne dépend du fuseau |

## 6. Détails

1. 60 `pytest.raises(ValueError|OSError)` sans `match` (ruff `PT011`) : un
   échec venu d'ailleurs passerait ; aucune fausse réussite prouvée.
2. `tests/core/test_core_join_folder.py:672` : `test_an_unchanged_folder_is_confirmed`
   n'a aucune assertion (vérifie seulement l'absence d'exception).
3. `tests/core/test_core_has_no_gtk.py:19` : le garde-fou AST ne voit ni
   `importlib.import_module("gi")` ni `__import__("gi")`.
4. `PARIS` est redéfini dans 24 fichiers, avec deux valeurs (+1 h dans 4,
   +2 h dans 20) ; `_on` dans 5 fichiers ; pas de module d'aides partagé.
5. 21 tests lisent l'horloge réelle (section 5.4) : un passage de minuit
   entre `add` et `delete` changerait les identifiants (passage du jour) ;
   fenêtre de quelques millisecondes.
6. `.github/workflows/ci.yml:47` cite `tests/test_translations.py`, déplacé
   dans `tests/static/` (même renvoi périmé dans `MODE-AUTONOME.md` §2).
7. `build-aux/ui-tests.sh` et `.claude/hooks/autonomous-guard.sh` sont hors
   du périmètre des tests `shellcheck`/`shfmt` (limités à `contrib/`) ;
   `shfmt -i 2 -ci` signale l'indentation de `ui-tests.sh:44-49`.
8. `concurrency.cancel-in-progress` s'applique aussi aux pushes sur `main` :
   deux fusions rapprochées laissent un commit de `main` sans verdict
   (1 exécution de `main` annulée du 4 au 11 décembre).
9. `%check` muet sur deux validations : `libappstream-glib` (COPR) fournit
   `appstream-util`, pas `appstreamcli`, et le `PKGBUILD` n'a ni
   `desktop-file-utils` ni `appstream` en `checkdepends` ; les tests Meson
   correspondants sont sautés sans bruit (`required: false`). Probable, non
   construit en conteneur.
10. Les deux specs gardent un `%changelog` à `1.0.0-1` pour `Version: 2.4.1`
    (`build-aux/copr/rature.spec:64`, `build-aux/mageia/rature.spec:66`).

## 7. Points forts à ne pas casser

- Tests de limite exacts et paramétrés (M1 à `NOON` et `NOON + 1 µs`, M3 à
  30 et 31 jours) ; propriétés T1 à T3 avec graines fixes.
- Échantillons de fichiers écrits par chaque version publiée, régénérés
  depuis les tags (`tests/data/formats/`) : le format disque ne peut pas
  dériver en silence.
- Suite indépendante de l'ordre, du fuseau, de la locale, sans
  avertissement ; noms de tests en phrases qui disent la règle.
- CI exigeante et sobre : actions épinglées par SHA, permissions minimales,
  matrice 3.13/3.14 avec job de synthèse, vrais widgets en CI.
- `test_versions.py` compare huit sources de version et a attrapé trois
  vrais écarts en décembre.

## 8. Questions pour VertOurs

1. Un PC dont la date est en avance doit-il pouvoir clore la journée de
   l'autre (archive, réserve) ? Aujourd'hui seul le journal technique le
   note (TE5).
2. L'environnement `release` a-t-il des relecteurs obligatoires ou une
   restriction de branches et tags ? L'API n'était pas lisible d'ici (TE6).
3. La règle « la tâche la plus ancienne garde son numéro » est-elle une
   promesse faite à l'utilisateur, ou un détail d'implémentation ? Si
   promesse, TE4 devient plus pressant.
4. Les échecs Flathub de la CI ont-ils été relancés à la main, ou
   ignorés ? (TE8)

## 9. Vu en passant, hors de cet axe

- Axe 1 : un PC à la mauvaise date clôt la journée de l'autre dès sa
  première écriture (preuve en TE5) ; seul un avertissement de journal.
- Axe 2 : `_create_new` peut laisser une sauvegarde `.v<N>.bak` tronquée si
  le processus est tué (`storage.py:340`), et `_back_up_before_migration`
  ne la réécrit jamais ensuite (`storage.py:292`) ; probable, non prouvé.

## 10. Constats écartés par la contre-vérification

À remplir.

## 11. Non vérifiable ici : checklist de test manuel

- [ ] Vue Récurrentes : créer, modifier, supprimer un modèle ; jours de la
      semaine ; une semaine sur deux
- [ ] Fenêtre Statistiques : chiffres d'une journée connue
- [ ] Fenêtre Archives : parcourir, rechercher avec et sans accents
- [ ] Raccourcis clavier de `shortcuts.ui`, un par un
- [ ] Copie du jour dans le presse-papiers, collée dans un éditeur
- [ ] Deux PC, l'un avec une date en avance d'un jour : constater TE5 à
      l'écran et dire si c'est voulu
- [ ] Lancer les tests d'interface en local dans le SDK
      (`CONTRIBUTING.md`, « Reference commands ») : `XDG_DATA_HOME` n'y est
      pas fixé par `ui-tests.sh`, vérifier qu'aucun fichier n'apparaît dans
      les vraies données
- [ ] Construire les paquets COPR, Mageia et AUR en conteneur et lire le
      journal de `%check` : combien de tests Meson tournent réellement

## Annexe A. Tests jetables

À recopier si l'on veut les garder ; `tests/revue_jetable/` n'est pas
commité. Les trois premiers passent sur le code réel et tuent chacun leur
mutant ; le quatrième échoue (preuve de TE1) ; le dernier documente TE5.

```python
"""Throwaway: tests that kill the surviving mutants M2, M4, S1, S2 (review 05)."""

from __future__ import annotations

import copy
import os
from datetime import UTC, date, datetime
from pathlib import Path

from rature.core import models, storage
from rature.core.merge import merge
from rature.core.models import Task
from rature.core.session import Day, Session
from rature.core.storage import Store

MONDAY = date(2026, 12, 7)
MORNING = datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
NOON = datetime(2026, 12, 7, 11, 0, tzinfo=UTC)
AFTERNOON = datetime(2026, 12, 7, 15, 0, tzinfo=UTC)
EVENING = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)


def _task(task_id: str, num: int, modified: datetime) -> Task:
    return Task(
        id=task_id, num=num, text="call", origin=models.Origin.DAY, modified=modified
    )


def test_m2_a_later_trace_beats_an_earlier_deletion_entry() -> None:
    base = Session(Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    deleter = Session(copy.deepcopy(base.day))
    mover = Session(copy.deepcopy(base.day))
    renamer = Session(copy.deepcopy(base.day))
    deleter.delete("t", now=NOON)
    mover.move_to_tomorrow("t", now=EVENING)
    renamer.rename("t", "call the bank", now=AFTERNOON)
    a = merge(Store.from_session(deleter), Store.from_session(mover)).store
    assert [e.id for e in a.day.deletions] == ["t"]
    assert [tr.id for tr in a.day.removed] == ["t"]
    result = merge(a, Store.from_session(renamer)).store
    assert [p.id for p in result.tomorrow] == ["t"]
    assert result.day.tasks == []


def test_m4_the_earlier_task_keeps_a_shared_number_whatever_its_id() -> None:
    first = Store(day=Day(date=MONDAY, counter=4, tasks=[_task("z", 3, MORNING)]))
    second = Store(day=Day(date=MONDAY, counter=4, tasks=[_task("a", 3, NOON)]))
    day = merge(first, second).store.day
    assert {task.id: task.num for task in day.tasks} == {"z": 3, "a": 4}


def test_s1_s2_save_syncs_the_file_before_the_rename_and_the_folder_after(
    data_dir: Path, monkeypatch
) -> None:
    events: list[tuple[str, str]] = []
    real_fsync, real_replace = os.fsync, os.replace

    def fsync(fd: int) -> None:
        events.append(("fsync", os.readlink(f"/proc/self/fd/{fd}")))
        real_fsync(fd)

    def replace(src, dst) -> None:
        events.append(("replace", str(dst)))
        real_replace(src, dst)

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    storage.save(Store(day=Day(date=MONDAY)), data_dir=data_dir)
    main = str(data_dir / "data.json")
    kinds = [
        (kind, "tmp" if path.endswith(".tmp") else "dir" if path == str(data_dir)
         else "main" if path == main else path)
        for kind, path in events
    ]
    assert kinds == [("fsync", "tmp"), ("replace", "main"), ("fsync", "dir")]


def test_env_a_test_without_data_dir_reaches_the_real_data_folder(tmp_path: Path) -> None:
    assert storage.main_file_path().is_relative_to(tmp_path.parents[2]), (
        storage.main_file_path()
    )


def test_path_a_device_whose_date_is_a_day_ahead_closes_the_others_day(
    data_dir: Path,
) -> None:
    from rature.core.app import App

    monday = lambda: datetime(2026, 12, 7, 10, 0, tzinfo=UTC)  # noqa: E731
    tuesday = lambda: datetime(2026, 12, 8, 10, 0, tzinfo=UTC)  # noqa: E731
    right = App.open(data_dir, clock=monday)
    done = right.add("struck on Monday")
    right.strike(done.id)
    right.add("still to do")
    App.open(data_dir, clock=tuesday).add("from the wrong clock")
    right.catch_up()
    late = right.add("added on Monday, after the merge")
    assert right.session.day.date == date(2026, 12, 8)
    assert right.archives() == [date(2026, 12, 7)]
    assert late in right.session.day.tasks
    assert [i.text for i in right.session.reserve] == ["still to do"]
```

## Annexe B. Outils jetables de la revue

Mutations (extrait du script, hors dépôt) : pour chaque mutant, remplacer
un texte exact vérifié unique, lancer
`pytest -q -x -p no:cacheprovider --no-cov <fichiers concernés>` avec
`PYTHONPYCACHEPREFIX` pointé vers un dossier neuf, puis
`git checkout -- <fichier>`. Fichiers concernés :
`CoverageData(...).contexts_by_lineno(<fichier>)[<ligne>]` sur une base
produite par `pytest --cov --cov-context=test tests/core`.

Ordre des tests : greffon passé par `-p`, qui inverse `items` ou les
mélange avec `random.Random(<graine>).shuffle(items)` dans
`pytest_collection_modifyitems`.
