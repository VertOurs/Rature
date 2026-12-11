# Revue de code 02 : persistance, migrations et pannes

> **EN COURS.** Rapport rempli point par point de la checklist. Ne pas en
> tirer de conclusion avant que cette ligne disparaisse.

## 1. En-tête

- Axe : 2 sur 8, persistance, migrations et pannes sur un seul appareil
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du
  6 décembre 2026)
- Branche du rapport : `review/02-persistance`
- Rapports repris : `REVUE-CODE-01-SYNCHRO.md` (axe 1, constats SY…) et
  `REVUE-AXE-0.md` (axe 0, constats C…). Leurs constats sont cités par
  leur ID, pas refaits
- Contrôles de référence (venv local, Python 3.13.18, conteneur en root) :
  - `ruff check .` : vert ; `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont dans
    `tests/static/test_translations.py` (`msgfmt` absent du conteneur,
    écart connu). Les 8 tests ignorés le sont parce que le conteneur tourne
    en root, qui ignore les droits : les pannes de droits de cette revue
    sont donc simulées par monkeypatch, jamais par `chmod`

## 2. Verdict

À venir.

## 3. Tableau des constats

À venir.
