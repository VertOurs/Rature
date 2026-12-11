# Revue de code 02 : persistance, migrations et pannes

## 1. En-tête

- Axe : 2 sur 8, persistance, migrations et pannes sur un seul appareil
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du
  6 décembre 2026)
- Branche du rapport : `review/02-persistance`
- Rapports repris : `REVUE-CODE-01-SYNCHRO.md` (axe 1, constats SY…) et
  `REVUE-AXE-0.md` (axe 0, constats C…). Leurs constats sont cités par
  leur ID, pas refaits. SY2/C6 et SY4/C5 ont un correctif en cours ailleurs :
  pas re-signalés
- Fichiers lus en entier : `core/storage.py` (695 lignes),
  `core/migrations.py` (154), `core/validation.py` (92), `core/models.py`
  (454), `logging_setup.py` (53), `core/app.py` lignes 1 à 1000 (le reste,
  les gestes, parcouru), ADR 0003 et 0005, ADR 0009 (addenda du
  1er novembre, du 17 novembre et du 6 décembre, sections « Unreadable or
  missing file » et « Strict type validation »), spec §2.7.10 et §2.9,
  `STATE.md` (« Avancement » seulement), ADR 0010 lignes 335 à 345
  (étape E5, après la contre-vérification)
- Lus en partie : `core/session.py` (`Day`, `from_dict`, `roll_over`),
  `ui/application.py` (lignes 83 à 330 : `_settle` et messages de §3.6),
  `ui/window.py` (`_perform`, relectures, bannière, fermeture),
  `ui/archives_window.py` (lectures d'archives), `main.py`, la liste des
  tests de `test_core_storage`, `test_core_migrations`,
  `test_core_no_hard_link`, `test_core_private_copy`,
  `test_core_validation`, `tests/conftest.py`,
  `tests/data/formats/generate.py`
- Source externe lue : `src/shell-app.c` de gnome-shell (miroir GitHub
  officiel, branche `main`, 11 décembre 2026), lignes 1430 à 1446
- Issues ouvertes qui touchent l'axe : #248 (saisie gardée après un échec
  d'écriture), #249 (`copy_aside` sur un lien symbolique cassé)
- Contrôles de référence (venv local, Python 3.13.18, conteneur en root) :
  - `ruff check .` : vert ; `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont dans
    `tests/static/test_translations.py` (`msgfmt` absent du conteneur,
    écart connu). Les 8 tests ignorés le sont parce que le conteneur tourne
    en root, qui ignore les droits : les pannes de droits de cette revue
    sont donc simulées par monkeypatch, jamais par `chmod`
  - `tests/ui` non lancés : PyGObject n'est pas importable dans le
    conteneur. Ce qui touche `ui/` est établi par lecture
- Tests jetables : 9 fichiers dans `tests/revue_jetable/`, 72 tests
  (paramètres compris), tous verts sauf le cas d'imbrication profonde (PE7), qui échoue
  exprès. Jamais commités, supprimés en fin de session ; le code utile est
  recopié dans les fiches et l'annexe A
- Contre-vérification : un sous-agent neuf a tenté de réfuter PE1 à PE4 et
  de trouver un constat bloquant, avec 13 tests à lui. Aucun constat
  réfuté ; PE1 et PE2 corrigés, PE3 et PE4 complétés (section 9)

## 2. Verdict

1. Un appareil seul n'abîme jamais son fichier : écriture atomique intacte à chaque étape en panne, lecture stricte sans plantage sur environ 2 000 fichiers abîmés et 2 204 troncatures, migrations sans perte sur les 7 échantillons réels. Aucun constat bloquant.
2. La faiblesse est l'après-échec : un geste dont l'écriture a échoué n'existe qu'en mémoire, et fermer la fenêtre le perd sans rien tenter ni prévenir, même disque réparé (**PE1**, à corriger).
3. Le journal ne permet pas de reconstituer une perte : jamais la cause d'un échec (**PE3**), ni le choix « Start Empty », ni la version (**PE4**). Mais lancé depuis GNOME, Rature écrit déjà dans le journal système.
4. Dell : si l'écriture de « Start Empty » a échoué, sa copie privée contient encore les tâches perdues (prouvé, PE2) : la copier ailleurs avant tout lancement.
5. Chemin A : écriture atomique, lecture stricte, migrations et fusion resservent telles quelles ; la copie privée doit devenir une base écrite en premier, jamais ignorée ni écrasée, à plusieurs générations (5.2).

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà vu |
|---|---|---|---|---|---|
| PE1 | À corriger | Prouvé | `core/app.py:688-691`, `core/app.py:961-984`, `ui/window.py:691`, `ui/application.py:413` | Un geste dont l'écriture a échoué n'existe qu'en mémoire jusqu'au geste suivant. La minuterie ne le réécrit pas, même disque réparé (sauf fusion en attente ou fichier changé ailleurs). Fermer la fenêtre ou Ctrl+Q le perd, sans écriture tentée ni avertissement | Le réessai par le seul geste suivant est une décision écrite (ADR 0010, étape E5 ; §3.6 d'après la contre-vérification). La perte à la fermeture ne l'est pas ; #248 voisin |
| PE3 | À corriger | Prouvé | `core/storage.py:194-197`, `core/app.py:230-233`, `core/app.py:414`, `ui/window.py:487-489` | Un échec ne dit jamais sa cause : écriture refusée sans `errno`, fichier illisible sans la raison (vide, tronqué, champ inconnu…). Six échecs n'écrivent aucune ligne : archive illisible, `fsync` et ouverture du dossier, création du dossier de données ou d'`archive/`, mise de côté d'une archive. La fenêtre rattrape l'`OSError` d'un geste sans la journaliser | En partie : SY10 parle des lectures et écritures réussies, pas de la cause des échecs |
| PE4 | À corriger | Prouvé | `core/app.py:346`, `core/app.py:374-406` | Le journal ne garde pas les décisions qui détruisent ou remplacent : un « Start Empty » réussi sur un fichier absent n'écrit aucune ligne, « Save This Device's Data » non plus ; la version de Rature n'apparaît nulle part. Correction de SY10 : lancé depuis GNOME Shell, Rature écrit déjà dans le journal système | Complète SY10 ; corrige sa phrase « il n'existe que si l'application a été lancée depuis un terminal » |
| PE2 | Détail | Prouvé | `core/app.py:379`, `core/app.py:401`, `core/app.py:408-414`, `core/app.py:680-683` | « Start Empty » ou « Save This Device's Data » dont l'écriture est refusée : le message se ferme, seule la bannière reste, et la relecture ne signale plus le fichier absent (voulu : « the user has already chosen »). Si le fichier était illisible, il a été renommé avant l'écriture : le dossier reste sans `data.json`. La copie privée, elle, n'est pas touchée | Axes 0 et 1 : `app.py:408-414` signalé, suite non établie. Prouvé ici |
| PE5 | Détail | Prouvé | `core/storage.py:193-201` | `fsync` du dossier en échec après `os.replace` : le fichier est écrit mais déclaré en échec (bannière), l'empreinte reste l'ancienne, la copie privée garde un geste de retard, aucune ligne au journal. Se répare à la relecture suivante | Oui, axe 1 « vu en passant » (soupçon) : prouvé ici |
| PE6 | Détail | Prouvé | `core/app.py:906-910` | Avant un geste, toute `OSError` de la relecture devient « Rature cannot reach its data folder » avec « Choose a Folder… », y compris un disque plein pendant la sauvegarde avant migration d'un fichier qu'un autre appareil a écrit dans un format plus ancien | Voisin de C9 (pCloud pas prêt pris pour un dossier perdu) |
| PE7 | Détail | Prouvé (`core`), à vérifier (`ui`) | `core/app.py:227-233`, `ui/application.py:133-163`, `ui/application.py:94-96` | Un JSON imbriqué sur plus de mille niveaux lève `RecursionError`, qu'aucun appelant ne rattrape. Plus généralement, toute exception hors de la liste de `_settle` laisse `read_failure_shown` vrai : plus aucune relecture automatique. Fichier fabriqué seulement | Non |
| PE8 | Détail | Prouvé | `core/storage.py:186`, `core/app.py:983`, `ui/window.py:505-506` | Un texte avec un demi-caractère UTF-16 échappé (`\ud83d`) se charge, puis toute écriture lève `UnicodeEncodeError`, journalisée comme « refused business command ». Le fichier ne s'écrit plus jamais. Fichier modifié à la main seulement | Non |
| PE9 | Détail | Prouvé | `core/migrations.py:51-53`, `core/migrations.py:68-70` | Les migrations 1 → 2 et 2 → 3 changent un `{}` ou un `""` en liste vide, en silence ; la 4 → 5 le laisse à la validation, qui le refuse. Une archive ancienne abîmée s'affiche vide au lieu d'illisible | Non |
| PE10 | Détail | Prouvé | `core/session.py:174-189` | Validation des types, pas de la cohérence : deux tâches de même identifiant, ou un compteur en retard sur les numéros, se chargent ; la tâche suivante reprend alors un numéro existant | Non |
| PE11 | Détail | Prouvé | `core/app.py:456-461`, `core/app.py:622` | Une copie privée qui ne se charge pas est ignorée, puis écrasée à l'écriture suivante, sans être mise de côté. `data.json` illisible n'est jamais écrasé, une archive illisible est mise de côté : la copie privée est le seul fichier traité ainsi | Non |
| PE12 | Détail | Prouvé | `core/storage.py:485-497`, `core/storage.py:423-433` | Dossier d'état : un arrêt brutal pendant l'écriture de la copie laisse `.private-copy.json.<pid>.tmp`, avec le texte des tâches, que rien ne supprime jamais (le ménage ne regarde que le dossier de données). Un dossier d'état qui existait déjà en `0o755` le reste | Non |
| PE13 | Détail | Prouvé | `core/storage.py:193` | Un `data.json` qui est un lien symbolique vers un autre dossier est remplacé par un fichier ordinaire à la première écriture : la cible n'est plus jamais mise à jour, sans un mot | Non |

## 4. Fiches des constats à corriger

Aucun constat bloquant : sur un seul appareil, rien dans le code ne détruit
ni n'abîme le fichier de données par lui-même (section 5.1). Deux réserves,
dites franchement : PE1 est une perte que Rature pourrait éviter, une fois
une panne d'écriture passée ; et « Start Empty » confirmé sur un fichier
illisible remplace la seule copie lisible (sous-cas de SY2/C6, section 9).
Les trois fiches ci-dessous partagent le harnais de l'annexe A.

### PE1. Un geste dont l'écriture a échoué n'existe qu'en mémoire, et se perd à la fermeture

**Scénario.**

1. Le disque est plein, ou le dossier passe en lecture seule, ou le quota
   pCloud est atteint (lecture possible, écriture refusée).
2. VertOurs ajoute « B ». La tâche s'affiche, la bannière « Changes could
   not be saved to disk. » apparaît.
3. Il libère de la place. Rien ne se passe : la minuterie relit le
   fichier, le trouve inchangé et n'écrit rien.
4. Il ferme Rature (fenêtre ou Ctrl+Q). Aucune écriture n'est tentée,
   aucun avertissement (`window.py:691` ne garde que la géométrie,
   `_on_quit`, `application.py:413`, quitte directement). « B » n'existe
   plus nulle part, ni sur le disque ni dans la copie privée.

**Pourquoi c'est un défaut.** Que le geste suivant, et lui seul, retente
l'écriture est une décision écrite : « A gesture's own failed write is
retried by the next gesture's write, as before, and not also by the read
before it » (ADR 0010, étape E5, lignes 339 à 342 ; même règle en §3.6
selon la contre-vérification). Deux exceptions, trouvées par elle : une
fusion en attente (`_merge_unsaved`) ou un fichier changé ailleurs font
écrire toute la mémoire, geste compris. Ce qui n'est écrit nulle part,
c'est la perte à la fermeture alors que le disque accepte de nouveau
d'écrire. §3.6 pose ailleurs que quitter en jetant la copie en mémoire
doit être « un clic volontaire » (rapporté par la contre-vérification,
lignes 1455-1456 : section non lue ici, hors des sections permises). Le
compagnon Android, que le système peut tuer à tout moment, est encore
plus exposé.

**Preuve.**

```python
def test_a_failed_gesture_is_not_retried_by_the_timer(data_dir, monkeypatch):
    clock = Clock()
    app = App.open(data_dir, clock=clock)
    app.add("A")
    with monkeypatch.context() as mp:
        mp.setattr(os, "replace", fail(errno.ENOSPC))
        with pytest.raises(OSError):
            app.add("B")
    for _ in range(12):                 # one minute of polls, disk healthy again
        clock.tick(seconds=5)
        app.poll()
    assert app.write_failed
    assert texts(storage.load(data_dir=data_dir)) == ["A"]
    assert texts(App.open(data_dir, clock=clock)) == ["A"]    # passes: B is lost
```

Le test passe : il constate le comportement. Même résultat pour les quatre
pannes d'avant le remplacement (annexe A.1).

**Piste.** À la fermeture et à Ctrl+Q, tenter une dernière écriture si
`write_failed`, et demander confirmation si elle échoue encore. Rouvrir
la décision E5 (réessai à la relecture) seulement si VertOurs le veut
(question 3).

**Effort.** S (`core`), plus S pour la fermeture (`ui/`, axe 3).

### PE3. Un échec ne dit jamais sa cause

**Constat.** Inventaire des lignes écrites quand quelque chose échoue :

| Échec | Ligne au journal | Cause donnée |
|---|---|---|
| Écriture de `data.json` ou d'une archive (création, `fsync`, `os.replace`) | `ERROR failed to write <chemin>` (`storage.py:196`) | Non |
| `fsync` ou ouverture du dossier après `os.replace` | **Aucune** | Non |
| Lecture d'une archive existante (`EIO`) avant de la fusionner | **Aucune** | Non |
| Création du dossier de données (`storage.py:389`) ou d'`archive/` (`storage.py:601`), mise de côté d'une archive illisible (`storage.py:678`) : tous hors du `try` de `_atomic_write_json` | **Aucune** (testé pour `archive/` par la contre-vérification, par lecture pour les deux autres) | Non |
| L'`OSError` d'un geste, vue par la fenêtre | **Aucune** (`window.py:487-489`) | Non |
| Sortie confirmée qui n'écrit pas | `WARNING could not write the data in <dossier>` | Non |
| Fichier illisible | `WARNING the data file cannot be read: <chemin>` (`app.py:232`) | Non : ni « vide », ni « tronqué », ni « champ inconnu » |
| Copie privée qui ne se charge pas, ou ne s'écrit pas | Chemin seul | Non |
| Archive illisible dans Archives, la recherche ou Statistiques | **Aucune** (`app.py:524`, `app.py:555`, `archives_window.py:176`) | Non |
| Dossier inaccessible au démarrage (`OSError`) | `ERROR cannot use the data folder` avec la pile (`application.py:150`) | **Oui** |
| Relecture refusée sur la minuterie ou au retour du focus | `WARNING could not read the data file again` avec la pile (`window.py:273`, `337` ; la minuterie, seulement au premier échec d'une série) | **Oui** |
| Lien physique refusé | `INFO no hard link in …: <strerror>` (`storage.py:323`) | **Oui** |
| Dossier qui ne s'ouvre pas dans le gestionnaire de fichiers | `WARNING could not open the data folder` avec la pile (`window.py:667`) | **Oui** |

**Pourquoi c'est un défaut.** Devant « Rature ne marche plus sur le Dell »,
le journal ne permet pas de séparer un disque plein (`ENOSPC`), un dossier
refusé (`EACCES`, `EPERM`), un disque en lecture seule (`EROFS`), un fichier
vide ou un fichier tronqué. `validation.py` construit pourtant des messages
sans valeur, justement pour pouvoir les journaliser, et `_parse` les jette.

**Preuve.**

```python
def test_the_failure_log_carries_no_reason(data_dir, monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    app = App.open(data_dir, clock=Clock())
    app.add("A")
    with monkeypatch.context() as mp:
        mp.setattr(os, "replace", fail(errno.ENOSPC))
        with pytest.raises(OSError):
            app.add("B")
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
    assert lines == [f"failed to write {data_dir / 'data.json'}"]
```

Le test passe. Pour les lignes absentes : `test_fsync_dir_failure_…` et
`test_an_archive_that_cannot_be_read_stops_the_write` (annexe A.1) ne
trouvent aucune ligne de niveau `WARNING` ou plus.

**Piste.** Ajouter `strerror` et `errno` à chaque ligne d'échec, le type et
le message de l'erreur de validation à « cannot be read » (ils ne portent
jamais de texte de tâche : à garder ainsi), et une ligne dans `_perform`.

**Effort.** S.

### PE4. Les décisions qui remplacent des données ne laissent pas de trace

**Constat.** Un « Start Empty » réussi sur un fichier absent n'écrit que
deux lignes, celles d'avant la décision :

```text
INFO     starting, data directory: %s
WARNING  the data file is missing: %s
```

Rien ne dit « l'utilisateur a choisi Start Empty », ni que la journée vide
a été écrite, ni que la copie privée a été remplacée. Même silence pour
« Save This Device's Data » réussi. Le démarrage ne donne pas la version de
Rature (`app.py:346`), alors que l'axe 1 cite « une version plus ancienne
sur un PC » parmi les hypothèses.

**Correction de SY10.** SY10 écrit que le journal « n'existe que si
l'application a été lancée depuis un terminal ». Sous GNOME, c'est
probablement faux : GNOME Shell lance chaque application avec sa sortie
standard et sa sortie d'erreur branchées sur le journal système, sous
l'identifiant du fichier `.desktop`, ici `io.github.vertours.Rature.desktop`
(`sd_journal_stream_fd (shell_app_get_id (app), LOG_INFO, FALSE)`,
`src/shell-app.c`, lignes 1432 à 1446 sur `main`, lu le 11 décembre 2026 ;
présent aussi sur les branches publiées `gnome-46` à `gnome-49`, vérifié
par la contre-vérification). Le `.desktop` de Rature n'est pas
`DBusActivatable` (`data/io.github.vertours.Rature.desktop.in`) : GLib
lance donc le processus avec ces descripteurs. Les lignes `INFO` de Rature
lancé depuis le menu sont ainsi dans le journal, pour sa durée de
conservation. Non vérifié : que `flatpak run` transmette ces descripteurs
jusqu'au bac à sable (raisonnement seulement), et le comportement sur une
vraie session. Sans objet hors de GNOME, ou pour un lancement depuis un
terminal.

**Pourquoi c'est un défaut.** Pour reconstituer une perte, il faut savoir
quand l'utilisateur a choisi de remplacer des données, avec quelle version,
et ce qui a été écrit à ce moment. SY10 liste les écritures et lectures
ordinaires ; ces décisions-là manquent en plus, et ce sont les seules qui
remplacent des données par choix.

**Preuve.** `test_start_empty_on_a_missing_file_leaves_no_line_of_its_own`
(annexe A.6) : les deux lignes ci-dessus, rien d'autre, au niveau `DEBUG`.
Contre-vérification : « Save This Device's Data » réussi sur un fichier
absent n'écrit que « the data file is missing » ; sur un fichier illisible,
seule la mise de côté laisse une ligne.
`grep -n "version" src/rature/main.py src/rature/core/app.py` : aucune
ligne de journal ne porte la version.

**Piste.** Une ligne `WARNING` par sortie confirmée (« started empty »,
« saved this device's data »), avec l'empreinte courte de ce qui est
écrit ; la version dans la ligne « starting ». Sans texte de tâche.

**Effort.** S.

## 5. Livrables propres à l'axe

### 5.1 Lien avec les symptômes

Ce qu'un seul appareil peut expliquer. Rappel : Rature ne supprime ni ne
renomme jamais `data.json`, sauf la mise de côté d'un fichier illisible
après confirmation (`storage.set_aside`, appelé seulement par
`start_empty` et `save_device_data`). Vérifié par lecture de tous les
`unlink`, `rename` et `replace` de `core/storage.py`.

| Symptôme | Ce que cet axe en dit |
|---|---|
| Dell : fichier absent annoncé | Un appareil seul ne fait pas disparaître `data.json`. Seule exception : un autre appareil qui a mis de côté un fichier illisible puis n'a pas pu écrire (PE2) laisse le dossier sans `data.json`, pour tous. La cause reste à chercher du côté du transport (axe 0) |
| « Start Empty » refusé plusieurs fois, puis accepté, sans effet | **Expliqué si l'écriture a échoué** (PE2, prouvé) : fenêtre vide avec bannière, relecture muette, même message au lancement suivant. L'autre lecture (écriture locale réussie, jamais arrivée dans le cloud) est C2. Le moyen de trancher est sur le Dell : la copie privée (ci-dessous) et le journal système (PE4) |
| Les dernières tâches du Dell sont perdues | SY2/C6 si l'écriture de « Start Empty » a réussi. **Si elle a échoué, la copie privée du Dell contient encore ces tâches** (PE2, prouvé). Autre cause possible, propre à cet axe : des tâches ajoutées sous la bannière d'échec, puis Rature fermé (PE1) |
| Plus rien ne marche sur le Dell ni le PC fixe | Rien de prouvé ici. Le journal ne permettrait pas de dire pourquoi (PE3) ; le journal système de GNOME, s'il existe, dirait au moins quel message et quand (PE4) |
| `os.link` refusé le 6 décembre | Repli prouvé à chaque étape (A.3). Coût résiduel écrit dans l'ADR : un arrêt brutal pendant la copie laisse une sauvegarde tronquée, gardée pour toujours |
| Synchro « une fois sur deux », suppressions qui ne passent pas | Hors de portée d'un seul appareil : un appareil seul garde ses suppressions, à travers les migrations comprises (A.3). Voir axes 0 et 1 |

**À faire sur le Dell avant tout nouveau lancement de Rature** : copier
`~/.var/app/io.github.vertours.Rature/.local/state/rature/private-copy.json`
ailleurs. Chaque écriture réussie la remplace. Voir la question 1.

### 5.2 Ce qui resservira dans le chemin A, et ce qui sera à refaire

Chemin A : une copie locale qui fait foi, dans le stockage privé de
l'appli, et un échange avec pCloud par son API (axe 0, 5.3).

**Resservira tel quel**

- `_atomic_write_json` pour la copie locale : temporaire, `fsync`,
  `os.replace`, `fsync` du dossier. Prouvé à chaque étape (A.1). Dans un
  stockage privé ext4 ou f2fs, lien physique et `fsync` du dossier
  marchent : PE5 et le repli `_create_new` n'y jouent plus
- La lecture stricte (`validation.py`, les `from_dict`) : aucun plantage
  sur environ 2 000 fichiers abîmés, 2 204 troncatures refusées (A.2).
  Elle vaut pour un fichier téléchargé comme pour un fichier lu sur disque
- Les migrations et leur enchaînement : sans perte sur les 7 échantillons
  réels (A.3). `parse_main` prend déjà des octets, ce qui convient à un
  corps de réponse HTTP
- L'empreinte SHA-256 du contenu, pour la copie locale. Côté pCloud, l'API
  donne sa propre empreinte (`hash`, axe 0) : les deux coexisteront
- Le format JSON versionné, `Store.to_dict`, le JSON canonique, la fusion
  (axe 1), la fusion des archives et la mise de côté d'une archive
  illisible
- La taxonomie d'erreurs (`DataFileMissingError`,
  `DataFileUnreadableError`, `FutureVersionError`), qui se transpose en
  « absent du cloud », « contenu illisible », « version plus récente »

**À adapter**

- La sauvegarde avant migration écrit à côté de `main_file_path(data_dir)`.
  Pour un fichier distant, il faut une destination locale : le dossier
  privé, avec un nom qui dit d'où vient le fichier
- La copie privée devient la base locale. Ce qui lui manque pour faire foi
  (point 4 de la checklist, A.4) :
  - [ ] être écrite **avant** l'envoi, comme point de validation du geste.
    Aujourd'hui elle est écrite après `data.json`, et seulement s'il a
    réussi (`app.py:617-622`)
  - [ ] un échec de son écriture doit être un échec du geste, avec la
    bannière. Aujourd'hui : une ligne au journal, rien d'autre (§2.9,
    voulu pour un filet)
  - [ ] ne jamais être ignorée pour son âge. La limite de 30 jours
    (`app.py:465`) protège un filet ; une base qui fait foi n'en a pas
  - [ ] ne jamais être écrasée quand elle ne se charge pas : la mettre de
    côté (PE11)
  - [ ] plusieurs générations, comme le demande déjà SY10
  - [ ] garder l'empreinte distante de la dernière synchro et un drapeau
    « envoi en attente » : sans eux, impossible de distinguer « rien à
    envoyer » de « changements locaux pas encore partis », ni de recréer
    le fichier distant manquant à partir du local (C7)
  - [ ] une identité distante (compte, identifiant du fichier) au lieu du
    chemin du dossier (`_same_folder`, `app.py:462`)
  - [ ] décider du sort des archives (question Q5 de l'axe 0) : elles
    n'ont pas de copie privée aujourd'hui
- `_write_failed` doit se scinder : « écriture locale en échec » (grave,
  bannière) et « envoi en attente » (normal hors ligne, discret)
- PE1 devient plus grave sur Android, où le système tue l'appli : aucun
  état ne doit vivre seulement en mémoire. L'écriture locale par geste,
  synchrone, existe déjà ; il faut que ce soit elle qui fasse foi
- PE3 et PE4 : sur Android, ni terminal ni journal système lisible par
  VertOurs. Il faudra un fichier journal dans le stockage privé, avec les
  causes, et la même règle « jamais de texte de tâche »

**Deviendra inutile**

- Pour le fichier distant : `remove_stale_temp_files` et les noms
  temporaires par numéro de processus (SY9, C4), `_create_new` et le repli
  sans lien physique, `restrict_data_dir_permissions`, la détection des
  copies de conflit, la patience de 30 secondes pour un fichier à moitié
  livré (une API rend un contenu entier ou une erreur), le dossier choisi
  par le portail
- « Start Empty » et « Save This Device's Data » perdent presque tout leur
  sens : un fichier distant absent se recrée depuis la base locale (C7)

**Gênera**

- La copie privée liée au chemin du dossier, et `join`/`examine`
  (`app.py:764-896`) : une grosse part de `App` et de ses tests sert le
  dossier choisi, que le chemin A remplace. À isoler avant d'ajouter le
  distant, pour ne pas faire coexister deux modèles dans `App`
- `DataFolderUnreachableError` et `_check_reachable` mélangent déjà
  « dossier perdu » et « dossier refusé » (PE6, C9) : le réseau et
  l'authentification ajouteront deux cas de plus, à séparer dès le départ

## 6. Points forts à ne pas casser

- L'écriture atomique tient à chaque étape en panne : fichier toujours
  lisible, aucun temporaire orphelin dans le dossier de données (A.1)
- Lecture stricte exemplaire : chaque champ, chaque type, chaque clé
  inconnue ou manquante ; messages sans valeur ; aucun fichier abîmé ne
  passe ni ne fait planter (hors PE7, fabriqué)
- Un fichier illisible n'est jamais écrasé ni renommé d'office ; une
  version plus récente n'est jamais réécrite
- Migrations pures, qui construisent un nouveau dictionnaire, testées sur
  de vrais fichiers de chaque version publiée ; sauvegarde octet pour
  octet, jamais écrasée, en `0o600`
- Passage du jour déterministe : une archive écrite deux fois après une
  panne se refusionne à l'identique, sans doublon (A.1)
- Une copie privée n'est jamais remplacée par une écriture qui a échoué
  (PE2) : elle protège justement contre les sorties confirmées qui
  échouent
- Couverture 100 %, échantillons de format régénérables par
  `generate.py` à partir des tags

## 7. Questions pour VertOurs

1. Sur le Dell, avant de relancer Rature : copier `private-copy.json`
   (chemin en 5.1) ailleurs, puis regarder si les tâches perdues y sont.
   Commande, qui n'affiche que les textes, à lancer sur le Dell (non
   essayée ici) :
   `python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['written_at']); print([t['text'] for t in d['data']['tasks']])" private-copy.json`.
   Si elles y sont, l'écriture de « Start Empty » a échoué (PE2) et elles
   sont récupérables.
2. Rature est-il lancé depuis le menu de GNOME sur le Dell et le PC fixe ?
   Si oui, `journalctl --user -t io.github.vertours.Rature.desktop --since 2026-12-01`
   devrait montrer ses lignes (commande non vérifiée ; à défaut,
   `journalctl --since 2026-12-01 | grep "rature\."`).
3. PE1 : la fermeture doit-elle tenter une dernière écriture et prévenir
   si elle échoue ? Et faut-il rouvrir la décision E5 de l'ADR 0010 (pas de
   réessai d'un geste à la relecture) ?
4. « Start Empty » confirmé sur un fichier illisible remplace la copie
   privée, seule copie lisible (section 9) : le correctif en cours de
   SY2/C6 couvre-t-il aussi ce cas, et le texte de confirmation doit-il
   dire que les changements de cet appareil seront perdus ?
5. Dans le chemin A, la base locale ne doit plus jamais être ignorée pour
   son âge : d'accord pour lever la limite de 30 jours pour elle seule ?
6. Les journaux doivent-ils aller dans un fichier (dossier d'état), au
   moins sur Android ?

## 8. Vu en passant, hors de cet axe

- Axe 1 : une archive illisible est renommée en `.unreadable.bak` avant
  d'écrire celle de l'appareil (`app.py:245-253`). Une archive en cours de
  livraison par l'outil de synchro est un cas « illisible » : le même
  argument que pour `data.json` (« renommer un fichier en cours d'arrivée,
  c'est déjà écrire ») s'applique, et §2.9 l'accepte ici. À regarder avec
  le passage du jour à deux appareils
- Axe 3 : `_perform` ne journalise pas une `OSError` ; `_settle` laisse
  l'application dans l'état « message affiché » pour toute exception
  imprévue (PE7) ; #248 est voisin de PE1
- Axe 1 et chemin A : `_gesture` transforme une `KeyError` ou une
  `ValueError` levée sur des données fraîches en « geste refusé »
  (`app.py:976-981`), y compris quand c'est un bogue. Voulu par l'ADR,
  mais un bogue après une fusion passe alors pour un toast
- Axe 5 : aucun test de panne après `os.replace` (PE5), ni de geste en
  échec suivi d'une relecture (PE1), ni de « Save This Device's Data » qui
  n'écrit pas (PE2 ; « Start Empty » en échec est testé, mais sur un
  dossier vide seulement : `test_core_app.py:257`) ; les tests de droits sont sautés en root, la CI tourne-t-elle
  en root ?

## 9. Constats écartés, et corrections de la contre-vérification

Un sous-agent neuf a tenté de réfuter PE1 à PE4 et de trouver un constat
bloquant, avec ses propres tests (13, tous verts). Numéros de ligne tous
exacts. Aucun constat réfuté. Ce qu'il a fait changer :

- **PE1, corrigé.** « Écrit nulle part » était faux : le réessai par le
  seul geste suivant est la décision E5 de l'ADR 0010 (vérifié ici,
  lignes 339 à 342) et une règle de §3.6. « Jamais réessayé par la
  minuterie » était trop fort : une fusion en attente ou un fichier changé
  ailleurs font écrire toute la mémoire, geste compris (son test
  `test_but_a_pending_merge_retry_does_write_the_gesture`). Reste, et c'est
  le constat : la perte à la fermeture, fenêtre ou Ctrl+Q
- **PE2, rétrogradé en détail.** Au démarrage, `_settle` appelle
  `_present_window()`, pas `data_recovered()` (seulement en cours
  d'exécution). Le silence de la relecture après une sortie confirmée est
  voulu (docstring `app.py:392-393` : « the user has already chosen »). Ce
  qui reste : la mise de côté avant l'écriture, et l'explication du
  symptôme du Dell
- **PE3, complété** : trois échecs muets de plus (création du dossier de
  données et d'`archive/`, mise de côté d'une archive) ; deux lignes qui,
  elles, donnent la cause (`storage.py:323`, `window.py:667`)
- **PE4, complété** : le code de gnome-shell est présent dans les
  branches publiées `gnome-46` à `gnome-49` ; Rature n'est pas
  `DBusActivatable`
- **Candidat bloquant écarté, car déjà couvert par SY2/C6** : `data.json`
  tronqué, copie privée intacte, « Start Empty » confirmé. La copie privée
  devient la journée vide, le fichier mis de côté ne contient que le
  contenu tronqué : plus rien de lisible nulle part. Même mécanisme que
  SY2/C6 (`_save` remplace la copie après toute écriture réussie), variante
  « illisible » au lieu d'« absent ». Non re-signalé, mais à mettre dans
  les tests du correctif en cours (question 4) :

  ```python
  def test_start_empty_success_overwrites_the_only_good_copy(data_dir):
      clock = Clock()
      first = App.open(data_dir, clock=clock)
      first.add("precious")
      (data_dir / "data.json").write_text("{truncated")
      App.start_empty(data_dir, clock=clock)
      private = json.loads(storage.private_copy_path().read_text())
      assert private["data"]["tasks"] == []
      assert next(data_dir.glob("data.json.*.bak")).read_text() == "{truncated"
  ```

Constats écartés avant la contre-vérification :

- **Sauvegarde tronquée par un arrêt brutal sur un stockage sans lien
  physique** : reproduite (A.3), mais limite écrite et acceptée (ADR 0009,
  addendum du 6 décembre ; §2.7.10). Piste de détail, non retenue comme
  constat : vérifier qu'une sauvegarde existante se décode, sinon en faire
  une seconde (`.v4-2.bak`)
- **Copie privée qui ne s'écrit pas** : journalisée sans bannière, voulu
  par §2.9 et déjà testé (`test_a_copy_that_cannot_be_kept_…`). Ne devient
  un défaut que dans le chemin A (5.2)
- **Âge de la copie privée compté en UTC contre une date locale** :
  soupçon d'un jour d'écart. Essai à 00 h 30 heure de Paris : la date UTC
  et la journée de référence (avant 4 h) coïncident. Dans les fuseaux à
  l'ouest de UTC, l'écart va dans le sens qui garde la copie. Écarté
- **Passage du jour sur une longue absence** : `roll_over_to` saute
  directement à la date du jour, sans boucle par jour. Pas de lenteur
- **Mise de côté qui écraserait un fichier** (`set_aside`, `rename`) :
  fenêtre entre `exists()` et `rename()` de quelques microsecondes, sur un
  nom horodaté à la seconde ; #249 traite le cas voisin du lien cassé
- **`os.fsync` sur un dossier FUSE qui ne l'implémente pas** : le noyau
  change `ENOSYS` en succès ; l'axe 0 l'a vu réussir sur un FUSE qui imite
  pCloud. PE5 reste un détail

## 10. Checklist de test manuel

- [ ] Dell : sauvegarder puis inspecter `private-copy.json` (question 1)
- [ ] Dell et PC fixe : `journalctl` (question 2), et noter si Rature est
      lancé depuis le menu ou un terminal
- [ ] Disque plein simulé sur un PC (dossier choisi sur une petite clé USB
      remplie) : ajouter une tâche, vérifier la bannière, libérer de la
      place, attendre une minute, fermer, rouvrir. Attendu au commit revu :
      la tâche est perdue (PE1)
- [ ] Même montage : faire disparaître `data.json`, attendre le message,
      choisir « Save This Device's Data » avec la clé pleine. Attendu : le
      message se ferme, la bannière reste, plus de message ensuite (PE2)
- [ ] Contrôle visuel de la bannière et des messages pendant ces essais
      (axe 3)
- [ ] Sous Flatpak, droits de `~/.var/app/io.github.vertours.Rature/` et de
      `.local/state/rature/` (`stat -c %a`), pour PE12

## Annexe A. Résultats par point de la checklist

Harnais commun aux tests jetables :

```python
PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)

class Clock:
    def __init__(self): self.now = START
    def __call__(self): return self.now
    def tick(self, **kwargs): self.now += timedelta(**kwargs)

def fail(code):
    def raiser(*_a, **_k):
        raise OSError(code, os.strerror(code))
    return raiser
```

### A.1 Panne à chaque étape d'une écriture (point 1)

Un appareil écrit « A », puis le geste « B » tombe en panne à une étape.
Ensuite : la panne disparaît, une relecture de la minuterie, puis
l'application est fermée et rouverte.

| Étape en panne | Disque après | Lisible | Temporaire laissé | Empreinte = disque | Copie privée | Après la minuterie | Après réouverture |
|---|---|---|---|---|---|---|---|
| Création du temporaire, `ENOSPC` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `fsync` du fichier, `EIO` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `os.replace`, `EPERM` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `os.replace`, `ENOSPC` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `fsync` du dossier, `EIO` | A, B | Oui | Non | **Non** | **A** | Échec levé côté `App` | A, B |
| Ouverture du dossier, `EACCES` | A, B | Oui | Non | **Non** | **A** | Échec levé côté `App` | A, B |

Le fichier reste lisible à chaque étape, sans temporaire orphelin :
l'écriture atomique tient. Avant le remplacement, mémoire et disque restent
cohérents (la mémoire a un geste d'avance, marqué `write_failed`). Après le
remplacement, c'est l'inverse : disque juste, état faux (PE5).

```python
@pytest.mark.parametrize("step", list(STEPS))
def test_a_failed_gesture_write_at_each_step(step, data_dir, monkeypatch):
    clock = Clock()
    app = App.open(data_dir, clock=clock)
    app.add("A")
    with monkeypatch.context() as mp:
        STEPS[step](mp)           # monkeypatch of os.replace, os.fsync, os.open…
        with pytest.raises(OSError):
            app.add("B")
    disk = storage.load(data_dir=data_dir)            # readable at every step
    clock.tick(seconds=5)
    app.poll()
    reopened = App.open(data_dir, clock=clock)
```

Pannes pendant l'écriture des archives (passage du jour en attente) :

| Scénario | Résultat |
|---|---|
| Deux archives en attente, la seconde échoue (`ENOSPC`) | La première est écrite et sort de la file, `data.json` intact, la seconde reste en attente. Tué puis rouvert : l'archive se fusionne avec elle-même, aucun doublon, la réserve juste |
| Archive écrite, `data.json` en échec, tué | Rouvert le lendemain : l'archive est refusionnée à l'identique (passage du jour déterministe), réserve et journée justes. Seul le geste du jour est perdu (PE1) |
| Archive existante illisible (`EIO`) | Rien n'est écrit, la bannière s'affiche, **aucune ligne au journal** (PE3) |

### A.2 Lecture (point 2)

| Contenu de `data.json` | Résultat |
|---|---|
| Chacun des 2 204 préfixes d'un vrai fichier de 2 205 octets (version 5, tous les types d'éléments) | 2 204 « illisible », le fichier entier se charge |
| Vide, saut de ligne seul, 64 octets nuls | Illisible |
| Latin-1, UTF-16, UTF-8 avec BOM | Illisible (refusé, jamais mal lu) |
| `[]`, `null`, `"data"` | Illisible |
| `version` : `5.0`, `"5"`, `0`, 5 000 chiffres, `NaN` | Illisible |
| `version` : 6 | « Version plus récente » (`FutureVersionError`) |
| Champ inconnu, en tête ou dans un élément ; champ manquant | Illisible |
| Chaque valeur d'un vrai fichier remplacée par chacune de 13 valeurs (`null`, booléen, entiers, flottant, textes, date impossible, listes, objets) : environ 2 000 fichiers | **Aucun plantage** : soit illisible, soit chargé avec une valeur du bon type |
| Imbrication de 100 000 crochets | **`RecursionError` non rattrapée** (PE7) |
| `"text": "call \ud83d"` | Se charge ; toute écriture échoue ensuite (PE8) |
| Deux tâches de même `id` ; `counter` à 1 | Se chargent ; numéro en double au geste suivant (PE10) |
| Format plus ancien | Voir A.3 |

```python
def test_every_prefix_of_a_real_file_is_refused(data_dir):
    full = real_v5(data_dir)            # a real file, every kind of entry
    storage.forget_private_copy()
    results = Counter(outcome(data_dir, full[:size]) for size in range(len(full)))
    assert results == {"unreadable": len(full) - 1, "loaded": 1}

def test_every_field_with_every_wrong_type(data_dir):
    full = json.loads(real_v5(data_dir))
    for path in _paths(full):           # every key and index, recursively
        for value in VALUES:
            data = copy.deepcopy(full); _set(data, path, value)
            assert not outcome(data_dir, json.dumps(data).encode()).startswith("CRASH")
```

### A.3 Migrations (point 3)

| Essai | Résultat |
|---|---|
| Les 7 échantillons de `tests/data/formats/` (versions 1 à 5), ouverts le jour même puis un geste | Chaque champ de chaque tâche, suppression, item de réserve, récurrente et tâche préparée est identique avant et après, en mémoire puis sur le disque. `data.json.v<N>.bak` égal octet pour octet à l'original, droits `0o600`, aucun pour la version 5. Archives intactes et lisibles |
| Les mêmes, ouverts le lendemain | Le passage du jour archive toutes les tâches et suppressions de l'échantillon |
| Tué juste avant le lien de la sauvegarde | Temporaire `.data.json.v4.bak.<pid>.tmp` laissé ; au lancement suivant il est supprimé et la sauvegarde refaite, entière |
| Lien refusé, tué au milieu de la création exclusive | **Sauvegarde tronquée** (2 363 octets sur 4 726), gardée au lancement suivant ; après le premier geste, plus aucune copie entière du fichier version 4. Limite écrite (ADR 0009, addendum du 6 décembre ; §2.7.10) |
| Migrations 1 → 2 et 2 → 3 sur `{}` ou `""` | Deviennent `[]` (PE9) ; la 4 → 5 laisse la valeur, refusée ensuite |

```python
@pytest.mark.parametrize("tag", TAGS)
def test_a_real_sample_keeps_every_field_through_open_and_write(tag, tmp_path):
    folder = tmp_path / "data"
    shutil.copytree(FORMATS / tag, folder)
    original = (folder / "data.json").read_bytes()
    raw = json.loads(original)
    app = App.open(folder, clock=lambda: SAME_DAY)
    assert _store_view(Store.from_session(app.session)) == _raw_view(raw)
    app.add("after the migration")
    ...
    if raw["version"] < 5:
        assert (folder / f"data.json.v{raw['version']}.bak").read_bytes() == original
```

Le processus tué l'est par `SIGKILL` dans un sous-processus, au point
voulu (remplacement de `os.link`, ou d'un `write` qui n'écrit que la
moitié du contenu).

### A.4 La copie privée (point 4)

| Propriété | Constat |
|---|---|
| Générations | Une seule : chaque écriture réussie la remplace (`storage.py:497`). Après deux gestes, le dossier d'état ne contient que `private-copy.json` |
| Moment | Après `data.json`, et seulement s'il a réussi (`app.py:617-622`). Une écriture de `data.json` en échec laisse la copie intacte (A.1, PE2) |
| Limite d'âge | Ignorée si elle a plus de 30 jours de moins que la journée du fichier (`app.py:465`) |
| Droits | Fichier `0o600` ; dossier créé en `0o700`, mais un dossier existant en `0o755` le reste (PE12) |
| Écriture atomique | Oui, même fonction que `data.json`, `fsync` compris. Un `SIGKILL` juste avant le remplacement laisse l'ancienne copie intacte, et un temporaire jamais supprimé (PE12) |
| Copie qui ne se charge pas | Ignorée avec un avertissement, puis écrasée à l'écriture suivante, rien de mis de côté (PE11) |
| Usage | Seulement au démarrage, fusionnée avec un fichier qui se charge ; jamais seule (C7) |

```python
def test_an_unreadable_copy_is_ignored_then_overwritten(data_dir, state_dir):
    app = App.open(data_dir, clock=Clock())
    app.add("in the file")
    copy = state_dir / "private-copy.json"
    copy.write_text(copy.read_text()[:-40])
    damaged = copy.read_bytes()
    App.open(data_dir, clock=Clock()).add("next")
    assert copy.read_bytes() != damaged
    assert sorted(p.name for p in state_dir.iterdir()) == ["private-copy.json"]

def test_a_kill_while_keeping_the_copy_leaves_its_temp_file_for_good(tmp_path):
    # Sub-process: os.replace sends SIGKILL when its target is the copy.
    ...
    for _ in range(3):
        App.open(data, clock=Clock()).add("later")
    left = sorted(p.name for p in (state / "rature").iterdir())
    # ['.private-copy.json.4422.tmp', 'private-copy.json']
```

### A.5 « Save This Device's Data » dont l'écriture échoue (point 5)

Scénario de PE2, en cours d'exécution : le fichier disparaît ou devient
illisible, le message de §3.6 s'affiche au bout de 30 secondes, « Save This
Device's Data » est confirmé, et l'écriture est refusée (`EACCES`).
`_save_confirmed` journalise sans lever (`app.py:408-414`), `_settle` ferme
le message par `data_recovered()` (`application.py:158-163`), l'empreinte
vaut `None` et la relecture se tait sur le fichier absent
(`app.py:680-683`). Au démarrage (« Start Empty », le cas du Dell) : la
fenêtre s'ouvre sur une journée vide avec la bannière (`window.py:155`), le
lancement suivant redonne le même message, et la copie privée n'a pas
bougé.

```python
@pytest.mark.parametrize("damage", ["missing", "unreadable"])
def test_save_device_data_with_the_write_refused(damage, data_dir, monkeypatch):
    clock = Clock()
    app = App.open(data_dir, clock=clock)
    app.add("kept on this device")
    main = data_dir / "data.json"
    main.unlink() if damage == "missing" else main.write_bytes(b"{half")
    clock.tick(seconds=31); app.poll()
    clock.tick(seconds=31)
    with pytest.raises((DataFileMissingError, DataFileUnreadableError)):
        app.poll()                       # the message of §3.6
    with monkeypatch.context() as mp:
        mp.setattr(storage, "_atomic_write_json", fail(errno.EACCES))
        app.save_device_data()           # no exception
        for _ in range(12):
            clock.tick(seconds=5)
            app.poll()                   # silent: no message any more
        with pytest.raises(OSError):
            app.add("after the way out")
    assert app._fingerprint is None

def test_start_empty_with_the_write_refused_keeps_the_private_copy(data_dir, monkeypatch):
    app = App.open(data_dir, clock=clock); app.add("only here")
    (data_dir / "data.json").unlink()
    with monkeypatch.context() as mp:
        mp.setattr(storage, "_atomic_write_json", fail(errno.EACCES))
        empty = App.start_empty(data_dir, clock=clock)
    assert empty.write_failed and texts(empty) == []
    assert [t.text for t in storage.read_private_copy().store.day.tasks] == ["only here"]
    with pytest.raises(DataFileMissingError):
        App.open(data_dir, clock=clock)  # next launch: the same message
```

Résultat brut :

```text
MISSING     write_failed True, fingerprint None, folder [],
            memory ['after the way out', 'kept on this device'],
            private copy ['kept on this device'],
            log: 3 x "the data file is missing", "could not write the data in …"
UNREADABLE  write_failed True, fingerprint None,
            folder ['data.json.20261207-090102.bak'],
            memory ['after the way out', 'kept on this device'],
            private copy ['kept on this device'],
            log: 3 x "cannot be read", "set an unreadable data file aside: …",
                 "could not write the data in …"
```

Dès que le dossier accepte d'écrire, le geste suivant écrit toute la
mémoire : rien n'est perdu tant que l'application reste ouverte.

### A.6 Le journal (point 6)

```python
def test_start_empty_on_a_missing_file_leaves_no_line_of_its_own(data_dir, caplog):
    caplog.set_level(logging.DEBUG)
    app = App.open(data_dir, clock=clock)
    app.add("only here")
    (data_dir / "data.json").unlink()
    caplog.clear()
    App.start_empty(data_dir, clock=clock)
    # [r.msg for r in caplog.records]:
    # ['starting, data directory: %s', 'the data file is missing: %s']
```

Inventaire des `except` du périmètre (lecture) : aucun n'avale une
exception sans journaliser, sauf `_remove_if_still` (`storage.py:364`,
voulu : ne retire qu'un fichier à soi), la lecture des archives pour
Archives, la recherche et Statistiques (voulu par §3.5 et §3.13, mais sans
ligne), et `_perform` pour l'`OSError` d'un geste (PE3). Les plus larges,
`(OSError, ValueError, KeyError, TypeError, FutureVersionError)`, sont
ceux de la copie privée et des archives : ils ne masquent pas de bogue de
programmation courant, mais ne disent pas laquelle des cinq est arrivée.

### A.7 Divers

```python
def test_the_first_write_replaces_the_link(tmp_path):      # PE13
    App.open(elsewhere, clock=clock).add("written in the cloud folder")
    (data_dir / "data.json").symlink_to(elsewhere / "data.json")
    App.open(data_dir, clock=clock).add("after the link")
    # is_symlink() False; the target still holds only the first task

def test_lone_surrogate_loads_then_every_write_fails(data_dir):   # PE8
    text = json.dumps(full).replace('"call"', '"call \\ud83d"')
    (data_dir / "data.json").write_text(text, encoding="utf-8")
    app = App.open(data_dir, clock=clock)
    with pytest.raises(UnicodeEncodeError):        # a ValueError
        app.add("new")
```
