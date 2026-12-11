# Revue de code, axe 5 sur 8 : tests, CI et build

**EN COURS** : point 1 de la checklist fait (mutations). Reste : points 2 à 8,
contre-vérification.

## 1. En-tête

- **Axe** : 5 sur 8, tests, CI et build
- **Date** : 11 décembre 2026
- **Commit** : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (main, #259 et #260 compris)
- **Branche** : `review/05-tests`
- **Contrôles de référence** (conteneur Ubuntu, Python 3.13.18, sous root) :
  - `ruff check .` : aucun défaut ; `ruff format --check .` : 131 fichiers conformes
  - `mypy` : aucun défaut, 13 fichiers
  - `pytest --cov --ignore=tests/ui` : sans `msgfmt`, 13 échecs (tous dans
    `tests/static/test_translations.py`, écart connu) ; `gettext` installé par
    apt, puis **1370 passés, 8 ignorés (droits sous root), couverture 100 %**
    (1832 instructions, 376 branches). Six relances : 100 % à chaque fois

## 2. Verdict

## 3. Tableau des constats

## 4. Fiches des constats

## 5. Livrables propres à l'axe

### 5.1 Tableau des mutations

Méthode : une mutation à la fois, remplacement exact vérifié unique, puis
seuls les fichiers de tests qui exécutent la ligne mutée (relevés par
`pytest --cov-context=test` sur `tests/core`), `pytest -x`, puis
`git checkout -- <fichier>`. Chaque exécution avec un cache de bytecode neuf
(`PYTHONPYCACHEPREFIX`) : un mutant de même longueur que l'original, écrit
dans la même seconde qu'un `.pyc` en cache, faisait tourner l'ancien
bytecode (piège rencontré au premier passage, résultats refaits).

| ID | fichier:ligne | Mutation | Tests lancés | Résultat |
|---|---|---|---|---|
| M1 | `core/merge.py:296` | `gone[id] < item.modified` devient `<=` | 12 fichiers, 227 tests | Tuée (`test_a_trace_at_least_as_recent_removes_the_item[trace_at0]`) |
| M2 | `core/merge.py:185` | journal contre trace du jour : `max` devient `min` | 7 fichiers, 439 tests | **Survivante** |
| M3 | `core/merge.py:224` | purge : `>= since` devient `> since` | 13 fichiers | Tuée (`test_a_trace_leaves_the_file_thirty_days_after_its_date[30-True]`) |
| M4 | `core/merge.py:362` | renumérotation : clé `(modified, id)` devient `(id, modified)` | 12 fichiers | **Survivante en pratique** : tuée une fois sur deux, au hasard des `uuid4` (voir TE2) |
| M5 | `core/merge.py:199` | égalité de verrou : `and` devient `or` | 12 fichiers | Tuée (`test_a_lock_tie_is_not_frozen_unless_both_are`) |
| S1 | `core/storage.py:192` | `os.fsync` du fichier temporaire retiré | 16 fichiers, 581 tests | **Survivante** |
| S2 | `core/storage.py:201` | `_fsync_dir` après `os.replace` retiré | 16 fichiers, 581 tests | **Survivante** |
| S3 | `core/storage.py:231` | sauvegarde avant migration : `<` devient `<=` | 15 fichiers | Tuée (`test_start_empty_never_replaces_a_file_delivered_in_the_meantime`) |
| S4 | `core/storage.py:629` | `list_archives` : tri croissant au lieu de décroissant | 7 fichiers | Tuée (`test_two_nights_without_a_gesture_write_both_archives_oldest_first`) |
| S5 | `core/storage.py:365` | `_remove_if_still` : condition `samestat` supprimée | 1 fichier | Tuée (`test_a_file_delivered_during_a_failed_copy_is_kept`) |

Bilan : 6 tuées, 4 survivantes (M2, M4, S1, S2). Après les dix : `git diff`
vide, suite complète relancée (1370 passés, 100 %). Les tests jetables de
l'annexe A tuent les quatre survivantes (vérifié mutant réappliqué, avec
cache neuf).

## 6. Détails

## 7. Points forts à ne pas casser

## 8. Questions pour VertOurs

## 9. Vu en passant, hors de cet axe

## 10. Constats écartés par la contre-vérification

## 11. Non vérifiable ici : checklist de test manuel

## Annexe A. Tests jetables

À recopier si l'on veut garder ces tests ; `tests/revue_jetable/` n'est pas
commité.
