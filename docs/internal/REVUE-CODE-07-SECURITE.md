# Revue de code 07 : sécurité, confidentialité et chaîne d'approvisionnement

**EN COURS**

## 1. En-tête

## 2. Verdict

## 3. Tableau des constats

Brouillon, points 1 à 3 de la checklist faits. Point 3 (workflows) :
aucun constat bloquant ni à corriger ; détails à rédiger (meson non
épinglé en CI, `persist-credentials`, bundle sans somme publiée, pas de
règle sur les tags, CodeQL « not-configured » selon l'API).

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| SE-b | À corriger | Prouvé (bac à sable des tests) | `contrib/filen/setup-filen.sh:186-195`, `:368-380` | Sans Filen installé, le script prend le premier exécutable `filen*.AppImage` trouvé à six niveaux sous `~`, dossiers synchronisés compris, sans somme ni signature, et l'inscrit au démarrage de session à la place du paquet officiel vérifié | Non (le comportement est documenté, pas son risque) |
| SE-a | À corriger | Prouvé (`core`), à vérifier (`ui`) | `core/app.py:227-233`, `core/app.py:247-262`, `core/storage.py:186`, `ui/window.py:518` | Un fichier hors norme venu du dossier lève une exception hors des listes rattrapées : `RecursionError` (JSON imbriqué sur plus de 1 000 niveaux) à l'ouverture, à la relecture et au passage du jour (archive) ; `UnicodeEncodeError` (demi-caractère `\ud800`) à chaque écriture, rangée en « refused business command ». La fusion propage le texte fautif : tous les appareils cessent d'écrire, sans bannière | Axe 2, PE7 et PE8 (un appareil, `data.json` seul) ; neuf : l'archive, la propagation |

## 4. Fiches

## 5. Livrables propres à l'axe

### 5.1 Modèle de menace et constats rattachés

### 5.2 Exigences pour l'accès direct à pCloud

## 6. Détails

## 7. Points forts à ne pas casser

## 8. Questions pour VertOurs

## 9. Vu en passant, hors de cet axe

## 10. Constats écartés par la contre-vérification

## 11. Non vérifiable ici : test manuel pour VertOurs
