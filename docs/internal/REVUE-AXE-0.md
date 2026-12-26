# Revue de code, axe 0 : le modèle KeePass, accès direct au fichier sur pCloud

**Date** : 11 décembre 2026. **Commit figé** : `151a86f` (main du 6 décembre
2026). **Branche lue en plus** : `origin/feat/android-companion` (`ca152f3`).
Rien n'est corrigé ici : ce document analyse, prouve et compare.

> **Avertissements de lecture**
>
> - Le prompt reçu était coupé au milieu des consignes communes (il s'arrête
>   à « Outils : […] et tout outil installé dans »). Le plan commun du
>   rapport et son emplacement ne me sont donc pas parvenus. J'ai gardé
>   « section 5 = livrables propres à l'axe » et choisi ce fichier.
> - Rien n'est commité ni poussé (`CLAUDE.md` §5.2).
> - Quatre sites n'ont pas pu être ouverts depuis cette session (réseau
>   limité) : `docs.pcloud.com`, `foldersync.io`, `www.pcloud.com`,
>   `support.google.com`. Tout ce qui en dépend est marqué **non vérifié**.

---

## 1. Résumé

1. **L'écart avec KeePass n'est pas dans la façon d'écrire.** Sur PC,
   KeePassXC écrit comme Rature : fichier temporaire puis renommage
   par-dessus. L'écart est ailleurs : ce que fait l'appli quand le fichier
   manque, ce qu'elle garde en local, et par où elle passe pour l'atteindre.
2. **Sur téléphone, l'écart est total.** Keepass2Android parle à pCloud
   lui-même, garde une copie locale qui fait foi, et ne dépend d'aucun
   outil tiers. Le compagnon Rature dépend de FolderSync, lancé à la main.
3. **Deux défauts prouvés par des tests expliquent la perte du Dell
   Fedora** : un fichier absent un instant déclenche tout de suite le
   message bloquant (C5), et « Start Empty » écrase la copie privée qui
   contenait les dernières tâches (C6).
4. **L'incident du 6 décembre (`os.link`, `EPERM`) est reproduit** : c'est
   exactement ce que répond un disque FUSE sans liens physiques, et le
   disque pCloud n'en a pas (C1).
5. **Recommandation** : chemin A, accès direct à pCloud par son API, avec
   une copie locale qui fait foi (le modèle exact de Keepass2Android), sur
   le téléphone d'abord, puis sur les PC. Effort L. Le chemin B (sélecteur
   Android et appli pCloud) est plus fragile et ne règle rien sur PC.
6. **Avant tout code** : un essai à la main de l'API pCloud (section 5.4),
   parce que sa documentation n'a pas pu être lue ici.

---

## 2. Ce qui a été lu et fait

**Dépôt, commit figé** : `CLAUDE.md`, `docs/SYNCING.md`, ADR 0009 et 0010,
`CADRAGE-ANDROID.md`, `CADRAGE-FUSION.md` (titres et D7 à D9),
`SPECIFICATION.md` §2.9 et §3.17, `STATE.md` (« Avancement »),
`core/storage.py`, `core/app.py`, `ui/data_folder.py`, `ui/application.py`,
`build-aux/flatpak/io.github.vertours.Rature.yml`.

**Branche Android** : `android/src/rature_android/companion.py` et
`settings.py`, `android/pyproject.toml`, et le diff de `src/rature/core`.

**Sources externes clonées** (lues, pas seulement leur documentation) :

| Projet | Commit | Ce qui a été lu |
|---|---|---|
| `PhilippC/keepass2android` | `a5af63a` | connecteur pCloud, cache, enregistrement, synchro |
| `keepassxreboot/keepassxc` | `2bc4c18` | `FileWatcher.cpp`, `Database.cpp`, `DatabaseWidget.cpp` |
| `pcloudcom/console-client` | `980d2ca` | `pclsync/pfs.c`, `pfstasks.c`, `pfsupload.c` (le disque virtuel) |
| `flatpak/xdg-desktop-portal` | `6880939` | `document-portal/document-portal-fuse.c` |
| `torvalds/linux` | `v6.18` | `fs/fuse/dir.c` (`fuse_link`) |

**Essais** : un système de fichiers FUSE jetable, avec la table
d'opérations du disque pCloud (pas de `link`), monté dans le conteneur ;
huit tests jetables sur le vrai code de Rature (annexe A), tous verts.

**Écart à signaler** : pour l'essai FUSE j'ai installé `fuse3` et
`libfuse3-dev` par `apt` dans le conteneur jetable. Rien dans le dépôt, rien
dans `pyproject.toml`. La consigne « Outils » étant coupée, je ne sais pas
si elle le permettait.

**Limites** :

- Le client pCloud Drive graphique n'a pas de source publiée. J'ai lu le
  client console officiel, qui contient la bibliothèque `pclsync` du disque
  virtuel. **Hypothèse** : le client graphique utilise le même code.
- Le portail Flatpak et le vrai disque pCloud ne tournent pas dans le
  conteneur : ce qui les concerne est raisonné sur leur source, et dit tel.
- Pas de journaux de VertOurs : les causes de l'incident sont classées par
  vraisemblance, pas établies.

---

## 3. Constats

Gravité : **bloquant** (perte de données), **important**, **à noter**.

### C1. Le disque pCloud ne fait pas de liens physiques : `EPERM` (important, corrigé en 2.4.1)

- Table d'opérations du disque : `pfs.c:3440-3473`. Ni `link`, ni
  `symlink`.
- Le noyau transforme l'absence de `link` en `EPERM` :
  `fs/fuse/dir.c:1157-1161` (v6.18).
- Le portail Flatpak passe le lien au système de fichiers du dessous
  (`linkat`) et rend son erreur telle quelle :
  `document-portal-fuse.c:3147-3149`.
- **Reproduit** : sur le FUSE jetable, `os.link` lève `PermissionError`
  (errno 1), et `storage._write_new` (`storage.py:319-324`) passe par son
  repli avec la ligne de journal
  `no hard link in …: Operation not permitted`.
- C'est mot pour mot l'incident du 6 décembre 2026 (`STATE.md`, ADR 0009,
  addendum du 6 décembre). L'ADR dit « Which of the two refused here is not
  known » : si le dossier était dans `~/pCloudDrive` (**hypothèse**, à
  confirmer par VertOurs), c'est le disque pCloud, pas le portail.

### C2. Sur le disque pCloud, « écrit » ne veut pas dire « dans le cloud » (important)

- `os.replace` (`storage.py:193`) ne fait qu'inscrire deux tâches dans une
  file locale ; l'envoi et le renommage côté serveur viennent après :
  `pfstasks.c:974-1075`, puis `pfsupload.c:1307-1313` (`renamefile`).
- `os.fsync` du fichier ne vide que le cache local du client :
  `pfs.c:1816-1842`. Celui du dossier (`storage.py:369-374`) ne
  synchronise que la base locale du client : `pfs.c:1844-1851`.
- Conséquence : Rature met à jour son empreinte et sa copie privée
  (`app.py:617-622`) alors que rien n'est peut-être parti. Hors ligne, ou
  si l'envoi échoue, les autres appareils ne voient rien, sans aucun signe.
- Chaque écriture de Rature devient, côté serveur, un **nouveau fichier**
  (`.data.json.<pid>.tmp` envoyé, puis renommé sur `data.json`) : l'ancien
  `data.json` est remplacé, il n'est jamais modifié en place.
- Non reproductible ici (pas de client pCloud) : raisonné sur la source.

### C3. Sur le disque pCloud, les droits `0o600` n'ont aucun effet (à noter)

`chmod` répond 0 sans rien faire : `pfs.c:2807-2811`. Les promesses de
l'ADR 0003 sur les droits ne tiennent pas dans ce dossier.

### C4. Les fichiers temporaires sont vus en direct par tous les appareils, et Rature supprime ceux des autres (important)

- Le nom du temporaire dépend du seul numéro de processus :
  `storage.py:187`. Sous Flatpak, le bac à sable a son propre espace de
  numéros (`flatpak-run.c:2437-2438`, `--unshare-pid`), donc le même petit
  numéro sur chaque PC. **À vérifier** sur le Dell :
  `flatpak run --command=sh io.github.vertours.Rature -c 'echo $$'`.
- Au démarrage, `remove_stale_temp_files` (`storage.py:423-433`, appelé en
  `app.py:349`) supprime tout fichier de cette forme. Dans un dossier
  synchronisé classique, les temporaires sont exclus de la synchro
  (`docs/SYNCING.md`). Sur un disque en direct, le temporaire d'un autre PC
  en train d'écrire est visible, et il est supprimé.
- **Prouvé par test** (annexe A, `test_startup_removes_the_temp_file…`).
  Fenêtre courte (le temps d'un envoi), donc rare, mais réelle.
- Si le temporaire disparaît avant le renommage côté serveur, le client
  pCloud abandonne le renommage (`pfsupload.c:1367-1372`, erreur 2009
  « file does not exist, skip ») : l'écriture est perdue côté cloud.

### C5. Un fichier absent un instant déclenche tout de suite le message bloquant (important)

- La patience de 30 secondes n'existe que dans la relecture automatique :
  `app.py:922-939`.
- Au démarrage (`app.py:421-425`), avant un geste (`app.py:973`), au
  retour du focus et sur « Try Again », l'absence lève
  `DataFileMissingError` sans délai, et l'interface propose « Start
  Empty » : `application.py:183-192`.
- **Prouvé par test** (annexe A, `test_missing_file_has_no_grace…`).
- KeePassXC, dans le même cas, garde ce qu'il a en mémoire et ne propose
  jamais de repartir de zéro : `FileWatcher.cpp:144-146`,
  `DatabaseWidget.cpp:2250-2258`.

### C6. « Start Empty » écrase la copie privée : les derniers changements non envoyés sont perdus (bloquant)

- `start_empty` écrit la journée vide (`app.py:381-382`), et toute
  écriture réussie remplace la copie privée par ce qui vient d'être écrit
  (`app.py:616-622`). La copie privée, seul endroit où vivaient encore les
  dernières tâches de l'appareil, devient une journée vide.
- **Prouvé par test** (annexe A,
  `test_start_empty_replaces_the_private_copy`) : même départ, deux
  issues. Si le fichier revient et qu'on fait « Try Again », la copie
  privée ramène la tâche non envoyée. Si on accepte « Start Empty »
  d'abord, la tâche est perdue pour de bon, même quand le fichier revient.
- Le texte de confirmation dit « Changes made on your other synced devices
  will come back at their next sync » (`application.py:285-288`) : vrai
  pour les autres appareils, faux pour celui-ci.
- Ce défaut ne dépend pas de pCloud : il vaut pour Syncthing et Filen.

### C7. La copie privée ne sert pas quand le fichier manque (important)

- Décision de l'ADR 0010 (« Rejected: restoring from the copy on its
  own ») et de §2.9 : la copie ne se fusionne qu'avec un fichier qui se
  charge.
- Keepass2Android fait l'inverse : fichier distant introuvable, il le
  **recrée depuis son cache** (`SynchronizeCachedDatabase.cs:71-79`,
  message « RestoringRemoteFile »).
- C'est le cœur de l'écart : chez KeePass, la copie locale fait foi ; chez
  Rature, c'est le fichier partagé, et la copie locale n'est qu'un filet.

### C8. Sur le disque pCloud, aucune copie de conflit (à noter)

Les copies « (conflicted) » de pCloud ne sont créées que par sa fonction
Sync (`pdownload.c:372-404`, `plibs.c:1649-1665`), jamais par le disque
virtuel (`pfs*.c` n'en contient aucune). Dans `~/pCloudDrive`, le dernier
renommage gagne en silence : la bannière de conflit ne peut pas
s'afficher. La fusion de Rature compense, à condition que l'appareil
écrasé relise le fichier.

### C9. À travers le portail : deux FUSE empilés, et un disque absent ressemble à un dossier perdu (à noter)

- Le portail ne garde aucun cache d'entrées (`document-portal-fuse.c:1751-1752`) :
  pas d'« absent » fantôme venant de lui.
- pCloud non connecté : toute opération répond `EACCES`
  (`pfs.c:718-724`). pCloud non lancé : le dossier n'existe pas. Dans les
  deux cas Rature affiche « Rature cannot reach its data folder » et
  propose « Choose a Folder… » (`app.py:256-263`,
  `application.py:194-203`), ce qui pousse à rechoisir un dossier alors
  qu'il suffit d'attendre pCloud.
- Aucune notification de changement ne traverse le portail (ADR 0009,
  essai du 31 octobre). Sans importance : Rature relit par empreinte.
- KeePassXC en Flatpak ne passe pas par ce portail : son manifeste Flathub
  a `--filesystem=host`
  (<https://github.com/flathub/org.keepassxc.KeePassXC/blob/master/org.keepassxc.KeePassXC.yml>,
  ligne 36). Rature, lui, n'a ni accès fichiers ni réseau
  (`io.github.vertours.Rature.yml:17-21`).

### C10. Téléphone : FolderSync est un troisième écrivain qui ne sait rien de la fusion (important)

- Le compagnon lit un vrai dossier local (`companion.py:264-269`), avec la
  permission « Accès à tous les fichiers »
  (`android/pyproject.toml`, `[tool.flet.android.permission]`).
- Tout dépend de FolderSync : quand il passe, et ce qu'il fait quand les
  deux côtés ont changé. `CADRAGE-ANDROID.md` note que, par défaut, il ne
  fait **rien** dans ce cas (fait relevé le 4 décembre, **non revérifié**
  ici, site inaccessible).
- **Simulé sur le vrai `core`** (annexe A) :
  - règle « ne rien faire » : les deux côtés ne convergent jamais, ni les
    ajouts ni les suppressions ne passent
    (`test_skip_on_conflict_never_converges`) ;
  - règle « le plus récent gagne » : la suppression survit, parce que
    l'appareil écrasé refusionne à sa relecture ou à son démarrage
    (`test_deletion_survives_newest_wins`, deux variantes).
- Avec le disque pCloud côté PC, chaque écriture d'un PC est un fichier
  neuf côté serveur (C2) : FolderSync voit donc un changement distant à
  chaque geste fait sur un PC, ce qui multiplie les cas « les deux côtés
  ont changé ».

### C11. Écarts entre le `core` de la branche et celui du commit figé (à noter)

`git diff 151a86f origin/feat/android-companion -- src/rature/core` :
quatre fichiers, 114 lignes ajoutées, 65 retirées.

- `app.py`, `storage.py` : un paramètre `state_dir` pour ranger la copie
  privée dans le stockage privé de l'appli. Sans effet sur le bureau.
- `dates.py` : formatage portable (D8).
- `storage.py`, `_create_new` : la branche part d'avant le correctif
  `2.4.1` et a sa propre version, **plus faible** : après un échec elle
  supprime le nom sans vérifier que le fichier est toujours le sien
  (`path.unlink`), là où `main` vérifie (`storage.py:358-366`). À la
  fusion, garder la version de `main`.
- `merge.py`, `session.py`, `models.py`, `migrations.py` : **identiques**.
  Même format (version 5), même fusion des deux côtés. Les symptômes ne
  viennent donc pas d'un `core` différent sur le téléphone.
- La branche porte encore la version `2.3.0` dans ses `pyproject.toml`.

### C12. Les documents décrivent un autre montage que celui utilisé (à noter)

`CADRAGE-ANDROID.md` (D2) et l'ADR 0011 parlent de Filen ; l'usage réel
est pCloud. `docs/SYNCING.md` et §2.9 interdisent `~/pCloudDrive` ; c'est
le dossier réellement utilisé sur les PC. Aucun essai réel n'a validé le
montage en place.

---

## 4. Hypothèses et questions

**Hypothèses** (à confirmer ou infirmer par VertOurs) :

- H1. Le « dossier synchronisé réel » de l'incident du 6 décembre était
  dans `~/pCloudDrive`.
- H2. Le client pCloud Drive graphique partage le code `pclsync` lu ici.
- H3. Les PC sont bien en `2.4.1` (non vérifié, d'après le prompt).
- H4. Le compte pCloud est en région Europe (hôte `eapi.pcloud.com`).

**Questions** :

- Q1. Réglages de la paire FolderSync : deux sens ? règle de conflit ?
  suppressions propagées ? exclusion `.*.tmp` ?
- Q2. Sur my.pcloud.com : `data.json` est-il dans le dossier, ou dans la
  corbeille ? Supprimé quand ? (C'est le fait qui manque le plus.)
- Q3. Où est le fichier KeePass dans pCloud : dans
  `Applications/Keepass2Android` ? Si oui, les données de Rature
  iraient de la même façon dans `Applications/Rature` (chemin A).
- Q4. KeePassXC sur les PC : paquet natif ou Flatpak ? (Dans les deux cas
  il ne passe pas par le portail, C9.)
- Q5. Les archives (`archive/`) doivent-elles aller dans le cloud, alors
  que le téléphone ne les montre pas (D4) ?
- Q6. La suite des consignes communes, coupée dans le prompt.

---

## 5. Livrables propres à l'axe

### 5.1 Tableau KeePass contre Rature

| | KeePassXC (PC) | Rature PC (`2.4.1`) | Keepass2Android (pCloud intégré) | Rature téléphone (branche) |
|---|---|---|---|---|
| **Où est le fichier** | `~/pCloudDrive`, disque FUSE de pCloud | Même disque, mais vu à travers le portail Flatpak : chemin `/run/user/…/doc/…` gardé dans GSettings (`data_folder.py:100-103`, `application.py:118-124`) | Dans pCloud ; une copie en cache dans le stockage privé de l'appli (`CachingFileStorage.cs:125-131`, `App.cs:970-986`) | Dossier local du stockage partagé, que FolderSync recopie (`companion.py:264-269`) |
| **Comment l'appli y accède** | Chemin de fichier ordinaire ; en Flatpak, `--filesystem=host` (manifeste Flathub, ligne 36) | Portail de documents, sans permission fichiers ni réseau (`io.github.vertours.Rature.yml:17-21`) | API pCloud, connexion OAuth de type jeton (`PCloudFileStorage.java:264-270`). Deux variantes : « KP2A folder », limitée à `Applications/Keepass2Android`, et « Full access » (`PCloudFileStorage.cs:23-26` et `39-42`, `strings.xml:639-641`). Jeton gardé en clair dans les préférences privées de l'appli (`PCloudFileStorage.java:345-357`) | Permission « Accès à tous les fichiers » (`android/pyproject.toml`), chemin tapé ou choisi (`companion.py:181-245`) |
| **Comment elle écrit** | Par défaut : temporaire puis renommage (`QSaveFile`, `Database.cpp:368-389`). Après 3 échecs, propose de désactiver l'écriture sûre (`DatabaseWidget.cpp:2524-2536`), puis temporaire déplacé ou écriture directe (`Database.cpp:397-469`, `DatabaseWidget.cpp:2602-2608`) | Temporaire `.data.json.<pid>.tmp`, `fsync`, `os.replace`, `fsync` du dossier (`storage.py:182-202`). Sauvegardes : `os.link`, sinon création exclusive (`storage.py:304-355`) | D'abord le cache, puis l'envoi du fichier entier qui remplace le distant (`CachingFileStorage.cs:434-466`, `PCloudFileStorage.java:161-176`, `UploadOptions.OVERRIDE_FILE`). Si l'envoi échoue, le cache garde le changement | Comme le bureau, dans le dossier local ; `os.link` y est refusé, donc création exclusive (C11) |
| **Comment elle voit un changement** | Surveillance du fichier, plus une empreinte du premier kibioctet toutes les 30 secondes (`Database.cpp:192`, `FileWatcher.cpp:60-68` et `132-147`). Avant d'écrire, compare l'empreinte du début du fichier (`Database.cpp:287-315`) | SHA-256 du fichier entier, avant chaque geste, au retour du focus et toutes les 5 secondes (`app.py:675-698`, `922-939`, `961-984`). Aucune surveillance | Empreinte `hash` donnée par pCloud, sans télécharger (`PCloudFileStorage.java:129-149`), vérifiée à l'enregistrement (`SaveDB.cs:149-155`) et à la synchro (`SynchronizeCachedDatabase.cs:66-84`) | Comme le bureau, au premier plan seulement (`companion.py:290-315`) |
| **Quand elle fusionne** | À la détection : recharge seule si rien n'est modifié en mémoire, sinon demande (fusionner, ignorer, abandonner) (`DatabaseWidget.cpp:2216-2221`, `2263-2300`) | À chaque relecture d'un fichier changé, sans rien demander, et écrit le résultat s'il diffère (`app.py:700-735`) | À l'enregistrement et à la synchro, si le distant a changé : demande, ou fusionne d'office selon un réglage (`SaveDB.cs:157-197`, `252-286`, `324-340`) | Comme le bureau |
| **Fichier manquant un instant** | Garde la dernière empreinte connue, ne dit rien (`FileWatcher.cpp:144-146`). Au rechargement, marque la base « modifiée » et continue (`DatabaseWidget.cpp:2250-2258`). Ne propose jamais de repartir de zéro | 30 secondes de patience pour la relecture automatique seulement. Ailleurs : message bloquant tout de suite, avec « Start Empty » (`app.py:421-425`, `application.py:183-192`) (C5, C6) | Ouvre son cache (`CachingFileStorage.cs:197-213`) ; à la synchro, **recrée le fichier distant depuis le cache** (`SynchronizeCachedDatabase.cs:71-79`) | Message bloquant sans « Start Empty » : le compagnon ne crée jamais de journée vide (`companion.py:9-11`, `399-403`) |

Documentation de Keepass2Android qui confirme le code :
<https://github.com/PhilippC/keepass2android/wiki/Keepass2Android-file-handling>
(« first the internal cache is written to. After this, the app tries to
write the actual file. If this fails, the user is notified but the write is
still treated as success »).

**Ce que dit ce tableau.** Le point de VertOurs est exact : Keepass2Android
a bien un accès pCloud à lui, limité par défaut au dossier
`Applications/Keepass2Android`. L'accès complet n'a été ajouté qu'en
version 1.10 (`strings.xml:895`).

### 5.2 Lien avec les symptômes

| Symptôme | Constats qui l'expliquent |
|---|---|
| `os.link` refusé le 6 décembre | **Expliqué** : C1, reproduit (sous l'hypothèse H1) |
| Entre PC ça marchait, « une fois sur deux » depuis le téléphone | **Expliqué en partie** : C10. FolderSync synchronise à la main, et ne fait rien (ou écrase) quand les deux côtés ont changé, ce qui arrive plus souvent puisque chaque geste d'un PC crée un fichier neuf côté serveur (C2). Réglages réels inconnus (Q1) |
| Les ajouts passent partout, pas les suppressions | **Inexpliqué par l'accès au fichier.** Sur le vrai `core`, une suppression survit à une synchro qui écrase (C10, simulation), et le `core` du téléphone fusionne comme celui du PC (C11). À instruire en axe 1 |
| Le Dell annonce un fichier absent et propose de partir de zéro | **Mécanisme expliqué** : C5 (aucune patience au démarrage). **Cause de l'absence non établie.** Candidats, du plus au moins probable : `data.json` supprimé ou jamais arrivé côté cloud (suppression propagée par FolderSync, ou envoi perdu, C2, C4) ; pCloud pas encore prêt au lancement (C9, mais le message serait alors « cannot reach ») |
| « Start Empty » accepté, sans effet | **Inexpliqué**, faute de journaux. Deux lectures possibles : l'écriture locale a réussi mais le fichier n'est jamais arrivé côté cloud, donc le message revient (C2) ; ou l'écriture a échoué, et Rature s'ouvre sur une journée vide avec la bannière d'échec (`app.py:408-414`) |
| Les dernières tâches du Dell sont perdues | **Expliqué** : C6, prouvé par test. Elles vivaient dans la copie privée, que « Start Empty » a remplacée par une journée vide |
| Ni le Dell ni le PC fixe ne marchent, le téléphone oui | **Cohérent** avec un `data.json` absent du cloud : les PC lisent le cloud en direct, le téléphone lit sa copie locale. À confirmer par Q2 |
| FolderSync oblige à synchroniser à la main | **Expliqué** : c'est le montage lui-même (D2). Aucun des deux chemins ci-dessous ne le garde |

### 5.3 Les deux chemins comparés

**Recommandation : chemin A.**

| | **A. Accès direct à pCloud par son API** (recommandé) | **B. Sélecteur Android et appli pCloud** |
|---|---|---|
| **Principe** | Le modèle de Keepass2Android : une copie locale privée fait foi, Rature envoie et relit lui-même un fichier dans pCloud | Rature ouvre le fichier par le sélecteur de fichiers d'Android, que l'appli pCloud alimente |
| **`core/storage.py`** | Inchangé pour la copie locale : elle garde l'écriture atomique. Un module nouveau à côté pour le distant : trois opérations (empreinte, télécharger, envoyer) | À réécrire autour d'octets lus et écrits par des fonctions fournies : plus de chemin, plus de `os.replace`, plus de `fsync` |
| **`core/app.py`** | Une étape de plus autour de ce qui existe : avant un geste et toutes les N secondes, comparer l'empreinte distante ; si elle a changé, télécharger et passer par la fusion actuelle ; après chaque écriture locale, envoyer. La copie privée et le dossier local ne font plus qu'un | Même logique de fusion, mais sans empreinte bon marché : il faut relire tout le fichier à chaque fois (Keepass2Android lui-même n'a pas de détection rapide ici : `AndroidContentStorage.cs:61-69`) |
| **Compagnon** | Plus de dossier à choisir ni de permission : un écran « Se connecter à pCloud ». FolderSync disparaît | Il faut appeler le sélecteur et le fournisseur de documents depuis Python : pas vu dans Flet `1.1.4` (**non vérifié**), sans doute une dépendance native de plus |
| **Bureau** | Même code que le téléphone. Plus besoin de `~/pCloudDrive` ni du client pCloud. Manifeste : `--share=network` à ajouter | Rien : le problème du disque pCloud reste entier |
| **Décisions à réécrire** | §2.9 (« pas de réseau, pas de compte »), ADR 0010 (« opens no network connection »), D2 (FolderSync) et D3 (« Accès à tous les fichiers ») **tombent toutes les deux** ; un nouvel ADR | D3 inversée (le sélecteur remplace la permission), D2 remplacée par l'appli pCloud ; §2.9 presque intact |
| **Jeton d'accès** | Sur le téléphone : stockage privé de l'appli, comme Keepass2Android (`PCloudFileStorage.java:345-357`). Sur PC : fichier `0o600` dans le dossier d'état, ou le trousseau GNOME plus tard. Renouvellement : aucun jeton de rafraîchissement vu dans les SDK officiels ; Keepass2Android redemande la connexion quand l'API refuse (`PCloudFileStorage.java:423-433`). Durée de vie : **non vérifiée** | Aucun : c'est l'appli pCloud qui est connectée |
| **Hors ligne** | On travaille sur la copie locale ; l'envoi attend le retour du réseau, puis fusion (comme `CachingFileStorage.cs:434-466`) | Dépend du cache de l'appli pCloud : rien trouvé dans sa documentation |
| **Garanties perdues** | Pas de « remplacer seulement si inchangé » vu dans l'API (**non vérifié**) : entre la comparaison et l'envoi, un autre appareil peut écrire | Écriture atomique (aucun remplacement atomique dans l'API Android), et le lien vers le fichier peut casser |
| **Comment les compenser** | Fusion avant chaque envoi, relecture après, et la copie locale garde tout : l'appareil écrasé refusionne à sa lecture suivante (la règle de l'ADR 0010, déjà testée) | Fusion avant chaque écriture et copie privée, mais sans moyen sûr de savoir si l'écriture est arrivée dans le cloud |
| **Dépendances** | Aucune : la bibliothèque standard de Python suffit pour l'API (à confirmer sur Android, voir risques) | Probablement une (pont vers Android), à valider (règle 6) |
| **Effort** | **L** | **M à L**, pour le téléphone seul |
| **Risques** | Documentation de l'API non lue ici ; parcours de connexion OAuth à écrire deux fois (GNOME et Flet) ; HTTPS depuis le Python embarqué par Flet à vérifier ; le « dossier d'application » se choisit à l'enregistrement de l'appli chez pCloud (**non vérifié**) | Historique défavorable du fournisseur pCloud (ci-dessous) ; rien de testable sans téléphone |

**Preuves pour le chemin B** (pages ouvertes le 11 décembre 2026) :

- L'API Android n'a pas de remplacement atomique : seulement créer,
  copier, déplacer, renommer, supprimer
  (<https://developer.android.com/reference/android/provider/DocumentsContract>).
- L'accès peut être retiré par le fournisseur
  (<https://developer.android.com/reference/android/provider/DocumentsProvider>,
  `revokeDocumentPermission`).
- L'appli pCloud fournit bien ses fichiers au sélecteur
  (`content://com.pcloud.pcloud.documents/`,
  <https://github.com/Kunzisoft/KeePassDX/wiki/File-Manager-and-Sync>).
- Mais : écriture impossible en 2020
  (<https://github.com/Kunzisoft/KeePassDX/issues/788>), lien invalidé
  (<https://github.com/Kunzisoft/KeePassDX/issues/1517>,
  <https://github.com/Kunzisoft/KeePassDX/issues/1861>), écriture qui
  marche en 2026 « but I sometimes got file conflicts »
  (<https://github.com/Kunzisoft/KeePassDX/issues/2690>).
- Keepass2Android écrit par ce canal en tronquant le fichier (mode
  `rwt`, `AndroidContentStorage.cs:334`), et sa documentation prévient :
  « Many Content Providers store cache copies of the files in a local
  cache, but are not able to resolve conflicts »
  (<https://github.com/PhilippC/keepass2android/wiki/Keepass2Android-file-handling>).

**Preuves pour le chemin A** (source des SDK officiels de pCloud, faute de
documentation) :

- Connexion sans secret d'application, type `token` :
  `AuthorizationActivity.java` du SDK Java
  (<https://github.com/pCloud/pcloud-sdk-java>), option « Allow implicit
  grant » à activer (README du même dépôt). Un type `poll_token`, sans
  redirection, existe dans le SDK JavaScript
  (<https://github.com/pCloud/pcloud-sdk-js>, `src/oauth/index.js`).
- Empreinte du contenu : `RemoteFile.hash()`, « Can be used to detect
  content changes » (même SDK Java).
- Envoi : `uploadfile` avec `nopartial` (« Partial uploads […] WILL NOT BE
  saved on the server ») et remplacement du fichier de même nom
  (`UploadOptions.java`).
- Preuve par l'usage : Keepass2Android lit et écrit ainsi le fichier de
  VertOurs tous les jours.

**Réexamen demandé de D2, D3 et de la mise en garde de `SYNCING.md`** :

- **D2** : « parler à l'API » n'avait été écarté que pour §2.9
  (`CADRAGE-ANDROID.md`, D2). §2.9 levé, la raison disparaît. Les faits
  (C10) montrent que l'outil tiers est la source des ennuis.
- **D3** : son fait est juste (pas d'écriture atomique par le sélecteur
  Android). Sa conclusion ne tient plus avec le chemin A : les données
  vivent dans le stockage privé de l'appli, donc **ni « Accès à tous les
  fichiers » ni sélecteur**. La restriction du Play Store tombe aussi.
- **Mise en garde contre `~/pCloudDrive`** : **justifiée telle qu'écrite
  pour la `2.4.1`** (C1 à C6, et l'incident). Mais sa raison (« atomic-write
  rules were never designed for ») n'est pas la bonne : KeePassXC écrit de
  la même façon au même endroit. Ce qui manque à Rature, c'est la
  tolérance au fichier absent et une copie locale qui fait foi.

### 5.4 Point 5 : le bureau

**Faire marcher `~/pCloudDrive` comme avec KeePassXC est possible**, pas
prouvé impossible. Il faudrait :

- [ ] ne plus écraser la copie privée par une journée vide (C6) ;
- [ ] quand le fichier manque et qu'une copie privée de ce dossier existe,
      proposer de la réécrire au lieu de « Start Empty » (C7) ;
- [ ] la même patience au démarrage et avant un geste que dans la
      relecture automatique (C5) ;
- [ ] un nom de temporaire propre à l'appareil, et ne supprimer que les
      siens (C4) ;
- [ ] un message « pCloud n'est pas prêt » distinct de « dossier perdu »
      (C9).

Effort : **M**. Les deux premiers points valent pour tout dossier
synchronisé, pas seulement pCloud.

**Ce que ça ne règle pas** : Rature resterait aveugle sur l'envoi réel
(C2), dépendant d'un client pCloud fermé, à installer et lancer sur quatre
distributions (Fedora, NixOS, aerynOS).

**Mon avis** : sur PC aussi, le même accès direct que sur le téléphone
(chemin A). Un seul code, un seul comportement, rien à installer à côté.
Les deux premiers points de la liste sont à faire de toute façon, avant
ou pendant.

### 5.5 Protocole d'essai avant tout code

But : vérifier sur le vrai compte ce que la documentation, non lue,
devait dire. **Les noms de paramètres viennent du SDK Java officiel, pas
de la documentation : non vérifiés.** Ne jamais coller le jeton dans une
conversation.

**Étape 0. Constat de l'état actuel (10 minutes, PC et navigateur)**

- [ ] Sur my.pcloud.com : `data.json` est-il dans le dossier de Rature ?
      Dans la corbeille ? Noter les dates.
- [ ] Sur le Dell :
      `flatpak run io.github.vertours.Rature 2>&1 | tee ~/rature.log`,
      puis garder les lignes `starting, data directory`, `is missing`,
      `cannot reach`, `no hard link`.
- [ ] `flatpak run --command=gsettings io.github.vertours.Rature get io.github.vertours.Rature data-folder`
- [ ] `ls -la` du dossier dans `~/pCloudDrive`.
- [ ] Dans FolderSync : l'historique de la paire et ses réglages (Q1).

**Étape 1. L'appli chez pCloud (15 minutes, navigateur)**

- [ ] Enregistrer une appli de test dans la console développeur de pCloud.
- [ ] Noter les choix offerts pour l'accès (dossier d'application ou tout
      le compte) et si « Allow implicit grant » existe.
- [ ] Obtenir un jeton par le navigateur, noter l'hôte renvoyé
      (`api` ou `eapi`).

**Étape 2. Lire et écrire à la main (20 minutes, terminal du PC)**

```sh
H=https://eapi.pcloud.com   # ou api.pcloud.com, selon l'étape 1
read -rs T                  # coller le jeton, il ne s'affiche pas
curl -s "$H/listfolder?path=/&access_token=$T"
curl -s -F file=@data.json "$H/uploadfile?path=/&nopartial=1&access_token=$T"
curl -s "$H/stat?path=/data.json&access_token=$T"
curl -s "$H/getfilelink?path=/data.json&access_token=$T"
```

- [ ] `listfolder` : la racine vue est-elle le dossier de l'appli ?
- [ ] Le fichier apparaît-il dans `~/pCloudDrive/Applications/<appli>/` ?
- [ ] `stat` : noter `hash`. Modifier le fichier, renvoyer : `hash`
      change-t-il ? En combien de secondes ?
- [ ] `getfilelink` : le lien rend-il bien le contenu ?
- [ ] Renvoyer deux fois de suite : l'ancien contenu reste-t-il dans les
      révisions du fichier ?

**Étape 3. Le téléphone (10 minutes)**

- [ ] Ouvrir l'adresse `stat` dans le navigateur du téléphone, en données
      mobiles : même `hash` que sur le PC ?
- [ ] Remplacer le fichier depuis l'appli pCloud du téléphone : le `hash`
      vu du PC change-t-il en moins de 10 secondes ?
- [ ] Mode avion : noter l'erreur rendue.

**Étape 4. La durée du jeton**

- [ ] Rejouer `stat` après 24 heures, puis après 7 jours.

**Critères pour lancer le chemin A** : un jeton s'obtient sans secret
d'application ; l'accès peut se limiter à un dossier ; `hash` change à
chaque envoi ; un envoi est visible ailleurs en quelques secondes ; le
jeton tient au moins une semaine. Un seul « non » : revenir vers
VertOurs avant d'écrire une ligne.

**Reste invérifiable sans code** : HTTPS depuis le Python embarqué par
Flet sur Android. Ce serait le premier pas du développement.

---

## 6. Annexes

### A. Code des tests jetables

Lancés dans `tests/revue_jetable/` (supprimé ensuite), avec
`python3 -m pytest tests/revue_jetable -q` : 8 réussis. Les deux premiers
demandent le montage FUSE jetable (annexe B).

```python
T0 = datetime(2026, 12, 11, 10, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = T0

    def __call__(self) -> datetime:
        self.now += timedelta(seconds=1)
        return self.now


def texts(app: App) -> list[str]:
    return sorted(task.text for task in app.session.day.tasks)


def test_link_is_refused_with_eperm_and_falls_back(fuse_dir, caplog):
    caplog.set_level(logging.INFO)
    (fuse_dir / "a").write_bytes(b"1")
    with pytest.raises(PermissionError) as refused:
        os.link(fuse_dir / "a", fuse_dir / "b")
    assert refused.value.errno == 1
    assert storage._write_new(fuse_dir / "data.json.v4.bak", b"old") is True
    assert (fuse_dir / "data.json.v4.bak").read_bytes() == b"old"
    assert "no hard link" in caplog.text
    assert "Operation not permitted" in caplog.text


def test_whole_gesture_cycle_on_fuse(fuse_dir):
    clock = Clock()
    app = App.start_empty(fuse_dir, chosen=True, clock=clock)
    app.add("one")
    assert not app.write_failed
    other = App.open(fuse_dir, chosen=True, clock=clock)
    other.add("two")
    app.poll()
    assert texts(app) == ["one", "two"]
    assert sorted(p.name for p in fuse_dir.iterdir()) == ["data.json"]


def test_missing_file_has_no_grace_at_startup_or_before_a_gesture(tmp_path):
    clock = Clock()
    folder = tmp_path / "drive"
    folder.mkdir()
    app = App.start_empty(folder, chosen=True, clock=clock)
    app.add("one")
    content = (folder / "data.json").read_bytes()
    (folder / "data.json").unlink()  # the drive shows no file for a moment
    app.poll()  # quiet: 30 seconds of patience
    with pytest.raises(DataFileMissingError):
        app.add("two")  # a gesture: at once
    with pytest.raises(DataFileMissingError):
        App.open(folder, chosen=True, clock=clock)  # a launch: at once
    (folder / "data.json").write_bytes(content)
    app.poll()
    assert texts(app) == ["one"]


def test_start_empty_replaces_the_private_copy(tmp_path):
    clock = Clock()
    folder = tmp_path / "drive"
    folder.mkdir()
    app = App.start_empty(folder, chosen=True, clock=clock)
    app.add("seen by the cloud")
    cloud = (folder / "data.json").read_bytes()
    app.add("written here, never uploaded")
    assert "never uploaded" in storage.private_copy_path().read_text()
    (folder / "data.json").unlink()  # the drive loses the file
    with pytest.raises(DataFileMissingError):
        App.open(folder, chosen=True, clock=clock)
    # Way 1: the file comes back, Try Again: the private copy brings the
    # unsent task back.
    (folder / "data.json").write_bytes(cloud)
    again = App.open(folder, chosen=True, clock=clock)
    assert texts(again) == ["seen by the cloud", "written here, never uploaded"]
    # Way 2: same start, but the user accepts Start Empty first.
    (folder / "data.json").unlink()
    storage.keep_private_copy(
        storage.Store.from_session(again.session), data_dir=folder, written_at=clock()
    )
    empty = App.start_empty(folder, chosen=True, clock=clock)
    assert texts(empty) == []
    assert "never uploaded" not in storage.private_copy_path().read_text()
    (folder / "data.json").write_bytes(cloud)  # the cloud's version arrives
    empty.poll()
    assert texts(empty) == ["seen by the cloud"]  # the unsent task is gone


def test_startup_removes_the_temp_file_of_another_device(tmp_path):
    clock = Clock()
    folder = tmp_path / "drive"
    folder.mkdir()
    App.start_empty(folder, chosen=True, clock=clock).add("one")
    (folder / ".data.json.2.tmp").write_bytes(b"{half")  # another PC, writing
    App.open(folder, chosen=True, clock=clock)
    assert not (folder / ".data.json.2.tmp").exists()
```

Simulation de FolderSync (chaque appareil a son dossier et son dossier
d'état ; `copy` joue la synchro) :

```python
class Device:
    def __init__(self, root: Path, name: str, clock: Clock, mp) -> None:
        self.folder = root / name / "data"
        self.state = root / name / "state"
        self.folder.mkdir(parents=True)
        self.clock, self.mp = clock, mp
        self.app: App | None = None

    def use(self) -> None:
        self.mp.setenv("XDG_STATE_HOME", str(self.state))

    def start(self) -> App:
        self.use()
        self.app = App.open(self.folder, chosen=True, clock=self.clock)
        return self.app

    def texts(self) -> list[str]:
        return sorted(t.text for t in self.app.session.day.tasks)


def copy(src: Device, dst: Device) -> None:
    shutil.copy2(src.folder / "data.json", dst.folder / "data.json")


@pytest.mark.parametrize("phone_open", [True, False])
def test_deletion_survives_newest_wins(tmp_path, monkeypatch, phone_open):
    clock = Clock()
    pc = Device(tmp_path, "pc", clock, monkeypatch)
    phone = Device(tmp_path, "phone", clock, monkeypatch)
    pc.use()
    pc.app = App.start_empty(pc.folder, chosen=True, clock=clock)
    pc.app.add("X")
    copy(pc, phone)
    phone.start()
    phone.app.delete(phone.app.session.day.tasks[0].id)  # not synced yet
    pc.use()
    pc.app.add("Y")  # later: the PC's file is the newest
    copy(pc, phone)  # "use newest": the phone's file is replaced
    if phone_open:
        phone.use()
        phone.app.poll()
    else:
        phone.start()  # the private copy
    assert phone.texts() == ["Y"]
    copy(phone, pc)  # next manual sync
    pc.use()
    pc.app.poll()
    assert pc.texts() == ["Y"]


def test_skip_on_conflict_never_converges(tmp_path, monkeypatch):
    clock = Clock()
    pc = Device(tmp_path, "pc", clock, monkeypatch)
    phone = Device(tmp_path, "phone", clock, monkeypatch)
    pc.use()
    pc.app = App.start_empty(pc.folder, chosen=True, clock=clock)
    pc.app.add("X")
    copy(pc, phone)
    phone.start()
    phone.app.delete(phone.app.session.day.tasks[0].id)
    pc.use()
    pc.app.add("Y")
    pc.app.poll()  # both changed, the tool does nothing
    phone.use()
    phone.app.poll()
    assert pc.texts() == ["X", "Y"]  # the deletion never arrives
    assert phone.texts() == []  # the addition never arrives either
```

### B. Le système de fichiers FUSE jetable

Un programme C d'environ 70 lignes (API haut niveau de libfuse 3.14) qui
recopie un dossier réel, avec la table d'opérations de `pfs.c:3440-3473` :
`getattr`, `readdir`, `open`, `create`, `release`, `flush`, `fsync`,
`fsyncdir`, `read`, `write`, `mkdir`, `rmdir`, `unlink`, `rename`,
`statfs`, `chmod` (répond 0 sans rien faire), `chown`, `utimens`,
`truncate`. Ni `link`, ni `symlink`. Noyau du conteneur : 6.18.

Résultats bruts :

```text
link                -> OSError 1 Operation not permitted (PermissionError)
replace             -> OK
fsync du dossier    -> OK
chmod 600 puis stat -> 0o100644 (sans effet)
open "xb"           -> OK
INFO rature.core.storage: no hard link in …/mnt/proof: Operation not permitted
```

Ce montage imite la table d'opérations du disque pCloud, **pas** sa file
d'envoi (C2) : celle-ci n'est pas reproduite.

### C. Pages qui n'ont pas pu être ouvertes

| Site | Ce qui reste non vérifié |
|---|---|
| `docs.pcloud.com` (toutes les pages) | Types d'accès d'une appli (dossier d'application ou tout le compte), durée de vie du jeton, paramètre de remplacement conditionnel, révisions, limites d'appels |
| `foldersync.io` | Règle de conflit par défaut, propagation des suppressions, synchro instantanée, prise en charge de pCloud |
| `www.pcloud.com` | Comportement hors ligne du fournisseur de documents de l'appli Android |
| `support.google.com` | Texte de la règle du Play Store sur « Accès à tous les fichiers » (la page développeur Android, elle, a été lue) |

Pour les lever : autoriser ces quatre hôtes dans les réglages réseau de
l'environnement, ou dérouler le protocole 5.5, qui répond aux mêmes
questions sur le vrai compte.
