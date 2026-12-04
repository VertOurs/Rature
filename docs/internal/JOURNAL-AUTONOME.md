# Journal de la session autonome : compagnon Android

Session cloud du 4 décembre 2026, sur la branche `feat/android-companion`,
selon `docs/internal/CADRAGE-ANDROID.md` (la fiche, qui fait foi) et
`docs/internal/MODE-AUTONOME.md`. Avant la fusion dans `main`, le contenu
durable de ce fichier passe dans `STATE.md`, l'ADR 0011 ou la ROADMAP, et
le fichier est retiré.

## 1. Reprise

- Étape en cours : A2 (`core` portable). A1 est écrite et relue
- Lire la fiche, puis la section « Étapes » ci-dessous
- Contrôles : voir « Référence » ci-dessous

## 2. Étapes

### Référence (avant toute modification)

Sur `origin/main` (`2168c15`), Python 3.13.18, sous root :

- `ruff check .`, `ruff format --check .`, `mypy` : verts
- `pytest --cov --ignore=tests/ui` : 1289 réussis, 8 ignorés (tests de
  droits, sous root), couverture 99,86 % (`core/storage.py`, échec de la
  sauvegarde avant migration : écart attendu sous root, la CI couvre ces
  lignes)
- `msgfmt` manquait, installé par `apt-get install gettext` dans le
  conteneur de la session (aucun fichier du dépôt touché)

### Faits de la fiche, revérifiés le 4 décembre 2026

Le réseau de la session refuse `flet.dev`, `docs.flet.dev`,
`foldersync.io`, `rclone.org` et `filen.io`. Sources officielles
joignables utilisées à la place : PyPI, le dépôt `flet-dev/flet` (sa
documentation `website/docs` et le code des paquets publiés, commit du
30 novembre 2026), le dépôt `rclone/rclone`, les releases de Round Sync.

| Fait de la fiche | Résultat | Source |
|---|---|---|
| Flet 1.1.4, Apache-2.0, Python 3.10 et plus | Confirmé | PyPI (`flet`) |
| Date du 26 novembre 2026 | Confirmé (release GitHub `v1.1.4`) | `flet-dev/flet` |
| `flet build apk` installe le JDK 17 et le SDK Android | Confirmé ; il télécharge aussi le SDK Flutter | `website/docs/publish/android.md`, `publish/index.md` |
| Permissions dans `[tool.flet.android.permission]` | Confirmé | `publish/android.md` |
| Option `--split-per-abi` | Confirmé, aussi `[tool.flet.android].split_per_abi` | `publish/android.md` |
| Journal adapté à GitHub Actions | Confirmé : `FLET_CLI_LOG_FORMAT=github` | `publish/index.md` |
| CPython 3.14 par défaut depuis 0.86.0 ; 3.12 à 3.14 | Confirmé. Précision : `requires-python = ">=3.13"` donne 3.14 | `CHANGELOG.md`, `publish/index.md` |
| `--python-version`, `SERIOUS_PYTHON_VERSION` | Confirmé | `CHANGELOG.md` (0.86.0) |
| `flet-permission-handler` 1.1.4, `Permission.MANAGE_EXTERNAL_STORAGE` (Android 11 et plus), `open_app_settings()` | Confirmé, dépend de `flet==1.1.4` | PyPI, code du paquet |
| rclone : Filen depuis la 1.73 | Confirmé (`versionIntroduced: "1.73"`) | `rclone/rclone`, `docs/content/filen.md` |
| Round Sync : dernière version citant rclone, la 1.68 | Confirmé (v2.5.5, « Update rclone to 1.68.0 ») | releases de `newhinton/Round-Sync` |
| FolderSync : Filen, deux sens, conflit sans action par défaut | **Non revérifié** : `foldersync.io` refusé par le réseau | |
| Application Filen : pas de synchronisation de dossier sur mobile | **Non revérifié** : `filen.io` refusé par le réseau | |
| Le dépôt : `requires-python = ">=3.13"`, `%-d` dans `core/dates.py` | Confirmé | dépôt |

Les deux faits non revérifiés concernent l'outil que VertOurs règle sur
son téléphone (D2), pas le code : rien dans le dépôt n'en dépend. L'ADR
0011 le dit.

Appris au passage, utile aux étapes suivantes (même source) :

- Sans magasin de clés, un APK « release » est signé avec la clé de
  débogage (`publish/android.md`, « Signing an Android bundle ») : c'est
  l'APK de test de D9
- `FLET_APP_STORAGE_DATA` : dossier privé et inscriptible de
  l'application, qui est aussi son dossier de travail
  (`services/storagepaths.md`)
- `page.on_app_lifecycle_state_change` et `page.app_visible` pour le
  premier plan ; `FilePicker.get_directory_path()` pour choisir un dossier

### A1. ADR, spécification, roadmap : EN COURS

- `docs/adr/0011-android-companion.md`, addendum à l'ADR 0009 (risque
  ouvert levé), `SPECIFICATION.md` §2.10 et §3.18, `ROADMAP.md`
  (chantier 11 redécoupé), `STATE.md`
- Où se retrouve chaque décision : D1 à D11 dans l'ADR 0011, section par
  section, dans l'ordre de la fiche ; D2, D3, D4, D10 et D11 aussi en
  §2.10 ; l'interface en §3.18

**DÉCISIONS À VALIDER** (cas que la fiche ne prévoit pas, tranchés par ses
trois règles) :

1. **Pas de journée vide depuis le téléphone** (§2.10). Devant un fichier
   illisible, disparu ou un dossier inaccessible, le compagnon n'écrit
   rien : `Try Again` et `Choose a Folder…` seulement. Option écartée :
   reprendre les sorties du bureau (« Start Empty », « Set Aside… »,
   « Save This Device's Data »), qui écrivent dans le dossier synchronisé
   depuis l'appareil le moins bien placé pour le faire, et demandent
   trois dialogues de plus
2. **Pas de suppression depuis la réserve** (§3.18). La fiche dit
   « supprimer avec annulation », et `core` n'annule que les suppressions
   de la journée. Option écartée : supprimer de la réserve sans
   annulation, comme le bureau
3. **Pas de bannière de copies de conflit** (§3.18). L'outil visé n'en
   crée pas, le bureau la montre, et le téléphone n'a pas de quoi « ouvrir
   le dossier ». Option écartée : la bannière sans son bouton
4. **Renommer et figer hors périmètre** (§2.10) : absents de la liste de
   D4. Une liste figée sur le bureau est respectée : saisie insensible,
   avec le texte `The list is frozen.`
5. **Le champ du chemin se saisit aussi à la main** (§3.18), en plus du
   sélecteur du système : rien ne garantit ici que le sélecteur rende un
   vrai chemin sur le téléphone de VertOurs. Option écartée : le
   sélecteur seul
6. **Date longue en anglais si Android ne fournit pas la locale**
   (§2.10, limites connues) : même repli que le bureau. Option écartée :
   traduire les noms de jour et de mois dans le catalogue (19 chaînes
   par langue, et un comportement différent du bureau)

## 3. Idées

Rien de codé (règle 9 de `CLAUDE.md`).

- Noms de jour et de mois pris au catalogue sur le téléphone, si la date
  en anglais gêne à l'usage (décision à valider 6)

## 4. Fin de session

À écrire en fin de session.
