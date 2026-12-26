# Spécification du produit

Source unique du comportement produit de Rature. Rien de ce qu'il contient
n'est recopié ailleurs : les autres documents y renvoient. Toute
contradiction entre ce fichier et un autre document se tranche en faveur de
ce fichier.

La numérotation est stable. Les références de la forme `SPECIFICATION.md
§2.7.1` pointent ici et ne doivent pas changer de numéro.

---

## 2. Spécification du produit

**C'est la section la plus importante du document.** Tout le reste est de la
technique. Ceci est le produit.

### 2.1 Les règles de la méthode

1. Les tâches sont dictées une par une, en vrac, sans ordre imposé
2. Chaque tâche est ajoutée à une liste numérotée, sans commentaire
3. La liste peut être figée. Une liste figée bloque l'ajout d'une tâche,
   le tirage depuis la réserve et le retour d'une tâche de Demain
   (§2.5). Rayer, dérayer, renommer, marquer ou
   retirer la priorité, supprimer et réordonner restent possibles. Figer arrête la composition de la journée,
   pas son déroulement
4. Rayer une tâche la barre et la remonte dans un bloc « Rayées », en haut
5. La liste complète reste visible en permanence : rayées en haut, en cours
   en dessous
6. Renommer, déplacer, réordonner : exécuté sans discussion
7. Aucun commentaire, aucune motivation, aucune question

### 2.2 La distinction qui ne doit jamais être perdue

**Rayer** : la tâche est barrée mais reste visible. C'est une trace de ce qui
a été fait.

**Supprimer** : la tâche disparaît sans laisser de trace consultable. Elle ne
réapparaît dans aucune liste, aucune archive affichée, aucun export. Ce n'est
pas un accomplissement, c'est un abandon.

Ces deux actions sont distinctes dans l'interface, portent des icônes
différentes, et ne doivent jamais être fusionnées ni confondues. C'est le
point le plus critique de toute la spécification.

**Journal de suppressions.** Le comptage des suppressions demandé en §2.6
suppose de garder une trace de ce que §2.2 fait disparaître. Arbitrage
retenu : le fichier d'archive conserve une entrée par suppression, contenant
l'identifiant, le numéro, l'origine, l'horodatage **et le texte de la
tâche**.

Ce que « sans trace » signifie exactement, et il faut être précis :

- La tâche disparaît de toutes les vues : jour, réserve, archives affichées,
  export. Elle n'est jamais réaffichée par l'application, ni comptée comme
  un accomplissement
- Le journal n'est jamais présenté à l'utilisateur. La fenêtre Statistiques
  en tire un nombre, jamais un contenu
- Le texte reste toutefois lisible pour qui ouvre le fichier d'archive à la
  main. La disparition est fonctionnelle, elle n'est pas une garantie de
  confidentialité, et le document ne prétend pas le contraire

Une suppression annulée (chantier 4) restaure la tâche à l'identique depuis
son entrée de journal, puis retire cette entrée.

### 2.3 Ce que l'interface ne doit jamais faire

Contraintes de conception, à opposer à toute proposition contraire.

- Pas de félicitations, pas de messages d'encouragement, pas d'émoticônes
- Pas de séries, de scores, de badges, d'objectifs, de barres de
  progression, aucune forme de ludification
- Aucun chiffre affiché spontanément dans la vue Jour, ni compteur, ni
  comparaison avec les jours précédents
- Pas de boîte de confirmation à la suppression. Une annulation possible
  après coup, jamais une question avant
- Pas de suggestion, pas de tri automatique, pas de priorisation implicite
- Une entrée cryptique ou en abrégé est enregistrée telle quelle. Ce n'est
  jamais à l'application de demander des précisions

L'application est un support, pas un coach. Toute fonctionnalité qui commente
le comportement de l'utilisateur est hors sujet.

### 2.4 Comportements attendus

- Ajouter une tâche puis la rayer immédiatement est un usage normal, c'est de
  la journalisation rétroactive, pas une erreur à corriger. Maj+Entrée dans
  la zone de saisie du jour le fait en un geste (§3.2)
- Le numéro d'une tâche est une étiquette attribuée à son entrée dans la
  journée : à l'ajout, au tirage depuis la réserve, au retour depuis Demain
  ou au passage du jour pour une tâche préparée ou un item de réserve
  programmé (§2.5). Une tâche de Demain
  n'a pas de numéro. Il ne change jamais, ni à la rature, ni à la suppression, ni au réordonnancement, ni au
  passage d'une tâche dans le bloc « Rayées »
- L'ordre d'affichage est indépendant du numéro. Une liste réordonnée peut
  très bien afficher 3, 1, 7. C'est voulu
- Un numéro libéré par une suppression n'est jamais réattribué dans la
  journée
- Rien n'est perdu au passage d'une journée à l'autre, liste préparée
  dans Demain comprise

### 2.5 Réserve et récurrentes

**Réserve** : liste mère, sans date par défaut (depuis le 16 décembre
2026, un item peut porter la date de son entrée dans la journée, voir
« Item programmé » ci-dessous). Tout ce qui traîne. On y puise le matin,
elle n'est jamais affichée mélangée à la liste du jour.

**Ordre de la réserve** : celui de la liste, sans tri. Un ajout, un renvoi
manuel et un retour au passage du jour vont en fin de réserve. Au passage
du jour, les tâches non faites y arrivent en deux groupes : d'abord celles
issues de la réserve (point 2 ci-dessous), puis celles créées dans le jour
(point 3), chaque groupe dans l'ordre de la liste du jour, réordonnancement
compris. L'utilisateur peut réordonner les items à la main (§3.3) ; rien
d'autre ne déplace un item. Ajouté au chantier 7.2.

**Tirage depuis la réserve** : c'est un déplacement, jamais une copie.
L'item quitte la réserve au moment du tirage. La tâche créée conserve dans
`source_id` l'identifiant de l'item d'origine. Si elle n'est pas faite, elle
retourne en réserve au passage du jour, par son `source_id`.

**Renvoi manuel en réserve** : l'inverse du tirage, à la demande, sans
attendre le passage du jour. C'est aussi un déplacement : la tâche quitte la
journée et rejoint la fin de la réserve. Ajouté au chantier 7.2.

- une tâche issue de la réserve y retourne comme au passage du jour (point 2
  ci-dessous) : même `id` d'item, même `created`, texte renommé compris
  (§2.7.1)
- une tâche créée dans le jour devient un item neuf, daté du jour de
  référence. Aucun dédoublonnage : le geste est explicite, comme un ajout
  manuel (§2.7.4)
- une tâche issue d'une récurrente ne peut pas être renvoyée. Le passage du
  jour l'abandonne (point 4), elle reviendra d'elle-même ; la renvoyer en
  ferait un doublon de son propre modèle
- une tâche rayée ne peut pas être renvoyée : elle est faite
- autorisé sur une liste figée. Figer arrête la composition de la journée,
  pas son déroulement (§2.1 point 3), et retirer une tâche reste possible,
  comme la supprimer

Le numéro de la tâche n'est jamais réattribué, le compteur ne recule pas
(§2.4). La tâche ne laisse aucune trace visible dans la journée (seule une trace de
retrait pour la fusion, §2.9) : elle n'est ni dans
l'archive, ni dans le journal de suppressions, donc absente des comptages de
§2.6, comme si elle n'avait jamais été tirée. Aucune annulation : le geste
inverse est le tirage.

**Item programmé** : un item de réserve peut porter la date à laquelle il
entre de lui-même dans la journée (`scheduled`, absente par défaut).
Ajouté le 16 décembre 2026 (U1 du cadrage du même jour, ADR 0012).

- **Ce n'est pas une échéance.** La date dit seulement quel matin l'item
  se tire tout seul. Rien ne signale un item « en retard », et aucune vue
  ne range les items par date : un item dont la date est passée est dans
  la journée, ou revenu en réserve sans date. C'est ce qui le distingue
  de l'agenda, toujours écarté ; l'ADR 0008 écartait aussi les items
  datés en réserve, que VertOurs a rouverts le 16 décembre 2026
  (ADR 0012). Une seule exception, jusqu'au passage du jour suivant : un
  item arrivé par la fusion après le passage du jour, avec une date déjà
  atteinte. Sa ligne affiche cette date comme une autre, sans rien de
  plus, et il entre dans la journée au passage suivant
- **Poser, changer, retirer la date** sont des gestes (§2.9). La date
  posée est toujours postérieure à la date de référence ; `core` refuse
  les autres. L'ordre de la réserve ne change pas : une date ne trie rien
- **Au passage du jour vers une date D**, chaque item daté de D ou
  d'avant quitte la réserve et entre dans la journée (point 6 bis
  ci-dessous), comme un tirage manuel : la tâche est d'origine réserve et
  garde l'item dans `source_id`. Non faite, elle retourne en réserve au
  passage du jour suivant, **sans date**
- **Jamais perdu** : un item dont la date passe pendant que Rature est
  fermé entre dans la première journée qui s'ouvre ensuite
- **Tirer l'item à la main**, ou le préparer pour Demain, avant sa date
  reste possible : c'est un geste explicite, la tâche prend le relais et
  la date part avec l'item. Un renvoi manuel ne rend jamais une date
- La date n'apparaît ni dans les statistiques (§2.6), ni dans la copie
  texte (§3.12), ni dans les archives : elle ne vit que sur l'item

**Priorité** : un seul niveau, une tâche du jour ou un item de réserve est
prioritaire ou ne l'est pas (`priority`, faux par défaut). C'est un
marqueur visuel, rien d'autre : il ne change **ni l'ordre d'affichage, ni
les numéros**, dans aucune vue. Ajouté au chantier 7.2.

La priorité suit la tâche partout, rien ne se perd :

- tirage depuis la réserve, renvoi manuel, retour au passage du jour
  (point 2 ci-dessous) : la priorité passe de l'item à la tâche et
  inversement, comme le texte renommé (§2.7.1)
- une tâche créée dans le jour qui part en réserve (renvoi manuel ou
  point 3) : l'item neuf garde sa priorité
- une tâche écartée comme doublon au passage du jour transmet sa priorité
  à l'item qui la remplace (§2.7.8)
- suppression puis annulation : la priorité est restaurée avec la tâche

Une tâche issue d'une récurrente peut être marquée, comme toute tâche du
jour ; elle est abandonnée au passage du jour avec sa priorité (point 4).
Les modèles récurrents n'ont pas de priorité. La priorité n'apparaît ni
dans les statistiques (§2.6), ni dans la copie texte (§3.12), ni dans la
fenêtre d'archives (§3.5) ; la donnée reste conservée dans les archives.

**Récurrentes** : modèles de tâches associés à des jours de la semaine, ou
depuis le 16 décembre 2026 à un jour du mois, injectés automatiquement au
passage à une nouvelle journée.

**Récurrente mensuelle** : ajoutée le 16 décembre 2026 (U2, ADR 0012). Un
modèle est hebdomadaire ou mensuel, jamais les deux. Mensuel, il porte un
jour du mois (`month_day`, de 1 à 31) et aucun jour de la semaine ; il est
dû ce jour-là, et le dernier jour d'un mois plus court (le 31 tombe le
30 avril, le 28 ou le 29 février). Un jour où Rature n'est pas ouvert, la
règle des autres récurrentes s'applique : seules celles de la date qui
s'ouvre sont injectées, l'occurrence manquée n'est pas rattrapée.

**Sauter une récurrente** : ajouté le 16 décembre 2026 (U3, ADR 0012). Un
modèle peut sauter une date précise (`skipped`, une liste de dates). Le
seul geste saute le lendemain de la date de référence, depuis Demain
(§3.16), et « Restore » retire ce saut. Ce lendemain est celui que la
ligne annonçait : un clic entre le changement de jour et le passage du
jour vise encore ce jour-là. Le saut est refusé pour une date que la
journée en mémoire a déjà atteinte, la tâche étant alors dans la liste.
Un modèle n'est pas injecté à une date qu'il saute ; rien d'autre ne
change, ni ses jours, ni sa parité, ni les fois suivantes. Le passage du
jour vers une date D retire de chaque modèle les sauts antérieurs à D.

**Pause** : ajoutée le 16 décembre 2026 (U4, ADR 0012). Un modèle peut
être mis en pause (`paused`), sans date de fin. En pause, il n'est ni
injecté, ni affiché dans Demain. La reprise ne change que cet état : les
jours, la cadence et le lundi d'une récurrente une semaine sur deux
restent tels quels, donc la parité ne bouge pas (§2.7.7).

**Récurrente une semaine sur deux** : un modèle peut ne valoir qu'une
semaine sur deux. Il porte alors, en plus de ses jours, le lundi d'une
semaine active (`every_other_week_from`). Absent (`null`), le modèle vaut
chaque semaine, comme avant. Un modèle est dû à la date D si le jour de D
fait partie de ses jours et, s'il est une semaine sur deux, si le nombre de
semaines entre ce lundi et le lundi de D est pair (§2.7.7). L'utilisateur ne
saisit jamais de date : il choisit « cette semaine » ou « la semaine
prochaine » comme semaine active, `core` en déduit le lundi à partir de la
date de référence. Ajouté au chantier 7, hors des cases prévues, sur
décision de VertOurs.

**Demain** : la liste préparée pour la prochaine journée qui démarrera.
Demain n'est pas une date : après plusieurs jours sans ouverture, la liste
préparée devient quand même la liste du jour qui s'ouvre (point 7
ci-dessous). Décision et alternatives écartées :
`docs/adr/0008-prepare-tomorrow.md`. Ajouté au chantier 7.3.

- **Une tâche préparée** porte un identifiant, un texte, une origine, la
  trace de son item de réserve (`source_id`, `source_created`) et sa
  priorité. Pas de numéro, pas de rature : on ne raye pas dans Demain.
  L'origine est celle du jour (`day`) pour une tâche ajoutée dans Demain,
  celle de la réserve pour un item tiré, jamais celle d'une récurrente
- **On y ajoute, renomme, réordonne, supprime, marque ou retire la
  priorité.** Un ajout va en fin de liste. Aucun dédoublonnage, nulle
  part : chaque entrée dans Demain est un geste explicite (§2.7.4)
- **Demain n'a pas de verrou**, et figer la journée ne la concerne pas
  (§2.1 point 3)
- **Supprimer dans Demain est définitif** (§2.7.9)

Trois gestes y font entrer une tâche, chacun en fin de liste. Le même
libellé, `Move to tomorrow`, les désigne depuis le jour et depuis la
réserve (§3.8).

- **Depuis la réserve** : un déplacement, comme le tirage vers le jour.
  L'item quitte la réserve, la tâche préparée garde son `id` dans
  `source_id`, sa date dans `source_created`, son texte et sa priorité.
  Autorisé sur une journée figée, qui ne concerne pas Demain
- **Depuis le jour** : décaler une tâche en cours. La tâche garde son
  `id`, son origine, `source_id`, `source_created` et sa priorité, et perd
  son numéro. Mêmes restrictions que le renvoi manuel en réserve : ni une
  tâche rayée, ni une tâche issue d'une récurrente. Autorisé sur une liste
  figée. Comme le renvoi, aucune trace visible dans la journée : ni archive, ni
  journal, numéro jamais réattribué, absente des comptages de §2.6
- **Ajout direct** dans la vue Demain (§3.16)

Deux gestes l'en font sortir avant le passage du jour :

- **Retour vers le jour** (`Move to today`) : la tâche entre dans la
  journée en fin de liste et reçoit le numéro suivant, comme un tirage. Elle
  garde son `id`, son origine, sa trace de réserve et sa priorité. Refusé
  sur une liste figée, comme le tirage. C'est le geste qui défait un
  décalage par erreur, faute d'annulation
- **Renvoi en réserve** : mêmes règles que le renvoi depuis le jour. Une
  tâche issue de la réserve y retourne sous son `id` d'item et sa date
  d'origine ; une tâche créée dans le jour ou dans Demain devient un item
  neuf, daté du jour de référence, sans dédoublonnage

Une tâche tirée de la réserve vers Demain qui n'est pas faite le lendemain
retourne en réserve au passage du jour suivant, par son `source_id`, comme
toute tâche tirée (point 2).

**Récurrentes affichées dans Demain** : celles qui sont dues à la date de
référence plus un jour, parité comprise (§2.7.7), dans l'ordre où le passage
du jour les injecterait. Une récurrente en pause n'y figure pas. Une
récurrente qui saute cette date y reste, marquée comme sautée. En lecture
seule, à une exception près depuis le 16 décembre 2026 : sauter le
lendemain, ou annuler ce saut (§3.16). À leur suite, dans l'ordre de la
réserve, les **items programmés** que le passage du jour ferait entrer
s'il avait lieu demain : ceux datés du lendemain de la date de référence,
ou d'avant. Aucune action sur eux depuis Demain. Limite acceptée : après plusieurs jours sans ouverture, le passage
du jour injecte les récurrentes de la date qui s'ouvre réellement, qui
peuvent différer de celles affichées la veille. L'affichage est une
indication, la règle reste les points 6 et 6 bis.

**Ce que Demain ne touche pas** : ni les statistiques (§2.6), ni la copie
texte (§3.12), ni les archives. La liste vit dans le fichier principal
seulement. Une tâche préparée n'apparaît dans une archive qu'une fois entrée
dans une journée.

**Format** : version 4. Le fichier principal gagne une clé `tomorrow`, liste
ordonnée de tâches préparées (`PreparedTask` : `id`, `text`, `origin`,
`source_id`, `source_created`, `priority`). La migration 3 → 4 ajoute
`"tomorrow": []` au fichier principal ; un fichier d'archive ne change que
de numéro de version. Testée sur des fichiers v3 principal et archive
fabriqués, et sur la chaîne depuis la version 1 (`CLAUDE.md` §4 règle 7).

**Format : version 5.** Ajouté au chantier 10 pour la fusion (§2.9,
ADR 0010). Chaque élément porte sa date de dernière modification,
`modified` (UTC, à la microseconde, ISO 8601 avec décalage) : tâche du
jour, tâche préparée, item de réserve, récurrente. La journée porte ses
traces de retrait (`removed`), la date de son dernier réordonnancement
(`order_modified`) et celle du dernier « figer / défiger »
(`locked_modified`). Le fichier principal porte aussi les traces de la
réserve, de Demain et des récurrentes, et les dates de réordonnancement
de la réserve et de Demain (`reserve_order_modified`,
`tomorrow_order_modified`). Les clés de la journée étant au premier niveau
du fichier principal, celui-ci n'a qu'une liste `removed` : chaque trace
`{id, list, at}` nomme sa liste, parmi `day`, `reserve`, `tomorrow`,
`recurring`. Un fichier d'archive porte les mêmes champs de journée, avec
les seules traces `day`. Une tâche supprimée du jour ne laisse pas de
trace dans `removed` : son entrée du journal de suppressions, datée
`deleted_at`, en tient lieu, et ne porte pas de `modified`. Les dates
d'ordre et de « figer » ne changent que si l'ordre ou l'état change
vraiment. Validé par VertOurs le 3 décembre 2026 (additif A8 de
`CADRAGE-FUSION.md`). La migration 4 → 5 donne à
chaque élément et à chaque date de liste le 1er janvier 1970 (UTC) et des
traces vides : deux appareils qui migrent le même fichier obtiennent
exactement le même résultat, et toute vraie modification l'emporte.
Sauvegarde avant migration inchangée (§2.7.10).

**Format : version 6.** Ajouté le 16 décembre 2026 (ADR 0012), une seule
montée pour U1 à U4. Chaque item de réserve gagne `scheduled` (une date,
ou `null`). Chaque récurrente gagne `month_day` (un entier de 1 à 31, ou
`null`), `skipped` (une liste de dates, triée, sans doublon) et `paused`
(un booléen). La migration 5 → 6 donne `null`, `null`, une liste vide et
`false`, sans toucher aucun `modified` : deux appareils qui migrent le
même fichier obtiennent le même résultat. Un fichier d'archive ne change
que de numéro de version. Invariants refusés par `core` au chargement
comme à la construction : un modèle qui n'est ni hebdomadaire ni mensuel,
ou les deux ; un `month_day` hors de 1 à 31 ; un modèle mensuel avec un
lundi de semaine active. Une liste `skipped` non triée ou avec un doublon
n'est pas refusée : `core` la range et l'écrit triée, sans doublon. Sauvegarde avant migration inchangée (§2.7.10).
**Tous les appareils passent à cette version le même jour**, compagnon
Android compris : une version antérieure refuse d'écrire ce fichier
(§2.9).

**Date de référence** : la date locale, jamais UTC. La bascule d'un jour à
l'autre a lieu à 04:00 heure locale. Une liste remplie à 01:00 appartient à
la journée de la veille. Au changement d'heure, la bascule suit l'heure
locale, sans compensation.

**Passage du jour**, déclenché à l'ouverture si la date de référence a
changé, et vérifié périodiquement tant que l'application reste ouverte :

1. La journée en cours est archivée telle quelle
2. Les tâches non faites issues de la réserve y retournent, identifiées par
   leur `source_id`
3. Les tâches non faites créées dans le jour partent en réserve, sans
   doublon de texte. La comparaison se fait après suppression des espaces de
   début et de fin, insensible à la casse, accents conservés
4. Les tâches non faites issues d'une récurrente sont abandonnées, elles
   reviendront d'elles-mêmes
5. Le compteur repart à 1, la liste est déverrouillée. Le journal de
   suppressions part avec l'archive, la nouvelle journée démarre avec un
   journal vide
6. Les récurrentes du jour sont injectées, sauf celles en pause et celles
   qui sautent cette date. Les sauts des dates passées sont retirés

   6 bis. Les items de réserve programmés pour cette date ou avant
   entrent dans la journée, dans l'ordre de la réserve, à la suite des
   récurrentes, comme un tirage manuel. Ajouté le 16 décembre 2026
7. Les tâches préparées dans Demain entrent dans la journée, dans leur
   ordre, à la suite des récurrentes et des items programmés, comme si elles avaient été dictées en
   début de journée. Elles reçoivent leurs numéros à ce moment-là et
   gardent leur `id`, leur origine, leur trace de réserve et leur priorité.
   Demain se vide. Ajouté au chantier 7.3

Si plusieurs jours se sont écoulés depuis la dernière ouverture, le passage
du jour ne s'exécute qu'une fois. La journée enregistrée est archivée sous sa
propre date. Les jours intermédiaires n'existent pas, ils ne sont ni
archivés, ni peuplés. Seules les récurrentes du jour courant sont injectées,
puis les items programmés dont la date est atteinte ou passée, puis la
liste préparée, une seule fois, dans la journée qui s'ouvre.

**Passage du jour déterministe.** Ajouté au chantier 10 (ADR 0010). Deux
appareils qui passent le même jour sur les mêmes données produisent les
mêmes éléments, pour que la fusion (§2.9) les reconnaisse :

- le passage ne lit aucune horloge : son résultat ne dépend que des
  données et de la date vers laquelle il passe
- une tâche issue d'une récurrente reçoit un identifiant calculé à partir
  de la date de la journée qui s'ouvre et du modèle ; une tâche du jour
  qui part en réserve comme item neuf (point 3), un identifiant calculé à
  partir de la date de la journée qui se termine et de la tâche. Deux
  appareils qui passent par des dates intermédiaires différentes
  obtiennent donc les mêmes identifiants. Les tâches issues de la réserve
  y retournent déjà sous leur `source_id`, les tâches préparées entrent
  dans la journée sous leur propre identifiant
- chaque élément ainsi créé ou déplacé prend la date de modification de sa
  source (modèle, tâche renvoyée, tâche préparée), avec la règle du retour
  (§2.9). La nouvelle journée a ses dates d'ordre et de « figer » au
  1er janvier 1970. Un item de réserve qui reçoit la priorité d'un doublon
  (§2.7.8) prend la plus récente des deux dates
- une tâche rayée, supprimée ou retirée de la journée qui se termine laisse
  dans la réserve la trace de l'item qu'elle aurait créé : son
  `source_id` pour une tâche tirée de la réserve, l'identifiant calculé
  pour une tâche née dans la journée. Sur l'autre appareil, qui ne l'a pas
  vue rayée, cet item disparaît à la fusion. La veille la plus à jour
  l'emporte. Pas de trace quand l'item est déjà dans la réserve avec une
  date au moins aussi récente : il y est revenu, rendu à la main ou
  modifié sur l'autre appareil. Une trace ainsi
  posée, plus récente qu'un item encore en réserve, le retire aussitôt,
  comme la fusion le ferait ; seule une fusion laisse un tel item. La
  trace d'une tâche retirée de la journée ne dit pas d'où venait la
  tâche ; cette origine est lue dans Demain si la tâche y est, sinon la
  tâche est traitée comme née dans la journée
- un item qui revient en réserve sous un identifiant déjà présent (après
  une fusion) reste un seul item : la règle de la fusion garde une
  version, à sa place
- ce que le passage du jour retire de Demain laisse une trace, et les
  traces de Demain posées pendant la journée qui se termine ou après
  deviennent des traces de la nouvelle journée : une tâche préparée
  supprimée ou renvoyée sur un appareil ne revient pas par le passage du
  jour de l'autre. Faute de fuseau dans les données, ce
  sont les traces datées au plus deux jours avant la journée qui se
  termine, en UTC ; la marge couvre tous les fuseaux
- le passage peut aller jusqu'à une date donnée, celle de l'autre version,
  et pas seulement celle de l'horloge
- depuis le format 6 (ADR 0012) : un item programmé qui entre dans la
  journée devient une tâche dont l'identifiant est calculé à partir de la
  date de la journée qui s'ouvre et de l'item ; elle prend la date de
  modification de l'item, qui laisse dans la réserve une trace à cette
  même date. Revenue en réserve au passage suivant, elle donne un item
  daté strictement après elle, que cette trace soit encore là ou non.
  Une récurrente due mais en pause, ou qui saute cette date,
  n'est pas injectée et laisse dans la nouvelle journée la trace de la
  tâche qu'elle aurait créée, datée de la modification du modèle : sur un
  appareil qui n'avait pas encore reçu la pause ou le saut, la tâche
  injectée disparaît à la fusion, et une récurrente reprise ou restaurée
  ailleurs, plus récente que la trace, reste. Ces traces ne deviennent
  pas des traces de réserve au passage suivant : le passage reconnaît
  l'identifiant que chaque modèle présent donnerait à sa tâche de la
  journée qui se termine. Le retrait des sauts passés ne change aucune
  date de modification

**Une tâche tirée d'un item programmé s'efface devant son item.** Ajouté
le 16 décembre 2026 (ADR 0012), seule règle que le format 6 ajoute à la
fusion (§2.9). Un appareil qui passe le jour sur des données qu'il n'a pas
rafraîchies tire une tâche d'un item que l'autre appareil a déjà traité :
entré à sa date puis rayé, supprimé, rendu à la réserve, tiré à la main,
ou débarrassé de sa date. À la fusion, une tâche du jour non rayée, tirée
d'un item programmé par le passage vers cette journée, quitte la journée
quand la réserve fusionnée contient son item dans une version modifiée
après elle, ou une trace de cet item postérieure à elle. Elle laisse une
trace dans la journée. Une tâche rayée ne s'efface jamais, une tâche
modifiée après l'item non plus. Un retrait de date se propage donc aussi
bien qu'un ajout, et un item fait la veille ne revient pas.

Pour qu'un appareil ne défasse pas ses propres gestes à sa fusion
suivante : un geste sur une telle tâche (rayer, dérayer, renommer,
marquer, annuler sa suppression, la ramener de Demain) la date après
tout ce que la réserve contient sur son item, quelle que soit l'horloge
de l'appareil. Toute autre tâche reste datée par l'horloge.

**Item aux deux endroits.** Après une fusion, un item peut être à la fois
en réserve et dans la journée, sous la forme de cette tâche : elle a été
modifiée sur l'appareil en retard après que l'item l'a été ailleurs. Un
geste sur la copie en réserve (renommer, marquer, dater, tirer, préparer
pour Demain) est alors le dernier geste sur l'item et l'emporte en
entier : la tâche plus ancienne et non rayée quitte la journée tout de
suite, comme la fusion le ferait, et ce qui avait été changé sur elle est
perdu, comme pour un élément modifié sur deux appareils. **Supprimer** la
copie en réserve fait exception : la tâche reste dans la journée, et
retournera en réserve au passage du jour si elle n'est pas faite.
Supprimer ce qui ressemble à un doublon ne doit jamais retirer les deux,
il ne resterait rien de l'item et rien à annuler. Dans l'autre sens, rien
ne change : supprimer la tâche détruit l'item dont elle vient (§2.7.3).

Limites acceptées du format 6 : les traces vivent 30 jours (§2.9), donc
un appareil qui passe le jour sur des données vieilles de plus de
30 jours peut ramener un item programmé rayé ou supprimé ailleurs, comme
tout élément retiré depuis aussi longtemps. Une tâche non faite du jour
dont le texte est celui d'un item programmé est écartée comme doublon au
passage du jour (§2.7.8), et revient à la date de l'item.

Limites acceptées : le dédoublonnage du point 3 (§2.7.8) compare avec la
réserve de chaque appareil. Un doublon en réserve reste possible,
rarement. Une tâche tirée de la réserve, passée dans Demain
et supprimée là ne laisse pas de trace sur son item, que le passage du
jour de l'autre appareil peut rendre à la réserve. Deux appareils passés
par des dates intermédiaires différentes donnent le même identifiant à un
item neuf de réserve, mais peuvent différer sur sa date `created`, que la
fusion départage de la même façon sur les deux.

Aucune donnée n'est perdue lors d'un passage de jour, liste préparée
comprise. C'est cette garantie
qui autorise à le déclencher sans demander confirmation. Une tâche supprimée
fait exception : la suppression est un abandon volontaire, elle ne revient
donc pas en réserve, y compris si la tâche en était issue. Depuis la
fusion, une tâche rayée fait de même : sur l'autre appareil, l'item de
réserve qu'elle serait devenue disparaît (voir ci-dessus).

**Écriture différée.** Ajouté au chantier 10 (ADR 0009). Le passage du jour n'est jamais écrit seul. Il s'applique en mémoire, à l'ouverture comme à la
vérification périodique, et s'écrit avec le premier geste de l'utilisateur,
ou, depuis la fusion, avec la première fusion qui a quelque chose à écrire
(§2.9). Le geste est défini en §2.9 ; il relit le fichier avant
d'écrire. L'archive de la
journée écoulée et le fichier principal s'écrivent à ce moment-là, dans cet
ordre. Une application restée ouverte plusieurs nuits sans geste a passé le
jour plusieurs fois en mémoire : toutes les journées écoulées attendent, et
s'écrivent de la plus ancienne à la plus récente, avant le fichier principal.
Avant la fusion, un fichier relu qui avait déjà passé le jour sur un autre
appareil ne laissait que le geste à rejouer, et un fichier qui ne l'avait
pas passé le recevait à la place de la copie en mémoire. Depuis la fusion (§2.9, ADR 0010), le fichier relu et la mémoire se
fusionnent : la version la plus ancienne passe d'abord le jour jusqu'à la
date de l'autre, puis les deux fusionnent. Le passage du jour peut donc
aussi s'écrire avec la première fusion qui a quelque chose à écrire, sans
attendre un geste. C'est sans danger : il est déterministe.

Motif : un portable qui sort de veille passerait le jour avant que l'outil
de synchronisation ait livré le fichier du matin, et les tâches du matin
partiraient en conflit à chaque réveil. La règle vaut aussi sans
synchronisation : elle ne coûte rien en local, sauf que la journée écoulée
n'apparaît dans les archives, les statistiques et l'export qu'après le
premier geste du jour. Accepté.

Il n'existe aucun moyen de forcer un passage du jour dont la date de
référence n'a pas encore avancé. Une bascule anticipée archiverait la
journée en cours sous une date que la bascule suivante réécrirait, ce qui
contredirait la garantie ci-dessus.

### 2.6 Statistiques

Une fenêtre Statistiques existe, ouverte volontairement par l'utilisateur
depuis le menu. Elle est en lecture seule et porte sur les archives.

**Autorisé** : nombres bruts par jour et par période. Tâches ajoutées,
rayées, supprimées, renvoyées en réserve. Une répartition dans le temps.

Demain n'est jamais compté. Une tâche préparée n'est comptée qu'une fois
entrée dans une journée, comme ajoutée ce jour-là. Une tâche décalée du jour
vers Demain n'y laisse aucune trace, comme un renvoi en réserve. Ajouté au
chantier 7.3.

Les trois premiers comptages se déduisent des tâches archivées. Les
suppressions se comptent à partir du journal décrit en §2.2. Ce journal
contient le texte des tâches supprimées, mais la fenêtre Statistiques
n'affiche qu'un nombre. Ne jamais y exposer le contenu, sous aucune forme,
y compris un aperçu ou une recherche.

**Interdit** : toute appréciation de ces nombres. Pas de moyenne présentée
comme un objectif, pas de tendance commentée, pas de série de jours
consécutifs, pas de couleur qui distingue un bon jour d'un mauvais, pas de
notification.

La différence n'est pas la donnée, c'est qui déclenche l'affichage. Un
chiffre que l'utilisateur va chercher est une consultation. Le même chiffre
poussé vers lui devient un commentaire sur son comportement, ce que §2.3
interdit.

### 2.7 Cas tranchés

Cas limites soulevés à la relecture du cadrage et tranchés le 25 août 2026.
Ils ne sont pas des détails d'implémentation : chacun décide d'un
comportement observable. Ne pas les rouvrir sans demande explicite.

**2.7.1 Renommage d'une tâche tirée de la réserve**

Une tâche tirée de la réserve puis renommée dans la journée retourne en
réserve avec son **texte renommé**, pas son texte d'origine.

Le renommage est une correction assumée par l'utilisateur, pas un accident.
Il n'y a aucune raison de lui réimposer une formulation qu'il vient de
rejeter. L'item de réserve est retrouvé par son `source_id`, puis son texte
est écrasé par celui de la tâche.

Conséquence : le texte d'un item de réserve n'est pas immuable. Seul son `id`
l'est.

**2.7.2 Récurrente sans jour sélectionné**

`weekdays` ne peut jamais être vide. Une récurrente porte toujours la liste
explicite de ses jours. « Tous les jours » s'écrit `[0, 1, 2, 3, 4, 5, 6]`.

L'interface interdit de valider une récurrente sans aucun jour coché. La
couche `core/` refuse une liste vide et lève une erreur.

Depuis le 16 décembre 2026 (§2.5, ADR 0012), la règle vaut pour une
récurrente hebdomadaire. Une récurrente mensuelle porte un jour du mois
et une liste de jours vide ; `core` refuse un modèle sans jours ni jour
du mois, comme un modèle qui aurait les deux. Le motif ci-dessous tient
toujours : aucun état d'un modèle ne signifie « tous les jours » par
accident. Pour arrêter une récurrente sans la supprimer, il y a la pause.

Motif : une liste vide interprétée comme « tous les jours » produit exactement
l'inverse de ce que l'utilisateur croit faire en décochant tout. Le cas le
plus probable est une désactivation qui déclenche la récurrente sept jours
sur sept.

**2.7.3 Suppression d'une tâche issue de la réserve**

Le tirage depuis la réserve est un déplacement. Supprimer la tâche du jour
qui en résulte détruit donc définitivement l'item de réserve d'origine. Il ne
revient pas, ni au passage du jour, ni autrement.

C'est cohérent avec §2.2 : supprimer est un abandon volontaire. Le
comportement est conservé tel quel, sans confirmation, conformément à §2.3.

La récupération passe par l'annulation de la dernière suppression
(chantier 4), qui restaure la tâche dans la journée. L'item repart alors en
réserve au passage du jour suivant s'il n'a pas été rayé, par le mécanisme
normal.

**2.7.4 Doublons dans la réserve**

Le passage du jour n'envoie pas en réserve une tâche dont le texte y figure
déjà (§2.5 point 3). Cette contrainte ne s'applique **qu'au passage du jour**.

Un ajout manuel en réserve n'est jamais dédoublonné. L'utilisateur peut y
inscrire deux fois le même texte s'il le souhaite. C'est volontaire : deux
entrées identiques peuvent désigner deux choses différentes, et §2.3 interdit
à l'application de demander des précisions.

**2.7.5 Nom du fichier d'archive**

Le fichier d'archive porte la date du jour archivé, c'est à dire la valeur du
champ `date` de la journée, au format `AAAA-MM-JJ`.

Ce n'est **jamais** la date système au moment de l'archivage. Le passage du
jour a lieu après la bascule, donc au moment où il s'exécute la date système
désigne déjà le jour suivant.

Conséquence directe de la bascule de 04:00 décrite en §2.5 : une liste
remplie à 01:00 appartient à la journée de la veille et son archive porte la
date de la veille.

**2.7.6 Horodatages**

Tout horodatage stocké porte son décalage horaire :
`2026-08-24T14:32:07+02:00`. Cela concerne `done_at` sur les tâches et
`deleted_at` dans le journal `deletions`.

Sans décalage, deux horodatages identiques désignent deux instants différents
lors du passage à l'heure d'hiver, et la fenêtre Statistiques compte faux une
nuit par an.

Le champ `created` des items de réserve reste une date simple, sans heure. Il
n'est pas concerné.

**2.7.7 Parité d'une récurrente une semaine sur deux**

Ajouté le 12 octobre 2026. La parité se compte en semaines écoulées depuis
le lundi stocké dans `every_other_week_from`, jamais par le numéro de
semaine ISO.

Une année ISO compte parfois 53 semaines : 2026 en compte 53. Les semaines
53 de 2026 et 1 de 2027 se suivent et sont toutes deux impaires. Une parité
ISO injecterait la même récurrente deux semaines de suite, puis l'oublierait
deux semaines de suite pour l'autre groupe. Le compte depuis un lundi fixe
ne connaît pas l'année et alterne sans exception.

Conséquences :

- `core` refuse un `every_other_week_from` qui n'est pas un lundi
- le lundi est calculé dans `core`, à partir de la date de référence
  (bascule 04:00, §2.5), jamais dans l'interface. Un dimanche à 02:00
  appartient encore à la semaine qui finit
- modifier le seul texte ou les seuls jours d'une récurrente ne décale pas
  ses semaines. Choisir de nouveau la semaine déjà active n'y change rien
  non plus : le lundi stocké est conservé
- une modification n'a jamais d'effet rétroactif sur la journée en cours :
  l'injection n'a lieu qu'au passage du jour, comme pour toute récurrente
- si plusieurs jours se sont écoulés, seules les récurrentes dues à la date
  de référence sont injectées (§2.5), la parité ne change rien à cette règle

Le choix transmis par l'interface a trois valeurs explicites, une par état
du formulaire : chaque semaine (case décochée), une semaine sur deux active
cette semaine, une semaine sur deux active la semaine prochaine. Repasser
une récurrente en hebdomadaire est donc possible : son
`every_other_week_from` redevient `null`. Depuis le 16 décembre 2026, une
quatrième valeur désigne la cadence mensuelle (§2.5), qui n'a ni jours de
la semaine ni parité : `every_other_week_from` y est toujours `null`.

**Limite acceptée** : un formulaire laissé ouvert pendant la bascule du
lundi 04:00 interprète le choix avec la nouvelle semaine. « This week »
désigne alors la semaine qui vient de commencer. Aucun code ne le corrige :
le cas demande de garder le formulaire ouvert pendant la nuit du dimanche
au lundi, et le sous-titre de la ligne montre le résultat dès
l'enregistrement.

**2.7.8 Priorité d'une tâche écartée comme doublon**

Ajouté le 12 octobre 2026, au chantier 7.2. Au passage du jour, une tâche
non faite créée dans le jour n'entre pas en réserve si son texte y figure
déjà (§2.5 point 3). Si cette tâche écartée était prioritaire, **l'item
existant devient prioritaire**. Un item déjà prioritaire le reste : le
doublon ne retire jamais une priorité.

L'item existant est celui que la comparaison de §2.5 point 3 a trouvé,
qu'il soit en réserve depuis longtemps, revenu au point 2 ou ajouté au même
passage du jour par une autre tâche du jour au texte identique.

Motif : la priorité est une information que l'utilisateur a posée. Écarter
le doublon sans la reporter la perdrait silencieusement, ce qui contredit la
garantie « aucune donnée n'est perdue » de §2.5.

**2.7.9 Suppression dans Demain**

Ajouté le 12 octobre 2026, au chantier 7.3. Supprimer une tâche de Demain
est **définitif** : aucune entrée de journal, aucune annulation.

Le journal de suppressions appartient à la journée (§2.2, ADR 0005) : il
part avec son archive et ne sert qu'au comptage de §2.6, qui ne voit pas
Demain. Y inscrire une tâche qui n'a jamais été dans une journée fausserait
ce comptage, et l'annulation de §3.2 restaure dans la journée, pas dans
Demain.

Comme en §2.7.3, supprimer une tâche préparée tirée de la réserve détruit
définitivement l'item d'origine. La protection reste celle de §3.2 : la
suppression est une entrée de menu, jamais un bouton de ligne, et §2.3
interdit la confirmation.

**2.7.10 Sauvegarde avant migration**

Ajouté le 30 octobre 2026, au chantier 9. Quand le chargement du fichier
principal applique au moins une migration, une copie du fichier d'origine
est faite avant toute écriture du fichier principal.

- **Nom** : `data.json.v<N>.bak`, dans le dossier de données, où `<N>` est
  la version **lue sur le disque**, avant migration. Un fichier en version 4
  migré vers 5 laisse `data.json.v4.bak`.
- **Contenu** : copie octet pour octet du fichier tel qu'il était sur le
  disque, jamais une réécriture du contenu chargé. Mêmes permissions que le
  fichier principal (`0o600`, ADR 0003, addendum).
- **Une seule fois** : tant que le fichier principal n'a pas été réécrit, il
  reste dans son ancienne version et chaque lancement le migre de nouveau en
  mémoire. Si `data.json.v<N>.bak` existe déjà, il n'est ni écrasé ni
  doublé : la sauvegarde la plus ancienne est la vraie copie d'origine.
- **Jamais supprimée** par l'application. Elle reste à la charge de
  l'utilisateur, comme les fichiers mis de côté (§3.6).
- **Stockage sans lien physique** (ajouté le 6 décembre 2026, ADR 0009,
  addendum du même jour) : la copie prend son nom par un lien physique, qui
  ne remplace jamais un fichier. Là où le stockage le refuse, comme l'a
  fait un dossier synchronisé atteint par le portail au premier lancement
  de la `2.4.0`, et comme le fait le stockage partagé d'Android (ADR 0011,
  addendum), le fichier est créé par une création exclusive, qui ne
  remplace jamais un fichier non plus, et son contenu est écrit par ce
  même descripteur. Un fichier existant n'est donc jamais écrasé, et la
  copie reste octet pour octet. Ce qui est perdu sur un tel stockage : le
  contenu n'apparaît plus d'un seul coup. Un arrêt brutal avant la fin de
  l'écriture laisse une sauvegarde tronquée, que le lancement suivant
  prend pour l'originale et ne remplace pas ; `data.json` est alors encore
  l'original intact, jusqu'à la première modification qui le réécrit dans
  le nouveau format. Aucune tâche n'est perdue, seulement la copie de
  sûreté.
- **Échec de la copie** : aucune donnée migrée n'est écrite sans
  sauvegarde. L'échec remonte de `App.open` comme une `OSError` au
  démarrage et suit le traitement de §3.6.
- **Rien dans l'interface** : ni bannière ni message. La sauvegarde est
  journalisée au niveau `INFO`, avec son chemin et jamais son contenu.
- **Archives** : un fichier d'archive est migré en mémoire à la lecture.
  Avant la fusion, il n'était jamais réécrit ensuite et restait sur le
  disque dans sa version d'origine. Depuis la fusion (ADR 0010), une
  archive qui existe déjà peut être réécrite, fusionnée : si elle est
  d'un format plus ancien, elle reçoit d'abord la même sauvegarde
  qu'avant une migration (additif A5 de `CADRAGE-FUSION.md`).

Motif : une migration ratée détruit des données (`CLAUDE.md` §4 règle 7).
Jusqu'ici, la sauvegarde avant une mise à jour dépendait de l'utilisateur ;
elle devient automatique.

### 2.9 Synchronisation entre appareils

Ajoutée au chantier 10, décisions dans l'ADR 0009, fusion dans
l'ADR 0010. Le numéro §2.8 n'est
pas réutilisé : il désignait la boîte de dépôt, retirée, et l'ADR 0007 le
cite encore.

Plusieurs appareils partagent le même dossier de données, synchronisé par
un outil extérieur qui copie des fichiers entiers. Rature est conçue pour
tout outil de ce genre, testée et documentée avec Syncthing et pCloud.
Certains outils, comme Filen, ne créent aucune copie de conflit : la
version la plus récente écrase l'autre. C'est pourquoi Rature fusionne
(ci-dessous, ADR 0010).
pCloud s'utilise avec sa fonction Sync, qui synchronise un dossier local,
jamais par son lecteur virtuel `~/pCloudDrive`. Rature ne synchronise rien
elle-même : pas de réseau, pas de compte, pas de
serveur.

**Pas de mode synchronisé.** Les règles de cette section s'appliquent
toujours, qu'un dossier soit synchronisé ou non. Aucun réglage ne les
active.

**Geste.** Toute action qui modifie les données : ajouter, rayer, dérayer,
renommer, marquer, supprimer, annuler une suppression, réordonner, figer,
tirer, renvoyer, décaler, éditer une récurrente, programmer un item de
réserve ou retirer sa date, sauter une récurrente ou annuler ce saut, la
mettre en pause ou la reprendre. Ni la navigation, ni la
copie en texte, ni les archives, ni les statistiques ne sont des gestes :
elles n'écrivent rien. « Premier geste » en §2.5 désigne le premier geste
au sens de cette définition.

**Le dossier.** Par défaut, le dossier de données habituel. L'utilisateur
peut en choisir un autre (§3.17). Le dossier choisi contient tout :
`data.json`, `archive/`, les sauvegardes de §2.7.10. Rien de propre à un
appareil n'y vit : le choix du dossier et l'état de la fenêtre restent
dans les réglages de l'appareil. Rature ne change jamais les droits du
dossier choisi, seulement ceux de ses propres fichiers.

**Relire avant d'écrire.** Avant chaque écriture, Rature relit
`data.json`. Si son empreinte a changé depuis la dernière lecture, les
données fraîches sont fusionnées avec celles en mémoire (ci-dessous) et le
geste est rejoué sur le résultat, une fois. L'empreinte est le SHA-256 du contenu, jamais la date de
modification, que l'outil de synchronisation recopie depuis l'appareil
d'origine. Elle est mise à jour après chaque écriture de Rature.

Si l'empreinte n'a pas changé, rien ne bouge en mémoire, passage du jour
dû compris : le geste s'applique à la journée affichée, et la minuterie ou
le retour du focus (§3.1) passe le jour. Seul un fichier changé vaut un
chargement.

Une relecture vaut un chargement, avant un geste comme au retour du focus
(§3.1) : si les données relues portent une date dépassée, le passage du
jour s'applique en mémoire sur elles (§2.5), après l'écriture éventuelle
de la fusion (ci-dessous), et s'écrit avec l'écriture suivante : le geste,
ou une fusion suivante qui a quelque chose à écrire. Sans cela,
un portable qui a passé le jour à la sortie de veille afficherait la
journée d'hier dès que l'autre appareil livre son fichier de la veille.

**Fusion.** Ajoutée le 3 décembre 2026 (ADR 0010, qui donne les règles
précises). Chaque appareil garde ses changements. Quand le fichier a changé
ailleurs, Rature le fusionne avec sa mémoire, élément par élément : tâche
du jour, tâche préparée, item de réserve, récurrente.

- **L'élément entier** : la version modifiée le plus récemment gagne en
  entier, comme une entrée KeePass. Égalité parfaite : un départage fixe,
  le même sur les deux appareils
- **Les champs du format 6** (date d'un item, jour du mois, sauts et
  pause d'une récurrente, §2.5) suivent la même règle : ils voyagent avec
  leur élément, et la version modifiée le plus récemment gagne en entier.
  Aucun champ ne se fusionne seul ; les listes de sauts de deux versions
  ne s'additionnent jamais. Une date retirée, un saut annulé, une pause
  levée sont des modifications comme les autres et l'emportent sur une
  version plus ancienne qui les porte encore (ADR 0012). Comme pour tout
  élément, un autre geste plus récent sur le même élément, fait sans
  avoir reçu le retrait, le fait revenir : c'est la limite connue
  ci-dessous
- **Une tâche tirée d'un item programmé** par le passage du jour s'efface
  devant une version plus récente de cet item, ou une trace plus récente
  de cet item, dans la réserve fusionnée (§2.5, ADR 0012). C'est la seule
  règle qui relie deux listes
- **Les retraits laissent une trace** : quand un élément quitte une liste
  (supprimé, tiré, renvoyé, décalé, passage du jour), Rature garde son
  identifiant, sa liste et la date. À la fusion, un élément ne survit à sa
  trace que s'il a été modifié après. Les traces de la réserve, de Demain
  et des récurrentes sont gardées 30 jours, comptés depuis la date de la
  journée écrite, jamais depuis l'horloge, et purgées à chaque écriture,
  pas seulement à la fusion (additif A9 de `CADRAGE-FUSION.md`) ; celles
  de la journée partent avec son archive. Le journal des suppressions
  (§2.6, ADR 0005) ne change pas. Limite : un élément modifié sur un
  appareil pendant qu'il est déplacé sur l'autre peut se retrouver aux
  deux endroits ; le déplacer ensuite là où est l'autre version n'en garde
  qu'une, la plus récente
- **L'ordre** : celui de la version réordonnée le plus récemment ; les
  éléments qu'elle ne connaît pas s'ajoutent à la fin, dans l'ordre de
  l'autre version
- **Les numéros** : deux tâches ajoutées en même temps sur les deux
  appareils peuvent avoir le même numéro. La tâche modifiée la première le
  garde, l'autre prend le suivant libre. Un numéro n'est jamais réutilisé
  (§2.4)
- **Figer** : l'état figé ou non le plus récent gagne ; à égalité, non
  figée, sauf si les deux versions le sont
- **Deux dates différentes** : la version la plus ancienne passe d'abord
  le jour jusqu'à la date de l'autre (§2.5), puis les deux fusionnent.
  Une archive qui existe déjà se fusionne au lieu d'être écrasée. Une
  archive existante illisible est renommée en
  `AAAA-MM-JJ.json.unreadable.bak` (puis `-2`,
  `-3`), jamais écrasée, et la journée s'écrit à sa place ; de même pour
  une archive dont le contenu porte une autre date que son nom.
  Une archive d'une version plus récente arrête
  l'écriture, comme `data.json` (« Deux versions », ci-dessous)

La fusion ne dépend que des données, jamais de l'appareil ni du moment où
elle tourne : deux appareils qui fusionnent les mêmes versions obtiennent
le même résultat.

**Quand la fusion écrit.** À chaque relecture, si le fichier a changé,
Rature fusionne avec sa mémoire. Si le résultat diffère du fichier, il
l'écrit tout de suite, sans attendre un geste, démarrage compris, archives
en attente d'abord. S'il est identique, il n'écrit rien : pas
d'aller-retour sans fin entre deux appareils ouverts. Une ligne au journal,
au niveau `INFO`, par fusion qui change quelque chose : nombres d'éléments
ajoutés, retirés, remplacés, renumérotés, jamais de texte de tâche ; une
fusion qui ne fait que réordonner ou figer y figure avec des zéros. Une
date du fichier en avance de plus de 5 minutes sur l'horloge de l'appareil
ajoute un avertissement au journal.

Une écriture de fusion qui échoue hors d'un geste (démarrage, retour du
focus, relecture automatique) relève de la situation 3 de §3.6 : données
fusionnées gardées en mémoire, bannière d'échec, nouvel essai à la
relecture suivante, même sur un fichier inchangé. Au démarrage,
l'application s'ouvre quand même, bannière affichée. Une fusion égale au
fichier n'écrit jamais rien, même après un échec ; sans archive en
attente, elle met fin à l'échec côté `App` : plus rien n'existe qu'en
mémoire. La bannière, elle, ne disparaît qu'à l'écriture réussie d'un
geste. Un passage du jour dû au moment même de la fusion s'applique
après l'écriture de celle-ci et attend l'écriture suivante.

**Copie privée.** Après chaque écriture réussie, Rature garde une copie de
ce qu'il a écrit hors du dossier synchronisé, dans son dossier d'état,
propre à l'appareil. Au démarrage, il la fusionne avec `data.json` : un
changement écrasé par l'outil de synchronisation pendant que Rature était
fermé revient. La copie est ignorée si elle concerne un autre dossier de
données ou si elle a plus de 30 jours ; rejoindre un dossier la fait
repartir de zéro. Les archives n'ont pas de copie privée.

- Emplacement : `private-copy.json` dans `$XDG_STATE_HOME/rature/`, sinon
  `~/.local/state/rature/`. Sous Flatpak (1.13 et suivants),
  `XDG_STATE_HOME` vaut toujours `~/.var/app/<app-id>/.local/state`
  (documentation Flatpak officielle, vérifiée le 3 décembre 2026)
- Contenu : le chemin du dossier de données, la date d'écriture, les
  données écrites. Écriture atomique, droits `0o600`, dossier `0o700`.
  À la lecture, les données passent par les mêmes migrations que
  `data.json`
- « Plus de 30 jours » se compte de la date d'écriture de la copie à la
  date de la journée du fichier, comme la purge des traces, jamais à
  l'horloge (règle 2)
- La copie se fusionne avec un fichier qui se charge, ou avec la journée
  qu'écrit « Start Empty » (§3.6), aux mêmes conditions : même dossier,
  30 jours au plus avant la date de cette journée. Ce que l'appareil a
  écrit en dernier revient donc tout de suite, au lieu d'être remplacé
  par la journée vide (décision du 11 décembre 2026, ADR 0010). Rien ne
  s'ouvre depuis la copie seule, sans confirmation : un fichier disparu
  ou illisible reste un message bloquant. « Save This Device's Data »
  écrit la mémoire, qui contient déjà ce que contient la copie
- Une copie illisible, ou d'une version plus récente, est ignorée avec un
  avertissement au journal. Une copie qui ne peut pas s'écrire est
  journalisée, sans bannière : `data.json` est écrit, seul le filet du
  prochain démarrage manque

**Rejeu refusé.** Si le geste ne s'applique plus aux données fraîches
(sa cible n'existe plus, ou les règles métier le refusent), il est
abandonné : le geste n'est pas écrit, les données fusionnées s'affichent, et un
toast dit que la tâche a changé sur un autre appareil (§3.17). Ce n'est
ni un conflit ni une erreur : la cible a pu être supprimée ou déplacée
ailleurs. Chaque geste vise sa cible par identifiant, jamais par position.
Depuis le passage du jour déterministe (§2.5), deux appareils qui passent
le même jour donnent les mêmes identifiants aux éléments créés : le
passage du jour ne provoque plus de refus à lui seul.

**Conflits.** Quand deux appareils modifient le fichier sans se voir,
l'outil de synchronisation garde les deux versions et crée une copie de
conflit. Rature reconnaît celles de Syncthing (`*.sync-conflict-*`) et
celles de pCloud (noms qui contiennent `conflicted`, vus sous les formes
`data.json.conflicted` et `data [conflicted].json`), à côté de `data.json` et dans `archive/`, et le signale par un bandeau tant
qu'une telle copie existe (§3.17). Rature fusionne `data.json`, jamais
les copies de conflit : pas de résolution dans l'application, et Rature
ne supprime jamais une copie de conflit. Dans
`archive/`, seuls les noms `AAAA-MM-JJ.json` exacts sont lus comme des
journées (§2.7.5).

**Limites connues**, acceptées :

- la même tâche modifiée sur les deux appareils (renommée ici, rayée
  là) : seule la modification la plus récente reste
- un élément modifié sur un appareil pendant qu'il est déplacé sur
  l'autre peut se retrouver aux deux endroits : un doublon vaut mieux
  qu'une modification perdue
- la même liste réordonnée sur les deux appareils : le réordonnancement
  le plus récent gagne
- une tâche peut changer de numéro, une fois, juste après une fusion
- tout repose sur l'horloge des appareils, réglée automatiquement
  d'habitude. Rature note dans son journal une date venue du futur de plus
  de 5 minutes
- deux appareils qui archivent la même journée avant d'avoir reçu
  l'archive de l'autre : l'outil de synchronisation n'en garde qu'une, et
  ce que seul l'autre appareil avait rayé ou ajouté ce jour-là manque
  dans l'historique. `data.json` ne perd rien. La fenêtre va du passage
  du jour de chaque appareil à la livraison des archives. Limite acceptée
  par VertOurs pour `2.4.0` le 4 décembre 2026 (piste dans la ROADMAP)
- une livraison qui arrive entre la relecture et l'écriture est écrasée.
  Fenêtre de quelques millisecondes ; l'appareil qui l'a écrite garde ses
  changements en mémoire et dans sa copie privée, et les réécrit à sa
  relecture suivante
- un geste dont l'écriture a échoué n'existe qu'en mémoire (§3.6,
  situation 3). Une relecture qui trouve ensuite un fichier changé le
  fusionne avec les données fraîches au lieu de le perdre. La bannière
  d'échec disparaît à l'écriture réussie suivante

**Fichier illisible ou absent.** Rature n'écrit jamais d'office une
journée vide et ne renomme jamais un fichier qu'elle ne peut pas lire :
renommer un fichier en cours d'arrivée, c'est déjà écrire. C'est
l'utilisateur qui décide d'écrire (§3.6). Au premier lancement, reconnu
à l'absence du dossier de données lui-même, Rature démarre sur une journée
vide sans rien écrire ni créer : le dossier de données et `data.json`
naissent ensemble, au premier geste, ou en rejoignant un dossier. Ni l'un
ni l'autre n'est jamais créé d'office au démarrage. Naître au premier
geste ne vaut qu'au premier lancement, dossier de données absent. Partout
ailleurs, une journée vide confirmée par l'utilisateur (§3.6) s'écrit tout
de suite : la confirmation est son geste. Un dossier qui existe
sans `data.json` est un fichier disparu, pas un premier lancement : créer
le dossier seul au démarrage ferait tomber le lancement suivant dans le
message bloquant de §3.6.

**Deux versions de Rature sur le même dossier.** Si la relecture trouve un
fichier écrit par une version plus récente, toute écriture est refusée et
l'application demande une mise à jour (§3.6). Sans cette vérification, une
version ancienne écraserait le nouveau format.

**Annulation.** Elle ne vise que les suppressions faites sur cet appareil
depuis son lancement, par identifiant (§3.2). Elle ne restaure jamais une
suppression faite ailleurs, et ne défait jamais un passage du jour.
Restaurer retire du journal `deletions` la seule entrée restaurée, comme
aujourd'hui ; le journal n'est jamais vidé (§2.6, ADR 0005).

**Rejoindre un dossier.** Si le dossier choisi contient déjà un
`data.json`, ce fichier est pris tel quel et le fichier local est copié en
sauvegarde, sans fusion. Le fichier local lui-même n'est jamais touché :
l'ancien dossier peut être synchronisé, et le renommer le retirerait des
autres appareils (issue #235) ; les archives locales restent dans
l'ancien dossier. Si le dossier n'a pas de `data.json`, les données locales
y sont copiées, archives comprises si le dossier n'a pas encore de
`archive/`, sinon les archives locales restent dans l'ancien dossier : une
archive de l'autre appareil n'est jamais écrasée. Sans donnée locale
lisible, rien n'est mis de côté ni copié. Détail du dialogue en §3.17.

Rejoindre écrit, donc rejoindre relit d'abord, comme un geste : l'ancien
dossier, puis le dossier choisi, réexaminé à la confirmation. Si la
relecture de l'ancien dossier échoue, rien n'est écrit et l'erreur est
celle d'un geste (§3.6). Les journées passées en mémoire et pas encore
archivées (§2.5) sont des archives locales comme les autres : elles
s'écrivent d'abord dans l'ancien dossier, puis suivent la règle des
archives locales. Le dossier courant ne se rejoint pas : il est refusé,
quel que soit le chemin qui y mène.

### 2.10 Compagnon Android

Ajoutée au chantier 11, décisions dans l'ADR 0011
(`docs/adr/0011-android-companion.md`), cadrage dans
`docs/internal/CADRAGE-ANDROID.md`.

Le compagnon est une application Android limitée aux vues Jour et Réserve.
Il n'a pas de logique à lui : il fait tourner le même `rature.core` que le
bureau, donc les mêmes règles (§2.1 à §2.7), la même fusion et le même
passage du jour (§2.5, §2.9). Pour les autres appareils, le téléphone est
un appareil comme un autre. Tout ce que cette section ne dit pas se lit
dans le reste de la spécification.

Trois règles tranchent tout cas non prévu, dans cet ordre : le bureau ne
change pas ; jamais de perte silencieuse ; le plus simple.

**Périmètre.** Vues Jour et Réserve. Gestes (§2.9) : ajouter, rayer,
dérayer, supprimer et annuler la suppression ; tirer de la réserve,
renvoyer en réserve ; marquer ou retirer la priorité. Hors périmètre :
Demain, l'édition des récurrentes, les archives, les statistiques, le
glisser-déposer, renommer, figer, supprimer depuis la réserve (`core` n'en
a pas l'annulation), et tout réglage autre que le dossier de données. Les
tâches issues de Demain ou d'une récurrente s'affichent dans la journée
comme les autres : seules leurs vues manquent. Ce que le bureau a réglé et
que le compagnon ne montre pas (date d'un item de réserve, jour du mois,
dates sautées et pause d'une récurrente, ADR 0012) reste dans le fichier à
chaque geste du téléphone, et son passage du jour en tient compte.

**Une liste figée** sur le bureau l'est aussi sur le téléphone, qui ne peut
ni figer ni défiger : l'ajout et le tirage y sont refusés (§2.1 point 3),
le reste demeure.

**Le dossier.** Le compagnon lit et écrit `data.json` dans un vrai dossier
local du téléphone, choisi par l'utilisateur, qu'un outil tiers garde
synchronisé avec les autres appareils. Rature ne nomme aucun outil et ne
parle à aucun : pas de réseau, pas de compte (§2.9). Le compagnon ne crée
jamais ce dossier et ne change jamais ses droits ; comme le bureau, il y
crée `archive/` au besoin. Il n'a pas de dossier par défaut : tant
qu'aucun dossier n'est choisi, il n'affiche aucune donnée et n'écrit rien.
Le choix du dossier reste dans le stockage privé de l'application, jamais
dans le dossier synchronisé.

**L'accès.** Android ne donne un vrai chemin vers un dossier écrit par une
autre application qu'avec la permission « Accès à tous les fichiers »
(`MANAGE_EXTERNAL_STORAGE`). Le compagnon la demande au premier lancement
et ne fait rien sans elle. Elle n'existe que depuis Android 11 : c'est la
version minimale du compagnon, qui ne s'installe pas sur une version plus
ancienne. Avec un vrai chemin, l'écriture atomique (§2.9, ADR 0003) doit
rester celle du bureau : à valider sur le téléphone, voir les limites
ci-dessous. Conséquence acceptée : pas de Play Store, distribution par APK
seulement.

**La copie privée** (§2.9, ADR 0010) vit dans le stockage privé de
l'application, jamais dans le dossier synchronisé.

**Relecture.** Toutes les 5 secondes tant que l'application est au premier
plan, et à chaque retour au premier plan. Rien en arrière-plan. Un fichier
illisible ou disparu a les mêmes 30 secondes de patience que sur le bureau
(§3.1, §3.6). Un geste fait pendant cette attente n'est ni écrit ni rejoué,
et le compagnon le dit ; « Réessayer » relance les 30 secondes, comme sur
le bureau. Deux lectures n'attendent pas : l'ouverture du dossier et le
retour au premier plan.

**Passage du jour.** Comme sur le bureau : en mémoire à 04:00 ou à la
première relecture qui suit, écrit avec l'écriture suivante, le premier
geste ou une fusion qui a quelque chose à écrire (§2.5, §2.9). Ce n'est
pas une option : un appareil qui ne passerait pas le jour rendrait aux
autres la liste de la veille.

**Pas de journée vide depuis le téléphone.** Les sorties de §3.6
(repartir d'une journée vide, mettre un fichier de côté, écrire les
données de l'appareil) n'existent pas sur le compagnon : devant un fichier
illisible, disparu, ou un dossier inaccessible, il n'écrit rien, le dit,
et propose de réessayer ou de choisir un autre dossier. Les données
naissent sur le bureau ; le téléphone attend qu'elles arrivent.

**Version.** Un fichier écrit par une version plus récente n'est jamais
ouvert ni écrit (§2.9) : le compagnon le dit et attend sa mise à jour. Le
compagnon et le bureau se mettent à jour ensemble quand le format change.
Le compagnon ne se ferme pas de lui-même comme le bureau en §3.6
(situations 1 et 4) : il garde le message à l'écran, sans rien écrire.

**Langue.** Comme le bureau : interface en anglais, toute chaîne visible
par `_()`, même domaine gettext, mêmes catalogues. La langue suit celle du
téléphone.

**Limites connues.**

- La date longue prend ses noms de jour et de mois dans la locale du
  système (§3.8). Si Android ne fournit pas celle de la langue de
  l'interface, ils restent en anglais et la date garde son motif source,
  comme sur un bureau où cette locale n'est pas installée. À constater sur
  le téléphone
- Dans le dossier synchronisé, `core` compte sur trois appels :
  `os.replace` à chaque écriture, `fsync` du dossier ensuite, et `os.link`
  pour la sauvegarde avant migration (§2.7.10). Le premier essai sur un
  téléphone, le 6 décembre 2026, a montré que le stockage partagé
  d'Android refuse les liens physiques : un fichier au format 4 donnait le
  message bloquant. La sauvegarde s'en passe depuis (§2.7.10, « Stockage
  sans lien physique », ADR 0011, addendum). Le test de fumée de l'APK
  ouvre depuis un fichier au format précédent sur le stockage partagé d'un
  émulateur, qui refuse lui aussi les liens physiques, puis y écrit : les
  trois appels y passent. Reste à le confirmer sur le téléphone, à côté
  de l'outil de synchronisation, avant la semaine d'usage réel. Un refus
  se verrait : bandeau d'échec d'écriture (§3.6 situation 3) ou message
  bloquant (situation 4), jamais une perte silencieuse
- Ce qu'une session ne peut pas vérifier : l'application sur un vrai
  téléphone, la permission, l'outil de synchronisation. Contrôle humain,
  comme le rendu (`CLAUDE.md` §6)

---

## 3. Spécification d'interface

Cette section fixe ce que l'interface affiche et comment elle réagit. Elle a
le même statut que §2 : sa numérotation est stable, elle tranche toute
contradiction avec un autre document, et une proposition qui la contredit se
refuse en la citant.

§2 dit ce que l'application fait et ce qu'elle ne doit jamais faire. §3 dit à
quoi ça ressemble. Quand les deux se croisent, §2 gagne.

Les croquis sont schématiques. Ils fixent la disposition et la hiérarchie,
jamais les pixels. Le contrôle du rendu réel reste humain, voir `CLAUDE.md`
§6.

---

### 3.1 Fenêtre principale

Une seule fenêtre, `AdwApplicationWindow`, contenant un
`AdwNavigationSplitView`. Le panneau latéral porte quatre entrées, dans cet
ordre : Day, Tomorrow, Reserve, Recurring. Chaque entrée affiche sa vue dans
le panneau de contenu. Tomorrow rejoint le panneau au chantier 7.3, juste
après Day (§3.16).

Les archives ne sont pas une entrée du panneau. Elles s'ouvrent depuis le
menu principal, dans une fenêtre distincte, voir §3.5.

```
┌──────────────────────────────┬──────────────────────────────────────────┐
│ Rature                    ⋮  │  Monday 31 August                     🔒 │
├──────────────────────────────┼──────────────────────────────────────────┤
│  Day                         │  ┌────────────────────────────────────┐  │
│  Tomorrow                    │  │  2   call the dentist       ↺   ⋮  │  │
│  Reserve                     │  │  5   take out the bin       ↺   ⋮  │  │
│  Recurring                   │  └────────────────────────────────────┘  │
│                              │  ┌────────────────────────────────────┐  │
│                              │  │  1   finish the meson file  ✓   ⋮  │  │
│                              │  │  3   answer Marie           ✓   ⋮  │  │
│                              │  │  4   buy bread              ✓   ⋮  │  │
│                              │  └────────────────────────────────────┘  │
│                              │                                          │
│                              ├──────────────────────────────────────────┤
│                              │  [ Add a task…                        ]  │
└──────────────────────────────┴──────────────────────────────────────────┘
```

Le menu principal (`open-menu-symbolic`, en tête du panneau latéral) contient
au chantier 3 : Archives, puis About Rature. Au chantier 4, Keyboard
Shortcuts rejoint le menu, groupé avec About Rature (§3.11), et Statistics
rejoint Archives dans le premier groupe (§3.14). Au chantier 10, Data
Folder… rejoint le menu, seul dans un groupe entre les deux (§3.17). Le
16 décembre 2026, Preferences rejoint le dernier groupe, avant Keyboard
Shortcuts (§3.18).

**Taille et état.** La fenêtre lit `window-width`, `window-height` et
`window-maximized` à la construction, et les écrit à la fermeture. Pas de
liaison `Gio.Settings.bind` sur la largeur et la hauteur : elle enregistre
les dimensions transitoires de l'état maximisé.

**Propriété d'`App`.** `RatureApplication.do_activate` construit l'`App` une
fois, avant toute fenêtre, et la garde. Le traitement des échecs de démarrage
est en §3.6. Aucun autre objet n'appelle `App.open`.

**Passage du jour en cours d'exécution.** Une minuterie de soixante secondes
appelle `App.ensure_day`. Si elle rend une journée, toutes les vues se
rafraîchissent et une bannière neutre l'annonce, voir §3.8. Depuis le
chantier 10, le passage ainsi détecté reste en mémoire et ne s'écrit qu'au premier geste, ou à la première
fusion qui a quelque chose à écrire (§2.5, §2.9) : la minuterie de
passage du jour n'écrit jamais rien. Si la relecture
qui précède un geste (§2.9) apporte une date plus récente que la journée
affichée, la même bannière s'affiche. La bannière ne change pas avec Demain : elle ne dit rien de la liste préparée entrée dans
la journée. Un délai fixe et
court, plutôt qu'un réveil calculé jusqu'à 04:00, parce que le calcul se
trompe une nuit par an au changement d'heure.

**Retour du focus.** Ajouté au chantier 10 (§2.9). Quand la fenêtre
principale reprend le focus, `data.json` est relu, sans surveillance de
fichier, et le passage du jour est détecté, en mémoire, sans rien écrire
par lui-même :
au réveil d'un appareil, la fenêtre reprend le focus. Si l'empreinte n'a
pas changé et qu'aucun passage n'est dû, rien ne bouge, aucune ligne n'est
reconstruite. Si elle a changé,
les données fraîches sont fusionnées avec celles en mémoire (§2.9), le
résultat est écrit s'il diffère du fichier, les vues se reconstruisent, et
la pile d'annulation perd les entrées absentes du journal fusionné (§3.2). Si les données fraîches portent une date plus
récente que la journée affichée, la bannière de nouveau jour s'affiche
comme pour la minuterie. Jamais pendant qu'un menu « ⋯ » ou un renommage
est ouvert : le rechargement attend sa fermeture. La minuterie suit la même
attente, un seul mécanisme : le passage du jour arrive dès la fermeture.
Leçon du retrait de l'ADR 0007, où une reconstruction au retour du focus
détruisait une ligne sous son menu ouvert. Une relecture qui échoue suit
§3.6, comme au démarrage. Une erreur de droits à la relecture ne va qu'au
journal : aucun geste n'est perdu, et la bannière d'échec d'écriture
serait fausse.

**Relecture automatique.** Ajoutée au chantier 10 (ADR 0010). Toutes les
5 secondes, fenêtre ouverte, même sans focus, une minuterie de `ui/`
demande à `App` de relire `data.json`, exactement comme au retour du
focus : fusion et écriture si le fichier a changé, rien sinon. Aucune
logique de fusion dans `ui/`. Jamais pendant un menu « ⋯ », un renommage
ou un glisser-déposer : elle attend leur fermeture. Attendre un
glisser-déposer est nouveau : le retour du focus n'attend aujourd'hui qu'un
menu ou un renommage. Un fichier illisible ou absent pendant une relecture automatique
est ignoré en silence pendant 30 secondes, le temps que l'outil de
synchronisation finisse d'écrire ; passé ce délai, il suit §3.6. Depuis le
11 décembre 2026, la même attente vaut pour toute lecture : démarrage,
geste, retour du focus et « Réessayer » (§3.6, « Attente de 30
secondes »). Pas de
surveillance de fichier : elle ne traverse pas le portail Flatpak
(ADR 0009).

Précisions de l'étape E6 : les 30 secondes se
comptent à l'horloge de l'appareil depuis la première relecture en échec,
et repartent de zéro après toute lecture réussie (relecture automatique,
geste, retour du focus, Réessayer). Un menu, un renommage ou un
glisser-déposer en cours fait sauter la relecture : la suivante arrive au
plus 5 secondes après leur fin, avec les 30 secondes. Le retour du focus,
lui, se rattrape toujours à la fermeture d'un menu ou d'un renommage.
Aucune relecture automatique pendant un message de §3.6 sur une lecture
en échec : rien ne lit derrière lui, comme avant. Un dossier qui refuse
l'accès à la relecture automatique ne montre pas de bannière, comme au
retour du focus : aucun geste n'est perdu ; la fenêtre le note une fois
au journal, mais les lignes de `core/` sur un fichier illisible ou absent
reviennent à chaque relecture. Une fenêtre fermée alors que Rature
continue (choix d'un autre dossier, §3.17) arrête ses minuteries à leur
tick suivant. La vérification du passage du jour, chaque minute, reste en
place.

---

### 3.2 Vue Jour

C'est la vue par défaut à l'ouverture.

**Structure.** `AdwToolbarView`. En tête, un `AdwHeaderBar` dont le titre est
la date de la journée en cours, en format long local. À droite, le bouton
Copy as text (§3.12), le bouton d'annulation de la dernière suppression, puis
le bouton bascule de verrouillage. En pied, la barre de saisie. Au centre, un
`GtkScrolledWindow`
contenant deux listes empilées.

**Les deux blocs.** Le bloc des rayées est toujours au-dessus, le bloc des
tâches en cours au-dessous, conformément à §2.1 point 5. Chacun est un
`GtkListBox` de style `boxed-list`. Un bloc vide n'est pas affiché : pas de
cadre vide, pas de titre de section, aucun libellé qui compte ce qu'il n'y a
pas.

L'ordre à l'intérieur d'un bloc est celui rendu par `Session.view()`. Il
n'est jamais recalculé dans l'interface.

**Une ligne.** Un seul modèle de ligne pour les deux blocs.

```
┌──────────────────────────────────────────────────────────────┐
│  ←   12   text of the task                     ✓    ★    ⋮   │
└──────────────────────────────────────────────────────────────┘
   │    │     │                                  │    │    │
   │    │     │                                  │    │    └ menu de ligne
   │    │     │                                  │    └ priorité, §2.5
   │    │     │                                  └ rayer ou dérayer
   │    │     └ texte, barré si la tâche est rayée
   │    └ numéro, chiffres tabulaires, atténué, jamais recalculé
   └ renvoyer en réserve, absent sur une rayée ou une récurrente
```

Le numéro affiché est `task.num`. Il ne dépend ni de la position, ni du bloc,
conformément à §2.4.

Le barré est porté par une classe CSS appliquée à l'étiquette de texte, pas
par une construction de widget en Python.

**Rayer et supprimer.** Le bouton de la ligne raye, ou déraye si la tâche est
déjà rayée. Supprimer n'est jamais un bouton de ligne : c'est une entrée du
menu de ligne, marquée destructive. Les deux actions ne sont donc jamais
côte à côte et ne peuvent pas être confondues par un clic mal placé, ce
qu'exige §2.2.

Il n'y a aucune boîte de confirmation à la suppression, §2.3 l'interdit.
C'est le second geste nécessaire pour ouvrir le menu qui protège, pas une
question.

**Annuler la dernière suppression.** Un bouton dans l'en-tête, jamais un
contrôle de ligne : la ligne a disparu. Il restaure une entrée du journal
`deletions` de la journée en cours, conformément à §2.2 et à l'ADR 0005 :

- **laquelle** : depuis le chantier 10 (§2.9, ADR 0009), la plus récente des
  suppressions faites **sur cet appareil depuis son lancement**, désignée
  par son identifiant, et non plus la dernière entrée du journal, qui peut
  venir d'un autre appareil. Ces identifiants forment une pile, en mémoire
  seulement : plusieurs suppressions d'affilée s'annulent l'une après
  l'autre, de la plus récente à la plus ancienne
- la tâche réapparaît à sa position d'origine (`index` du journal), avec son
  numéro d'origine, rayée si elle l'était, non rayée sinon
- l'entrée de journal est ensuite retirée. Le journal doit rester juste,
  sinon le comptage de §2.6 dérive. Depuis la fusion (§2.9) : une tâche
  supprimée sur les deux appareils garde une entrée par appareil (comptée
  deux fois en attendant) ; l'annulation restaure la plus récente et les
  retire toutes. Une tâche revenue dans la journée par un autre chemin
  (Demain) retire aussi ses entrées. Si son numéro est pris par une tâche
  de l'autre appareil, la tâche restaurée prend le suivant libre.
- une seule entrée à la fois, et seulement la journée en cours : le journal
  part avec l'archive au passage du jour, il n'y a plus rien à annuler après
- l'annulation est un geste (§2.9) : relecture avant l'écriture, rejeu sur
  les données fraîches, refus avec le toast du rejeu refusé (§3.17) si
  l'entrée n'est plus dans le journal fusionné, par exemple parce que l'autre
  appareil a passé le jour
- au rechargement (§3.1), la pile perd les identifiants absents du journal
  frais. Elle n'est jamais vidée pour autant : la vider à chaque changement
  venu d'ailleurs désactiverait l'annulation dès que le téléphone ajoute
  une tâche
- au passage du jour en mémoire (§2.5), à la minuterie comme après une
  relecture, la pile se vide : le journal part avec la journée écoulée.
  Sans cela, une suppression faite avant 04:00 laisserait le bouton actif
  sur un journal vide, et le clic afficherait à tort le toast du rejeu
  refusé
- après un redémarrage, la pile est vide et rien n'est annulable, même si
  le journal de la journée contient des entrées. Écart accepté avec le
  comportement d'avant le chantier 10 : le garder demanderait un champ
  « appareil » dans le format, donc une migration
- une annulation ne défait jamais un passage du jour, même quand la
  suppression restaurée était le premier geste du jour, écrit avec lui

Le bouton est insensible quand la pile est vide. Aucun
autre retour : la tâche réapparaît, sans bandeau ni message, §2.3. Le bouton
reste actif quand la liste est figée, comme la suppression elle-même.

Une tâche tirée de la réserve puis restaurée repart en réserve au passage du
jour suivant si elle n'a pas été rayée, par le mécanisme normal (§2.7.3).

**Renvoyer en réserve.** Ajouté au chantier 7.2. Un bouton plat (`←`), tout
à gauche de la ligne, avant le numéro, appelle `send_to_reserve`. La ligne
disparaît de la journée et réapparaît en fin de réserve, règles en §2.5. Le
bouton n'existe que sur une tâche en cours qui n'est pas issue d'une
récurrente : il est masqué, pas insensible, sur les autres, puisqu'aucun
état ne le rendra jamais utilisable. Il reste actif sur une liste figée.
Aucun retour visuel au-delà du déplacement, §2.3.

**Renvoyer par glisser-déposer.** Ajouté au chantier 7.2. Une ligne de la
vue Jour, déjà source de glissement pour le réordonnancement, peut aussi
être déposée sur l'entrée Reserve du panneau latéral. Le dépôt et le bouton
`←` appellent **la même méthode de la fenêtre**, jamais deux chemins
parallèles, comme en §3.3. La cible refuse le dépôt et ne s'illumine pas
quand le bouton serait absent : tâche rayée ou issue d'une récurrente. Elle
l'accepte sur une liste figée, comme le bouton. Indisponible en mode
replié, l'entrée n'étant pas à l'écran ; le bouton couvre ce cas (§3.7).

**Menu de ligne.** Rename, puis Delete au chantier 3. Depuis le
chantier 7.2 : Rename, `Mark as priority` ou `Remove priority` selon l'état
de la tâche, puis Delete. Depuis le chantier 7.3, `Move to tomorrow` s'insère
avant Delete, qui reste la dernière entrée.

**Décaler vers Demain.** Ajouté au chantier 7.3, règles en §2.5. L'entrée
`Move to tomorrow` du menu, ou le dépôt de la ligne sur l'entrée Tomorrow du
panneau latéral, appellent **la même méthode de la fenêtre**. La ligne
disparaît de la journée et réapparaît en fin de Demain. L'entrée de menu
n'existe que là où le bouton `←` existe : tâche en cours, non issue d'une
récurrente. Elle est absente, pas insensible, sur les autres. La cible
refuse le dépôt et ne s'illumine pas dans les mêmes cas. Les deux restent
actifs sur une liste figée. Aucun retour visuel au-delà du déplacement,
§2.3.

**Priorité.** Ajouté au chantier 7.2, règles en §2.5. L'entrée du menu
marque ou retire la priorité, mêmes autorisations que le renommage : liste
figée et tâche rayée comprises (§2.1 point 3). Une tâche prioritaire porte
une icône symbolique discrète (§3.9), à droite, juste avant le bouton de
menu, dans la couleur d'accent du système, jamais en rouge. Nom accessible
et infobulle : `Priority`. Sur une tâche non prioritaire, l'emplacement
reste réservé mais vide : l'icône forme une colonne stable et ne décale ni
le texte ni les boutons. Ni l'ordre, ni le numéro, ni le bloc ne changent.
Aucun autre retour visuel, §2.3.

**Renommer.** L'étiquette de texte est remplacée sur place par une zone de
saisie contenant le texte actuel, sélectionné. Entrée valide, Échap annule,
la perte du focus valide. Aucune fenêtre ne s'ouvre. Un texte vide après
suppression des espaces annule le renommage sans rien changer.

**Ajouter.** La barre de pied contient une `GtkEntry` seule, sans bouton :
l'ajout se fait à la touche Entrée. Après ajout, la zone se vide, **garde le
focus**, et la liste défile jusqu'à la nouvelle tâche. C'est la règle qui
rend la dictée en rafale possible, elle n'est pas négociable. Un texte vide
après suppression des espaces n'ajoute rien.

**Ajouter une tâche déjà rayée.** Maj+Entrée dans la même zone de saisie
ajoute la tâche directement dans le bloc des rayées, en un geste au lieu
d'ajouter puis rayer. C'est le raccourci de la journalisation rétroactive
de §2.4. Même attribution de numéro qu'un ajout normal ; la zone se vide et
garde le focus de la même façon ; la liste défile jusqu'à la nouvelle tâche,
en haut cette fois. Refusé sur une liste figée, comme tout ajout (§2.1
point 3). Aucun contrôle visible : le geste est répertorié dans la fenêtre
d'aide des raccourcis (autre point du chantier 4).

**Liste figée.** Le bouton de verrouillage bascule entre `App.lock` et
`App.unlock`, et change d'icône. Quand la liste est figée :

- la zone de saisie est insensible
- le dépôt d'un élément de réserve est refusé, voir §3.6
- le retour d'une tâche de Demain est refusé, menu et dépôt (§3.16)
- rayer, dérayer, renommer, marquer ou retirer la priorité, supprimer,
  annuler une suppression, réordonner, renvoyer en réserve et décaler vers
  Demain restent actifs

Aucun autre changement d'apparence. Pas de bandeau, pas de message. L'état du
bouton suffit.

**Réordonner.** Les lignes sont déplaçables par glisser-déposer à
l'intérieur de leur propre bloc. Un dépôt d'un bloc vers l'autre est refusé
et ne produit aucun retour visuel de dépôt possible. Motif : `move_before`
ordonne `day.tasks`, mais `view()` remonte toujours les rayées, donc un
déplacement entre blocs n'aurait aucun effet visible et passerait pour un
bogue.

**Vue vide.** Un `AdwStatusPage` sans icône, texte en §3.8. Il remplace les
deux blocs, jamais la barre de saisie, qui reste utilisable.

---

### 3.3 Vue Réserve

```
┌────────────────────────────────────────────────────┐
│  Reserve                                           │
├────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────┐  │
│  │  repair the bike light          →    ★   ⋮   │  │
│  │  call the insurance             →        ⋮   │  │
│  │  sort the photos                →        ⋮   │  │
│  └──────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────┤
│  [ Add to the reserve…                          ]  │
└────────────────────────────────────────────────────┘
```

Même structure que la vue Jour : en-tête, liste unique, barre de saisie en
pied. L'ajout suit les mêmes règles, focus conservé compris. Aucun
dédoublonnage, §2.7.4.

**La date `created` n'est jamais affichée.** Elle existe dans les données et
sert au retour en réserve, elle n'a pas à être montrée. Une date d'entrée
affichée à côté d'une tâche vieille de trois mois est un commentaire sur le
comportement de l'utilisateur, ce que §2.3 interdit.

**Bouton d'envoi** (`→`) : appelle `draw_from_reserve`. La ligne disparaît de
la réserve, c'est un déplacement et non une copie, §2.5. Il est insensible
quand la liste du jour est figée.

**Menu de ligne** : Rename, `Mark as priority` ou `Remove priority` selon
l'état de l'item, `Move to tomorrow` depuis le chantier 7.3, puis, depuis
le 16 décembre 2026, `Schedule…` sur un item sans date, ou `Change date…`
et `Remove date` sur un item daté, puis Delete. Les entrées de ce menu
sont en casse de phrase, comme `Mark as priority`. Le
renommage est en place, comme en §3.2. La
priorité s'affiche comme en §3.2 : même icône, même colonne, juste avant le
bouton de menu. Marquer est autorisé sur une liste du jour figée, qui ne
concerne pas la réserve.

**Glisser-déposer.** Chaque ligne est une source de glissement portant
l'identifiant de l'item. La cible est l'entrée Day du panneau latéral. Le
dépôt et le bouton d'envoi appellent **la même méthode de la fenêtre**,
jamais deux chemins parallèles. Quand la liste du jour est figée, la cible
refuse le dépôt et ne s'illumine pas.

**Réordonner.** Ajouté au chantier 7.2. Le même glissement, déposé sur une
autre ligne de la réserve, déplace l'item, avec les règles de la vue Jour
(§3.2) : moitié haute de la ligne visée, l'item passe devant elle ; moitié
basse, devant la suivante, ou en fin de liste sur la dernière. Un dépôt sur
la ligne elle-même ne change rien. Une seule source de glissement par ligne,
plusieurs cibles : l'entrée Day tire l'item, une autre ligne le déplace,
l'entrée Tomorrow le prépare (ci-dessous). Autorisé sur une liste du jour figée, qui ne concerne pas la
réserve (§2.1 point 3).

**Préparer pour demain.** Ajouté au chantier 7.3, règles en §2.5. L'entrée
`Move to tomorrow` du menu, ou le dépôt de la ligne sur l'entrée Tomorrow du
panneau latéral, appellent **la même méthode de la fenêtre**. L'item quitte
la réserve et réapparaît en fin de Demain. Toujours disponible, y compris
sur une liste du jour figée : Demain n'a pas de verrou.

**Programmer.** Ajouté le 16 décembre 2026, règles en §2.5 (U1,
ADR 0012).

```
│  │  repair the bike light          →    ★   ⋮   │  │
│  │  call the dentist · Dec 23      →        ⋮   │  │
```

- **La date sur la ligne** : à la suite du texte, séparée par un point
  médian, atténuée, au format court de la locale (`Dec 23`), avec l'année
  quand elle n'est pas celle de la date de référence (`Jan 5, 2028`). Le
  format vient du catalogue, comme la date longue (§3.8), et la chaîne
  affichée vient de `core`. La ligne ne change ni de place ni d'aspect
  par ailleurs : une date ne trie rien et ne signale rien. La date
  `created` reste invisible, comme avant
- **`Schedule…` et `Change date…`** ouvrent le même `AdwDialog` : un
  calendrier (`GtkCalendar`), `Cancel` et `Schedule` dans l'en-tête, comme
  le formulaire des récurrentes (§3.4). Il s'ouvre sur la date de l'item,
  ou sur le lendemain de la date de référence ; sur ce lendemain aussi
  quand la date de l'item est déjà atteinte (item arrivé par la fusion
  après le passage du jour, §2.5). La date se masque avec le texte
  pendant un renommage en place. **`Schedule` est
  insensible sur la date de référence ou une date passée** : le refus de
  `core` se traduit par un bouton inactif, jamais par une erreur. Le
  premier jour possible vient de `core`, l'interface ne calcule aucune
  date
- **`Remove date`** retire la date sans confirmation : le geste inverse
  est `Schedule…`
- Les trois sont autorisés sur une liste du jour figée, qui ne concerne
  pas la réserve. Envoyer l'item au jour ou le préparer pour Demain reste
  possible sur un item daté (§2.5)
- Aucun autre retour : ni compte à rebours, ni couleur à l'approche de la
  date, ni tri (§2.3)

---

### 3.4 Vue Récurrentes

```
┌────────────────────────────────────────────────────┐
│  Recurring                                    +    │
├────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────┐  │
│  │  water the plants                        ⋮   │  │
│  │  Mon Thu                                     │  │
│  ├──────────────────────────────────────────────┤  │
│  │  weekly backup                           ⋮   │  │
│  │  Sun                                         │  │
│  ├──────────────────────────────────────────────┤  │
│  │  swimming                                ⋮   │  │
│  │  Tue Thu · every two weeks · this week       │  │
│  ├──────────────────────────────────────────────┤  │
│  │  pay the rent                            ⋮   │  │
│  │  Every month on day 5                        │  │
│  ├──────────────────────────────────────────────┤  │
│  │  choir                    (grisée)       ⋮   │  │
│  │  Wed · paused                                │  │
│  └──────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────┘
```

Une `AdwActionRow` par modèle : le texte en titre, les jours en sous-titre,
abrégés et dans l'ordre de la semaine, lundi premier. Pour une récurrente
une semaine sur deux (§2.5), le sous-titre ajoute `· every two weeks`
puis `· this week` si la semaine de la date de référence est active, sinon
`· next week`. Cette information vient de `core`, l'interface ne calcule
aucune parité. Pas de barre de saisie
en pied : la création demande un texte et des jours, donc un formulaire.

Depuis le 16 décembre 2026 (§2.5, ADR 0012) : pour une récurrente
mensuelle, le sous-titre est `Every month on day 5`, avec son jour du
mois ; aucun jour de la semaine n'y figure. Pour une récurrente en pause,
la ligne est atténuée et le sous-titre se termine par `· paused` : le
gris seul ne se lit pas avec un lecteur d'écran. Le menu de ligne ne
change pas : la pause se règle dans le formulaire.

Le bouton `+` de l'en-tête ouvre le formulaire de création. Le menu de ligne
contient Edit, qui ouvre le même formulaire prérempli, puis Delete.

**Formulaire**, une `AdwDialog` :

```
┌──────────────────────────────────────────┐
│  Cancel        Recurring task       Save │
├──────────────────────────────────────────┤
│  [ Task text                          ]  │
│                                          │
│  Days                                    │
│  (Mon)(Tue)(Wed)(Thu)(Fri)(Sat)(Sun)     │
│                                          │
│  [x] Every two weeks                     │
│  (This week)(Next week)                  │
└──────────────────────────────────────────┘
```

Sous les jours, une case à cocher `Every two weeks`, **décochée par
défaut** : pour une récurrente hebdomadaire, le formulaire se remplit
exactement comme avant. Cochée, elle révèle deux bascules exclusives,
`This week` et `Next week`, groupées et du même style que les jours,
`This week` active par défaut. Elles désignent la semaine active à partir de
la date de référence ; l'interface ne transmet que ce choix, `core` en
déduit le lundi (§2.7.7). Décochée, les deux bascules sont masquées et la
récurrente redevient hebdomadaire à l'enregistrement.

En édition d'une récurrente une semaine sur deux, la case est cochée et la
bascule présélectionnée est celle que `core` indique pour la date de
référence : `This week` si la semaine courante est active, sinon
`Next week`. Enregistrer sans y toucher ne décale donc pas les semaines.

Sept boutons bascules, lundi à gauche. **Save est insensible tant que le
texte est vide ou qu'aucun jour n'est coché.** L'interdiction de §2.7.2 se
traduit par un bouton inactif, jamais par une erreur affichée après coup.
`core` refuse aussi la liste vide, cette double barrière est voulue.

Les libellés des bascules, comme les jours du sous-titre de la ligne, sont
les noms de jours abrégés de la locale, obtenus par `strftime` sur une
semaine de référence commençant un lundi, le même mécanisme que le titre de
date de la vue Jour. Pas de lettre seule : deux `T` ou deux `S` identiques à
l'écran ne se distinguent pas. Chaque bascule porte le nom complet du jour
en infobulle.

Rien n'affiche « tous les jours » : sept boutons cochés se lisent
directement.

**Cadence hebdomadaire ou mensuelle.** Ajouté le 16 décembre 2026 (U2).
En tête du formulaire, sous le texte, deux bascules exclusives groupées,
du même style que `This week` et `Next week` : `Days of the week`, active
par défaut, et `Every month`. Une récurrente est l'une ou l'autre.

```
│  [ Task text                          ]  │
│                                          │
│  (Days of the week)(Every month)         │
│                                          │
│  Day of the month            [ 5  - + ]  │
│  In a shorter month, the last day.       │
│                                          │
│  Paused                          ( o )   │
```

- `Days of the week` montre les jours et la case `Every two weeks`,
  exactement comme avant
- `Every month` les remplace par `Day of the month`, un champ numérique
  de 1 à 31 (`GtkSpinButton`), 1 par défaut, et la phrase `In a shorter
  month, the last day.`
- **Save** reste insensible tant que le texte est vide ; en hebdomadaire,
  tant qu'aucun jour n'est coché. En mensuel, le champ a toujours une
  valeur valide
- en édition, la bascule et le champ reprennent la cadence du modèle,
  que `core` indique. Passer d'une cadence à l'autre à l'enregistrement
  remplace l'une par l'autre : les jours cochés d'une récurrente devenue
  mensuelle ne sont pas gardés

**Pause.** Ajouté le 16 décembre 2026 (U4). En bas du formulaire, un
interrupteur `Paused`, présent en création comme en édition. En création
il est désactivé ; en édition il reprend l'état du modèle, comme la
bascule de cadence : renommer une récurrente en pause ne la reprend pas.
Il ne change que l'état de pause : enregistrer une reprise sans toucher
au reste garde jours, cadence et parité (§2.5).

---

### 3.5 Fenêtre d'archives

Fenêtre distincte, ouverte depuis le menu principal, en lecture seule.

```
┌──────────────────┬─────────────────────────────────────┐
│ Archives         │  Friday 28 August                   │
├──────────────────┼─────────────────────────────────────┤
│  30 August 2026  │  ┌───────────────────────────────┐  │
│  29 August 2026  │  │  1   answer Marie             │  │
│▶ 28 August 2026  │  │  4   buy bread                │  │
│  27 August 2026  │  └───────────────────────────────┘  │
│                  │  ┌───────────────────────────────┐  │
│                  │  │  2   call the dentist         │  │
│                  │  │  3   read the meson docs      │  │
│                  │  └───────────────────────────────┘  │
└──────────────────┴─────────────────────────────────────┘
```

- Liste des dates fournie par `App.archives()`, du plus récent au plus
  ancien. Aucun compte, aucun aperçu, aucun résumé à côté d'une date.
- Le contenu d'une journée suit la disposition de §3.2 : rayées en haut, en
  cours en dessous, mêmes numéros.
- Aucun bouton sur les lignes, aucun menu, aucun glisser-déposer. Seul
  l'en-tête porte un bouton Copy as text (§3.12), qui copie la date
  sélectionnée.
- Le journal de suppressions n'est jamais affiché, §2.2. Les tâches
  supprimées n'apparaissent pas non plus dans la journée archivée.
- Une archive illisible affiche un texte neutre à la place du contenu, sans
  empêcher de consulter les autres dates.
- Aucune archive : `AdwStatusPage`, texte en §3.8.

**Rafraîchissement.** Ajouté au chantier 9. Une fenêtre d'archives
ouverte se met à jour quand une journée est archivée, comme la fenêtre
Statistiques (§3.14). Depuis le chantier 10, cela arrive à deux moments :
quand le premier geste du jour écrit le passage (§2.5), jamais à sa
détection par la minuterie de §3.1 ; et quand un rechargement (§3.1)
apporte une journée plus récente, l'autre appareil ayant passé le jour et
écrit l'archive. Dans les deux cas :
la nouvelle date apparaît en tête de la liste. La date affichée reste
sélectionnée et son contenu ne bouge pas. Une recherche en cours est
conservée : la nouvelle date n'apparaît que si elle y répond (§3.13). Une
fenêtre qui affichait `No archived days.` passe à la liste, la nouvelle
date sélectionnée, et le champ de recherche devient utilisable. Rien
n'attire l'attention sur le changement : ni mise en évidence de la
nouvelle date, ni sélection déplacée, ni retour en haut du défilement, ni
fenêtre ramenée au premier plan.

**Limite connue**, acceptée : l'outil de synchronisation livre les fichiers
dans l'ordre qu'il veut, et `archive/<D>.json` peut arriver après
`data.json`. La journée n'apparaît alors dans Archives et Statistiques
qu'à la réouverture de la fenêtre : le rafraîchissement suivant n'arrive
qu'au passage du jour d'après.

La recherche dans les archives est spécifiée en §3.13.

---

### 3.6 Démarrage, erreurs et refus

Quatre situations, quatre traitements distincts. Aucune n'est un plantage.
Refondue au chantier 10 (§2.9, ADR 0009) : la relecture avant chaque
écriture et au retour du focus (§3.1) peut rencontrer les mêmes situations
qu'au démarrage.

**1. Fichier écrit par une version future** (`FutureVersionError`). Au
démarrage, levée par `App.open` : il n'y a pas encore de fenêtre, donc une
`Gtk.AlertDialog` présentée sans parent, puis `quit`. L'application ne
démarre pas. Pendant l'exécution, levée par une relecture : le geste en
cours n'est pas écrit, la même alerte s'affiche, attachée à la fenêtre
principale, puis `quit`. Écraser les données d'une version plus récente
est la seule faute irréparable.

**2. Fichier illisible, disparu ou dossier inaccessible.** Remplace, au
chantier 10, la mise en quarantaine automatique sur une journée vide :
renommer un fichier en cours d'arrivée, c'est déjà écrire (§2.9). Trois
cas, un seul message bloquant, sans rien écrire :

- `data.json` existe mais ne se lit pas (JSON invalide, format refusé par
  la validation) : par exemple un fichier à moitié livré par l'outil de
  synchronisation
- le dossier de données existe sans `data.json` : un fichier disparu, pas
  un premier lancement (§2.9)
- le dossier choisi (§3.17) n'est plus accessible : accès du portail
  retiré, dossier déplacé ou supprimé. Pendant l'exécution, à la relecture
  avant un geste ou sur « Réessayer », une erreur de droits sur n'importe quel dossier, celui
  par défaut compris, relève aussi de ce cas : rien n'a échoué à
  l'écriture. Au démarrage, une erreur de droits sur le dossier par défaut
  reste en situation 4 ; au retour du focus, elle ne va qu'au journal
  (§3.1)

**Attente de 30 secondes.** Pour les deux premiers cas (fichier illisible
ou disparu), le message ne sort qu'après 30 secondes : le fichier est
peut-être en cours de livraison par l'outil de synchronisation. La même
attente, avec la même constante, vaut partout (décision du 11 décembre
2026, ADR 0010, « Automatic re-read ») :

- au démarrage : Rature relit chaque seconde, sans fenêtre ni message,
  et s'ouvre dès que le fichier se charge. Un second lancement pendant
  l'attente ne démarre rien de plus
- pendant l'exécution : une seule attente, tenue par `App`, qui part de
  la première lecture en échec (relecture automatique, retour du focus ou
  geste) et s'arrête à la première lecture réussie. La relecture
  automatique et le retour du focus restent silencieux pendant ce temps
- un geste fait pendant l'attente n'est ni écrit ni rejoué : un toast dit
  que le fichier de données n'est pas encore prêt, et le texte en cours
  d'ajout reste dans le champ. Passé les 30 secondes, le geste suivant,
  ou la relecture automatique, affiche le message
- « Réessayer » relance 30 secondes : le message se ferme, et revient si
  le fichier ne se charge toujours pas à leur terme
- ne sont pas attendus, comme avant : un dossier inaccessible, un dossier
  qui refuse l'accès, un fichier d'une version future. Les portes de
  sortie confirmées par l'utilisateur écrivent tout de suite

Les 30 secondes se comptent dans `core/`, à l'horloge injectée ;
l'interface ne fait que relire sur une minuterie, sans jamais bloquer la
boucle principale. Limite connue : au démarrage, un fichier réellement
disparu ne montre rien pendant 30 secondes.

Le message donne le chemin concerné et propose « Réessayer », qui relit
sans rien écrire, et une porte de sortie explicite :

- fichier illisible : mettre le fichier de côté, sous le nom daté de
  §3.17 et à côté de lui, puis repartir d'une journée vide
- fichier disparu : repartir d'une journée vide
- dossier inaccessible : choisir un dossier (§3.17). Jamais de retour
  silencieux au dossier par défaut : après avoir rejoint un dossier sans
  `data.json`, l'ancien `data.json` y est resté et y revenir ferait
  repartir sur les données d'avant la synchronisation. Il en va de même
  après avoir rejoint un dossier qui avait déjà un `data.json` : le
  fichier local n'a été que copié (issue #235)

Repartir d'une journée vide demande une confirmation, qui dit que les
changements des autres appareils synchronisés reviendront à leur prochaine
synchronisation : ils fusionnent le fichier avec ce qu'ils détiennent
(§2.9, additif A7 de `CADRAGE-FUSION.md`). Au démarrage, elle dit aussi
que Rature ramène ce que cet appareil a enregistré en dernier, s'il en
garde une copie : la copie privée de ce dossier est fusionnée dans la
journée écrite, jamais remplacée par elle (§2.9). La journée n'est donc
vide que sans copie utilisable. Rien
n'est écrit avant cette confirmation. Une fois confirmée, la journée
s'écrit tout de suite, sans attendre un geste : la confirmation est le
geste de l'utilisateur (§2.9). Attendre laisserait le dossier sans
`data.json`, et un lancement sans geste retomberait sur
« fichier disparu », en boucle. Vaut pour les trois cas : fichier illisible
mis de côté, fichier disparu, dossier sans `data.json` choisi sans donnée
locale (§3.17). Un échec de cette écriture relève de la situation 3. Au
démarrage, le message vient avant toute fenêtre. Le fichier mis de côté
n'est jamais supprimé par l'application.

**Pendant l'exécution**, le message est attaché à la fenêtre et le geste en
cours n'est pas écrit, ni rejoué après « Réessayer ». La mémoire contient
la dernière lecture réussie : la sortie écrit ces données, jamais une
journée vide, qui jetterait la réserve, les récurrentes et Demain. Depuis
la fusion (§2.9), réécrire la mémoire ne perd plus les changements des
autres appareils : ils les retrouvent à leur prochaine relecture.

- fichier illisible : mise de côté, puis écriture de la mémoire
- fichier disparu : écriture de la mémoire

Après une confirmation qui dit que les changements des autres appareils
reviendront à leur prochaine synchronisation. Le fichier est relu juste
avant : un fichier livré entre-temps est fusionné, jamais remplacé.
L'écriture passe par le chemin de
tout geste (archives en attente, puis `data.json`), et un échec relève de
la situation 3 : le geste suivant retente l'écriture sans redemander,
l'utilisateur a déjà choisi d'écrire. Échap vaut « Quitter » au démarrage,
où rien n'est en mémoire, et « Réessayer » pendant l'exécution : quitter y
jette la copie en mémoire, ce doit être un clic volontaire.

**3. Échec d'écriture pendant un geste** (`OSError`). `App` ne défait pas
la mutation en mémoire, c'est documenté sur la classe. L'interface attrape
l'`OSError` **en un seul endroit**, l'enrobage commun de toutes les actions,
et affiche une `AdwBanner`. L'application reste utilisable, aucune boîte
modale, aucune fermeture forcée. La bannière disparaît à la première
écriture réussie.

Depuis le chantier 10, le passage du jour s'écrit avec le premier geste
(§2.5) : un échec d'écriture de l'archive de la journée écoulée, comme du
fichier principal, survient donc pendant ce geste et relève de cette
situation. Si une archive ne peut pas s'écrire, le fichier principal n'est
pas écrit non plus : le passage reste en mémoire et sera tenté de nouveau
au geste suivant, à partir de cette archive, sans réécrire celles déjà sur
le disque. Si l'archive est écrite et le fichier principal ne l'est pas,
l'archive reste sur le disque et la bannière s'affiche.

Depuis la fusion (§2.9, additif A6 de `CADRAGE-FUSION.md`), une écriture
de fusion hors d'un geste qui échoue relève aussi de cette situation :
bannière, données fusionnées en mémoire, nouvel essai à la relecture
suivante. Au démarrage, l'application s'ouvre avec la bannière.

**4. Dossier de données inutilisable au démarrage, ou mise de côté
impossible** (`OSError`). Ajouté le 30 octobre 2026, au chantier 9. Couvre
toute `OSError` qui sort de `App.open`, et depuis le chantier 10 l'échec
de la mise de côté choisie dans le message de la situation 2, au démarrage
comme en cours d'exécution. Côté `App.open` : fichier principal illisible
faute de permission, sauvegarde avant migration impossible (§2.7.10). Même
traitement que la situation 1 : pas encore de fenêtre, donc une
`Gtk.AlertDialog` présentée sans parent, qui donne le chemin du dossier de
données, puis `quit`. Rien n'est écrit, rien n'est réparé
automatiquement : la cause est hors de l'application (droits, place,
support), seul l'utilisateur peut la corriger. L'exception complète est
journalisée au niveau `ERROR`. Depuis le chantier 10, rien n'est créé au
démarrage (§2.9) : un dossier impossible à créer ou un disque plein se
révèle au premier geste, situation 3. En cours d'exécution, l'alerte est
attachée à la fenêtre principale, puis le message de la situation 2
revient : quitter y jetterait la copie en mémoire.

**Une seule bannière, trois messages possibles.** L'échec d'écriture
(situation 3), les copies de conflit (§3.17) et le nouveau jour (§3.1)
partagent la même `AdwBanner` : jamais deux bannières à la fois, jamais de
file d'attente. À chaque rafraîchissement, une fonction unique choisit le
message le plus prioritaire parmi ceux encore actifs et non fermés, et le
pose sur cette bannière : échec d'écriture d'abord, puis conflit, puis
nouveau jour. Un échec d'écriture masque ainsi temporairement la bannière
de conflit, qui réapparaît dès que l'écriture suivante réussit. La bannière
de conflit ne se ferme pas : elle disparaît quand plus aucune copie de
conflit n'existe. Fermer un autre message ne ferme pas les autres, et un
message fermé ne revient jamais, y compris au rafraîchissement suivant.

**Refus métier.** `LockedError`, `KeyError` et `ValueError` remontent de
`core` mais ne doivent jamais atteindre l'utilisateur : l'interface rend
insensibles les commandes impossibles au lieu de les laisser échouer. Une
telle exception qui survient malgré tout est un bogue, elle se journalise sur
la sortie d'erreur et n'affiche rien.

---

### 3.7 Fenêtres étroites

Un `AdwBreakpoint` sur la fenêtre principale. Sous 500 unités de largeur,
`AdwNavigationSplitView` passe en mode replié : le panneau latéral devient
une page, avec un bouton de retour dans l'en-tête de la vue.

Contraintes qui restent vraies en étroit :

- la barre de saisie reste visible et accessible au clavier
- le texte d'une tâche s'enroule sur plusieurs lignes, il n'est jamais
  tronqué par des points de suspension
- le numéro et les boutons de ligne restent visibles

Le glisser-déposer de la réserve vers l'entrée Day n'est pas disponible en
mode replié, l'entrée n'étant pas à l'écran. Le bouton d'envoi couvre ce cas,
c'est la raison pour laquelle les deux existent. Il en va de même, dans
l'autre sens, du dépôt d'une tâche du jour sur l'entrée Reserve et du
bouton de renvoi (§3.2).

Depuis le chantier 7.3, le panneau compte une entrée de plus, Tomorrow,
sans autre traitement particulier. Les dépôts sur l'entrée Tomorrow, depuis
le jour ou la réserve, et sur les entrées Day et Reserve depuis Demain, sont
indisponibles en mode replié pour la même raison ; les entrées
`Move to tomorrow` et `Move to today` des menus de ligne et le bouton `←`
couvrent ces cas.

---

### 3.8 Textes affichés

Liste fermée des chaînes de l'interface. Toutes traduisibles. Toute chaîne
visible absente de cette liste est une chaîne à ajouter ici d'abord.

| Emplacement | Texte |
|---|---|
| Entrée de navigation | `Day`, `Tomorrow`, `Reserve`, `Recurring` |
| Titre de la vue Demain | `Tomorrow` |
| Menu principal | `Archives`, `Statistics`, `Data Folder…`, `Preferences`, `Keyboard Shortcuts`, `About Rature` |
| Préférences (§3.18) | `Troubleshooting`, `Detailed Log`, `Records what Rature does, in one file per session. Never the text of a task.`, `Open Log Folder`. Le titre `Preferences` de la fenêtre est celui de libadwaita, traduit par elle |
| Saisie du jour | `Add a task…` |
| Saisie de Demain | `Add a task for tomorrow…` |
| Saisie de la réserve | `Add to the reserve…` |
| Recherche dans les archives | `Search the archives…` |
| Menu de ligne | `Rename`, `Edit`, `Mark as priority`, `Remove priority`, `Move to tomorrow`, `Move to today`, `Schedule…`, `Change date…`, `Remove date`, `Delete` |
| Dialogue de programmation (§3.3) | `Schedule` (titre et bouton), `Cancel` |
| Récurrente de Demain (§3.16) | `Skip Tomorrow`, `Restore` |
| Icône de priorité, nom accessible et infobulle | `Priority` |
| Infobulle de rature | `Strike through`, `Undo the strike` |
| Infobulle d'annulation de suppression | `Undo delete` |
| Infobulle de copie | `Copy as text` |
| Fenêtre des raccourcis, titres de groupe | `General`, `Navigation`, `Tasks` |
| Fenêtre des raccourcis, descriptions | `Quit`, `Preferences`, `Keyboard Shortcuts`, `Show the Day view`, `Show the Tomorrow view`, `Show the Reserve view`, `Show the Recurring view`, `Add a task`, `Add a task already struck`, `Undo the last deletion`, `Cancel an edit` |
| Infobulle d'envoi | `Send to the day` |
| Infobulle de renvoi | `Send back to the reserve` |
| Infobulle de verrou | `Freeze the list`, `Unfreeze the list` |
| Infobulle d'ajout de récurrente | `Add a recurring task` |
| Menu principal, nom accessible et infobulle | `Main menu` |
| Menu de ligne, nom accessible et infobulle | `More options` |
| Formulaire récurrent | `Recurring task`, `Task text`, `Days`, `Every two weeks`, `This week`, `Next week`, `Cancel`, `Save`, et depuis le 16 décembre 2026 `Days of the week`, `Every month`, `Day of the month`, `In a shorter month, the last day.`, `Paused` |
| Sous-titre de récurrente une semaine sur deux | `every two weeks`, `this week`, `next week` |
| Sous-titre de récurrente mensuelle | `Every month on day %d` |
| Sous-titre de récurrente en pause | `paused` |
| Vue Jour vide | `The list is empty.` |
| Demain vide | `Nothing is prepared.` |
| Réserve vide | `The reserve is empty.` |
| Récurrentes vides | `No recurring tasks.` |
| Archives vides | `No archived days.` |
| Archives sans correspondance | `No matching days.` |
| Archive illisible | `This archive cannot be read.` |
| Fenêtre Statistiques, en-têtes de colonne | `Day` (contexte `statistics column`, distinct du `Day` de la navigation), `Added`, `Struck`, `Deleted`, `To reserve` |
| Fenêtre Statistiques, ligne de total | `Total` |
| Bannière d'écriture | `Changes could not be saved to disk.` |
| Bannière de conflit | `Two devices changed the data at the same time. Both versions were kept.`, bouton `Open Folder` |
| Bannière de nouveau jour | `A new day has started.` |
| Toast du rejeu refusé | `This task changed on another device.` |
| Toast du fichier pas encore prêt | `The data file is not ready yet. Try again in a moment.` |
| Message bloquant, fichier illisible | `The data file cannot be read.`, `It may still be syncing, or it may be damaged: %s`, `Try Again`, `Set Aside and Start Empty`, `Quit` |
| Message bloquant, fichier disparu | `The data file is missing.`, `No data file was found in this folder: %s`, `Try Again`, `Start Empty`, `Quit` |
| Message bloquant, dossier inaccessible | `Rature cannot reach its data folder.`, `It may have been moved or deleted, or access to it removed: %s`, `Try Again`, `Choose a Folder…`, `Quit` |
| Confirmation de journée vide | `Start from an empty day?`, `Rature brings back what this device last saved, if it still holds a copy.` (au démarrage seulement, avant la phrase suivante), `Changes made on your other synced devices will come back at their next sync.`, `Cancel`, `Start Empty`. En rejoignant un dossier sans donnée locale (§3.17), plus la ligne d'attente de la première synchronisation du dialogue pour rejoindre |
| Message bloquant en cours d'exécution, fichier illisible | mêmes titre et détail qu'au démarrage, `Try Again`, `Set Aside and Save This Device's Data`, `Quit` |
| Message bloquant en cours d'exécution, fichier disparu | mêmes titre et détail qu'au démarrage, `Try Again`, `Save This Device's Data`, `Quit` |
| Confirmation d'écriture des données de l'appareil | `Save this device's data?`, `Changes made on your other synced devices will come back at their next sync.`, `Cancel`, `Save This Device's Data` |
| Dialogue du dossier de données | `Data Folder`, `Rature keeps its data in: %s`, `Choose a Folder…`, `Open Folder`, `Close` |
| Dialogue pour rejoindre, dossier avec données | `Use the data in this folder?`, `Your current data will be set aside as %s, in the previous folder.`, `Use This Folder` |
| Dialogue pour rejoindre, dossier sans `data.json` | `Copy your data to this folder?`, `If this folder is synced, wait until its first sync has finished before copying.`, `Copy Data Here` |
| Dialogue pour rejoindre, lignes communes | `This folder also contains other files.`, `Archives stay in the previous folder: %s` (dossier avec `data.json`, ou dossier qui contient déjà `archive/`), `Cancel` |
| Dialogue pour rejoindre, refus | `This folder cannot be used.`, `Its data file cannot be read: %s`, `Its data file was saved by a newer version of Rature: %s`, `This is already the data folder: %s`, `This folder cannot be read: %s`, `Close` |
| Bouton de fermeture de bannière | `Dismiss` |
| Alerte version future | `This file was saved by a newer version of Rature.`, `Opening it could overwrite data. Update Rature to open this file: %s`, `Quit` |
| Alerte dossier de données inutilisable | `Rature could not use its data folder.`, `Check that this folder can be read and written, and that the disk is not full: %s`, `Quit` au démarrage, `Close` en cours d'exécution |
| Motif de la date longue (titres de la vue Jour et de la fenêtre d'archives, colonne Day des Statistiques, copie texte) | `{weekday} {day} {month}` |
| Motif de la date avec année (barre latérale de la fenêtre d'archives) | `{day} {month} {year}` |
| Motif de la date courte (date d'un item de réserve, §3.3) | `{short_month} {day}`, et `{short_month} {day}, {year}` hors de l'année de la date de référence |
| Compagnon Android (§3.19), écran de permission | `Rature needs access to your files.`, `Its data lives in a folder that your sync tool keeps up to date. Allow "All files access" for Rature.`, `Allow Access` |
| Compagnon Android (§3.19), écran du dossier | `Choose the data folder`, `The folder that your sync tool keeps in sync with your other devices.`, `Folder path`, `Browse…`, `There is no folder at this path.`, `The system did not give the path of the folder. Type it by hand.`, et `Use This Folder` du dialogue pour rejoindre |
| Compagnon Android (§3.19), saisie du jour sur une liste figée | `The list is frozen.` |
| Compagnon Android (§3.19), autre dossier refusé tant qu'un changement n'est pas écrit | `Rature stays on this folder until the changes are saved.` |

Aucun de ces textes ne félicite, n'encourage, ne compte ni ne compare, §2.3.

**Chantier 10.** La bannière de nouveau jour perd sa seconde phrase : à la
détection, rien n'est encore archivé (§2.5). Le changement de `msgid`
invalide sa traduction dans les six catalogues de `po/LINGUAS` (`de`,
`eo`, `es`, `fr`, `pt_BR`, `ru`), à retraduire avec les nouvelles chaînes.
La bannière de quarantaine disparaît avec la quarantaine (§3.6). Les
boutons des dialogues suivent la casse de titre des recommandations GNOME,
comme `Quit` et `Cancel`.

**Noms accessibles.** Ajouté au chantier 8. Chaque bouton à icône seule
porte un nom accessible, lu par un lecteur d'écran : le texte de son
infobulle, ci-dessus. GTK expose l'infobulle comme description, pas comme
nom ; sans nom, le bouton n'est annoncé que par son rôle. Quand l'infobulle
change avec l'état du bouton (rature, verrou), le nom change avec elle. Le
bouton de menu de chaque ligne et celui du menu principal, qui n'avaient
aucun texte, reçoivent la même chaîne en infobulle et en nom. Aucune autre
chaîne n'est créée pour l'accessibilité.

Les noms de jours, dans le sous-titre des lignes récurrentes et sur les
bascules du formulaire, ne figurent pas dans cette liste : ils sont dérivés
de la locale par `strftime` (§3.4), n'entrent jamais au catalogue et sont
donc corrects dans toutes les langues sans traduction à écrire.

**Date longue.** Son motif passe en revanche par le catalogue, avec un
commentaire pour les traducteurs : `strftime` fournit les noms de jour et
de mois, mais l'ordre et les mots de liaison varient d'une langue à
l'autre (« jueves, 29 de octubre » en espagnol,
`{weekday}, {day} de {month}`) ; le français utilise
`{weekday} {day} {month}`, sans zéro initial (« jeudi 5 novembre »). Ajouté
au chantier 8.4. Un seul motif, partagé par toutes les dates longues ; la
barre latérale des archives a le sien, avec l'année et sans le jour de la
semaine (« 5 de octubre de 2026 »). Si la
locale de la langue de l'interface n'est pas installée, le motif du
catalogue n'est pas appliqué : les noms resteraient dans une autre langue
(« Thursday, 29 de October »). La date garde alors le motif source, sans
mots de liaison, dans une seule langue.

Depuis le chantier 11 (ADR 0011), le motif nomme ses parties entre
accolades (`{weekday}`, `{day}`, `{month}`, `{year}`) au lieu de porter des
codes `strftime` : le code du jour sans zéro initial, `%-d`, est une
extension hors des normes C et POSIX, que rien ne garantit ailleurs que
sur le bureau. Le texte affiché sur le bureau est le même, dans les six
langues ; des tests le comparent à l'ancien format, jour par jour.

**Cohérence de langue.** Les noms de jours et les dates longues (titre de la
vue Jour, de la fenêtre d'archives, colonne Day des Statistiques) suivent la
même langue que l'interface, y compris sur une machine où `LANGUAGE` et
`LC_TIME` divergent : le lanceur réaligne `LC_TIME` sur la langue des
messages au démarrage. Si la locale correspondante n'est pas installée sur
la machine, la date peut rester dans une autre langue ; c'est une limite du
système, pas un choix de l'application.

---

### 3.9 Icônes

Noms symboliques du thème Adwaita. **À vérifier un par un dans le thème du
runtime au moment de l'implémentation** : une icône absente s'affiche en
image cassée, et ça ne se voit qu'à l'exécution.

| Rôle | Nom |
|---|---|
| Rayer | `object-select-symbolic` |
| Dérayer | `edit-undo-symbolic` |
| Annuler la dernière suppression | `document-revert-symbolic` |
| Copier la journée en texte | `edit-copy-symbolic` |
| Menu de ligne | `view-more-symbolic` |
| Menu principal | `open-menu-symbolic` |
| Supprimer | `user-trash-symbolic` |
| Renommer | `document-edit-symbolic` |
| Envoyer au jour | `go-next-symbolic` |
| Renvoyer en réserve | `go-previous-symbolic` |
| Figer | `changes-prevent-symbolic` |
| Déverrouiller | `changes-allow-symbolic` |
| Ajouter une récurrente | `list-add-symbolic` |
| Priorité | `starred-symbolic` |

---

### 3.10 Ce que l'interface ne contient pas au chantier 3

Rappel de périmètre, `CLAUDE.md` §4 règle 4.

- Aucun raccourci clavier hors Entrée, Échap et `<primary>q` déjà en place
- Aucune annulation de suppression
- Aucune recherche, aucun export
- Aucune fenêtre de statistiques
- Aucune préférence, aucun écran de réglages
- Aucun ajout direct d'une tâche déjà rayée

---

### 3.11 Raccourcis clavier et fenêtre d'aide

Ajouté au chantier 4. Le jeu se limite à des raccourcis à convention forte ;
rien de propre à l'application au-delà de ce qui existait déjà.

**Accélérateurs.**

| Raccourci | Action | État |
|---|---|---|
| `Entrée` | Ajouter une tâche | déjà en place, §3.2 |
| `Maj+Entrée` | Ajouter une tâche déjà rayée | déjà en place, §3.2 |
| `Échap` | Annuler un renommage en cours | déjà en place, §3.2 |
| `Ctrl+Q` | Quitter | déjà en place |
| `Ctrl+Z` | Annuler la dernière suppression | nouveau, déclenche l'action de §3.2 |
| `Ctrl+1`, `Ctrl+2`, `Ctrl+3`, `Ctrl+4` | Aller à Day, Tomorrow, Reserve, Recurring | `Ctrl+4` et décalage au chantier 7.3 |
| `Ctrl+?`, `F1` | Ouvrir la fenêtre d'aide | nouveau |
| `Ctrl+,` | Ouvrir les préférences | ajouté le 16 décembre 2026, §3.18 |

Rien pour figer la liste ni pour rayer une tâche : aucune touche standard, et
§2.3 veut que la suppression comme la rature restent des gestes explicites, à
la souris ou au menu. `Ctrl+1` à `Ctrl+4` changent seulement la vue
affichée, sans rien sélectionner dans les listes.

**Ordre du panneau.** Les chiffres suivent l'ordre des entrées du panneau
latéral (§3.1). Depuis le chantier 7.3, Tomorrow prend `Ctrl+2`, Reserve
passe de `Ctrl+2` à `Ctrl+3` et Recurring de `Ctrl+3` à `Ctrl+4`. C'est un
changement visible pour qui avait pris l'habitude des anciens chiffres : il
figure dans la rubrique « Changed » du `CHANGELOG.md` de la version qui le
livre.

**Fenêtre d'aide.** Un `AdwShortcutsDialog` chargé depuis un `.ui`, ouvert
par `present`. `GtkShortcutsWindow` est écarté : déprécié depuis GTK 4.18,
et `CLAUDE.md` §9 impose les API stables. `set_help_overlay` n'acceptant
qu'un `GtkShortcutsWindow`, l'action `win.show-help-overlay` et ses
accélérateurs `Ctrl+?` et `F1` sont posés à la main. Trois sections :

- **General** : Quitter, Preferences, Keyboard Shortcuts
- **Navigation** : les quatre vues, dans l'ordre du panneau
- **Tasks** : Ajouter une tâche, Ajouter une tâche déjà rayée, Annuler la
  dernière suppression, Annuler un renommage

Le contenu est entièrement déclaratif, sans logique. L'entrée Keyboard
Shortcuts du menu principal déclenche la même action `win.show-help-overlay`.
Tous les libellés affichés sont en §3.8.

---

### 3.12 Export d'une journée en texte

Ajouté au chantier 4. Un bouton Copy as text (`edit-copy-symbolic`, §3.9)
dans l'en-tête de la vue Jour et dans l'en-tête de la fenêtre d'archives
copie la journée affichée dans le presse-papier, en texte brut. Aucun
fichier, aucun dialogue, aucun retour visible : le style du reste de
l'interface, où l'annulation comme l'ajout ne confirment rien.

- Vue Jour : la journée en cours. Le bouton reste actif même sur une journée
  vide.
- Fenêtre d'archives : la date sélectionnée. Inactif tant qu'aucune date
  lisible n'est affichée.

**Format.**

```
Monday 31 August

[x] 1  finish the meson file
[x] 3  answer Marie
[ ] 2  call the dentist
[ ] 5  take out the bin
```

- Première ligne : la date, format long local, comme le titre de l'en-tête
  du Jour.
- Une ligne vide, puis une ligne par tâche dans l'ordre de `Session.view()`
  (les rayées d'abord, comme à l'écran).
- `[x]` si la tâche est rayée, `[ ]` sinon ; puis le numéro ; puis le texte.
  Deux espaces entre le numéro et le texte. Le numéro n'est ni aligné ni
  recalculé (§2.4).
- Une tâche supprimée n'apparaît jamais, §2.2. Le journal `deletions` non
  plus.
- Journée vide : la date seule, sans ligne vide ni corps.
- Pas de saut de ligne final.

Côté `core`, une fonction pure `day_text(session)` produit ce texte.
`App.day_text` et `App.archived_day_text(date)` l'exposent à l'interface, qui
ne fait que l'écrire dans le presse-papier.

---

### 3.13 Recherche dans les archives

Ajoutée au chantier 4. Un `GtkSearchEntry` en tête de la barre latérale de la
fenêtre d'archives (§3.5), texte d'invite en §3.8. Il **filtre la liste des
dates** : ne restent affichées que les journées contenant au moins une tâche,
rayée ou en cours, dont le texte correspond à la requête. L'ordre est celui
d'`App.archives()`, du plus récent au plus ancien, jamais retrié. Rien
d'autre ne change dans la barre latérale : pas de compteur, pas d'aperçu,
pas de résumé à côté d'une date, §3.5 reste vrai.

**Correspondance.** Sous-chaîne, insensible à la casse **et aux accents**.
Les deux côtés sont normalisés de la même façon : décomposition Unicode NFKD,
retrait des marques diacritiques, puis `casefold`. Taper `reparer` trouve
donc `réparer`. La requête est débarrassée de ses espaces de début et de fin
avant comparaison. C'est un écart assumé avec le dédoublonnage du passage du
jour (§2.5 point 3, « accents conservés ») : une recherche tolère l'à-peu-près,
un dédoublonnage non.

**Périmètre.** Seul le texte des tâches est recherché. Jamais la date, jamais
le journal `deletions` : §2.2 et §2.6 interdisent d'exposer son contenu sous
quelque forme que ce soit, recherche comprise. Une tâche supprimée n'est donc
jamais trouvée.

**Requête vide.** Toutes les dates, exactement le comportement d'avant la
fonctionnalité, journaux illisibles compris.

**Zéro résultat.** La barre latérale affiche un `AdwStatusPage`, texte
`No matching days.` en §3.8. Le panneau de contenu est vidé, aucune journée
n'est montrée, et le bouton Copy as text redevient inactif (§3.12).

**Sélection.** Après application du filtre, si la date affichée figure encore
dans la liste réduite elle reste sélectionnée ; sinon la première date
restante est sélectionnée et affichée. Quand la requête est effacée, la liste
complète revient et la date affichée, s'il y en a une, reste sélectionnée.

**Au fil de la frappe.** Le filtre s'applique à chaque modification de la
zone de saisie, après un court délai anti-rebond. La fenêtre garde en mémoire
les archives déjà analysées pour toute sa durée de vie, afin de ne pas
relire chaque fichier à chaque caractère. La fenêtre étant reconstruite à
chaque ouverture (§3.5), ce cache ne survit jamais à une modification du
dossier d'archives.

**Archive illisible.** Une archive qui ne se lit pas ne peut pas être
comparée : elle est absente des résultats dès qu'une requête est saisie. Elle
n'apparaît que dans la liste non filtrée, où la sélectionner affiche le texte
neutre prévu en §3.5. Une archive illisible ne fait jamais échouer la
recherche entière.

**Pas de mise en évidence.** Le panneau de contenu rend la journée comme en
§3.5, sans marquer les tâches qui correspondent. La date filtrée suffit à
indiquer où regarder.

**Lecture seule.** Comme le reste de la fenêtre, la recherche ne modifie rien
sur le disque.

Côté `core`, une fonction pure travaille sur le contenu des archives.
`App.search_archives(query)` rend les dates correspondantes, du plus récent
au plus ancien, dans le même ordre qu'`App.archives()`. Une requête vide ou
uniquement composée d'espaces rend la même liste qu'`App.archives()`.

---

### 3.14 Fenêtre Statistiques

Ajoutée au chantier 4. Périmètre produit en §2.6 : lecture seule, sur les
archives, **rien que des nombres, aucune appréciation**. Cette section fixe
la forme.

Fenêtre distincte, un `AdwWindow` comme la fenêtre d'archives, ouverte depuis
l'entrée Statistics du menu principal (§3.1). Rien n'y est modifiable, aucun
bouton d'action, aucun contrôle : pas de sélecteur de période, pas de
graphique, pas de couleur qui distingue une valeur d'une autre. Un tableau,
et c'est tout. La période, c'est l'ensemble des archives ; la répartition
dans le temps, ce sont les lignes ; le « par période » de §2.6, c'est la
ligne de total.

**Le tableau.** Une ligne par journée archivée, du plus récent au plus
ancien, exactement l'ordre d'`App.archives()`. Cinq colonnes, en-têtes en
§3.8 :

```
┌────────────────────┬───────┬────────┬─────────┬────────────┐
│ Day                │ Added │ Struck │ Deleted │ To reserve │
├────────────────────┼───────┼────────┼─────────┼────────────┤
│ Sunday 30 August   │   7   │   5    │    1    │     2      │
│ Saturday 29 August │   4   │   4    │    0    │     0      │
│ Friday 28 August   │   9   │   6    │    2    │     1      │
├────────────────────┼───────┼────────┼─────────┼────────────┤
│ Total              │  20   │   15   │    3    │     3      │
└────────────────────┴───────┴────────┴─────────┴────────────┘
```

- **Day** : la date de la journée en format long local avec le jour de la
  semaine (format traduisible, §3.8), comme les titres d'en-tête de la vue Jour et de la
  fenêtre d'archives.
- **Added** : `len(day.tasks) + len(day.deletions)`, c'est à dire toute
  tâche ayant reçu un numéro ce jour-là et restée dans la journée,
  rayée, en cours ou supprimée. Ce n'est pas `day.counter - 1` : une tâche
  renvoyée en réserve (§2.5, chantier 7.2) ou décalée vers Demain
  (chantier 7.3) a consommé un numéro sans laisser de trace. Le
  journal `deletions` n'est utilisé que pour son **nombre d'entrées**,
  jamais pour leur texte (§2.2, §2.6).
- **Struck** : les tâches `done` de la journée archivée. Une tâche rayée
  puis supprimée ne compte pas ici : elle a disparu de la journée
  archivée (§3.5) et n'est comptée que dans Deleted.
- **Deleted** : `len(day.deletions)`.
- **To reserve** : les tâches de la journée archivée qui ne sont ni faites
  ni issues d'une récurrente. C'est ce que le passage du jour renvoie en
  réserve (§2.5 points 2 et 3), **avant** son dédoublonnage. Le nombre
  exact déplacé n'est pas dans l'archive : elle est écrite avant le
  déplacement, et le dédoublonnage n'y laisse pas de trace. Ce comptage
  peut donc dépasser d'une unité ou deux le nombre réellement ajouté à la
  réserve, uniquement quand deux textes identiques y coexistaient. Écart
  assumé : §2.6 demande des nombres, pas une comptabilité au corps près.

Les cinq colonnes sont des comptages **indépendants**. Elles ne se
partitionnent pas : `Added` n'est pas la somme des autres, et `To reserve`
recoupe les tâches non rayées.

**Ligne de total.** Une dernière ligne `Total` (§3.8) somme chaque colonne
sur toutes les journées listées. Aucune moyenne, aucun ratio, aucune
projection : §2.6 interdit toute valeur présentée comme un objectif.

**Archive illisible.** Ignorée, silencieusement, comme pour la recherche
(§3.13) : elle n'a pas de ligne et n'entre dans aucun total. Une archive
qui ne se lit pas ne fait jamais échouer la fenêtre entière.

**Aucune archive.** Un `AdwStatusPage`, texte `No archived days.` (§3.8),
à la place du tableau.

**Rien n'est poussé.** La fenêtre ne s'ouvre que sur action de
l'utilisateur, ne notifie jamais, ne se rouvre pas seule, et n'apparaît
dans aucune autre vue. §2.6 : un chiffre qu'on va chercher est une
consultation ; poussé, il devient un commentaire.

**Rafraîchissement.** Ajouté au chantier 8. Une fenêtre Statistiques
ouverte se reconstruit quand une journée est archivée, aux deux moments
de §3.5 (premier geste du jour, rechargement qui apporte une journée plus
récente) : la nouvelle ligne apparaît en tête et
la ligne de total suit. Une fenêtre qui affichait `No archived days.`
passe au tableau. Avant la fusion, c'était le seul événement qui changeait les archives
pendant que l'application tourne ; depuis l'ADR 0010, une archive qui
existe déjà peut aussi changer en se fusionnant : la fenêtre n'est pas
rafraîchie, le changement se voit à sa prochaine ouverture (limite
acceptée, additif A5 de `CADRAGE-FUSION.md`). Par ailleurs, rayer, dérayer, ajouter ou supprimer une tâche
ne touche que la journée en cours, que la fenêtre ne montre pas (§2.6).
Rien n'attire l'attention sur le changement : ni mise en évidence de la
nouvelle ligne, ni animation, ni retour en haut du défilement, ni
fenêtre ramenée au premier plan. La fenêtre reste exacte, elle ne
signale rien, conformément au paragraphe ci-dessus.

Côté `core`, une fonction pure `day_counts(day)` rend les quatre nombres
d'une journée (un petit dataclass de compteurs). `App.statistics()` les
expose à l'interface sous la forme d'une liste `(date, compteurs)` du plus
récent au plus ancien, dans le même ordre qu'`App.archives()`, les archives
illisibles omises. Les totaux se somment dans l'interface, ils n'ont pas
besoin de `core`.

---

### 3.16 Vue Demain

Ajoutée au chantier 7.3, règles produit en §2.5 et §2.7.9. Le numéro §3.15
n'est pas réutilisé : il désignait la boîte de dépôt, retirée, et
l'ADR 0007 le cite encore.

```
┌────────────────────────────────────────────────────┐
│  Tomorrow                                          │
├────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────┐  │
│  │  water the plants                            │  │
│  │  weekly backup                               │  │
│  └──────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────┐  │
│  │  ←   call the insurance              ★   ⋮   │  │
│  │  ←   book the train                      ⋮   │  │
│  └──────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────┤
│  [ Add a task for tomorrow…                     ]  │
└────────────────────────────────────────────────────┘
```

**Structure.** Même squelette que la vue Jour : `AdwToolbarView`, en-tête,
deux listes empilées dans un `GtkScrolledWindow`, barre de saisie en pied.
Le titre est `Tomorrow`, **sans date** : Demain n'est pas une date (§2.5).
L'en-tête ne porte aucun bouton : ni copie texte (§3.12), ni annulation de
suppression (§2.7.9), ni verrou, Demain n'en a pas.

**Récurrentes dues.** Le bloc du haut liste les récurrentes dues à la date
de référence plus un jour, dans l'ordre d'injection (§2.5). Lecture seule :
texte seul, sans numéro, sans bouton, sans menu, sans glissement. Ni cible
de dépôt, ni réordonnables. La liste vient de `core`, l'interface ne calcule
ni jour ni parité. Un bloc vide n'est pas affiché, comme en §3.2.

Depuis le 16 décembre 2026 (§2.5, ADR 0012), le bloc change sur trois
points :

```
│  │  water the plants            Skip Tomorrow   │  │
│  │  weekly backup  (grisée)           Restore   │  │
│  │  call the dentist                            │  │
```

- **Sauter.** Chaque récurrente porte un bouton plat `Skip Tomorrow`, à
  droite. La ligne reste à sa place, atténuée, et le bouton devient
  `Restore`, qui annule le saut. Toujours ni numéro, ni menu, ni
  glissement. Le saut vaut pour le lendemain de la date de référence, que
  `core` calcule quand la ligne est construite et que la vue lui rend au
  clic (§2.5) ; au passage du jour, la récurrente n'est pas injectée, et
  rien ne change pour les fois suivantes
- **Pause.** Une récurrente en pause n'apparaît pas dans le bloc
- **Items programmés.** À la suite des récurrentes, les items de réserve
  que le passage du jour ferait entrer demain (§2.5), dans l'ordre de la
  réserve : texte seul, sans date, sans bouton. Pour changer ou retirer
  la date, on passe par la réserve (§3.3)

La vue vide (ci-dessous) tient compte des items programmés : elle ne
s'affiche que sans tâche préparée, sans récurrente due et sans item
programmé.

**Tâches préparées.** Le bloc du bas, dans l'ordre de la liste `tomorrow`.
Une ligne :

- `←` à gauche, renvoyer en réserve (§2.5), même bouton et même infobulle
  qu'en §3.2. Présent sur toutes les lignes : une tâche préparée n'est
  jamais rayée ni issue d'une récurrente. Le dépôt de la ligne sur l'entrée
  Reserve du panneau latéral appelle **la même méthode de la fenêtre** que
  le bouton, comme en §3.2. La cible l'accepte toujours
- **aucun numéro** et **aucun bouton de rature** (§2.4, §2.5)
- l'icône de priorité dans sa colonne, puis le menu de ligne, comme en §3.2

**Menu de ligne** : Rename, `Mark as priority` ou `Remove priority`,
`Move to today`, puis Delete. Le renommage est en place, comme en §3.2.
Delete est **définitif**, sans journal ni annulation (§2.7.9).

**Ramener dans la journée.** L'entrée `Move to today`, ou le dépôt de la
ligne sur l'entrée Day du panneau latéral, appellent **la même méthode de la
fenêtre**. La tâche entre en fin de journée avec le numéro suivant (§2.5).
Quand la liste du jour est figée, l'entrée de menu est insensible, et la
cible refuse le dépôt et ne s'illumine pas, comme pour un élément de réserve
(§3.3).

**Réordonner.** Glisser-déposer à l'intérieur du bloc des tâches préparées,
mêmes règles qu'en §3.2 et §3.3 : moitié haute, devant la ligne visée ;
moitié basse, devant la suivante ou en fin de liste. Toujours disponible.

**Ajouter.** `Add a task for tomorrow…` (§3.8). Mêmes règles que la vue
Jour : Entrée ajoute en fin de liste, la zone se vide, **garde le focus**,
et la liste défile jusqu'à la nouvelle tâche. Maj+Entrée ajoute
normalement : on ne raye pas dans Demain. Un texte vide après suppression
des espaces n'ajoute rien. Jamais insensible, figer la journée ne concerne
pas Demain.

**Annulation.** `Ctrl+Z` garde son effet de §3.11 depuis cette vue : il
restaure la dernière suppression faite sur cet appareil (§3.2), dans la
journée. Il ne
restaure jamais une tâche supprimée dans Demain, qui n'a pas de journal.

**Vue vide.** Un `AdwStatusPage` sans icône, texte `Nothing is prepared.`
(§3.8), quand il n'y a ni tâche préparée ni récurrente due. Il remplace les
deux blocs, jamais la barre de saisie.

**Ce que la vue ne montre pas.** Aucune date, aucun compteur, aucune
indication sur ce que deviendra la liste. Rien n'annonce son entrée dans la
journée au passage du jour : la bannière de §3.1 reste inchangée.

---

### 3.17 Dossier de données et synchronisation

Ajoutée au chantier 10, règles produit en §2.9, décisions dans l'ADR 0009,
fusion dans l'ADR 0010.

**Choisir le dossier.** L'entrée Data Folder… du menu principal ouvre un
`AdwAlertDialog` qui donne le chemin du dossier courant, avec `Choose a
Folder…`, `Open Folder` et `Close`. `Choose a Folder…` ouvre le sélecteur
du portail (`Gtk.FileDialog.select_folder`) : aucune permission de système
de fichiers n'est ajoutée au manifeste. Le chemin rendu par le portail est
gardé dans la clé GSettings `data-folder` ; vide, c'est le dossier par
défaut. Aucun bouton ne ramène au dossier par défaut, pour les raisons de
§3.6, situation 2. Pour arrêter de synchroniser, on arrête l'outil de
synchronisation : les données restent dans le dossier choisi.
`Open Folder` ouvre le dossier dans le gestionnaire de fichiers
(`Gtk.FileLauncher`), comme le bouton de la bannière de conflit.

**Rejoindre le dossier choisi.** Un second `AdwAlertDialog` dit ce qui va
se passer, avant d'écrire quoi que ce soit. Le dossier est examiné en
ignorant les entrées propres à Syncthing (`.stfolder`, `.stignore`,
`.stversions`), sans quoi aucun dossier Syncthing ne serait jamais vide.

- **Le dossier contient un `data.json` lisible** : `Use the data in this
  folder?`. Ce fichier est pris tel quel ; le fichier local est copié
  sous un nom daté, `data.json.<AAAAMMJJ-HHMMSS>.bak`, dans l'ancien
  dossier, et le dialogue donne ce nom. Une copie, jamais un renommage :
  `data.json` reste dans l'ancien dossier, qui peut être synchronisé avec
  d'autres appareils (issue #235). Pas de fusion. Les archives locales
  restent dans l'ancien dossier, et le dialogue l'affiche avec la ligne
  `Archives stay in the previous folder: %s`
- **Le dossier ne contient pas de `data.json`** : `Copy your data to
  this folder?`. Le dialogue demande d'attendre la fin de la première
  synchronisation avant de copier, sinon les données locales partiraient
  sur un dossier qui s'apprête à recevoir celles de l'autre appareil.
  `data.json` est copié. `archive/` n'est copié que si le dossier choisi
  n'en contient pas : des archives laissées dans l'ancien dossier
  deviendraient invisibles dans Archives et Statistiques, puisqu'aucun
  bouton n'y ramène. Écart avec l'ADR 0009, noté dans son addendum
- **Le dossier n'a pas de `data.json` mais contient déjà `archive/`** :
  rien n'est copié dans `archive/`. Pendant la première synchronisation,
  l'outil livre les fichiers dans n'importe quel ordre, et des archives de
  l'autre appareil peuvent arriver avant `data.json` : les copier les
  écraserait. Les archives locales restent dans l'ancien dossier, et le
  dialogue l'affiche avec la ligne `Archives stay in the previous folder:
  %s`
- **Dans tous les cas** : si le dossier contient d'autres fichiers visibles,
  le dialogue le dit
- **Le `data.json` du dossier est illisible ou écrit par une version plus
  récente** : le dossier est refusé, avec le motif, et rien ne change
- **Le dossier est le dossier de données courant**, quel que soit le
  chemin rendu par le portail : refusé, avec le motif, et rien ne change.
  Le rejoindre ne changerait rien : on prendrait le fichier même qu'on
  quitte, en le copiant à côté de lui

L'examen n'écrit rien dans le dossier, pas même la sauvegarde avant
migration de §2.7.10 : elle se fait au chargement qui suit la jonction.

Le dossier est examiné de nouveau à la confirmation (§2.9). S'il a changé
depuis que le dialogue s'est ouvert, rien n'est écrit et le dialogue se
rouvre sur ce qu'il contient désormais : le nouveau constat, ou le refus et
son motif. L'utilisateur confirme de nouveau, ou annule.

Après avoir rejoint, les données sont rechargées depuis le nouveau
dossier, toutes les vues se reconstruisent et la pile d'annulation se vide
(§3.2) : ce ne sont plus les mêmes données. La copie privée (§2.9)
repart de zéro. Rejoindre ne fusionne pas : un dossier qui a déjà des
données est pris tel quel, la fusion en rejoignant est hors périmètre
(ADR 0010). Les fenêtres Archives et
Statistiques ouvertes se ferment : elles montraient les archives de l'ancien
dossier, on les rouvre depuis le menu. `Cancel` ne change rien.

**Sans donnée locale lisible.** Deux parcours : `Choose a Folder…` depuis
le message d'un dossier inaccessible (§3.6, situation 2), et le premier
lancement avant tout geste, où le dossier de données n'existe pas encore.
Le second est le parcours principal de `docs/SYNCING.md` : une deuxième
machine neuve rejoint le dossier synchronisé. Même examen du dossier, mais
rien à mettre de côté ni à copier, et le dialogue ne parle pas de mise de
côté. Un dossier qui contient un `data.json` lisible est pris tel quel. Un
dossier sans `data.json` mène à la confirmation de journée vide de §3.6,
qui reçoit ici aussi la ligne `If this folder is synced, wait until its
first sync has finished before copying.` : sur une deuxième machine neuve,
un dossier encore vide est le plus souvent un dossier dont la première
synchronisation n'est pas finie, et la journée vide partirait vers l'autre
appareil. Après confirmation, la journée vide s'écrit tout de suite dans ce
dossier (§3.6). Un dossier refusé ramène au message, ou laisse le premier
lancement tel quel.

**Copies de conflit.** Rature cherche les noms de copie de conflit de §2.9
(Syncthing et pCloud) à côté
de `data.json` et dans `archive/` à chaque lecture du fichier principal :
au démarrage, à chaque relecture avant un geste, au retour du focus et à
la relecture automatique (§3.1), et après chaque écriture. La bannière de conflit (§3.6) s'affiche
tant qu'une copie existe et disparaît à la première de ces vérifications
qui n'en trouve plus. Son bouton `Open Folder` ouvre le dossier de
données. La bannière ne se ferme pas, Rature ne lit, ne fusionne et ne
supprime jamais une copie de conflit.

**Toast du rejeu refusé.** Un `AdwToast` dans un `AdwToastOverlay` de la
fenêtre principale, durée par défaut, sans bouton. Même toast pour un geste
et pour une annulation refusés (§2.9, §3.2). Une seule ligne au journal, au
niveau `INFO`, sans texte de tâche.

**Documentation utilisateur.** `docs/SYNCING.md`, à laquelle le README
renvoie, explique la mise en place avec Syncthing et avec pCloud : dossier
vide sur la deuxième machine, attente de la première synchronisation (pour
pCloud, que `data.json` soit arrivé avant `Use This Folder`), et
l'exclusion des fichiers temporaires de l'écriture atomique laissés par un
plantage (`.*.tmp`), pour qu'ils ne partent pas sur les autres appareils :
motif `.stignore` pour Syncthing, liste d'exclusions de pCloud, à régler
sur chaque machine.

**Ce que l'interface ne contient pas.** Ni état de synchronisation, ni
indicateur d'appareil connecté, ni date de dernière synchronisation, ni
résolution de conflit, ni trace de fusion, ni copie privée visible : Rature ne sait pas ce que fait l'outil de
synchronisation et ne prétend pas le savoir.

---

### 3.18 Préférences et journal détaillé

Ajoutée le 16 décembre 2026, sur décision de VertOurs (U5 du cadrage du
même jour). Motif : un problème de synchronisation entre appareils se
comprend après coup, et le journal habituel, sur la sortie d'erreur au
niveau `INFO`, n'en dit pas assez. Aucun changement du format de données.

**Préférences.** L'entrée Preferences du menu principal (§3.1), ou
`Ctrl+,` (§3.11), ouvre un `AdwPreferencesDialog` : une page, un groupe
`Troubleshooting`, deux lignes. Rien d'autre n'y figure : les préférences
n'existaient pas avant ce journal, et le dossier de données garde son
entrée de menu (§3.17).

- `Detailed Log` : un interrupteur (`AdwSwitchRow`), lié à la clé
  GSettings `detailed-log`, **désactivée par défaut**. Le sous-titre dit
  ce que le journal contient et ce qu'il ne contient jamais (§3.8)
- `Open Log Folder` : une ligne activable qui ouvre le dossier des
  journaux dans le gestionnaire de fichiers (`Gtk.FileLauncher`, comme le
  dossier de données, §3.17). Le dossier est créé s'il n'existe pas
  encore. Un échec ne va qu'au journal

**Effet immédiat.** L'application suit la clé, pas l'interrupteur : au
démarrage, avant d'ouvrir les données, et à chaque changement, qui que ce
soit qui change la clé. Activée, le journal détaillé démarre tout de
suite et note d'où il part (version, dossier de données, ce que la mémoire
contient, en nombres). Désactivée, il s'arrête tout de suite ; son fichier
reste. Réactivé pendant la même session, il reprend dans le même fichier,
ou dans un nouveau si l'utilisateur a supprimé le fichier entre-temps.
Après avoir rejoint un autre dossier (§3.17), le journal note le nouveau
dossier de la même façon.

**Variable d'environnement.** `RATURE_DETAILED_LOG` à `1`, `true`, `yes`
ou `on` (casse indifférente) démarre le journal détaillé dès le lancement,
avant GTK et avant toute lecture des réglages : c'est le moyen de
comprendre un démarrage qui échoue, quand les préférences sont hors
d'atteinte. Le journal dure alors toute l'exécution, quoi que dise
l'interrupteur. Toute autre valeur est ignorée. La variable
`RATURE_LOG_LEVEL` (chantier 6) ne change pas : elle règle le niveau de la
sortie d'erreur, pas celui du fichier.

**Les fichiers.**

- **Où** : `logs/` dans le dossier d'état de l'appareil,
  `$XDG_STATE_HOME/rature/`, sinon `~/.local/state/rature/` ; sous
  Flatpak, `~/.var/app/io.github.vertours.Rature/.local/state/rature/logs/`.
  À côté de la copie privée (§2.9), jamais dans le dossier de données :
  un journal ne doit pas partir sur les autres appareils. Il n'existait
  aucun fichier de journal avant celui-ci : le journal habituel va sur la
  sortie d'erreur (`journalctl`), et y reste
- **Un fichier par session**, nommé d'après l'instant où il démarre :
  `rature-AAAAMMJJ-HHMMSS.log`, puis `-2`, `-3` si le nom est pris.
  Droits `0o600`, dossier `0o700` : le fichier contient des chemins et
  des identifiants
- **5 Mo au plus par fichier.** Un fichier plein est fermé et la session
  continue dans un nouveau, qui s'ouvre sur `continued from <nom>` : ce
  sont les lignes les plus récentes qu'il ne faut pas perdre. Une session
  très longue laisse donc plusieurs fichiers
- **Les 10 derniers** sont gardés : chaque nouveau fichier retire les
  plus anciens au-delà de dix. Seuls les noms exacts ci-dessus sont
  retirés, jamais un lien symbolique ni un autre fichier
- **Niveau `DEBUG`**, heure locale à la milliseconde **avec son décalage
  horaire** : deux journaux de deux appareils se lisent côte à côte
- Un journal qui ne peut pas être créé ou écrit ne bloque rien : un
  avertissement sur la sortie d'erreur, puis Rature continue sans lui

**Contenu.** Jamais le texte d'une tâche, d'un item ou d'une récurrente,
sous aucune forme : des identifiants, des numéros et des nombres. Un test
joue tous les gestes et vérifie qu'aucun texte n'atteint le journal.

- en tête de chaque fichier, fichier de suite compris : version de
  Rature, version du format de données, version de Python, Flatpak ou
  non. Puis, au démarrage du journal seulement : les versions de GTK et
  de libadwaita
- le dossier de données : son chemin, par défaut ou choisi, et, pour un
  chemin rendu par le portail (`/run/user/…/doc/…`), le chemin réel sur
  l'hôte quand le portail le donne (attribut
  `user.document-portal.host-path`, documentation de xdg-desktop-portal)
- ce que la mémoire contient à l'ouverture, en nombres : date de la
  journée, tâches, suppressions, compteur, figée ou non, réserve, Demain,
  récurrentes, traces, empreinte du fichier, archives en attente
- **chaque lecture** d'un fichier (principal, archive, copie privée) :
  chemin, taille, date de modification du fichier. Cette date est celle
  que l'outil de synchronisation recopie depuis l'appareil d'origine :
  elle dit d'où vient une version
- **chaque écriture** : chemin et taille ; pour le fichier principal, la
  date de la journée et l'empreinte écrite
- **chaque fusion** : les dates des deux versions et du résultat, si le
  résultat diffère du fichier et s'écrit ; les nombres de §2.9 restent au
  niveau `INFO`
- **chaque passage du jour** : les deux dates (`INFO`, comme avant) et les
  nombres de tâches de la journée finie et de celle qui s'ouvre
- **chaque geste** (§2.9) : son nom, l'identifiant visé, et ce qu'il a
  créé (identifiant, numéro pour une tâche du jour)
- **les refus de §3.6** : un refus métier avec son genre (`LockedError`,
  `KeyError`, `ValueError`), un rejeu refusé avec le nom du geste, un
  geste fait pendant l'attente du fichier, et la réponse donnée à chaque
  message bloquant, en anglais quelle que soit la langue de l'interface
- **chaque erreur système avec sa cause** : nom et numéro de l'`errno`,
  et son texte (`EACCES (13): Permission denied`), y compris pour un geste
  dont l'écriture échoue ailleurs que sur le fichier lui-même (dossier
  impossible à créer, archive)

**Même désactivé**, toute ligne du journal habituel qui rapporte une
erreur système donne désormais cette cause, à commencer par `cannot reach
the data folder` : « dossier inaccessible » seul ne distinguait pas un
dossier disparu d'un accès retiré ou d'un portail qui ne répond plus. Un
fichier ou une copie privée qui ne se charge pas donne le genre de
l'erreur, jamais son message, qui peut citer le contenu du fichier.

**Limites connues**, acceptées :

- la relecture automatique (§3.1) lit le fichier toutes les 5 secondes :
  une ligne par lecture, environ 2,5 Mo par jour de fenêtre ouverte. Dix
  fichiers de 5 Mo couvrent une vingtaine de jours
- un journal activé en cours de session ne dit rien de ce qui précède
- les fichiers ne sont jamais envoyés nulle part ni affichés dans
  l'application : c'est l'utilisateur qui les ouvre, les joint à un
  rapport de bogue et les supprime

---

### 3.19 Compagnon Android

Ajoutée au chantier 11, règles produit en §2.10, décisions dans
l'ADR 0011. L'interface est écrite avec Flet ; la logique de chaque écran
vit dans un module de présentation sans import de Flet, testé comme
`core`, et la vue reste mince (ADR 0002, ADR 0011). §2.3 s'applique en
entier : ni compteur, ni félicitation, ni confirmation avant une
suppression.

**Icône.** Celle du bureau, une seule source :
`data/icons/hicolor/scalable/apps/io.github.vertours.Rature.svg`, que
`android/stage.py` copie avant la construction. Android découpe ses icônes
à sa propre forme : le dessin y tient en entier, sur un fond gris clair
(`#deddda`, palette GNOME), la page de l'icône étant blanche. L'écran de
démarrage, faute d'image propre, montre la même icône : même fond en
thème clair, fond sombre par défaut de Flet en thème sombre. Ajouté le
6 décembre 2026.

**Un écran à la fois**, dans cet ordre de priorité :

1. **Permission.** Sans « Accès à tous les fichiers » : un titre, une
   phrase, un bouton `Allow Access` qui ouvre l'écran de la permission
   d'Android. Au retour au premier plan, l'état est relu : accordée, le
   compagnon passe à la suite sans autre geste
2. **Dossier.** Sans dossier choisi, ou à la demande (`Data Folder…`,
   ci-dessous) : un champ qui porte le chemin, `Browse…` qui ouvre le
   sélecteur de dossier du système et remplit le champ, `Use This Folder`
   qui ouvre ce dossier. Le champ se saisit aussi à la main : le sélecteur
   ne rend pas toujours un vrai chemin (constaté le 6 décembre 2026 : sur
   un téléphone, il a rendu un identifiant à la place du dossier). Ce
   qu'il rend va dans le champ ; si ce n'est pas un dossier, le champ le
   dit aussitôt, en dessous (`The system did not give the path of the
   folder. Type it by hand.`). Choisir un dossier vaut un
   démarrage sur ce dossier (§2.9) : rien n'y est écrit, sauf ce qu'un
   démarrage écrit lui-même, la fusion de la copie privée si elle diffère
   du fichier et la sauvegarde avant migration (§2.7.10). Un champ vide
   ne choisit rien. Un chemin derrière lequel il n'y a pas de dossier
   (inexistant, pas absolu, un fichier, ou que le système refuse) est
   refusé dès `Use This Folder` : l'écran reste, le champ dit pourquoi
   (`There is no folder at this path.`), rien n'est retenu de ce chemin,
   et le dossier ouvert, s'il y en a un, le reste. Le choix d'un dossier
   qui existe est retenu même quand ses données ne s'ouvrent pas : le
   message bloquant prend alors la suite, le temps que l'outil de
   synchronisation apporte les données. Un dossier retenu à un lancement
   précédent et disparu depuis donne le message bloquant, pas ce refus.
   `Use This Folder` sur le dossier déjà retenu ramène aux vues sans rien
   relancer ; derrière un message bloquant, il vaut `Try Again`, y compris
   quand c'est ce dossier lui-même qui a disparu : il ramène au message
   bloquant, jamais au refus ci-dessus. Le dossier déjà retenu se
   reconnaît par son identité, pas par le texte du chemin : Android
   atteint le stockage partagé par plusieurs chemins. Le refus affiché
   sous le champ s'efface quand le champ est validé vide, et ne survit pas
   à un passage par l'écran de permission.
   Ce qu'une écriture ratée a laissé en mémoire n'est jamais abandonné :
   tant que le bandeau d'échec d'écriture est affiché, un autre dossier
   est refusé, le compagnon revient aux vues du dossier ouvert et le dit
   d'un message bref (ci-dessous) ; un chemin mal saisi est refusé comme
   ci-dessus, sur l'écran du dossier. Fermer
   l'application reste le seul moyen de renoncer à ce changement
3. **Message bloquant.** Les situations 1, 2 et 4 de §3.6, avec leurs
   titres et leurs détails, et deux boutons : `Try Again`, qui relit sans
   rien écrire, et `Choose a Folder…`. Aucune sortie qui écrit, et pas de
   fermeture de l'application (§2.10). Au retour au premier plan, le
   compagnon réessaie de lui-même, comme `Try Again` ; la relecture des
   5 secondes, elle, ne tourne pas derrière ce message
4. **Les vues.** Une barre de navigation en bas, `Day` et `Reserve`

**En-tête des vues.** Le titre, puis à droite un menu (`Main menu`) dont la
seule entrée est `Data Folder…` : elle ramène à l'écran du dossier, qui
porte le chemin courant. C'est le seul réglage du compagnon (§2.10).

**Vue Jour.** En tête, la date longue de la journée (§3.8) et, avant le
menu, le bouton `Undo delete`, insensible quand rien n'est annulable sur
cet appareil (§3.2). Au centre, les deux blocs de §3.2 dans l'ordre de
`Session.view()` : rayées au-dessus, en cours en dessous, un bloc vide
n'est pas affiché. En pied, la zone de saisie `Add a task…`.

Une ligne : le numéro (`task.num`, jamais recalculé), le texte, barré si
la tâche est rayée, l'icône de priorité si elle est prioritaire, le bouton
qui raye ou déraye, puis le menu de ligne, avec les textes du bureau
(`Priority`, `Strike through`, `Undo the strike`, `More options`).
Supprimer n'est jamais un bouton de ligne (§2.2, §3.2) : c'est la
dernière entrée du menu, après `Mark as priority` ou `Remove priority` et
`Send back to the reserve`.
Cette dernière n'existe que là où §3.2 l'autorise : tâche en cours, non
issue d'une récurrente. Sur le bureau c'est un bouton de ligne ; sur un
écran de téléphone, la ligne ne garde qu'un bouton, celui qui raye.

Ajouter : la touche d'envoi du clavier ajoute, la zone se vide et garde le
focus (§3.2). Un texte vide n'ajoute rien. Un ajout dont l'écriture
échoue est dans la liste, derrière le bandeau (§3.6 situation 3) : la
zone se vide aussi, sinon un second appui l'ajouterait deux fois. La
règle vaut pour la zone de la Réserve. Sur une liste figée, la zone
est insensible et son texte d'invite devient `The list is frozen.` : le
compagnon n'a pas de bouton de verrou pour le dire.

**Vue Réserve.** En tête, le titre `Reserve` et le menu. La liste de la
réserve dans son ordre, sans date (§3.3).
Une ligne : le texte, l'icône de priorité, le bouton `Send to the day`,
insensible quand la liste du jour est figée, puis le menu de ligne :
`Mark as priority` ou `Remove priority`. En pied, la zone de saisie
`Add to the reserve…`. Pas de suppression depuis la réserve (§2.10), donc
pas de bouton `Undo delete` dans cette vue. Chaque vue a sa propre zone de
saisie : ce qui est tapé dans l'une y reste pendant que l'autre est à
l'écran.

**Vues vides.** `The list is empty.` et `The reserve is empty.`, sans
icône ; la zone de saisie reste utilisable.

**Messages non bloquants.** Les textes de §3.8 :

- échec d'écriture (§3.6 situation 3) : `Changes could not be saved to
  disk.`, un bandeau affiché tant que la dernière écriture a échoué
- geste refusé sur des données changées ailleurs (§2.9) : `This task
  changed on another device.`, un message bref
- geste fait pendant qu'un fichier illisible ou disparu est attendu
  (§3.6) : `The data file is not ready yet. Try again in a moment.`, un
  message bref ; le geste n'est pas écrit, et le texte en cours de saisie
  reste dans la zone
- nouveau jour passé pendant que l'application est ouverte : `A new day
  has started.`, un message bref, là où le bureau a une bannière à fermer
- autre dossier refusé tant qu'un changement n'est pas écrit (écran 2) :
  `Rature stays on this folder until the changes are saved.`, un message
  bref

Un seul message bref à la fois : le plus récent remplace le précédent. Le
bandeau d'échec d'écriture ne dépend pas d'eux.

**Ce que le compagnon ne contient pas.** Ni état de synchronisation, ni
date de dernière synchronisation (§3.17) ; ni bannière de copies de
conflit, que le bureau montre ; ni Demain, ni récurrentes, ni archives, ni
statistiques, ni réglage autre que le dossier (§2.10).

**Textes.** Ceux de §3.8, qui liste aussi les chaînes propres au
compagnon.
