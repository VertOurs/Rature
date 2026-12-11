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
