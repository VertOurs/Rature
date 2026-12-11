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

## 5. Analyse, point par point

### 5.1 Point 1 : où brancher un stockage distant

**Ce que le code suppose aujourd'hui.** `App` ne connaît qu'une source de
vérité partagée : le fichier `data.json` d'un dossier, désigné par un
`Path` (`self.data_dir`). Tout passe par `storage`, appelé par 25 fonctions
distinctes, toutes avec `data_dir=` (relevé par `grep -o "storage\.[a-z_]*"
src/rature/core/app.py | sort -u`).

Fonctions de `core/app.py` qui supposent un chemin, un `os.replace` ou un
dossier :

| Fonction (ligne) | Ce qu'elle suppose |
|---|---|
| `_same_folder` (161) | Identité par `os.path.samefile` |
| `_examine`, `examine_folder`, `confirm_folder` (171-224) | Un dossier listable (`os.scandir`) |
| `_parse` (227) | Écrit une sauvegarde à côté du fichier (voir AR2) |
| `_write_archive` (236) | Fichiers d'archive dans `data_dir/archive/` |
| `_check_reachable` (256) | `os.stat` du dossier |
| `open` (321) | Fichiers temporaires à nettoyer, dossier présent ou non |
| `start_empty`, `save_device_data` (357, 385) | `set_aside` : un `rename` dans le dossier |
| `_load` (416) | Lecture d'octets, `chmod 0o700` du dossier |
| `_take_private_copy` (449) | Copie privée nommée par un chemin, comparée par `samefile` |
| `_save` (601) | `storage.save` : fichier temporaire puis `os.replace` |
| `_keep_private_copy` (625) | Copie privée nommée par `data_dir` |
| `_look_for_conflict_copies` (637) | Noms de fichiers d'un outil de synchro |
| `_read_again` (675) | `FileNotFoundError` vaut « fichier disparu » |
| `examine`, `_preview`, `join`, `_take`, `_copy_into` (764-896) | Deux dossiers, copies et renommages entre eux |
| `try_again` (898) | `OSError` vaut « dossier hors d'atteinte » |

Dans `core/storage.py`, tout ce qui n'est pas `Store`, `fingerprint`,
`_decode_main` et les chemins XDG travaille sur des fichiers. Deux
fonctions piègent un appelant qui n'aurait que des octets :

- `parse_main(content, data_dir=…)` n'est pas un décodeur pur : pour un
  format ancien, il écrit `data.json.v<N>.bak` dans `data_dir`, et sans
  `data_dir` dans le dossier par défaut du bureau (AR2) ;
- `save` rend l'empreinte SHA-256, pas les octets écrits : pour envoyer ce
  qui vient d'être écrit, il faut sérialiser une seconde fois.

**Ce qui reste valable pour le chemin A.** Dans le modèle de
Keepass2Android (axe 0, 5.3), la copie locale fait foi : elle reste un
vrai dossier, écrit comme aujourd'hui (temporaire, `os.replace`, `fsync`,
archives). Le dossier local n'a donc **pas** à être abstrait. Ce qui
change, c'est l'autre côté : le fichier partagé n'est plus un fichier mais
une ressource distante. Les rôles s'inversent : aujourd'hui le fichier du
dossier est la référence partagée et la copie privée un filet ; demain la
copie locale est la référence et pCloud la version partagée.

**Interface minimale à isoler** (à côté de `storage`, pas à sa place) :

```python
class Remote(Protocol):
    def fingerprint(self) -> str | None:
        """Jeton de version du fichier distant, sans le télécharger ;
        None s'il n'existe pas. Lève RemoteUnreachableError (réseau)
        ou RemoteAuthError (jeton refusé)."""

    def download(self) -> tuple[bytes, str]:
        """Le contenu et son jeton. Lève RemoteMissingError s'il manque."""

    def upload(self, content: bytes) -> str:
        """Remplace le fichier distant en entier ; rend le nouveau jeton."""
```

Trois règles pour que cette interface tienne :

1. Elle ne fait que des entrées-sorties, sans toucher à l'état de `App` :
   elle peut alors tourner hors de la boucle de l'interface (AR1).
2. Le jeton distant n'est pas le SHA-256 local. Le `hash` de pCloud
   (axe 0, 5.3, « RemoteFile.hash() ») ne se compare qu'à lui-même :
   `App` doit garder deux empreintes, locale et distante (AR3).
3. Un envoi conditionnel (`expected=`) n'est ajouté que si l'API le permet,
   ce que l'axe 0 n'a pas pu vérifier. Sans lui, la règle de l'ADR 0010
   (fusion avant l'envoi, l'appareil écrasé refusionne) suffit, comme
   l'axe 0 le propose.

**Tests qui protègent ce découpage.** 322 tests passent par `App` ou
`storage` sur de vrais dossiers temporaires : `test_core_app` (75),
`test_core_storage` (62), `test_core_join_folder` (47),
`test_core_two_devices` (45), `test_core_app_merge` (28),
`test_core_no_hard_link` (17), `test_core_chosen_folder` (15),
`test_core_private_copy` (13), `test_core_automatic_reread` (9),
`test_core_examine_folder` (9), `test_core_overwriting_sync` (2). Ils
n'importent que des noms publics de `rature.core.app` ; un seul touche un
attribut privé (`app._write_failed = True`,
`test_core_join_folder.py:258`). Ils remplacent 38 fois une fonction par
`monkeypatch.setattr(storage, "<nom>", …)` (15 fois `save`, 5 fois
`read_main`) : tout découpage doit continuer d'appeler `storage.<nom>` par
le module, sinon ces tests échouent (bruyamment, pas en silence).

Ce qu'aucun test ne couvre : une source lente, une source qui n'est pas un
dossier, l'appel hors de la boucle de l'interface.

**Preuves** (tests jetables, annexe A, fichier `test_point1_seams.py`,
7 sur 7 verts) :

- `a1` : avec une lecture et une écriture ralenties de 0,2 s, `app.add`
  dure 0,40 s et `app.poll` 0,20 s, dans le fil de l'appelant (une lecture
  puis une écriture par geste, une lecture par relecture) ;
- `a2`, `a3` : `parse_main` d'un fichier version 4 crée
  `data.json.v4.bak` dans le dossier donné, et lève `FileNotFoundError`
  si ce dossier n'existe pas, ou sans `data_dir` quand le dossier par
  défaut n'existe pas ;
- `a4` : une seconde source d'octets version 4 pour le même dossier n'est
  pas sauvegardée (le nom `data.json.v4.bak` est déjà pris) ;
- `a5` : une copie privée nommée `pcloud:/Rature` est ignorée (« ignored
  the private copy of another data folder ») ;
- `a6` : `storage.save` rend une chaîne de 64 caractères, pas les octets ;
- `a7` : `App.open` est une méthode de classe : au démarrage, aucune
  instance ne peut garder « en échec depuis » pour patienter (AR4).

### 5.2 Point 2 : responsabilités de `app.py` et `session.py`

**`core/app.py`, 1197 lignes, dont 714 de code** (le reste : 258 de
docstrings, 91 de commentaires, 171 vides ; script `sloc.py`, annexe B).
Répartition mesurée par l'arbre syntaxique (script `app_split.py`) :

| Responsabilité | Lignes | Ce qu'elle contient |
|---|---|---|
| Cycle lire, fusionner, écrire | 404 + 69 | `open`, `start_empty`, `save_device_data`, `_load`, `_take_private_copy`, `_save`, `_read_again`, `_merge`, `_write_merge`, `poll`, `catch_up`, `try_again`, `_gesture`, `ensure_day`, et les erreurs de lecture |
| Rejoindre un dossier (§3.17) | 108 + 135 | `FolderPreview`, `JoinRefusal`, `examine_folder`, `confirm_folder` au niveau du module ; `examine`, `_preview`, `join`, `_take`, `_copy_into` dans `App` |
| Enveloppes de gestes | 171 | 30 méthodes d'une ligne vers `Session` |
| Lectures d'archives et d'affichage | 88 | `archives`, `statistics`, `day_text`, `cadence`… |
| Constructeur | 42 | 14 attributs |

Aucune fonction de `app.py` ne dépasse les seuils de complexité de ruff
(point 4) : le fichier est long, pas embrouillé. Ce qui le rend coûteux à
faire évoluer est son **état** : 14 attributs, dont 9 décrivent le lien
avec le fichier, écrits par 2 à 7 méthodes chacun (script `app_state.py`) :

```text
_fingerprint        écrit par 7 : __init__, _copy_into, _load, _read_again, _save, _take, save_device_data
_pending_archives   écrit par 6 : __init__, _add_pending_archive, _save, _write_pending_archives, ensure_day, join
_undo_stack         écrit par 6 : __init__, _filter_undo_stack, delete, ensure_day, join, undo_last_deletion
_merge_unsaved      écrit par 5 : __init__, _merge, _save, _write_merge, join
_write_failed       écrit par 4 : __init__, _merge, _save, join
_reloaded           écrit par 4 : __init__, _read_again, join, take_reloaded
session             écrit par 4 : __init__, _gesture, _merge, _take
_read_failing_since écrit par 3 : __init__, poll, reread
```

`join` écrit à lui seul 8 des 14 attributs. C'est la limite de
l'extraction prévue par `CADRAGE-REVUE.md` (« `core/folder.py` extrait de
`core/app.py` ») : déplacer `join` tel quel obligerait `folder.py` à
manipuler l'intérieur de `App`, ce qui déplace le code sans réduire le
couplage.

**`core/session.py`, 967 lignes, dont 619 de code.** Responsabilités
(script `session_split.py`) : gestes sur la journée, la réserve, Demain et
les récurrentes (434 lignes), passage du jour déterministe (223), règles
des traces et du retour (68), modèle `Day` et sa sérialisation (74).
Aucune alerte de complexité. Le fichier est **identique** sur la branche
Android (`git diff --quiet` sur `session.py`, `merge.py`, `models.py`), ne
lit ni fichier ni horloge, et le chemin A ne le concerne pas.

Un seul point de `session.py` gêne un correctif : la datation des gestes.
Le test jetable `test_point2_dating_sites.py` (14 sur 14 verts) montre que
**14 gestes** datent un élément ou une trace par l'horloge brute, même
quand l'élément porte une date plus récente : 9 modifications (`strike`,
`unstrike`, `rename`, `set_priority`, `rename_reserve`,
`set_reserve_priority`, `rename_tomorrow`, `set_tomorrow_priority`,
`edit_recurring`) et 5 traces de retrait (`delete` par son `deleted_at`,
les 4 autres par `_leave`, qui ne reçoit que l'identifiant, pas
l'élément). C'est la racine de SY1 au niveau de `Session` : son correctif
(« dater au plus tard de maintenant et de la date de l'élément plus une
microseconde ») touche ces 14 endroits, par 3 mécanismes différents.

**Découpages proposés, chacun relié à un correctif ou au chemin A :**

| ID | Découpage | Lien | Tests protecteurs | Effort |
|---|---|---|---|---|
| D1 | Remonter sur `main` le cœur de la branche Android (`state_dir`, `dates.py`), en gardant le `_create_new` de `main` (C11) | Préalable : tout découpage de `app.py` ou `storage.py` avant cela se paie en conflits (AR7) | `test_core_private_copy` (13), tests de `dates` (6) et ceux de la branche | S |
| D2 | `storage` : `decode_main(bytes)` et `encode_main(store)` publics et purs ; `data_dir` obligatoire partout (plus de repli silencieux sur le dossier du bureau) | Chemin A : décoder et envoyer des octets sans dossier (AR2) | `test_core_storage` (62), `test_core_migrations` (45), échantillons `tests/data/formats` | S |
| D3 | `core/folder.py`, partie pure seulement : `FolderPreview`, `JoinRefusal`, `JoinRefusedError`, `FolderChangedError`, `JoinOutcome`, `_same_folder`, `examine_folder`, `confirm_folder` (108 lignes, aucun état de `App`), réexportés par `app.py` | Chemin A : le parcours « rejoindre un dossier » est celui que le chemin A remplace par « se connecter à pCloud » ; isolé, il se garde (Syncthing, Filen) ou se retire sans toucher au cycle. `join` reste dans `App` jusqu'à D4 | `test_core_join_folder` (47), `test_core_examine_folder` (9), `test_core_chosen_folder` (15) | S |
| D4 | Un objet « copie » qui porte l'état d'une version du fichier (`_fingerprint`, `_write_failed`, `_merge_unsaved`, `_read_failing_since`), et `_read_again` coupé en `fetch` (lire les octets, aucune écriture d'état) et `apply` (décoder, fusionner, écrire) | Chemin A : la copie distante devient un second objet du même type (AR3), et `fetch` peut tourner hors de la boucle de l'interface (AR1). SY4 et C5 : la patience vit dans la copie, donc aussi au démarrage (AR4). SY8 : un seul endroit pour revérifier l'empreinte avant de remplacer | `test_core_app` (75), `test_core_two_devices` (45), `test_core_app_merge` (28), `test_core_chosen_folder` (15), `test_core_private_copy` (13), `test_core_automatic_reread` (9), `test_core_overwriting_sync` (2) | M |
| D5 | Une seule fonction de datation dans `Session` (`_touch(item, now)`), et `_leave` qui reçoit l'élément | SY1 : le correctif devient une règle en un endroit au lieu de 14 | `test_core_modified` (39), `test_core_session` (38), `test_core_merge` (47), et les tests de propriété de la fusion | S |

**Non proposés, faute de lien :**

- extraire `join` dans `folder.py` avant D4 : 8 attributs de `App` à
  exposer, aucun correctif ni le chemin A n'en a besoin avant que
  l'objet « copie » existe ;
- extraire le passage du jour de `session.py` dans un module à part : SY6
  se corrige dans `_give_back_to_the_reserve` et `merge._rolled_over`, sans
  déplacer de code ; 83 tests (`test_core_rollover`,
  `test_core_rollover_deterministic`) protègent l'existant tel quel ;
- déplacer `Day` dans `models.py` : propre, mais rien ne l'attend.
