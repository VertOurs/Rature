# Revue de code 01 : synchro et fusion entre appareils

**EN COURS**

## 1. En-tête

- Axe : 1 sur 8, synchro et fusion entre appareils
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du 6 décembre 2026)
- Contrôles de référence (venv local, Python 3.13) :
  - `ruff check .` : vert
  - `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont tous dans
    `tests/static/test_translations.py` et viennent de `msgfmt` absent du
    conteneur (écart local connu, MODE-AUTONOME.md §2, point 5)

## 2. Verdict

## 3. Tableau des constats

## 4. Fiches des constats bloquants et à corriger

## 5. Livrables propres à l'axe

## 6. Détails

## 7. Points forts à ne pas casser

## 8. Questions pour VertOurs

## 9. Vu en passant, hors de cet axe

## 10. Constats écartés par la contre-vérification

## 11. Non vérifiable ici : checklist de test manuel
