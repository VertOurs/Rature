# Journal de la revue du dépôt

Journal de la session autonome du 6 décembre 2026, selon
`docs/internal/MODE-AUTONOME.md` avec `docs/internal/CADRAGE-REVUE.md`
pour fiche. Seul fichier de la branche `chore/review-journal`, jamais
fusionnée. Chaque PR des étapes R1 à R5 y renvoie.

## Reprise

- Étape en cours : R5 (`build/bump-version`). R1 à R4 FAITES.
- Référence de départ : `origin/main` en `917bd34`.
- Reprendre à la première étape qui n'est ni FAITE ni BLOQUÉE ci-dessous.

## Référence

Contrôles lancés sur `origin/main` (`917bd34`) avant toute modification,
le 6 décembre 2026 à 18 h 45 (heure de Paris), dans un venv Python 3.13
installé par `pip install --group dev` :

- `ruff check .` : vert.
- `ruff format --check .` : vert (127 fichiers).
- `mypy` : vert (13 fichiers).
- `pytest --cov --ignore=tests/ui` : 1309 réussis, 8 ignorés (droits
  sous root), couverture 100 %.
- `pytest --collect-only` : 1317 tests hors `tests/ui` (PyGObject absent).
- Outils ajoutés à la machine de session, hors dépôt : `gettext` (paquet
  système) et `meson` 1.12.1 dans le venv (celui du système, 1.3.2, est
  sous le plancher 1.9).

## Étapes

### R1. `docs/readme-structure`

État : FAITE le 6 décembre 2026 à 19 h 04 (heure de Paris). PR
brouillon [#254](https://github.com/VertOurs/Rature/pull/254), CI verte
sur `008bb4f` (run `47682582155` : lint, test 3.13 et 3.14, meson,
flatpak, ui).

Commits (depuis `917bd34`) :

- `705c93c` docs: move the syncing guide to its own page
- `08c8efa` docs: say only what is established about sync tools
- `a8ed0da` docs: open the README on what Rature is
- `6ace953` docs: drop em dashes and label code blocks in the README
- `484f5fe` docs: run the README's test commands from a venv
- `55dca0f` docs: say nothing to rank rather than nothing to prioritize
- `ff345be` docs: say that no sync tool was tried on two real computers
- `960fa36` docs: clear up two sentences of the syncing page
- `da2323a` docs(spec): rewrap the paragraphs that name docs/SYNCING.md
- `008bb4f` docs: link CONTRIBUTING.md once in the README's build steps

Comparaison ligne à ligne : chaque phrase de l'ancienne section
(`README.md:106-165` sur `917bd34`) se retrouve dans `docs/SYNCING.md`,
vérifiée par un script. Seule exception voulue : « Rature is tested with
Syncthing and pCloud » (RV3), remplacée par ce qui est établi. Changements
de forme : titres de section ajoutés, liens recalés depuis `docs/`, bloc
`.*.tmp` marqué `text`, « of two of them only » devenu « of only two of
them », « Its desktop client » devenu « Filen's desktop client ».

Contrôles : ruff, format, mypy verts ; `pytest --cov --ignore=tests/ui`
1310 réussis (un de plus que la référence, voir plus bas), 8 ignorés,
couverture 100 %. Script de liens (relatifs et ancres), de tirets
cadratins et de blocs de code sans langage : rien sur `README.md` et
`docs/SYNCING.md`.

Tests existants modifiés, et pourquoi :

- `tests/test_contrib_filen.py` : `test_the_main_readme_points_at_the_helper`
  devient `test_the_syncing_page_points_at_the_helper`. La fiche (RV3,
  RV4) déplace la section Filen et son renvoi à `contrib/filen/` dans
  `docs/SYNCING.md` : le test suit le renvoi. Le test des liens morts
  gagne `docs/SYNCING.md` comme troisième document (d'où le test en
  plus). Rien d'affaibli : le README reste vérifié.

Hors du contenu listé pour R1, conséquence directe du déplacement :
`SPECIFICATION.md` disait deux fois que le README explique la mise en
place de la synchro ; elle renvoie désormais à `docs/SYNCING.md`
(deux paragraphes recoupés, sans autre changement de texte).

Relecture du sous-agent : aucun bloquant.

- À corriger, traité : la phrase « Filen n'a pas été essayé sur deux
  vrais PC », seule, laissait entendre que Syncthing et pCloud l'avaient
  été. La page dit maintenant qu'aucun outil ne l'a été (`STATE.md` :
  semaine d'usage réel et séance pCloud abandonnées, test Filen non
  déroulé). **À confirmer par VertOurs** : aucun essai informel sur deux
  PC n'a eu lieu, sinon nuancer cette phrase.
- À corriger, traité : « Its desktop client » se lisait comme le client
  de Rature.
- Détails traités : « of only two of them », lignes de la spec
  recoupées, lien en double vers `CONTRIBUTING.md` retiré, message du
  premier commit rendu exact (réécrit avant tout push).
- Détails non traités : aucune assertion ne vérifie que le README mène à
  `docs/SYNCING.md` (le test des liens morts ne vérifie que sa validité) ;
  « priorities to keep straight » et « nothing to plan » (voir Idées).

**DÉCISION À VALIDER** :

- La section « Status » n'est pas dans l'ordre fixé par RV4. Ses deux
  phrases ferment désormais « Installing », dont elles citent le dépôt.
  Option écartée : garder un titre « Status » hors de l'ordre fixé.
- `meson test -C build` sort du README : placé avant l'installation de
  pytest, il ne lançait rien (Meson cherche pytest au `meson setup`). Le
  README renvoie à `CONTRIBUTING.md` pour la liste complète. Option
  écartée : un `meson setup --reconfigure` dans le README.

Non vérifiable ici, checklist dans la PR : rendu du README sur GitHub
(capture en tête, bloc `<details>` replié), ancre `#filen` de
`docs/SYNCING.md`.

### R2. `docs/adr-index`

État : FAITE le 6 décembre 2026 à 19 h 20 (heure de Paris). PR
brouillon [#255](https://github.com/VertOurs/Rature/pull/255), CI verte
sur `4e01489` (run `47683939278`, tentative 2). Tentative 1 : job `ui` en
échec sur « Invalid cross-device link » pendant la mise à jour de
`org.gnome.Sdk` (panne du runner déjà vue, sans lien avec le diff, qui ne
touche que `docs/adr/`), les six autres jobs verts ; relancé une fois,
vert.

Commits (depuis `917bd34`) :

- `04439e6` docs(adr): replace internal names of work with plain terms
- `8b2c37b` docs(adr): write every status in the same form
- `036d83c` docs(adr): note in ADR 0003 how synchronisation kept the JSON file
- `03ff9ba` docs(adr): date the state of the Filen test in ADR 0010
- `4e01489` docs(adr): add an index of the decisions

Contenu : index `docs/adr/README.md` (10 ADR, numéro, titre, statut,
date, résumé) ; statuts de 0009 et 0010 mis à la forme des autres
(« accepted, … », liens dans les deux sens), 0007 inchangé car déjà à
cette forme ; addendum daté de l'ADR 0003 vers 0009 et 0010 ; ligne
datée sur Filen dans l'ADR 0010 ; « chantier » (0009, 0010), « Repoussé
volontairement » (0007, 0008), « Cadrage du 31 octobre 2026 » (0009) et
« Session B » (0006) remplacés. Seul `docs/adr/` change.

Contrôles : ruff, format, mypy verts ; `pytest --cov --ignore=tests/ui`
1309 réussis, 8 ignorés, couverture 100 % ; aucun lien mort ni ancre
morte dans `docs/adr/`. Aucun test touché.

Relecture du sous-agent :

- Bloquant, traité : la phrase d'ouverture de l'index décrivait une
  convention (« une décision qui change reçoit un nouvel ADR ») que les
  ADR ne suivent pas (addenda de 0008 et 0009 qui changent la décision,
  retrait de 0007 dans l'ADR même). Remplacée par une description exacte.
- Détails traités : « rejected in the roadmap, an internal document in
  French » (0007), « in milestone 11 » (0009), deux messages de commit
  rendus exacts (réécrits avant tout push).
- Détails non traités, au journal : voir Idées (ADR 0009 sur pCloud,
  références internes hors de RV5).

**DÉCISION À VALIDER** :

- La ligne datée de l'ADR 0010 ne nomme pas `docs/SYNCING.md`, qui
  n'existe pas sur `main` tant que R1 n'est pas fusionnée (règle 11 de
  `CLAUDE.md`) : elle dit « the syncing guide ». Elle dit aussi que la
  section Filen quitte le README, ce qui n'est vrai qu'avec R1 : fusionner
  R2 après R1, ou avec elle. Option écartée : nommer le fichier, ce qui
  lierait R2 à R1. Après les deux fusions, un lien vers `../SYNCING.md`
  peut être ajouté.
- L'addendum de l'ADR 0003 conclut « This decision stands » : c'est le
  statut « accepted » redit, rien de nouveau, mais c'est une phrase de
  décision écrite par l'agent.

### R3. `docs/public-wording`

État : FAITE le 6 décembre 2026 à 19 h 34 (heure de Paris). PR
brouillon [#256](https://github.com/VertOurs/Rature/pull/256), CI verte
sur `636ca39` (run `47685693865`, sept jobs).

Commits (depuis `917bd34`) :

- `a6ac378` docs: say milestone instead of chantier in the CHANGELOG
- `a2e717f` docs: replace the em dash in the CHANGELOG
- `7d17090` docs: show every source file in the architecture tree
- `6280700` docs: describe po/ and pyproject.toml as they are now
- `7838e80` docs: say which documents the architecture cites are internal
- `74b400b` docs: label the code blocks of CONTRIBUTING and ARCHITECTURE
- `cd5bcf6` docs: list every CI job in CONTRIBUTING
- `5875fdc` docs: say meson install where CONTRIBUTING said ninja install
- `1875bf8` docs: list the commit scopes in use
- `aef2007` docs: say who signs the commits that land on main
- `34e86bf` docs: say that CLAUDE.md is written for the agent
- `636ca39` docs(roadmap): rename the showcase section to repository presentation

Faits revérifiés avant correction : jobs de `ci.yml` (`lint`,
`test-python` en matrice 3.13 et 3.14, `test` qui les résume, `meson`,
`flatpak`, `ui`) ; checks exigés par le ruleset (`STATE.md`, « Dépôt ») ;
scopes de l'historique de `main` (clone approfondi pour les compter) ;
signature du commit `917bd34` de `main` : committer GitHub, clé de
GitHub, vérifiée.

Contrôles : ruff, format, mypy verts ; `pytest --cov --ignore=tests/ui`
1309 réussis, 8 ignorés, couverture 100 %. Script d'arbre : chaque
fichier de `git ls-files src` hors `__init__.py` est dans l'arbre, et
rien d'autre. Aucun lien mort, aucun tiret cadratin, aucun bloc de code
sans langage dans les fichiers touchés. Plus aucun « chantier » dans
CHANGELOG, CONTRIBUTING, ARCHITECTURE (le README est traité par R1, sans
occurrence). Aucun test touché.

Choix notés :

- L'arbre garde sa forme (`src/rature/` en une ligne) et gagne
  `src/meson.build` et `src/rature.in` au même niveau : redessiner `src/`
  aurait décalé tout l'alignement et touché la ligne `tests/`, que R4
  modifie.
- Les trois `__init__.py` ne sont pas dans l'arbre (marqueurs de paquet).
- Hors de la liste R3, par application de RV5 : l'ARCHITECTURE renvoyait
  à la section française « Repoussé volontairement » de la roadmap,
  comme les ADR ; le renvoi passe par le fichier.
- La ligne `tests/` de l'arbre et le chemin `tests/test_ui_wiring.py`
  restent à R4.

Relecture du sous-agent : aucun bloquant.

- À corriger, traité : `pytest --cov` tourne dans `test-python`, que
  `test` résume, et les jobs tournent en parallèle, pas après ; la liste
  des scopes omettait `roadmap` (utilisé par cette même branche), `readme`
  et `lint`.
- Détails traités : place de « in French » dans la ligne sur `CLAUDE.md` ;
  le lanceur va sous `bindir`, pas `datadir` ; `pyproject.toml` porte le
  groupe de dépendances, pas des réglages pour chaque outil ; « capture
  from a synced folder » repris dans l'entrée `1.2.0`, comme dans `1.3.0` ;
  deux messages de commit rendus exacts. Correctifs intégrés aux commits
  concernés, réécrits avant tout push.
- Détails non traités : voir Idées (`CONTRIBUTING.md`, « milestone 3 »
  périmé ; « chantier » dans du code et des tests) ; conflit d'une ligne
  attendu avec R4 dans l'arbre (ligne `po/` voisine de la ligne
  `tests/`), signalé dans la PR.

Traduction : « capture depuis une boîte de dépôt » (entrée `1.2.0`)
devient « capture from a synced folder », terme déjà employé deux fois
dans le CHANGELOG pour la même fonction.

### R4. `test/split-by-purpose`

État : FAITE le 6 décembre 2026 à 19 h 53 (heure de Paris). PR brouillon
[#257](https://github.com/VertOurs/Rature/pull/257), CI verte sur `d4d0c3b`
(run `47687759322`, sept jobs, premier essai).

Commits (depuis `917bd34`) :

- `ddc5583` test: group the tests by what they check
- `3ff6f28` build: run only the product's tests in meson test
- `8bd3432` docs: show the folders of tests/ in the architecture
- `5a3891c` test: add a sample of the files written by v2.4.0
- `d4d0c3b` docs: say in CONTRIBUTING where each kind of test goes

Rangement (RV7) : 29 fichiers `test_core_*` dans `tests/core/` ;
`focus_kept_on_add`, `i18n`, `logging_setup`, `place_kept_on_rebuild`,
`translations`, `ui_reorder`, `ui_weekdays`, `ui_wiring` dans
`tests/static/` ; `aur_checksum`, `autonomous_guard`, `contrib_filen`,
`packaging`, `repo_lint`, `versions` dans `tests/repo/`. Tout en
`git mv`, chemins passés à `parents[1]` ou `parents[2]`. Suivent le
déplacement : `contrib/filen/README.md:122`, `po/POTFILES.in:3`, la
docstring de `rature.core`, `ROADMAP.md:393`.

Contrôles :

- Après le déplacement : 1317 tests collectés hors `tests/ui`, comme sur
  `main`, et le même nombre fichier par fichier (comptes comparés avant
  et après). Noms de fichiers uniques dans `tests/` (`conftest.py` deux
  fois, comme sur `main`).
- `meson test` (build de travail, `meson setup` depuis le venv) :
  `pytest -q tests/core tests/static`, 1159 réussis, 8 ignorés ; aucun
  test de `tests/repo` (150) dans le journal de Meson.
- Final : ruff, format, mypy verts ; `pytest --cov --ignore=tests/ui`
  1312 réussis, 8 ignorés, couverture 100 % ; 1320 collectés.
- Aucun lien mort ni tiret cadratin ajouté ; `git diff --check` propre.

Écart au critère « même nombre de tests » : tenu par le commit de
déplacement (1317). L'échantillon `v2.4.0`, demandé par la même ligne de
la fiche, ajoute trois cas paramétrés (chargement du fichier principal,
des archives, ouverture du dossier) : 1320 en fin de branche.

Tests existants modifiés, justification : dans
`tests/core/test_core_validation.py`, `test_every_file_format_is_represented`
attend `{1, 2, 3, 4, 5}` et `test_the_generated_files_are_not_edited_by_hand`
gagne `"v2.4.0": 5`. Ils listent les formats représentés ; l'échantillon
demandé par la fiche en ajoute un. Les deux deviennent plus stricts.

Échantillon `v2.4.0` : aucun tag local dans le clone, et le garde-fou
refuse d'en créer (refus noté, non retenté). Le tag a été résolu par
l'API (`v2.4.0` vers `93744a1`), l'arbre extrait par
`git archive 93744a1 src/rature/core`, puis le scénario de `generate.py`
lancé seul (`--scenario`). Les six anciens échantillons ne sont pas
régénérés : seuls leurs identifiants aléatoires changeraient. `v2.4.0`
est la première version qui écrit le format 5 (`v2.3.0` écrit encore le
4). `v2.4.1` existe aussi ; la fiche nomme `v2.4.0`, qui suffit à
représenter le format 5.

Relecture du sous-agent :

- Bloquant, traité : depuis `v2.4.0`, le cœur garde une copie privée
  sous `XDG_STATE_HOME`, et `generate.py` ne l'isolait pas. Lancer le
  script remplaçait la copie privée du développeur
  (`~/.local/state/rature/private-copy.json`). Le mode `--scenario` tourne
  maintenant avec un dossier d'état jetable ; vérifié avec un `HOME`
  vierge (rien écrit, alors que la même commande sans le correctif y
  écrit). Dans le conteneur de session, ma génération puis celle du
  sous-agent ont créé ce fichier sous `/root/.local/state/` : machine
  jetable, aucune donnée réelle, laissé tel quel.
- À corriger, hors de portée (fichiers protégés) : chemins d'avant R4
  dans `.github/workflows/ci.yml:47` et `docs/internal/MODE-AUTONOME.md:47`
  (`tests/test_translations.py`, consignes en vigueur, donc renvois morts
  au sens de la règle 11), `docs/internal/CADRAGE-FILEN.md:30`
  (`tests/test_repo_lint.py`), `docs/internal/STATE.md:58`, `:419`, `:422`.
  Listés dans la PR.
- Suggestions traitées : deux formulations du message du commit Meson
  (le lint visé est celui du dépôt Flatpak ; l'AUR a `check()`, pas
  `%check`) ; la docstring de `generate.py` donne la marche à suivre pour
  ajouter un seul tag. Intégrées aux commits, réécrits avant tout push.
- Suggestions non traitées : voir Idées.

Fusion : conflit d'une ligne attendu avec R3 dans l'arbre de
`docs/ARCHITECTURE.md` (ligne `po/` de R3 juste au-dessus du bloc
`tests/`) : garder les deux. Aucun conflit avec R1 ni R2 (simulation de
fusion par `merge-tree`).

Non vérifiable en session cloud : le `check()` ou `%check` d'un vrai
paquet AUR, COPR ou Mageia après ce changement (case dans la PR).

Refus du garde-fou : une commande qui écrivait ce journal a été refusée
parce que son texte citait la commande de création de tag. Rien n'avait
été écrit ; la phrase a été reformulée sans la citer. Aucun tag n'était
en jeu.

### R5. `build/bump-version`

État : à faire (facultative).

## Idées

- README, « Why another todo app » : « priorities to keep straight »
  figure parmi les mécanismes que Rature retire, alors que la fonction
  Priority existe ; « nothing to plan » et « no planning » cohabitent
  avec la vue Tomorrow. Même nature que « nothing to prioritize », mais
  hors de la lettre de RV4 : à trancher par VertOurs (texte en première
  personne).
- Un test qui vérifie que le README renvoie à `docs/SYNCING.md`.
- ADR 0009, addendum pCloud : « Rature is therefore tested and documented
  with both » (Syncthing et pCloud), de même nature que la phrase retirée
  du README par RV3. RV3 ne vise que le README et l'ADR 0010 : à trancher
  par VertOurs (une ligne datée comme pour l'ADR 0010 ?).
- ADR 0009 et 0010 : « tested and documented with Syncthing only »
  (0009, décision du 31 octobre) et « after a test on two real
  computers » (0010) décrivent un plan qui n'a pas été suivi ; à dater
  éventuellement, sans changer la décision.
- `CONTRIBUTING.md`, « Running from a local install » : « Once the
  window reads `Gio.Settings` (milestone 3) » est périmé (la fenêtre lit
  ses réglages depuis longtemps) et « milestone 3 » n'y est pas expliqué.
- « chantier » reste dans du code et des tests (`src/rature/i18n.py:43`,
  `src/rature/ui/reserve_row.py:104`, `tests/test_logging_setup.py:3`,
  `tests/test_translations.py:50`, `tests/test_ui_wiring.py:406`, chemins
  d'avant R4, sous `tests/static/` après) : hors documents, donc hors RV5.
- `docs/ARCHITECTURE.md`, « Deliberately absent » : « Rature only reads
  before it writes » date d'avant la fusion (ADR 0010) ; le diagramme
  d'états écrit `archive/AAAA-MM-JJ.json` (format français) au lieu de
  `YYYY-MM-DD`.
- Références internes hors de la lettre de RV5, déjà là avant la revue :
  section française « Refus métier » de la spec (0009), numéros « 7.1 »,
  « 7.2 », « 7.3 » de la roadmap (0007, 0008), « step E4/E5/E6 » avant
  leur explication (0010), « To be validated by VertOurs (step E4) »
  périmé dans 0010 (validé le 4 décembre, section « Decisions validated
  after the second review »).
- `test_every_file_format_is_represented` code en dur `{1, 2, 3, 4, 5}` ;
  `set(range(1, CURRENT_VERSION + 1))` aurait signalé qu'aucun
  échantillon de version publiée n'avait le format 5 depuis `v2.4.0`.
- Deux contrôles du produit ne tournent plus dans le `%check` des
  paquets depuis R4, conformément à RV7 (« versions, paquets » dans
  `tests/repo/`) : `test_versions.py::test_core_and_ui_are_importable`
  (import du produit) et les contrôles de gresource, `.desktop`, icône et
  `POTFILES` de `test_packaging.py`, qui lisent des fichiers du produit.
  À reclasser éventuellement dans `tests/static/`.
- `generate.py` ne sait régénérer que tous les tags à la fois ; une
  option pour un seul tag remplacerait la marche manuelle de sa
  docstring.

## Fin de session

À écrire en fin de session.
