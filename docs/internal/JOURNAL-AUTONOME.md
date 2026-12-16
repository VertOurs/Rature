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
  étapes 2 à 7, dans l'ordre. Étape en cours : 2 (documents).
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

État : FAITE, sous réserve de la CI du dernier push (documents seuls).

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
4. CI : voir la PR #266.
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

- **B1. « Règles de fusion champ par champ ».** L'ADR 0010 fusionne
  l'élément entier et écarte expressément la fusion champ par champ. Lu
  ainsi : chaque nouveau champ suit ces règles, donc voyage avec son
  élément, la version la plus récente gagnant en entier. Un retrait (date
  enlevée, « Restore », fin de pause) est une modification datée et
  l'emporte sur une version plus ancienne. Écarté : une date de
  modification par champ, que l'ADR 0010 refuse, et l'union des listes de
  sauts, qui ferait revenir un saut annulé.
- **B2. Ordre de la journée qui s'ouvre** : récurrentes, items
  programmés, puis tâches préparées dans Demain. Le cadrage dit « à la
  fin de la journée, après les récurrentes » sans situer les tâches
  préparées. Retenu parce que Demain montre les items programmés dans son
  bloc du haut, au-dessus des tâches préparées : la vue garde l'ordre de
  la journée qu'elle annonce. Écarté : après les tâches préparées.
- **B3. Une règle de plus dans la fusion, entre deux listes.** Le cadrage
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
- **B4. Les sauts sont une liste de dates**, pas une seule : deux
  appareils dont la date de référence diffère (autour de 04:00) sautent
  deux dates différentes. Le saut de la date D reste jusqu'au passage du
  jour suivant D, pour qu'un appareil qui passe le jour plus tard le lise
  encore ; seuls les sauts antérieurs à la date qui s'ouvre sont purgés.
- **B5. Trace pour une récurrente retenue.** Une récurrente due mais en
  pause, ou qui saute la date, laisse dans la nouvelle journée la trace
  de la tâche qu'elle aurait créée, datée de la modification du modèle.
  C'est ce qui fait disparaître, à la fusion, la tâche injectée par un
  appareil qui n'avait pas encore reçu la pause ou le saut, et ce qui
  laisse vivre une récurrente reprise ou restaurée ailleurs. Écarté : ne
  rien tracer, la pause ou le saut ne se propageant alors que s'ils
  arrivent avant le passage du jour.
- **B6. Libellé mensuel** : `Every month on day %d`, sans ordinal. « The
  5th » demande une règle d'ordinaux par langue (1st, 2nd, 3rd, 21st ; le
  1er ; 5-го) que gettext ne fournit pas. Le libellé du cadrage est
  indicatif.
- **B7. L'interrupteur `Paused` est dans le formulaire** de la
  récurrente, pas sur la ligne : sur la ligne, un interrupteur sans
  libellé par récurrente ne dirait pas ce qu'il fait. La ligne est
  grisée et son sous-titre finit par `· paused`, lisible par un lecteur
  d'écran. Écarté : une entrée `Pause` / `Resume` dans le menu de ligne,
  plus rapide (deux clics au lieu de quatre), à préférer si la pause
  sert souvent.
- **B8. Demain montre les items datés du lendemain ou d'avant** : un item
  daté d'aujourd'hui arrivé par la fusion après le passage du jour
  entrera aussi dans la journée au prochain passage.
- **B9. Date courte avec l'année** quand ce n'est pas celle de la date de
  référence (`Jan 5, 2028`) : sans elle, une date à plus d'un an se lit
  mal.
- **B10. Hebdomadaire ou mensuelle, jamais les deux** : changer de
  cadence dans le formulaire remplace l'une par l'autre, les jours cochés
  d'une récurrente devenue mensuelle ne sont pas gardés.
- **B11. Tirer à la main un item daté** (vers le jour ou vers Demain)
  reste permis ; la date part avec l'item et ne revient pas.

### Étape 3 : core (format 6, migration, fusion, passage du jour)

État : à faire.

### Étape 4 : interface de U1

État : à faire.

### Étape 5 : interface de U2

État : à faire.

### Étape 6 : interface de U3 et U4

État : à faire.

### Étape 7 : catalogues, CHANGELOG, STATE.md

État : à faire.

## 4. Idées

Rien pour l'instant sur cette branche.

## 5. Fin de session

À écrire en fin de session.
