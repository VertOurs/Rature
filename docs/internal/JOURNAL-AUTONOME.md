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

- Branche A, `feat/detailed-session-log`, depuis `origin/main` (`a84f330`),
  PR brouillon #265. Étape 1 (U5) : FAITE.
- Branche B, `feat/schedule-and-pause`, depuis `origin/main`, PR brouillon
  #266 : étapes 2 à 7 FAITES. Son journal, avec ses décisions à valider,
  est sur cette branche-là. Session close (voir la section 5).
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

État : FAITE.

**Commits** : `270e33c` (spec), `7d01af2` (core), `c8648f2` (journal de
session), `75b1c1f` (préférences), `a101c03` (catalogues), `8050fcb`
(documents), `78ae082` (état), puis les corrections de la relecture :
`aaf6d05`, `a986bf6`, `0aa9f46`, `7273c61`.

**Barrière (section 4 de `MODE-AUTONOME.md`)**

1. Contrôles : `ruff check`, `ruff format --check`, `mypy` verts ;
   `pytest --cov --ignore=tests/ui` : 1432 réussis, 8 ignorés (root),
   couverture 100 %. `tests/ui` hors SDK (GTK 4.14, libadwaita 1.5) : 141
   réussis.
2. Documents : spec §3.18, ARCHITECTURE, README, SYNCING, CHANGELOG, STATE.
3. Relecture indépendante (sous-agent neuf, lecture seule) : aucun
   bloquant, cinq « à corriger », sept détails. Tous les « à corriger »
   sont corrigés :
   - C1 : un texte de tâche pouvait atteindre le journal par la chaîne
     d'exceptions d'une mise de côté refusée. La mise de côté sort du bloc
     `except`, test à l'appui
   - C2 : un geste dont l'écriture échoue ailleurs que sur le fichier
     (dossier, archive) ne laissait aucune ligne. `_gesture` et `join`
     journalisent la cause
   - C3 : après un passage de main en échec, le journal fermait un
     descripteur qui n'était plus le sien. Le nouveau fichier est ouvert
     avant de fermer l'ancien
   - C4 : une date de fichier hors calendrier faisait échouer la lecture,
     journal désactivé compris. La ligne ne se calcule qu'au niveau
     `DEBUG`, et ne lève plus
   - C5 : trois lignes de `ui/` sans test. Trois tests ajoutés dans
     `tests/ui/test_startup_dialogs.py`
   Détails traités : D1 (la purge ne retire jamais le fichier tout juste
   ouvert), D2 (réactivé après suppression de son fichier, le journal en
   prend un nouveau), D3 (`join` note le nouveau dossier), D5 (test de la
   milliseconde), D7 (README hors Flatpak), plus `Ctrl+,` deux fois, qui
   empilait deux fenêtres. Détails laissés : D4 (un fichier de suite ne
   répète pas les versions de GTK ni le dossier, la spec le dit
   désormais ; chaque ligne de lecture porte le chemin), D6
   (`preferences_dialog.py` journalise avec `exc_info` plutôt qu'avec la
   cause seule, l'`errno` y figure).
4. CI : sur `78ae082`, six jobs verts ; `ui` en échec à l'installation du
   SDK (« Invalid cross-device link », panne connue du runner), vert à la
   relance (run `49857597222`). Verte sur `bb17762`, les sept jobs (run
   `49860672172`).
   Verte aussi sur `e9fc57a`, clôture du journal (run `50066292020`). Sur
   `1bce9e8`, qui ne change que ce journal, six jobs verts et `ui` en
   échec deux fois, relance comprise, sur la même panne du runner à
   l'installation du SDK, avant tout test (run `50068215629`) : échec
   analysé, sans rapport avec le code, identique à celui de `e9fc57a`.
5. Journal poussé.

**Ce qui est fait**

- `SPECIFICATION.md` : §3.18 nouvelle (préférences et journal détaillé),
  §3.1 (menu), §3.8 (textes), §3.11 (`Ctrl+,`).
- `core/` : chaque lecture (taille, date du fichier) et chaque écriture
  (taille) au niveau `DEBUG` ; chaque geste nommé avec l'identifiant visé
  et ce qu'il crée ; fusion et passage du jour détaillés ; cause système
  (`errno`) sur chaque ligne qui rapporte une `OSError`.
- `logging_setup.py` : journal de session (un fichier privé par session,
  5 Mo, dix gardés), `RATURE_DETAILED_LOG`.
- `ui/` : fenêtre Preferences (`AdwPreferencesDialog`), interrupteur lié à
  la clé GSettings `detailed-log`, ligne `Open Log Folder`.
- Documents : README (« Troubleshooting »), `docs/SYNCING.md`,
  `docs/ARCHITECTURE.md`, CHANGELOG (section non publiée), `STATE.md`.
- Catalogues : cinq chaînes nouvelles dans les six langues.

**DÉCISIONS À VALIDER**

- **DÉCISION À VALIDER A1. Emplacement des journaux.** Le cadrage dit « à côté du journal
  actuel », mais il n'existe aucun fichier de journal : le journal actuel
  va sur la sortie d'erreur (`journalctl`). Retenu :
  `$XDG_STATE_HOME/rature/logs/` (sous Flatpak,
  `~/.var/app/io.github.vertours.Rature/.local/state/rature/logs/`), à
  côté de la copie privée, hors du dossier synchronisé. Écarté : le
  dossier de données, d'où les journaux partiraient sur les autres
  appareils.
- **DÉCISION À VALIDER A2. Une fenêtre de préférences.** Il n'en existait pas. Retenu : un
  `AdwPreferencesDialog` (libadwaita 1.5) avec un seul groupe,
  `Troubleshooting`, ouvert par une entrée `Preferences` du menu principal
  et par `Ctrl+,`, listé dans la fenêtre des raccourcis. Écarté : mettre
  l'interrupteur dans le dialogue « Data Folder… », qui n'est pas des
  préférences.
- **DÉCISION À VALIDER A3. Nom de la variable.** `RATURE_DETAILED_LOG`, valeurs `1`, `true`,
  `yes`, `on`. Elle garde le journal pour toute l'exécution, quoi que dise
  l'interrupteur. Écarté : un nouveau niveau de `RATURE_LOG_LEVEL`, qui
  règle la sortie d'erreur et ne crée pas de fichier.
- **DÉCISION À VALIDER A4. « 5 Mo maximum chacun ».** Un fichier plein passe la main à un
  nouveau fichier de la même session, au lieu d'arrêter le journal : ce
  sont les dernières lignes qui comptent. Une session très longue laisse
  donc plusieurs fichiers ; les dix derniers fichiers sont gardés, toutes
  sessions confondues (50 Mo au plus). Écarté : tronquer à 5 Mo, qui perd
  la fin, celle où le problème arrive.
- **DÉCISION À VALIDER A5. « Chaque lecture ».** Appliqué à la lettre : la relecture
  automatique écrit une ligne toutes les 5 secondes, environ 2,5 Mo par
  jour de fenêtre ouverte. Écarté : regrouper les lectures sans
  changement, plus lisible mais moins fidèle au cadrage. À revoir à
  l'usage.
- **DÉCISION À VALIDER A6. Cause système partout.** Le cadrage la demande, journal désactivé,
  pour « cannot reach the data folder ». Elle est ajoutée à toutes les
  lignes de `core/` qui rapportent une `OSError` (écriture, copie privée,
  copies de conflit, fichiers temporaires) : une seule règle, et la même
  ligne sert au journal détaillé.
- **DÉCISION À VALIDER A7. Fichier illisible.** La ligne donne le genre de l'erreur
  (`JSONDecodeError`, `ValueError`), jamais son message : le message peut
  citer le contenu du fichier, donc un texte de tâche.
- **DÉCISION À VALIDER A8. Désactivé puis réactivé** dans la même session : le journal
  reprend dans le même fichier (un fichier par session, à la lettre).
- **DÉCISION À VALIDER A9. « Réel ou portail ».** Le journal donne le chemin utilisé, dit
  s'il est par défaut ou choisi, et, pour un chemin du portail, lit le
  chemin réel dans l'attribut `user.document-portal.host-path`
  (documentation de xdg-desktop-portal, « Documents & FUSE », vérifiée le
  16 décembre 2026). Sans cet attribut (portail ancien), seul le chemin du
  portail est noté.
- **DÉCISION À VALIDER A10. `Open Log Folder` est une ligne activable**, pas un bouton :
  c'est la forme d'une action dans une fenêtre de préférences GNOME.
  `AdwButtonRow` (libadwaita 1.6) conviendrait aussi ; la ligne activable
  marche dès 1.5, donc aussi dans les tests locaux de la session.
- **DÉCISION À VALIDER A11. Heures du fichier** : heure locale à la milliseconde, avec le
  décalage horaire, pour lire côte à côte les journaux de deux appareils.

**Tests existants modifiés** : aucun. `tests/static/test_logging_setup.py`
et `tests/ui/test_startup_dialogs.py` sont complétés ; la fixture du
premier ferme désormais les fichiers ouverts par un test.

**Points que la relecture demande de porter à VertOurs**

- A4 avec A5 : « un fichier par session » n'est plus tenu pour une longue
  session. À environ 2,5 Mo par jour de fenêtre ouverte, une session
  laissée ouverte vingt jours occupe les dix fichiers et chasse les
  journaux des sessions précédentes.
- A3 : avec la variable d'environnement, l'interrupteur affiche
  « désactivé » pendant que le journal tourne, et le basculer n'a pas
  d'effet. Conforme à §3.18, à valider à l'écran.

**Traductions à relire par VertOurs** : `Préférences`, `Dépannage`,
`Journal détaillé`, `Enregistre ce que fait Rature, dans un fichier par
session. Jamais le texte d'une tâche.`, `Ouvrir le dossier des journaux`
(`po/fr.po`). Les cinq autres langues sont en traduction machine, comme
le reste de ces catalogues.

**Catalogues** : regénérés par `rature-pot` et `rature-update-po` avec
gettext 0.21 (celui de la session). Il extrait les mêmes messages que les
catalogues en place, plus les cinq nouveaux ; il numérote une ligne de
trop dans le fichier `.desktop`, références remises à la main comme avant.

**Ce qui n'a pas pu être testé ici**, checklist manuelle (jamais sur les
vraies données, jamais par le Flatpak installé : commandes dans le message
de fin et dans la PR) :

- le rendu de la fenêtre Preferences, en anglais et en français
- l'interrupteur : le fichier apparaît tout de suite dans le dossier, et
  ne reçoit plus rien une fois désactivé
- `Open Log Folder` ouvre bien le gestionnaire de fichiers
- `RATURE_DETAILED_LOG=1` au lancement
- lire un fichier après quelques gestes : aucun texte de tâche
- sous Flatpak (plus tard, avec la version publiée) : dossier
  `~/.var/app/…/.local/state/rature/logs/`, et chemin réel du dossier du
  portail dans la ligne `data folder`

## 4. Idées

- Regrouper dans le journal détaillé les relectures automatiques sans
  changement (« 120 lectures identiques »), si le fichier se révèle trop
  bavard à l'usage (décision A5).
- Un bouton « copier le dernier journal » ou « joindre à un rapport » :
  hors périmètre, rien de codé.

## 5. Fin de session

Écrite le 17 décembre 2026.

1. Les sept étapes sont FAITES, aucune BLOQUÉE : U5 sur cette branche
   (PR brouillon #265), U1 à U4 sur la branche B (PR brouillon #266).
2. Barrière de cette branche : 1432 tests, couverture 100 %, 141 tests
   d'interface hors SDK, relecture indépendante traitée, CI verte sur
   `bb17762`.
3. À valider par VertOurs : A1 à A11 ici (d'abord A4 avec A5, puis A3) ;
   les décisions de la branche B sont dans son journal et dans sa PR.
4. Non vérifié ici : le rendu de la fenêtre Preferences, le Flatpak réel
   (chemin du portail), le catalogue français. Checklist dans la PR,
   depuis les sources, dossier de test, jamais les vraies données.
5. Sortie : cette branche ne change pas le format et peut partir seule.
   La branche B ne sort qu'avec un APK du compagnon reconstruit, le même
   jour sur tous les appareils ; la seconde fusionnée reprend `main`.
   Rien n'a été marqué prêt, fusionné ni publié.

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
