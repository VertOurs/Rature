# État courant

STATE.md décrit l'état courant, pas l'historique. Un chantier terminé se
condense en trois lignes. Ce qui est durable part dans un ADR ou dans
`docs/ARCHITECTURE.md` ; ce qui est historique est déjà dans git.

## Avancement

- **17 décembre 2026 : programmer un item de réserve, récurrentes
  mensuelles, saut et pause (U1 à U4).** Session autonome cadrée par
  VertOurs le 16 décembre 2026. Branche `feat/schedule-and-pause`, PR #266,
  squash `89e0fcc`. **Format de données version 6** (ADR 0012) : `scheduled`
  sur un item de réserve ; `month_day`, `skipped` et `paused` sur une
  récurrente ; migration 5 → 6 testée sur le jeu `tests/data/formats/`.
  Fusion : les nouveaux champs suivent l'item entier (ADR 0010), et une
  règle nouvelle entre listes, la tâche née d'un item programmé cède à une
  version plus récente de son item (ADR 0012, décision B3 de la PR).
  Interface : menu `Schedule…`, `Change date…`, `Remove date` et date sur la
  ligne de réserve ; formulaire des récurrentes à deux cadences avec
  l'interrupteur `Paused` ; bouton `Skip Tomorrow` / `Restore` dans Demain.
  Spécification : §2.4, §2.5, §2.7, §2.9, §3.3, §3.4, §3.8, §3.16.
  **Ne pas tester sur les vraies données** : les autres PC (`2.5.0` ou
  avant) et le compagnon Android (core au format 5) ne lisent pas le format
  6.
  Version : des `feat` et un changement de format, donc une mineure,
  `2.6.0`, préparée le 26 décembre 2026.
  Testée à l'écran depuis les sources et validée par VertOurs le
  26 décembre 2026, textes français relus.
  **Reste à la charge de VertOurs** : publier `2.6.0` une fois l'APK du
  compagnon reconstruit sur le nouveau core, et mettre à jour tous les PC
  et le téléphone le même jour.
  Le 26 décembre 2026, `main` (#265 et `2.5.0`) est fusionnée dans la
  branche, et les nouveaux gestes passent par le journal détaillé sous leur
  nom. Le journal de la session autonome est retiré : ses décisions sont
  dans la PR #266 et l'ADR 0012, ses idées dans la ROADMAP.
- **16 décembre 2026 : journal détaillé par session (U5).** Session autonome
  cadrée par VertOurs le même jour (cinq améliorations issues de l'usage, U1 à
  U5). U5 a sa propre branche, `feat/detailed-session-log`, PR #265 : fenêtre
  Preferences (`Ctrl+,`) avec l'interrupteur `Detailed Log` (clé GSettings
  `detailed-log`, désactivée par défaut) et `Open Log Folder` ; variable
  `RATURE_DETAILED_LOG` pour un démarrage qui échoue ; un fichier par session
  dans `$XDG_STATE_HOME/rature/logs/`, dix gardés, 5 Mo chacun ; jamais de
  texte de tâche. Journal désactivé ou non, les lignes qui rapportent une
  erreur système donnent sa cause (`errno`). Spécification : §3.18. Aucun
  changement de format : peut sortir seule.
  Testée depuis les sources et validée par VertOurs le 26 décembre 2026.
  Acceptés nommément : l'interrupteur affiche « désactivé » quand la
  variable tient le journal ouvert, un fichier plein passe la main à un
  nouveau, et la relecture automatique écrit une ligne toutes les 5
  secondes (une session ouverte vingt jours occupe les dix fichiers).
  À revoir à l'usage si le fichier est trop bavard : regrouper les
  relectures sans changement.
  **Reste à la charge de VertOurs** : dans le Flatpak publié, contrôler
  le chemin réel du dossier du portail dans la ligne `data folder`.
  Version : `2.5.0`, préparée le 26 décembre 2026.
  U1 à U4 (format 6) sont sur `feat/schedule-and-pause`, PR #266.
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
  Version : `2.4.2` (#259, #260) publiée le 14 décembre 2026 ; cette
  revue ne change pas l'application, aucun incrément. Relevés du Dell,
  règle de tags et relecteur sur `release` : faits.
  **Reste à la charge de VertOurs** : essai de l'API pCloud ; valider la
  fiche ; checklist de la section 12 de la synthèse, dont les
  vérifications à l'écran de #259 et #260.
- **11 décembre 2026 : deux correctifs de protection des données**,
  issus de la revue de code du même jour (constats SY2 et C6, SY4 et C5 ;
  rapports sur les branches `review/01-synchro` et `ccr-4722c313-vvypqp`).
  Une branche et une pull request par correctif, parties de `main` :
  - `fix/keep-private-copy-on-start-empty` (bloquant), fusionnée le
    11 décembre 2026 (PR #259, squash `482a41d`) : « Start Empty »
    écrivait un jour vide et remplaçait la copie privée de l'appareil par
    ce jour vide, avant qu'aucun fichier ait pu la reprendre.
    `App.start_empty` fusionne désormais la copie privée dans le jour
    qu'il écrit, selon les règles de la copie au démarrage (même dossier,
    30 jours au plus). Texte de confirmation corrigé (une chaîne
    nouvelle, six catalogues). « Save This Device's Data » n'avait rien à
    corriger : un test le dit. ADR 0010 amendé, §2.9, §3.6 et §3.8 à jour
  - `fix/wait-for-missing-file`, remise à jour sur `main` puis fusionnée
    le 11 décembre 2026 (PR #260, squash `9010397`) : seule la relecture
    automatique attendait 30 secondes un fichier absent ou illisible. La
    même attente, avec la même constante, vaut maintenant au démarrage
    (`Opening`, relecture chaque seconde sur une minuterie GLib), avant
    un geste (toast, geste non écrit), au retour du focus et sur « Try
    Again ». Décision de VertOurs du 11 décembre 2026. ADR 0010 amendé
    (« The same 30 seconds for every read »), §3.1, §3.6 et §3.8 à jour

  Version : deux `fix`, donc un correctif, `2.4.2`, publiée le
  14 décembre 2026.
  **Reprise de `main` dans la PR #260** : conflits de texte réglés dans
  `CHANGELOG.md` et `docs/ARCHITECTURE.md` (les deux côtés gardés), et le
  test `test_start_empty_brings_back_what_this_device_last_saved` de
  `tests/ui/test_startup_dialogs.py` lance désormais l'application par
  `startup.launch()` : « Start Empty » n'apparaît qu'après les 30
  secondes.
  **Vérifié en session** : `ruff`, `mypy`, `pytest --cov` hors `tests/ui`
  (100 %), catalogues (`msgfmt`), et `tests/ui` sur GTK 4.14 et
  libadwaita 1.5, à défaut du SDK GNOME : le job `ui` de la CI reste
  juge.
  **Reste à la charge de VertOurs**, à l'écran :
  - correctif 1 : fermer Rature avec des tâches, retirer `data.json`,
    relancer, « Start Empty » : les tâches reviennent. Lire la
    confirmation (deux paragraphes) en anglais et en français
  - correctif 2 : lancer sans `data.json` : rien pendant 30 secondes,
    puis le message ; remettre le fichier avant : la fenêtre s'ouvre.
    Fenêtre ouverte, retirer le fichier puis ajouter une tâche : toast,
    texte gardé dans le champ ; « Try Again » ferme le message pour 30
    secondes. Dire si 30 secondes sans rien à l'écran au démarrage sont
    acceptables (limite connue, notée dans l'ADR 0010)
  - les traductions des deux chaînes nouvelles (français à relire, les
    cinq autres langues écrites par l'agent)
  - l'essai sur deux appareils avec Filen, toujours pas déroulé
- **6 décembre 2026 : la `2.4.0` ne s'ouvre pas sur un dossier
  synchronisé qui refuse les liens physiques.** Constat de VertOurs le
  jour de la sortie, sur un PC : au premier lancement, la sauvegarde
  avant migration (§2.7.10) échoue sur `os.link` (`PermissionError`,
  `EPERM`, à travers le portail) et Rature s'arrête sur « Rature could
  not use its data folder. ». Aucune donnée touchée. Contournement :
  copier soi-même `data.json` en `data.json.v4.bak`, l'application saute
  alors cette étape. Correctif fusionné le même jour (PR #251, squash
  `cfb9cfb`) : là où le lien est refusé, la copie est créée par création
  exclusive (ADR 0009, addendum du 6 décembre 2026). L'essai du
  1er novembre 2026 avait porté sur un dossier jetable, pas sur un
  dossier synchronisé. Version : correctif, `2.4.1`, préparée le même
  jour.
  **Reste à la charge de VertOurs** : essai du correctif sur le dossier
  synchronisé réel, sans le contournement. Le repli est prouvé par des
  tests et sur le stockage partagé d'un émulateur Android, pas encore sur
  ce dossier-là.
- **4 décembre 2026 : compagnon Android, chantier 11 ouvert.** Cadrage
  validé par VertOurs le même jour (`docs/internal/CADRAGE-ANDROID.md`),
  travail en session autonome selon `docs/internal/MODE-AUTONOME.md`, sur
  la branche `feat/android-companion`, étapes A1 à A7 du chantier 11 dans
  `ROADMAP.md`.
  L'avancement étape par étape, les décisions à valider et la checklist
  du test sur le téléphone sont dans
  `docs/internal/JOURNAL-AUTONOME.md`, sur cette branche. A1 faite :
  ADR 0011 (`docs/adr/0011-android-companion.md`), `SPECIFICATION.md`
  §2.10 et §3.19, roadmap redécoupée. A2 faite : `core` portable, sans
  changement visible sur le bureau (motifs de date à parties nommées au
  lieu de `%-d`, dossier d'état en paramètre de `App.open`,
  `tests/core/test_core_is_portable.py`). A3 faite : dossier `android/`,
  première tranche de la vue Jour avec Flet (lire, ajouter, rayer), sur
  le `core` du bureau que `android/stage.py` copie au moment de la
  construction ; ses contrôles se lancent depuis `android/`
  (`CONTRIBUTING.md`). A4 faite :
  `.github/workflows/android.yml` lance ces contrôles puis construit un
  APK de test, signé avec la clé de débogage, joint à l'exécution comme
  artefact (taille et exécutions dans le journal). A5 faite : le
  compagnon demande « Accès à tous les fichiers », fait choisir le
  dossier synchronisé (retenu dans son stockage privé, avec la copie
  privée), l'ouvre par `App.open(chosen=True)` sans jamais rien y créer,
  relit toutes les 5 secondes au premier plan et au retour dans
  l'application, et passe le jour comme le bureau. A6 faite : le Jour
  complet (dérayer, priorité, renvoi en réserve, suppression avec
  annulation) et la Réserve (ajout, envoi au jour, priorité) derrière
  une barre de navigation, chaque geste étant un appel au `core` du
  bureau. A7 faite : la CI installe l'APK sur un émulateur et vérifie,
  par `android/smoke.py`, qu'il démarre et affiche une tâche lue dans un
  vrai `data.json`. Premier test sur le téléphone le 6 décembre 2026 :
  quatre points, traités le même jour (journal, « Retour du test sur
  téléphone »). Le stockage partagé d'Android refuse les liens
  physiques : la sauvegarde avant migration s'en passe là où ils sont
  refusés (ADR 0011, addendum ; `SPECIFICATION.md` §2.7.10), prouvé sur
  l'émulateur de la CI avec un fichier au format 4. L'écran du dossier
  refuse un chemin sans dossier, et l'APK porte l'icône de Rature.
  Reste à reprendre le test sur le téléphone avec le nouvel APK
  (checklist et lien dans le journal, « Fin de session »), les PC mis à
  jour au format 5 d'abord. Les décisions 47 à 54 du journal attendent
  la validation de VertOurs.
  Les décisions du journal sont validées par VertOurs depuis le
  6 décembre 2026. La branche entière a
  été relue le 5 décembre 2026, à la demande de VertOurs : aucun
  bloquant, corrections faites (journal, « Relecture de la branche
  entière »), dont un changement de dossier qui ne perd plus un
  changement non écrit.
  Le 26 décembre 2026, `main` (format de données 6, ADR 0012) est fusionnée
  dans la branche. Le compagnon garde ce qu'il ne montre pas (dates, jour
  du mois, sauts, pause), tests à l'appui, et dit qu'un geste fait pendant
  qu'un fichier arrive encore n'est pas écrit : `core` le refuse depuis la
  `2.4.2`, et le compagnon ne connaissait pas ce refus. Section du
  compagnon renumérotée §3.19. **Reste à la charge de VertOurs** : essayer
  l'APK de test sur un dossier de test, puis l'installer le jour où tous
  les PC passent en `2.6.0`.
  Version : la fin du chantier donne `3.0.0`, rien de publié avant.
- **3 décembre 2026 : la synchro passe à une fusion façon KeePass.**
  Décision de VertOurs du 1er décembre 2026, avec Filen comme outil :
  Filen ne crée aucune copie de conflit, la synchro de l'ADR 0009 y perd
  des changements. Cadrage dans `docs/internal/CADRAGE-FUSION.md`, travail
  en sessions autonomes selon `docs/internal/MODE-AUTONOME.md`, sur la
  branche `feat/merge-like-keepass`, étapes E1 à E7 dans `ROADMAP.md`. La
  séance ciblée avec pCloud est abandonnée. L'ADR 0010
  (`docs/adr/0010-merge-across-devices.md`) remplace la partie « pas de
  moteur de fusion » de l'ADR 0009 ; spécification à jour (§2.5, §2.9,
  §3.1, §3.17). Format de données version 5 et migration 4 → 5 faits
  (étape E2, relue et passée en CI le 3 décembre 2026). Passage du jour
  déterministe fait (étape E3). Fusion pure écrite dans `core/merge.py`
  (étape E4), branchée dans `App` à l'étape E5 : relecture qui fusionne
  et écrit si le résultat diffère, archives fusionnées, copie privée dans
  `$XDG_STATE_HOME/rature/`, textes de « Start Empty » et « Save This
  Device's Data » revus (A7, catalogue français à relire par VertOurs).
  Relecture automatique toutes les 5 secondes, fenêtre ouverte, avec 30
  secondes de patience pour un fichier en cours de livraison (étape E6).
  Seconde relecture complète le 4 décembre 2026 : corrections faites. Décisions validées par VertOurs le
  même jour, limite des archives écrites sur les deux appareils avant
  leur synchronisation acceptée pour `2.4.0`. Fiche de cadrage mise d'accord
  (R3, A3, D6), correctif des archives suivi dans l'issue #242, prévu en
  `2.4.1`. Le test sur deux PC avec Filen (checklist dans la description
  de la pull request #240) n'a pas été déroulé avant la sortie : `2.4.0`
  est préparée le 6 décembre 2026 sur décision de VertOurs, des
  correctifs suivront si elle montre un défaut. Le journal de la session autonome
  est retiré de la branche : ses décisions sont dans l'ADR 0010 et la
  fiche de cadrage, ses idées dans la ROADMAP.
- **4 décembre 2026 : script d'installation de Filen**, outil d'appoint
  hors chantier (`docs/internal/CADRAGE-FILEN.md`). Écrit en session
  autonome sur la branche `feat/filen-installer`, étapes G1 à G3 :
  `contrib/filen/setup-filen.sh`, `contrib/filen/filen.nix`, leur README,
  et `tests/test_contrib_filen.py` (bac à sable, `shellcheck`, `shfmt`).
  Test manuel validé par VertOurs le 4 décembre 2026, sur un PC sous
  Fedora et un PC sous NixOS. Les onze décisions prises par la session
  sont décrites dans la pull request #244 ; son journal est retiré.
  Version : embarqué dans `2.4.0`, la première sortie après sa fusion.
  Test NixOS 26.11 (4 décembre) : Filen plantait au démarrage,
  construit par nixpkgs avec Electron 45 alors qu'il vise Electron 43
  (`app.isUnityRunning()` retiré en Electron 44). `filen.nix` le
  construit désormais avec `electron_43-bin` quand l'Electron par défaut
  est 44 ou plus. Le même correctif, appliqué en overlay sur le PC de
  test, fait démarrer Filen.
- **Chantier en cours** : 10, synchronisation entre appareils, ouvert
  le 31 octobre 2026. Cadrage tenu avec VertOurs le même jour, consigné
  dans `ROADMAP.md` (« Cadrage du 31 octobre 2026 »). Validation
  stricte des types au chargement faite (#213). Essai du portail fait
  le 31 octobre 2026, avant et après redémarrage : plan A retenu. ADR
  0009 écrit (pas de mode synchronisé, retard local des archives
  accepté), puis amendé après relecture : rejeu refusé avec toast,
  annulation par identifiant sur une pile locale en mémoire, dialogue
  de jonction complété, risque ouvert Android. `SPECIFICATION.md` mise
  à jour le 1er novembre 2026 (§2.9 et §3.17 nouvelles, §3.6 refondue),
  addendum à l'ADR 0009 (archives copiées en rejoignant un dossier
  vide). Découpage de l'implémentation consigné dans `ROADMAP.md` le
  1er novembre 2026, limite du geste perdu après un échec d'écriture
  ajoutée à §2.9. Essai de `os.link` sur le portail réussi le même jour,
  sans repli (démenti le 6 décembre 2026 sur un dossier synchronisé
  réel, voir plus haut). A1 (#218), A2 (#219), A3 (#221), A4 (#222), A5a (#223), A5b (#224), A6 (#225), A7 (#226), B1 (#227), B2 (#228) et B3 faites.
  Pendant l'exécution, la sortie du message écrit les données de l'appareil,
  jamais une journée vide (addendum à l'ADR 0009). B1 : clé `data-folder`
  réglable seulement par `gsettings` tant que B3 n'existe pas ; erreur de
  droits à la relecture avant un geste traitée en dossier inaccessible,
  quel que soit le dossier (§3.6). B2 : `App.examine` et `App.join`
  dans `core`, sans interface ; deux cas tranchés dans la spec (archives
  en attente, dossier courant). B3 (#229), le 13 novembre 2026 : entrée Data Folder…, dialogues en
  `AdwAlertDialog`, « Choose a Folder… » dans le message du dossier
  inaccessible, au démarrage et en cours d'exécution (fenêtre laissée,
  dossier rouvert comme au démarrage). Contrôle visuel fait par VertOurs
  le même jour, sur une build hôte. Suivi de #230 : la confirmation de
  journée vide sans donnée locale demande d'attendre la première
  synchronisation. C1 fait le même jour (README, `ARCHITECTURE.md`,
  CHANGELOG). Incident du runner « Invalid cross-device link » revu sur
  le job `flatpak` de #230, vert à la relance. Catalogue français
  (chaînes de B3) relu et validé par VertOurs le 17 novembre 2026. Le
  même jour, la semaine d'usage réel passe de Syncthing à pCloud
  (fonction Sync) : copies `conflicted` reconnues, README, §2.9 et §3.17,
  addendum à l'ADR 0009, PR #233 fusionnée, `2.3.0` publiée le même jour.
  La semaine d'usage réel, remplacée le 17 novembre 2026 par une séance
  ciblée entre les deux PC, est abandonnée le 1er décembre 2026 au profit
  de la fusion ; issue #235 ouverte en préparant la séance. Le
  chantier 11 supposait Syncthing sur Android : revu dans l'ADR 0011 (un
  outil tiers et un vrai dossier local).
  **Reste à la charge de VertOurs** : essai dans le Flatpak du chemin du
  portail (`/run/user/…/doc/…`) face à `samefile` (choisir le dossier
  courant doit être refusé), l'outil de synchro (Filen depuis le
  1er décembre 2026) et l'exclusion `.*.tmp` sur les
  deux machines. `2.2.0` préparée le 13 novembre 2026 (release PR,
  puis tag `v2.2.0` annoté et signé, release publiée). Étape suivante : la fusion
  (étapes E2 à E7 de `ROADMAP.md`), puis le test sur deux PC avec Filen.
- **`2.1.1` est publiée** (31 octobre 2026) : release PR #210 (squash
  `0999aac`), tag `v2.1.1` annoté et signé. Premier passage de `build`
  en échec pendant la mise à jour de `org.gnome.Sdk//51` (« Invalid
  cross-device link », incident du runner : le job `flatpak` de la CI
  avait passé les mêmes étapes sur le même commit et la même image
  quelques minutes plus tôt), vert à la relance (run `41190867947`,
  tentative 2). Premier passage réel du job `aur` : `sha256` de
  `rature-aur.tar.gz` identique à celle de l'archive du tag (deux
  téléchargements). `rature.flatpak` joint (114 000 octets), le dépôt
  sert « Built from 0999aac », metainfo du bundle en `2.1.1`.
  `flatpak update` par VertOurs le 31 octobre 2026, sans migration.
  **Reste à la charge de VertOurs** : rien.
- **Pour toute nouvelle langue** : l'ajouter à `po/LINGUAS`, créer le
  `.po` (`msginit`) avant `meson setup --reconfigure build`, Meson ne
  suivant pas ce fichier. Traduire les deux motifs de date
  (`core/dates.py`, parties nommées entre accolades depuis le chantier 11)
  et le contexte `statistics column`. Le runtime
  Flatpak n'embarque que les locales du système : contrôle visuel sur une
  build hôte.
- **`2.0.0` est publiée** (29 octobre 2026, sur `//51`) : cinq langues en
  traduction machine (PR #174 à #178), correctifs de dates (PR #179),
  release PR #180 (squash `c3a04bc`). Tag `v2.0.0` annoté et signé,
  poussé, `release.yml` vert (run `40909905054`, build et deploy),
  `rature.flatpak` joint à la release (109 600 octets), metainfo du bundle
  en `2.0.0`, le dépôt sert un commit « Built from c3a04bc ». PKGBUILD et
  `.SRCINFO` recalés sur l'archive du tag (`sha256sum` identique sur deux
  téléchargements) dans un commit de suivi. Aucune migration. **Reste à
  la charge de VertOurs** : rien. Suivie de la PR `test/coverage-gate` :
  seuil de couverture CI étendu aux modules sans `gi` hors `core/` (liste
  dans `pyproject.toml`, commande devenue `pytest --cov`), test des formats
  `strftime` de chaque catalogue.
- **Mise à jour confirmée** : `flatpak update` de `0.10.1` vers `1.0.0`
  testé le 8 septembre 2026, sans souci, via le dépôt auto-hébergé.
  `1.0.0` → `1.1.0` : mise à jour lancée par l'agent le 15 septembre 2026
  (catalogue français vérifié au niveau fichier, 69 messages, valide),
  rendu de l'interface en français confirmé par VertOurs le même jour
  (`CLAUDE.md` §6). `1.2.0` → `1.3.0` : `flatpak update` par VertOurs le 28 septembre 2026, `flatpak info` affiche `1.3.0`. `1.3.0` → `1.4.0` : `flatpak update` par VertOurs le 5 octobre 2026, fonctionnalité confirmée sur la version installée. `1.5.0` → `1.6.0` : `flatpak update` lancé par l'agent le 12 octobre 2026, migration 1 → 2 confirmée par VertOurs sur ses vraies données le même jour. `1.6.0` → `1.7.0` : `flatpak update` lancé par l'agent le 12 octobre 2026, migration 2 → 3 confirmée par VertOurs sur ses vraies données le même jour. `1.7.0` → `1.7.1` : `flatpak update` lancé par l'agent le 12 octobre 2026, passage au runtime `//51`, sans migration, confirmé par VertOurs le même jour. `1.7.1` → `1.8.0` : `flatpak update` par VertOurs le 25 octobre 2026 après sauvegarde, migration 3 → 4 confirmée sur ses vraies données le même jour. `1.9.0` → `2.0.0` : `flatpak update` par VertOurs le 29 octobre 2026, `flatpak info` affiche `2.0.0`, commit `337b5907` identique au bundle publié, sans migration.
- **Bump runtime `//50` → `//51`** : PR #156 (squash `f9d8537`), livré dans `1.7.1`, avancé au
  12 octobre 2026 par décision de VertOurs (GNOME 51 sorti le
  16 septembre, image CI `gnome-51` publiée). Manifeste et image CI
  seuls ; les planchers Python et Meson ne bougent pas (voir « Versions
  retenues »). Flatpak construit et parcouru sous `//51` sur des données
  jetables (toutes les fenêtres et dialogues ouverts, `G_ENABLE_DIAGNOSTIC=1`) :
  aucun avertissement GTK ni libadwaita. Seuls signalements, forcés par
  `warnings.simplefilter("always")` : deux `DeprecationWarning` internes
  à PyGObject 3.58 (`gi/events.py`, API `asyncio` retirées en
  Python 3.16), hors de notre code. Contrôle visuel complet sous `//51`
  fait par VertOurs le 12 octobre 2026, avant fusion.
- **Image CI épinglée par digest, mise à jour manuelle** : `ci.yml` et
  `release.yml` référencent
  `ghcr.io/flathub-infra/flatpak-github-actions` par digest plutôt que
  par étiquette flottante (`:gnome-51` depuis le bump runtime), lot F de la revue de sécurité
  du 24 septembre 2026. Dependabot ne suit pas les images des blocs
  `container:` d'un fichier de workflow (`github-actions` ne couvre que
  les actions, `docker` que les `Dockerfile`/Kubernetes/Helm ; vérifié
  via `dependabot/dependabot-core#5819`, toujours ouverte). Bump manuel
  à chaque changement d'image voulu (fait pour `gnome-51` le 12 octobre 2026) :
  `skopeo inspect docker://ghcr.io/flathub-infra/flatpak-github-actions:<étiquette>`,
  copier le champ `Digest`, remplacer dans les deux fichiers, garder le
  commentaire `# <étiquette>` en clair à côté.
- **GitHub Sponsors actif** : compte de VertOurs en place et public,
  vérifié le 15 septembre 2026 (`sponsorsListing.isPublic: true` côté
  API, `github.com/sponsors/VertOurs` répond 200). Le lien du README et
  le bouton « Sponsor » du dépôt sont désormais fonctionnels.
- **Reste à la charge de VertOurs, non bloquant** (chantier 6) :
  soumission AUR (compte + clé SSH sur `aur.archlinux.org`), soumission
  COPR (compte Fedora sur `copr.fedorainfracloud.org`), soumission
  Mageia (dépôt communautaire). Repoussées en v3/v4 par décision du
  15 septembre 2026, aucun des trois ne demande de compte créé par
  l'agent. Détail dans « Chantiers terminés ».
- **Mode de travail** : agent dans l'IDE, PyCharm

## Dépôt

- `github.com/VertOurs/Rature`, public. `main` protégée : PR obligatoire,
  squash seul, historique linéaire.
- Signature GPG active : clé ed25519
  `25DA27801D5F4ECA1DAA2101E89227EAC418BC4A`, `commit.gpgsign` local, clé
  publique déjà sur GitHub (le tag `v0.2.0` remonte `verified: true` côté
  API, vérifié le 31 août 2026).
- « Require status checks » actif dans le ruleset `main` : `lint`, `test`,
  `meson`, `flatpak`, `ui`, mode strict, aucun contournement possible même
  par un admin. `ui` ajouté le 30 octobre 2026 via
  `gh api -X PUT repos/.../rulesets/21536671`, le reste du ruleset vérifié
  identique avant et après.
- Deuxième clé GPG, dédiée à la **signature du dépôt Flatpak** (jamais aux
  commits) : ed25519 `C2CBB256D91B01B920B0BE3898280657575FC9DA`, uid
  « Rature Flatpak repo signing », sans passphrase. Publique versionnée,
  privée dans le secret Actions `FLATPAK_GPG_PRIVATE_KEY`. GitHub Pages
  activé (`build_type=workflow`), sert `https://vertours.github.io/Rature/`.

## Versions retenues

Revérifiées le 12 octobre 2026, à revérifier avant toute mise à jour du
manifeste (`CLAUDE.md` §4 règle 8). Sur Flathub, `//51` est la branche la
plus récente (publiée le 9 octobre 2026), `//52` n'existe pas, aucune
branche n'est marquée en fin de vie. La documentation Flathub des runtimes
ne liste pas les versions, seulement la règle : une branche est supportée
environ un an, jusqu'à la sortie de la stable suivante.

| Élément | Version | Motif |
|---|---|---|
| Runtime | `org.gnome.Platform//51` | Stable courante. SDK 51 : Python 3.14.7, Meson 1.12.0, GTK 4.24.0, libadwaita 1.10.0, PyGObject 3.58.0. Image CI `gnome-51` épinglée par digest |
| Python cible | 3.13 | Besoin du projet, jamais au-dessus de la plus ancienne distribution visée : Mageia 10 est en 3.13.15 (Fedora 44 et Arch en 3.14). `requires-python` et ruff `py313`. Le job `test` de la CI tourne en matrice sur 3.13 (plancher) et 3.14 (runtime) : ruff `py313` bloque la syntaxe 3.14, pas une API de la bibliothèque standard apparue en 3.14. Le check exigé par le ruleset reste `test`, un job de synthèse qui ne passe que si les deux versions passent ; lint et meson restent en 3.14. Une cible `py314` ferait réécrire à `ruff format` des `except (A, B):` en syntaxe 3.14 seule (PEP 758) |
| Version du projet | `2.6.0` | Item de réserve programmé, récurrentes mensuelles, saut et pause (#266). Format de données version 6 (ADR 0012). Préparée le 26 décembre 2026 |
| Meson minimal | 1.9 | Besoin du projet, jamais au-dessus de la plus ancienne distribution visée : Mageia 10 en 1.10.1, Fedora 44 (et la machine) en 1.11.2, Arch en 1.12.1, SDK 51 en 1.12.0. Aucune fonction postérieure à 1.9 utilisée |

`0.10.0` (3 septembre 2026) publie les sept fonctionnalités du chantier 4
(annulation de la dernière suppression, ajout d'une tâche déjà rayée,
raccourcis clavier et fenêtre d'aide, export d'une journée en texte,
recherche dans les archives, fenêtre Statistiques, traduction française
complète) plus le correctif du fichier JSON non-objet.

`0.10.1` (3 septembre 2026) publie le dépôt Flatpak auto-hébergé et le
bundle autonome (§5.2, §5.3) et corrige l'interface restée en anglais sous
Flatpak.

`1.0.0` (8 septembre 2026) ferme la v1 : chantiers 0 à 5 tous terminés, le
critère de fin du chantier 5 est atteint (installation et mise à jour
automatique confirmées sur une machine propre). Aucun changement
fonctionnel depuis `0.10.1`. AUR et COPR repoussés au chantier 6.

`1.1.0` (15 septembre 2026) ferme le chantier 6 : logging structuré
confirmé par `journalctl` en usage réel, paquetage natif (AUR, COPR,
Mageia) préparé et vérifié en conteneur mais pas encore soumis (repoussé
en v3/v4), README et page de présentation refaits, `FUNDING.yml`. Aucune
migration de format (`migrations.py` toujours à vide, rien à couvrir).

`1.3.0` (28 septembre 2026) retire la boîte de dépôt et corrige le menu
« ⋯ » des tâches. Mineure : un retrait serait majeur en SemVer strict,
mais `ROADMAP.md` réserve `2.0.0` à la fin du chantier 8 et prévaut
(`CONTRIBUTING.md`, « Versioning »). Indépendante du bump `//51`.

`1.4.0` (5 octobre 2026) publie le renvoi manuel d'une tâche du jour
vers la réserve (première case de 7.2, PR #139) et la conservation du
focus et du défilement à la reconstruction des listes (PR #138).
Mineure : nouvelle fonctionnalité, aucune migration de format.

`1.4.1` (5 octobre 2026) corrige le décalage de 46 px des numéros et
textes sur les lignes sans flèche (rayées, récurrentes), relevé à la
revue de code (PR #142). Corrective.

`1.5.0` (5 octobre 2026) publie le renvoi d'une tâche du jour par
glisser-déposer sur l'entrée Reserve (PR #144) et le réordonnancement
de la réserve par glisser-déposer (PR #145). Mineure : deux
fonctionnalités, aucune migration de format.

`1.6.0` (12 octobre 2026) publie la récurrente une semaine sur deux
(PR #148) et le format de données version 2, première migration réelle.
Mineure : le changement de format serait majeur en SemVer strict, mais
`ROADMAP.md` réserve `2.0.0` à la fin du chantier 8 et prévaut
(`CONTRIBUTING.md`, « Versioning »). Un fichier écrit en version 2 n'est
plus lisible par `1.5.0` et antérieures.

`1.7.0` (12 octobre 2026) publie la priorité, dernière case de 7.2
(PR #152), et le format de données version 3. Mineure pour la même
raison que `1.6.0`. Un fichier écrit en version 3 n'est plus lisible par
`1.6.0` et antérieures.

`1.7.1` (12 octobre 2026) passe le runtime à GNOME 51 (PR #156).
Corrective : aucune fonctionnalité, aucun changement de format.

`1.8.0` (25 octobre 2026) publie la vue Demain, chantier 7.3 (PR #160 à
#165), et le format de données version 4. Mineure pour la même raison
que `1.6.0`. Un fichier écrit en version 4 n'est plus lisible par
`1.7.1` et antérieures. Clôt le chantier 7.

`2.1.0` (30 octobre 2026) publie la sauvegarde avant migration (PR #196)
et l'alerte sur dossier de données inutilisable au démarrage (PR #197),
plus la politique de sécurité et la garde de `release.yml`. Mineure,
aucun changement de format. Release PR #198 (squash `e9009d9`), tag
`v2.1.0` annoté et signé, `release.yml` vert (run `41055632085`, premier
passage réel de `check-tag`), `rature.flatpak` joint (113 032 octets), le
dépôt sert « Built from e9009d9 ». `flatpak update` par VertOurs le
30 octobre 2026, `flatpak info` affiche `2.1.0`, sans migration.
PKGBUILD et `.SRCINFO` recalés sur l'archive du tag (`sha256sum`
identique sur deux téléchargements) dans un commit de suivi (PR #199),
le dernier : la somme est désormais calculée par `release.yml`.

`2.3.0` (17 novembre 2026) reconnaît les copies de conflit de pCloud
(PR #233), pour la semaine d'usage réel du chantier 10, qui se fait avec
pCloud. Mineure : un `feat` depuis `2.2.0`, aucun changement de format.
Note de version traduite par machine dans les six catalogues. Release PR
#234 (squash `9c1c407`), tag `v2.3.0` annoté et signé, `release.yml` vert
(run `44129043814`).

`2.6.0` (préparée le 26 décembre 2026) publie U1 à U4 (PR #266, squash
`89e0fcc`).
Mineure : des `feat`, et un format de données qui passe à la version 6
(ADR 0012) : tous les appareils se mettent à jour le même jour, compagnon
Android compris. Note de version et description AppStream traduites par
machine dans les six catalogues. Préparée en session cloud à la demande
de VertOurs ; la fusion de la PR de version et le tag sont de sa main.

`2.5.0` (26 décembre 2026) publie le journal détaillé par session et la
fenêtre Preferences (PR #265, squash `9bea58f`). Mineure : un `feat`.
Aucun changement de format. Note de version traduite par machine dans
les six catalogues. Préparée en session cloud à la demande de VertOurs ;
le tag est de sa main.

`2.4.2` (14 décembre 2026) publie les deux correctifs issus de la revue
de code du 11 décembre 2026, sur un fichier de données absent ou
illisible : « Start Empty » fusionne la copie privée dans le jour qu'il
écrit (PR #259), et toute lecture attend 30 secondes avant le message
(PR #260). Correctifs seuls : incrément de patch, aucun changement de
format. Note de version traduite par machine dans les six catalogues, à
la main. Préparée en session cloud à la demande de VertOurs ; la fusion
et le tag sont de sa main.

`2.4.1` (6 décembre 2026) corrige la `2.4.0`, qui ne s'ouvrait pas sur
un dossier synchronisé refusant les liens physiques (PR #251). Correctif
seul : incrément de patch, aucun changement de format. Note de version
traduite par machine dans les six catalogues, à la main. Préparée en
session cloud à la demande de VertOurs, ligne de version de
`pyproject.toml` comprise ; la fusion et le tag sont de sa main.

`2.4.0` (6 décembre 2026) publie la fusion entre appareils façon KeePass
(PR #240, ADR 0010), la relecture automatique toutes les 5 secondes, le
correctif de l'issue #235 (PR #239) et le script d'appoint pour Filen
(PR #244). Mineure : des `feat` depuis `2.3.0` ; le format de données
passe à la version 5, changement que les versions antérieures ne lisent
pas et qui sort en mineure comme de `1.6.0` à `1.8.0` (CHANGELOG,
CONTRIBUTING « Versioning »). Sortie décidée par VertOurs le 6 décembre
2026 pour mettre les PC au format 5 avant le test du compagnon Android,
sans attendre le test sur deux PC avec Filen. Note de version traduite
par machine dans les six catalogues, à la main : le gettext de la
session n'extrait pas les notes de version du metainfo ; relue par un
relecteur indépendant. Préparée en session cloud. Le garde-fou de ces
sessions réserve à VertOurs la ligne de version de `pyproject.toml`, la
fusion et le tag : il les a confiés à la session, par une demande
expresse du 6 décembre 2026, pour cette sortie seulement. La session a
fait la ligne de version et la fusion (#250, squash `93744a1`) ; le tag
`v2.4.0` a été posé par VertOurs.

`1.9.0` (25 octobre 2026) publie les noms accessibles (PR #170) et la
fenêtre Statistiques rafraîchie au passage du jour (PR #171). Mineure,
aucun changement de format.

**Bump vers GNOME 51** : avancé au 12 octobre 2026 par décision de
VertOurs, initialement prévu pas avant le 16 octobre. Touche le
manifeste et l'image CI. Livré dans `1.7.1` (corrective), première
version taguée après le bump.

## Environnement de la machine

- **Deux interpréteurs.** Le venv du projet est en Python 3.13 sans `gi`, il
  sert à `ruff` et `pytest`. `/usr/bin/python3` est en 3.14 avec `gi`
  (GTK 4.22, libadwaita 1.9.3), il sert à lancer l'application hors Flatpak.
- Option Meson `python` : en local
  `meson setup build -Dpython=/usr/bin/python3`. Défaut sous Flatpak et en
  CI.

## Chantiers terminés

- **Chantier 0**, PR #1, 29 août 2026 : dépôt, Meson, gettext, fenêtre vide,
  manifeste Flatpak, CI quatre jobs. Pas à pas dans
  `docs/internal/CHANTIER-0.md`.
- **Deux passes de correctifs**, PR #3 et #4 : revue externe et audit
  interne, règle de style reformulée, CI durcie, manifeste nettoyé. `CLAUDE.md`
  §5.2 tranchée, option (a).
- **Déduplication documentaire**, deux sessions, PR #5 et #6 : spécification
  extraite dans `docs/internal/SPECIFICATION.md`, conventions dans
  `CONTRIBUTING.md`, `CLAUDE.md` réduit de ~27 ko à ~11 ko, renvois
  normalisés sur `SPECIFICATION.md §X`.
- **Chantier 1**, PR #7 à #11 : logique métier de `core/` —
  `models` (Task, ReserveItem, RecurringItem, Deletion), `session` (liste du
  jour et ses opérations), `storage` (JSON atomique, archivage), `migrations`
  (socle). Couverture `rature.core` gatée à 90 % en CI, aucun import `gi`.
- **Chantier 2**, PR #13 à #15 : réserve (CRUD + tirage), récurrentes
  (CRUD + `recurrence.due_on`), passage du jour (`reference_date` bascule
  04:00, `roll_over` en avant seulement, six étapes, multi-jours). `Task`
  gagne `source_created` ; l'archivage écrase (idempotent, ADR 0003 +
  ARCHITECTURE). Couverture `rature.core` 100 %.
- **Durcissement avant chantier 3**, PR #18 à #20 : `Task`/`Deletion`
  validés à la construction, horloges obligatoires partout dans `core/`,
  `Session.move_before` ; couche de coordination `App` (`core/app.py`,
  ouverture/premier lancement/quarantaine, passage du jour automatique,
  enrobage des mutations) ; `config.py` adopté, traductions par
  `gettext.bindtextdomain`/`textdomain`, schéma GSettings de fenêtre posé
  sans être lu, porte de couverture CI à 100 % avec `--cov-branch`,
  dependabot, version 0.2.0. Le chantier 3 peut commencer sans toucher au
  build.
- **Chantier 3**, versions `0.3.0` à `0.9.0` (détail dans `CHANGELOG.md`) :
  interface reconstruite en `.ui` — fenêtre principale (navigation
  latérale, taille et état persistés par GSettings, À propos), vue Jour
  (lecture, édition, réordonnancement par glisser-déposer), vue Réserve
  (+ glisser-déposer d'un élément vers l'entrée Day), vue Récurrentes,
  fenêtre d'archives en lecture seule (`App.archived_session`), et
  l'adaptation aux fenêtres étroites (`AdwBreakpoint` sous 500 unités,
  panneau latéral replié avec bouton retour). Couvre `SPECIFICATION.md`
  §2 et §3 en entier.
- **Purge de dette avant chantier 4**, PR #38 à #46 : revue externe puis
  autocritique du chantier 3. Couplage à l'ordre et à la structure des
  `.ui` supprimé, titres d'en-tête en `AdwWindowTitle`, logique des vues
  factorisée (`inline_rename`, `list_helpers`, `reorder` testé), plantage
  au démarrage sur un JSON non-objet corrigé. Deux points fragiles mais
  corrects laissés commentés. Correctifs #44 et #46 en attente de release.
- **Chantier 4**, PR #49 à #76 : confort et traductions. Annulation de la
  dernière suppression, ajout d'une tâche déjà rayée (Maj+Entrée),
  raccourcis clavier + fenêtre d'aide, export d'une journée en texte,
  recherche dans les archives, fenêtre Statistiques (`core.search`,
  `core.stats`, `App.search_archives` / `archive_matches` / `statistics`).
  Traduction française : `fr.po` à 100 %, tout `_()` extrait
  (`POTFILES.in`), `LC_TIME` réaligné sur la langue des messages au
  démarrage (`rature.i18n`). Couvre `SPECIFICATION.md` §3.11 à §3.14 et le
  critère de langue du `ROADMAP`.
- **Chantier 5**, versions `0.10.0`, `0.10.1` et `1.0.0` (détail dans
  `CHANGELOG.md`) : publication. Qualité façon Flathub sans Flathub
  (`flatpak-builder-lint` manifeste et dépôt en CI, metainfo et README
  complétés, `ARCHITECTURE.md` publié en anglais). Dépôt Flatpak
  auto-hébergé signé sur GitHub Pages (clé et workflow détaillés dans
  « Dépôt » ci-dessous) et bundle `.flatpak` joint à chaque release ;
  installation et mise à jour automatique confirmées sur une machine
  propre. AUR et COPR repoussés au chantier 6, `PKGBUILD` déjà écrit dans
  `build-aux/aur/PKGBUILD`. Clôturé par `1.0.0`, qui ferme la v1.
- **Chantier 6**, PR #107 à #117, 15 septembre 2026 : observabilité et
  finition, aucun changement fonctionnel visible pour l'utilisateur en
  dehors du correctif de focus (non reproduit, voir plus bas). Issue #85
  (trou de couverture `storage`) close en ouverture de chantier.
  Logging stdlib (`rature.logging_setup`, un handler stderr, niveau
  `RATURE_LOG_LEVEL`) branché dans `src/rature.in` ; six points visés,
  cinq instrumentés (démarrage, chemin des données, quarantaine, passage
  du jour, archivage, échec d'écriture ; migration appliquée en attente,
  aucune migration n'existe encore) et confirmés par un lancement réel
  avec `journalctl` le 15 septembre 2026, sur le binaire installé hors
  Flatpak et un dossier de données jetable ; aucun texte de tâche dans
  les quatre captures. Focus après ajout en réserve : bug non
  reproductible par VertOurs ni par l'agent, garde-fou de non-régression
  ajouté (`tests/test_focus_kept_on_add.py`) plutôt qu'un correctif à
  l'aveugle. Paquetage natif préparé et vérifié par une construction
  réelle en conteneur (Arch, Fedora 44, Mageia 10) pour AUR, COPR et
  Mageia, `tests/test_versions.py` étendu pour garder les trois `.spec`/
  `PKGBUILD` synchronisés avec la version du projet ; soumission
  effective repoussée en v3/v4 (comptes personnels requis). README
  refait (statut à jour, trois badges, en-tête recentré sur l'icône
  existante, section « Why another todo app » en première personne),
  page de présentation GitHub Pages étoffée
  (`build-aux/flatpak/index.html`, prend effet au prochain tag `v*`),
  logo abandonné, `FUNDING.yml` ajouté. Alertes de sécurité Dependabot
  activées. Critère de fin atteint le 15 septembre 2026. Clôturé par
  `1.1.0`, coupée le même jour.

- **Chantier 7**, 22 septembre au 25 octobre 2026, versions `1.2.0` à
  `1.8.0` : 7.1 boîte de dépôt livrée puis retirée (ADR 0007, PR #135) ;
  7.2 renvoi en réserve, réordonnancement de la réserve, priorité ; hors
  cases, récurrente une semaine sur deux ; 7.3 vue Demain (ADR 0008,
  PR #160 à #165). Trois migrations réelles (1 → 2, 2 → 3, 3 → 4), chacune
  testée sur des fichiers fabriqués puis confirmée sur les vraies données
  de VertOurs après sauvegarde.
- **Chantier 8**, 25 au 29 octobre 2026, versions `1.9.0` et `2.0.0` :
  noms accessibles (PR #170), Statistiques rafraîchies au passage du jour
  (PR #171), catalogues `es`, `de`, `pt_BR`, `ru`, `eo` en traduction
  machine signalée (PR #174 à #178), formats de date pris au catalogue
  avec repli sans locale, correctifs de la revue de code (PR #179).
- **Chantier 9**, 30 et 31 octobre 2026, versions `2.1.0` et `2.1.1` :
  sauvegarde avant migration (§2.7.10), alerte sur dossier de données
  inutilisable (§3.6), Archives rafraîchie au passage du jour (§3.5).
  Solidité : ADR en anglais, règles ruff `FBT` et `S`, `mypy --strict`
  sur `rature.core` (job `lint`), 27 tests d'interface sous
  `gtk4-broadwayd` (job `ui`, exigé par le ruleset), `SECURITY.md`,
  garde du tag et `sha256` AUR dans `release.yml`. `mypy` et
  `gtk4-broadwayd` validés comme outils de CI (`CLAUDE.md` §4 règle 6).

## Documents

Cadrage relu, contradictions résolues, six cas limites tranchés en
`SPECIFICATION.md` §2.7 le 25 août 2026.

`SPECIFICATION.md` §3, spécification d'interface, ajoutée le 31 août 2026 :
fenêtre principale, les trois vues, fenêtre d'archives, démarrage et refus,
fenêtres étroites, textes et icônes. Entièrement couverte par le
chantier 3, terminé.

`SPECIFICATION.md` §3.11 à §3.14 (raccourcis et fenêtre d'aide, export
texte, recherche dans les archives, fenêtre Statistiques) et la note de
cohérence de langue en §3.8 ajoutées au chantier 4, terminé.

`ROADMAP.md` étendue à la v2 le 4 septembre 2026 (PR #102) : chantiers 6
(observabilité et finition), 7 (capture et réserve) et 8 (confort et
langues), qui closent sur `2.0.0`. `CONTRIBUTING.md` mis à jour en
conséquence : les versions majeures sont désormais pilotées par les
jalons de `ROADMAP.md`, qui prévaut sur les règles d'incrément générales.

`ROADMAP.md` étendue à la v3 le 30 octobre 2026 : chantiers 9 (propreté
et solidité), 10 (synchronisation entre appareils) et 11 (compagnon
Android, Jour et Réserve), qui closent sur `3.0.0`. Todoist abandonné ;
version mobile complète toujours écartée.
