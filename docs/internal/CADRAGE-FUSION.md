# Cadrage : fusion façon KeePass (chantier 10, suite)

**Statut : validée par VertOurs le 3 décembre 2026, sans changement.
Additif du soir (A1 à A10) validé le même jour. Décisions de mise en
œuvre et amendements de R3 et A3 validés le 4 décembre 2026.**
Chaque décision porte la recommandation retenue. Cette fiche fait foi pour
l'ADR 0010, la spécification et le code. Elle ne se modifie pas pendant
une session autonome (`docs/internal/MODE-AUTONOME.md`).

## Pourquoi

Avec Filen, la synchro actuelle perd des changements sans prévenir : Filen
ne crée jamais de copie de conflit, la version la plus récente écrase
l'autre. Rature remplace aussi sa mémoire par le fichier relu, au lieu de
fusionner. Décision du 1er décembre 2026 : faire comme KeePass, donc
ajouter une fusion à Rature et garder Filen. Cela revient sur « pas de
moteur de fusion » (ADR 0009, 30 octobre 2026).

## Le principe

Chaque PC garde ses changements. Quand le fichier a changé ailleurs, Rature
fusionne élément par élément : la modification la plus récente gagne, et
rien ne disparaît sans trace de suppression.

**Trois règles tranchent tout cas que la fiche ne prévoit pas**, dans cet
ordre :

1. **Jamais de perte silencieuse** : un doublon vaut mieux qu'une
   modification perdue.
2. **Même résultat sur les deux PC** : la fusion ne dépend que des données,
   jamais de l'appareil ni du moment où elle tourne.
3. **Le plus simple** qui respecte 1 et 2.

---

## Décisions

### D1. On fusionne l'élément entier
- **Recommandé** : l'unité est l'élément (tâche du jour, tâche de Demain,
  item de réserve, récurrente). La version modifiée le plus récemment gagne
  en entier, comme une entrée KeePass.
- **Limite acceptée** : la même tâche modifiée sur les deux PC (renommée
  ici, rayée là) : seule la modification la plus récente reste.

### D2. Une date de modification par élément
- **Recommandé** : chaque élément porte sa date de dernière modification
  (UTC, à la microseconde). Tout geste qui change l'élément la met à jour.
  En cas d'égalité parfaite, un départage fixe, le même sur les deux PC.
  La journée elle-même porte la date du dernier « figer / défiger ».
- **Limite acceptée** : tout repose sur l'horloge des PC (réglée
  automatiquement d'habitude). Rature note dans son journal technique une
  date venue du futur de plus de 5 minutes.

### D3. Les suppressions laissent une trace
- **Recommandé** : quand un élément quitte une liste (supprimé, tiré,
  renvoyé, décalé, passage du jour), Rature garde une trace : identifiant,
  liste, date. À la fusion, un élément ne survit à sa trace que s'il a été
  modifié après. Traces gardées 30 jours. Le journal des suppressions
  actuel (statistiques, annulation) ne change pas.
- **Limite acceptée** : un élément modifié sur un PC pendant qu'il est
  déplacé sur l'autre peut se retrouver aux deux endroits (règle 1).

### D4. L'ordre des listes
- **Recommandé** : chaque liste retient la date de son dernier
  réordonnancement. On garde l'ordre de la liste réordonnée le plus
  récemment ; les éléments qu'elle ne connaît pas s'ajoutent à la fin, dans
  l'ordre de l'autre version.
- **Limite acceptée** : la même liste réordonnée sur les deux PC : le
  réordonnancement le plus récent gagne.

### D5. Les numéros des tâches
- **Recommandé** : deux tâches ajoutées en même temps sur les deux PC
  peuvent avoir le même numéro. À la fusion, la tâche modifiée la première
  garde son numéro, l'autre prend le suivant libre. Un numéro n'est jamais
  réutilisé (règle actuelle, §2.4).
- **Limite acceptée** : une tâche peut changer de numéro, une fois, juste
  après une fusion.

### D6. Un passage du jour identique sur les deux PC (le point délicat)
- **Recommandé** : les éléments créés par le passage du jour ont un
  identifiant calculé à partir de la date et de leur source, et la date de
  modification de leur source. Une tâche rayée, supprimée ou déplacée la
  veille laisse la trace de l'élément qu'elle aurait créé. Deux PC qui
  passent le même jour produisent donc les mêmes éléments, et la veille la
  plus à jour l'emporte.
- Deux versions à des dates différentes : on passe d'abord le jour sur la
  plus ancienne, puis on fusionne. Une archive qui existe déjà se fusionne
  au lieu d'être écrasée.
- « Passage du jour déterministe » sort de « Repoussé volontairement »
  (ROADMAP).
- **Limites acceptées** : le dédoublonnage des tâches renvoyées en réserve
  (§2.7.8) dépend de la réserve de chaque PC ; un doublon en réserve reste
  possible, rarement. Deux PC qui écrivent la même archive au même moment,
  sans se voir : l'outil de synchro n'en garde qu'une (les archives n'ont
  pas de copie privée).

### D7. Une copie privée sur chaque PC
- **Recommandé** : après chaque écriture réussie, Rature garde une copie de
  ce qu'il a écrit, hors du dossier synchronisé, dans le dossier d'état de
  l'application (propre au PC, Flatpak compris). Au démarrage, il fusionne
  cette copie avec `data.json` : un changement écrasé par l'outil de synchro
  pendant que Rature était fermé revient.
- Copie ignorée si elle concerne un autre dossier de données ou si elle a
  plus de 30 jours (durée des traces, D3).

### D8. Quand la fusion écrit
- **Recommandé** : à chaque relecture, si le fichier a changé, Rature
  fusionne avec sa mémoire. Si le résultat diffère du fichier, il l'écrit
  tout de suite, sans attendre un geste, démarrage compris. S'il est
  identique, il n'écrit rien : pas d'aller-retour sans fin entre deux PC
  ouverts.
- Conséquence : le passage du jour peut s'écrire avec la première fusion qui
  a quelque chose à écrire. C'est sans danger grâce à D6.
- Le rejeu refusé et son toast restent : la cible a pu être supprimée
  ailleurs.

### D9. Relecture automatique
- **Recommandé** : toutes les 5 secondes, fenêtre ouverte, même sans focus.
  Jamais pendant un menu, un renommage ou un glisser-déposer : elle attend
  leur fermeture (règle actuelle).
- Fichier illisible ou absent pendant une relecture automatique : Rature
  réessaie en silence pendant 30 secondes avant d'afficher le message
  bloquant, le temps que l'outil de synchro finisse d'écrire.
- Pas de surveillance de fichier : elle ne traverse pas le portail Flatpak
  (essai du 31 octobre 2026).

### D10. Copies de conflit
- **Recommandé** : inchangé. Le bandeau reste pour Syncthing et pCloud.
  Rature ne les fusionne pas (idée à noter dans la ROADMAP). Filen n'en
  crée pas.

### D11. Format v5
- **Recommandé** : migration 4 → 5 qui donne à chaque élément la date du
  1er janvier 1970 (UTC) et des traces vides. Deux PC qui migrent le même
  fichier obtiennent exactement le même résultat, et toute vraie
  modification gagne. Sauvegarde avant migration inchangée (§2.7.10).
- Les deux PC passent à la nouvelle version le même jour : une version 4
  refuse déjà d'écrire un fichier v5.

### D12. Issue #235
- **Recommandé** : quitter un dossier synchronisé ne touche plus jamais à
  son `data.json` : la mise de côté devient une copie, plus un renommage.
  Rejoindre un dossier qui a déjà des données reste « prendre ses données »
  (pas de fusion en rejoignant : hors périmètre). PR séparée, depuis `main`.

### D13. Organisation des PR
- **Recommandé** : une seule branche pour la fusion,
  `feat/merge-like-keepass`, un commit ou plus par étape, une PR en
  brouillon. Fusionnée en une fois (squash) quand tout est validé, après le
  test sur deux PC.
- **Pourquoi** : le dépôt impose le squash et une branche à jour avant
  fusion, ce qui rend les PR empilées pénibles. Et `main` ne reçoit jamais
  une fusion à moitié faite. #235 et le script Filen restent des PR
  séparées.

### D14. Numéros d'ADR et version
- **Recommandé** : l'ADR 0010 est la fusion ; l'ADR prévu pour Android
  devient 0011. Aucune release pendant une session autonome. La fusion
  sortira en `2.4.0` : le format change, mais les versions majeures suivent
  les jalons de la ROADMAP, comme les migrations précédentes, sorties en
  mineure. `3.0.0` reste la fin du chantier 11.

---

## Additif du 3 décembre 2026 (soir)

Réponses aux questions ouvertes de l'ADR 0010 (relecture de l'étape E1)
et aux décisions à valider de l'étape E2. Elles complètent les décisions
ci-dessus et l'emportent sur l'annexe en cas d'écart.

### A1. Trace dérivée d'une tâche renvoyée en réserve (débloque E3)
- La trace dérivée de R6 porte sur l'identifiant que le passage du jour
  aurait créé pour la tâche : son `source_id` pour une tâche tirée de la
  réserve, l'identifiant dérivé pour une tâche née dans la journée.
- **Pas de trace dérivée** quand cet identifiant est déjà dans la réserve
  avec une date de modification au moins égale à celle de la trace : c'est
  un item déjà rendu par un renvoi à la main. Règle sur les données, sans
  avoir à savoir pourquoi la tâche a quitté la journée.
- Une tâche née dans la journée et renvoyée à la main laisse donc sa trace
  sur l'identifiant dérivé, jamais sur l'item créé par le renvoi : elle
  évite un doublon sans rien effacer.

### A2. La date des identifiants dérivés
- `"<date>:reserve:<id>"` : la date de la journée qui se termine.
- `"<date>:recurring:<id>"` : la date de la journée qui s'ouvre.
- Ainsi deux PC qui passent par des dates intermédiaires différentes
  obtiennent les mêmes identifiants.

### A3. Les dates sans source
- Nouvelle journée : `order_modified` et `locked_modified` au
  1er janvier 1970 (UTC), comme à la migration.
- Priorité transmise par un doublon (§2.7.8) : l'item existant prend
  `modified = max(sa date, celle de la tâche)`.
- `locked` à date égale : non figée, sauf si les deux versions le sont.
  Amendé le 4 décembre 2026 : sinon une journée figée se défigerait en
  fusionnant avec sa propre copie.

### A4. Demain vers la journée
- Une trace de Demain posée pendant la journée qui se termine, ou après,
  donne au passage du jour une trace de journée, même identifiant, même
  date, dans la nouvelle journée (une tâche préparée garde son
  identifiant en entrant dans la journée).
- Une tâche préparée supprimée ou renvoyée sur un PC ne revient donc pas
  par le passage du jour de l'autre.

### A5. Archive réécrite par une fusion
- Archive d'un format plus ancien : même sauvegarde qu'avant une
  migration (§2.7.10).
- Une fenêtre Archives ou Statistiques ouverte n'est pas rafraîchie :
  le changement se voit à la prochaine ouverture (limite acceptée).

### A6. Écriture de fusion qui échoue hors d'un geste
- Comme l'échec d'écriture d'un geste aujourd'hui (§3.6, situation 3) :
  données fusionnées gardées en mémoire, bandeau d'échec, nouvel essai à
  la relecture suivante.
- Au démarrage aussi : l'application ne quitte pas.

### A7. « Start Empty » et « Save This Device's Data »
- Elles ne promettent plus de remplacer les données des autres appareils :
  leurs textes disent que les changements des autres appareils reviendront
  à leur prochaine synchronisation (règle 1).
- Chaînes modifiées : tous les catalogues à jour, le français signalé à
  relire par VertOurs.

### A8. Décisions de l'étape E2
- Validées telles quelles, comme le journal les décrit : une seule liste
  `removed` dans le fichier principal, chaque trace portant sa liste, `day`
  compris ; le journal `deletions` sert de trace aux suppressions du jour ;
  `Deletion` sans `modified` ; ordre et figer datés seulement s'ils
  changent ; passage du jour laissé à E3.

### A9. Purge des traces
- Les traces de niveau fichier se purgent aussi à chaque écriture, avec la
  règle de R7 (relative à la date de la journée, jamais à l'horloge). Sinon,
  un seul appareil sans fusion les garderait toujours.

### A10. Item rendu à la réserve par le passage du jour
- La règle du retour de R2 s'applique aussi au passage du jour : l'item
  rendu par son `source_id` prend la date de modification de la tâche, et
  au moins sa trace de tirage plus une microseconde ; la trace de tirage
  part. Sinon, la fusion effacerait l'item, même entre deux copies
  identiques (relecture d'E2).

## Validation du 4 décembre 2026

Après la revue indépendante de toute la branche (journal, section
« Revue Fable ») :

- Les décisions prises pendant la mise en œuvre (E2 à E6) sont validées
  telles que l'ADR 0010 les décrit.
- R3 et A3 sont amendés (voir A3 et R3).
- Perte possible dans les archives : deux PC qui passent le même jour
  avant d'avoir reçu l'archive de l'autre n'en gardent qu'une, et une
  tâche rayée sur un seul PC peut manquer à l'historique (`data.json`
  ne perd rien). Acceptée pour `2.4.0`, limite de D6 élargie dans
  l'ADR. Correctif prévu en `2.4.1` (issue #242) : il changera D6 (copie
  privée des archives récentes) et passera par un court cadrage.

---

## Ce qui ne change pas

- `core/` sans GTK, aucun réseau, aucun compte, aucune dépendance nouvelle.
- Rejoindre un dossier (§3.17), hors #235.
- `FutureVersionError` : une version ancienne n'écrit jamais un format plus
  récent.
- L'annulation par identifiant, limitée aux suppressions de ce PC.
- Le README ne cite Filen qu'après un vrai test sur deux PC.

---

## Annexe technique (pour l'ADR et le code)

Règles précises tirées des décisions. L'ADR 0010, en anglais, les reprend.

**R1. Champs (format v5)**
- `modified` sur `Task`, `PreparedTask`, `ReserveItem`, `RecurringItem` :
  datetime avec décalage UTC, sérialisé en ISO 8601.
- `Day` : `removed` (traces des tâches qui ont quitté cette journée),
  `order_modified`, `locked_modified`.
- Niveau fichier : `removed` pour la réserve, Demain et les récurrentes,
  chaque trace `{id, list, at}` avec `list` parmi `reserve`, `tomorrow`,
  `recurring` ; `reserve_order_modified`, `tomorrow_order_modified`.
- Les traces sont propres à une liste : un même identifiant passe de la
  journée à Demain et revient (`move_to_tomorrow`, `_enter_day`), et un
  item de réserve revient par son `source_id`.

**R2. Gestes**
- Toute méthode de `Session` qui crée ou change un élément reçoit `now`
  et pose `modified = now`. Tout retrait d'une liste pose une trace
  `at = now` dans la portée de cette liste.
- Un élément qui revient dans une liste où il a une trace prend un
  `modified` strictement postérieur à cette trace (au besoin la trace plus
  une microseconde), sinon il serait effacé par sa propre trace.
- Réordonner pose `order_modified = now` sur la liste, sans toucher aux
  éléments.

**R3. Fusion d'un élément**
- Même identifiant des deux côtés : le plus grand `modified` gagne ;
  égalité : le plus petit JSON canonique (clés triées, sans espaces)
  gagne. Fonction symétrique.
- Tâche du jour à égalité : JSON canonique sans son numéro, puis le plus
  grand numéro gagne. Amendé le 4 décembre 2026 : le renumérotage ne
  change pas `modified`, et comparer avec le numéro rendrait la fusion
  non idempotente (T2).
- Un élément est retiré si une trace de sa liste a `at >= modified`.
  Une trace dont l'élément a `modified > at` est effacée.
- Traces de même identifiant et même liste : on garde le plus grand `at`.

**R4. Ordre (D4)**
- Ordre de base : la version au plus grand `*_order_modified` ; égalité :
  la version dont la suite d'identifiants a le plus petit JSON canonique.
- Résultat : les éléments retenus dans l'ordre de base, puis ceux qu'elle
  ignore, dans l'ordre de l'autre version.
- Les récurrentes ne se réordonnent pas : sans date de réordonnancement,
  elles suivent toujours la règle d'égalité.

**R5. Journée**
- `counter` : le maximum des deux, et jamais inférieur au plus grand
  numéro plus un.
- Doublons de numéro (D5) : la tâche au plus petit couple
  `(modified, id)` garde son numéro ; les autres, dans l'ordre de ce
  couple, prennent `counter` puis `counter` est incrémenté. Ce
  renumérotage ne change pas `modified`.
- `locked` : celui du plus grand `locked_modified`.
- Journal `deletions` : union par `(id, deleted_at)`, moins les entrées
  dont la tâche est présente avec `modified > deleted_at` (suppression
  annulée ailleurs). Trié par `(deleted_at, id)`.

**R6. Passage du jour (D6)**
- Identifiants dérivés : `uuid5` avec un espace de noms fixe, écrit une
  fois dans le code et jamais changé, sur
  `"<date>:recurring:<id du modèle>"` et `"<date>:reserve:<id de la
  tâche>"`.
- `modified` dérivé : celui de la source (modèle, tâche renvoyée, tâche
  de Demain qui entre dans la journée), avec la règle R2 du retour.
- Traces dérivées, portée réserve, pour la nouvelle date : une par tâche
  rayée (`at = modified` de la tâche), par entrée du journal `deletions`
  (`at = deleted_at`) et par trace de `Day.removed` (même `at`) de la
  journée qui se termine.
- Ce que le passage du jour retire de Demain laisse une trace
  `at = modified` de l'élément.
- Passage vers une date donnée (celle de l'autre version), pas seulement
  vers la date de l'horloge.

**R7. Deux versions**
- Dates différentes : passer le jour sur la plus ancienne jusqu'à la date
  de l'autre, puis fusionner. La journée qui se termine devient une
  archive à écrire.
- Écrire une archive qui existe déjà : fusionner avec elle (R3 à R5).
- Purge des traces de niveau fichier : `at` antérieur de plus de 30 jours
  à la date de la journée fusionnée (jamais à l'horloge, règle 2).

**R8. Copie privée (D7)**
- Emplacement : `$XDG_STATE_HOME/rature/`, sinon `~/.local/state/rature/`.
  Vérifier dans la documentation Flatpak officielle le comportement de
  `XDG_STATE_HOME` dans le bac à sable, jamais de mémoire.
- Contenu : le chemin du dossier de données, la date d'écriture, les
  données écrites. Écriture atomique, droits `0o600`. Les données passent
  par les mêmes migrations que `data.json` à la lecture.
- Au démarrage : fusionner copie et fichier si même dossier et copie de
  moins de 30 jours, sinon ignorer la copie (une ligne de journal).
- Rejoindre un dossier : la copie privée repart de zéro.

**R9. `App` (D8)**
- `reread` : fichier changé → fusion mémoire et fichier ; si le résultat
  diffère du fichier, écriture immédiate (archives en attente d'abord,
  comme aujourd'hui) ; sinon rien.
- `_gesture` garde sa forme : relire (donc fusionner), appliquer, écrire.
  `GestureRefusedError` reste pour une cible qui n'existe plus.
- Comparaison « diffère » sur les données (`Store.to_dict`), pas sur les
  octets.

**R10. Relecture automatique (D9)**
- Dans `ui/` : une minuterie de 5 secondes qui appelle `App` ; aucune
  logique de fusion dans `ui/`.
- Tolérance : `DataFileUnreadableError` et `DataFileMissingError` ignorées
  en silence par la minuterie pendant 30 secondes, puis traitées comme
  aujourd'hui. Les relectures avant un geste et au retour du focus ne
  changent pas.

**R11. Journal technique**
- Une ligne `INFO` par fusion qui change quelque chose : nombres
  d'éléments ajoutés, retirés, remplacés, renumérotés. Jamais de texte de
  tâche (règle actuelle).

## Tests obligatoires

Au moins un test par décision, plus :

- **T1** symétrie : `merge(a, b) == merge(b, a)`, sur des paires aléatoires
  (module `random` avec graines fixes, aucune dépendance nouvelle).
- **T2** idempotence : `merge(a, a) == a` et
  `merge(merge(a, b), b) == merge(a, b)`.
- **T3** convergence : deux PC partent du même fichier, font chacun des
  gestes aléatoires, échangent ; après un aller-retour, fichiers égaux.
- **T4** le scénario Filen du 1er décembre : une tâche rayée sur le PC 1,
  le fichier écrasé par le PC 2 ; après fusion, la tâche est rayée.
- **T5** deux PC passent le même jour sur le même fichier : résultats
  identiques.
- **T6** la veille plus à jour l'emporte : une tâche rayée tard sur le
  PC 1 ne revient pas en réserve via le PC 2.
- **T7** suppression contre modification (D3) et retour d'un item de
  réserve par son `source_id`.
- **T8** doublons de numéro (D5), ordre des listes (D4).
- **T9** migration 4 → 5 sur un fichier v4 réaliste aux textes fictifs ;
  deux migrations du même fichier donnent le même résultat.
- **T10** copie privée : autre dossier, copie trop ancienne, fusion au
  démarrage.
- **T11** pas d'écriture quand la fusion égale le fichier.
- **T12** passage du jour autour de 04:00 et changement d'heure.
