# Journal des sessions autonomes

Tenu selon `docs/internal/MODE-AUTONOME.md` §6. Retiré avant la fusion
dans `main`, son contenu durable passe dans `STATE.md`, l'ADR ou la
ROADMAP.

## Reprise

- Branche `feat/merge-like-keepass`, créée depuis `origin/main` (`52f6384`)
  le 3 décembre 2026.
- E1 et E2 commitées et poussées, contrôles locaux verts ; aucune n'a
  passé toute la barrière (relecture d'E1 sans retour avant la limite de
  80 tours, relecture d'E2 non lancée, aucune CI faute de PR).
- Reprendre par : créer la PR (voir E1), relancer la relecture d'E1 puis
  d'E2 (prompt de la section 8), traiter, puis E3.

## Étapes

### Référence des contrôles (3 décembre 2026, avant toute modification)

Outils installés dans un venv (le pip Debian du conteneur ne connaît pas
`--group`) : ruff 0.17.3, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0.

- `ruff check .`, `ruff format --check .`, `mypy` : verts
- `pytest --cov --ignore=tests/ui` : 759 réussis, 8 ignorés, 13 échecs
  attendus dans `tests/test_translations.py` (`msgfmt` absent, gettext non
  installable ici : « no installation candidate »). La CI les lance
- Couverture locale 99,81 % : `core/storage.py` 229-231 (échec de la
  sauvegarde avant migration) n'est couvert que par un test ignoré sous
  root (« root ignores permissions »). Le conteneur tourne en root ; la CI
  couvre ces lignes. Les deux écarts sont donc propres à l'environnement

### E1. Documents : EN COURS (relecture et CI manquantes)

Commit `cc04017`. Contrôles verts (identiques à la référence). Relecture
indépendante lancée en arrière-plan juste après le commit : aucun retour
avant la limite de tours, donc non traitée. CI : aucune, voir ci-dessous.

- ADR 0010 (`docs/adr/0010-merge-across-devices.md`), addendum et statut
  de l'ADR 0009, `SPECIFICATION.md` §2.5, §2.9, §3.1, §3.17,
  `ROADMAP.md` (chantier 10 redécoupé E1 à E7, « Repoussé
  volontairement », ADR Android en 0011), `STATE.md`,
  `SEANCE-SYNC.md` retiré avec ses renvois
- `docs/ARCHITECTURE.md` inchangé : la structure du code ne change pas
  encore (E4 et E5 l'y mettront)
- `CHANGELOG.md` inchangé : rien de visible pour l'utilisateur

Correspondance avec la fiche, pour la relecture : D1 à D11 et R1 à R11
dans l'ADR 0010 (sections « The unit is the whole item » à « Format
version 5 »), D12 dans « Leaving a synchronised folder », D13 et D14
dans « Consequences ».

DÉCISION À VALIDER, branche de travail : la session cloud proposait
`claude/gracious-pasteur-wo71mx` ; `MODE-AUTONOME.md` impose
`feat/merge-like-keepass`, retenue. Option écartée : la branche de la
session, qui aurait contredit la fiche (D13).

**PR brouillon refusée par le garde-fou (faux positif).** La création de
la PR par `gh api` sur `repos/VertOurs/rature/pulls`, avec la branche en
paramètre `head`, a été refusée : « pull requests are merged by
VertOurs ». Le motif `/(?:merge|auto_merge)\b` de
`.claude/hooks/autonomous_guard.py` attrape le `/merge` du nom de branche
que la fiche impose (D13), pas une fusion. Il attrape aussi toute commande
qui cite ce texte (une note de journal écrite par le shell a été refusée
de même). Règle appliquée : une action refusée ne se retente pas, ni sous
une autre forme. Conséquences :

- aucune PR, donc aucune CI sur la branche : `ci.yml` ne se déclenche que
  sur `pull_request` et sur `main`. Le point 4 de la barrière est traité en
  « échec analysé » pour chaque étape : les contrôles locaux sont verts,
  les jobs `meson`, `flatpak`, `ui` et les tests de traduction ne tournent
  qu'en CI
- **À faire par VertOurs** : créer la PR brouillon (titre
  `feat: merge data across devices like KeePass`, description prête dans
  la section « Fin de session »), qui lancera la CI sur tous les commits ;
  et corriger le motif du garde-fou (`.claude/` est protégé), par exemple
  en ne visant `/merge` qu'en fin de chemin d'URL

### E2. Format v5, `modified`, traces : EN COURS (relecture et CI manquantes)

Commit `f837c65`. Écart de méthode : E2 a été préparée pendant que la
relecture d'E1 tournait, pour tenir dans la limite de tours ; elle n'a
été commitée qu'avec des contrôles verts. Contrôles : `ruff`, format,
`mypy` verts ; `pytest --cov --ignore=tests/ui` : 798 réussis, mêmes
13 échecs `msgfmt` et mêmes 3 lignes réservées à root qu'à la référence.

Fait : `modified` (UTC) sur les quatre éléments, `Trace` et `TraceList`
(`core/models.py`), champs de `Day`, de `Session` et de `Store`, `now`
sur chaque geste de `Session` (R2), traces des retraits, règle du retour
(trace plus une microseconde, la trace part), migration 4 → 5,
CHANGELOG. Tests : `tests/test_core_modified.py` (un test par geste),
T9 dans `tests/test_core_migrations.py` sur le fichier réel de `2.1.1`.

DÉCISIONS À VALIDER :

- **Un seul `removed` dans le fichier principal.** Les clés de la journée
  sont au premier niveau du fichier principal : `Day.removed` et le
  `removed` de niveau fichier (R1) entreraient en collision. Chaque trace
  porte donc sa liste, `day` compris, et le fichier principal n'a qu'une
  liste. Option écartée : renommer l'une des deux clés, ce qui
  s'écartait de R1 sur le nom
- **Une suppression du jour n'écrit pas dans `Day.removed`** : l'entrée du
  journal `deletions` est sa trace (R5 et R6 les traitent à part). La
  fusion (E4) devra lire le journal comme des traces de la journée
- **`Deletion` ne porte pas `modified`** : l'annulation date la tâche
  restaurée après sa suppression, quoi que dise l'horloge
- **Ordre et figer datés seulement s'ils changent** : un glisser-déposer
  sans effet ne doit pas l'emporter sur un vrai réordonnancement fait
  ailleurs (règle 1). Option écartée : dater à chaque appel
- **Passage du jour laissé à E3** : en E2, les éléments qu'il crée gardent
  1970 (récurrentes, items rendus) ou la date de la tâche préparée

Tests existants modifiés, tous parce que la fiche change ce qu'ils
appellent : `now=` ajouté aux appels de `Session` (R2, environ 400
appels, par un outil AST, aucune assertion touchée) ; dans
`test_core_migrations.py`, les tests du pas 3 → 4 nomment `target=4`,
la version courante passe à 5, l'archive attendue porte les champs v5 ;
`test_core_two_devices.py` : le faux `rename` accepte `now` ;
`test_core_validation.py` : le fichier v4 est migré avant
`Store.from_dict`. Défaut trouvé par ces tests et corrigé : la migration
changeait silencieusement `"tasks": {}` en liste vide.

Non testable ici : migration d'un vrai fichier de VertOurs. Checklist
manuelle : sauvegarder `data.json` et `archive/` des deux PC ; ouvrir la
nouvelle version sur une copie ; vérifier que `data.json.v4.bak` existe
et que rien ne manque à l'écran ; mettre à jour les deux PC le même jour.

## Idées

- Purger les traces de niveau fichier aussi à l'écriture : sur un seul
  appareil, aucune fusion ne tourne et R7 ne les purgerait jamais
  (à trancher en E4 ou E5)
- Garde-fou : ne viser `/merge` qu'en fin de chemin d'URL (voir E1)

## Fin de session

1. E1 (ADR 0010, spec, roadmap) et E2 (format v5) sont commitées sur
   `feat/merge-like-keepass`, contrôles locaux verts, mais pas FAITES :
   relectures et CI manquent.
2. La PR brouillon n'existe pas : le garde-fou refuse toute commande
   `gh api` qui contient `/merge`, donc le nom de branche imposé.
3. À faire : créer la PR (titre `feat: merge data across devices like
   KeePass`), ce qui lance la CI ; corriger le motif du garde-fou.
4. Cinq décisions à valider dans E2, une dans E1 (branche).
5. Reprise : relectures d'E1 et d'E2, puis E3 (passage du jour
   déterministe).

Description de PR prête : objectif (fusion façon KeePass, ADR 0010,
fiche `CADRAGE-FUSION.md`), étapes E1 à E7 en cases à cocher (aucune
cochée), décisions à valider (renvoi vers ce journal), checklist
manuelle d'E2 ci-dessus, et le lien de la session
`https://claude.ai/code/session_01TZjwWYA1VgFBDiN9JQLCas`.
