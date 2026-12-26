# Cadrage : revue de l'organisation du dépôt et de sa documentation

**Statut : validée par VertOurs le 6 décembre 2026.** Cette fiche fait foi
pour les étapes R1 à R5. Elle ne se modifie pas pendant une session
autonome (`docs/internal/MODE-AUTONOME.md`).

## Pourquoi

Une revue du dépôt a été faite le 6 décembre 2026, sur `main` en `2.4.1`
et sur la branche `feat/android-companion`, par deux relecteurs
indépendants. Constat d'ensemble : le code, les tests et la CI sont
sains. Les défauts sont des frontières mal tracées (tests du produit
mêlés aux tests de l'outillage, synchro qui occupe le README) et des
documents publics en retard sur le code ou plus affirmatifs que les
faits. VertOurs a validé le plan le même jour (« ok pour tout »).

Cette fiche découpe ce qu'une session autonome peut faire seule. Le
reste, qui touche des fichiers protégés, des réglages GitHub ou la
branche Android, est listé à la fin avec son responsable.

---

## Décisions

### RV1. Un seul dépôt
- Pas de sous-modules ni de dépôt séparé pour Android. `src/rature/core`
  sert au bureau et au compagnon, et un changement de format les touche
  ensemble. Les archives de tag de GitHub, d'où partent AUR, COPR et
  Mageia, n'incluent pas les sous-modules.
- La disposition actuelle reste : application de bureau à la racine,
  compagnon dans `android/`. Pas de déplacement vers `core/`, `desktop/`,
  `android/`.

### RV2. Pas de côté vitrine
- Les documents ne présentent pas le dépôt comme fait pour plaire à un
  recruteur. On écrit ce qui est, sans s'adresser à un public.
- La phrase de `CLAUDE.md` (« doit pouvoir être montré à un recruteur
  technique exigeant et lui plaire ») est changée par VertOurs, hors
  session autonome (fichier protégé). Proposition : « Le dépôt est
  public : il se juge sur sa forme autant que sur ce qu'il fait. »
- Dans les fichiers non protégés, le mot « vitrine » au sens de « pour
  plaire » est reformulé (par exemple `ROADMAP.md`, section « Vitrine »,
  qui devient « Présentation du dépôt »). Les fiches `CADRAGE-*.md`
  protégées ne sont pas touchées.

### RV3. Rien n'est affirmé qui ne soit établi
- Le README ne dit plus « Rature is tested with Syncthing and pCloud » :
  la semaine d'usage réel et la séance pCloud ont été abandonnées
  (`STATE.md`). Il dit ce qui est vrai : les copies de conflit de
  Syncthing et de pCloud sont reconnues, la fusion est couverte par des
  tests à deux appareils.
- Filen : l'ADR 0010 dit « The README names Filen only after a real test
  on two computers ». Le test n'a pas eu lieu. La section Filen part dans
  `docs/SYNCING.md` (RV4) avec une phrase qui le dit, et l'ADR 0010 gagne
  une ligne datée qui l'explique. Le renvoi à `contrib/filen/` reste.
- Android n'apparaît pas dans le README tant que la branche n'est pas
  fusionnée : il sera ajouté par les PR de cette fusion.

### RV4. Le README présente, `docs/SYNCING.md` explique la synchro
- Ordre : titre et accroche, une capture (la vue Jour), « What it is »,
  « Features », « Installing », « Using Rature on several computers » en
  trois lignes et un lien, « Engineering », « Why another todo app »,
  « Building from source », puis Contributing, Sponsoring, License.
- Les six captures : la vue Jour en tête, les cinq autres dans un bloc
  `<details>` replié.
- Toute la section de synchro actuelle (pas à pas, `.stignore`, exclusion
  pCloud, Filen) va dans `docs/SYNCING.md`, en anglais, sans perte.
- « Building from source » : la commande `pip install --group dev` passe
  par un venv, comme `CONTRIBUTING.md`, ou renvoie à ce fichier.
- « nothing to prioritize » contredit la fonction Priority : dire
  « nothing to rank » ou équivalent. Même correction dans
  `CONTRIBUTING.md`.

### RV5. Le vocabulaire interne reste interne
- « chantier » ne paraît plus dans les documents publics (README,
  CHANGELOG, ADR, ARCHITECTURE, CONTRIBUTING) : « milestone N »,
  expliqué une fois là où il apparaît d'abord, ou une description
  directe. Les documents de `docs/internal/` gardent « chantier ».
- Les renvois des ADR vers une section française de la roadmap
  (« Repoussé volontairement ») deviennent « the roadmap (internal, in
  French) ». « Session B » (ADR 0006) devient une description.
- Les entrées passées du CHANGELOG sont reformulées sur ce seul point,
  sans changer ce qu'elles disent.

### RV6. Forme des documents publics
- Plus de tiret cadratin dans les documents publics : deux-points ou
  parenthèses (README, liste des fonctions ; CHANGELOG, une ligne).
- Chaque bloc de code porte un langage : `sh` pour les commandes, `text`
  pour les arbres et les exemples de messages.
- Aucun lien mort (règle 11 de `CLAUDE.md`), vérifié à chaque étape.

### RV7. Les tests rangés par rôle
- `tests/core/` (tests de `rature.core`), `tests/static/` (tests qui lisent
  le dépôt du produit sans GTK : câblage des `.ui`, traductions, i18n,
  journalisation, tests statiques d'interface comme
  `test_focus_kept_on_add.py`), `tests/repo/` (outillage : versions,
  paquets, lint, somme AUR, garde-fou de `.claude/`, `contrib/filen`),
  `tests/ui/` inchangé. `tests/data/` et `tests/conftest.py` restent à la
  racine de `tests/`.
- `meson test` ne lance plus que `tests/core` et `tests/static` : ce sont
  les tests qui tournent dans le `%check` des paquets. `pytest --cov` en
  CI lance toujours tout.
- Aucun test n'est affaibli, aucun seuil ne change. Les noms de fichiers
  restent uniques dans tout `tests/`.
- Vérifié le 6 décembre 2026 : la règle `"tests/*"` de ruff dans
  `pyproject.toml` couvre aussi les sous-dossiers ; rien à changer dans
  ce fichier protégé.

### RV8. `STATE.md` attend la fin
- Les PR de cette fiche sont parallèles et se disputeraient `STATE.md`.
  Elles n'y touchent pas : la revue du matin l'écrit une fois les PR
  fusionnées. Même règle pour `CHANGELOG.md`, sauf en R3, seule étape
  qui le modifie (vocabulaire, tiret).
- L'allègement de `STATE.md` (469 lignes pour un document « de l'état
  courant ») attend la fusion d'Android, qui le modifie aussi.

### RV9. Version
- Rien de ce qui suit ne change l'application : aucun incrément, aucune
  release.

---

## Faits établis le 6 décembre 2026

Revérifier chaque ligne avant de la corriger : `main` a pu bouger.

- `README.md:110` : « Rature is tested with Syncthing and pCloud ».
- `README.md:106-165` : la synchro occupe 60 lignes sur 244, avant
  « Engineering ».
- `README.md:64-81` : tirets cadratins dans la liste des fonctions.
- `README.md:206-217` : `pip install --group dev` hors venv, refusé par
  pip sur Debian et Fedora (PEP 668).
- `docs/adr/0010-merge-across-devices.md:498` : la phrase sur Filen
  citée en RV3.
- « chantier » : 24 lignes dans `CHANGELOG.md`, et dans les ADR 0009
  (lignes 10, 11, 35, 246, 253) et 0010 (489, 497).
- `docs/adr/0003-single-json-file.md` : demande de rouvrir le choix si la
  synchro devenait nécessaire ; elle existe (ADR 0009, 0010), sans note.
- `docs/adr/` n'a pas d'index. Statuts : « accepted » pour 0001 à 0006
  et 0008, « abandoned on… » pour 0007, « accepted. Supersedes… » ou
  « accepted. The "no merge engine"… » pour 0009 et 0010.
- `docs/ARCHITECTURE.md:18-77` : l'arbre ne montre pas `core/dates.py`,
  `core/validation.py`, `ui/data_folder.py`, `ui/tomorrow_view.py`,
  `ui/prepared_row.py`, `ui/tomorrow_recurring_row.py` ; `po/` y est
  décrit comme `fr.po` seul ; `pyproject.toml` comme « ruff and pytest »,
  sans mypy ni coverage.
- `CONTRIBUTING.md` : la liste des jobs de CI oublie `meson` et `ui` ;
  « every `ninja install` » alors que les commandes disent
  `meson install` ; la liste des scopes ignore ceux de l'historique
  (`deps`, `adr`, `state`, `spec`, `aur`, `release`) ; « Commits are
  GPG-signed » ne dit pas qu'avec le squash, c'est GitHub qui signe le
  commit de `main`.
- `meson.build:33-41` lance `pytest -q` sur tout `tests/`, donc dans le
  `%check` des paquets aussi les tests du garde-fou, du lint, de la somme
  AUR et de `contrib/filen` (1313 lignes de tests).
- `tests/data/formats/generate.py:28` : `TAGS` s'arrête à `v2.1.1`, aucun
  échantillon du format 5.

---

## File d'étapes (session autonome)

Les règles de `docs/internal/MODE-AUTONOME.md` s'appliquent (conduite,
barrière de qualité de la section 4, relecture par un sous-agent, CI,
journal), avec ces différences :

- la fiche est celle-ci ;
- une branche et une PR brouillon par étape, chacune depuis
  `origin/main`, indépendantes les unes des autres (tableau ci-dessous) ;
- le journal est `docs/internal/JOURNAL-REVUE.md`, seul sur la branche
  `chore/review-journal`, jamais fusionnée ; chaque PR renvoie à lui ;
- `STATE.md` n'est pas touché (RV8) ;
- un conflit entre deux de ces PR se résout à la fusion, par VertOurs ou
  par la revue du matin, jamais par une réécriture d'historique.

| Étape | Branche et titre de PR | Contenu | Critère de fin |
|---|---|---|---|
| R1 | `docs/readme-structure`, `docs: give syncing its own page` | README réordonné (RV4), `docs/SYNCING.md`, affirmations corrigées (RV3, sauf l'ADR 0010), tirets et blocs de code du README (RV6), « nothing to rank » | Rien de la synchro perdu (comparaison ligne à ligne), aucun lien mort, aucune affirmation non établie |
| R2 | `docs/adr-index`, `docs(adr): add an index of the decisions` | `docs/adr/README.md` (numéro, titre, statut, date, une ligne de résumé), statuts uniformisés, note de l'ADR 0003 vers 0009 et 0010, ligne datée de l'ADR 0010 sur Filen (RV3), vocabulaire des ADR (RV5) | Chaque ADR dans l'index ; aucune décision changée ; aucun renvoi vers un ADR absent de `main` |
| R3 | `docs/public-wording`, `docs: bring the public docs in line with the code` | CHANGELOG (vocabulaire, tiret), `docs/ARCHITECTURE.md` (arbre, `po/`, `pyproject.toml`, une mention « internal, in French » pour `SPECIFICATION.md`), `CONTRIBUTING.md` (points établis ci-dessus, une ligne qui dit que `CLAUDE.md` s'adresse à l'agent), `ROADMAP.md` (RV2) | L'arbre de l'architecture correspond à `git ls-files src` ; aucun lien mort |
| R4 | `test/split-by-purpose`, `test: group the tests by what they check` | `git mv` vers `tests/core`, `tests/static`, `tests/repo` (RV7), chemins relatifs ajustés, `meson.build` réduit à `tests/core` et `tests/static`, échantillon `v2.4.0` ajouté par `generate.py` | Même nombre de tests qu'avant, tous verts, couverture 100 % ; `meson test` ne collecte plus `tests/repo` ; CI verte |
| R5 | `build/bump-version`, `build: bump the version in every file at once` (facultative, seulement si R1 à R4 sont FAITES ou BLOQUÉES) | `build-aux/bump-version.py <version>` qui écrit le numéro partout où `tests/repo/test_versions.py` le lit (sans `.github/` ni `build-aux/flatpak/`), avec ses tests ; `CONTRIBUTING.md`, « Releases », dit de l'utiliser | Le script suivi du test d'accord des versions passe ; aucun fichier protégé écrit |

**Non vérifiable dans une session cloud**, en checklist dans chaque PR
concernée : le rendu du README sur GitHub (bloc `<details>`, capture), le
`%check` d'un vrai paquet après R4.

---

## Hors de la session autonome

| Quoi | Pourquoi pas la nuit | Qui |
|---|---|---|
| Phrase « vitrine » de `CLAUDE.md` (RV2) | Fichier protégé | VertOurs, ou une session de jour s'il assouplit le garde-fou |
| Tests du compagnon dans `ci.yml`, sans filtre de chemins, ajoutés au job `test` exigé | `.github/` protégé ; dépend aussi de la fusion d'Android | Session de jour, accord explicite |
| Dependabot sur `android/`, action composite pour Python, cache pip, numéro du SDK en variable, notes de release tirées du CHANGELOG, modèles d'issue et de PR | `.github/` protégé | Session de jour, accord explicite |
| `android`, `.mypy_cache`, `.ruff_cache` dans le `skip` du manifeste Flatpak ; `.flatpakrepo` rangé dans `build-aux/flatpak/` ; `.gitattributes` (`android/ export-ignore`) | `build-aux/flatpak/` et `.github/` protégés | Session de jour, accord explicite |
| Topics et lien d'accueil du dépôt, Wiki et Projects désactivés, PR Dependabot #237, étiquettes de #248 et #249 | Réglages GitHub | VertOurs |
| Fiches `CADRAGE-*.md` terminées rangées dans `docs/internal/archive/`, `MODE-AUTONOME.md` rendu générique | Fichiers protégés, listés par le garde-fou et son test | Session de jour, accord explicite |
| Fusion de la branche Android en trois ou quatre PR (cœur, traductions, compagnon, CI), journal retiré, Android dans le README, note de l'ADR 0007 vers l'ADR 0011 | Après la semaine de test | Session de jour |
| `core/folder.py` extrait de `core/app.py` (1197 lignes) | Code subtil, après la fusion d'Android | Session de jour, effort extra |
| Allègement de `STATE.md` (RV8) | Après la fusion d'Android | Session de jour |

---

## Prompts de VertOurs

**Lancer la nuit** : session cloud sur le seul dépôt Rature, mode auto,
effort élevé. Premier message :

```
/goal Suis docs/internal/MODE-AUTONOME.md avec docs/internal/CADRAGE-REVUE.md pour fiche : ses différences l'emportent (une branche et une PR brouillon par étape, journal docs/internal/JOURNAL-REVUE.md sur la branche chore/review-journal, STATE.md non touché). Traite la file R1 à R5 dans l'ordre jusqu'à ce que chaque étape soit FAITE (barrière de qualité passée et visible dans la conversation : contrôles verts, relecture du sous-agent traitée, CI verte ou échec analysé, journal poussé) ou BLOQUÉE avec sa raison dans le journal. Ensuite, écris la section « Fin de session » du journal. Ne pose jamais de question. Arrête-toi dès qu'il est plus de 7 h du matin, heure de Paris (vérifie avec `TZ=Europe/Paris date` à la fin de chaque étape et affiche l'heure).
```

**Revue du matin** : nouvelle session cloud, mode auto.

```
Revue du travail autonome sur Rature. Lis CLAUDE.md, docs/internal/CADRAGE-REVUE.md, docs/internal/MODE-AUTONOME.md, puis docs/internal/JOURNAL-REVUE.md sur la branche chore/review-journal et les PR brouillon des étapes R1 à R5. Relis chaque PR contre la fiche. Classe chaque remarque : bloquant (écart à la fiche, affirmation fausse, test affaibli), à corriger, détail. Corrige toi-même les « à corriger » et les détails simples sur la branche concernée, un commit par correction, contrôles verts. Pour chaque bloquant et chaque « DÉCISION À VALIDER » du journal, explique-le-moi en deux lignes avec ta recommandation, sans rien changer avant ma réponse. Propose ensuite l'ordre de fusion des PR et le texte de STATE.md à ajouter après.
```

**Critère de fin** : les PR R1 à R4 fusionnées, la CI verte sur `main`,
`STATE.md` à jour, et le README lu par VertOurs sur GitHub.
