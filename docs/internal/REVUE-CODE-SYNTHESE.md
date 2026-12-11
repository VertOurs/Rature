# Revue de code : synthèse des neuf axes

Analyse seulement : rien n'est corrigé ici, aucune issue n'est créée,
`STATE.md` et `CHANGELOG.md` ne sont pas touchés.

## 1. En-tête

- Date : 11 décembre 2026
- Commit de la synthèse : `42778aa` (`origin/main` du 11 décembre 2026,
  avec #259, #260 et les rapports des axes 4 et 7)
- Branche : `review/99-synthese`
- Documents lus : `CLAUDE.md` ; `MODE-AUTONOME.md`, `CADRAGE-REVUE.md` et
  `CADRAGE-ANDROID.md` comme modèles de fiche ; de `SPECIFICATION.md`,
  §2.9 (lignes 627 à 660), §3.6 (lignes 1470 à 1490) et §3.17
  (lignes 2128 à 2145) ; de `STATE.md`, « Avancement » ; `SECURITY.md` ;
  `ROADMAP.md`, vue d'ensemble et chantier 11

**Les neuf rapports, lus en entier**

| Axe | Rapport | Trouvé | Commit revu | Limites déclarées |
|---|---|---|---|---|
| 0 | `REVUE-AXE-0.md` | branche `ccr-4722c313-vvypqp` (`aa5a486`) | `151a86f` | Prompt reçu coupé (plan commun absent) ; `docs.pcloud.com`, `foldersync.io`, `www.pcloud.com`, `support.google.com` non ouverts ; client pCloud Drive graphique sans source (hypothèse H2) |
| 1 | `REVUE-CODE-01-SYNCHRO.md` | `review/01-synchro` (`e1b9859`) | `151a86f` | `test_core_join_folder` non lu |
| 2 | `REVUE-CODE-02-PERSISTANCE.md` | `review/02-persistance` (`678a78a`) | `151a86f` | `ui/` établi par lecture (PyGObject absent) ; §3.6 non lue |
| 3 | `REVUE-CODE-03-INTERFACE.md` | `review/03-interface` (`b580fd6`) | `151a86f` | GTK 4.24 de conda-forge sous Xvfb, pas le SDK GNOME 51 ; §3.17 et §3.11 non lues |
| 4 | `REVUE-CODE-04-METIER.md` | `main` (#261) | `9010397` | Partie synchro de `app.py` survolée seulement |
| 5 | `REVUE-CODE-05-TESTS.md` | `review/05-tests` (`17406c0`) | `9010397` | Réglages de l'environnement `release` illisibles |
| 6 | `REVUE-CODE-06-ARCHITECTURE.md` | `review/06-architecture` (`42687ad`) | `151a86f` | Flet absent : fil d'exécution des gestes du compagnon non vérifié |
| 7 | `REVUE-CODE-07-SECURITE.md` | `main` (#262) | `9010397` | Page des runtimes Flathub injoignable (point 7 non conclu) ; API des environnements GitHub refusée |
| 8 | `REVUE-CODE-08-ACCESSIBILITE.md` | `review/08-accessibilite` (`7fd568e`) | `9010397` | GTK 4.14 et libadwaita 1.5, pas le runtime 51 ; HIG non lue ; parole d'Orca non entendue |

- Aucun rapport ne porte « INCOMPLET » ni « EN COURS ». Le plus proche
  d'un rapport incomplet est celui de l'axe 0 (prompt coupé, il le dit) :
  ses constats comptent, avec ses limites.
- Les sept rapports absents de `main` sont copiés dans `docs/internal/`
  par la même pull request, texte inchangé. Seule différence : `ruff format`
  a remis en forme le Python de leurs blocs de code (coupures de lignes),
  faute de quoi le job `lint` de la CI échouait (`ruff` 0.17.6 formate
  aussi les blocs Python des fichiers Markdown).
- `JOURNAL-REVUE.md` (branche `chore/review-journal`) porte sur la revue du
  dépôt du 6 décembre, pas sur celle-ci : non repris.

**Contrôles de référence** (venv, Python 3.13.18, `gettext` installé par
apt dans le conteneur) : `ruff check .` vert ; `ruff format --check .` vert
(133 fichiers ; 142 sur cette branche) ; `mypy` vert (13 fichiers) ; `pytest --cov --ignore=tests/ui` :
1370 passés, 8 ignorés (droits, sous root), couverture 100 %. Mêmes
résultats sur la branche de cette synthèse, après la remise en forme.

**Revérification** : 10 tests jetables dans `tests/revue_jetable/`, lancés
sur `42778aa`, supprimés ensuite (section 4, code en annexe A).

**Hypothèses de la synthèse** (aucune question posée, consigne) :

- HS1. Les PC sont en `2.4.1`, sans #259 ni #260 : le dernier tag est
  `v2.4.1`, les deux correctifs ne sont pas publiés. Les symptômes viennent
  donc d'un code sans eux.
- HS2. Le dossier de données des PC est dans `~/pCloudDrive` (H1 de
  l'axe 0, cohérent avec le montage décrit).
- HS3. Une session cloud pousse des branches sur ce dépôt ; qu'elle puisse
  pousser un tag n'est pas vérifié (pas essayé, à dessein). SE3 est traité
  comme bloquant tant que ce n'est pas exclu.
- HS4. Sur PC, le mode « dossier choisi » (§3.17 : Syncthing, Filen)
  reste après le chemin A, tant que VertOurs ne le retire pas.
- HS5. Les réponses aux questions des axes que les six décisions ne
  tranchent pas sont celles recommandées par les rapports (section 9.4).

## 2. Verdict

1. Les pertes du Dell (C6/SY2, C5/SY4) sont corrigées sur `main` (#259, #260), pas encore publiées.
2. Trois bloquants tiennent : horloge en avance (SY3), « Choose a Folder… » (UI2), tags non protégés (SE3).
3. Le chemin A garde la fusion telle quelle ; aucune dépendance prévue, certificats Android à vérifier.
4. Il attend l'essai pCloud, six refactorisations (quatre S, deux M) et une copie privée jamais écrasée.
5. Aucune faille exploitable à distance : les défauts sont autour de la fusion, pas dedans.

## 3. Où en est le but visé

### 3.1 Ce que demande le chemin A

Le modèle est celui de Keepass2Android (axe 0, 5.1) : une copie locale
privée fait foi, l'appli envoie le fichier entier, détecte un changement par
l'empreinte `hash` de pCloud sans télécharger, travaille hors ligne sur sa
copie, et recrée le fichier distant manquant depuis elle.

| Besoin | État sur `main` | Constats | Chantier |
|---|---|---|---|
| Une copie locale qui fait foi, écrite avant l'envoi | La copie privée est écrite après `data.json` et seulement s'il réussit (`core/app.py:641-662`), une seule génération, ignorée au-delà de 30 jours (`core/app.py:505-507`), jamais lue seule | PE 5.2, C7, AR3, SY10 | CH4, CH18, CH20 |
| L'échange réseau hors de la boucle de l'interface | Toutes les entrées-sorties sont synchrones dans les gestionnaires GLib ; aucun fil d'exécution dans `src/` | AR1, UI 5.3 | CH18 |
| Deux empreintes, locale et distante | Une seule, `_fingerprint` (SHA-256) | AR3 | CH18 |
| Décoder et encoder des octets sans dossier | `parse_main` écrit une sauvegarde à côté d'un dossier ; `save` rend un SHA-256, pas les octets | AR2 | CH14 |
| Les issues d'erreur décrites une fois pour les deux faces | Aiguillage écrit deux fois (bureau, compagnon), déjà divergent (#248) | AR6, UI15 | CH17 |
| Une fusion sûre à cinq appareils | Commutative, idempotente, convergente (axe 1) ; mais horloge en avance (SY3), geste daté en retard (SY1), version périmée (SY5), ordre à trois (SY7) | SY1, SY3, SY5, SY7 | CH1, CH8, CH9 |
| Ne rien écraser entre lecture et envoi | Aucune relecture juste avant le remplacement ; envoi conditionnel de pCloud inconnu | SY8 | CH10, CH19 |
| Le contenu téléchargé traité comme non fiable | `RecursionError` et demi-caractère UTF-16 passent la lecture stricte | SE1, PE7, PE8 | CH6 |
| Un jeton protégé (décision 5) | Rien encore ; un dossier d'état qui existait en `0o755` le reste | SE 5.2, SE9, PE12 | CH4, CH20 |
| Des archives sur pCloud (décision 4) | Une archive n'est fusionnée que par l'appareil qui l'écrit ; une tâche rayée peut se perdre (#242) | SY 5.3 | CH12, CH22 |
| Le réseau dans le Flatpak (PC) | `finish-args` sans `--share=network` (`build-aux/flatpak/io.github.vertours.Rature.yml:17-21`) | C9 | CH21 |
| Des documents qui permettent le réseau | §2.9 (`SPECIFICATION.md:641-643`), ADR 0010 (`docs/adr/0010-merge-across-devices.md:506`) l'interdisent ; `CADRAGE-ANDROID.md` D2 écarte l'API et D3 impose « Accès à tous les fichiers » | C12, axe 0 5.3 | CH23 |

### 3.2 Ce qui le bloque

1. **L'essai pCloud n'est pas fait** (décision 6). Aucun axe n'a pu lire la
   documentation de l'API. Inconnus : accès limité au dossier
   `Applications/Rature`, jeton sans secret d'application, durée du jeton,
   `hash` à chaque envoi, envoi conditionnel, jeton hors de l'URL.
2. **HTTPS depuis le Python embarqué de Flet** : invérifiable sans
   téléphone, premier pas du développement (axe 0, 5.5). S'il manque les
   certificats racines, en embarquer serait une dépendance à valider
   (règle 6, SE 5.2 point 2).
3. **Les refactorisations préalables** (décision 2) : CH13 à CH18. La
   branche Android entre maintenant en conflit sur `core/app.py` aussi
   (`git merge-tree origin/main origin/feat/android-companion` : 9 fichiers,
   dont `app.py` et `storage.py`, contre 8 au commit `151a86f`) : chaque
   correctif de `open`, `start_empty` ou `_load` renchérit CH13.
4. **Les bloquants CH1 et CH2**, et les « à corriger » qui perdent des
   données (CH4 à CH7) : le chemin A garde la même fusion et la même copie.
5. **Les décisions restantes** de `CADRAGE-MODELE-KEEPASS.md` : nouvelle
   rédaction de §2.9, sort de D2, D3 et de la PR #247.

**Ce qui ne le bloque pas** : `session.py` et `merge.py`, purs et
identiques sur la branche Android ; l'écriture atomique, la lecture stricte
et les migrations (axe 2, 5.2 ; axe 6, 5.3). Aucune dépendance d'exécution
nouvelle : `urllib`, `json` et `ssl` suffisent (axe 6, 5.5), à confirmer
sur Android.

## 4. Revérification des bloquants sur `42778aa`

| Constat | Axe | Test jetable (annexe A) | Résultat | Statut |
|---|---|---|---|---|
| C6, SY2 : « Start Empty » écrase la copie privée | 0, 1 | `test_c6_sy2_start_empty_keeps_the_unsent_task`, `test_c6_axis0_unsent_task_survives_then_merges_with_the_cloud` | Passent : la tâche non envoyée revient dans le jour écrit, dans la copie privée, et survit à l'arrivée de la version du cloud | **Corrigé par #259** |
| Variante « fichier illisible » (axe 2, section 9) | 2 | `test_pe2_variant_unreadable_file_then_start_empty_keeps_the_copy` | Passe : fichier mis de côté, tâche gardée | **Corrigé par #259** |
| Résidu de C6 : copie de plus de 30 jours | synthèse | `test_c6_residue_a_copy_older_than_30_days_is_overwritten` | Échoue : la copie est ignorée (`core/app.py:505-507`), puis écrasée par la journée vide (`core/app.py:662`) | **Neuf**, à corriger (CH4) |
| C5, SY4 : aucune patience au démarrage ni avant un geste (classés « important » et « à corriger », revérifiés car ils mènent à C6) | 0, 1 | `test_c5_sy4_startup_waits_30_seconds_for_a_missing_file`, `test_c5_sy4_startup_reports_the_missing_file_after_30_seconds`, `test_c5_sy4_a_gesture_waits_instead_of_the_blocking_message` | Passent : `Opening` attend 30 s puis lève `DataFileMissingError` ; un geste lève `DataFileNotReadyError` sans écrire | **Corrigé par #260** |
| AR4 : où vit la patience | 6 | lecture | La décision est dans `core` (`_Patience`, `core/app.py:278-296` ; `Opening`, `core/app.py:1257-1288`), le nouvel essai dans la face : la voie que l'axe 6 recommandait | **Corrigé par #260** |
| SY3 : une date venue du futur | 1 | `test_sy3_a_file_dated_40_days_ahead_drags_this_device` | Échoue : le PC passe au 16 janvier 2027 | **Tient** (CH1) |
| UI2, partie `core` | 3 | `test_ui2_core_choosing_an_empty_folder_while_running_keeps_the_device_data` | Échoue : ni le nouveau `data.json` ni la copie privée ne gardent la tâche ni la réserve | **Tient** (CH2) |
| UI2, partie `ui/` | 3 | lecture | Inchangée : `has_local_data=False` (`ui/application.py:257`), fenêtres fermées et `App` abandonné, puis `_start_empty` (`ui/application.py:261-283`) | **Tient** (CH2) |
| UI2, voie de la décision 3 | synthèse | `test_ui2_the_join_path_as_is_cannot_run_with_the_old_folder_gone` | Passe : `App.join` relit l'ancien dossier (`core/app.py:862`) et lève `DataFolderUnreachableError` ; `_copy_into` copie les archives depuis l'ancien dossier (`core/app.py:928`) | La décision tient, elle demande une variante de `join` (T4) |
| SE3 : tags non protégés | 7 | sans test : `gh api repos/VertOurs/Rature/rulesets` ; deux commandes fabriquées données au garde, jamais lancées | Une seule règle, « Protect main », cible `branch` ; `git push origin HEAD:refs/tags/v9.9.9` et `gh api …/git/refs --field ref=refs/tags/…` sortent du garde avec le statut 0 | **Tient** (CH3), conditionnel (HS3) |

En passant, le garde a refusé à cette session `git tag -l` (lecture seule) :
le faux positif SE13 est confirmé en vrai.

## 5. Lien avec les symptômes

« Montage », « Appareils » et « Version » sont du contexte : HS1, HS2.

| Symptôme | Ce qui l'explique | Statut |
|---|---|---|
| Entre PC ça marchait ; depuis le téléphone, une fois sur deux | C10 : FolderSync, lancé à la main, ne fait rien (ou écrase) quand les deux côtés ont changé. SY, tableau 5.2 ligne 9 : avec une synchro qui écrase, chaque conflit coûte une passe de plus. C2 : chaque écriture d'un PC est un fichier neuf côté serveur, donc plus de conflits. SY1 si une horloge est décalée | Expliqué en partie ; réglages FolderSync inconnus (9.4) ; CH20 retire FolderSync |
| Les ajouts passent partout, une suppression ne disparaît que là où elle a été faite | Même mécanisme (T1) : après une passe, l'ajout du PC est sur le téléphone, la suppression du téléphone pas encore sur le PC ; avec la règle « ne rien faire », jamais (axe 0, `test_skip_on_conflict_never_converges`). SY1 : une horloge en retard fait revenir la suppression. SY5 : une version de plus de 30 jours | Expliqué en partie : CH8, CH9, CH20 |
| Dell : fichier absent annoncé, partir de zéro proposé | Mécanisme : C5/SY4, aucune patience. Cause de l'absence non établie : `data.json` jamais arrivé ou supprimé côté cloud (C2, C4/SY9, suppression propagée par FolderSync), pCloud pas prêt (C9, UI3) | Message : **corrigé par #260**. Absence : inexpliquée (9.2) |
| Refusé plusieurs fois, puis accepté, sans effet | PE2/UI5 : écriture refusée, journée vide affichée avec la bannière, même message au lancement suivant (prouvé par l'axe 2 et l'axe 3). Autre lecture, C2 : écrit en local, jamais arrivé dans le cloud | Expliqué si l'écriture a échoué ; le Dell tranche (copie privée, journal système, 9.2) ; CH26 rendra la cause lisible |
| Les dernières tâches du Dell sont perdues | C6/SY2. Si l'écriture de « Start Empty » a échoué, elles sont encore dans `private-copy.json` du Dell (PE2). Autre cause possible : des tâches ajoutées sous la bannière d'échec, puis la fenêtre fermée (PE1) | **Corrigé par #259** ; PE1 : CH5 |
| Depuis, Rature ne marche plus que sur le téléphone | Cohérent avec un `data.json` absent du cloud : les PC lisent pCloud en direct, le téléphone sa copie locale | Inexpliqué : aucun message ni journal relevé (9.2) |
| FolderSync oblige à synchroniser à la main, 5 minutes ne conviennent pas | C10 : c'est le montage lui-même (D2) | Expliqué ; CH20 |

## 6. Tableau des chantiers

Gravité : **bloquant** (perte de données, faille), **à corriger**,
**détail**. Effort : S (une session courte), M (deux ou trois), L (à
découper). Phase : A données, B refactorisations préalables, C chemin A,
D le reste.

**Déjà corrigé, sans chantier** : C5, SY4, AR4 (#260) ; C6, SY2 et la
variante « fichier illisible » de l'axe 2 (#259) ; C1 (`2.4.1`).

| ID | Phase | Cause racine | Constats d'origine | Gravité | Effort | Dépendances |
|---|---|---|---|---|---|---|
| CH1 | A | Une date du futur est suivie sans garde : la fusion avance la version ancienne à la date de l'autre (`core/merge.py:125-128`), purge les traces depuis elle (`core/merge.py:223-224`), et seul un avertissement le note (`core/app.py:759-761`) | SY3 ; axe 5 détail 9 et Q1 ; axe 4 Q4 ; axe 3 5.3 « horloge douteuse » ; axe 1 section 6 (rien ne signale une horloge en retard) | Bloquant | M | Aucune ; avant CH20 |
| CH2 | A | « Choose a Folder… » pendant l'exécution passe par le parcours « sans donnée locale » (`ui/application.py:257`), et `App.join` exige de relire l'ancien dossier (`core/app.py:862`) | UI2 ; lié : UI15 (`has_local_data` forcé dans `ui/`) ; T4 (§3.17 contre §3.6) | Bloquant | M | Aucune (décision 3) |
| CH3 | A | Rien côté serveur ne protège les tags `v*`, `release.yml` signe tout tag existant (`.github/workflows/release.yml:8`, `:28-45`), et le garde ne refuse que `git tag` (`.claude/hooks/autonomous_guard.py:60`) | SE3 ; TE6 | Bloquant si une session peut pousser un tag | S | Réglages GitHub par VertOurs ; `.github/` et `.claude/` protégés |
| CH4 | A (joué en B2) | Une copie privée non fusionnée est écrasée sans être mise de côté ; une seule génération ; temporaire jamais nettoyé ; dossier d'état non resserré | PE11 ; résidu de C6 (section 4) ; lié : SY10 (générations) ; PE12 ; SE9 ; PE 5.2 | À corriger | S à M | Après CH13 si possible (mêmes fonctions de `storage.py`) ; avant le jeton (CH20) |
| CH5 | A | Pas de sortie unique : Ctrl+Q (`ui/application.py:472-473`) contourne `close-request`, qui ne tente aucune écriture (`ui/window.py:705-715`) | PE1 ; AC10 ; axe 8 section 9 point 3 (renommage perdu, à vérifier) ; UI9 | À corriger | S à M | Aucune |
| CH6 | A | La lecture stricte laisse passer deux entrées hors norme : imbrication profonde (`RecursionError`) et demi-caractère UTF-16 (`core/storage.py:186`) | SE1 ; PE7 ; PE8 | À corriger | S | Avant CH20 (contenu téléchargé) |
| CH7 | A | Le passage du jour fait pour une fusion dédoublonne contre la réserve d'une seule version | SY6 ; lié : 3 des 33 écarts d'appartenance de SY7 | À corriger | M | Aucune |
| CH11 | A | Temporaire nommé par le seul numéro de processus (`core/storage.py:187`), et ménage au démarrage de tout temporaire (`core/storage.py:423`, appelé en `core/app.py:382`), celui d'un autre PC compris | C4 ; SY9 | À corriger | S | Utile tant que les PC restent sur `~/pCloudDrive` |
| CH12 | A | Une archive n'est fusionnée que par l'appareil qui l'écrit ; une archive livrée ensuite remplace l'autre | #242 ; SY tableau 5.2 ligne 15 ; SY 5.3 | À corriger | M | Avant CH22 |
| CH26 | A | Le journal ne dit ni les causes, ni les décisions qui remplacent des données, ni la version, ni les lectures et écritures réussies | SY10 ; PE3 ; PE4 ; lié : UI5 (errno) ; SE7 (jamais une valeur) ; PE 5.2 (fichier journal sur Android) | À corriger | S | Aucune |
| CH13 | B | D1 : le cœur Android vit sur une branche longue | C11 ; AR7 | Détail (planification) | S à M | Se rebase sur #259 et #260 (conflit `app.py`) |
| CH14 | B | D2 : pas de format pur public | AR2 ; AR10 (`storage.load`) | Détail | S | CH13 |
| CH15 | B | D3 : le parcours « rejoindre un dossier » est mêlé au cycle | axe 6 5.4 ; AR Q4 | Détail | S | CH13 ; après CH2 |
| CH16 | B | D5 : 14 gestes datés par 3 mécanismes | AR13 ; AR12 | Détail | S | Aucune |
| CH8 | B | Un geste est daté par l'horloge brute (`core/session.py:272`, `:280`, `:285`, `:295`, `:314`…), même quand l'élément porte une date plus récente | SY1 ; lié : AR13 | À corriger | S | CH16 |
| CH17 | B | D6 : l'aiguillage des erreurs vers l'écran est écrit deux fois ; le garde de `core` ignore `flet` | AR6 ; UI15 ; AR11 ; AR9 ; #248 | À corriger | M | CH13 |
| CH18 | B | D4 : l'état de `App` ne décrit qu'une copie, appelée sur la boucle de l'interface | AR1 ; AR3 ; lié : SY8 (lieu de la revérification) | À corriger | M | CH14, CH17, CH19 |
| CH19 | C | Essai manuel de l'API pCloud | Décision 6 ; axe 0 5.5 ; axe 6 section 10 ; SE 5.2 point 5 | Préalable | S (VertOurs : environ 1 h, puis 7 jours pour la durée du jeton) | Aucune |
| CH23 | C | Les documents décrivent un autre montage et interdisent le réseau | C12 (relevé de « à noter » : les règles levées le rendent nécessaire) ; ADR 0011 (branche Android, code D2 et D3) ; §2.9 ; ADR 0009 (`:350`) ; ADR 0010 (`:506`) ; `docs/SYNCING.md:16` ; `CADRAGE-ANDROID.md` D2, D3 | À corriger | S | Fiche `CADRAGE-MODELE-KEEPASS.md` validée |
| CH10 | C | Rien ne revérifie entre la lecture et le remplacement | SY8 ; axe 0 5.3 (« garanties perdues ») | À corriger | S local, M distant | CH18, CH19 |
| CH9 | C | Une version de plus de 30 jours se fusionne élément par élément | SY5 ; PE Q5 (base locale sans limite d'âge) | À corriger | M | CH18 |
| CH20 | C | Chemin A, téléphone : `data.json` par l'API | C2, C7, C10 ; PE 5.2 ; UI 5.3 ; SE 5.2 ; axe 6 5.1 ; décisions 1 et 5 | But | L, découpé en blocs (fiche) | CH1, CH2, CH4, CH6, CH13 à CH19, CH23 |
| CH21 | C | Chemin A, PC | Motivé par C1 à C4, C8, C9 (le disque pCloud) ; lié : AR1 | But | L | CH20 |
| CH22 | C | Archives sur pCloud (décision 4) | Q5 de l'axe 0 ; AR Q3 | But | M | CH12, CH20 |
| CH24 | C | Des messages de panne qui ne disent pas ce qu'ils font, ou mènent au mauvais choix | UI4 (et l'ancien UI8) ; UI3 ; C9 ; PE6 ; UI5 (bannière) et PE2 (sortie confirmée dont l'écriture échoue, fichier mis de côté avant) ; UI12 ; UI16 | À corriger | S pour UI4 ; le reste refondu par CH20 | UI4 tout de suite ; le reste avec CH20 (recommandation de l'axe 3) |
| CH25 | D | Chaque changement venu d'ailleurs reconstruit toutes les lignes | UI1 ; UI7 ; UI14 ; UI10 ; UI11 | À corriger | M | Avant CH20 de préférence (échanges plus fréquents) |
| CH27 | D | Des règles métier restées dans `ui/` ou absentes | ME1 ; ME2 ; UI6 ; ME6 (question) | À corriger | S chacun | CH17 pour UI6 |
| CH28 | D | Des règles non verrouillées par les tests, et des données réelles non isolées | TE1 (en premier) ; TE2 ; TE3 ; TE4 ; ME9 ; SY7 (tests à trois appareils) ; axe 5 détails 1 à 3 | À corriger | S chacun | TE1 avant toute autre correction |
| CH29 | D | Jobs exigés fragiles face à Flathub ; release sans test | TE8 ; axe 5 détail 7 ; lié : TE6 (partie `release.yml`) | À corriger | S | `.github/` protégé : session de jour |
| CH30 | D | Le garde ne voit pas les écritures par Bash, et refuse des lectures | SE5 ; SE13 | À corriger | S | `.claude/` protégé : session de jour |
| CH31 | D | Le script Filen reprend un exécutable trouvé sous `~` | SE2 ; SE10 ; SE4 (#245) | À corriger | S | À reconsidérer si Filen sort du montage |
| CH32 | D | Clavier : Tab change de vue, réordonner sans chemin clavier | AC1 ; AC5 ; axe 8 D2, D3, D4 | À corriger | S (AC1), M (AC5) | `tab-behavior` à vérifier dans le runtime 51 |
| CH33 | D | Lecteur d'écran : état rayé, lignes, champs et formulaire sans nom | AC2 ; AC3 ; AC4 ; AC9 | À corriger | S chacun | Q5 de l'axe 8 (Orca, cible déclarée ?) |
| CH34 | D | Tableau des Statistiques aligné par `width-chars` | AC6 ; AC7 ; axe 8 D7 | À corriger | S à M | Aucune |
| CH35 | D | Langue des dates déduite de la langue demandée, pas de celle trouvée | AC8 | À corriger | S | Q2 de l'axe 8 |
| CH36 | D | Petits défauts et code mort, pour la ROADMAP (règle 9) | ME3, ME4, ME5, ME7, ME8 ; AR8 ; PE5, PE9, PE10, PE13 ; SE6, SE8, SE11, SE12 ; UI13, UI17 ; C3, C8 ; axe 5 détails 4, 5, 6, 8 et 10 ; axe 8 D1, D5, D6, D8, D9, D10 | Détail | S | Aucune |

Chaque constat des neuf rapports a un chantier principal (C1, C5, C6,
SY2, SY4 et AR4 : la ligne « Déjà corrigé ») ; « lié » marque un second
chantier qui en reprend une partie. UI8 est fondu dans UI4 par l'axe 3.

## 7. Contradictions tranchées

| N° | Contradiction | Tranché | Preuve |
|---|---|---|---|
| T1 | « Les suppressions ne passent pas » : l'axe 0 le dit inexpliqué par l'accès au fichier ; l'axe 1 le reproduit sans bogue de fusion | Les deux ont raison : la suppression finit par passer (axe 0, `test_deletion_survives_newest_wins`), mais l'état intermédiaire dure une passe entière (axe 1, tableau 5.2 ligne 9), et pour toujours avec la règle « ne rien faire ». Avec FolderSync manuel, VertOurs voit cet état | Tests des deux annexes |
| T2 | SY10 : le journal « n'existe que lancé depuis un terminal » ; PE4 : GNOME Shell le branche au journal système | PE4, pour GNOME : la source de `gnome-shell` est citée (`src/shell-app.c`, 1432-1446) et le `.desktop` n'est pas `DBusActivatable`. Non vérifié à travers `flatpak run`, ni sous KDE (NixOS) ni Budgie (aerynOS) | `journalctl` sur le Dell (9.2) |
| T3 | Seuil d'imbrication : PE7 « plus de mille niveaux », SE1 « 10 000 environ » | SE1. Rejoué ici : `json.loads` passe à 9 000 niveaux, lève `RecursionError` à 10 000 (Python 3.13.18). Même mécanisme, même chantier | Essai en session |
| T4 | UI2 : le code suit §3.17 (« Sans donnée locale lisible », `SPECIFICATION.md:2131-2145`) et contredit §3.6 (« jamais une journée vide », `SPECIFICATION.md:1478-1480`) | La décision 3 tranche pour la copie. §3.17 est à réécrire pour le cas « pendant l'exécution ». La voie « rejoindre » ne sert pas telle quelle : il faut une variante qui ne relit pas l'ancien dossier et dit que ses archives y restent | `test_ui2_the_join_path_as_is_cannot_run_with_the_old_folder_gone` |
| T5 | PE1 « à corriger » ; contre-vérification de l'axe 6 : « la spécification ne demande pas de confirmation à la fermeture » | À corriger. Les deux s'accordent sur la perte ; seule sa nature (structure ou comportement) les sépare. Le code fait déjà de « jeter la mémoire » un clic volontaire (`ui/application.py:309-310`) ; fermer avec `write_failed` la jette sans clic | Lecture |
| T6 | SE1, première version : « sans bannière » | Corrigé par sa contre-vérification : pour le demi-caractère, la bannière s'affiche (`_save` lève `write_failed` avant d'écrire, `core/app.py:646`) ; pour l'imbrication pendant l'exécution, « sans bannière » tient | Rapport de l'axe 7, section 10 |
| T7 | UI3 « détail, conforme à §3.6 » (axe 3) ; C9 « pousse à rechoisir un dossier » (axe 0) | Même cause, même chantier (CH24). Détail dans le code, dangereux parce qu'il mène à UI2 : CH2 d'abord | Fiches UI3 et C9 |
| T8 | C4 « prouvé par test » ; SY9 « à vérifier sur `~/pCloudDrive` » | Mécanisme prouvé sur un système de fichiers commun ; collision de numéros de processus sous Flatpak non vérifiée (commande en 9.2). À corriger, priorité basse | Tests des deux axes |
| T9 | AR2 et AR7 « à corriger » au premier jet, « détail » après contre-vérification | Détail. Fait neuf : `app.py` entre maintenant en conflit avec la branche Android, CH13 reste la première refactorisation | `git merge-tree` en session |

## 8. Ordre recommandé

Règles : une branche et une PR par bloc, depuis `origin/main` ; chaque
correction commence par un test qui reproduit le défaut (rouge), puis le
corrige (vert) ; contrôles de `CONTRIBUTING.md` verts à chaque commit.
Chaque bloc tient dans une session courte, sauf mention.

**Tests des rapports à inverser.** Plusieurs tests cités ci-dessous
constatent le défaut : ils passent aujourd'hui. Avant de s'en servir comme
test rouge, les réécrire pour qu'ils affirment le comportement juste, et
vérifier qu'ils échouent avant la correction : `test_m2` et `test_m5`
(axe 3), `test_startup_removes_the_temp_file_of_another_device` (axe 0),
`test_the_failure_log_carries_no_reason`,
`test_start_empty_on_a_missing_file_leaves_no_line_of_its_own` et
`test_an_unreadable_copy_is_ignored_then_overwritten` (axe 2).
`test_trace` (axe 1) n'a pas d'assertion : en ajouter une. Les tests de
l'annexe A affirment déjà le comportement juste.

**Bloc 0, VertOurs, sans code**, dans cet ordre :

1. Règle de tags `v*` et relecteur sur `release` (CH3, partie réglages),
   **avant toute session autonome** : tant qu'elle manque, une session qui
   pousse un tag publie une release signée (HS3).
2. Relevés du Dell (9.2) **avant tout lancement et avant d'installer
   `2.4.2`** : copie de `private-copy.json`, `journalctl`, message affiché,
   version.
3. Publier `2.4.2` (#259 et #260 : deux `fix`, donc un correctif, règle 10).
   Les PC tournent sans eux (HS1).
4. Essai pCloud (CH19) : environ une heure de travail, puis sept jours
   d'attente pour la durée du jeton. Il peut tourner pendant la phase A ;
   CH18 et la phase C l'attendent.

**Phase A : ce qui peut perdre des données**

| Bloc | Chantier | Test qui ouvre le bloc |
|---|---|---|
| A1 | CH28, TE1 seul : isoler `XDG_DATA_HOME` et `HOME` dans `tests/conftest.py` | `test_env_a_test_without_data_dir_reaches_the_real_data_folder` (axe 5, annexe A) |
| A2 | CH1 (SY3), première session : refuser la fusion d'un fichier daté de plus d'un jour dans le futur, en `core` | `test_sy3_a_file_dated_40_days_ahead_drags_this_device` (annexe A) |
| A3 | CH1, seconde session : message qui nomme la date, textes, §2.9, ADR 0010 | Test d'interface du message |
| A4 | CH2 (UI2), `core` : variante de `join` qui écrit la mémoire dans le dossier choisi sans relire l'ancien | `test_ui2_core_…` (annexe A) |
| A5 | CH2, `ui/` et §3.17 : « Copy your data to this folder? » depuis le message, textes | `test_m5` de l'axe 3, à garder dans `tests/ui` |
| A6 | CH5 (PE1, AC10) : une sortie unique, dernière écriture si `write_failed`, question si elle échoue | Neuf, d'après le scénario de PE1 : geste en échec, disque réparé, fermeture par la fenêtre puis par Ctrl+Q, la tâche doit être sur le disque ; et `quit_probe` (axe 8). Pas `test_a_failed_gesture_is_not_retried_by_the_timer`, qui vérifie la décision E5, gardée |
| A7 | CH6 (SE1, PE7, PE8) | Les cinq tests de SE1 de `test_se_input.py` (axe 7, annexe A), sans celui de SE6 |
| A8 | CH7 (SY6), une à deux sessions | `test_f5_rollover_duplicate_against_an_item_renamed_elsewhere` (axe 1) |
| A9 | CH11 (C4, SY9) | `test_startup_removes_the_temp_file_of_another_device` (axe 0) |
| A10 | CH26 (journal) | `test_the_failure_log_carries_no_reason`, `test_start_empty_on_a_missing_file_leaves_no_line_of_its_own` (axe 2) ; garde SE7 |
| A11 | CH24, UI4 seul : revenir au message de la situation trouvée au lieu de mettre de côté sans le dire | `test_m2_missing_then_half_delivered_…` (axe 3) |
| A12 | CH12 (#242), une à deux sessions | Ligne 15 du tableau 5.2 de l'axe 1 |

CH4 (copie privée) se joue en B2, juste après CH13, pour ne pas toucher
deux fois `storage.keep_private_copy`.

**Pourquoi CH13 après la phase A, alors que chaque correctif l'alourdit.**
L'ordre demandé met les données d'abord, et les deux bloquants perdent des
données aujourd'hui. Le coût reste borné : le conflit avec la branche
Android porte sur `open`, `start_empty`, `_load` et les fonctions de la
copie privée ; CH1 touche `merge.py` et `_merge`, CH2 `join`, CH6 la
lecture, et seul CH4, déplacé en B2, toucherait la copie privée. CH13 se
rebase une fois, à la fin de la phase A. Écarté : CH13 juste après A1, qui
retarde d'une session les bloquants.

**Phase B : refactorisations préalables** (ordre de l'axe 6, décision 2)

| Bloc | Chantier |
|---|---|
| B1 | CH13 (D1), rebasé sur `main` ; `_create_new` de `main` gardé |
| B2 | CH4 (copie privée), test : `test_c6_residue_…` (annexe A) et `test_an_unreadable_copy_is_ignored_then_overwritten` (axe 2) |
| B3 | CH14 (D2) |
| B4 | CH15 (D3) |
| B5 | CH16 (D5) |
| B6 | CH8 (SY1), test : `test_trace` (axe 1), assertion ajoutée |
| B7 | CH17 (D6), deux sessions |
| B8 | CH18 (D4), deux sessions, seulement après l'essai pCloud concluant |

**Phase C : chemin A**, détaillé dans `CADRAGE-MODELE-KEEPASS.md` :
documents (CH23), HTTPS sur Flet, `core/remote.py`, base locale qui fait
foi avec CH9, copie distante dans `App` avec CH10, compagnon connecté, puis
le PC (CH21), puis les archives (CH22). Entre les deux, montage
intermédiaire : le téléphone par l'API dans `Applications/Rature`, les PC
sur `~/pCloudDrive/Applications/Rature` (à confirmer par l'essai : le
fichier y est-il visible ?).

**Phase D** : sans ordre imposé ; CH25 avant CH20 de préférence ; CH29 et
CH30 en session de jour, avec accord explicite (fichiers protégés).

## 9. Ce qui reste à vérifier, rangé par ce qui le tranchera

### 9.1 L'essai pCloud (CH19)

Trois questions ne sont pas dans les étapes 0 à 4 du protocole de
l'axe 0 : le `hash` rendu par `uploadfile`, l'envoi conditionnel, le
jeton hors de l'URL. L'essai les ajoute, à chercher dans la
documentation de l'API ou à essayer. Le protocole met le jeton dans
l'URL : sans conséquence pour un essai à la main dans un terminal, à ne
pas reprendre dans le code.

- L'accès se limite-t-il au dossier `Applications/<appli>`, et le
  jeton s'obtient-il sans secret d'application (« Allow implicit grant ») ?
  (axe 0, 5.5 étape 1 ; décision 5)
- Hôte du compte (`api` ou `eapi`) (H4 de l'axe 0)
- `listfolder` montre-t-il la racine du dossier de l'appli ? Le fichier
  apparaît-il dans `~/pCloudDrive/Applications/<appli>/` ?
- `hash` change-t-il à chaque envoi, en combien de secondes est-il vu
  ailleurs, téléphone compris ? `uploadfile` rend-il le `hash` du fichier
  envoyé ? (axe 6, jeton distant de CH18)
- Existe-t-il un envoi conditionnel (révision ou empreinte attendue) ?
  (SY8, CH10)
- Le jeton passe-t-il en en-tête ou dans le corps, pas seulement dans
  l'URL ? (SE 5.2 point 5)
- Les révisions gardent-elles l'ancien contenu ? Erreur rendue en mode
  avion ? Durée du jeton : 24 h, 7 jours ?
- Étape 0 du protocole : `data.json` est-il dans le dossier de Rature sur
  my.pcloud.com, ou dans la corbeille, et depuis quand ? (Q2 de l'axe 0 :
  le fait qui manque le plus aux symptômes)
- Le fichier KeePass est-il dans `Applications/Keepass2Android` ? (Q3)

### 9.2 Un essai sur un vrai PC (le Dell d'abord)

- Avant tout lancement : copier
  `~/.var/app/io.github.vertours.Rature/.local/state/rature/private-copy.json`
  ailleurs, puis lire ses textes (commande de l'axe 2, question 1)
- `journalctl --user -t io.github.vertours.Rature.desktop --since 2026-12-01`
  (non vérifié ; à défaut `journalctl --since 2026-12-01 | grep "rature\."`)
  (PE4, T2)
- Message affiché aujourd'hui sur le Dell et le PC fixe, et `rature.log`
  d'un lancement en terminal (Q2 de l'axe 1)
- Version sur chaque PC (`flatpak info io.github.vertours.Rature`) (H3)
- Numéro de processus dans le bac à sable sur deux PC :
  `flatpak run --command=sh io.github.vertours.Rature -c 'echo $$'`
  (non vérifiée) (C4, SY9, T8)
- Droits : `stat -c '%a %n' ~/.var/app/io.github.vertours.Rature ~/.var/app/io.github.vertours.Rature/.local/state/rature`
  (attendu `700`) (PE12, SE9)
- `~/pCloudDrive` : fichier absent ou vide un instant au remplacement,
  délai avant qu'un autre PC voie une écriture, lecture hors ligne,
  fenêtre figée sur un dossier lent (axe 1 section 11 ; AR1 ; UI 5.4)
- Écart d'horloge entre les cinq appareils, à la seconde (SY1, CH1)
- Le reste est dans la checklist unique (section 12)

### 9.3 Un essai sur le vrai téléphone

- Une requête HTTPS part-elle du Python embarqué de Flet (certificats,
  proxy) ? Premier pas du développement (axe 0 5.5 ; axe 6 section 10)
- Dans Flet 1.1.4, sur quel fil tournent les gestionnaires non `async` ?
  (AR1)
- Réglages de la paire FolderSync (sens, règle de conflit, suppressions,
  exclusion `.*.tmp`) : utile seulement pour expliquer le passé, le chemin A
  retire l'outil (Q1 de l'axe 0, Q1 de l'axe 1)

### 9.4 Une information de VertOurs

Tranché par les décisions du 11 décembre : chemin A (Q9 de l'axe 1) ;
UI2 (Q2 de l'axe 3) ; archives (Q5 de l'axe 0, Q3 de l'axe 6) ; jeton
(Q5 de l'axe 6) ; ordre « correctifs puis D1 » (Q1 de l'axe 6, fait) ;
patience dans `core` (Q2 de l'axe 6, fait par #260) ; restaurer la copie à
« Start Empty » (Q7 de l'axe 1, fait par #259).

Restent, avec l'hypothèse retenue ici (HS5) :

| Question | Axe | Hypothèse retenue |
|---|---|---|
| Fichier daté du futur : refuser et demander, ou suivre ? | 1 Q5, 3 Q7, 4 Q4, 5 Q1 | Refuser au-delà d'un jour et nommer la date (CH1) |
| Un geste fait après avoir vu l'autre version gagne-t-il toujours ? | 1 Q4 | Oui (CH8) |
| Version de plus de 30 jours : perd-elle d'office ? | 1 Q6 | Oui, la plus récente fait foi, avec une ligne au journal (CH9) |
| Écarts à trois appareils acceptables s'ils convergent sans perte ? | 1 Q8 | Oui, listés dans l'ADR, sauf SY6 (CH7) |
| Base locale sans limite d'âge dans le chemin A ? | 2 Q5 | Oui (CH4, CH20) |
| Fermeture avec `write_failed` : dernière écriture, puis question ? | 2 Q3 | Oui ; la décision E5 de l'ADR 0010 reste (CH5) |
| Journal dans un fichier, au moins sur Android ? | 2 Q6 | Oui, dans le dossier d'état (CH26) |
| Messages de panne : refondre maintenant ou avec le chemin A ? | 3 Q1 | UI2 et UI4 maintenant, le reste avec CH20 |
| Version plus récente dans pCloud : bloquer, ou travailler en local ? | 3 Q3 | Travailler en local, envois suspendus (CH20) |
| `core` rend une situation énumérée ? Chaînes traduites dans `core/outcomes.py` ? | 3 Q6, 6 Q6 | Oui, comme `core/dates.py` (CH17) |
| Dossier choisi qui disparaît : même patience que le fichier ? | 3 Q9 | Oui (CH24) |
| Clic perdu pendant une relecture déjà vécu ? Taille réelle de la réserve ? | 3 Q4, Q5 | À dire ; ne change que la priorité de CH25 |
| `Ctrl+Z` dans le champ d'ajout : voulu ? | 3 Q8 | Non (CH36) |
| Geste juste après 04:00 : jour affiché ou nouveau jour ? | 4 Q1 | Nouveau jour (CH27) |
| Tâche vide refusée par `core` ? Espaces gardés ? | 4 Q2 | Refusée ; texte gardé tel quel (CH27) |
| « oe » trouve « œ » ? | 4 Q3 | Oui (CH36) |
| « La tâche la plus ancienne garde son numéro » : promesse ? | 5 Q3 | Oui (CH28, TE4) |
| `release` : relecteurs, restrictions ? Échecs Flathub relancés à la main ? | 5 Q2, Q4 ; 7 Q2 | Inconnu : CH3 et CH29 posent les deux réglages |
| Rejoindre un dossier reste-t-il après le chemin A ? | 6 Q4 | Oui sur PC (HS4) ; pas sur Android |
| Le compagnon suit la règle « `rature.core.app` seulement » ? | 6 Q7 | Oui (CH17) |
| Dossier partagé avec d'autres personnes ? Filen et pCloud gardent-ils le bit exécutable ? | 7 Q1, Q3 | Non partagé ; bit à vérifier (CH31) |
| CodeQL laissé de côté exprès ? Le bundle embarque-t-il la clé du dépôt ? | 7 Q4, Q5 | À dire (CH36) |
| Raccourci pour rayer ? Focus initial dans le champ ? Réordonner au clavier ? Orca, cible déclarée ? | 8 Q1, Q3, Q4, Q5 | Champ d'ajout au lancement ; réordonner au clavier ; Orca visé (CH32, CH33) |
| Langue sans catalogue : dates en anglais ? | 8 Q2 | Oui, comme l'interface (CH35) |
| Horloge réglée à la main, double démarrage avec Windows ? | 1 Q3 | Inconnu : relevé d'horloges (9.2) |

### 9.5 Un outil absent du conteneur

- Sites non ouverts : `docs.pcloud.com`, `foldersync.io`, `www.pcloud.com`,
  `support.google.com` (axe 0) ; `developer.gnome.org` (HIG, axe 8) ;
  `docs.flathub.org/docs/for-app-authors/runtimes` (axe 7 point 7 : la
  règle 8 de `CLAUDE.md` demande cette page avant tout manifeste)
- API GitHub des environnements, refusée par le proxy (relecteurs de
  `release`)
- SDK GNOME 51 et Flatpak : `build-aux/ui-tests.sh`, dépréciations avec
  ses GIR, `GtkListBox:tab-behavior` (AC1)
- Orca, un vrai bureau Wayland, les polices du runtime (AC6)
- Flet, un téléphone ou un émulateur Android, le client pCloud

## 10. Issues GitHub des chantiers bloquants (texte, non créées)

### CH1

**Title**: A data file dated in the future drags every device to that date

**Context.** When two versions of `data.json` have different dates, the
merge rolls the older one over to the other's date first
(`core/merge.py:125-128`). A device whose clock is a day or more ahead
therefore closes the current day on every other device, purges the removal
traces from that future date (`core/merge.py:223-224`), makes the private
copies of the other devices look too old (`core/app.py:505-507`) and stops
any rollover until that date comes. The only reaction is a log line, "the
data file holds a time in the future" (`core/app.py:759-761`), and none at
all when the device ahead made no gesture. Fixing the clock afterwards
repairs nothing. Found by the code review of 11 December 2026 (SY3, axis 1).

**Steps to reproduce.**

1. Device A opens Rature on 7 December and adds a task.
2. Device B, whose clock reads 16 January 2027, opens the same file and
   adds a task.
3. A reads B's file: its day becomes 16 January 2027, with no question.

A throwaway test reproduces it on `main` (`42778aa`): see
`test_sy3_a_file_dated_40_days_ahead_drags_this_device` in
`docs/internal/REVUE-CODE-SYNTHESE.md`, appendix A.

**Done when.**

- [ ] A test reproduces the case above and fails before the fix
- [ ] A file whose day is more than one day after this device's date is
      not merged: it is treated as a failed read, with a message that names
      the date, and the user decides
- [ ] Same guard for an item `modified` far in the future
- [ ] ADR 0010 and the specification (§2.9) say what happens
- [ ] `ruff`, `mypy`, `pytest --cov` (100 %) and the `ui` job pass

### CH2

**Title**: Choose a Folder from the "cannot reach" message drops this device's data

**Context.** While Rature is running, the message "Rature cannot reach its
data folder." offers Choose a Folder. That path joins the new folder as if
the device had no local data (`has_local_data=False`,
`ui/application.py:257`): the window and its memory are dropped, an empty
folder leads to "Start from an empty day?" and the empty day is written
(`ui/application.py:261-283`). The private copy, which belongs to the old
folder, is ignored and then replaced by that empty day. If the old folder no
longer exists (a deletion propagated by the sync tool), today's tasks, the
reserve, tomorrow and the recurring tasks of this device are gone. The
dialog even says "wait until its first sync has finished before copying",
while nothing is copied. The main menu's Data Folder path already offers
"Copy your data to this folder?". Found by the code review of 11 December
2026 (UI2, axis 3). Decision of 11 December 2026: this path copies the
device's data into the chosen folder, as the join from the menu does.

**Steps to reproduce.**

1. Run Rature on a chosen folder with tasks, a reserve item and a task for
   tomorrow.
2. Delete or unmount that folder.
3. At the next gesture or tick: Choose a Folder…, pick an empty folder,
   confirm Start Empty.
4. The window shows an empty day; neither the new `data.json` nor
   `private-copy.json` holds the device's data.

A throwaway test reproduces the core part on `main` (`42778aa`):
`test_ui2_core_…` in `docs/internal/REVUE-CODE-SYNTHESE.md`, appendix A.
`App.join` cannot be reused as is: it reads the old folder again first
(`core/app.py:862`) and raises `DataFolderUnreachableError`.

**Done when.**

- [ ] A core test reproduces the loss and fails before the fix
- [ ] `core` can write memory into a chosen folder without reading the old
      one; the archives left in the old folder are said, not copied
- [ ] While running, Choose a Folder from the message offers "Copy your
      data to this folder?" (folder without data) or the existing "Use the
      data in this folder?" (folder with data), with honest texts
- [ ] §3.17 of the specification covers the running case; §3.6 and §3.17
      agree
- [ ] A UI test covers the path; strings translated in the six catalogues
- [ ] `ruff`, `mypy`, `pytest --cov` (100 %) and the `ui` job pass

### CH3

`SECURITY.md` demande de ne pas ouvrir d'issue publique pour une faille de
la chaîne de publication. Recommandation : appliquer d'abord les réglages
(dix minutes), puis, s'il faut une trace, ce texte en avis de sécurité
privé (onglet Security, « Report a vulnerability »). Le rapport de l'axe 7,
déjà sur `main`, décrit le défaut.

**Title**: Release tags are not protected: a pushed tag signs and publishes any commit

**Context.** `release.yml` runs on any pushed tag `v*`
(`.github/workflows/release.yml:8`), checks only that the tag exists and
has the right shape, then signs the Flatpak repository with the key of the
`release` environment and deploys it. GitHub has one ruleset, "Protect
main", on the branch only: tags have no rule, and the run approvals of
`v2.4.0` and `v2.4.1` show no reviewer on `release`. The autonomous-mode
guard refuses only the words `git tag`
(`.claude/hooks/autonomous_guard.py:60`): `git push origin
HEAD:refs/tags/vX.Y.Z` and `gh api …/git/refs` pass it. The workflow is
taken from the tagged commit, so that commit can also rewrite
`release.yml`. Found by the code review of 11 December 2026 (SE3 and TE6,
axes 7 and 5).

**Steps to reproduce** (do not run the push).

1. `gh api repos/VertOurs/Rature/rulesets`: one ruleset, target `branch`.
2. Feed the guard a fabricated `PreToolUse` event whose command is
   `git push origin HEAD:refs/tags/v9.9.9`: exit status 0.

**Done when.**

- [ ] A tag ruleset on `refs/tags/v*`: creation, update and deletion
      reserved to the maintainer
- [ ] A required reviewer on the `release` environment
- [ ] `check-tag` refuses a commit that is not on `main` or whose required
      checks are not green
- [ ] The guard also refuses `refs/tags/` and `git/refs`, and no longer
      refuses `git tag -l`

## 11. Paragraphe à ajouter à `STATE.md`

À insérer en tête de « Avancement », par VertOurs ou par la session qui
fusionne cette PR (rien n'est modifié ici). Modifier aussi la ligne
périmée de `STATE.md` (vers la ligne 22) qui dit la PR #260 « ouverte » :
elle est fusionnée (`9010397`).

```markdown
- **11 décembre 2026 : revue de code en neuf axes, synthèse et plan du
  modèle KeePass.** Rapports des axes 0 à 8 dans `docs/internal/`
  (`REVUE-AXE-0.md`, `REVUE-CODE-01-SYNCHRO.md` à
  `REVUE-CODE-08-ACCESSIBILITE.md`), synthèse dans
  `REVUE-CODE-SYNTHESE.md`, fiche `CADRAGE-MODELE-KEEPASS.md` (brouillon,
  à valider). Revérifié sur `42778aa` : C6/SY2 corrigés par #259, C5/SY4
  par #260 (fusionnée, `9010397`) ; tiennent trois bloquants, SY3 (horloge
  en avance), UI2 (« Choose a Folder… » pendant l'exécution) et SE3 (tags
  non protégés, conditionnel), et un résidu neuf (copie privée de plus de
  30 jours écrasée par « Start Empty »). 35 chantiers et une liste de
  détails pour la ROADMAP ; ordre : données, refactorisations de
  l'axe 6, chemin A. Décisions de VertOurs du
  11 décembre 2026 : chemin A (API pCloud, copie locale qui fait foi,
  téléphone d'abord), refactorisations avant, UI2 copie les données,
  archives sur pCloud en deuxième étape, jeton dans le dossier d'état,
  essai manuel de l'API avant tout code. §2.9 levé le même jour.
  Version : `2.4.2` (#259, #260) reste à publier ; cette revue ne change
  pas l'application, aucun incrément.
  **Reste à la charge de VertOurs** : publier `2.4.2` ; relevés du Dell
  (copie privée, `journalctl`) ; règle de tags et relecteur sur `release` ;
  essai de l'API pCloud ; valider la fiche ; checklist de la section 12 de
  la synthèse, dont les vérifications à l'écran de #259 et #260.
```

## 12. Checklist de test manuel

Sur des copies de test, jamais sur les vraies données sans sauvegarde
(`CLAUDE.md` §4 règle 7, §5.5). Dédoublonnée sur les neuf rapports et
`STATE.md`.

**Avant tout**

- [ ] Dell : copier `private-copy.json` (9.2) et le dossier de données
      ailleurs, avant tout lancement et avant d'installer `2.4.2`
- [ ] Noter la version sur chaque PC et l'heure de chaque appareil à la
      seconde

**PC (Dell d'abord, une fois sur le PC fixe NixOS)**

- [ ] #259 : fermer Rature avec des tâches, retirer `data.json`, relancer,
      attendre le message, « Start Empty » : les tâches reviennent. Lire
      la confirmation (deux paragraphes) en anglais et en français
- [ ] #260 : lancer sans `data.json` : rien pendant 30 secondes, puis le
      message ; remettre le fichier avant : la fenêtre s'ouvre. Dire si
      30 secondes sans rien à l'écran sont acceptables
- [ ] #260 : fenêtre ouverte, retirer le fichier, ajouter une tâche :
      toast, texte gardé dans le champ ; « Try Again » ferme le message
      pour 30 secondes
- [ ] Les deux chaînes nouvelles de #259 et #260 : français à relire, les
      cinq autres langues écrites par un agent
- [ ] Protocole de l'axe 1 (5.4), essais 1 à 8, Dell et téléphone, avec
      `flatpak run --env=RATURE_LOG_LEVEL=DEBUG io.github.vertours.Rature 2> rature.log`
- [ ] Lancer juste après l'ouverture de session, avant que pCloud soit
      prêt : quel message, au bout de combien de temps (C9, UI3) ?
- [ ] pCloud Drive arrêté pendant l'exécution, puis `chmod 000` sur un
      dossier de test choisi : quel message, quand (UI3) ?
- [ ] « Choose a Folder… » depuis « cannot reach », pendant l'exécution :
      ce qui est proposé, où vont les données (UI2, avant et après CH2)
- [ ] Dossier de test en lecture seule, fichier absent, « Start Empty » :
      ce qui s'affiche, ce qui revient au lancement suivant (UI5, PE2)
- [ ] Disque plein simulé (petite clé USB) : ajouter une tâche, bannière,
      libérer de la place, attendre une minute, fermer par la croix puis
      par Ctrl+Q, rouvrir : la tâche est-elle là (PE1) ?
- [ ] Redimensionner, quitter par Ctrl+Q, relancer : taille gardée (AC10) ?
- [ ] Renommage ouvert sans Entrée, fermer : le nouveau nom est-il perdu ?
- [ ] Deux appareils, Wayland : cliquer sur une tâche au moment d'une
      relecture ; renommage ouvert puis clic sur une autre ligne (UI1, UI7)
- [ ] Formulaire de récurrente ouvert, la supprimer ailleurs, 5 s, « Save »
      (UI6)
- [ ] Deux PC, l'un en avance d'un jour : la journée de l'autre se
      clôt-elle (CH1) ?
- [ ] Taper une tâche à 04:00 pile, ouvrir le capot après 04:00 et taper
      aussitôt, changer de fuseau avec Rature ouvert (ME6)
- [ ] Coller un texte de deux lignes dans les trois champs puis « Copy »
      (ME2) ; `Ctrl+Z` en tapant juste après une suppression (UI17)
- [ ] Chercher « oeuf » dans les Archives après avoir saisi « œuf » (ME3)
- [ ] Copie de test d'un `data.json` avec un texte `"\ud800"`, puis un
      autre fait de 10 000 crochets : la fenêtre s'ouvre-t-elle, la ligne
      s'affiche-t-elle (SE1) ?
- [ ] Sur `~/pCloudDrive` : temps d'ouverture de Statistics et Archives,
      latence d'un geste, fenêtre figée ou non (UI 5.4, AR1)
- [ ] `build-aux/ui-tests.sh` dans le SDK GNOME 51 ; aucun fichier dans les
      vraies données ensuite (TE1)
- [ ] Construire les paquets COPR, Mageia et AUR, lire `%check` (axe 5)
- [ ] Dans le Flatpak, choisir comme dossier de données le dossier courant
      vu par le portail (`/run/user/…/doc/…`) : il doit être refusé
      (`samefile`, `STATE.md`)
- [ ] Filen, tant qu'il fait partie du montage : l'essai sur deux PC
      (`STATE.md`) ; un fichier exécutable arrive-t-il exécutable, un lien
      symbolique est-il synchronisé (axe 7, section 11) ?
- [ ] GitHub, Settings : règles de tags, environnement `release`, CodeQL
- [ ] Page des runtimes Flathub : GNOME 51 supporté jusqu'à quand, quel
      Python (règle 8)

**Téléphone**

- [ ] Après l'essai pCloud : `stat` ouvert dans le navigateur du téléphone
      en données mobiles, même `hash` que sur le PC (axe 0, 5.5 étape 3)
- [ ] Une requête HTTPS depuis le Python de Flet (premier bloc de CH20)
- [ ] Pour mémoire, tant que FolderSync sert : réglages de la paire

**Rendu**

- [ ] Messages de §3.6 et dialogues du dossier : boutons, bouton
      destructif, Échap, Entrée (UI16)
- [ ] Contraste élevé : texte rayé, numéros, étoile de priorité, ligne
      glissée, bandeau
- [ ] Grand texte et échelle de police 2 : vue Jour, formulaire des
      récurrentes, mode étroit, Statistiques en français et en allemand
      (AC6)
- [ ] Vue Récurrentes : créer, modifier, supprimer, une semaine sur deux ;
      Statistiques d'une journée connue ; Archives, recherche avec et sans
      accents ; copie du jour collée dans un éditeur (axe 5)
- [ ] Les captures d'écran montrent-elles l'interface actuelle ?

**Accessibilité**

- [ ] Clavier seul au lancement : où est le focus, quatre fois Tab, la vue
      change-t-elle (AC1) ?
- [ ] Clavier seul : ajouter, rayer, renommer, supprimer, annuler ;
      déplacer une tâche avant une autre (AC5) ; ouvrir et fermer Archives
      et Statistiques (Ctrl+W, Échap)
- [ ] Orca : tâche rayée annoncée comme telle (AC2) ? boutons d'une ligne
      avec leur tâche (AC3) ? champs d'ajout et recherche (AC4) ? titre du
      formulaire des récurrentes (AC9) ? ligne et total des Statistiques
      (AC7) ?
- [ ] Raccourcis de `shortcuts.ui`, un par un

## Annexe A. Tests jetables de la revérification

Lancés par `pytest tests/revue_jetable -q -p no:cacheprovider --no-cov` sur
`42778aa`, avec les fixtures de `tests/conftest.py`, puis supprimés.
Résultat : 7 réussis, 3 échoués (le résidu de C6, SY3, UI2). Chaque test
affirme le comportement que les rapports disent juste : un échec prouve
que le défaut tient. Code utile :

```python
PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)


class Clock:
    def __init__(self, start: datetime = START) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def tick(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


def texts(app: App, key: str = "tasks") -> list[str]:
    return sorted(i["text"] for i in Store.from_session(app.session).to_dict()[key])


def private_texts() -> list[str]:
    return sorted(t.text for t in storage.read_private_copy().store.day.tasks)


def test_c6_sy2_start_empty_keeps_the_unsent_task(data_dir):  # passe
    clock = Clock()
    App.open(data_dir, clock=clock).add("only on the dell")
    (data_dir / "data.json").unlink()
    clock.tick(minutes=10)
    empty = App.start_empty(data_dir, clock=clock)
    assert texts(empty) == ["only on the dell"]
    assert private_texts() == ["only on the dell"]


def test_c6_residue_a_copy_older_than_30_days_is_overwritten(data_dir):  # échoue
    clock = Clock()
    App.open(data_dir, clock=clock).add("left 35 days ago")
    (data_dir / "data.json").unlink()
    clock.tick(days=35)
    empty = App.start_empty(data_dir, clock=clock)
    assert "left 35 days ago" in texts(empty) or "left 35 days ago" in private_texts()


def test_sy3_a_file_dated_40_days_ahead_drags_this_device(
    tmp_path, monkeypatch
):  # échoue
    pc_clock, ahead = Clock(), Clock(START + timedelta(days=40))
    pc_dir, other_dir = tmp_path / "pc" / "data", tmp_path / "other" / "data"
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "pc" / "state"))
    pc = App.open(pc_dir, clock=pc_clock)
    pc.add("a")
    other_dir.mkdir(parents=True)
    shutil.copyfile(pc_dir / "data.json", other_dir / "data.json")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "other" / "state"))
    App.open(other_dir, clock=ahead).add("from the future")
    shutil.copyfile(other_dir / "data.json", pc_dir / "data.json")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "pc" / "state"))
    pc.poll()
    assert pc.session.day.date == pc_clock().date()  # 2027-01-16 != 2026-12-07


def test_ui2_core_choosing_an_empty_folder_while_running_keeps_the_device_data(
    tmp_path,
):  # échoue
    clock = Clock()
    old = tmp_path / "pCloudDrive" / "Rature"
    old.mkdir(parents=True)
    running = App.start_empty(old, chosen=True, clock=clock)
    running.add("today's task")
    running.add_to_reserve("someday")
    shutil.rmtree(tmp_path / "pCloudDrive")  # the deletion reached this PC
    new = tmp_path / "local"
    new.mkdir()
    # ui/application.py drops the window and its App, then App.start_empty
    fresh = App.start_empty(new, chosen=True, clock=clock)
    kept = json.dumps(Store.from_session(fresh.session).to_dict())
    kept += storage.private_copy_path().read_text()
    assert "today's task" in kept and "someday" in kept


def test_ui2_the_join_path_as_is_cannot_run_with_the_old_folder_gone(tmp_path):  # passe
    clock = Clock()
    old = tmp_path / "pCloudDrive" / "Rature"
    old.mkdir(parents=True)
    running = App.start_empty(old, chosen=True, clock=clock)
    running.add("today's task")
    shutil.rmtree(tmp_path / "pCloudDrive")
    new = tmp_path / "local"
    new.mkdir()
    preview = examine_folder(new, current=old)
    with pytest.raises(DataFolderUnreachableError):
        running.join(preview)


def test_c5_sy4_startup_waits_30_seconds_for_a_missing_file(data_dir):  # passe
    clock = Clock()
    App.open(data_dir, clock=clock).add("a")
    content = (data_dir / "data.json").read_bytes()
    (data_dir / "data.json").unlink()
    opening = Opening(data_dir, clock=clock)
    with pytest.raises(DataFileNotReadyError):
        opening.attempt()
    clock.tick(seconds=20)
    with pytest.raises(DataFileNotReadyError):
        opening.attempt()
    (data_dir / "data.json").write_bytes(content)
    assert texts(opening.attempt()) == ["a"]
```

Les quatre autres tests réussis : `test_c6_axis0_unsent_task_survives_…`
(scénario de l'axe 0, annexe A, deuxième issue), `test_pe2_variant_…`
(test de l'axe 2, section 9), `test_c5_sy4_startup_reports_…` (après
31 secondes, `DataFileMissingError`) et `test_c5_sy4_a_gesture_waits_…`
(geste refusé par `DataFileNotReadyError`, puis le fichier revient et le
geste suivant s'écrit).
