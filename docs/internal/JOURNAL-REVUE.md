# Journal de la revue du dépôt

Journal de la session autonome du 6 décembre 2026, selon
`docs/internal/MODE-AUTONOME.md` avec `docs/internal/CADRAGE-REVUE.md`
pour fiche. Seul fichier de la branche `chore/review-journal`, jamais
fusionnée. Chaque PR des étapes R1 à R5 y renvoie.

## Reprise

- Étape en cours : R2 (`docs/adr-index`). R1 FAITE.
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

État : à faire.

### R3. `docs/public-wording`

État : à faire.

### R4. `test/split-by-purpose`

État : à faire.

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

## Fin de session

À écrire en fin de session.
