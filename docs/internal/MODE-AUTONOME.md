# Mode autonome

Règles des sessions qui travaillent sans VertOurs, typiquement la nuit,
dans une session cloud de Claude Code en mode auto. Mis en place le
3 décembre 2026 pour la fusion façon KeePass
(`docs/internal/CADRAGE-FUSION.md`).

Ce fichier ne se modifie pas pendant une session autonome : le garde-fou
technique le refuse (`.claude/hooks/`).

---

## 1. Ce qui change par rapport à `CLAUDE.md`

- **`CLAUDE.md` §5.2 est remplacé** : l'agent commite sans validation
  préalable sur sa branche de travail, pousse cette branche et tient à jour
  une PR en brouillon. Tout le reste de `CLAUDE.md` s'applique, règles
  absolues comprises.
- **Toujours interdit** : travailler sur `main`, fusionner une PR, créer un
  tag ou une release, forcer un push, `git reset --hard`, `--no-verify`,
  ajouter une dépendance, poser une question. Interdit aussi de modifier
  `.github/`, `.claude/`, `pyproject.toml`, `CLAUDE.md`, `LICENSE`,
  `build-aux/flatpak/`, la fiche de cadrage et ce fichier.
- **Garde-fou technique** : `.claude/hooks/autonomous-guard.sh` bloque ces
  actions dans toute session cloud sur ce dépôt (variable
  `CLAUDE_CODE_REMOTE` à `true`). Il n'agit pas en local. Il rattrape des
  erreurs, il ne remplace pas les règles.

## 2. Démarrer une session

1. Lire `CLAUDE.md`, la fiche `docs/internal/CADRAGE-FUSION.md`, ce
   fichier, `docs/internal/STATE.md`, puis `docs/internal/JOURNAL-AUTONOME.md`
   s'il existe sur la branche de travail.
2. **La fiche doit porter le statut « validée ».** Sinon : ne rien coder,
   écrire « BLOQUÉ : fiche non validée » dans le journal, s'arrêter.
3. Installer les outils aux versions du dépôt, dans un venv (le pip de
   Debian ne connaît pas `--group`) : `python3 -m venv .venv`, puis
   `.venv/bin/pip install --upgrade pip`, puis
   `.venv/bin/pip install --group dev`.
4. Branche : `feat/merge-like-keepass`. Si elle existe sur `origin`, la
   reprendre au bloc « Reprise » du journal ; sinon la créer depuis
   `origin/main`.
5. Lancer les contrôles (section 4, point 1) avant toute modification et
   noter le résultat dans le journal : c'est la référence.
   - `tests/ui/` demande le SDK GNOME : en local, `--ignore=tests/ui`, la
     CI les lance.
   - `tests/test_translations.py` demande `msgfmt` (gettext). S'il manque
     et ne s'installe pas, ces échecs sont attendus en local : les noter,
     la CI tranche.
   - Sous root, un test de droits est ignoré et la couverture locale
     tombe sous 100 % sur `core/storage.py` (échec de la sauvegarde avant
     migration). Écart attendu, la CI couvre ces lignes.

## 3. La file d'étapes

Dans l'ordre. Une étape ne commence que quand la précédente est FAITE
(section 4) ou BLOQUÉE. Au début de chaque étape, relire la partie de la
fiche qui la concerne : le contexte a pu être compacté.

| Étape | Contenu | Critère de fin |
|---|---|---|
| E1 | ADR 0010 en anglais, `SPECIFICATION.md` (§2.5, §2.9, §3.1, §3.17), `ROADMAP.md` (chantier 10 redécoupé selon cette file, « Repoussé volontairement » à jour, ADR Android renuméroté 0011), `docs/ARCHITECTURE.md` si la structure change, `SEANCE-SYNC.md` (abandonnée) retirée avec ses renvois. Aucun code | Chaque décision D1 à D14 et chaque règle R1 à R11 se retrouve dans l'ADR ou la spec |
| E2 | Format v5 et migration 4 → 5, `modified` posé par chaque geste, traces des retraits (R1, R2, D11). Aucune fusion encore | T9, un test par geste (`modified` et trace), comportement visible inchangé |
| E3 | Passage du jour déterministe (R6) | T5, T12, et la partie passage du jour de T6 |
| E4 | Fusion pure dans un module `core` dédié (R3 à R5, partie données de R7) | T1, T2, T3, T7, T8 |
| E5 | Branchement dans `App` : relecture qui fusionne, archives fusionnées, copie privée, journal technique (R7 à R9, R11) | T4, T10, T11, `test_core_two_devices.py` à jour |
| E6 | Relecture automatique dans `ui/` (R10) | Test d'interface si `tests/ui/` le permet, checklist manuelle, CI `ui` verte |
| E7 | Issue #235 (D12), sur sa propre branche `fix/keep-left-folder-data` depuis `origin/main`, PR brouillon séparée | Test du cas de l'issue, §3.17 à jour |

E7 ne dépend d'aucune autre étape : la faire quand une étape de la fusion
est BLOQUÉE, sinon en dernier.

## 4. Barrière de qualité : quand une étape est FAITE

Tous les points, dans l'ordre. Sinon l'étape n'est pas faite.

1. **Contrôles verts** :
   `ruff check .`, `ruff format --check .`, `mypy`,
   `pytest --cov --ignore=tests/ui` (couverture 100 %).
2. **Documents à jour dans la même étape** : spec et ADR si un comportement
   change, `CHANGELOG.md` (section Unreleased), `docs/ARCHITECTURE.md` si la
   structure change, `docs/internal/STATE.md`, le journal.
3. **Relecture indépendante** : lancer un sous-agent neuf, au premier plan
   (attendre son résultat, ne rien préparer pendant), avec le prompt de
   la section 8, la fiche, l'étape et `git diff <début de l'étape>..HEAD`.
   Corriger tout ce qu'il classe « bloquant » ou « à corriger ». Les
   « détails » non traités vont au journal.
4. **CI verte** : pousser, attendre la CI de la PR
   (`gh api "repos/VertOurs/rature/actions/runs?branch=<branche>&per_page=1"`).
   Rouge : lire les logs, corriger. Panne du runner (« Invalid
   cross-device link » déjà vu) : relancer une fois les jobs en échec, puis
   noter.
5. **Journal poussé.**

## 5. Règles de conduite

- **Qualité avant vitesse.** Deux étapes prêtes valent mieux que cinq à
  reprendre. Rien ne compte qui ne passe pas la barrière.
- **Ne jamais poser de question.** Un cas que la fiche ne prévoit pas :
  appliquer ses trois règles (pas de perte silencieuse, même résultat sur
  les deux PC, le plus simple), choisir, et noter « DÉCISION À VALIDER »
  dans le journal avec l'option écartée. Rien n'est fusionné dans `main`,
  donc tout reste réversible.
- **Ne pas improviser sur une décision de la fiche.** Si un cas la
  contredit ou la rend impossible : étape BLOQUÉE, raison au journal, passer
  à E7 si elle reste, sinon terminer.
- **Une action refusée ne se retente pas**, ni sous une autre forme. Noter
  et continuer autrement.
- **Trois échecs sur le même problème** : étape BLOQUÉE.
- **Commits** : Conventional Commits en anglais, un objectif chacun,
  contrôles verts à chaque commit, pour qu'une coupure (limite d'usage,
  panne) laisse toujours un état sain. Aucune amélioration au passage : les
  idées vont dans la section « Idées » du journal.
- **Tests existants** : n'en modifier un que si la fiche change le
  comportement qu'il vérifie, et le justifier au journal. Jamais de seuil
  baissé, jamais de `skip` ni de `xfail` pour passer au vert.
- **Données** : textes de tâches fictifs, aucun nom de machine ni chemin
  personnel, le dépôt est public. Ne jamais toucher à `~/.var/app/` ni à
  `~/.local/share/`.
- **Chaînes visibles** : `_()` et catalogue français à jour, traduction
  signalée « à relire par VertOurs » dans le journal.
- **Ce qui ne se vérifie pas ici** (rendu, Flatpak installé, deux vrais
  PC) : une checklist de test manuel dans le journal et dans la PR.

## 6. Le journal

`docs/internal/JOURNAL-AUTONOME.md`, créé par la première session sur la
branche de travail, mis à jour avant chaque push. Sections :

1. **Reprise** : où reprendre, en trois lignes.
2. **Étapes** : pour chacune, état (FAITE, EN COURS, BLOQUÉE), commits,
   décisions à valider, tests existants modifiés et pourquoi, ce qui n'a pas
   pu être testé avec sa checklist manuelle.
3. **Idées** : ce qui a surgi, rien de codé.
4. **Fin de session** : cinq lignes pour VertOurs.

Avant la fusion dans `main`, son contenu durable passe dans `STATE.md`,
l'ADR ou la ROADMAP, et le fichier est retiré.

## 7. La PR

- Brouillon, titre `feat: merge data across devices like KeePass`, ouverte
  dès le premier push de la branche si elle n'existe pas : sans PR, la CI
  ne tourne pas.
- Description : objectif, étapes faites, décisions à valider, checklist
  manuelle, lien vers la session.
- Mise à jour à chaque étape. Jamais passée en « prête », jamais fusionnée
  par l'agent.

---

## 8. Prompt de relecture d'étape (sous-agent)

```
Tu relis une étape du dépôt Rature, sans l'avoir écrite. Lis CLAUDE.md,
docs/internal/CADRAGE-FUSION.md (elle fait foi) et la section de
docs/internal/MODE-AUTONOME.md sur l'étape <E?>. Puis lis le diff :
git diff <commit de début>..HEAD.

Cherche, dans cet ordre :
1. un écart avec la fiche ou la spécification ;
2. une perte de données possible, ou un résultat qui dépendrait du PC ;
3. un comportement sans test, un test existant affaibli ou modifié sans
   raison ;
4. du périmètre en trop (amélioration au passage, code mort) ;
5. anglais, _() sur les chaînes visibles, en-têtes SPDX, documents à jour.

Classe chaque remarque : bloquant, à corriger, détail. Fichier et ligne
pour chacune. Ne modifie rien.
```

## 9. Angles morts et parades

| Risque | Parade | Verrou |
|---|---|---|
| Une erreur de conception se propage aux étapes suivantes | La fiche fait foi ; relecture indépendante à chaque étape ; arrêt si une décision est en cause | Règle, sous-agent |
| Des tests affaiblis pour passer au vert | Tests existants intouchables sans raison écrite ; seuils et CI non modifiables | Garde-fou, revue du matin |
| Dérive de périmètre (« au passage ») | Une étape, un objectif ; idées au journal | Règle, sous-agent |
| La migration 4 → 5 abîme les vraies données | Test sur un fichier v4 réaliste ; sauvegarde avant migration conservée ; sauvegarde manuelle avant installation | Test, VertOurs |
| Un PC en v5, l'autre en v4 | Une version ancienne refuse déjà d'écrire ; mise à jour des deux PC le même jour ; aucune release la nuit | Code existant, garde-fou |
| Aller-retour d'écritures entre deux PC ouverts | Écrire seulement si la fusion diffère du fichier ; tests de convergence | T3, T11 |
| Fichier à moitié livré par l'outil de synchro pendant la relecture automatique | 30 secondes de tolérance silencieuse avant le message bloquant | R10 |
| Horloges des PC décalées | Limite écrite dans l'ADR ; ligne de journal pour une date venue du futur | D2 |
| Fusion qui perd un élément sans bruit | Tests de propriété ; journal technique par fusion ; copie privée en filet | T1 à T3, R11, D7 |
| Frontière de 04:00 et changement d'heure | Tests dédiés | T12 |
| Coupure au milieu d'une étape (limite d'usage, panne) | Commits toujours verts ; journal poussé avant chaque push ; bloc Reprise | Règle |
| Contexte compacté pendant la nuit | Relire la fiche et le journal au début de chaque étape | Règle |
| Session bloquée sur une question ou une autorisation | Jamais de question ; une action refusée ne se retente pas | Garde-fou, règle |
| Données personnelles dans le dépôt public | Textes fictifs, aucun nom de machine ni chemin personnel | Règle, sous-agent |
| Rendu, Flatpak réel, deux PC : invérifiables ici | Checklist de test manuel dans la PR ; étape d'interface en dernier | VertOurs |

## 10. Prompts de VertOurs

**Lancer la nuit** : session cloud sur le seul dépôt Rature (hors projet,
sinon les réglages du dépôt ne s'appliquent pas), modèle Opus, mode auto.
Premier message :

```
/goal Suis docs/internal/MODE-AUTONOME.md : traite la file d'étapes dans l'ordre jusqu'à ce que chaque étape soit FAITE (barrière de qualité de la section 4 passée et visible dans la conversation : contrôles verts, relecture du sous-agent traitée, CI verte ou échec analysé, journal poussé) ou BLOQUÉE avec sa raison dans le journal. Ensuite, mets à jour la PR brouillon et écris la section « Fin de session » du journal. Ne pose jamais de question. Arrête-toi aussi dès qu'il est plus de 7 h du matin, heure de Paris (vérifie avec `TZ=Europe/Paris date` à la fin de chaque étape et affiche l'heure).
```

Pas de limite en tours : le 3 décembre 2026, 80 tours ont été atteints en
une demi-heure, pendant qu'une relecture tournait en arrière-plan.

**Revue du matin** : nouvelle session cloud, modèle Fable, mode auto.

```
Revue du travail autonome sur Rature. Lis CLAUDE.md, docs/internal/CADRAGE-FUSION.md, docs/internal/MODE-AUTONOME.md, puis, sur la branche feat/merge-like-keepass, docs/internal/JOURNAL-AUTONOME.md et la PR brouillon (et celle de l'issue #235 si elle existe). Relis commit par commit contre la fiche, la spécification et l'ADR 0010. Classe chaque remarque : bloquant (conception, perte de données, écart à la fiche), à corriger, détail. Corrige toi-même les « à corriger » et les détails simples sur la même branche, un commit par correction, contrôles verts. Pour chaque bloquant et chaque « DÉCISION À VALIDER » du journal, explique-le-moi en deux lignes avec ta recommandation, sans rien changer avant ma réponse. Termine par la checklist de test manuel.
```
