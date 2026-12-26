# Cadrage : modèle KeePass, accès direct à pCloud

**Statut : brouillon, à valider par VertOurs.** Tant que ce statut ne dit
pas « validée », aucune session autonome ne code à partir de cette fiche
(`docs/internal/MODE-AUTONOME.md`, §2 point 2). Les décisions prises le
11 décembre 2026 font déjà foi ; les décisions restantes portent la
recommandation de la synthèse (`docs/internal/REVUE-CODE-SYNTHESE.md`).

## Pourquoi

VertOurs veut que Rature se comporte comme KeePass. Son fichier de mots de
passe est sur pCloud : KeePassXC l'ouvre dans `~/pCloudDrive` sur les PC,
Keepass2Android l'ouvre sur le téléphone par son propre accès à pCloud,
sans dossier synchronisé ni appli de synchro en plus, et ça marche partout.

Le montage actuel de Rature fait l'inverse : les PC écrivent dans
`~/pCloudDrive`, que la spécification déclare non supporté, et le
compagnon Android (PR brouillon #247) lit un dossier local que FolderSync
synchronise à la main. Depuis l'ajout du téléphone, la synchro marche une
fois sur deux, les suppressions ne passent pas, et le Dell Fedora a perdu
ses dernières tâches (symptômes et causes : synthèse, section 5).

La revue de code du 11 décembre 2026 (neuf axes, synthèse) établit que
l'écart avec KeePass n'est pas dans la façon d'écrire, mais dans ce que
fait l'appli quand le fichier manque, dans ce qu'elle garde en local, et
dans le chemin par lequel elle l'atteint (axe 0, résumé). Le §2.9 de la
spécification (pas de réseau, pas de compte) venait du besoin de faire
simple au début du projet : VertOurs l'a levé le 11 décembre 2026.

## Le principe

Rature parle lui-même à l'API de pCloud, comme Keepass2Android. Une copie
locale, privée à l'appareil, fait foi : chaque geste l'écrit d'abord, puis
l'envoi part en arrière-plan. Un changement venu d'un autre appareil se
voit à l'empreinte `hash` que pCloud donne sans télécharger ; il est
téléchargé puis fusionné par la fusion actuelle (ADR 0010), qui ne change
pas. Sans réseau, on travaille sur la copie locale ; un fichier distant
absent se recrée depuis elle. Téléphone d'abord, PC ensuite.

**Trois règles tranchent tout cas que la fiche ne prévoit pas**, dans cet
ordre :

1. **Jamais de perte silencieuse**, comme aux chantiers 10 et 11.
2. **La copie locale fait foi** : une panne de réseau ou de compte ne
   bloque jamais l'écran ni un geste.
3. **Le plus simple** qui respecte 1 et 2 : bibliothèque standard, un seul
   code de synchro dans `core/` pour les deux faces.

---

## Décisions prises par VertOurs le 11 décembre 2026

Elles ne se rediscutent pas, sauf preuve qu'une d'elles cause un défaut.

### DP1. Chemin A
- Rature parle lui-même à l'API pCloud, avec une copie locale qui fait
  foi, comme Keepass2Android (axe 0, 5.3). Téléphone d'abord, PC ensuite.
- Écarté : le chemin B (sélecteur Android et appli pCloud), plus fragile et
  sans effet sur les PC (axe 0, 5.3).

### DP2. Refactorisations avant le chemin A
- Celles du rapport de l'axe 6 (5.2), dans son ordre : D1, D2, D3, D5, D6,
  puis D4 une fois l'essai pCloud concluant.

### DP3. « Choose a Folder… » depuis le message de dossier injoignable
- Copie les données de l'appareil dans le dossier choisi, en reprenant le
  parcours « rejoindre un dossier » (UI2).
- Précision de la synthèse (T4), qui ne change pas la décision : `App.join`
  relit l'ancien dossier avant de copier (`core/app.py:862`) et lève
  `DataFolderUnreachableError` quand il est injoignable. Il faut une
  variante de `core` qui écrit la mémoire sans relire l'ancien dossier, et
  dit que ses archives y restent ; les dialogues de jonction resservent.

### DP4. Archives sur pCloud
- Les archives vont aussi sur pCloud, en deuxième étape du chemin A, après
  `data.json`.
- Conséquence : le défaut de l'issue #242 (une tâche rayée perdue dans
  l'archive quand deux appareils passent le jour avant de se synchroniser)
  se corrige avant cette étape (K11).

### DP5. Jeton pCloud
- Sur PC : un fichier lisible par le seul utilisateur, dans le dossier
  d'état de Rature. Sur Android : le stockage privé de l'appli.
- Accès limité au dossier `Applications/Rature` si pCloud le permet
  (l'essai K0 le confirme).
- À compléter, sans rien rediscuter (axe 7, 5.2) : fichier créé d'emblée en
  `0o600` par création exclusive, dossier d'état forcé en `0o700` même s'il
  existait (SE9, K13) ; sur Android, jeton exclu de la sauvegarde
  automatique, sinon il part dans le cloud de Google.

### DP6. Essai manuel de l'API avant tout code du chemin A
- Fait par VertOurs, selon le protocole de l'axe 0 (5.5). Pas encore fait.
  C'est l'étape K0, la première de la file.

---

## Décisions restantes

### DR1. Nouvelle rédaction de §2.9
- **Recommandé** : « Rature peut synchroniser elle-même ses données avec
  pCloud, par l'API de pCloud, limitée au dossier `Applications/Rature`.
  Une copie locale, privée à l'appareil, fait foi : un geste l'écrit
  d'abord, l'envoi suit. Sans connexion, Rature travaille sur cette copie
  et envoie plus tard. Aucun autre service, aucun serveur à Rature, aucun
  compte autre que celui de pCloud de l'utilisateur. Sur PC, un dossier
  choisi (Syncthing, Filen) reste possible, avec les règles actuelles. »
  Les phrases sur `~/pCloudDrive` (`SPECIFICATION.md:640-641`) deviennent :
  ni nécessaire ni supporté, l'accès direct le remplace.
- **Écarté** : garder §2.9 et ajouter une exception pour pCloud (deux
  règles contraires dans la même section), ou ouvrir à tout service de
  stockage (WebDAV et autres : plus de code, plus de cas, aucun besoin
  aujourd'hui).
- Suites : ADR nouveau en anglais ; ADR 0010 (`:506`, « opens no network
  connection, needs no account ») et ADR 0009 (`:350`) reçoivent une note
  datée ; §3.6 et §3.17 décrivent les états non bloquants (axe 3, 5.3) ;
  `docs/SYNCING.md` réécrit.

### DR2. Sort des décisions D2 et D3 de `CADRAGE-ANDROID.md`
- **Recommandé** : D2 (FolderSync) et D3 (« Accès à tous les fichiers »)
  sont remplacées par le chemin A. Les données vivent dans le stockage
  privé de l'appli : ni permission, ni sélecteur, ni outil tiers. La
  restriction du Play Store tombe avec elles. D1, D5, D6, D8, D9 et D10
  restent. D4 garde son périmètre, « réglages autres que le dossier »
  devenant « autres que la connexion ». D7 perd
  `flet-permission-handler`, qui ne servait qu'à la permission de D3. D11
  devient « relecture de l'empreinte distante toutes les 5 secondes au
  premier plan et au retour au premier plan, rien en arrière-plan ». Pas
  de mode « dossier » sur le téléphone. L'ADR 0011, sur la branche
  Android, code D2 et D3 : il se réécrit avec K25, avant d'arriver sur
  `main`.
- **Écarté** : garder FolderSync comme mode de secours sur le téléphone.
  C'est le troisième écrivain qui ne sait rien de la fusion (C10), et il
  garderait la permission la plus large d'Android pour un usage que
  VertOurs ne veut plus.
- `CADRAGE-ANDROID.md` est protégé : la note qui dit D2 et D3 remplacées
  s'écrit hors session autonome.

### DR3. Sort de la PR #247
- **Recommandé** : la scinder. D'abord le cœur portable (`state_dir`,
  `dates.py`), en PR propre, rebasé sur `main` avec le `_create_new` de
  `main` (K12). Ensuite le compagnon (`android/`, présentation, workflow
  `android.yml`), en PR propre, une fois le choix de dossier et la
  permission remplacés par l'écran de connexion (K25). La PR #247 se
  ferme quand les deux sont fusionnées ; sa branche sert de source.
- **Écarté** : fusionner #247 telle quelle puis réécrire. `main` recevrait
  FolderSync, `MANAGE_EXTERNAL_STORAGE` et le `_create_new` plus faible
  (C11), pour les retirer ensuite ; et son critère de fin (« une semaine
  d'usage réel » avec FolderSync) n'a plus de sens.

### DR4. Ce que l'essai pCloud doit trancher
Protocole : axe 0, 5.5. **Ne jamais coller le jeton dans une conversation
ni dans un fichier du dépôt.** Trois questions ne sont pas dans les étapes 0
à 4 du protocole : le `hash` rendu par `uploadfile`, l'envoi conditionnel,
le jeton hors de l'URL ; l'essai les ajoute (documentation de l'API ou
essai). La durée du jeton demande sept jours d'attente.

| Question | Si oui | Si non |
|---|---|---|
| Le jeton s'obtient-il sans secret d'application (« Allow implicit grant ») ? | Connexion par le navigateur, aucun secret dans l'appli | Revenir vers VertOurs avant d'écrire une ligne (critère de l'axe 0) |
| L'accès se limite-t-il au dossier `Applications/<appli>` ? | DP5 tel quel ; une racine qui montre autre chose est refusée à la connexion (SE 5.2 point 7) | Revenir vers VertOurs : DP5 l'exigeait « si pCloud le permet » |
| `hash` change-t-il à chaque envoi, vu ailleurs en quelques secondes ? | C'est le jeton distant de la copie (D4, K24) | Revenir vers VertOurs : pas de détection bon marché |
| `uploadfile` rend-il le `hash` du fichier envoyé ? | Une requête de moins par geste | Un `stat` après chaque envoi |
| Un envoi conditionnel existe-t-il (révision ou empreinte attendue) ? | Envoi sous condition (SY8 réglé côté serveur) | Relire `hash` juste avant l'envoi, fusionner après ; l'appareil écrasé refusionne (ADR 0010) |
| Le jeton passe-t-il en en-tête ou dans le corps ? | Jamais dans une URL | URL nettoyées avant tout journal et toute exception (SE 5.2 points 5 et 6) |
| Le jeton tient-il au moins une semaine ? | Reconnexion rare | Revenir vers VertOurs (critère de l'axe 0) |
| Les révisions gardent-elles l'ancien contenu ? | Filet côté serveur, à citer dans l'ADR | Rien de plus : la copie locale fait foi |
| Hôte du compte (`api` ou `eapi`) | Noté, en liste fermée d'hôtes (SE 5.2 point 1) | |
| Le fichier envoyé par l'API se voit-il dans `~/pCloudDrive/Applications/<appli>/` ? | Montage intermédiaire possible : PC sur ce dossier, téléphone par l'API (DR7) | Les PC attendent K26 pour partager le fichier du téléphone |
| Mode avion : quelle erreur ? | Notée, pour l'état « hors ligne » | |
| Le fichier KeePass est-il dans `Applications/Keepass2Android` ? | Confirme le modèle | |
| Étape 0 : `data.json` est-il dans le dossier, ou dans la corbeille, et depuis quand ? | Explique le Dell (synthèse, section 5) | |

### DR5. Le mode « dossier choisi » sur PC
- **Recommandé** : le garder après le chemin A (Syncthing, Filen, et les
  utilisateurs publics du dépôt Flatpak), avec ses règles actuelles ; la
  connexion à pCloud devient un second mode, choisi dans le même dialogue
  « Data Folder ». Le parcours « rejoindre un dossier » reste donc (D3 de
  l'axe 6 suffit).
- **Écarté** : le retirer avec le chemin A. Plus simple pour le code, mais
  une régression pour qui n'utilise pas pCloud, et une décision que rien
  n'impose aujourd'hui.

### DR6. Limite d'âge de la base locale
- **Recommandé** : la copie locale qui fait foi n'est jamais ignorée pour
  son âge (axe 2, question 5). Une version distante plus vieille que les
  traces (30 jours) ne se fusionne pas élément par élément : la plus
  récente fait foi, avec une ligne au journal (SY5, K23).
- **Écarté** : garder la limite de 30 jours de la copie privée. Elle
  protège un filet, pas une base : c'est elle qui fait perdre la copie
  d'un appareil resté plus de 30 jours sans servir (synthèse, résidu de
  C6).

### DR7. Chantier et version
- **Recommandé** : le chantier 11 (compagnon) absorbe le chemin A du
  téléphone et finit en `3.0.0`, sur un montage intermédiaire : le
  téléphone par l'API dans `Applications/Rature`, les PC en `2.4.2` (ou
  plus) sur `~/pCloudDrive/Applications/Rature`, si K0 montre le fichier
  à cet endroit. Un chantier 12 porte le chemin A du PC et les archives
  sur pCloud, en versions `3.x` (`feat`, donc mineures). Critères de fin
  en bas de la file d'étapes.
- **Écarté** : un jalon `4.0.0` pour le seul chemin A du PC. Aucune rupture
  de format n'est prévue : le fichier reste en version 5.

---

## Faits établis

Le 11 décembre 2026, sur `main` en `42778aa` et sur
`origin/feat/android-companion` en `ca152f3`. À revérifier sur la source du
jour avant de s'en servir, jamais de mémoire.

**Le code de `main`**

- `core/app.py:391-422` : « Start Empty » fusionne la copie privée dans le
  jour qu'il écrit (#259).
- `core/app.py:52`, `:278-296`, `:1257-1288` : 30 secondes de patience pour
  toute lecture, décidées dans `core` (`_Patience`, `Opening`,
  `DataFileNotReadyError`) (#260).
- `core/app.py:502-507` : la copie privée d'un autre dossier, ou de plus de
  30 jours, est ignorée ; `core/app.py:641-662` : `_save` écrit les
  archives, `data.json`, puis la copie privée, seulement si `data.json` a
  réussi ; `core/storage.py:485-497` : une seule génération.
- `core/app.py:862` et `:928` : `App.join` relit l'ancien dossier, puis en
  copie les archives.
- `ui/application.py:257`, `:261-283` : « Choose a Folder… » depuis le
  message passe `has_local_data=False`, abandonne la mémoire, écrit une
  journée vide (UI2).
- `ui/application.py:472-473` et `ui/window.py:705-715` : Ctrl+Q contourne
  `close-request`, qui n'écrit que la géométrie (PE1, AC10).
- `core/merge.py:125-128`, `:223-224` ; `core/app.py:46`, `:759-761` : une
  date du futur est suivie, les traces purgées depuis elle, un
  avertissement seul (SY3).
- `core/session.py:272`, `:280`, `:285`, `:295` (`utc(now)`) et `:314`
  (`_stamp(now)`) : un geste est daté par l'horloge, quelle que soit la date
  de l'élément (SY1, AR13).
- `core/storage.py:186` : encodage UTF-8 hors des erreurs rattrapées
  (SE1) ; `core/storage.py:187` et `:423`, appelé en `core/app.py:382` :
  temporaire nommé par le numéro de processus, ménage au démarrage (C4).
- `src/rature/` : aucun fil d'exécution (`grep -rn "thread\|asyncio\|Gio.Task"`
  ne trouve rien) ; toutes les entrées-sorties partent des gestionnaires
  GLib (AR1).
- `build-aux/flatpak/io.github.vertours.Rature.yml:17-21` : `wayland`,
  `fallback-x11`, `dri`, `ipc`, ni réseau ni fichiers.
- `SPECIFICATION.md:640-643` (§2.9 : pas de `~/pCloudDrive`, pas de réseau,
  pas de compte) ; `:1478-1480` (§3.6 : jamais une journée vide pendant
  l'exécution) ; `:2131-2145` (§3.17 : « Sans donnée locale lisible »).
- `docs/adr/0010-merge-across-devices.md:506` (« opens no network
  connection, needs no account ») ; `docs/adr/0009-sync-through-a-chosen-folder.md:350`
  et `docs/SYNCING.md:16` (`~/pCloudDrive` non supporté).
- `tests/conftest.py:21` : seul `XDG_STATE_HOME` est isolé (TE1).
- `.github/workflows/release.yml:8` : tout tag `v*` déclenche la release ;
  `.claude/hooks/autonomous_guard.py:60` : le garde ne refuse que `git tag` ;
  `gh api repos/VertOurs/Rature/rulesets` : une seule règle, sur `main`.
- Dernier tag publié : `v2.4.1`. #259 et #260 attendent la `2.4.2`.

**La branche Android**

- `android/pyproject.toml:18` : `flet==1.1.4`,
  `flet-permission-handler==1.1.4` ; `:51-52` :
  `MANAGE_EXTERNAL_STORAGE`.
- `android/src/rature_android/companion.py:349-352` : `perform` rend vrai
  après un échec d'écriture ; le bureau rend faux (#248, AR6).
- `git merge-tree origin/main origin/feat/android-companion` : 9 fichiers
  en conflit, dont `src/rature/core/app.py` et `src/rature/core/storage.py`.
- Depuis la base commune `2168c15` : `core/app.py`, `core/dates.py`,
  `core/storage.py`, +137 −42 ; `merge.py`, `session.py`, `models.py`,
  `migrations.py` identiques ; `_create_new` plus faible que celui de
  `main` (C11).

**Hors du dépôt** (axe 0, sources clonées le 11 décembre 2026 ;
documentation de pCloud non lue)

- Keepass2Android : accès pCloud à lui, variante « KP2A folder » limitée à
  `Applications/Keepass2Android` et variante « Full access »
  (`PCloudFileStorage.cs:23-26`, `:39-42`) ; jeton dans les préférences
  privées (`PCloudFileStorage.java:345-357`) ; écrit le cache, puis envoie
  le fichier entier (`CachingFileStorage.cs:434-466`) ; empreinte `hash`
  sans télécharger (`PCloudFileStorage.java:129-149`) ; recrée le fichier
  distant depuis le cache (`SynchronizeCachedDatabase.cs:71-79`) ;
  redemande la connexion quand l'API refuse (`PCloudFileStorage.java:423-433`).
- SDK Java officiel de pCloud : connexion de type `token` sans secret,
  option « Allow implicit grant » ; `uploadfile` avec `nopartial` ;
  `RemoteFile.hash()`. **Non vérifié** sur la documentation de l'API.
- Disque `~/pCloudDrive` (`pclsync` du client console) : pas de liens
  physiques (`pfs.c:3440-3473`), `os.replace` mis en file d'envoi locale
  (`pfstasks.c:974-1075`), `chmod` sans effet (`pfs.c:2807-2811`), aucune
  copie de conflit.
- Flatpak de KeePassXC sur Flathub : `--filesystem=host`, sans portail.

---

## File d'étapes

Les règles de `docs/internal/MODE-AUTONOME.md` s'appliquent (conduite,
barrière de qualité de la section 4, relecture par un sous-agent, CI), avec
ces différences, une fois la fiche validée :

- la fiche est celle-ci ;
- une branche et une PR brouillon par étape, chacune depuis `origin/main`
  (sauf mention), dans l'ordre du tableau ;
- le journal est `docs/internal/JOURNAL-KEEPASS.md`, créé par la première
  session, seul sur la branche `chore/keepass-journal`, jamais fusionnée ;
  chaque PR renvoie à lui ;
- chaque correctif commence par un test qui reproduit le défaut, rouge
  avant, vert après ; la synthèse (sections 8 et annexe A) nomme ce test.
  Plusieurs tests des rapports constatent le défaut et passent
  aujourd'hui : les inverser d'abord (liste en section 8 de la synthèse) ;
- une étape marquée « VertOurs » ou « jour » n'est jamais faite la nuit.

**Phase 0 : avant tout code du chemin A**

| Étape | Branche | Contenu | Critère de fin |
|---|---|---|---|
| K0 | VertOurs | Essai de l'API pCloud (DR4, protocole de l'axe 0, 5.5, étapes 0 à 4, et les trois questions ajoutées) | Chaque ligne de DR4 a sa réponse, notée dans `STATE.md` sans le jeton ; aucun « non » sur les critères bloquants, sinon retour vers VertOurs. Au moins sept jours (durée du jeton) |
| K1 | VertOurs | Dans cet ordre : règle de tags `v*` et relecteur sur `release` (CH3, partie réglages), CodeQL si voulu ; relevés du Dell (synthèse 9.2), copie de `private-copy.json` d'abord ; publier puis installer `2.4.2` | Règle de tags visible par `gh api …/rulesets` avant toute session autonome ; relevés faits avant d'installer `2.4.2` ; `2.4.2` sur les PC |

**Phase A : correctifs qui protègent les données**

| Étape | Branche | Contenu | Critère de fin |
|---|---|---|---|
| K2 | `test/isolate-real-data` | TE1 : `XDG_DATA_HOME` et `HOME` jetables pour tous les tests | Le test de l'axe 5 rouge puis vert ; suite entière verte |
| K3 | `fix/refuse-data-from-the-future` | CH1 (SY3) : un fichier daté de plus d'un jour après l'horloge n'est pas fusionné, message qui nomme la date ; même garde pour un `modified` très en avance | Test SY3 vert ; ADR 0010 et §2.9 à jour ; test d'interface du message |
| K4 | `fix/copy-memory-on-choose-folder` | CH2 (UI2, DP3) : variante de `join` sans relecture de l'ancien dossier, dialogues de jonction depuis le message, §3.17 | Test `core` et test d'interface verts ; §3.6 et §3.17 d'accord ; six catalogues |
| K5 | `fix/write-on-quit` | CH5 (PE1, AC10) : une sortie unique, dernière écriture si `write_failed`, question si elle échoue ; géométrie gardée par Ctrl+Q | Test neuf : geste en échec, disque réparé, fermeture par la fenêtre puis par Ctrl+Q, la tâche est sur le disque ; `quit_probe` de l'axe 8 vert. La décision E5 de l'ADR 0010 reste |
| K6 | `fix/refuse-unwritable-data` | CH6 (SE1, PE7, PE8) : `RecursionError` rattrapée, texte que l'UTF-8 ne sait pas écrire refusé à la validation | Les cinq tests de SE1 de l'axe 7 verts (celui de SE6 relève de CH36) |
| K7 | `fix/rollover-dedup-after-merge` | CH7 (SY6) | Test `test_f5` de l'axe 1 vert |
| K8 | `fix/temp-files-per-device` | CH11 (C4, SY9) : nom de temporaire propre à l'appareil, ménage des seuls anciens | Test de l'axe 0 vert |
| K9 | `fix/log-causes-and-decisions` | CH26 : cause des échecs, sorties confirmées, version au démarrage, lignes `DEBUG` sans texte de tâche | Tests de l'axe 2 verts ; un test cherche un texte de tâche et une valeur fautive dans les journaux (SE7) |
| K10 | `fix/say-what-is-set-aside` | CH24, UI4 seul | Test `test_m2` de l'axe 3 |
| K11 | `fix/merge-archives-across-devices` | CH12 (#242) | Ligne 15 du tableau 5.2 de l'axe 1 ; issue #242 fermée par la PR |

**Phase B : refactorisations préalables** (DP2)

| Étape | Branche | Contenu | Critère de fin |
|---|---|---|---|
| K12 | `refactor/portable-core` | CH13 (D1, DR3) : `state_dir` et `dates.py` de la branche Android, `_create_new` de `main` | Sortie du bureau identique ; tests de la branche et de `main` verts |
| K13 | `fix/keep-unmerged-private-copy` | CH4 : une copie non fusionnée est mise de côté, jamais écrasée ; deux ou trois générations ; temporaire nettoyé ; dossier d'état en `0o700` | Test du résidu de C6 (synthèse, annexe A) et test PE11 de l'axe 2 verts |
| K14 | `refactor/pure-format` | CH14 (D2) : `decode_main` et `encode_main` publics, `save` rend les octets, `data_dir` obligatoire | 107 tests protecteurs verts, sans changement |
| K15 | `refactor/folder-module` | CH15 (D3) : `core/folder.py`, partie pure, réexportée par `app.py` | Tests de jonction verts, sans changement |
| K16 | `refactor/one-dating-rule` | CH16 (D5) : une fonction de datation dans `Session`, `_leave` reçoit l'élément | Tests verts, sans changement |
| K17 | `fix/date-gestures-after-the-item` | CH8 (SY1) : un geste est daté au plus tôt juste après la date de l'élément | Test `test_trace` de l'axe 1 vert ; ADR 0010 |
| K18 | `refactor/outcomes` | CH17 (D6) : `core/outcomes.py`, garde de `core` étendu à `flet`, `rature_android`, `rature.ui` | Le bureau ne fait plus que traduire ; aucune chaîne changée |
| K19 | `refactor/replica` | CH18 (D4) : objet « copie », `fetch` et `apply`. Après K0 concluant | Tests de `App` verts sans changement ; `fetch` n'écrit aucun état |

**Phase C : chemin A**

| Étape | Branche | Contenu | Critère de fin |
|---|---|---|---|
| K20 | `docs/keepass-model` | CH23 : ADR nouveau en anglais (DP1 à DP6, DR1 à DR7), §2.9 (DR1), §3.6 et §3.17 (états non bloquants), `docs/SYNCING.md`, `ROADMAP.md` (DR7). Aucun code | Chaque décision dans l'ADR ou la spec ; aucun lien mort |
| K21 | `spike/flet-https` depuis `origin/feat/android-companion` ; essai sur le téléphone par VertOurs | Requête HTTPS depuis le Python embarqué de Flet vers l'hôte relevé en K0, sans jeton ; APK construit par `android.yml` de cette branche | Réussie sur le téléphone, ou BLOQUÉE avec sa raison (certificats : dépendance à valider, règle 6). Branche jamais fusionnée |
| K22 | `feat/pcloud-remote` | `core/remote.py` : interface `Remote` (empreinte, téléchargement, envoi), implémentation pCloud en bibliothèque standard, erreurs « injoignable », « jeton refusé », « absent » ; exigences 1, 5, 6, 9 et 10 de l'axe 7 (5.2 : jeton refusé, jeton effacé et nouvelle connexion demandée) | 100 % des branches contre un faux serveur `http.server` ; un test cherche le jeton dans les journaux ; aucune dépendance |
| K23 | `feat/local-copy-of-record` | Base locale qui fait foi (axe 2, 5.2) : écrite avant l'envoi, un échec est un échec du geste, sans limite d'âge (DR6), mise de côté si elle ne se charge pas, empreinte distante de la dernière synchro, drapeau « envoi en attente » ; CH9 (SY5) | Tests `core` ; un appareil tué entre geste et envoi ne perd rien |
| K24 | `feat/sync-with-pcloud` | La copie distante dans `App` : `fetch` hors boucle, `apply` sur la boucle, envoi en attente, fichier distant absent recréé depuis la base (C7) ; CH10 (SY8) selon K0 | Tests à deux et trois appareils contre le faux serveur : hors ligne, jeton refusé, fichier absent, envoi croisé |
| K25 | `feat/android-pcloud`, depuis la branche Android, PR propre | Compagnon : écran « Connect to pCloud » avec l'exigence 8 de l'axe 7 (paramètre `state` vérifié, écoute sur `127.0.0.1` fermée aussitôt, jeton absent de l'historique du navigateur si le parcours de K0 le permet), jeton privé exclu de la sauvegarde Android (DP5), états de l'axe 3 (5.3), plus de permission ni de choix de dossier (DR2), ADR 0011 réécrit ; `android.yml` | Présentation testée à 100 % ; APK en artefact ; checklist téléphone |
| K26 | `feat/desktop-pcloud`, jour | PC : connexion par le navigateur avec l'exigence 8 de l'axe 7, jeton `0o600` dans le dossier d'état (DP5), fil de synchro et `GLib.idle_add`, `--share=network` seul (fichier protégé), second mode du dialogue « Data Folder » (DR5) | Flatpak construit ; tests ; checklist PC |
| K27 | `feat/archives-on-pcloud` | DP4 : les archives sur pCloud, fusionnées comme `data.json` | Tests à deux appareils ; deux passages du jour croisés ne perdent rien |

**Phase D : à placer librement** (synthèse, section 6)

| Étape | Branche | Contenu | Critère de fin |
|---|---|---|---|
| K28 | `fix/update-rows-in-place` | CH25 (UI1, UI7, UI14), avant K25 de préférence | Tests d'interface ; reconstruction par identifiant |
| K29 | `fix/business-rules-in-core` | CH27 (ME1, ME2, UI6) | Un test par règle |
| K30 | `test/lock-merge-rules` | CH28 sans TE1 (TE2, TE3, TE4, ME9, trois appareils) | Les quatre mutants survivants de l'axe 5 tués |
| K31 | `fix/accessibility` (une PR par groupe) | CH32 à CH35 | Tests statiques étendus ; checklist Orca |
| K32 | `ci/flathub-sdk` et `fix/guard-bash-writes`, jour | CH29 (CI), CH30 (garde), partie `release.yml` de CH3 | Accord explicite (fichiers protégés) |
| K33 | `fix/filen-script` | CH31 (SE2), si Filen reste dans le montage | Test du bac à sable de l'axe 7 vert |

Ordre : la règle de tags de K1 avant toute session autonome ; K0 et le
reste de K1 en parallèle de la phase A ; K2 avant tout autre correctif ;
la phase A avant K12 (synthèse, section 8) ; K12 avant K13 ; K19 et toute
la phase C après K0 concluant.

**Critère de fin du chantier 11** (téléphone, DR7) : une semaine d'usage
réel, téléphone par l'API et Dell Fedora sur
`~/pCloudDrive/Applications/Rature`, sans FolderSync, sans perte.

**Critère de fin du chantier 12** (PC, DR7) : une semaine d'usage réel,
téléphone et Dell Fedora par l'API, sans `~/pCloudDrive`, sans perte ;
puis la même chose avec un second PC.

---

## Hors de la session autonome

| Quoi | Pourquoi pas la nuit | Qui |
|---|---|---|
| Valider cette fiche (statut) | Condition de toute session autonome | VertOurs |
| Essai de l'API, enregistrement de l'appli chez pCloud (K0) | Compte réel, jeton | VertOurs |
| Règle de tags, relecteur sur `release`, CodeQL, relevés du Dell, puis publier `2.4.2` (K1) | Réglages GitHub, release, machine de VertOurs | VertOurs |
| Note « D2 et D3 remplacées » dans `CADRAGE-ANDROID.md` (DR2) | Fichier protégé | Session de jour, accord explicite |
| Cette fiche ajoutée aux chemins protégés du garde, comme les autres fiches | `.claude/` protégé | Session de jour, accord explicite |
| `--share=network` dans le manifeste (K26) | `build-aux/flatpak/` protégé | Session de jour, accord explicite |
| CI, garde, `check-tag` de `release.yml` (K32) | `.github/` et `.claude/` protégés | Session de jour, accord explicite |
| Certificats racines embarqués sur Android, si K21 les montre absents | Dépendance nouvelle (règle 6) | Validation de VertOurs |
| Essais sur le vrai téléphone et les vrais PC, rendu, Orca | Invérifiables dans le conteneur (`CLAUDE.md` §6) | VertOurs, checklist de la synthèse (section 12) |
| Fusion des PR, fermeture de #247, tags, releases | Règles absolues | VertOurs |
