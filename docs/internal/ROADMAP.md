# Roadmap

Cette roadmap décrit la construction, à partir de la spécification. Le POC
est abandonné, voir `docs/adr/0004-abandon-the-prototype.md`.

Chaque chantier a un critère de fin. On ne passe pas au suivant tant qu'il
n'est pas atteint.

> **L'avancement réel vit dans `docs/internal/STATE.md`.** Les cases à cocher de ce
> document décrivent le périmètre de chaque chantier, pas son état.

---

## Vue d'ensemble

### Version 1

| Chantier | Objet | Visible pour l'utilisateur |
|---|---|---|
| 0 | Fondations : dépôt, Meson, CI, licence | Non |
| 1 | Logique métier et tests | Non |
| 2 | Réserve et récurrentes, côté logique | Non |
| 3 | Interface reconstruite | Oui, beaucoup |
| 4 | Confort et traductions | Oui |
| 5 | Publication : dépôt auto-hébergé | Oui |

### Version 2

| Chantier | Objet | Visible pour l'utilisateur |
|---|---|---|
| 6 | Observabilité, finition et paquetage natif | Peu |
| 7 | Capture et réserve | Oui, beaucoup |
| 8 | Confort et langues | Oui |

### Version 3

| Chantier | Objet | Visible pour l'utilisateur |
|---|---|---|
| 9 | Propreté et solidité | Peu |
| 10 | Synchronisation entre appareils | Oui |
| 11 | Compagnon Android : Jour et Réserve | Oui, beaucoup |

`0.9.x` correspond aux chantiers 0 à 4 terminés : fonctionnellement
complet, non publié. `1.0.0` correspond aux chantiers 0 à 5 tous
terminés : l'application est installable et se met à jour depuis le
dépôt auto-hébergé. C'est la clôture de la v1.

`2.0.0` correspond aux chantiers 6, 7 et 8 tous terminés, chacun avec
son critère de fin atteint. C'est la v2. Les versions `1.x`
intermédiaires suivent les règles d'incrément de `CONTRIBUTING.md`.

`3.0.0` correspond aux chantiers 9, 10 et 11 tous terminés, chacun avec
son critère de fin atteint. C'est la v3. Planifiée avec VertOurs le
30 octobre 2026. Les versions `2.x` intermédiaires suivent les mêmes
règles.

---

## Chantier 0 : fondations

Aucune fonctionnalité. On construit la chaîne de production.

- [ ] Créer le dépôt GitHub public
- [ ] Licence GPL-3.0, fichier LICENSE et en-têtes de fichiers
- [ ] Arborescence complète, vide mais en place
- [ ] Meson qui construit une fenêtre vide
- [ ] gettext branché, un `fr.po` même presque vide
- [ ] `pyproject.toml` avec ruff et pytest configurés
- [ ] Manifeste Flatpak qui appelle Meson
- [ ] CI GitHub Actions : ruff, pytest, construction du Flatpak
- [ ] Désactiver merge commit et rebase merge dans les réglages GitHub
- [ ] CHANGELOG.md initialisé

**Critère de fin** : une pull request de test passe au vert, et
`flatpak run io.github.vertours.Rature` ouvre une fenêtre vide.

Détail commande par commande dans `docs/internal/CHANTIER-0.md`.

---

## Chantier 1 : logique métier

Écrire la logique métier dans `core/`, en anglais, d'après la spécification
de `SPECIFICATION.md`.

- [ ] `models.py` : dataclasses Task, ReserveItem, RecurringItem
- [ ] `session.py` : ajout, rayure, renommage, suppression, verrouillage
- [ ] `storage.py` : chemins XDG, écriture atomique, archivage
- [ ] `migrations.py` : socle de migration, sans migration à écrire
      pour l'instant, le format naît en version 1
- [ ] Tests couvrant chaque règle. Le socle de migration est testé à vide,
      aucune migration à écrire tant que le format reste en version 1

**Critère de fin** : `pytest --cov=rature.core --cov-fail-under=90` passe en CI, et
aucun fichier de `core/` n'importe `gi`.

---

## Chantier 2 : réserve et récurrentes

La réserve et les récurrentes, côté logique uniquement.

- [ ] Réserve : ajouter, renommer, supprimer, envoyer au jour
- [ ] Retour automatique en réserve des tâches non faites
- [ ] Récurrentes : modèles avec jours de la semaine
- [ ] Injection des récurrentes au passage du jour
- [ ] Détection du changement de date à l'ouverture
- [ ] Réserve et récurrentes présentes dès la version 1 du format,
      aucune migration à écrire
- [ ] Une tâche tirée de la réserve puis renommée y retourne renommée (`SPECIFICATION.md` §2.7.1)
- [ ] Une récurrente à `weekdays` vide est refusée par core (`SPECIFICATION.md` §2.7.2)
- [ ] Supprimer une tâche issue de la réserve ne la fait pas revenir (`SPECIFICATION.md` §2.7.3)
- [ ] Le passage du jour dédoublonne, l'ajout manuel en réserve non (`SPECIFICATION.md` §2.7.4)
- [ ] Une journée remplie à 01:00 est archivée sous la date de la veille (`SPECIFICATION.md` §2.7.5)
- [ ] Les horodatages stockés portent leur décalage horaire (`SPECIFICATION.md` §2.7.6)

**Critère de fin** : tous les cas de passage du jour sont testés, y compris
le passage de plusieurs jours d'un coup et le passage à cheval sur minuit.

---

## Chantier 3 : interface

Reconstruction en `.ui`, branchée sur un coeur déjà testé.

- [ ] Lecture des archives dans `core` : liste des dates, chargement d'une journée
- [ ] Fenêtre principale : `App` détenue par l'application, erreurs de démarrage, taille de fenêtre, navigation latérale
- [ ] Vue Jour en lecture seule : rayées en haut, en cours en dessous, numéros
      stables, bannière de quarantaine (`StartupOutcome.RECOVERED_FROM_CORRUPTION`,
      reportée depuis la PR de la fenêtre principale)
- [ ] Vue Jour en édition : ajouter, rayer, dérayer, renommer, supprimer, figer
- [ ] Réordonnancement des tâches par glisser-déposer à l'intérieur d'un bloc
- [ ] Vue Réserve, avec bouton d'envoi vers le jour
- [ ] Glisser-déposer de la réserve vers l'entrée Jour du panneau
- [ ] Vue Récurrentes, avec choix des jours
- [ ] Fenêtre d'archives
- [ ] Adaptation aux fenêtres étroites

**Critère de fin** : l'application couvre toute la spécification de
`SPECIFICATION.md`, §2 et §3, réserve et récurrentes comprises.

---

## Chantier 4 : confort et traductions

- [ ] Raccourcis clavier et fenêtre d'aide
- [ ] Ajout direct d'une tâche déjà rayée
- [ ] Annulation de la dernière suppression : restauration depuis le journal
      `deletions`, puis retrait de l'entrée
- [ ] Recherche dans les archives
- [ ] Export d'une journée en texte
- [ ] Traduction française complète. Cohérence de langue de bout en bout :
      les chaînes de l'interface, la date de l'en-tête et les noms de
      jours (`SPECIFICATION.md` §3.4) sont dans la même langue, jamais une
      traduction partielle. Cas à traiter : une machine dont `LC_MESSAGES`
      et `LC_TIME` divergent, où la date pourrait rester dans une autre
      langue que l'interface
- [ ] Fenêtre Statistiques, périmètre défini en `SPECIFICATION.md` §2.6

**Critère de fin** : `msgfmt --statistics` ne signale aucune chaîne non
traduite pour `fr`, aucune action fréquente n'est sans raccourci, et la
fenêtre Statistiques n'affiche aucune appréciation, seulement des nombres.

---

## Chantier 5 : publication

Flathub est écarté, voir `docs/adr/0001-reject-flathub.md`. Les exigences
de qualité qu'il imposait sont conservées : elles servaient la
maintenabilité autant que la conformité.

### 5.1 Qualité, inchangé

- [ ] Runtime GNOME à jour, jamais en fin de vie
- [ ] Captures d'écran
- [ ] metainfo complet : liens, description, couleur de marque, releases
- [ ] `appstreamcli validate` sans erreur
- [ ] `desktop-file-validate` sans erreur
- [ ] `flatpak-builder-lint` sans erreur, utile même hors Flathub
- [ ] README en anglais avec captures et instructions d'installation
- [ ] Release taguée sur GitHub, CHANGELOG à jour

### 5.2 Canal principal : dépôt Flatpak auto-hébergé

Un dépôt Flatpak statique publié sur GitHub Pages. C'est ce qui remplace
Flathub, et ça conserve les mises à jour automatiques.

- [ ] Générer une clé GPG de signature du dépôt, la sauvegarder hors
      machine, et stocker la partie privée en secret GitHub. Sans elle,
      plus aucune mise à jour publiable sur ce dépôt
- [ ] Construire et exporter le dépôt (`flatpak build-export`)
- [ ] Publier sur GitHub Pages via une action à chaque tag
- [ ] Fournir un fichier `.flatpakrepo` pour `flatpak remote-add`
- [ ] Documenter les deux commandes d'installation dans le README

L'utilisateur ajoute le dépôt une fois, puis reçoit les mises à jour comme
n'importe quelle application Flatpak.

### 5.3 Canal de secours : bundle en pièce jointe

- [ ] Générer un fichier `.flatpak` autonome (`flatpak build-bundle`)
- [ ] Le joindre à chaque release GitHub

Installation en une commande, sans mises à jour automatiques. Utile pour
essayer sans ajouter de dépôt.

AUR et COPR (paquets natifs, anciennement §5.4) ne conditionnent plus la
1.0 : décision du 8 septembre 2026, repoussés au chantier 6. Le `PKGBUILD`
écrit à ce stade vit dans `build-aux/aur/PKGBUILD`.

**Critère de fin** : l'application s'installe et se met à jour depuis le
dépôt auto-hébergé, et la publication d'une version reste automatisée.

---

## Chantier 6 : observabilité et finition

Rendre l'application diagnosticable avant d'y ajouter de la complexité.
Aucune fonctionnalité nouvelle pour l'utilisateur, en dehors d'une
correction.

- [ ] `logging` de la bibliothèque standard, un logger par module, aucune
      dépendance nouvelle
- [ ] Sortie vers stderr, donc lisible par `journalctl` sous Flatpak
- [ ] Niveau réglable par variable d'environnement, `INFO` par défaut
- [ ] Aucun texte de tâche ni de réserve dans les journaux au niveau par
      défaut. Ces textes sont des données personnelles. Les identifiants et
      les compteurs suffisent au diagnostic
- [ ] Points instrumentés au minimum : démarrage, chemin des données,
      passage du jour, archivage, échec d'écriture, migration appliquée
- [ ] Correction : le focus remonte et ne reste pas en place après un ajout
      en réserve
- [ ] README affiné, captures à jour, rendu plus attractif
- [ ] Logo revu
- [ ] Page statique de présentation du projet sur GitHub Pages, en plus du
      dépôt Flatpak déjà servi là
- [ ] Sponsoring : `FUNDING.yml` et mention dans le README

### Paquetage natif

Repoussé du chantier 5 (décision du 8 septembre 2026) : la 1.0 ne dépend
que du dépôt auto-hébergé et du bundle, pas des paquets natifs. Le
`PKGBUILD` écrit au chantier 5 vit déjà dans `build-aux/aur/PKGBUILD`.

Le chantier 6 prépare et vérifie les fichiers de paquetage ; la
soumission effective sur chaque plateforme est repoussée en v3/v4
(décision du 15 septembre 2026, voir « Repoussé volontairement ») : elle
demande un compte personnel de VertOurs par plateforme, que l'agent n'a
pas et ne doit pas créer à sa place.

- [ ] **AUR** (Arch) : `PKGBUILD` prêt dans `build-aux/aur/`, avec son
      `.SRCINFO`. Soumission repoussée en v3/v4
- [ ] **COPR** (Fedora) : `rature.spec` prêt dans `build-aux/copr/`,
      construction et `meson test` vérifiés en conteneur Fedora 44.
      Reconstruction automatique depuis le dépôt git à activer côté COPR
      au moment de la soumission. Soumission repoussée en v3/v4
- [ ] **Mageia** : `rature.spec` prêt dans `build-aux/mageia/`,
      construction et `meson test` vérifiés en conteneur Mageia 10.
      Soumission repoussée en v3/v4

Écartés volontairement : PPA Ubuntu, OBS, et les dépôts officiels Fedora ou
Debian, qui demandent parrainage, revue et un engagement de maintenance hors
de proportion pour une personne seule.

**Critère de fin** : `journalctl` montre le démarrage, le passage du jour
et un échec d'écriture provoqué ; aucun texte de tâche n'apparaît dans les
journaux au niveau par défaut ; le focus reste en place après un ajout en
réserve ; les fichiers de paquetage natif sont prêts et vérifiés, la
soumission effective repoussée en v3/v4.

---

## Chantier 7 : capture et réserve

Travail sur la réserve et la priorité. La capture depuis le téléphone,
prévue en 7.1, a été livrée puis retirée (voir ci-dessous).

La vue Jour n'est pas concernée. Les numéros, les rayées, le passage à
04:00, l'annulation de suppression et les archives restent locaux et
inchangés.

### 7.1 Boîte de dépôt (retirée)

Livrée dans `1.2.0` le 24 septembre 2026, retirée le 28 septembre 2026 sur
décision de VertOurs : le dépôt d'un fichier texte ne convient pas à
l'usage réel. Motifs et périmètre du retrait :
`docs/adr/0007-text-inbox.md`, section « Withdrawal ». La
synchronisation avec le téléphone passe dans « Repoussé volontairement ».

### 7.2 Réserve et priorité

- [x] Renvoi manuel d'une tâche du jour vers la réserve : méthode dans
      `core` et bouton (`SPECIFICATION.md` §2.5 et §3.2), le
      5 octobre 2026
- [x] Renvoi par glisser-déposer d'une tâche du jour vers l'entrée
      Reserve du panneau latéral, même méthode que le bouton
      (`SPECIFICATION.md` §3.2), le 5 octobre 2026
- [x] Réordonnancement manuel des items de la réserve, par
      glisser-déposer comme la vue Jour (`SPECIFICATION.md` §2.5 et
      §3.3), le 5 octobre 2026
- [x] Priorité : marqueur visuel seul, aucun effet sur l'ordre d'affichage
      ni sur les numéros. S'applique aux tâches du jour et aux items de
      réserve (`SPECIFICATION.md` §2.5, §2.7.8, §3.2 et §3.3), le
      12 octobre 2026
- [x] Migration de format pour le champ de priorité, version 2 → 3. La
      première migration réelle (1 → 2) est celle de la récurrente une
      semaine sur deux, ci-dessous. Le 12 octobre 2026

**Critère de fin** : la priorité n'a aucun effet sur l'ordre ; la
migration s'applique sans perte sur un fichier de version antérieure.

### Hors cases prévues : récurrente une semaine sur deux

Ajoutée le 12 octobre 2026 sur décision de VertOurs, en dehors du cadrage
initial du chantier 7. Besoin réel : deux activités toujours en semaine A,
deux autres toujours en semaine B. Décisions et règle de parité :
`SPECIFICATION.md` §2.5, §2.7.7 et §3.4.

- [x] `RecurringItem.every_other_week_from` (lundi d'une semaine active,
      `null` pour chaque semaine) et règle de parité dans `recurrence.py`,
      lundi calculé dans `core` à partir de la date de référence, le
      12 octobre 2026
- [x] Format de données version 2, migration 1 → 2 testée sur un fichier
      principal et une archive de version 1, le 12 octobre 2026
- [x] Formulaire et sous-titre de la vue Récurrentes (`SPECIFICATION.md`
      §3.4), chaînes traduites, le 12 octobre 2026

**Critère de fin** : sur quatre semaines consécutives incluant le passage
de 2026 à 2027, chaque semaine n'injecte que la paire attendue, jamais les
deux, jamais aucune ; un fichier de version 1 migre sans perte et ses
récurrentes hebdomadaires s'injectent comme avant.

### 7.3 Préparer le lendemain

Besoin confirmé à l'usage (retour du 8 septembre 2026, après une semaine
sur `0.10.1`) : pouvoir préparer la liste du jour suivant avant le
passage de 04:00. Ce n'est pas un simple ajout : `SPECIFICATION.md` §2.5
ne connaît aujourd'hui qu'une seule journée active, et `CLAUDE.md` pose
« sans planification » comme principe fondateur du projet (§1).

- [x] Session de cadrage dédiée avant tout code, tenue avec VertOurs le
      12 octobre 2026 : une vue Demain, liste séparée de la journée et de
      la réserve, qui devient la liste du prochain jour qui démarre.
      Décaler une tâche du jour vers Demain : oui, geste explicite.
      Paramètre de report automatique : non, voir « Repoussé
      volontairement »
- [x] ADR documentant la décision et son articulation avec §2.5 :
      `docs/adr/0008-prepare-tomorrow.md`, le 12 octobre 2026
- [x] `SPECIFICATION.md` mis à jour avant l'implémentation, pas après :
      seize points de détail validés le 12 octobre 2026, reportés le
      25 octobre 2026 (§2.5 bloc Demain et étape 7, §2.7.9, §3.16)
- [x] `core` : liste Demain (ajout, renommage, réordonnancement,
      suppression, priorité, tirage depuis la réserve), décalage d'une
      tâche du jour vers Demain et retour de Demain vers le jour, étape 7
      du passage du jour, récurrentes dues affichées. PR #162 et #163, le
      25 octobre 2026
- [x] Format de données version 4, migration 3 → 4 testée sur des
      fichiers v3 principal et archive, et chaîne depuis v1. PR #161, le
      25 octobre 2026
- [x] Vue Demain dans le panneau latéral, entrées de menu et
      glisser-déposer « Move to tomorrow » (jour et réserve) et « Move to
      today », raccourcis `Ctrl+1` à `Ctrl+4` dans l'ordre du panneau,
      chaînes traduites. PR #164 et #165, contrôlées visuellement par
      VertOurs le 25 octobre 2026

**Critère de fin** : une liste préparée devient la liste du jour au
passage suivant, après les récurrentes et dans son ordre, même après
plusieurs jours sans ouverture ; rien n'est perdu ; aucune tâche de Demain
ne porte de numéro avant d'entrer dans une journée.

**Ne commence pas avant que la spec ci-dessus soit validée.** L'abandon du
POC (ADR 0004) vient exactement du scénario inverse : une fonctionnalité
codée avant que la spec ne la décrive.

---

## Chantier 8 : confort et langues

- [x] Fenêtre Statistiques rafraîchie pendant qu'elle est ouverte, sans
      avoir à la refermer. PR #171, le 25 octobre 2026
- Fenêtre Archives rafraîchie de la même façon : relevée au cadrage de
  8.3 le 25 octobre 2026, hors critère de fin. Passe au chantier 9 le
  30 octobre 2026
- [x] Catalogues `es`, `de`, `pt_BR`, `ru`, `eo`. PR #174 à #178, le
      29 octobre 2026
- [x] Date de la barre latérale des Archives traduisible comme la date
      longue : `%d %B %Y` donne « 05 octubre 2026 » en espagnol, au
      lieu de « 5 de octubre de 2026 ». Relevé au contrôle visuel de
      `es` le 29 octobre 2026, hors critère de fin. Fait avant `2.0.0`,
      à la revue de code du 29 octobre 2026
- [x] Job CI de traduction :
      `msgfmt --check --check-format --check-header`. Déjà couvert par
      `tests/static/test_translations.py`, lancé en CI dans le job `test` sur
      chaque catalogue de `po/LINGUAS` : `--check` inclut les deux autres
      options. Constaté le 25 octobre 2026, aucun job séparé
- [x] Les traductions produites par machine sont signalées comme telles dans
      l'en-tête du `.po` concerné. Transparence sur l'origine, pas de
      traducteur humain attribué à tort. Le 29 octobre 2026
- [x] Nom accessible (`accessibility` / `label`) sur chaque bouton à icône
      seule des lignes et des en-têtes : aujourd'hui seule l'infobulle les
      décrit. Relevé à la revue de code du 5 octobre 2026. PR #170, le
      25 octobre 2026

**Critère de fin** : `msgfmt --statistics` ne signale aucune chaîne non
traduite pour chaque catalogue livré, le job CI de traduction est vert, et
la fenêtre Statistiques se met à jour sans être refermée.

---

## Chantier 9 : propreté et solidité

Issu de la revue du 30 octobre 2026. Peu visible pour l'utilisateur :
protéger ses données, durcir la chaîne de publication, préparer le code
aux chantiers 10 et 11. Deux nouveaux outils de CI validés par VertOurs
le 30 octobre 2026 (`CLAUDE.md` §4 règle 6) : `mypy` et `gtk4-broadwayd`.

### Données

- [x] Sauvegarde avant migration : quand le chargement applique au moins
      une migration, copier `data.json` en `data.json.v<N>.bak` avant la
      première écriture, une seule fois. `SPECIFICATION.md` mis à jour
      avant le code
- [x] `OSError` au démarrage (permission, disque plein, quarantaine
      impossible) : `Gtk.AlertDialog` puis fermeture, sur le modèle de
      `FutureVersionError`. Quatrième cas ajouté à `SPECIFICATION.md` §3.6
- [x] Fenêtre Archives rafraîchie au passage du jour : ouverte pendant le
      passage, elle ne montre pas la journée qui vient d'être archivée.
      Reste du chantier 8. `SPECIFICATION.md` §3.5 mis à jour, le
      30 octobre 2026

### Sécurité

- [x] `release.yml` : refuser, avant le build, toute entrée qui n'est pas
      un tag existant au format `vX.Y.Z`
- [x] `SECURITY.md` : contact, délai de réponse, versions supportées
- [x] Dépendances de développement en versions exactes, écosystème `pip`
      dans `dependabot.yml`
- [x] Règles ruff `S` (bandit) activées ; l'`assert` de
      `recurring_form.py` devient un `if`/`raise`

### Propreté

- [x] Provenance réserve regroupée en un seul champ optionnel dans `Task`
      et `PreparedTask`. Sérialisation inchangée, donc aucune migration.
      `ReserveSource`, étendu à `Deletion` ; l'invariant « source si et
      seulement si `origin` vaut `reserve` », déjà écrit dans
      `ARCHITECTURE.md`, est désormais vérifié dans les deux sens. Le
      30 octobre 2026
- [x] `mypy --strict` sur `rature.core` en CI, vert. mypy `2.4.1` épinglé,
      lancé dans le job `lint`, configuration dans `pyproject.toml`. Le
      30 octobre 2026
- [x] Renvois « ADR 0007 addendum » corrigés en ADR 0003 (`storage.py`
      trois fois, `app.py` une fois)
- [x] Commentaires périmés : `models.py` (« milestone 4's undo »),
      manifeste Flatpak (« one translation »)
- [x] `window._perform` : `_logger.exception` au lieu de
      `traceback.print_exc`
- [x] Booléens positionnels passés en paramètres nommés (`set_priority`
      et voisins)

### Maintenabilité

- [x] Tests d'interface réels sous `gtk4-broadwayd` en CI, sortis de
      « Repoussé volontairement » : au moins ajouter, rayer, renommer, et
      le glisser-déposer dans le jour et la réserve. Infrastructure et
      premier test (ajouter) faits le 30 octobre 2026 : job CI `ui`,
      `build-aux/ui-tests.sh` dans le SDK GNOME 51, `tests/ui/`. Rayer,
      dérayer, renommer et le glisser-déposer (jour et réserve) le même
      jour : broadway ne synthétise pas de geste de pointeur, le test joue
      le `drag-begin` puis émet le vrai signal `drop` de la ligne cible
- [x] Ensuite seulement : base commune aux lignes `task_row`,
      `reserve_row` et `prepared_row` (glisser-déposer, renommage,
      priorité, suppression). Les différences voulues (`COPY` pour la
      réserve) restent explicites. `EditableRow` (`editable_row.py`), le
      30 octobre 2026 ; 27 tests d'interface, dont les dépôts sur le
      panneau latéral
- [x] `sha256` du `PKGBUILD` et du `.SRCINFO` calculée dans `release.yml`
      après le tag : plus de commit de rattrapage. Les copies du dépôt
      gardent `SKIP` (l'archive d'un tag ne peut contenir sa propre
      somme), les copies remplies sont jointes à la release
      (`rature-aur.tar.gz`). Le 30 octobre 2026

### Présentation du dépôt

- [x] README : « Status » en deux lignes ; nouvelle section
      « Engineering » (séparation `core`/`ui` testée, couverture 100 % sur
      `core`, écritures atomiques avec `fsync`, format versionné et
      migrations testées, dépôt Flatpak signé, CI épinglée, commits
      signés, lien vers les ADR) ; `pytest --cov` dans « Run the checks ».
      PR #208, le 30 octobre 2026
- [x] Langue des ADR : traduites en anglais, fichiers renommés, décision
      de VertOurs le 30 octobre 2026
- [x] `STATE.md` déplacé dans `docs/internal/`, renvois mis à jour
      (`CLAUDE.md`, `CONTRIBUTING.md`, `ROADMAP.md`). Le 30 octobre 2026 ;
      `CONTRIBUTING.md` n'y renvoyait pas, mais les workflows, l'ADR 0005
      et `CHANTIER-0.md` si. Le commentaire de l'icône SVG perd son renvoi :
      allongé, il faisait échouer `appstreamcli compose`
      (`icon-file-read-error`), cause exacte non élucidée
- [x] En-tête du CHANGELOG aligné sur `CONTRIBUTING.md` (versions
      majeures pilotées par la roadmap). Le 30 octobre 2026
- [x] Captures d'écran Demain et Réserve (VertOurs), le 30 octobre 2026.
      Gardées avec le menu « ⋯ » ouvert, fond du bureau visible sur les
      bords : choix de VertOurs

Au fil de l'eau, hors critère : élaguer les docstrings longues quand on
touche un fichier ; découper `Session` si le chantier 10 la fait trop
grossir.

À la charge de VertOurs, hors dépôt : secret `FLATPAK_GPG_PRIVATE_KEY`
dans l'environnement `release`, limité aux tags `v*` ; CodeQL en
configuration par défaut.

**Critère de fin** : un fichier migré laisse sa sauvegarde ; un dossier de
données illisible au démarrage affiche une alerte au lieu de fermer
l'application ; `mypy --strict` et les tests `gtk4-broadwayd` sont verts
en CI ; la release suivante ne demande aucun commit de rattrapage.

---

## Chantier 10 : synchronisation entre appareils

Décisions déjà prises le 30 octobre 2026 :

- Pas de moteur de fusion, pas de verrou exclusif (un téléphone reste
  ouvert en permanence). Le moteur de fusion est revu le 1er décembre
  2026 : fusion façon KeePass (ADR 0010, « Fusion façon KeePass »
  ci-dessous)
- Avant chaque écriture, relire le fichier ; s'il a changé, recharger puis
  rejouer le geste sur les données fraîches
- Le téléphone (chantier 11) est le cas de référence, pas un ajout tardif

### Cadrage du 31 octobre 2026

Session de cadrage tenue avec VertOurs. Ce qui suit alimente l'ADR 0009,
qui le reformule en anglais et le complète des résultats de l'essai.

1. **Outil** : conçu pour tout outil qui synchronise des fichiers
   entiers, testé et documenté avec Syncthing seul. Seuls ses fichiers de
   conflit sont reconnus. Élargi à pCloud le 17 novembre 2026 (ADR 0009,
   addendum) : fonction Sync seulement, copies `conflicted` reconnues. Le client Android de Syncthing est à vérifier au
   chantier 11, pas de mémoire.
2. **Dossier, plan A** : choisi par le portail
   (`Gtk.FileDialog.select_folder`), sans toucher aux `finish-args`.
   Rature ne change les droits que de ses propres fichiers, jamais ceux du
   dossier choisi. Le choix du dossier vit dans GSettings, hors du dossier
   de données.
3. **Plan B, écrit avant l'essai** : Syncthing, côté hôte, synchronise
   directement le dossier de données de l'application
   (`~/.var/app/io.github.vertours.Rature/data/rature` sous Flatpak).
   Ni portail, ni FUSE, ni permission ; `os.replace`, `fsync`, `chmod` et
   les notifications de fichier fonctionnent normalement. On y perd le
   dialogue du point 8 : rejoindre le dossier se fait dans Syncthing, avec
   une consigne écrite (dossier vide sur la deuxième machine). Retenu si
   l'essai invalide le portail, sans être une solution dégradée.
4. **Conflits** : fichiers `*.sync-conflict-*` repérés à côté de
   `data.json` et dans `archive/`. Bandeau tant qu'un tel fichier existe,
   avec l'action « Ouvrir le dossier ». Pas de fusion, pas de résolution
   dans l'application, Rature ne les supprime jamais.
5. **Passage du jour** : jamais écrit seul. Appliqué en mémoire au
   chargement, écrit avec le premier vrai geste, qui relit avant. Sinon un
   portable qui sort de veille passe le jour avant que Syncthing ait livré
   le fichier du matin, et les tâches du matin partent en conflit à chaque
   réveil.
   **Limite connue, à écrire dans l'ADR** : un geste dans la minute qui
   suit le réveil, avant que Syncthing ait livré, donne deux modifications
   réellement différentes. Conflit signalé, rien de plus.
6. **Archives** : synchronisées, le dossier synchronisé est tout le
   dossier de données. Rien de propre à une machine n'y vit (vérifié :
   état de la fenêtre et choix du dossier dans GSettings, journaux sur
   stderr). Les fichiers temporaires de l'écriture atomique restent tels
   quels ; au démarrage, Rature supprime les siens restés en place après
   un plantage (motif exact, liens symboliques ignorés).
7. **Fichier illisible ou absent** : jamais de journée vide écrite
   d'office, ni de renommage `.bad-*` (renommer un fichier qui arrive,
   c'est déjà écrire). Message bloquant avec « Réessayer » et une porte de
   sortie explicite : mettre le fichier de côté s'il existe, puis repartir
   d'une journée vide, après confirmation. C'est l'utilisateur qui décide
   d'écrire. Créer `data.json` n'arrive qu'au moment de rejoindre le
   dossier, jamais implicitement au démarrage.
8. **Rejoindre un dossier qui contient déjà `data.json`** : le fichier du
   dossier est pris, le fichier local mis de côté en sauvegarde, sans
   fusion. Le dialogue dit clairement où part le fichier local. Dossier
   vide : les données locales y sont copiées.
9. **Deux versions de Rature sur le même dossier** : une
   `FutureVersionError` à la relecture interdit toute écriture et demande
   une mise à jour. Sinon l'ancienne version écrase le nouveau format.
10. **Affichage périmé** : relire `data.json` quand la fenêtre reprend le
    focus, sans surveillance de fichier. Lignes reconstruites seulement si
    l'empreinte du fichier a changé ; jamais pendant qu'un menu « ⋯ » ou
    un renommage est ouvert, le rechargement attend sa fermeture (retrait
    de l'ADR 0007).
11. **Validation des types au chargement** : stricte, champ par champ.
    Aujourd'hui `"done": "yes"` ou `"text": 42` passent `Task.from_dict`
    et ne casseraient que plus loin, dans l'interface.

**Question ouverte pour l'ADR, soulevée par VertOurs : faut-il un mode
synchronisé ?** Les points 5, 7 et 10 sont sans risque en local aussi. Les
appliquer toujours supprime un réglage, un chemin de code et le risque
d'oublier d'activer le mode (plan B surtout). Recommandation de l'agent :
pas de mode, avec deux réserves à trancher dans l'ADR :

- distinguer un premier lancement d'un fichier disparu par l'existence du
  dossier de données plutôt que par un drapeau GSettings : premier
  lancement si le dossier n'existe pas, fichier disparu s'il existe sans
  `data.json`. Un drapeau GSettings ne suit pas les données quand le
  dossier change (plan A), et bloquerait chaque lancement de test sur un
  `XDG_DATA_HOME` jetable neuf, qui partage le dconf de l'hôte ;
- coût visible en local du point 5 : la journée d'hier n'apparaît dans
  Archives, Statistiques et l'export qu'après le premier geste du jour.
  À accepter, ou à couvrir en servant la journée archivée en attente
  depuis la mémoire.

Le comportement local actuel du fichier illisible (mis de côté
automatiquement, journée vide, bandeau) change avec le point 7 :
`SPECIFICATION.md` §3.6 est à reprendre en conséquence.

**Sorti du chantier** : passage du jour déterministe (identifiants dérivés
de la date et de la source, aucun horodatage d'exécution, sérialisation
stable). Avec l'écriture différée, il ne protège plus que
`archive/<D>.json`, et seulement quand `data.json` est déjà en conflit.
Noté dans « Repoussé volontairement ». Réintégré le 1er décembre 2026 :
la fusion en a besoin (ADR 0010).

### Découpage

- [x] Session de cadrage avec VertOurs, le 31 octobre 2026
- [x] Validation stricte des types au chargement (point 11), indépendante
      du reste. Clés inconnues refusées, listes du fichier principal
      exigées. Vérifiée sur les fichiers réellement écrits par six
      versions publiées (`tests/data/formats/`, régénérés depuis les
      tags) et sur une copie des vraies données de VertOurs. Hors
      périmètre, à reprendre si le rejeu des gestes en a besoin : règles
      qui croisent plusieurs champs (identifiants en double, `counter`
      inférieur au plus grand `num`, texte vide)
- [x] Essai jetable, hors dépôt, sur le montage du portail : `os.replace`
      et `fsync` ; `chmod` `0o600`/`0o700` des fichiers de Rature (un
      échec serait un `OSError` au démarrage) ; accès qui survit à un
      redémarrage ; notifications de fichier, supposées absentes ;
      `Gtk.FileLauncher` sur le dossier pour « Ouvrir le dossier ».
      Fait le 31 octobre 2026, avant et après redémarrage : tout passe
      sauf les notifications, absentes comme prévu. **Verdict : plan A.**
      Non couverts, à vérifier à l'implémentation : `os.link` de la
      sauvegarde avant migration, livraison réelle par Syncthing
- [x] ADR 0009 (`docs/adr/0009-sync-through-a-chosen-folder.md`). Pas de
      mode synchronisé ; retard local des archives jusqu'au premier
      geste du jour accepté. Décisions de VertOurs du 31 octobre 2026
- [x] `SPECIFICATION.md` mis à jour avant l'implémentation : §2.5
      (écriture différée), §2.9 et §3.17 (nouvelles), §3.1, §3.2, §3.5,
      §3.6 (refondue), §3.8, §3.14, §3.16. Le 1er novembre 2026, avec
      VertOurs, bloc par bloc. Écart avec l'ADR 0009 sur les archives à
      la jonction, consigné dans son addendum
- [x] Essai de `os.link` sur le montage du portail, dans le Flatpak, le
      1er novembre 2026 : tout passe, aucun repli nécessaire (ADR 0009,
      addendum). Démenti le 6 décembre 2026 sur un dossier synchronisé
      réel : repli ajouté (addendum de ce jour-là)

Règles communes, sur le dossier local :

- [x] A1. Fichiers temporaires restés après un plantage supprimés au
      démarrage (ADR 0009), le 1er novembre 2026
- [x] A2. Annulation par identifiant, pile en mémoire (§3.2). La pile se
      vide au passage du jour dès cette PR, sans attendre A4 : la minuterie
      passe encore le jour et le journal part avec l'archive. Sans cela,
      une suppression faite avant 04:00 laisse le bouton actif sur un
      journal vide, et le clic lève une `KeyError` traitée comme un bogue
- [x] A3. Démarrage sans écriture, message bloquant, mise de côté, fin de
      la quarantaine (§2.9, §3.6). `restrict_data_dir_permissions` suppose
      à tort que le dossier existe après `App.open` (commentaire de
      `core/app.py`) : faux au premier lancement, où rien n'est créé avant
      le premier geste
- [x] A4. Passage du jour en mémoire, écrit au premier geste (§2.5, §3.1,
      §3.5, §3.14). Nouvelle chaîne de la bannière de nouveau jour, six
      catalogues (§3.8)
- [x] A5a. Relecture avant le geste, empreinte SHA-256, passage du jour
      sur les données relues, geste refusé et toast (§2.9, §3.17). Tests
      « deux appareils » dans `core`, deux `App` sur le même dossier
      temporaire, chacune avec son horloge :
      - sortie de veille : A passe le jour en mémoire, B écrit sur la
        veille, puis premier geste de A. Rien de perdu, l'archive de la
        veille contient les gestes de B
      - premier geste visant une récurrente après le second passage du
        jour : refusé, avec l'exception dédiée
      - annulation refusée après le passage du jour écrit par l'autre
        appareil
      - fichier écrit par une version future par B : aucune écriture de A
- [x] A5b. Erreurs de relecture en cours d'exécution : version future,
      alerte attachée à la fenêtre puis `quit` ; message bloquant attaché
      à la fenêtre, geste non écrit (§3.6). À enchaîner juste après A5a :
      entre les deux, une erreur de relecture n'écrit rien mais reste peu
      parlante
- [x] A6. Rechargement au retour du focus, nettoyage de la pile (§3.1,
      §3.2, §3.5, §3.14). Test `gtk4-broadwayd` du cas de l'ADR 0007 : menu
      « ⋯ » ouvert, fichier changé, retour du focus. La ligne n'est pas
      détruite, le rechargement a lieu à la fermeture du menu. Au retour
      du focus, appeler aussi la détection du passage du jour (en mémoire,
      sans écrire) : au réveil, la fenêtre reprend le focus, ce qui referme
      le créneau de la décision 1, où un geste sur un fichier inchangé
      s'applique à la journée affichée
- [x] A7. Bannière de conflit, bannière unique à priorités (§3.6, §3.17)

Dossier choisi :

- [x] B1. Clé `data-folder`, ouverture du dossier choisi sans toucher à
      ses droits (§2.9, §3.6). Absent, il est inaccessible, jamais un
      premier lancement. Tant que B3 n'existe pas, le message ne propose
      pas « Choose a Folder… ». L'erreur de droits à la relecture passe
      aujourd'hui par la bannière d'échec d'écriture : à corriger avec le
      dossier inaccessible
- [x] B2. Jonction dans `core` : examen, copie, mise de côté, rechargement
      (§2.9, §3.17). Rejoindre relit d'abord, comme un geste ; le dossier
      courant est refusé (`os.path.samefile`). `App.examine` rend ce que
      la jonction fera, nom de la mise de côté compris ; `App.join` prend
      cet examen et refuse avec `FolderChangedError` si le dossier a
      changé depuis
- [x] B3. Entrée Data Folder…, les deux dialogues, parcours sans donnée
      locale (§3.1, §3.17), « Choose a Folder… » dans le message. Pour un
      dossier sans `data.json` et sans donnée locale, la confirmation de
      journée vide de §3.6 vient avant `join`, qui écrit cette journée tout
      de suite. Si `join` lève `FolderChangedError`, le dialogue se rouvre
      sur le nouveau constat (`preview`) ou sur le refus (`refusal`). Premier
      commit de B3, spec avant le code : une phrase dans §3.17 sur ce
      dialogue rouvert. `JoinOutcome.archives_left_in` : dire où les
      archives sont restées quand il diffère de l'examen, ou retirer le
      champ s'il ne sert pas. Fait le 13 novembre 2026 : champ retiré,
      `core` journalise un `WARNING`, deux motifs de refus ajoutés à
      §3.8, Archives et Statistiques fermées à la jonction. En cours
      d'exécution, « Choose a Folder… » laisse la fenêtre comme Quitter
      et rouvre le dossier choisi comme au démarrage
- [x] À trancher avec VertOurs, relevé pendant B3 : sans donnée locale, un
      dossier sans `data.json` mène à la confirmation de journée vide de
      §3.6, qui ne dit pas d'attendre la première synchronisation. C'est
      le parcours principal du README (deuxième machine neuve) : rejoindre
      trop tôt écrit une journée vide qui part vers l'autre appareil.
      Ajouter la ligne `If this folder is synced, wait until its first
      sync has finished…` à ce dialogue demande une décision de spec.
      Tranché le 13 novembre 2026 : ligne ajoutée (§3.17), avant C1

Clôture :

- [x] C1. README (Syncthing, `.stignore`), `ARCHITECTURE.md`, CHANGELOG.
      Le 13 novembre 2026
- [x] `2.2.0` coupée après C1, aucune version avant : A4 et A5a touchent à
      l'écriture des vraies données. Le 13 novembre 2026
- [x] Copies de conflit de pCloud reconnues, README et spec à jour
      (ADR 0009, addendum du 17 novembre 2026)
- La semaine d'usage réel avec pCloud, choisie le 17 novembre 2026 puis
  remplacée le même jour par une séance ciblée entre les deux PC, est
  abandonnée le 1er décembre 2026 : VertOurs passe à Filen, qui ne crée
  aucune copie de conflit, et la synchro de l'ADR 0009 y perd des
  changements. Le chantier 10 se poursuit par la fusion ci-dessous. Défaut
  relevé en préparant la séance : quitter un dossier synchronisé pour un
  dossier qui contient des données renomme `data.json` sur tous les
  appareils (issue #235, étape E7)

### Fusion façon KeePass

Décision de VertOurs du 1er décembre 2026, cadrage validé le 3 décembre
2026 (`docs/internal/CADRAGE-FUSION.md`, ADR 0010). Travail en sessions
autonomes (`docs/internal/MODE-AUTONOME.md`) sur une seule branche,
`feat/merge-like-keepass`, une PR en brouillon, fusionnée en une fois
après le test sur deux PC. Sortie prévue en `2.4.0`.

- [x] E1. ADR 0010, `SPECIFICATION.md` (§2.5, §2.9, §3.1, §3.17), cette
      roadmap. Aucun code
- [x] E2. Format v5 et migration 4 → 5, `modified` posé par chaque
      geste, traces des retraits. Aucune fusion encore
- [x] E3. Passage du jour déterministe
- [x] E4. Fusion pure dans un module `core` dédié
- [x] E5. Branchement dans `App` : relecture qui fusionne, archives
      fusionnées, copie privée, journal technique
- [x] E6. Relecture automatique dans `ui/`, toutes les 5 secondes
- [ ] E7. Issue #235, sur sa propre branche `fix/keep-left-folder-data`,
      depuis `origin/main`, PR séparée
- [ ] Test sur deux PC avec Filen, par VertOurs, avant la fusion dans
      `main`

**Critère de fin** : deux machines de bureau sur le même dossier, gestes
alternés et quasi simultanés pendant une semaine d'usage réel. Rien de
perdu, aucune écriture sans relecture préalable, chaque conflit signalé.
Depuis la fusion (ADR 0010), l'essai se fait avec Filen, qui ne crée pas
de copie de conflit : « chaque conflit signalé » ne vaut que pour
Syncthing et pCloud.

**Idées relevées pendant la fusion**, rien de codé (règle 9 de
`CLAUDE.md`) :

- Archives écrites sur les deux appareils avant d'être synchronisées :
  l'outil de synchronisation n'en garde qu'une (limite de l'ADR 0010), et
  ce que seul l'autre appareil avait rayé ce jour-là disparaît de
  l'historique. La fenêtre va du passage du jour de chaque appareil à la
  livraison des archives, pas seulement « au même moment ». Piste : garder
  dans la copie privée les journées archivées récemment et les fusionner
  à nouveau avec l'archive du disque à la relecture. Prévu en `2.4.1`,
  issue #242.
- Appareil resté fermé plus de trois jours avec une liste Demain non
  vide, l'autre utilisé chaque jour : ses tâches préparées peuvent
  réapparaître dans la journée (marge de deux jours des traces de Demain,
  ADR 0010). Doublon sans perte. Piste : appliquer les traces de Demain de
  la version la plus récente avant de passer le jour sur la plus ancienne.
- Retirer la vérification du passage du jour chaque minute : la relecture
  de 5 secondes passe aussi le jour, sauf quand la lecture échoue ou
  pendant un glisser-déposer. À faire avec ses tests d'interface.
- Limiter le débit des lignes du journal technique de `core/` pendant une
  relecture en échec : une toutes les 5 secondes aujourd'hui.
- Compter les 30 secondes de la relecture automatique à une horloge
  monotone : un recul de l'horloge les allonge d'autant. Aucune donnée en
  jeu.
- La relecture automatique n'attend pas les dialogues (Data Folder…,
  jonction, formulaire de récurrente), et la vue des récurrentes ne garde
  pas son défilement à la reconstruction.
- Le message de §3.6 (situation 1) nomme `data.json` même quand c'est une
  archive qui vient d'une version plus récente.

---

## Chantier 11 : compagnon Android, Jour et Réserve

Cadrage du 4 décembre 2026 : `docs/internal/CADRAGE-ANDROID.md`. Il fait
foi sur les points ci-dessous qu'il tranche (outil, synchro côté
téléphone, première tranche gardée au lieu d'un prototype jetable).

- [ ] ADR 0011 : réouverture de « Application Android dédiée » et
      « Version mobile » sous une forme limitée. Argument : le même
      `rature.core` (Python pur, sans `gi`) plus une interface légère, pas
      une deuxième base
- [ ] À revoir dans l'ADR 0011 : ce chantier supposait Syncthing sur
      Android (cadrage du chantier 10, point 1). Le chantier 10 s'est fait avec pCloud, puis Filen (ADR 0010) ; l'outil côté téléphone est à
      choisir, et son comportement à vérifier, pas de mémoire. Aucune
      source ne montre que l'application Android de pCloud synchronise un
      dossier local dans les deux sens (ses notes de version ne citent que
      l'envoi automatique). Trois pistes, relevées le 17 novembre 2026 :
      - **Piste 1, recommandée** : un outil tiers, type FolderSync (sa
        fiche liste pCloud parmi les services gérés), synchronise un vrai
        dossier local avec pCloud. Le compagnon lit et écrit ce dossier
        comme le bureau, l'ADR 0009 s'applique inchangé
      - **Piste 2, déconseillée** : passer par le fournisseur de documents
        de pCloud (Storage Access Framework). Pas de vrai chemin, donc pas
        de `os.replace` : l'écriture atomique de l'ADR 0003 tombe
      - **Piste 3, déconseillée** : parler à l'API de pCloud. Réseau et
        compte dans l'application, contraire à `SPECIFICATION.md` §2.9
        (Rature ne synchronise rien elle-même), et dépendance nouvelle

      À vérifier sur le téléphone, en ouverture de l'ADR 0011 : la
      synchronisation dans les deux sens de FolderSync avec pCloud, le nom
      de ses copies de conflit, et l'accès du compagnon au dossier
      (stockage limité d'Android). Si la piste 1 échoue, rouvrir le choix
      de l'outil plutôt que tordre le design. Rien à coder pour Android
      avant
- [ ] Prototype jetable avant tout : un écran qui lit une copie de
      `data.json`, ajoute et raye, en APK installé sur le téléphone de
      VertOurs. Il valide `core` sur Android, les formats de date (`%-d`
      est une extension GNU), l'outil (Flet ou BeeWare) et la taille de
      l'APK
- [ ] Périmètre : vues Jour et Réserve. Hors périmètre : Demain, édition
      des récurrentes, archives, statistiques, glisser-déposer
- [ ] Même dépôt que le bureau, `core` partagé sans duplication
- [ ] APK joint aux releases

**Critère de fin** : une semaine d'usage réel, téléphone et bureau sur les
mêmes données, sans perte.

---

## Améliorations issues de l'usage (16 décembre 2026)

Hors des chantiers numérotés : cinq améliorations issues de l'usage
quotidien sur plusieurs PC, cadrées par VertOurs le 16 décembre 2026 et
faites en session autonome (`docs/internal/MODE-AUTONOME.md`). Deux
branches, deux PR brouillon, parce que le format de données ne bouge que
pour quatre d'entre elles.

Sans changement de format, branche `feat/detailed-session-log` :

- [x] U5. Journal détaillé par session : fenêtre Preferences, interrupteur
      `Detailed Log`, variable `RATURE_DETAILED_LOG`, un fichier par
      session sans aucun texte de tâche. Sa spécification, une section
      3.18 nouvelle, est arrivée avec elle (#265, `2.5.0`)

Format de données version 6 (ADR 0012), branche
`feat/schedule-and-pause` :

- [x] U1. Programmer un item de la réserve : à sa date, il entre de
      lui-même dans la journée (`SPECIFICATION.md` §2.5, §3.3)
- [x] U2. Récurrente mensuelle, « tous les mois, le N » (§2.5, §3.4)
- [x] U3. Sauter une récurrente pour le lendemain, depuis Demain (§2.5,
      §3.16)
- [x] U4. Mettre une récurrente en pause, sans date de fin (§2.5, §3.4)

**Ordre de sortie.** U5 est sortie seule, en `2.5.0`. U1 à U4 ne sortent
qu'avec un APK du compagnon Android reconstruit avec le nouveau `core`
(fusion de `main` dans `feat/android-companion`), installé le même jour
que la mise à jour de tous les PC : une version antérieure, compagnon
compris, refuse d'écrire un fichier en version 6.

**Pour plus tard**, relevé au même cadrage, à ne pas traiter dans ces
deux branches. Trois entrées pour le compagnon Android (chantier 11,
branche `feat/android-companion`) :

- l'aspect du compagnon Android
- ses boutons flèches
- sa vue Demain (hors périmètre du chantier 11 à ce jour : la rouvrir
  demande une décision)

Idées relevées pendant la session, rien de codé :

- dater tout geste « jamais avant la version qu'il modifie » : un
  renommage fait sur un appareil dont l'horloge retarde perd aujourd'hui
  contre la version plus ancienne qu'il modifie. Changerait l'ADR 0010
- une entrée `Pause` / `Resume` dans le menu de ligne des récurrentes, en
  plus de l'interrupteur du formulaire
- remplacer la classe de style `dim-label`, dépréciée depuis libadwaita
  1.7, par `dimmed`
- valider `schedule_reserve` contre la journée en mémoire plutôt que
  contre l'horloge, comme le saut
- un commentaire pour les traducteurs sur le fragment `paused`
- masquer `Skip Tomorrow` quand la journée en mémoire a déjà atteint le
  jour annoncé

---

## Outil d'appoint : script d'installation de Filen

Hors des chantiers numérotés : un outil facultatif, rangé dans
`contrib/filen/`, qui installe Filen et le lance à l'ouverture de session,
pour la synchronisation de l'ADR 0010. Cadrage validé le 4 décembre 2026
(`docs/internal/CADRAGE-FILEN.md`). Session autonome après la sortie de
`2.4.0`, sur sa propre branche.

- [x] G1. `setup-filen.sh` et le module `filen.nix`
- [x] G2. Tests `pytest` en bac à sable, `shellcheck` et `shfmt`
- [x] G3. Documentation et CHANGELOG
- [x] Test manuel sur un PC sous Fedora et un PC sous NixOS, par
      VertOurs (4 décembre 2026)

**Critère de fin** : sur les deux PC, Filen se lance seul et caché à
l'ouverture de session, posé par le script et par le module.

---

## Après publication

- Suivre les fins de vie de runtime, une migration par an environ
- Publier les correctifs avec un tag et une entrée de CHANGELOG
- Traiter les issues, ou les fermer honnêtement si hors périmètre
- Relevés sur les premières captures automatiques (26 décembre 2026) :
  - [x] Formulaire d'une récurrente dans une fenêtre de 360 de large : il
    dépasse à droite, le bouton « Enregistrer » et les derniers jours sont
    hors de vue (`2.6.1`)
  - [x] Statistiques : les titres de colonnes ne sont pas alignés sur les
    chiffres (`2.6.1`)
  - [ ] La fenêtre Statistiques ne descend pas à 360 de large (environ 480
    en français)
  - [ ] Sous Flatpak, les messages de §3.6 et les dialogues pour rejoindre
    un dossier donnent encore le chemin du portail, pas le chemin réel
  - [ ] Idée : tirer les captures du README des captures automatiques

---

## Repoussé volontairement

Noté ici pour ne pas y penser pendant les chantiers.

- **Dictée vocale.** Écartée. Demanderait un moteur local, whisper.cpp ou
  vosk, et alourdirait fortement le paquet. Non utilisée en pratique par
  l'auteur. À réévaluer seulement si le manque se fait sentir à l'usage.
- **Synchronisation avec Todoist ou un autre service tiers.** Abandonnée
  le 30 octobre 2026 : dépendance externe, et le besoin est couvert par le
  compagnon Android du chantier 11.
- **Fusion des copies de conflit** de Syncthing et pCloud. Candidate,
  relevée au cadrage de la fusion le 1er décembre 2026 (ADR 0010) : la
  fusion de `data.json` pourrait aussi absorber ces copies. Aujourd'hui
  le bandeau reste, Rature ne les lit pas.
- **Fusion en rejoignant un dossier.** Hors périmètre de la fusion
  (ADR 0010) : rejoindre un dossier qui a déjà des données reste « prendre
  ses données ».
- **Étiquettes temporelles ou catégories** (« cet après-midi », « à faire
  après »). Abandonnée le 8 septembre 2026 : ce sont des catégories, que
  la méthode exclut par construction (`CLAUDE.md` §1) et que
  `SPECIFICATION.md` §2.3 interdit (« pas de tri automatique, pas de
  priorisation implicite »). À revoir seulement si le besoin ressurgit.
- **Agenda à la semaine ou au mois.** Candidate, hors v3 (30 octobre
  2026). Écartée au cadrage de 7.3 le 12 octobre 2026
  (`docs/adr/0008-prepare-tomorrow.md`) : des tâches datées sont la planification que `CLAUDE.md` §1 exclut, et
  montrent des retards par construction. La vue Demain couvre le besoin
  exprimé ; à revoir seulement si elle ne suffit pas.
- **Paramètre de report automatique des tâches non rayées vers Demain.**
  Abandonné le 29 octobre 2026, par décision de VertOurs, sans attendre la
  réévaluation prévue le 12 octobre (`docs/adr/0008-prepare-tomorrow.md`,
  addendum). Le report reste un geste explicite ; une tâche non rayée suit
  toujours le passage du jour de `SPECIFICATION.md` §2.5.
- **Statistiques de suivi sur les récurrentes.** Abandonnée le
  8 septembre 2026, le temps de voir si le besoin persiste ; sinon
  candidate, hors v3 (30 octobre 2026). Si le besoin ressurgit,
  attention : un suivi de régularité frôle la série de jours consécutifs que `SPECIFICATION.md`
  §2.3 interdit explicitement.
- **Version mobile complète de l'application.** Écartée le 24 août 2026,
  confirmé le 30 octobre 2026 : le chantier 11 n'ouvre qu'un compagnon
  limité aux vues Jour et Réserve, sur le même `core`. Le coût d'une
  version complète est dans la maintenance de deux interfaces à vie, pour
  une personne seule.
- **Soumission effective des paquets AUR, COPR et Mageia.** Repoussée en
  v3/v4 le 15 septembre 2026 : chaque plateforme demande un compte
  personnel de VertOurs (AUR : compte et clé SSH ; COPR : compte Fedora ;
  Mageia : processus propre au dépôt communautaire), que l'agent n'a pas et
  ne doit pas créer à sa place. Le chantier 6 prépare et vérifie les
  fichiers : `PKGBUILD` et les `.spec` COPR/Mageia suivent la version du
  projet (`1.1.0` à la clôture du chantier), constructions validées en
  conteneur (Arch, Fedora, Mageia) le 15 septembre 2026
  (`build-aux/aur/PKGBUILD`, `.SRCINFO`, `build-aux/copr/rature.spec`,
  `build-aux/mageia/rature.spec`).

Note : l'entrée « Traduction espéranto », auparavant repoussée, entre au
chantier 8 et sort donc de cette section. L'entrée « capture depuis le
téléphone », entrée au chantier 7 le 24 août 2026 sous la forme d'une boîte
de dépôt texte, y revient le 28 septembre 2026 après le retrait de
celle-ci.

Sorties le 30 octobre 2026, à la planification de la v3 :
« Synchronisation de la journée en cours entre machines » entre au
chantier 10 ; « Application Android dédiée », « Version mobile » et
« Capture depuis le téléphone » entrent au chantier 11 sous la forme du
compagnon (une version mobile complète reste écartée, ci-dessus) ;
« Tests d'interface réels sous `gtk4-broadwayd` en CI » entrent au
chantier 9.

Sortie le 1er décembre 2026 : « Passage du jour déterministe » entre au
chantier 10, avec la fusion (ADR 0010).

Sortie le 16 décembre 2026 : « Mettre une récurrente en pause sans la
supprimer », relevée le 12 octobre 2026, devient U4 des améliorations
issues de l'usage (ADR 0012). « Agenda à la semaine ou au mois » reste
écartée. U1 rouvre en revanche, sur décision de VertOurs du 16 décembre
2026, les « tâches datées dans la réserve » que l'ADR 0008 écartait : un
item de réserve peut porter la date de son entrée dans la journée, sans
vue par date et sans rien qui le signale en retard.
