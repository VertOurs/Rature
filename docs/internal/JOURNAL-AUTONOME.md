# Journal de session autonome

Session cloud du 16 décembre 2026, lancée par VertOurs. Règles :
`CLAUDE.md`, puis `docs/internal/MODE-AUTONOME.md` (conduite, barrière de
qualité de la section 4, relecture par sous-agent de la section 8, journal,
PR). Le message de cadrage de VertOurs tient lieu de fiche : ses décisions
sont validées, il est recopié ci-dessous. Ce qui, dans `MODE-AUTONOME.md`,
est propre à la fusion (fiche `CADRAGE-FUSION.md`, branche
`feat/merge-like-keepass`, file E1 à E7) ne s'applique pas.

Ce fichier est retiré avant la fusion dans `main` : son contenu durable
passe dans `STATE.md`, la spécification, l'ADR ou la ROADMAP.

## 1. Reprise

- Branche A, `feat/detailed-session-log`, PR brouillon #265 : étape 1 (U5)
  FAITE. Son journal, avec ses décisions à valider A1 à A11, est sur cette
  branche-là.
- Branche B, `feat/schedule-and-pause`, depuis `origin/main` (`a84f330`) :
  étapes 2 à 7, dans l'ordre. Étapes 2 à 7 FAITES, session close (voir
  la section 5).
- Reprendre à la première étape qui n'est ni FAITE ni BLOQUÉE dans la
  section 3.

## 2. Cadrage de VertOurs (recopié, fait foi)

### Contexte

- Améliorations issues de l'usage quotidien de Rature sur PC. Pas de
  fichier `CADRAGE-*.md` : les décisions vont dans le journal, l'ADR et la
  spec.
- Hors périmètre : l'interface du compagnon Android (branche
  `feat/android-companion`), les blocages SY3 et UI2, le chemin A (API
  pCloud).
- Contraintes : aucune dépendance nouvelle ; rien de plus récent que
  libadwaita 1.8 (Mageia 10) ; textes d'interface en anglais avec `_()` et
  catalogues selon `CONTRIBUTING.md` (les libellés du cadrage sont
  indicatifs) ; jamais de texte de tâche dans un journal ; données fictives
  uniquement.

### Point critique : le format

- U1 à U4 changent `data.json` : une seule montée de format, 5 vers 6, pour
  les quatre.
- Les autres PC (2.4.2) et le téléphone (compagnon construit avec le core
  v5, copié par `android/stage.py`) ne liront pas un fichier v6. Donc aucun
  test sur les vraies données, et une sortie coordonnée plus tard. U5 ne
  touche pas au format : il part sur sa propre branche pour pouvoir sortir
  seul en 2.4.3.
- Les nouveaux champs suivent les règles de fusion champ par champ de §2.9
  et de l'ADR 0010. Un retrait (date enlevée, « Restore », fin de pause)
  doit se propager aussi bien qu'un ajout : pas d'union naïve qui ferait
  revenir un élément retiré. Scénarios à deux appareils dans
  `tests/core/test_core_two_devices.py`.
- L'injection au passage du jour reste déterministe : même résultat sur
  deux appareils qui passent le même jour.

### Décisions

**U1. Programmer un item de la réserve**

- Menu de l'item : « Schedule… » (date postérieure au jour de référence),
  puis « Change Date… » et « Remove Date ».
- La date s'affiche sur la ligne, au format court localisé (ex.
  « Dentist · Dec 23 »). L'ordre de la réserve ne change pas.
- Au passage du jour vers D, chaque item daté au plus tard D quitte la
  réserve et arrive à la fin de la journée, après les récurrentes, comme un
  envoi manuel vers le jour : il garde son `source_id` et, s'il n'est pas
  fait, revient en réserve sans date. Un item dont la date passe pendant
  que Rature est fermé arrive au passage suivant : jamais perdu.
- Dans Demain, les items datés du lendemain apparaissent dans le bloc en
  lecture seule, avec les récurrentes.

**U2. Récurrente mensuelle**

- Le formulaire propose deux cadences : jours de la semaine (l'existant,
  avec « une semaine sur deux ») ou « tous les mois, le N » (N de 1 à 31).
  Une récurrente est l'une ou l'autre.
- Mois plus court que N : le dernier jour du mois. Sous-titre dans la vue
  Recurring (ex. « Every month on the 5th »).
- Jour où Rature n'est pas ouvert : même règle que les récurrentes
  actuelles (§2.5).

**U3. Sauter une récurrente depuis Demain**

- Chaque récurrente du bloc de Demain reçoit un bouton « Skip Tomorrow ».
  La ligne reste visible, grisée, avec « Restore ». Toujours ni numéro ni
  glissement.
- Le saut vaut pour une date précise (jour de référence + 1) : pas
  d'injection ce jour-là, rien de changé pour les fois suivantes. Les sauts
  passés sont purgés au passage du jour.

**U4. Pause des récurrentes**

- Un interrupteur « Paused » par récurrente, sans date de fin. En pause :
  ni injectée, ni affichée dans Demain, ligne grisée dans Recurring. La
  reprise garde jours et cadence ; la parité d'« une semaine sur deux » ne
  bouge pas (§2.7.7).

**U5. Journal détaillé par session**

- Interrupteur « Detailed Log » dans les préférences (GSettings, désactivé
  par défaut, effet immédiat), plus une variable d'environnement pour les
  problèmes de démarrage (nom à choisir, documenté).
- Activé : un fichier par session, horodaté, à côté du journal actuel,
  niveau DEBUG ; on garde les 10 derniers, 5 Mo maximum chacun.
- Contenu : version, format, chemin du dossier de données (réel ou
  portail), chaque lecture et écriture (taille, date), fusions, passage du
  jour, chaque geste (action, id ou numéro, jamais le texte), chaque erreur
  avec sa cause système (errno). Les refus de §3.6 y vont aussi.
- Même désactivé, « cannot reach the data folder » écrit désormais la cause
  système dans le journal.
- Bouton « Open Log Folder » dans les préférences.

### Déroulé

- Avant tout : lire dans la spec les §2.5, §2.7, §2.9, §3.3, §3.4, §3.6,
  §3.8 et §3.16, l'ADR 0010 et `docs/ARCHITECTURE.md` ; installer les
  outils dans un venv ; lancer les contrôles et noter le résultat comme
  référence.
- Numéro d'ADR : le premier libre en tenant compte de
  `origin/feat/android-companion`, qui porte l'ADR 0011.
- **Branche A**, `feat/detailed-session-log` depuis `origin/main`, PR
  brouillon « feat: add a detailed per-session log » :
  1. U5 complet : spec, code, tests, CHANGELOG (section non publiée),
     journal.
- **Branche B**, `feat/schedule-and-pause` depuis `origin/main`, PR
  brouillon « feat: schedule reserve items and extend recurring tasks » :
  2. Documents : ADR du format 6, spec mise à jour d'après U1 à U4. Dans
     `ROADMAP.md` : U1 à U5, plus trois entrées pour plus tard, à ne pas
     traiter : aspect du compagnon Android, ses boutons flèches, sa vue
     Demain.
  3. core : format 6, migration 5 vers 6 testée sur un fichier réaliste,
     validation des invariants, fusion, passage du jour, couverture 100 %.
  4. Interface de U1.
  5. Interface de U2.
  6. Interface de U3 et U4.
  7. Catalogues, CHANGELOG (section non publiée), `STATE.md`.
- Chaque étape passe la barrière de la section 4 de `MODE-AUTONOME.md`,
  avec des tests de comportement dans `tests/ui` pour chaque nouvelle
  action.
- Ne marquer aucune PR prête, ne rien fusionner, ne rien publier, ne pas
  toucher à `feat/android-companion`.

### Message de fin attendu

- 5 lignes de bilan, puis chaque étape BLOQUÉE et chaque DÉCISION À VALIDER
  en deux lignes, avec une recommandation.
- La checklist de test à l'écran de VertOurs, branche par branche. Elle ne
  doit jamais ouvrir ses vraies données (`~/pCloudDrive/rature`) ni passer
  par le Flatpak installé : lancement depuis les sources avec un dossier de
  test, commandes exactes.
- L'ordre de sortie : A peut sortir seule en 2.4.3 ; B seulement avec un
  APK du compagnon reconstruit avec le nouveau core (fusion de `main` dans
  `feat/android-companion`), installé le même jour que la mise à jour de
  tous les PC.

## 3. Étapes

### Référence (avant toute modification, `origin/main` à `a84f330`)

- `ruff check .` : vert. `ruff format --check .` : vert (142 fichiers).
  `mypy` : vert (13 fichiers).
- `pytest --cov --ignore=tests/ui` : 1370 réussis, 8 ignorés (tests de
  droits, la session tourne sous root), couverture 100 %.
- `tests/ui` : le SDK GNOME n'est pas disponible dans la session. Lancés
  hors SDK sur GTK 4.14 et libadwaita 1.5 (paquets Ubuntu), avec PyGObject
  3.58 sous Python 3.13 : 128 réussis. `data/ui/shortcuts.ui`
  (`AdwShortcutsDialog`, libadwaita 1.8) n'y charge pas : il est remplacé
  par un bouchon dans la copie de travail du lanceur local, jamais dans le
  dépôt. Sans `G_DEBUG=fatal-criticals` : libadwaita 1.5 émet un
  avertissement critique que le SDK n'émet pas. Le job `ui` de la CI, dans
  le SDK 51, reste juge.

### Étape 1, branche A : U5, journal détaillé par session

FAITE sur la branche `feat/detailed-session-log` (PR #265), dont le journal
porte le détail.

### Étape 2, branche B : documents (ADR du format 6, spec, ROADMAP)

État : FAITE.

**Commits** : `14894ad` (ADR 0012), `dee8299` (spec), `5744e6f` (ROADMAP),
`1750b5d` (journal), puis la correction issue de la relecture.

**Barrière**

1. Contrôles : aucun code dans cette étape ; `pytest --cov
   --ignore=tests/ui` inchangé (1370 réussis, 100 %).
2. Documents : c'est l'étape.
3. Relecture indépendante (sous-agent neuf, lecture seule, scénarios à
   deux appareils rejoués sur le vrai `core`) : **un bloquant**, six « à
   corriger », neuf détails. Tous traités dans les documents :
   - bloquant : un item programmé ressuscitait quand un appareil passait
     le jour sur des données périmées (réveil avant la livraison du
     fichier), sans aucun geste concurrent, y compris un item rayé la
     veille. La limite B3 d'origine (« un doublon pendant une journée »)
     ne tenait pas. Tranché par une règle de fusion, voir B3 ci-dessous
   - une trace de réserve datée d'un `modified` ancien est purgée à la
     première écriture : le retour en réserve d'une tâche tirée d'un item
     programmé date l'item strictement après la tâche, trace ou non
   - la trace d'une récurrente retenue (B5) aurait donné une trace de
     réserve parasite au passage suivant : le passage du jour reconnaît
     ces traces et n'en dérive rien
   - l'ADR 0012 dit désormais qu'il rouvre une alternative écartée par
     l'ADR 0008 (items datés en réserve), addendum à l'ADR 0008
   - « jamais en retard » nuancé (item daté arrivé par fusion après le
     passage du jour) ; l'interrupteur `Paused` reprend l'état du modèle
     en édition
   - détails : renvoi vers §3.18 (qui n'existe que sur la branche A)
     reformulé, critère de fin inventé retiré de la ROADMAP, §2.4 et
     §2.7.7 mis à jour, invariants de `skipped` précisés, casse de phrase
     pour les entrées de menu (`Change date…`, `Remove date`), limites
     ajoutées (pause et dates de référence différentes, dédoublonnage du
     point 3 face à un item programmé)
4. CI : verte sur `7eb61a7`, dernier commit de l'étape, les sept jobs
   (run `49865323517`).
5. Journal poussé.

**Ce qui est fait**

- `docs/adr/0012-schedule-and-recurring-options.md` (numéro 0012 : le
  0011 est pris par le compagnon Android sur sa branche), index des ADR.
- `SPECIFICATION.md` : §2.5 (item programmé, récurrente mensuelle, saut,
  pause, format 6, points 6 et 6 bis du passage du jour, passage
  déterministe, limite), §2.7.2, §2.9 (gestes, fusion), §3.3, §3.4, §3.8,
  §3.16.
- `ROADMAP.md` : section « Améliorations issues de l'usage » (U1 à U5,
  ordre de sortie, trois entrées pour plus tard sur le compagnon
  Android) ; la pause sort de « Repoussé volontairement ».

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER B1. « Règles de fusion champ par champ ».** L'ADR 0010 fusionne
  l'élément entier et écarte expressément la fusion champ par champ. Lu
  ainsi : chaque nouveau champ suit ces règles, donc voyage avec son
  élément, la version la plus récente gagnant en entier. Un retrait (date
  enlevée, « Restore », fin de pause) est une modification datée et
  l'emporte sur une version plus ancienne. Écarté : une date de
  modification par champ, que l'ADR 0010 refuse, et l'union des listes de
  sauts, qui ferait revenir un saut annulé.
- **DÉCISION À VALIDER B2. Ordre de la journée qui s'ouvre** : récurrentes, items
  programmés, puis tâches préparées dans Demain. Le cadrage dit « à la
  fin de la journée, après les récurrentes » sans situer les tâches
  préparées. Retenu parce que Demain montre les items programmés dans son
  bloc du haut, au-dessus des tâches préparées : la vue garde l'ordre de
  la journée qu'elle annonce. Écarté : après les tâches préparées.
- **DÉCISION À VALIDER B3. Une règle de plus dans la fusion, entre deux listes.** Le cadrage
  demande que les nouveaux champs suivent les règles de l'ADR 0010 ; la
  relecture a montré qu'elles ne suffisent pas pour U1. Le passage du
  jour d'un item programmé est le premier à sortir de lui-même quelque
  chose de la réserve : un appareil qui passe le jour sur des données
  périmées tire une tâche d'un item déjà traité ailleurs (rayé la veille,
  supprimé, rendu, date retirée). Retenu : à la fusion, une tâche non
  rayée tirée d'un item programmé par le passage vers cette journée
  s'efface quand la réserve fusionnée contient son item dans une version
  plus récente qu'elle, ou une trace plus récente de cet item. Une tâche
  rayée ne s'efface jamais. Avec cette règle, une date retirée se propage
  aussi bien qu'un ajout, ce que le cadrage exige. Écarté : accepter le
  doublon d'une journée (premier choix, invalidé par la relecture), une
  trace par item de réserve et par jour, le report des traces de jour en
  jour. **C'est la décision la plus lourde de la branche : elle étend
  l'ADR 0010.**
- **DÉCISION À VALIDER B4. Les sauts sont une liste de dates**, pas une seule : deux
  appareils dont la date de référence diffère (autour de 04:00) sautent
  deux dates différentes. Le saut de la date D reste jusqu'au passage du
  jour suivant D, pour qu'un appareil qui passe le jour plus tard le lise
  encore ; seuls les sauts antérieurs à la date qui s'ouvre sont purgés.
- **DÉCISION À VALIDER B5. Trace pour une récurrente retenue.** Une récurrente due mais en
  pause, ou qui saute la date, laisse dans la nouvelle journée la trace
  de la tâche qu'elle aurait créée, datée de la modification du modèle.
  C'est ce qui fait disparaître, à la fusion, la tâche injectée par un
  appareil qui n'avait pas encore reçu la pause ou le saut, et ce qui
  laisse vivre une récurrente reprise ou restaurée ailleurs. Écarté : ne
  rien tracer, la pause ou le saut ne se propageant alors que s'ils
  arrivent avant le passage du jour.
- **DÉCISION À VALIDER B6. Libellé mensuel** : `Every month on day %d`, sans ordinal. « The
  5th » demande une règle d'ordinaux par langue (1st, 2nd, 3rd, 21st ; le
  1er ; 5-го) que gettext ne fournit pas. Le libellé du cadrage est
  indicatif.
- **DÉCISION À VALIDER B7. L'interrupteur `Paused` est dans le formulaire** de la
  récurrente, pas sur la ligne : sur la ligne, un interrupteur sans
  libellé par récurrente ne dirait pas ce qu'il fait. La ligne est
  grisée et son sous-titre finit par `· paused`, lisible par un lecteur
  d'écran. Écarté : une entrée `Pause` / `Resume` dans le menu de ligne,
  plus rapide (deux clics au lieu de quatre), à préférer si la pause
  sert souvent.
- **DÉCISION À VALIDER B8. Demain montre les items datés du lendemain ou d'avant** : un item
  daté d'aujourd'hui arrivé par la fusion après le passage du jour
  entrera aussi dans la journée au prochain passage.
- **DÉCISION À VALIDER B9. Date courte avec l'année** quand ce n'est pas celle de la date de
  référence (`Jan 5, 2028`) : sans elle, une date à plus d'un an se lit
  mal.
- **DÉCISION À VALIDER B10. Hebdomadaire ou mensuelle, jamais les deux** : changer de
  cadence dans le formulaire remplace l'une par l'autre, les jours cochés
  d'une récurrente devenue mensuelle ne sont pas gardés.
- **DÉCISION À VALIDER B11. Tirer à la main un item daté** (vers le jour ou vers Demain)
  reste permis ; la date part avec l'item et ne revient pas.

### Étape 3 : core (format 6, migration, fusion, passage du jour)

État : FAITE.

**Commits** : `6153445` (core), `a93d965` (documents), puis les
corrections de la relecture.

**Barrière**

1. Contrôles : `ruff`, `mypy` verts ; `pytest --cov --ignore=tests/ui` à
   100 % ; `tests/ui` hors SDK : 128 réussis (aucun code d'interface
   touché à cette étape).
2. Documents : ADR 0012, spec §2.5, `docs/ARCHITECTURE.md`. CHANGELOG et
   `STATE.md` : étape 7, comme le veut le cadrage.
3. Relecture indépendante (sous-agent neuf, lecture seule, 31 mutations,
   scénarios rejoués à travers `App`, 3000 graines à horloges décalées) :
   aucun bloquant, quatre « à corriger », six détails. Traités :
   - AC1 : item aux deux endroits, supprimer la copie en réserve retirait
     aussi la tâche du jour, sans annulation. La suppression laisse
     désormais la tâche (décision C2 revue ci-dessous)
   - AC2 : une tâche rayée pouvait s'effacer devant une trace plus
     tardive posée par l'autre appareil. Les traces de la règle sont
     datées par la tâche elle-même : elles retirent cette version et les
     plus anciennes, jamais une rature faite depuis
   - AC3 : le correctif de l'ordre de la journée n'avait pas de test
     dans le dépôt. Test ciblé ajouté, vérifié par mutation
   - AC4 : quatre tests ne vérifiaient pas ce qu'ils annonçaient
     (horaires identiques), deux conditions sans test. Tests refaits et
     complétés
   - D1 : la moitié « jamais avant ce qu'elle était » de la garde
     d'horloge n'était pas nécessaire à la règle : retirée (C1 revue)
   - D2 : renvoi manuel avec une horloge en retard, item aux deux
     endroits : le texte de la tâche est gardé, comme au passage du jour
   - D3, D6 : limites ajoutées à l'ADR (archive d'une journée terminée
     avant la fusion ; trace de réserve sans effet)
   - D4 : trois tests ajoutés (supprimée à sa date, renvoyée à sa date,
     dédoublonnage face à un item programmé)
   - D5 : le générateur aléatoire de `test_core_merge.py` décale
     désormais l'horloge d'un des deux appareils
4. CI : sur `a93d965`, cinq jobs verts ; `ui` et `flatpak` en échec sur la
   panne connue du runner (« Invalid cross-device link » à l'installation
   du SDK). À la relance, `flatpak` vert, `ui` de nouveau en échec sur la
   même panne, avant tout test : noté, le push suivant relance la CI.
   Verte sur `add8fe9`, dernier commit de l'étape, les sept jobs, `ui`
   compris (run `49881476952`).
5. Journal poussé.

**Ce qui est fait**

- `models.py`, `validation.py` : `scheduled` sur l'item de réserve ;
  `month_day`, `skipped`, `paused` sur la récurrente ; invariants
  (hebdomadaire ou mensuelle, jamais les deux ; jour de 1 à 31 ; sauts
  rangés et sans doublon).
- `migrations.py` : version 6, migration 5 → 6 testée sur le fichier
  réaliste `tests/data/formats/v2.4.0` (écrit par la `2.4.0`), archive
  comprise, et sur la chaîne depuis la version 1.
- `recurrence.py` : cadence mensuelle, saut, pause.
- `session.py` : gestes (programmer, retirer la date, sauter, restaurer,
  cadence mensuelle et pause dans `add_recurring` / `edit_recurring`),
  passage du jour (point 6 bis, traces des récurrentes retenues, purge
  des sauts passés), garde des gestes sur une tâche tirée d'un item
  programmé.
- `merge.py` : la règle « une tâche s'efface devant son item ».
- `app.py`, `dates.py` : accès pour l'interface (date courte, premier jour
  possible, items de demain, saut de demain).
- Tests : `test_core_scheduled.py`, `test_core_recurring_options.py`,
  scénarios à deux appareils dans `test_core_two_devices.py`, migration,
  validation, dates ; nouveaux gestes dans les tests aléatoires de
  `test_core_merge.py` et `test_core_overwriting_sync.py`.
- Documents : ADR 0012 et spec complétés, `docs/ARCHITECTURE.md`.

**Ce que les tests aléatoires ont trouvé, et corrigé**

Rejoués hors dépôt sur beaucoup plus de graines que les réglages commités
(60 et 15) : jusqu'à 6000 graines des trois propriétés de la fusion, puis
4000 avec des horloges décalées après la relecture (12 046
vérifications), et jusqu'à 800 simulations de deux applications derrière
un outil de synchro qui écrase. Trois défauts de la première écriture de la règle
B3, tous corrigés, plus aucun échec ensuite :

- horloge en retard : un geste local datait la tâche avant sa propre
  trace d'entrée, et la fusion suivante la retirait. Un geste sur une
  tâche tirée d'un item programmé la date désormais après ce qu'elle
  était et après ce que la réserve contient sur son item
- ordre de la journée : retirer la tâche après la fusion de la journée
  changeait l'ordre à la fusion suivante. La règle donne maintenant une
  trace à la fusion de la journée, qui tranche l'ordre sur les tâches
  gardées
- item aux deux endroits : un geste sur l'item (ou le renvoi d'une autre
  tâche du même item) laissait un état que la fusion aurait changé. Le
  geste retire tout de suite la tâche plus ancienne, comme la fusion

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER C1. Garde d'horloge sur une seule sorte de tâche.** Un geste sur une
  tâche tirée d'un item programmé la date après tout ce que la réserve
  contient sur son item, à commencer par la trace de sa propre entrée ;
  toute autre tâche reste datée par l'horloge, comme dans l'ADR 0010.
  Écarté : une garde générale (« jamais avant la version modifiée ») pour
  tous les gestes, qui corrigerait aussi une faiblesse existante mais
  change l'ADR 0010 au-delà du cadrage. Noté dans les idées.
- **DÉCISION À VALIDER C2. Item aux deux endroits : le dernier geste sur l'item l'emporte,
  sauf la suppression.** Cas rare (la tâche a été modifiée sur l'appareil
  en retard après que l'item l'a été ailleurs). Renommer, marquer, dater,
  tirer ou préparer pour Demain la copie en réserve retire tout de suite
  de la journée la tâche plus ancienne et non rayée, et perd ce qui avait
  été changé sur elle. Supprimer la copie en réserve laisse la tâche, qui
  retournera en réserve au passage du jour : supprimer un apparent
  doublon ne doit pas tout détruire sans annulation. Écarté : laisser la
  fusion suivante retirer la tâche, sous les mains de l'utilisateur.
  **À regarder de près : c'est le cas le plus proche d'une perte.**
- **DÉCISION À VALIDER C3. Le formulaire porte la pause** : `add_recurring` et
  `edit_recurring` reçoivent `paused`, il n'y a pas de geste « pause »
  séparé (voir B7).
- **DÉCISION À VALIDER C4. Sauter une date** n'est accepté que pour un jour où la récurrente
  s'applique et postérieur à la journée en mémoire (précisé à l'étape 6 :
  d'abord « postérieur à la date de référence », ce qui visait le mauvais
  jour entre le changement de jour et le passage du jour) ; l'interface ne
  propose que le lendemain, et rend au clic le jour que la ligne annonçait.

**Tests existants modifiés, et pourquoi**

- `test_core_migrations.py` : `test_version_five_is_current` devient
  `test_version_six_is_current` ; le test de l'étape 4 → 5 migre jusqu'à
  la version 5 (`target=5`) puis vérifie la lecture en version courante ;
  `..._writes_version_5` devient `..._writes_the_current_version`. Le
  format passe à 6, c'est le changement demandé.
- `test_core_merge.py` : six gestes du format 6 ajoutés au générateur
  aléatoire (les suites tirées changent, les propriétés vérifiées non),
  motifs de refus complétés, garde du générateur étendue.
- `test_core_overwriting_sync.py` : deux gestes ajoutés (programmer,
  retirer la date).
- `test_core_validation.py` : deux échantillons ajoutés.

**À savoir pour la suite**

- Cette branche part de `main` : `App._gesture` y a encore son ancienne
  signature. Quand la branche A sera fusionnée (elle nomme chaque geste
  pour le journal détaillé), il faudra fusionner `main` ici et donner un
  nom aux nouveaux gestes (`schedule_reserve`, `unschedule_reserve`,
  `skip_tomorrow`, `restore_tomorrow`) : conflit simple, mais réel.

### Étape 4 : interface de U1

État : FAITE.

**Commits** : `2920abc`, `4bb9b9e`, puis les corrections de la relecture.

**Barrière**

1. Contrôles : `ruff`, `mypy`, `pytest --cov --ignore=tests/ui` (100 %)
   verts ; `tests/ui` hors SDK verts.
2. Documents : spec §3.3 précisée, `docs/ARCHITECTURE.md`.
3. Relecture indépendante (mutations et mesures de mise en page) : aucun
   bloquant, cinq « à corriger », sept détails. Traités :
   - A1 : sans `hexpand`, le texte d'une ligne de réserve s'enroulait trop
     tôt (mesuré). `natural-wrap-mode` à `none` sur le libellé
   - A2 : le champ de renommage perdait un tiers de sa largeur. La date
     se masque avec le texte pendant le renommage
   - A3, A4, A5 : tests ajoutés (le dialogue se ferme, reste ouvert sur un
     échec d'écriture, s'ouvre sur le premier jour possible quand la date
     est déjà atteinte, ce que la spec dit désormais)
   - D1 : le premier jour possible est redemandé à chaque vérification et
     au clic (passage du jour pendant que le dialogue est ouvert)
   - D2, D4, D7 : attribut mort retiré, ordre de la réserve vérifié dans
     Demain, test sur une journée figée
   Laissés : D3 (le test des flèches du calendrier vérifie le câblage des
   signaux, pas un vrai clic), D5 (`dim-label` est déprécié depuis
   libadwaita 1.7 au profit de `dimmed`, comme dans deux fichiers
   existants : noté dans les idées).
4. CI : verte sur `7ddd7e6`, les sept jobs, `ui` compris (run
   `49885012535`). Sur `4bb9b9e`, `ui` avait échoué sur la panne du runner
   à l'installation du SDK, vert à la relance.
5. Journal poussé.

**Ce qui est fait**

- Ligne de la réserve : la date à la suite du texte (`· Dec 23`, atténuée),
  entrées de menu `Schedule…` ou `Change date…` et `Remove date`.
- `ScheduleDialog` (`schedule_dialog.py` et `.ui`) : un `AdwDialog` avec un
  `GtkCalendar`, `Cancel` et `Schedule` ; `Schedule` insensible sur la
  date de référence ou avant ; le premier jour possible vient de `core`.
- Demain : les items programmés pour le lendemain à la suite des
  récurrentes, dans la même ligne en lecture seule ; la vue n'est plus
  « vide » quand il n'y a qu'eux.
- Tests : `tests/ui/test_schedule.py` (15 tests de comportement).

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER D1. `GtkCalendar.set_date` avec repli.** GTK 4.20 déprécie
  `select_day` au profit de `set_date` (documentation GTK vérifiée le
  16 décembre 2026). Le dialogue appelle `set_date` quand il existe,
  sinon `select_day` : aucune API dépréciée sur le runtime, et le
  dialogue marche aussi sur un GTK plus ancien.
- **DÉCISION À VALIDER D2. Pas de phrase d'explication dans le dialogue** : titre
  `Schedule`, calendrier, deux boutons. La spec ne liste aucune phrase,
  et §2.3 demande de ne rien commenter.
- **DÉCISION À VALIDER D3. Une seule ligne en lecture seule dans Demain** pour les
  récurrentes et les items programmés (`TomorrowRecurringRow`), plutôt
  qu'un second modèle de ligne identique.

**Ce qui n'a pas pu être testé ici** (checklist dans la PR) : le rendu de
la date sur la ligne (alignement, texte long qui s'enroule), le
calendrier dans le dialogue, en anglais et en français ; le format court
de la date dans les six langues.

### Étape 5 : interface de U2

État : FAITE.

**Commits** : `08f3404`, `c5b9d15`, puis les corrections de la relecture.

**Barrière** : contrôles verts (100 %), `tests/ui` hors SDK verts ;
relecture indépendante (15 mutations) : aucun bloquant, un « à
corriger », cinq détails. Traités : le test du passage de mensuel à
hebdomadaire vérifie désormais que la récurrente n'est pas « une semaine
sur deux » ; une valeur tapée dans le champ est validée avant
l'enregistrement, quel que soit le focus (deux tests) ; le formulaire
envoie ses deux parties et laisse `core` garder celle de la cadence (la
règle n'est plus répétée dans `ui/`) ; la phrase sur les mois courts est
reliée au champ pour les lecteurs d'écran. Laissé : `dim-label` (voir
les idées).

CI : verte sur `c5b9d15` (run `50057780272`) et sur `b6aa23d`, dernier
commit de l'étape (run `50058713294`), les sept jobs. Journal poussé.

**Ce qui est fait**

- Formulaire des récurrentes : deux bascules exclusives, `Days of the
  week` (par défaut) et `Every month` ; la seconde remplace les jours et
  « une semaine sur deux » par `Day of the month`, un champ de 1 à 31, et
  la phrase `In a shorter month, the last day.`. `Save` reste insensible
  sans texte, et sans jour coché en hebdomadaire.
- Ligne de la vue Recurring : sous-titre `Every month on day 5` pour une
  récurrente mensuelle.
- Tests : `tests/ui/test_recurring.py` (9 tests de comportement, premiers
  tests d'interface du formulaire des récurrentes).

**DÉCISIONS À VALIDER** : celles de l'étape 2 qui touchent cette
interface (B6, libellé sans ordinal ; B10, une cadence remplace l'autre).
Rien de nouveau.

**Ce qui n'a pas pu être testé ici** (checklist dans la PR) : le rendu du
formulaire dans ses deux états, le champ numérique, en anglais et en
français.

### Étape 6 : interface de U3 et U4

État : FAITE.

**Commits** : `fe0c3f3`, `ad2b91c`, puis les corrections de la relecture
(`218a650`, `079a737`, `db75436`, `1318700`). `fe0c3f3` porte deux
objectifs (le saut et la pause), contre la règle « un commit, un
objectif » : laissé tel quel, l'historique poussé ne se réécrit pas.

**Barrière**

1. Contrôles : `ruff`, `mypy`, `pytest --cov --ignore=tests/ui` (100 %)
   verts ; `tests/ui` hors SDK verts (176).
2. Documents : spec §2.5 et §3.16 précisées, ADR 0012,
   `docs/ARCHITECTURE.md`.
3. Relecture indépendante : aucun bloquant, un « à corriger », six
   détails. Traités :
   - à corriger : la règle de style appliquait l'opacité deux fois au
     titre d'une ligne en pause (environ 30 % au lieu de 55 %), la boîte
     du titre portant la même classe que le libellé. Règle resserrée sur
     `label.title` (arbre des widgets vérifié ici)
   - détail devenu correction : entre le changement de jour et le passage
     du jour (jusqu'à une minute, plus si un renommage est ouvert), `Skip
     Tomorrow` écrivait le surlendemain et `Restore` échouait sans rien
     dire. La vue rend maintenant à `core` le jour que la ligne annonçait,
     et le saut se valide contre la journée en mémoire. Tests `core`,
     interface et deux appareils (refus quand l'autre appareil a déjà
     ouvert la journée), vérifiés par mutation
   - tests ajoutés : toast sur un saut refusé, nom accessible de
     l'interrupteur, interrupteur sans effet sur `Save`
   - `docs/ARCHITECTURE.md` : ligne de `recurring_row.py`
   Laissés : le focus après le clic va à la ligne, pas au nouveau bouton
   (convention des autres vues) ; `dim-label` (voir les idées).
4. CI : verte sur `ad2b91c` (run `50059645495`) et sur `1318700` (run
   `50061866792`), les sept jobs.
5. Journal poussé.

**Ce qui est fait**

- Demain : chaque récurrente du bloc du haut porte un bouton plat `Skip
  Tomorrow` ; sautée, la ligne reste à sa place, atténuée, avec `Restore`.
  Un item programmé n'a pas de bouton. Une récurrente en pause n'est pas
  listée.
- Formulaire des récurrentes : interrupteur `Paused`, désactivé en
  création, repris du modèle en édition.
- Vue Recurring : ligne atténuée (classe `rature-paused` dans
  `data/style.css`) et sous-titre terminé par `· paused`.
- Tests : `tests/ui/test_skip_and_pause.py` (17 tests de comportement).

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER E1. Aspect d'une ligne en pause** : le titre à 55 % d'opacité, comme
  le sous-titre que libadwaita atténue déjà ; les boutons inchangés. À
  juger à l'écran.
- **DÉCISION À VALIDER E2. Le saut vise le jour que la ligne annonçait**, pas le lendemain
  recalculé au clic, et il est refusé dès que la journée en mémoire a
  atteint ce jour (C4 précisée). Limite connue : si un autre appareil a
  déjà ouvert la journée alors que l'horloge d'ici est encore sur la
  veille, le bouton reste affiché et le clic ne fait rien.
- Rappel de B7 : l'interrupteur est dans le formulaire, pas sur la ligne.

**Ce qui n'a pas pu être testé ici** (checklist dans la PR) : le rendu du
bouton `Skip Tomorrow` et de la ligne sautée, l'interrupteur, la ligne en
pause, en anglais et en français ; la largeur du bouton sur une fenêtre
étroite.

### Étape 7 : catalogues, CHANGELOG, STATE.md

État : FAITE.

**Commits** : `6fde6c3`, `e24b62c`, `04dff27`, puis les corrections de la
relecture.

**Barrière**

1. Contrôles : `ruff`, `mypy`, `pytest --cov --ignore=tests/ui` (1534
   tests, 100 %) verts ; `tests/ui` hors SDK verts ; `meson test`
   (`desktop-file-validate`, `appstreamcli`, schéma) vert ; `msgfmt
   --check` : 171 messages traduits dans les six langues.
2. Documents : CHANGELOG (Unreleased), README (trois lignes de la liste
   des fonctions), `STATE.md`.
3. Relecture indépendante (corrections de l'étape 6 et étape 7, avec
   mutations) : aucun bloquant, quatre « à corriger ». Traités :
   - test à deux appareils du refus de saut (voir étape 6)
   - spec §2.5 et §3.16, ADR 0012 et décision C4 alignées sur le jour
     annoncé
   - ce journal (étapes 6 et 7)
   - CHANGELOG : « is not brought back by another » exagérait ; remplacé
     par la règle exacte (le retrait l'emporte sur une copie plus ancienne)
   Détails traités : tournure « neither… nor », §3.8 dans `STATE.md`,
   deux chaînes russes (`Restore`, phrase du mois plus court), renvoi au
   journal remplacé par la PR dans `STATE.md`.
   Détails laissés : pas de commentaire pour les traducteurs sur `paused`
   (fragment après « · ») ; `Planen…` sans espace alors que deux chaînes
   allemandes plus anciennes en mettent une ; date courte en espéranto
   sans l'article du format long ; `schedule_reserve` valide encore
   contre l'horloge (même famille que E2, effet : un refus à tort
   pendant la minute qui suit le changement de jour) ; captures d'écran
   du README à refaire par VertOurs.
4. CI : verte sur `f99f1b7` (run `50064876756`), les sept jobs. `ui` avait
   d'abord échoué sur la panne du runner (« Invalid cross-device link » à
   l'installation du SDK, avant tout test), vert à la relance.
5. Journal poussé.

**Ce qui est fait**

- Quinze chaînes nouvelles dans les six catalogues, dont les deux formats
  de date courte. **Traduites par machine : le français est à relire par
  VertOurs**, les cinq autres par un locuteur quand il s'en présentera.
  En français : `Programmer`, `Programmer…`, `Changer la date…`,
  `Retirer la date`, `Jours de la semaine`, `Chaque mois`, `Jour du
  mois`, `Dans un mois plus court, le dernier jour.`, `En pause`, `en
  pause`, `Chaque mois, le %d`, `Rétablir`, `Sauter demain`, `%-d %b`,
  `%-d %b %Y`.
- `msgmerge` a aussi mis à jour la date du gabarit, retiré un commentaire
  extrait devenu introuvable et recoupé une chaîne française sans en
  changer le texte, comme sur la branche A.
- CHANGELOG : section Unreleased, `Added` (U1 à U4) et `Changed` (format
  6, fusion).

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER F1. « Chaque mois, le %d »** donne « le 1 » et non « le 1er »
  (conséquence de B6, pas d'ordinal). Autre choix : « Chaque mois, jour
  %d ».
- **DÉCISION À VALIDER F2. Fusion des deux branches** : A et B touchent toutes deux `po/`,
  `CHANGELOG.md`, `STATE.md` et `core/app.py`. La seconde fusionnée devra
  reprendre `main`, régénérer les catalogues et nommer ses gestes pour le
  journal détaillé.
- **DÉCISION À VALIDER F3. La description AppStream** (`metainfo`) dit encore que les
  récurrentes reviennent « on their weekdays » : chaîne traduite dans six
  langues, laissée pour la note de version.

## 4. Idées

- Dater tout geste « jamais avant la version qu'il modifie » (garde
  d'horloge générale) : aujourd'hui, un renommage fait sur un appareil
  dont l'horloge retarde perd contre la version plus ancienne qu'il
  modifie. Changerait l'ADR 0010, donc hors périmètre (décision C1).
- Une entrée `Pause` / `Resume` dans le menu de ligne des récurrentes, en
  plus de l'interrupteur du formulaire (décision B7).
- Remplacer la classe de style `dim-label`, dépréciée depuis libadwaita
  1.7, par `dimmed` (quatre fichiers `.ui` et `tomorrow_recurring_row.py`,
  cinq occurrences) : possible dès que la plus ancienne cible est en 1.7
  ou plus.
- Valider `schedule_reserve` contre la journée en mémoire plutôt que
  contre l'horloge, comme le saut (décision E2).
- Un commentaire pour les traducteurs sur le fragment `paused`.
- Masquer `Skip Tomorrow` quand la journée en mémoire a déjà atteint le
  jour annoncé (limite de E2).

## 5. Fin de session

Écrite le 17 décembre 2026.

1. Les sept étapes sont FAITES, aucune BLOQUÉE : U5 sur la branche A
   (PR brouillon #265), U1 à U4 sur celle-ci (PR brouillon #266).
2. Dernière barrière : 1534 tests, couverture 100 %, 176 tests
   d'interface hors SDK, CI verte sur `f99f1b7` après une relance de `ui`
   (panne du runner). Chaque étape a eu sa relecture indépendante, et la
   CI est verte sur le dernier commit de chacune : `7eb61a7` (2),
   `add8fe9` (3), `7ddd7e6` (4), `b6aa23d` (5), `1318700` (6), `f99f1b7`
   (7), puis `64d68e6` (clôture du journal).
3. À valider par VertOurs : B1 à B11, C1 à C4, D1 à D3, E1, E2, F1 à F3
   ici, A1 à A11 sur la branche A. Les plus lourdes : B3 (règle de fusion
   entre listes, étend l'ADR 0010) et C2 (item aux deux endroits).
4. Non vérifié ici : tout le rendu (checklists des deux PR, depuis les
   sources, dossier de test, jamais les vraies données), le Flatpak réel,
   deux vrais appareils, les catalogues (français à relire).
5. Sortie : A peut partir seule (aucun changement de format). B seulement
   avec un APK du compagnon reconstruit sur le nouveau core (fusion de
   `main` dans `feat/android-companion`), installé le même jour que la
   mise à jour de tous les PC. La seconde branche fusionnée reprend
   `main` (décision F2). Rien n'a été marqué prêt, fusionné ni publié.

**Écarts de déroulé, consignés pour la revue du matin**

- Étapes 1, 3 et 4 : au commit qui les déclarait FAITES, la ligne CI
  renvoyait à la PR (relance en cours) ; le résultat vert a été reporté
  au journal ensuite (`ed5a3b7` sur B, `e9fc57a` sur A).
- Étape 7 : la relecture a été traitée et consignée (`f99f1b7`, 13:32
  UTC) avant la clôture du journal (`64d68e6`, 13:39 UTC) ; la mention
  « sous réserve de la CI » n'a été levée qu'après.
- Le marquage « DÉCISION À VALIDER » devant chacune des 34 décisions
  (`1bce9e8` sur A, `6f27818` sur B) et la checklist complète de la PR
  #265 sont venus après un premier message de fin, sur le retour du
  contrôle de fin de session. Le fond des décisions n'a pas changé.
- Passage du jour et fusion du journal détaillé : vérifiés ici par
  `core`, hors fenêtre ; à l'écran, c'est la checklist de la PR #265.
- `1bce9e8` (A, journal seul) : `ui` en échec deux fois, relance
  comprise, sur la panne du runner avant tout test ; CI verte sur la tête
  suivante.
- `305ad0a` (B, journal seul) : `flatpak` en échec deux fois, relance
  comprise, sur la même panne à l'installation du SDK (« Invalid
  cross-device link », puis `xvfb-run` code 139) ; six jobs verts, `ui`
  compris. Échec analysé, sans rapport avec le code : `flatpak` était
  vert sur `6f27818`, dont le code est identique.
