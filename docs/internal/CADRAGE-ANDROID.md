# Cadrage : compagnon Android, Jour et Réserve (chantier 11)

**Statut : validée par VertOurs le 4 décembre 2026, sans changement.**
Chaque décision porte la recommandation retenue. Cette fiche fait foi
pour l'ADR 0011, la spécification et le code. Elle ne se modifie pas
pendant une session autonome (`docs/internal/MODE-AUTONOME.md`).

## Pourquoi

Le chantier 10 a rendu la synchronisation sûre entre appareils : chaque
appareil fusionne au lieu de remplacer (ADR 0010). Le téléphone devient
donc un appareil comme un autre. Le chantier 11 (`ROADMAP.md`) lui donne un
compagnon limité aux vues Jour et Réserve, bâti sur le même `rature.core`,
sans deuxième base de code.

## Le principe

Le téléphone lit et écrit le même `data.json` que les PC, dans un vrai
dossier local qu'un outil tiers garde synchronisé avec Filen. Le compagnon
ne synchronise rien lui-même (`SPECIFICATION.md` §2.9) : il fait comme le
bureau, avec le même `core`, donc la même fusion.

**Trois règles tranchent tout cas que la fiche ne prévoit pas**, dans cet
ordre :

1. **Le bureau ne change pas** : aucune régression, aucun comportement
   visible modifié sur le bureau.
2. **Jamais de perte silencieuse**, comme au chantier 10.
3. **Le plus simple** qui respecte 1 et 2.

---

## Décisions

### D1. Outil : Flet
- **Recommandé** : Flet (Python sur Flutter), version exacte à fixer au
  premier commit. `flet build apk` tourne dans GitHub Actions, installe
  lui-même le JDK et le SDK Android, et embarque CPython (3.14 par défaut,
  3.12 à 3.14 au choix) : le `core` (Python 3.13 et plus) tourne tel quel.
- **Écarté** : BeeWare (Toga), crédible mais moins vérifié ici ; Kotlin,
  qui imposerait de réécrire `core` et sa fusion (deux bases).

### D2. Synchronisation côté téléphone : un vrai dossier local
- **Recommandé** : un outil tiers synchronise un dossier local du téléphone
  avec Filen, dans les deux sens. Le compagnon lit et écrit ce dossier
  comme le bureau.
- Candidat : FolderSync, dont la liste des services cite Filen et qui
  propose une synchronisation dans les deux sens. Le choix et le réglage
  de l'outil sont à faire sur le téléphone par VertOurs, pas dans le code.
- **Écartés** : l'application Filen (pas de synchronisation de dossier
  sur mobile, seulement l'envoi des photos et les fichiers hors ligne) ;
  Round Sync (rclone 1.68 au plus d'après ses notes, Filen demande 1.73) ;
  parler à l'API de Filen (réseau et compte dans l'application, contraire
  à §2.9).

### D3. Accès au dossier : « Accès à tous les fichiers »
- **Recommandé** : la permission Android `MANAGE_EXTERNAL_STORAGE`,
  demandée au premier lancement, pour un vrai chemin de fichier.
  L'écriture atomique (`os.replace`) et la copie privée de l'ADR 0010
  marchent alors comme sur le bureau.
- **Conséquence acceptée** : le Play Store restreint cette permission.
  Distribution par APK seulement (D9), comme le bureau hors Flathub.
- **Écarté** : le Storage Access Framework, sans vrai chemin, donc sans
  écriture atomique.

### D4. Périmètre
- Vues Jour et Réserve. Gestes : ajouter, rayer, dérayer, supprimer avec
  annulation ; tirer de la réserve, renvoyer en réserve ; priorité.
- **Hors périmètre** (ROADMAP) : Demain, édition des récurrentes,
  archives, statistiques, glisser-déposer, réglages autres que le dossier.
- Le passage du jour se fait sur le téléphone comme sur le bureau (même
  `core`, ADR 0010) : c'est une obligation, pas une option.

### D5. Pas de prototype jetable : une première tranche gardée
- **Recommandé** : remplacer le « prototype jetable » de la ROADMAP par
  une première tranche qui marche de bout en bout (Jour : lire, ajouter,
  rayer), au niveau de qualité du dépôt, gardée et étendue ensuite. Une
  session autonome écrit de toute façon au niveau vitrine : jeter serait
  du travail perdu.
- Ce qu'elle doit valider reste le même : `core` sur Android, formats de
  date, permission, taille de l'APK.

### D6. Emplacement et partage du `core`
- Dossier `android/` à la racine : l'application Flet, son
  `pyproject.toml` (ses dépendances Android, D7), ses tests.
- Le `core` n'est jamais copié dans le dépôt : la construction de l'APK
  l'embarque depuis `src/rature/core`. Comment (dépendance locale ou copie
  au moment de la construction) : au choix de l'étape A3, justifié.
- Identifiant Android : `io.github.vertours.rature`.
- Logique d'écran dans un module de présentation en Python pur, sans
  import de Flet, testé à 100 % des branches ; la vue Flet reste mince,
  comme `ui/` sur le bureau (ADR 0002).

### D7. Dépendances nouvelles
- `flet` et `flet-permission-handler` (Apache-2.0), en versions exactes,
  dans `android/pyproject.toml` seulement. Ni dans le Flatpak, ni dans le
  `pyproject.toml` racine. Validation demandée ici (règle 6 de
  `CLAUDE.md`).

### D8. Le `core` devient portable, sans rien changer au bureau
- `%-d` (extension GNU, dans `core/dates.py`) remplacé par un formatage
  portable : même texte sur le bureau, tests à l'appui.
- Les dossiers de données et d'état (copie privée) se passent en
  paramètres au lieu de dépendre seulement des variables XDG. Sur le
  téléphone, la copie privée va dans le stockage privé de l'application.
- Tout le reste du `core` tel quel. Un test vérifie que le `core`
  n'importe rien de propre au bureau.

### D9. Distribution et version
- CI : un nouveau workflow `.github/workflows/android.yml` construit un APK
  de test (clé de débogage) et le joint comme artefact. Seul fichier de
  `.github/` qu'une session autonome peut créer (garde-fou).
- Release : APK signé joint aux releases GitHub, plus tard. La clé de
  signature est un secret que VertOurs crée lui-même : rien de signé
  cette nuit.
- Version : la fin du chantier 11 donne `3.0.0` (ROADMAP). Rien de publié
  avant.

### D10. Langue
- Comme le bureau : interface en anglais, toute chaîne visible par `_()`,
  même domaine gettext, catalogue français à jour.

### D11. Relecture et fusion sur le téléphone
- Relecture toutes les 5 secondes quand l'application est au premier plan,
  et au retour au premier plan ; rien en arrière-plan. Même tolérance de
  30 secondes que le bureau pour un fichier en cours d'écriture par
  l'outil de synchro.

---

## Ce qui ne change pas

- Le bureau : code, comportement, Flatpak, tests.
- ADR 0010 : la fusion, les traces, la copie privée, le passage du jour.
- Aucun réseau, aucun compte, aucune synchronisation dans Rature.

## Faits vérifiés le 4 décembre 2026

À revérifier sur la source du jour, jamais de mémoire.

- Flet 1.1.4 (26 novembre 2026, Apache-2.0, Python 3.10 et plus).
  `flet build apk` installe le JDK 17 et le SDK Android s'ils manquent ;
  permissions dans `[tool.flet.android.permission]` ; option
  `--split-per-abi` ; journal adapté à GitHub Actions.
- CPython embarqué par défaut : 3.14 depuis Flet 0.86.0 ; 3.12, 3.13 et
  3.14 disponibles (`--python-version`, `SERIOUS_PYTHON_VERSION`).
- `flet-permission-handler` 1.1.4 : `Permission.MANAGE_EXTERNAL_STORAGE`
  (Android 11 et plus), `open_app_settings()`.
- FolderSync : Filen dans sa liste de services (« sync any file or
  folder », date de modification réglable) ; synchronisation « two-way » ;
  par défaut, aucune action quand les deux côtés ont changé, réglable par
  paire de dossiers.
- rclone : Filen depuis la 1.73. Round Sync : dernière version citant
  rclone, la 1.68.
- Le dépôt : `requires-python = ">=3.13"` ; `%-d` dans `core/dates.py`.

---

## File d'étapes (session autonome)

Les règles de `docs/internal/MODE-AUTONOME.md` s'appliquent (conduite,
barrière de qualité de la section 4, journal, PR), avec ces différences :
la fiche est celle-ci, la branche est `feat/android-companion` depuis
`origin/main`, la PR brouillon s'intitule
`feat: add an Android companion for the day and the reserve`, et la file
est celle-ci.

| Étape | Contenu | Critère de fin |
|---|---|---|
| A1 | ADR 0011 en anglais (D1 à D11), `SPECIFICATION.md` (section du compagnon), `ROADMAP.md` (chantier 11 redécoupé selon cette file). Aucun code | Chaque décision se retrouve dans l'ADR ou la spec |
| A2 | `core` portable (D8) | Sortie du bureau identique, tests ; test qui interdit `%-d` et tout import propre au bureau dans `core` |
| A3 | Squelette `android/` et première tranche Jour : lire, ajouter, rayer (D5, D6) | Présentation testée à 100 % des branches, `flet` importé seulement par la vue |
| A4 | `.github/workflows/android.yml` : APK de test en artefact (D9) | CI verte, APK téléchargeable, taille notée au journal |
| A5 | Choix du dossier, permission (D3), copie privée, relecture (D11), passage du jour | Tests de présentation, checklist manuelle |
| A6 | Jour complet et Réserve (D4) | Un test par geste |
| A7 | Facultative : test de fumée sur émulateur Android en CI (l'APK démarre, `core` charge un `data.json` d'exemple) | CI verte, ou BLOQUÉE avec sa raison |

La construction de l'APK passe par la CI : la session cloud ne peut sans
doute pas télécharger Flutter ni le SDK Android (réseau limité). Le dire
au journal si c'est le cas, sans chercher à contourner.

**Non vérifiable dans une session cloud** : l'application sur un vrai
téléphone, la permission, l'outil de synchro. Checklist dans la PR.

## Test manuel par VertOurs (au matin)

- Installer l'APK de l'artefact sur le téléphone (source inconnue
  autorisée), accorder « Accès à tous les fichiers ».
- Installer et régler l'outil de synchro (D2) : un dossier du téléphone en
  deux sens avec le dossier Filen de Rature, conflit réglé sur « le plus
  récent », exclusion de `.*.tmp`, exemption d'économie de batterie.
- Choisir ce dossier dans le compagnon : les tâches du bureau s'affichent.
- Rayer sur le téléphone : la tâche est rayée sur le bureau après la
  synchro, et l'inverse.
- Noter la taille de l'APK et le délai de synchro observé.

**Critère de fin du chantier** (ROADMAP) : une semaine d'usage réel,
téléphone et bureau sur les mêmes données, sans perte.
