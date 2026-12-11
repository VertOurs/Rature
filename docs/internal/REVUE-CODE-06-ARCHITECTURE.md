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

## 3. Tableau des constats

Gravité : **bloquant** (perte de données, plantage, faille), **à
corriger**, **détail**. Aucun constat bloquant n'est propre à cet axe :
les pertes de données prouvées sont celles des axes 0 et 1 (C6, SY2,
SY3), que la structure rend plus ou moins chères à corriger.

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà vu |
|---|---|---|---|---|---|
| AR1 | À corriger | Prouvé | `ui/window.py:168-175`, `ui/window.py:328`, `core/app.py:961-984`, branche : `android/src/rature_android/view.py:108-120` | `App` fait ses lectures et écritures dans le fil de l'appelant, et les deux faces l'appellent sur leur boucle d'interface ; aucun fil d'exécution dans `src/`. Une requête HTTPS placée dans `App` figerait le bureau et le téléphone le temps de chaque geste et de chaque relecture | Non |
| AR2 | À corriger | Prouvé | `core/storage.py:228-233`, `core/storage.py:377-390`, 17 fonctions à `data_dir=None` | Le format n'est pas séparé des fichiers : `parse_main` écrit une sauvegarde à côté d'un chemin (le dossier du bureau par défaut) et lève `FileNotFoundError` si ce dossier n'existe pas ; `save` ne rend pas les octets ; `Store` vit dans le module des fichiers. Des octets téléchargés ne se décodent pas sans effet de bord | Non |
| AR3 | À corriger | Prouvé | `core/app.py:277-314` | L'état du lien avec le fichier (9 attributs, écrits par 2 à 7 méthodes) ne décrit qu'une copie : une empreinte SHA-256, un « écriture en échec » dont la bannière dit « disque ». Le chemin A ajoute une copie distante (jeton pCloud, envoi en attente, réseau absent) que ces attributs ne savent pas porter | En partie : C2 (aveugle sur l'envoi), C7 (copie locale qui ne fait pas foi) |
| AR4 | À corriger | Prouvé | `core/app.py:321-355`, `core/app.py:922-939`, `core/app.py:423-425` | La patience de 30 s n'a pas de place hors de `poll` : `App.open` est une méthode de classe sans état, `_gesture` ne peut attendre sans figer l'interface (AR1), et `DataFileMissingError` ne porte que le chemin, pas l'indice « une copie privée de ce dossier existe ». Le correctif en cours de SY4 et C5 devra dormir dans `core` ou être écrit dans chaque face | SY4, C5 (le comportement) ; neuf : où le correctif peut vivre |
| AR6 | À corriger | Prouvé | `ui/window.py:475-537`, `ui/application.py:135-203`, branche : `companion.py:44-61`, `317-408` | L'aiguillage des erreurs de `App` vers l'interface (§3.6) est écrit deux fois : 12 messages sur 15 identiques, même tuple d'erreurs, même règle de journal, même détection du jour. Les deux copies ont déjà divergé : après un échec d'écriture, le compagnon dit le geste fait, le bureau non. Le chemin A ajoute trois issues de plus | En partie : issue #248 (le symptôme) |
| AR7 | À corriger | Prouvé | branche `feat/android-companion` : `core/app.py` (+54 lignes), `core/storage.py` | Le cœur du compagnon vit sur une branche longue. `git merge-tree` contre `151a86f` : 8 fichiers en conflit, dont `src/rature/core/storage.py`, après 10 commits de `main` seulement. Les deux correctifs en cours et tout découpage touchent `open`, `start_empty` et `_load`, que la branche modifie aussi | En partie : C11 (`_create_new` plus faible sur la branche) |
| AR8 | Détail | Prouvé | `core/app.py:277-285`, `321-328`, `357-364`, `416-419`, `470-477` | Chaque paramètre de contexte (`data_dir`, `chosen`, `clock`, puis `state_dir` sur la branche) traverse 5 signatures ; le chemin A en ajoute (copie distante, jeton) | Non |
| AR9 | Détail | Prouvé | `docs/ARCHITECTURE.md:230-233`, `ui/application.py:19`, `ui/data_folder.py:24` | Le document dit que `ui/` n'importe que `rature.core.app` ; `ui/` importe aussi `storage`, `dates` et `migrations` | Non |
| AR10 | Détail | Prouvé | `core/app.py:509-528`, `core/storage.py:224-225`, `core/session.py:379-383` | `App.search_archives`, `storage.load` et `Session.reorder` ne servent qu'aux tests | Non |
| AR11 | Détail | Prouvé | `tests/core/test_core_has_no_gtk.py:14` | Le garde de `core` interdit `gi`, `gtk`, `adw`, `gdk`, pas `flet`, `rature_android` ni `rature.ui` : du code partagé qui les importerait passerait la CI | Non |
| AR12 | Détail | Prouvé | `core/app.py:986-1197` | Pas d'« heure du geste » unique : 35 lectures d'horloge dans 34 enveloppes, 2 ou 3 par geste ; à 04:00 pile, un item de réserve reçoit `created` d'un jour et `modified` du suivant (sans effet visible : `created` suit la journée affichée) | Non |
| AR13 | Détail | Prouvé | `core/session.py:272-694` (14 sites) | 14 gestes datent un élément ou une trace par l'horloge brute, par 3 mécanismes (`utc(now)` direct, `_stamp(now)`, `_leave` qui ne reçoit pas l'élément) : le correctif de SY1 a 14 endroits à changer | SY1 (la cause) ; neuf : le coût du correctif |

AR5 n'existe pas : le soupçon « la copie privée est nommée par un chemin et
ne sert qu'au démarrage » recouvrait C7, SY2 et SY10 ; ce qu'il avait de
neuf est rangé dans AR3.

## 4. Fiches des constats à corriger

### AR1. `App` bloque la boucle de l'interface qui l'appelle

**Scénario.** Le chemin A est écrit au plus simple : `_read_again`
demande l'empreinte à pCloud, `_save` envoie le fichier après l'écriture
locale. Sur le téléphone en 4G, une requête prend 300 ms ; sans réseau,
elle attend le délai de la connexion (plusieurs secondes). Chaque geste
fait une lecture et une écriture, la relecture tourne toutes les 5 s :
l'interface se fige à chaque fois, et sans réseau elle ne répond plus.
Même effet aujourd'hui, en plus faible, si `~/pCloudDrive` doit
télécharger `data.json` au moment d'une lecture (probable, non mesuré).

**Preuve.** Test jetable `a1` (annexe A) : lecture et écriture
ralenties de 0,2 s, `app.add` dure 0,40 s et `app.poll` 0,20 s, dans le
fil du test. Sur le bureau, `poll` part de `GLib.timeout_add_seconds`
(`window.py:173-175`, `328`) et les gestes des gestionnaires de clic ;
`App.open` part de `do_activate` (`application.py:81`). Sur le téléphone,
`_poll_forever` appelle `poll` sans `await` dans la boucle `asyncio`
(`view.py:108-120`), et `_add` appelle le geste directement
(`view.py:406-408`). `grep -rn "thread\|asyncio\|Gio.Task" src/rature` ne
trouve rien.

**Piste.** Couper le cycle en `fetch` (entrées-sorties seules, sans état,
lancé hors de la boucle par chaque face) et `apply` (décoder, fusionner,
écrire en local, sur la boucle). Le geste n'attend que l'écriture locale ;
l'envoi part en arrière-plan (D4).

**Effort.** M.

### AR2. Le format du fichier n'est pas séparé des fichiers

**Scénario.** Le module pCloud télécharge `data.json` écrit par un
appareil encore en version 4 et appelle `storage.parse_main(contenu)`.
Sans `data_dir`, la sauvegarde avant migration part dans
`~/.local/share/rature/` (le dossier par défaut du bureau, qui n'est pas
celui de l'utilisateur s'il en a choisi un) ; sur Android ou sur un PC où
ce dossier n'existe pas, le décodage lève `FileNotFoundError`, que `App`
traite comme un dossier inutilisable (§3.6, situation 4). Avec
`data_dir=` le dossier local, la sauvegarde des octets distants n'est pas
faite si celle du fichier local existe déjà (même nom).

**Preuve.** Tests jetables `a2` (sauvegarde créée dans le dossier donné),
`a3` (`FileNotFoundError` sans dossier, avec ou sans `data_dir`), `a4`
(seconde source non sauvegardée), `a6` (`save` rend 64 caractères, pas
les octets). 17 fonctions de `storage.py` ont `data_dir: Path | None =
None` et se replient en silence sur le dossier du bureau (script `ast`,
section 5.6). `merge.py:33` importe `Store` depuis `storage`.

**Piste.** Rendre publics et purs `decode_main(bytes) -> (Store, int)` et
`encode_main(Store) -> bytes` ; `save` les utilise et rend les octets.
`data_dir` obligatoire dans `storage` : mypy trouve alors chaque appel qui
l'oublie (D2).

**Effort.** S.

### AR3. L'état de `App` ne décrit qu'une copie du fichier

**Scénario.** Le chemin A garde la copie locale (qui fait foi) et ajoute
la copie distante. Greffée dans `App` telle quelle, elle demande au moins
un jeton distant (le `hash` de pCloud ne se compare pas au SHA-256 local),
un « envoi en attente » qui survit à un redémarrage hors ligne, et un
« injoignable depuis ». Ce sont quatre attributs de plus, lus et écrits
par les mêmes méthodes que les neuf actuels. Et l'indicateur unique
`write_failed` afficherait « Changes could not be saved to disk. » pour
un simple réseau absent, alors que le geste est écrit en local.

La copie privée actuelle (`_take_private_copy`, `_keep_private_copy`) est
l'embryon de la copie locale qui fait foi, mais tout l'en sépare : elle est
nommée par un chemin comparé par `samefile` (pas de chemin pour pCloud,
test `a5`), n'est lue qu'au démarrage, et sa limite d'âge se calcule sur
la date du fichier chargé (`app.py:465`), donc n'existe pas quand le
fichier manque (C7, et la raison pour laquelle le correctif de SY2 devra
écrire une autre garde).

**Preuve.** Script `app_state.py` (section 5.4) : `_fingerprint` écrit
par 7 méthodes, `_pending_archives` par 6, `_merge_unsaved` par 5,
`_write_failed` par 4 ; `join` écrit 8 attributs sur 14. Tests jetables
`a5` et `a6`.

**Piste.** Un objet « copie » (empreinte, écriture en échec, fusion non
écrite, lecture en échec depuis) avec `fetch`, `apply` et `write` ; `App`
en tient une (local) aujourd'hui, deux (local et distant) avec le chemin A
(D4).

**Effort.** M.

### AR4. La patience au démarrage et avant un geste n'a pas de place

**Scénario.** Le correctif en cours de SY4 et C5 veut patienter quand le
fichier manque un instant. Au démarrage, `App.open` est une méthode de
classe : aucune instance ne garde « en échec depuis », et une attente dans
`open` fige la fenêtre (appelée par `do_activate` sur la boucle GTK) jusqu'à
30 s. Avant un geste, même chose dans `_gesture`. Reste à reprogrammer un
nouvel essai depuis l'interface : sur le bureau par un minuteur GLib, sur
le téléphone dans la boucle `asyncio`, deux fois le même code (AR6). Et
l'indice qui justifie d'attendre (une copie privée de ce dossier existe,
donc le fichier existait) n'est connu que de `core` : `DataFileMissingError`
ne porte que le chemin (`app.py:425`).

**Preuve.** Test jetable `a7` (`App.__dict__["open"]` est un
`classmethod` ; un fichier absent lève tout de suite). Lecture :
`_read_failing_since` n'est écrit que par `__init__`, `poll` et `reread`
(script `app_state.py`).

**Piste.** Pour le correctif en cours : la décision dans `core` (l'erreur
porte « copie privée présente » et un délai conseillé), le nouvel essai
programmé par chaque face, jamais un `sleep` dans `core`. À terme, la
patience vit dans l'objet « copie » de D4.

**Effort.** S.

### AR6. L'aiguillage des erreurs vers l'interface est écrit deux fois

**Scénario.** Le chemin A ajoute trois issues : réseau absent (travail sur
la copie locale), jeton refusé (se reconnecter), fichier distant absent
(recréé depuis la copie locale). Chacune doit être ajoutée au tuple
d'erreurs, à l'aiguillage et aux messages de `window.py`,
`application.py` et `companion.py`. Une face sera oubliée ou traitée
autrement, comme c'est déjà arrivé.

**Preuve.** Script `msgids.py` (section 5.5) : 12 des 15 messages de
`companion.py` sont ceux du bureau mot pour mot. Divergence déjà réelle,
issue #248 : sur un échec d'écriture, `Companion.perform` rend `True`
(« Applied is not written », branche, `companion.py:357-366`), le bureau
rend `False` (`window.py:487-489`), d'où un champ de saisie qui se vide
sur le téléphone et pas sur le bureau. `window._perform` est la seule
fonction de `src/` au-dessus du seuil de complexité (C901, 12).

**Piste.** `core/outcomes.py`, sans `gi` ni `flet` : une fonction qui
classe une exception de `App` en issue (bloquer, bannière, message bref,
journal) avec titre et détail traduits. Chaque face ne fait plus que
l'afficher (D6).

**Effort.** M.

### AR7. Le cœur du compagnon diverge sur une branche longue

**Scénario.** Les correctifs SY2/C6 et SY4/C5 se font sur `main`, dans
`start_empty`, `open` et `_load`. La branche Android a changé les
signatures de ces mêmes fonctions (`state_dir`) et réécrit `_create_new`.
Chaque découpage de `app.py` ou `storage.py` fait sur `main` avant de
remonter ce cœur ajoute un conflit dans le code le plus délicat du dépôt,
et la résolution peut reprendre la version faible de `_create_new` (C11).

**Preuve.** `git merge-tree --write-tree --name-only 151a86f
origin/feat/android-companion` : conflits dans `CONTRIBUTING.md`,
`docs/ARCHITECTURE.md`, ADR 0009, `SPECIFICATION.md`, `STATE.md`,
`po/POTFILES.in`, **`src/rature/core/storage.py`**,
`tests/static/test_translations.py`. `git diff --stat` sur `src/rature/core` :
4 fichiers, 114 lignes ajoutées, 65 retirées. Divergence de `main` depuis
la base commune : 10 commits.

**Piste.** Remonter d'abord le cœur seul (`state_dir`, `dates.py`) en une
pull request, en gardant le `_create_new` de `main` ; découper ensuite
(D1). C'est la « PR cœur » déjà prévue par `CADRAGE-REVUE.md`, avancée
avant tout découpage.

**Effort.** S.

## 5. Livrables de l'axe

### 5.1 Schéma de l'architecture visée pour le chemin A

Modules nouveaux marqués `[+]`, modifiés `[~]`, inchangés sans marque.
Une flèche se lit « appelle ».

```text
FACES (une par plateforme ; seul endroit avec gi ou flet)
  ui/ [~]  window.py, application.py      android/ [~]  view.py, companion.py
           connexion OAuth, garde du jeton               connexion OAuth, jeton privé
           fil de synchro + GLib.idle_add                 asyncio.to_thread
     |                       |                               |              |
     | gestes, lectures      | fetch hors boucle             | gestes       | fetch hors boucle
     v (boucle d'interface)  v                               v              v
CORE (sans gi ni flet ; copié tel quel dans l'APK par android/stage.py)
  outcomes.py [+]  <- les deux faces : exception de App -> issue, titre, détail
  app.py [~]       App : gestes, archives, textes d'affichage, une heure par geste
     |   \
     |    +-> session.py          règles et passage du jour (inchangé)
     v
  replica.py [+]   objet « copie » : fetch (octets, jeton) / apply (fusion, état) / write
     |   \
     |    +-> merge.py            fusion pure (inchangée)
     |
     +-> LocalCopy  -> storage.py [~]  dossier privé : écriture atomique, archives,
     |                                 decode_main / encode_main purs, data_dir obligatoire
     +-> RemoteCopy -> remote.py [+]   Remote : fingerprint / download / upload
                                       PCloudRemote : urllib, json, ssl (stdlib)
  folder.py [+]    examen et confirmation d'un dossier (Syncthing, Filen), si gardé
```

Qui appelle qui, sur un geste : la face appelle `App.add` sur sa boucle ;
`App` applique la règle de `Session`, écrit la copie locale
(`LocalCopy.write`, rapide) et marque l'envoi en attente. La face lance
ensuite `RemoteCopy.fetch` puis `upload` hors de la boucle ; le résultat
revient sur la boucle par `App.apply_remote`, qui fusionne avec `merge.py`
si le jeton distant a changé, écrit en local, et redemande un envoi si la
fusion diffère de la version distante. Hors ligne, rien ne bloque : la
copie locale fait foi, l'envoi attend.

### 5.2 Découpages à faire avant le chemin A, dans l'ordre

| Ordre | ID | Quoi | Pourquoi à ce rang | Effort |
|---|---|---|---|---|
| 1 | D1 | Remonter le cœur de la branche Android sur `main`, `_create_new` de `main` gardé | Tout le reste touche les mêmes fonctions (AR7). Si les correctifs SY2/C6 et SY4/C5 arrivent avant, D1 se rebase sur eux | S |
| 2 | D2 | Format pur dans `storage` (`decode_main`, `encode_main`, `save` qui rend les octets), `data_dir` obligatoire | Préalable à tout code qui manipule des octets venus d'ailleurs (AR2) ; mécanique, protégé par 107 tests | S |
| 3 | D3 | `core/folder.py`, partie pure (108 lignes) réexportée par `app.py` | Sort de `app.py` ce que le chemin A ne touche pas ; `join` reste | S |
| 4 | D5 | Une fonction de datation dans `Session` | Indépendant du chemin A ; rend SY1 corrigeable en un endroit (AR13) | S |
| 5 | D6 | `core/outcomes.py`, et le garde de `core` étendu à `flet`, `rature_android`, `rature.ui` | Avant que le chemin A n'ajoute trois issues aux deux faces (AR6, AR11) | M |
| 6 | D4 | Objet « copie » et coupe `fetch` / `apply` | Premier pas du chemin A, une fois l'essai de l'axe 0 (5.5) concluant ; avant, il ne sert qu'à SY4 et SY8 | M |

Total avant la première ligne de code pCloud : quatre efforts S, deux
efforts M. D5 peut se faire à tout moment ; D4 n'a de sens que si
l'essai de l'API pCloud confirme le chemin A.


### 5.3 Point 1 : où brancher un stockage distant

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

### 5.4 Point 2 : responsabilités de `app.py` et `session.py`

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

### 5.5 Point 3 : ce que le bureau et le compagnon partagent ou dupliquent

Lu sur `origin/feat/android-companion` (`ca152f3`) :
`android/src/rature_android/companion.py`, et pour le contexte `view.py`
et `android/stage.py`.

**Partagé.** `android/stage.py` copie `src/rature/core/` en entier (et
`i18n.py`) dans l'APK avant chaque construction (`SHARED = ("__init__.py",
"i18n.py", "core")`). Tout module ajouté à `core/` part donc sur le
téléphone sans rien changer à la construction. Le compagnon utilise `App`
pour tout, plus `storage.main_file_path` (pour nommer le fichier dans ses
messages), `migrations.FutureVersionError` et `session.LockedError`.
`merge.py`, `session.py`, `models.py` et `migrations.py` sont identiques
des deux côtés (déjà vu : C11).

**Dupliqué** (lignes de `companion.py` sur la branche, contre `main`) :

| Dans le compagnon | Sur le bureau | Nature |
|---|---|---|
| `_same_folder` (52-61) | `app._same_folder` (161-168), privée | Copie, avec un raccourci `folder == current` et `ValueError` en plus |
| `device_clock` (64-66) | `app._default_clock` (157-158) | Copie exacte |
| `_READ_FAILURES` (44-49) | `window._perform` (490-495), `application._settle` (135-157) | Même tuple de quatre erreurs |
| `_read_failure` (382-408), `load` (271-283) | `application._settle` et `_show_*_message` (135-203) | **12 des 15 messages du compagnon sont mot pour mot ceux du bureau** (script `msgids.py`) |
| `perform` (349-380) | `window._perform` (475-537), seule fonction de `src/` au-dessus du seuil de complexité (C901, 12 pour 10) | Même aiguillage des exceptions vers bannière, message bloquant, message bref ou journal |
| `_read_again` et `_reread_failing` (317-333) | `window._poll` et `_reread_failing` (172, 331-340) | Même règle « une ligne de journal, pas une par relecture » |
| `_changed_under_the_views` et `_shown_date` (335-347) | `window._perform` (521-531) et `_shown_date` | Même détection du jour qui change |
| `settings.read_folder` (fichier dans le stockage privé) | clé GSettings `data-folder` | Deux mémoires du dossier choisi, normal (pas de GSettings sur Android) |

Ce qui n'est pas dupliqué : les décisions propres au téléphone (pas de
« Start Empty », permission « Accès à tous les fichiers »), qui sont des
choix de produit écrits dans `CADRAGE-ANDROID.md`.

**Ce que le chemin A y change.** Il ajoute des issues que les deux faces
devront traiter pareil : réseau absent (travail sur la copie locale, envoi
en attente), jeton refusé (se reconnecter), fichier distant absent
(recréé depuis la copie locale, comme Keepass2Android, C7). Écrites dans
`window.py`, `application.py` **et** `companion.py`, chacune coûte deux
fois, et les deux faces divergent tôt ou tard (AR6).

**Les deux faces appellent `App` sur leur boucle d'interface.** Sur le
bureau, `GLib.timeout_add_seconds` (`window.py:168-175`) appelle `poll`
toutes les 5 s sur la boucle GTK ; aucun fil d'exécution dans `src/`
(`grep -rn "thread\|asyncio\|Gio.Task" src/rature` ne trouve rien). Sur le
téléphone, `_poll_forever` (`view.py:108-120`) appelle `poll` sans
`await` dans la boucle `asyncio` de Flet, et les gestes partent de
gestionnaires `async` qui appellent `App` directement (`view.py:406-408`).
Une requête HTTPS placée dans `App` figerait donc les deux interfaces le
temps de la requête (AR1).

**Où mettre le code pCloud.**

1. `core/remote.py` : l'interface `Remote` du point 1, ses erreurs, et une
   implémentation pCloud en bibliothèque standard seulement
   (`urllib.request`, `json`, `ssl`), conforme à la règle 6. Aucun import
   de `gi` ni de `flet` : la règle « `core/` n'importe jamais `gi` » tient,
   et `stage.py` l'emporte sur le téléphone sans changement. Testable dans
   `tests/core` avec un faux serveur `http.server` de la bibliothèque
   standard, sans dépendance nouvelle.
2. La synchro elle-même (comparer le jeton, télécharger, fusionner avec la
   fusion actuelle, écrire en local, envoyer) dans `core/`, par l'objet
   « copie » de D4, découpée en `fetch` (entrées-sorties seules) et `apply`
   (état, sur la boucle de l'interface).
3. Ce qui reste à chaque face, et seulement cela : la connexion OAuth
   (ouvrir le navigateur, recevoir le jeton), la garde du jeton (stockage
   privé de l'appli sur Android ; sur le bureau un fichier `0o600` du
   dossier d'état, ou le trousseau GNOME, qui passe par `gi` et reste donc
   dans `ui/`), et l'ordonnancement de `fetch` hors de la boucle
   (`threading` puis `GLib.idle_add` sur le bureau, `asyncio.to_thread`
   dans Flet). `core` reçoit le jeton en paramètre, jamais l'inverse.
4. Un module `core/outcomes.py` (D6, sans `gi` ni `flet`, avec `_()` comme
   `core/dates.py`) qui classe une exception de `App` en une issue (bloquer,
   bannière, message bref, journal) avec son titre et son détail : la table
   aujourd'hui écrite deux fois (AR6).
5. Le test de garde `tests/core/test_core_has_no_gtk.py` n'interdit que
   `gi`, `gtk`, `adw`, `gdk` : `import flet`, `import rature_android` ou
   `from rature.ui import …` passent (test jetable `b3`). À étendre avant
   d'ajouter du code partagé (AR11).

### 5.6 Point 4 : graphe des imports et complexité

Script jetable `imports.py` (module `ast`, annexe B), imports à
l'exécution, `TYPE_CHECKING` à part :

```text
couche 0  validation, migrations, dates, search      (aucun import de core)
couche 1  models      -> validation
couche 2  recurrence  -> models
          stats       -> models
          export      -> dates
couche 3  session     -> models, recurrence, validation
couche 4  storage     -> migrations, models, session, validation
couche 5  merge       -> models, session, storage
couche 6  app         -> export, merge, migrations, models, recurrence,
                         search, session, stats, storage
```

- **Aucun cycle**, ni à l'exécution ni en comptant les imports de
  `TYPE_CHECKING`.
- Les couches vont bien du pur vers l'impur, à une exception : `merge.py`,
  pur (« reads no file and no clock »), importe `storage.py`, le module des
  fichiers, pour la seule classe `Store` (`merge.py:33`). Le modèle du
  fichier est réparti entre `models.py` (éléments), `session.py` (`Day`,
  `DAY_KEYS`) et `storage.py` (`Store`, clés du fichier). Sans effet
  aujourd'hui ; pour le chemin A, un module distant qui veut décoder et
  encoder doit importer le module des fichiers (D2 suffit, sans déplacer
  `Store`).
- `ui/` importe à l'exécution `core.app`, `core.dates`, `core.migrations`
  et `core.storage` (AR9).

Complexité : `ruff check --select C90,PLR --statistics src/` donne
10 alertes : 7 `PLR0913` (trop d'arguments, tous en mots-clés :
`Session.__init__`, `edit_recurring`, quatre constructeurs de lignes et
de dialogues de `ui/`), 2 `PLR2004` (le 6 et le 7 des jours de la semaine)
et **un seul `C901` : `window._perform` (12 pour 10)**, l'aiguillage des
exceptions que le compagnon recopie (AR6). Aucune alerte dans `app.py`,
`session.py`, `storage.py` ni `merge.py`. Le compagnon (`companion.py`,
`view.py`) passe les mêmes règles sans alerte.

### 5.7 Point 5 : code mort, paramètres inutilisés, écarts avec les documents

**Paramètres inutilisés.** `ruff check --select ARG src/` : aucun. Le
compagnon (`companion.py`, `view.py`) non plus.

**Code mort.** `vulture` (installé dans le venv du conteneur, rien dans
`pyproject.toml`), seuil 60 %, sur `src/rature` et le compagnon, puis
chaque nom vérifié à la main :

| Nom | Utilisé par | Verdict |
|---|---|---|
| `App.search_archives` (`app.py:509-528`) | 2 fichiers de tests ; la fenêtre des archives lit chaque archive une fois et filtre par `archive_matches` | Mort dans le produit (AR10) |
| `storage.load` (`storage.py:224-225`) | 17 fichiers de tests, aucun module | Aide de test logée dans le produit (AR10) |
| `Session.reorder` (`session.py:379-383`) | 2 fichiers de tests ; l'interface passe par `move_before` | Mort dans le produit (AR10) |
| `migrations._every_other_week` et suivantes | Enregistrées par le décorateur `_migration` | Faux positif |
| `dates.use_catalogue_format` | `src/rature.in:18` | Faux positif |

**Écarts entre `ARCHITECTURE.md`, les ADR et le code.**

| Document | Ce qu'il dit | Ce que fait le code | Gravité |
|---|---|---|---|
| `ARCHITECTURE.md:230-233` | « `ui/` never calls `storage` directly », « `ui/` imports only `rature.core.app` » | `ui/application.py:19` et `ui/data_folder.py:24` importent `rature.core.storage` (`xdg_data_dir`, `main_file_path`) ; quatre modules de `ui/` importent `core.dates`, trois `core.migrations` | Détail (AR9) |
| `ARCHITECTURE.md:309-310` | « A graphical application can be written calling only `App`: no product-behaviour decision is left to make in `ui/` » | Le compagnon a dû réécrire l'aiguillage des erreurs de §3.6 et 12 messages (AR6), et les deux faces ont déjà divergé sur ce qu'est un geste « réussi » après un échec d'écriture (issue #248) | À corriger (AR6) |
| `ARCHITECTURE.md`, « `core/storage.py` » | « XDG paths, reading, atomic writing, archiving » | Contient aussi `Store`, le modèle du fichier entier, que `merge.py` (pur) importe | Détail (dans AR2) |
| `ARCHITECTURE.md:539-541`, ADR 0010 (« What does not change », ligne 442), spec §2.9 | Pas de synchro réseau propre, `core/` n'ouvre aucune connexion, aucun compte | Vrai au commit revu. **Tombe avec le chemin A** : déjà relevé par l'axe 0 (5.3, « Décisions à réécrire ») | Sans objet aujourd'hui |
| ADR 0002 | « No file in `core/` imports `gi`, GTK, Adw or Gdk » | Tenu, et gardé par `test_core_has_no_gtk.py`. Mais le garde ne connaît pas `flet` ni `rature.ui` (AR11) | Détail |

Les renvois à l'ADR 0011 depuis `main` (`STATE.md`, `ROADMAP.md`,
`ADR 0010`) annoncent un document à venir, sans lien : l'ADR existe sur
la branche Android (`docs/adr/0011-android-companion.md`). Pas un lien
mort au sens de la règle 11.

## 6. Points forts à ne pas casser

- **La séparation `core` et `ui` tient, et elle paie.** Aucun `gi` dans
  `core/`, gardé par un test ; le compagnon Android reprend `core/` tel
  quel (`android/stage.py`) et fait tourner la même fusion. C'est ce qui
  rend le chemin A possible avec un seul code pour les deux appareils.
- **Aucun cycle d'imports**, des couches qui vont du pur vers l'impur, et
  une seule horloge lue dans tout le dépôt (`app._default_clock`) : tout le
  reste reçoit `now` en paramètre.
- **Peu de complexité** : une seule alerte C901 dans tout `src/`, aucune
  dans `core/`. Aucun paramètre inutilisé.
- **Des tests qui permettent de découper** : 322 tests passent par l'API
  publique de `App` et de `storage` sur de vrais dossiers, un seul touche un
  attribut privé. Couverture 100 %, mypy vert.
- **`session.py` et `merge.py` purs et identiques sur les deux branches** :
  le chemin A n'a pas à y toucher.
- **Chaque règle cite sa source** (section de la spec, ADR) dans le code :
  on retrouve pourquoi une ligne existe.

## 7. Questions pour VertOurs

1. Ordre des travaux : les correctifs SY2/C6 et SY4/C5 d'abord, puis la
   remontée du cœur Android (D1) rebasée sur eux, ou l'inverse ? Les deux
   touchent `open`, `start_empty` et `_load`. Mon avis : correctifs
   d'abord, puisqu'ils sont en cours.
2. Correctif SY4/C5 : la patience décidée par `core` et le nouvel essai
   programmé par chaque face (recommandé, AR4), ou une attente dans `core`
   (fenêtre figée jusqu'à 30 s) ?
3. Archives dans le chemin A : locales à chaque appareil (l'interface
   `Remote` reste à trois opérations sur un fichier), ou envoyées aussi
   (interface par fichier, plus large) ? Lié à l'issue #242 et à la
   question Q5 de l'axe 0.
4. Le parcours « rejoindre un dossier » (§3.17) reste-t-il après le chemin
   A, pour Syncthing ou Filen, ou disparaît-il ? Cela décide si D3 suffit
   ou si `join` s'efface.
5. Jeton pCloud sur le bureau : fichier `0o600` dans le dossier d'état
   (simple, dans `core`), ou trousseau GNOME (dans `ui/`, par `gi`) ?
6. Des chaînes traduites dans `core/outcomes.py` (comme `core/dates.py`
   aujourd'hui) : acceptable ?
7. Le compagnon importe `LockedError` depuis `session` et `main_file_path`
   depuis `storage` : lui appliquer la règle « `rature.core.app`
   seulement » de `ui/` ?

## 8. Vu en passant, hors de cet axe

- Axe 3 : `App.open` tourne sur la boucle GTK au lancement
  (`application.py:81`). Sur `~/pCloudDrive` lent, la fenêtre tarde
  d'autant (probable, non mesuré).
- Axe 3 : issue #248 (champ de saisie qui garde le texte après un échec
  d'écriture) est le symptôme visible de AR6.
- Axe 5 : aucun test ne fait tourner `App` avec une source lente, ni ne
  vérifie que les faces restent réactives ; les tests du compagnon ne sont
  pas dans la CI (déjà dans `CADRAGE-REVUE.md`).
- Axe 1 : un seul nom de sauvegarde avant migration par dossier
  (`data.json.v4.bak`) ; une seconde source d'octets version 4 n'est pas
  sauvegardée (test `a4`). Sans conséquence avec un seul fichier par
  dossier.
- Axe 0 : dans le chemin A, le dossier local devient privé à l'appli :
  SY9 et C4 (fichiers temporaires vus par les autres appareils) tombent
  d'eux-mêmes.
