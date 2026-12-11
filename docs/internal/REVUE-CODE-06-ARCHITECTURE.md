# Revue de code 06 : architecture, au service du chemin A

> **EN COURS** : rapport rempli point par point de la checklist, commit et
> push après chacun. Ne pas lire comme définitif tant que cette ligne est là.

## 1. En-tête

- Axe : 6 sur 8, architecture
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du
  6 décembre 2026)
- Branche du rapport : `review/06-architecture`, partie de ce commit
- Rapports repris : `REVUE-CODE-01-SYNCHRO.md` (axe 1, constats SY…) et
  `REVUE-AXE-0.md` (axe 0, constats C…, section 5.3)
- Contrôles de référence (venv local, Python 3.13.18, ruff 0.17.6) :
  - `ruff check .` : vert
  - `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont dans
    `tests/static/test_translations.py` : `msgfmt` absent du conteneur
    (`which msgfmt` ne trouve rien), écart local déjà noté par l'axe 1

## 2. Verdict

À écrire en fin de revue.
