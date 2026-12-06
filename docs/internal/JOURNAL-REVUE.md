# Journal de la revue du dépôt

Journal de la session autonome du 6 décembre 2026, selon
`docs/internal/MODE-AUTONOME.md` avec `docs/internal/CADRAGE-REVUE.md`
pour fiche. Seul fichier de la branche `chore/review-journal`, jamais
fusionnée. Chaque PR des étapes R1 à R5 y renvoie.

## Reprise

- Étape en cours : R1 (`docs/readme-structure`).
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

État : EN COURS.

### R2. `docs/adr-index`

État : à faire.

### R3. `docs/public-wording`

État : à faire.

### R4. `test/split-by-purpose`

État : à faire.

### R5. `build/bump-version`

État : à faire (facultative).

## Idées

Rien pour l'instant.

## Fin de session

À écrire en fin de session.
