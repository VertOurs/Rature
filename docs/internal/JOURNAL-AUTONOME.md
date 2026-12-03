# Journal des sessions autonomes

Tenu selon `docs/internal/MODE-AUTONOME.md` §6. Retiré avant la fusion
dans `main`, son contenu durable passe dans `STATE.md`, l'ADR ou la
ROADMAP.

## Reprise

- Branche `feat/merge-like-keepass`, créée depuis `origin/main` (`52f6384`)
  le 3 décembre 2026.
- Mis à jour le 3 décembre 2026 au soir, depuis une session de revue avec
  VertOurs. PR brouillon #240 ouverte, CI verte sur `603ea3f` (E1 et E2).
  Garde-fou corrigé et `main` intégrée (PR #241). E3 débloquée : l'additif
  A1 à A10 de la fiche répond aux questions ouvertes de l'ADR 0010 et
  valide les décisions d'E2 (A8).
- Reprendre dans cet ordre :
  1. E2 : traiter les « à corriger » restants de sa relecture (section
     « Relecture d'E2 » ci-dessous), A10 compris, puis la marquer FAITE
     si la barrière passe.
  2. E7 : lancer sa relecture indépendante (PR #239, CI verte), traiter.
  3. ADR 0010 : intégrer A1 à A10 et retirer de « Open questions » ce
     qu'ils tranchent.
  4. E3, puis la suite de la file.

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

### Référence des contrôles (3 décembre 2026, deuxième session, 18 h 45)

Session lancée à 18 h 40, heure de Paris. Lu comme une session de nuit :
l'arrêt de 7 h vise le matin du 4 décembre. Mêmes outils, même venv.
`ruff`, format, `mypy` verts ; `pytest --cov --ignore=tests/ui` :
804 réussis, 8 ignorés, les mêmes 13 échecs `msgfmt` (gettext toujours
non installable), couverture 99,82 % (`core/storage.py` 274-276, sous
root seulement). CI de la PR #240 verte sur `603ea3f`.

### E1. Documents : FAITE (CI en échec analysé)

Commits `cc04017` et la correction après relecture. Contrôles verts
(identiques à la référence). CI : aucune, faute de PR (voir plus bas),
échec analysé : la CI ne se déclenche que sur une PR. Relecture
indépendante reçue puis traitée : D1 à D12, D14 et R1 à R11 jugées
fidèles, D13 complétée. Traitement :

- incohérences de la spec corrigées (« Écriture différée », relecture qui
  vaut chargement, §3.1, rejeu refusé, durée des traces, journal fusionné,
  attente d'un glisser-déposer, §2.7.10 et §3.14 signalés), renvoi de
  l'ADR 0009, mentions pCloud de la ROADMAP et de `STATE.md`, D13 (PR
  brouillon, script Filen, « depuis `main` »)
- les trous de la fiche relevés (points 1 à 4, 8 à 11 ci-dessous) ne
  sont pas tranchés : ils sont écrits dans l'ADR 0010, section « Open
  questions », chacun DÉCISION À VALIDER

Remarques de la relecture, pour mémoire :

- **Bloquant**, défaut de la fiche, pas de la transcription : voir E3
- **À corriger** :
  - la `<date>` de `"<date>:reserve:<id>"` est ambiguë après plusieurs
    jours : préciser la date de la journée qui se termine pour `reserve`
    et celle qui s'ouvre pour `recurring`
  - certains champs posés par le passage du jour n'ont pas de date
    dérivée : `order_modified` et `locked_modified` de la nouvelle
    journée, et la priorité transmise par un doublon (§2.7.8). Aucun
    départage n'est prévu pour `locked` à égalité
  - limite à écrire : une tâche retirée de Demain sur A peut revenir via
    le passage du jour de B
  - phrases périmées à reprendre : spec « Écriture différée » (la
    fusion des archives en attente contredit `app.py:605`), §2.9
    « Une relecture vaut un chargement », §3.1 (deux passages),
    §2.7.10 (archive réécrite sans sauvegarde : DÉCISION À VALIDER),
    §3.5 et §3.14 (une archive peut désormais changer)
  - §3.6 : échec d'une écriture de fusion hors geste, en particulier au
    démarrage, où un disque plein ferait quitter l'application
  - §3.6 et §3.8 : `Start Empty` et `Save This Device's Data` promettent
    de remplacer les données des autres appareils, ce que la copie privée
    contredit (DÉCISION À VALIDER, chaînes à traduire)
  - D13 incomplète : « script Filen en PR séparée », « depuis main »
- **Détails** : ADR 0009 l.273-275 renvoie à une entrée retirée ; mentions
  pCloud périmées dans la ROADMAP et dans `STATE.md` ; « traces gardées
  30 jours » ne vaut que pour le niveau fichier ; « journal frais »
  devient « journal fusionné » ; le retour du focus n'attend pas
  aujourd'hui de glisser-déposer (à prévoir en E6) ; « aucune trace dans
  la journée » (spec l.138, l.209) à préciser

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

Branche : `feat/merge-like-keepass`, imposée par `MODE-AUTONOME.md`,
plutôt que celle que la session cloud proposait.

**PR brouillon refusée par le garde-fou (faux positif).** La création de
la PR par `gh api` sur `repos/VertOurs/rature/pulls`, avec la branche en
paramètre `head`, a été refusée : « pull requests are merged by
VertOurs ». Le motif `/(?:merge|auto_merge)\b` de
`.claude/hooks/autonomous_guard.py` attrape le `/merge` du nom de branche
que la fiche impose (D13), pas une fusion. Il attrape aussi toute commande
qui cite ce texte (une note de journal écrite par le shell a été refusée
de même). Règle appliquée : une action refusée ne se retente pas, ni sous
une autre forme. Conséquences :

- aucune PR, donc aucune CI sur la branche : `ci.yml` ne se déclenche que
  sur `pull_request` et sur `main`. Le point 4 de la barrière est traité en
  « échec analysé » pour chaque étape : les contrôles locaux sont verts,
  les jobs `meson`, `flatpak`, `ui` et les tests de traduction ne tournent
  qu'en CI
- **À faire par VertOurs** : créer la PR brouillon (titre
  `feat: merge data across devices like KeePass`, description prête dans
  la section « Fin de session »), qui lancera la CI sur tous les commits ;
  et corriger le motif du garde-fou (`.claude/` est protégé), par exemple
  en ne visant `/merge` qu'en fin de chemin d'URL

### E2. Format v5, `modified`, traces : FAITE

Barrière passée à la deuxième session : contrôles verts (831 réussis, les
13 échecs `msgfmt` et les 3 lignes sous root de la référence), deux
relectures traitées (sections « Relecture d'E2 » ci-dessous), CI verte
sur `2a347d6` (run 47167197940 : lint, test 3.13 et 3.14, meson,
flatpak, ui). Commits : `f837c65`, `603ea3f`, `f5dd67e`, `25a000c`,
`63f582f`, `5a3f3e6`, `ef68162`.

Historique de l'étape (première session) :

Commit `f837c65`. Écart de méthode : E2 a été préparée pendant que la
relecture d'E1 tournait, pour tenir dans la limite de tours ; elle n'a
été commitée qu'avec des contrôles verts. Contrôles : `ruff`, format,
`mypy` verts ; `pytest --cov --ignore=tests/ui` : 798 réussis, mêmes
13 échecs `msgfmt` et mêmes 3 lignes réservées à root qu'à la référence.

Fait : `modified` (UTC) sur les quatre éléments, `Trace` et `TraceList`
(`core/models.py`), champs de `Day`, de `Session` et de `Store`, `now`
sur chaque geste de `Session` (R2), traces des retraits, règle du retour
(trace plus une microseconde, la trace part), migration 4 → 5,
CHANGELOG. Tests : `tests/test_core_modified.py` (un test par geste),
T9 dans `tests/test_core_migrations.py` sur le fichier réel de `2.1.1`.

DÉCISIONS À VALIDER :

- **Un seul `removed` dans le fichier principal.** Les clés de la journée
  sont au premier niveau du fichier principal : `Day.removed` et le
  `removed` de niveau fichier (R1) entreraient en collision. Chaque trace
  porte donc sa liste, `day` compris, et le fichier principal n'a qu'une
  liste. Option écartée : renommer l'une des deux clés, ce qui
  s'écartait de R1 sur le nom
- **Une suppression du jour n'écrit pas dans `Day.removed`** : l'entrée du
  journal `deletions` est sa trace (R5 et R6 les traitent à part). La
  fusion (E4) devra lire le journal comme des traces de la journée
- **`Deletion` ne porte pas `modified`** : l'annulation date la tâche
  restaurée après sa suppression, quoi que dise l'horloge
- **Ordre et figer datés seulement s'ils changent** : un glisser-déposer
  sans effet ne doit pas l'emporter sur un vrai réordonnancement fait
  ailleurs (règle 1). Option écartée : dater à chaque appel
- **Passage du jour laissé à E3** : en E2, les éléments qu'il crée gardent
  1970 (récurrentes, items rendus) ou la date de la tâche préparée

Tests existants modifiés, tous parce que la fiche change ce qu'ils
appellent : `now=` ajouté aux appels de `Session` (R2, environ 400
appels, par un outil AST, aucune assertion touchée) ; dans
`test_core_migrations.py`, les tests du pas 3 → 4 nomment `target=4`,
la version courante passe à 5, l'archive attendue porte les champs v5 ;
`test_core_two_devices.py` : le faux `rename` accepte `now` ;
`test_core_validation.py` : le fichier v4 est migré avant
`Store.from_dict`. Défaut trouvé par ces tests et corrigé : la migration
changeait silencieusement `"tasks": {}` en liste vide.

Non testable ici : migration d'un vrai fichier de VertOurs. Checklist
manuelle : sauvegarder `data.json` et `archive/` des deux PC ; ouvrir la
nouvelle version sur une copie ; vérifier que `data.json.v4.bak` existe
et que rien ne manque à l'écran ; mettre à jour les deux PC le même jour.

### E3. Passage du jour déterministe : EN COURS (relecture et CI)

Débloquée par l'additif A1 à A10 de la fiche (soir du 3 décembre 2026).
Début de l'étape : `b9e10fb`. Commits : `8814c27` (ADR 0010 : A1 à A10
intégrés, « Open questions » remplacée par « Questions settled after the
first review » ; spec §2.5 et deux renvois de la spec aux questions
ouvertes, A5), `407399d` (code).

Fait : `Session.roll_over_to(date)`, sans horloge ; `roll_over(now)` le
garde pour `App`. Identifiants `uuid5` d'un espace de noms fixe
(`_ROLLOVER_NAMESPACE`), date de la journée qui s'ouvre pour les
récurrentes, de celle qui se termine pour la réserve (A2). `modified` de
la source avec la règle du retour. Traces dérivées (R6, A1) pour les
tâches rayées, le journal des suppressions et `Day.removed`. Dates sans
source (A3). Traces de Demain en traces de la journée (A4). Tests :
`tests/test_core_rollover_deterministic.py` (T5 à trois moments et deux
fuseaux, T12 autour de 04:00 et aux deux changements d'heure, partie
passage du jour de T6, A1 à A4, espace de noms figé).

Test existant modifié, parce que D6 change le comportement qu'il
vérifie : `test_a_gesture_on_a_task_redrawn_by_the_second_rollover_is_refused`
devient `..._applies`. Le second passage du jour redonne à la récurrente
le même identifiant : le geste la trouve et s'applique, au lieu d'être
refusé.

DÉCISIONS À VALIDER :

- **A4 sur toutes les traces de Demain**, pas seulement celles « posées
  pendant la journée qui se termine, ou après ». La journée d'une heure UTC
  dépend du fuseau du PC (règle 2), et une trace plus ancienne ne retire
  qu'une tâche préparée plus ancienne qu'elle, que la fusion retirerait de
  Demain de toute façon. Option écartée : comparer la date de référence
  locale de chaque trace
- **Origine d'une trace de `Day.removed`.** La trace `{id, list, at}` ne
  dit pas d'où venait la tâche. Le passage du jour lit l'origine dans
  Demain si la tâche y est, sinon la traite comme née dans la journée.
  Conséquence : une tâche tirée de la réserve puis renvoyée à la main
  pose sa trace dérivée sur un identifiant jamais créé (sans effet), et
  le cas qui bloquait E3 disparaît de lui-même ; A1 reste appliquée.
  Limite écrite dans l'ADR et la spec : une tâche tirée de la réserve,
  passée dans Demain puis supprimée là ne laisse pas de trace sur son
  item, que le passage du jour de l'autre PC peut rendre (règle 1).
  Option écartée : écrire l'origine dans la trace (change le format R1)
- **Une trace dérivée plus récente qu'un item encore en réserve le
  retire aussitôt**, comme la fusion le ferait (R3) : sinon
  `merge(a, a) != a` (T2). Ce cas ne naît que d'une fusion
- **`created` d'un item neuf de réserve** reste la date de la journée qui
  s'ouvre (§2.5, point 3) : deux PC passés par des dates intermédiaires
  différentes ont les mêmes identifiants (A2) mais peuvent différer sur
  ce champ ; le départage de R3 tranche, à l'identique sur les deux PC
- **Traces dérivées dédoublonnées** à leur création (une par élément et
  par liste, la plus récente gardée, comme R3 le ferait)

### E7. Issue #235 : FAITE

Barrière passée à la deuxième session : contrôles verts sur la branche
(767 réussis, les 13 échecs `msgfmt` et les 3 lignes sous root de la
référence), relecture traitée (ci-dessous), CI verte sur `db12d48`
(run 47168395865 : lint, test 3.13 et 3.14, meson, flatpak, ui),
description de la PR #239 à jour. Commits : `3ce8bbd`, `a141ee4`,
`db12d48`.

Historique de l'étape (première session) :

Branche `fix/keep-left-folder-data` depuis `origin/main`, commit unique,
PR brouillon https://github.com/VertOurs/Rature/pull/239 (sa création est
passée : le nom de branche ne contient pas `/merge`). `storage.copy_aside`
copie `data.json` sous le nom daté, sans jamais écraser ; la jonction
l'utilise à la place du renommage. Spec §2.9 et §3.17, CHANGELOG (Fixed),
test du cas de l'issue. Contrôles locaux identiques à la référence. Test
existant modifié : `test_a_folder_with_data_is_taken_and_ours_set_aside`
attend désormais `data.json` dans l'ancien dossier, et le test d'échec
remplace `copy_aside` au lieu de `set_aside` (D12 change ce comportement).
Le texte du dialogue (« will be set aside as %s ») ne change pas : il reste
vrai pour une copie, et aucun catalogue n'est touché. Relecture
indépendante non lancée et CI non lue : limite de 80 tours atteinte.
Checklist manuelle dans la PR.

Deuxième session : relecture indépendante faite, aucun bloquant. Traité :

- **à corriger** : le fichier temporaire de `copy_aside`
  (`.data.json.<date>.bak.<pid>.tmp`) ne correspondait pas au motif que
  le démarrage nettoie ; un plantage pendant la copie l'aurait laissé
  pour toujours dans l'ancien dossier, peut-être synchronisé. Motif
  élargi, nom ajouté aux tests, `copy_aside` ajouté au test espion
  (`a141ee4`). Test existant modifié :
  `test_remove_stale_temp_files_matches_what_the_writers_really_use`
  appelle aussi `copy_aside`, nouvel écrivain de cette étape
- **à corriger** : spec §3.6 (situation 2) disait encore que le fichier
  local était mis de côté ; corrigé (`db12d48`)
- détails traités : `copy_aside` prend le nom libre suivant si un
  fichier prend le nom daté entre-temps (le nom rendu est toujours celui
  de la copie) ; tests propres de `copy_aside` (contenu, droits,
  collision, nom pris entre-temps) ; commentaires périmés dans `App` et
  `storage` ; README, `ARCHITECTURE.md`, motif du refus du dossier
  courant (§3.17) ; mise en page de §3.17 ; rappel de version dans la PR
  (corrective, `2.3.1` si publiée seule)
- détails non traités : addendum à l'ADR 0009 (« where the local file
  goes ») laissé à l'ADR 0010, qui reprend D12 ; `STATE.md` et la
  ROADMAP de `main` à cocher à la fusion de #239

### Relecture d'E2

Reçue après la limite de tours. Traitée à la deuxième session (voir
plus bas, « Traitement »). Rien de bloquant. Les
tests existants ont été comparés par AST, sans `now=` : aucune assertion
n'a changé. La migration est jugée déterministe et sans perte. À traiter
avant de déclarer E2 FAITE :

- **À corriger** :
  - CORRIGÉ au dernier tour (`Store.__post_init__` et deux tests) :
    `Store.from_dict` accepte `reserve_order_modified` ou
    `tomorrow_order_modified` sans décalage horaire. Le `ValueError` part
    de `into_session()`, hors du `try` de `_parse` (`app.py` : ouverture,
    relecture, jonction) : plantage au lieu du message « fichier
    illisible ». Correctif : `utc()` dans `Store.from_dict`, plus un test
  - champs v5 non testés à la lecture : `SAMPLES` et `WRONG_TYPES` de
    `tests/test_core_validation.py` partent du fichier v4, que la
    migration complète (aller-retour avec deux dates d'ordre distinctes
    ajouté au dernier tour). Ajouter des cas sur `modified`, `removed`, `at`,
    `list` et les dates d'ordre, et un aller-retour avec deux dates d'ordre
    distinctes
  - `roll_over` rend l'item de réserve (par `source_id`) avec
    `modified = 1970`, alors que la trace de son tirage reste dans
    `removed`, plus récente que lui : E4 le retirerait, même avec
    `merge(a, a)`. Recommandé : appliquer `_enter` dès E2, avec le
    `modified` de la tâche, et le tester. Défaut distinct de celui qui
    bloque E3
  - le format réel (un seul `removed`, valeur `day`, suppression du jour
    tracée par le seul journal) n'est écrit ni dans l'ADR 0010 ni dans la
    spec §2.5 : l'y écrire, marqué à valider. Question de méthode : R1 à la
    lettre était impossible, `MODE-AUTONOME.md` §5 aurait voulu BLOQUÉE
    plutôt qu'un choix de l'agent
  - `docs/ARCHITECTURE.md`, section `core/migrations.py` : la version 5
    manque
- **Détails** :
  - deux lectures d'horloge par geste dans `App` (`today` puis `now`),
    qui peuvent encadrer 04:00
  - les gestes de priorité et `edit_recurring` datent l'élément même sans
    changement (limite de D1 à noter)
  - le CHANGELOG dit que « chaque retrait laisse une trace », ce qui est
    inexact pour la suppression du jour et le passage du jour
  - aucun test `App` ne vérifie que `modified` vient de l'horloge d'`App`
  - la migration écrase en silence une clé v5 déjà présente dans un
    fichier v4 invalide
  - rien ne purge encore les traces : ne rien publier avant E5

Traitement, deuxième session :

- `f5dd67e` : tests de lecture des champs v5 sur un fichier déjà en
  version 5 (types et valeurs erronés de `modified`, `removed`, `id`,
  `list`, `at`, des dates d'ordre et de « figer », heure sans décalage,
  clé inconnue dans une trace, archive avec traces, archive qui refuse
  une trace d'une autre liste, aller-retour qui garde traces et dates)
- `25a000c` : A10, l'item rendu par le passage du jour suit la règle du
  retour (date de la tâche, au moins la trace de tirage plus une
  microseconde, la trace part), deux tests
- `63f582f` : format réel dans l'ADR 0010 (« Removals leave a trace »,
  « Format version 5 », dates d'ordre seulement sur un vrai changement)
  et dans la spec §2.5, validé par A8 ; version 5 dans
  `docs/ARCHITECTURE.md` ; CHANGELOG exact sur les traces (détail)
- détails non traités, laissés pour plus tard : deux lectures d'horloge
  par geste dans `App` (à revoir en E5, qui touche `App`) ; gestes de
  priorité et `edit_recurring` datés même sans changement (limite de D1,
  sans perte : la version la plus récente gagne, identique) ; aucun test
  `App` sur l'horloge de `modified` (E5) ; la migration écrase en silence
  une clé v5 déjà présente dans un fichier v4 invalide, que la
  validation v5 accepte alors (sans perte réelle : aucune version de
  Rature n'a écrit ces clés en version 4)

Deuxième relecture d'E2 (sous-agent neuf, deuxième session) : aucun
bloquant, les « à corriger » de la première sont jugés traités. Deux
nouveaux « à corriger », traités :

- la règle du retour dans Demain n'avait aucun test (remplacer `_enter`
  par l'horloge laissait passer tous les tests) : test ajouté
- la section « Data model » de `docs/ARCHITECTURE.md` décrivait encore la
  version 4 : exemple JSON en version 5, `modified`, `removed`, dates de
  liste, entrée de suppression sans `modified`

Détails traités : ligne de `models.py` dans l'arborescence
d'`ARCHITECTURE.md`, « version 5 adds the day's fields alone » corrigé
(les tâches d'une archive gagnent aussi `modified`), retour à la ligne du
CHANGELOG, `STATE.md`. Détails non traités :

- `Session` retire l'élément avant de construire sa trace : un `now` sans
  décalage lèverait l'erreur après le retrait. `App` ne peut pas le
  déclencher (son horloge porte toujours un décalage)
- `Store.from_dict` relit les traces de la journée deux fois, et
  `Store.to_dict` appelle `utc()` en double de `__post_init__` : sans
  effet
- la priorité transmise par un doublon au passage du jour ne date pas
  l'item (A3) : fait en E3
- deux lectures d'horloge par geste dans `App`, aucun test `App` sur
  l'horloge de `modified` : à revoir en E5

## Idées

- Purger les traces de niveau fichier aussi à l'écriture : sur un seul
  appareil, aucune fusion ne tourne et R7 ne les purgerait jamais
  (à trancher en E4 ou E5)
- Garde-fou : ne viser `/merge` qu'en fin de chemin d'URL (voir E1)

## Fin de session

1. E1 (ADR 0010, spec, roadmap) et E2 (format v5) sont commitées sur
   `feat/merge-like-keepass`, contrôles locaux verts, mais pas FAITES :
   relectures et CI manquent.
2. La PR brouillon n'existe pas : le garde-fou refuse toute commande
   `gh api` qui contient `/merge`, donc le nom de branche imposé.
3. À faire : créer la PR (titre `feat: merge data across devices like
   KeePass`), ce qui lance la CI ; corriger le motif du garde-fou.
4. E3 BLOQUÉE : la fiche (R6 avec R2 et R3) efface en silence un item
   renvoyé à la main en réserve. Décision à prendre, avec deux pistes.
5. Reprise : trancher E3 (ADR 0010, « Open questions »), relire E2 et E7
   (PR #239), lire la CI de #239. Cinq décisions à valider dans E2 ; E1
   est FAITE, sa CI en échec analysé.

Description de PR prête : objectif (fusion façon KeePass, ADR 0010,
fiche `CADRAGE-FUSION.md`), étapes E1 à E7 en cases à cocher (aucune
cochée), décisions à valider (renvoi vers ce journal), checklist
manuelle d'E2 ci-dessus, et le lien de la session
`https://claude.ai/code/session_01TZjwWYA1VgFBDiN9JQLCas`.
