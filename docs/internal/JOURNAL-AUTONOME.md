# Journal des sessions autonomes

Tenu selon `docs/internal/MODE-AUTONOME.md` §6. Retiré avant la fusion
dans `main`, son contenu durable passe dans `STATE.md`, l'ADR ou la
ROADMAP.

## Reprise

- Branche `feat/merge-like-keepass`, créée depuis `origin/main` (`52f6384`)
  le 3 décembre 2026.
- Étape en cours : E1 (documents).
- Reprendre à la barrière de qualité d'E1 (relecture, CI).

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

### E1. Documents : EN COURS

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

## Idées

Rien pour l'instant.

## Fin de session

À écrire en fin de session.
