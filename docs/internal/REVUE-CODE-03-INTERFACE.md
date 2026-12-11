# Revue de code 03 : interface GTK et état affiché

> Rapport terminé le 11 décembre 2026, contre-vérifié par un sous-agent
> neuf (voir 1.4). Lecture seule : aucun fichier du dépôt n'a changé en
> dehors de ce rapport.

## 1. En-tête

- Axe : 3, interface GTK et état affiché
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506`
- Rapports repris (constats cités par leur ID, non refaits) :
  `REVUE-CODE-01-SYNCHRO.md` (SY1 à SY10), `REVUE-AXE-0.md` (C1 à C12)
- Correctifs en cours ailleurs, non re-signalés : SY2/C6, SY4/C5
- Contrôles de référence (venv local, Python 3.13) :
  - `ruff check .` : vert
  - `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont dans
    `tests/static/test_translations.py` (`msgfmt` absent du venv), comme à
    l'axe 1
  - `tests/ui` : 120 passés, voir 1.1

### 1.1 Tests d'interface : comment ils ont tourné ici

`build-aux/ui-tests.sh` demande le SDK GNOME 51 par Flatpak. Flathub est
refusé par le réseau de cette session. Écart assumé : GTK 4.24.2,
libadwaita 1.10 et PyGObject pris sur conda-forge (registre autorisé),
Rature construit par Meson dans un préfixe jetable, et **Xvfb avec le
moteur X11** au lieu de `gtk4-broadwayd` (absent du paquet conda). Mêmes
variables que le script (`G_DEBUG=fatal-criticals`,
`GSETTINGS_BACKEND=memory`, `RATURE_UI_PREFIX`). Résultat : 120 passés en
12 s. Les versions diffèrent du SDK 51 : un comportement propre à une
version de GTK n'est pas exclu.

### 1.2 Fichiers lus

- En entier : `ui/application.py` (414 lignes), `ui/window.py` (701),
  `ui/data_folder.py`, `ui/day_view.py`, `ui/editable_row.py`,
  `ui/inline_rename.py`, `ui/list_helpers.py`, `ui/task_row.py`,
  `ui/reserve_row.py`, `ui/prepared_row.py`, `ui/reserve_view.py`,
  `ui/tomorrow_view.py`, `ui/recurring_view.py`, `ui/recurring_form.py`,
  `ui/recurring_row.py`, `ui/archives_window.py`,
  `ui/statistics_window.py`, `ui/reorder.py`, `core/app.py` (1197, pour
  l'effet réel de chaque choix)
- Tests : `tests/ui/ui_helpers.py`, `test_read_failure_messages.py`,
  `test_automatic_reread.py`, `test_startup_dialogs.py` en entier ; les
  autres par leurs titres
- Documents : `CLAUDE.md` (§6), ADR 0002, `docs/ARCHITECTURE.md`
  (`core/app.py` et `ui/`), spec §3.6, `STATE.md` (« Avancement »),
  ROADMAP (chantier 10, idées relevées), issues ouvertes (#242, #245,
  #247, #248, #249)

### 1.3 Tests jetables

Dans `tests/revue_jetable/`, lancés par le même lanceur que 1.1. Un
`conftest.py` y recharge les fixtures de `tests/ui/conftest.py`. Pour les
clics, `xdotool` (installé dans le conteneur, pas dans le dépôt) envoie de
vrais événements X11 au pointeur. Supprimés en fin de session ; le code
utile est recopié dans les fiches. Fichiers : `test_m_messages.py`
(m1 à m9, messages de panne), `test_g_gestures.py` (g1 à g6, gestes et
relecture), `test_x_real_click.py` (x0 à x4, vrais clics),
`test_p_perf.py` (p1 à p7, coût et sources GLib), `test_z_ctrl_z.py`
(z1, vraies touches). Harnais commun des fiches :

```python
def _other(app):            # un autre appareil sur le même fichier
    return App.open(app.data_dir, clock=app.clock)

def _tick(window):          # la minuterie de 5 s, appelée à la main
    window._on_reread_tick(); process_events()

def _rows(window):
    return list(list_helpers.rows(window.day_view.active_list))
```

### 1.4 Contre-vérification

Un sous-agent neuf, sans accès à mes tests ni au rapport, a tenté de
réfuter UI1 à UI7 et UI15 à partir du code, avec 8 tests à lui
(`refute_ui_verifier.py`, `refute_core_verifier.py`, 8 passés, relancés
par moi). Résultat : **aucun constat réfuté**. UI2 relevé en bloquant
(perte prouvée quand l'ancien dossier n'existe plus). UI3 et UI5
rétrogradés en détail : leur comportement est celui que §3.6 décrit,
vérifié par moi dans §3.6. UI1, UI4, UI6, UI7 et UI15 nuancés ou
précisés, détails dans chaque fiche. Le sous-agent a lu §3.17 de la
spec, hors des sections permises à cette revue : ce qui ne repose que
sur cette section est marqué « non relu ».

## 2. Verdict

1. La relecture de 5 s n'écrase aucun geste et n'en applique aucun deux fois ni à une autre tâche : les gestes visent un identifiant, et `_perform` est le seul point de traduction des erreurs.
2. **Un bloquant (UI2)** : pendant l'exécution, « Choose a Folder… » depuis le message « cannot reach » propose une journée vide et remplace la copie privée ; si l'ancien dossier n'existe plus, les données de l'appareil sont perdues. Le correctif de SY2 ne le couvre pas.
3. **Cinq à corriger** : la reconstruction complète des lignes perd un clic et déplace le focus (UI1, UI7), une mise de côté que le message n'annonce pas (UI4), un « Save » muet (UI6), des décisions de comportement restées dans `ui/` et déjà recopiées, avec un écart, sur Android (UI15).
4. Coût : moins d'1 ms par relecture sans changement, environ 110 ms de gel quand le fichier a changé ailleurs, plus d'1 s avec une réserve de 2630 éléments ; aucune API dépréciée. Mesures sous Xvfb, à confirmer sur `~/pCloudDrive`.
5. Chemin A : la bannière, `_perform` et le toast resserviront ; les messages bloquants de §3.6, « Choose a Folder… » et « Start Empty » deviendront inutiles ; les lectures et écritures faites dans les gestionnaires, et la logique restée dans `ui/`, gêneront.

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà vu |
|---|---|---|---|---|---|
| UI1 | À corriger | Prouvé | `ui/window.py:309-329`, `ui/window.py:352-370`, `ui/day_view.py:80-97`, `ui/list_helpers.py:41-68` | Quand le fichier a changé ailleurs, la relecture de 5 s reconstruit toutes les lignes. Un clic dont l'appui et le relâchement encadrent la reconstruction est perdu (le bouton est détruit entre les deux) ; le focus clavier passe à une autre tâche (rendu par numéro de ligne, pas par identifiant). Fenêtre étroite pour la souris, systématique pour le focus | Non |
| UI2 | Bloquant | Prouvé | `ui/application.py:205-239` (ligne 213), `ui/data_folder.py:163-181`, `core/app.py:462` | Pendant l'exécution, « Choose a Folder… » depuis le message « cannot reach » abandonne la mémoire, propose « Start from an empty day? » au lieu de copier les données (texte « before copying ») et remplace la copie privée. Si l'ancien dossier n'existe plus, les données de l'appareil sont perdues : ni le nouveau `data.json` ni la copie privée ne les gardent | En partie : C9 (pCloud pousse à rechoisir un dossier), SY2/C6 (copie privée remplacée). Le correctif de SY2 ne couvre pas ce cas : autre dossier, écarté par `_same_folder` |
| UI3 | Détail | Prouvé | `ui/window.py:331-340`, `ui/window.py:267-273`, `core/app.py:675-686` | Panne muette ou immédiate selon l'erreur : dossier qui refuse l'accès (pCloud déconnecté), rien ne s'affiche avant un geste ; dossier choisi disparu (pCloud arrêté), message bloquant dès la minuterie, sans les 30 s de patience. Conforme à §3.6 et à l'ADR 0010 : écart de décision, pas de code. Dangereux surtout parce qu'il mène à UI2 | En partie : C9, SY4 (patience) |
| UI4 | À corriger | Prouvé | `core/app.py:374-380`, `core/app.py:396-402`, `ui/application.py:171-192`, `ui/application.py:283-296` | Une mise de côté que le message n'annonce pas. Après « fichier absent », un fichier à moitié livré avant la confirmation est mis de côté, puis la journée vide est écrite. Après « fichier illisible », la confirmation ne parle pas de mise de côté et rien ne dit ensuite où le fichier est parti (ancien UI8). Rien n'est perdu : fichier daté, journalisé | Non |
| UI5 | Détail | Prouvé | `core/app.py:408-414`, `ui/application.py:279`, `ui/window.py:571-574` | « Start Empty » accepté dont l'écriture échoue : journée vide à l'écran avec la bannière, rien d'écrit, même message au lancement suivant. Conforme à §3.6 (situation 3, bannière au démarrage). Restent : la bannière ne dit pas que la question reviendra, et le journal ne garde pas l'erreur système (pas d'errno) | Symptôme supposé par les axes 0 et 1, prouvé ici ; le journal recoupe SY10 |
| UI6 | À corriger | Prouvé | `ui/recurring_form.py:117-139`, `ui/recurring_row.py:77-79`, `ui/window.py:505-507` | Formulaire d'une récurrente supprimée ailleurs : « Save » ne fait rien, sans message, à chaque clic (journalisé comme bogue). La minuterie tourne sous le formulaire (`editor_open` ne regarde que le menu) et fusionne avant, donc le refus prévu (toast) ne sort jamais. §3.6, « Refus métier » : un `KeyError` arrivé là est un bogue, la commande aurait dû être rendue impossible | En partie : ROADMAP chantier 10 (« n'attend pas les dialogues »), sans cette conséquence |
| UI7 | À corriger | Prouvé | `ui/inline_rename.py:52`, `ui/editable_row.py:94-100`, `ui/window.py:275-286`, `ui/window.py:352-366` | Un clic sur un autre bouton pendant un renommage est perdu quand le fichier a changé pendant ce renommage : la validation fusionne et reconstruit les lignes entre l'appui et le relâchement. Déterministe : la relecture est suspendue pendant le renommage, les changements s'accumulent, l'appui déclenche la reconstruction | Non |
| UI8 | Fondu dans UI4 | | | Voir UI4 (fichier illisible : mise de côté non annoncée) | |
| UI9 | Détail | Prouvé | `ui/application.py:137-146`, `ui/application.py:330-343` | Version future en cours d'exécution avec un changement non écrit (bannière d'échec) : seule sortie « Quit », qui le perd sans le dire. Conforme à la spec | Non |
| UI10 | Détail | Prouvé | `ui/day_view.py:113` | L'autre appareil fige la liste pendant qu'on tape : le champ d'ajout devient insensible et perd le focus, le texte reste | Non |
| UI11 | Détail | Prouvé | `ui/editable_row.py:187-199` | Un dépôt pendant lequel l'autre appareil a réordonné atterrit ailleurs : la cible vient de l'écran figé par le glisser | Non |
| UI12 | Détail | Prouvé | `ui/application.py:321-328` | Situation 4 en cours d'exécution : le seul bouton « Close » rouvre un autre message bloquant | Non |
| UI13 | Détail | À vérifier | `ui/window.py:497`, `ui/window.py:352-364` | Sur une fenêtre fermée, `_perform` qui rencontre un échec de lecture lève `AttributeError` (`get_application()` vaut `None`). Mécanisme prouvé (p6) ; aucun chemin réel trouvé pour l'atteindre | Non |
| UI14 | Détail | Prouvé | `ui/window.py:366-370`, `ui/reserve_view.py` | Chaque changement venu d'ailleurs reconstruit les quatre vues sur le fil principal, environ 0,5 ms par ligne : 110 ms au volume réaliste, 1,5 s (max 2,8 s) avec une réserve de 2630 éléments | Non |
| UI15 | À corriger | Prouvé | `ui/application.py:133-163`, `ui/application.py:213`, `ui/application.py:238`, `ui/window.py:331-340`, `ui/window.py:512-528`, `ui/statistics_window.py:72-88` | Des décisions de comportement vivent dans `ui/` : quel message et quelles sorties pour quelle erreur, quoi faire d'une `OSError` à la relecture, quand dire « nouveau jour », quel ouvreur après une jonction, `has_local_data` forcé à faux. Le compagnon Android a dû en recopier quatre, et les copies divergent déjà (`>` sur le bureau, `!=` sur le compagnon). Contredit `ARCHITECTURE.md:309-310` | Non (l'axe 0 décrit le compagnon, pas cette recopie) |
| UI16 | Détail | Prouvé (code), rendu à vérifier | `ui/application.py:345-378`, `ui/data_folder.py:40-62` | Deux familles de dialogues : les messages de §3.6 en `Gtk.AlertDialog`, sans bouton marqué destructif (« Start Empty »), ceux du dossier en `Adw.AlertDialog`, avec bouton destructif. Aspect et clavier différents d'un message à l'autre | Non |
| UI17 | Détail | Prouvé | `ui/window.py:197-204`, `ui/window.py:224` | `Ctrl+Z` pendant la frappe dans le champ d'ajout restaure la dernière tâche supprimée, au lieu d'annuler la frappe : le raccourci d'application passe avant l'annulation du champ (vraies touches, xdotool). Conformité à §3.11 non vérifiée (section non lue, consigne) | Non |

## 4. Fiches des constats bloquants et à corriger

### UI1. La relecture reconstruit les lignes sous le pointeur

**Scénario.** Le Dell affiche A, B, C. L'utilisateur amène le pointeur
sur le bouton « rayer » de B. Pendant ce temps, le téléphone supprime A
(ou raye une tâche, ou réordonne : tout geste qui déplace des lignes). La
minuterie de 5 s fusionne et reconstruit les quatre vues. B remonte d'une
ligne ; sous le pointeur se trouve maintenant le bouton de C.

- Pointeur immobile au moment du clic : rien n'est rayé, le clic se perd
  (hypothèse non vérifiée : GTK n'a pas vu le pointeur entrer dans le
  nouveau bouton, faute de mouvement).
- Pointeur qui bouge d'un pixel (une main) : **C est rayée**.
- Au clavier : le focus était sur le bouton de B ; après reconstruction il
  est sur la ligne C (`keeping_place` rend le focus par numéro de ligne).

Vaut pour tous les boutons cliqués directement dans une ligne : rayer,
« ← » vers la réserve, envoyer au jour, « ← » de Demain. Les entrées de
menu sont protégées : un menu ouvert suspend la minuterie.

**Pourquoi c'est un défaut.** La mission de la relecture est de montrer
vite les changements des autres appareils ; elle le fait en détruisant et
recréant chaque ligne, même pour un seul changement, pendant que
l'utilisateur vise. Les gardes existantes (`window.py:318-327`) couvrent le
menu, le renommage et le glisser, pas le pointeur. Avant l'étape E6, une
reconstruction ne venait qu'au retour du focus ou d'un geste ; depuis, elle
peut tomber pendant qu'on regarde la liste. Le geste n'est pas perdu en
silence (l'écran montre la vérité), mais il est appliqué à la mauvaise
tâche ou pas du tout.

**Preuve.** Vrais événements X11 par `xdotool`, sur la vraie fenêtre :

```python
@pytest.mark.parametrize("nudge", [0, 1])
def test_x4_aimed_at_b_after_a_tick(window, app, nudge):
    for text in ("A", "B", "C"):
        type_into(window.day_view.entry, text)
    rows = _rows(window); wait_for_layout(rows[1])
    x, y = _screen_point(window, rows[1].strike_button)
    _xdo("mousemove", "--sync", str(x), str(y)); _spin(0.2)
    other = _other(app)
    other.delete(next(t.id for t in other.session.day.tasks if t.text == "A"))
    window._on_reread_tick(); _spin(0.4)
    if nudge:
        _xdo("mousemove", "--sync", str(x + nudge), str(y)); _spin(0.2)
    _xdo("mousedown", "1"); _spin(0.15); _xdo("mouseup", "1"); _spin(0.3)
    print(f"nudge={nudge}: aimed at B, struck:",
          [t.text for t in app.session.day.tasks if t.done])
```

```text
rows now ['B', 'C']
nudge=0: aimed at B, struck: []
rows now ['B', 'C']
nudge=1: aimed at B, struck: ['C']
```

Témoin (`test_x0`) : le même clic, sans relecture entre-temps, raye bien B.
Focus clavier (`test_g2`) : focus mis sur le bouton « rayer » de B, A
supprimée ailleurs, une minuterie : `focus now on TaskRow C`.

**Contre-vérification.** Confirmé en partie, avec de vrais événements
X : un clic dont l'appui et le relâchement encadrent la relecture d'un
fichier changé ne raye rien (le bouton est détruit entre les deux), et le
focus passe de B à la ligne C quand l'autre appareil supprime A. Nuancé :
« tomber sur la voisine » est le décalage ordinaire de toute mise à jour
en direct, que la mise à jour en place ne supprimerait pas à elle seule ;
le focus arrive sur la ligne, pas sur un bouton, donc une action
involontaire demande d'autres touches ; pour la souris, il faut un appui
d'environ 100 ms à cheval sur une minuterie qui trouve un changement.
Gravité maintenue, sans perte de données.

**Piste.** Mettre à jour les lignes en place, par identifiant, au lieu de
tout reconstruire ; à défaut, retenir la reconstruction tant que le
pointeur bouge dans la liste ou qu'un bouton est enfoncé, et rendre le
focus par identifiant de tâche.

**Effort.** M (vues de listes, `list_helpers`, tests d'interface).

### UI2. « Choose a Folder… » en cours d'exécution abandonne la mémoire (bloquant)

**Scénario.** Rature tourne sur `~/pCloudDrive/Rature`, journée, réserve
et Demain remplis. pCloud s'arrête (dossier disparu). Au geste suivant,
ou dès la minuterie (UI3) : « Rature cannot reach its data folder. »,
boutons « Try Again », « Choose a Folder… », « Quit ». L'utilisateur
choisit un dossier local vide.

1. Le dialogue dit « Start from an empty day? », « Changes made on your
   other synced devices will come back at their next sync. » et « If this
   folder is synced, wait until its first sync has finished before
   copying. ». Rien n'est copié ; aucun autre appareil n'y est relié.
2. « Start Empty » ferme la fenêtre, abandonne la mémoire, écrit une
   journée vide dans le nouveau dossier.
3. La copie privée, filet de l'ancien dossier, est remplacée par cette
   journée vide (ce n'est pas le même dossier : un correctif de SY2 limité
   au « même dossier » ne couvre pas ce chemin).

Avec un dossier qui contient des données, « Use the data in this
folder? » s'affiche avec un corps vide : la mémoire est aussi abandonnée,
sans le dire.

**Pourquoi c'est un défaut.** La spec (§3.6) veut que, pendant
l'exécution, la sortie écrive la mémoire, « jamais une journée vide, qui
jetterait la réserve, les récurrentes et Demain ». Le chemin du menu
principal le fait : il passe `has_local_data=self.app.has_local_data`
(`window.py:616`) et propose « Copy your data to this folder? ». Le chemin
du message passe `has_local_data=False` en dur (`application.py:213`),
pensé pour le démarrage où il n'y a pas de mémoire. Ce qui est perdu pour
de bon : le geste qui a déclenché le message (texte tapé dans la fenêtre
fermée), tout changement resté en mémoire après un échec d'écriture, et le
filet de la copie privée. Les données déjà écrites dans l'ancien dossier y
restent, **tant que ce dossier existe** (voir la contre-vérification). L'écran, lui, montre une journée vide : exactement ce qui fait
croire à une perte, comme sur le Dell.

**Preuve.**

```python
def test_m5_runtime_unreachable_then_empty_folder_drops_memory(...):
    application._app = App.start_empty(chosen, chosen=True)
    application._app.add("today's task")
    application._app.add_to_reserve("someday")
    application._app.add_to_tomorrow("prepared")
    window = RatureWindow(application=application, app=application._app)
    ...
    chosen.parent.rename(tmp_path / "unmounted")  # the drive goes away
    type_into(window.day_view.entry, "typed during the outage")
    FakeAlertDialog.shown[-1].press("Choose a Folder…")
    FakeFileDialog.shown[-1].pick(local)
    offer = FakeAdwAlertDialog.shown[-1]
    assert offer.get_heading() == "Start from an empty day?"
    assert "before copying" in offer.get_body()
    offer.press("Start Empty")
    (fresh,) = application.get_windows()
    assert fresh.app.session.day.tasks == []
    assert fresh.app.session.reserve == []
    assert fresh.app.session.tomorrow == []
    assert "someday" not in (state_dir / "private-copy.json").read_text()
```

Le test passe : chaque assertion constate le comportement.

**Contre-vérification.** Confirmé et aggravé. Test du sous-agent :
dossier choisi supprimé pendant l'exécution, message dès la première
minuterie, « Choose a Folder… », dossier vide, « Start Empty ». Ni le
nouveau `data.json` ni la copie privée ne contiennent la tâche ni
l'élément de réserve de l'appareil, et la copie privée désigne désormais
le nouveau dossier. Si l'ancien dossier existe encore (pCloud arrêté),
ses données y restent ; s'il a disparu (suppression propagée par la
synchro), plus rien ne les garde. La confirmation dit seulement que les
changements *des autres appareils* reviendront. Le correctif prévu pour
SY2 (fusionner la copie privée du même dossier dans `start_empty`) ne
couvrirait pas ce cas : `_take_private_copy` écarte la copie d'un autre
dossier (`core/app.py:462`). Selon le sous-agent, §3.17 (« Sans donnée
locale lisible ») prescrit ce chemin et ce texte : non relu ici
(consigne). S'il dit vrai, le code suit §3.17 et contredit l'esprit de
§3.6 (« la sortie écrit ces données, jamais une journée vide ») : à
trancher dans la spec. Relevé en **bloquant**.

```python
shutil.rmtree(folder); _tick(window)               # message dès la 1re minuterie
msg.press("Choose a Folder…"); FakeFileDialog.shown[-1].pick(empty)
assert offer.get_heading() == "Start from an empty day?"; offer.press("Start Empty")
dump = json.dumps(data) + json.dumps(copy_after)  # data.json neuf + copie privée
assert "only on this device" not in dump and "reserve item" not in dump
```

**Piste.** Pendant l'exécution, offrir le choix du menu principal : copier
la mémoire dans le dossier choisi (une méthode de `core` qui n'exige pas
de relire l'ancien dossier, injoignable), ou dire en clair que la mémoire
sera abandonnée. Corriger les deux textes.

**Effort.** M (`core/app.py`, `application.py`, tests d'interface).

### UI3. Panne muette, ou immédiate, selon l'erreur (rétrogradé en détail)

**Scénario.** Deux pannes de pCloud, deux comportements (C9 les décrit
côté système de fichiers) :

- pCloud lancé mais déconnecté : toute lecture répond `EACCES`. La
  minuterie (`_poll`, `window.py:331-340`) et le retour du focus
  (`_catch_up`, `window.py:267-273`) avalent l'`OSError` et écrivent une
  ligne au journal. L'écran continue de montrer les données comme si
  tout allait bien, les changements des autres appareils n'arrivent plus,
  et c'est le geste suivant qui ouvre le message bloquant
  (`try_again` transforme l'erreur en « cannot reach »).
- pCloud arrêté : le dossier choisi n'existe plus. La lecture lève
  `FileNotFoundError`, `_read_again` vérifie le dossier et lève
  `DataFolderUnreachableError` (`app.py:679-681`), que `poll` ne filtre
  pas (il ne patiente que pour un fichier absent ou illisible,
  `app.py:931-939`). Le message bloquant sort à la minuterie suivante,
  sans les 30 s de patience, avec « Choose a Folder… » (UI2).

**Pourquoi c'est un défaut.** « L'interface dit vrai pendant une panne » :
dans le premier cas elle ne dit rien pendant un temps illimité ; dans le
second elle bloque tout de suite pour une coupure qui dure souvent quelques
secondes (redémarrage du client). Ni l'un ni l'autre n'est l'état
« hors ligne, on continue sur ce qu'on a » qu'il faudra au chemin A.

**Preuve.**

```python
def test_m7_tick_on_a_folder_refusing_access_says_nothing(window, app, ...):
    type_into(window.day_view.entry, "a")
    monkeypatch.setattr(storage, "read_main", refuse)   # PermissionError 13
    for _ in range(20):                                 # 100 s of ticks
        window._on_reread_tick(); process_events()
    assert FakeAlertDialog.shown == []
    assert not window.day_view.banner.get_revealed()

def test_m6_tick_on_an_unmounted_drive_has_no_patience(...):
    app = App.start_empty(chosen, chosen=True); app.add("a")
    ...
    chosen.parent.rename(tmp_path / "unmounted")
    window._on_reread_tick(); process_events()
    assert FakeAlertDialog.shown[-1].get_message() == (
        "Rature cannot reach its data folder.")
```

Les deux passent.

**Contre-vérification.** Rétrogradé en détail. La moitié « droits » est
conforme : §3.6 range l'erreur de droits pendant l'exécution en
situation 2 « à la relecture avant un geste ou sur Réessayer », et
« au retour du focus, elle ne va qu'au journal » ; l'ADR 0010
(« Automatic re-read ») fait de même pour la minuterie, et
`tests/ui/test_automatic_reread.py:179` comme
`tests/ui/test_focus_return.py:275` le vérifient. La moitié « patience »
est confirmée par test, mais l'ADR 0010 n'accorde les 30 s qu'à un
fichier illisible ou absent : lacune de la décision, pas erreur de code.
Le danger vient de ce qu'elle mène droit à UI2 (question 9).

**Piste.** Un même état « données injoignables » pour les deux erreurs :
bandeau non bloquant (« Rature cannot reach its data folder, changes are
kept on this device »), même patience que pour un fichier absent, message
bloquant seulement au geste qui doit écrire. C'est l'état « hors ligne »
du chemin A (5.3).

**Effort.** S pour la patience, M pour l'état non bloquant.

### UI4. « Fichier absent », puis mise de côté non annoncée

**Scénario.** Au démarrage, `data.json` manque : « The data file is
missing. ». L'utilisateur choisit « Start Empty », la confirmation
s'affiche. Pendant qu'il la lit, l'outil de synchro commence à livrer le
fichier (contenu partiel). Il confirme. `App.start_empty` relit, trouve un
fichier illisible et le **met de côté** (`app.py:378-380`), puis écrit la
journée vide. Rien ne l'a annoncé : le message parlait d'un fichier
absent, la confirmation d'une journée vide. Même chose en cours
d'exécution par « Save This Device's Data » (`app.py:400-402`), où la
mémoire est écrite.

**Pourquoi c'est un défaut.** §2.9 : « renommer un fichier en cours
d'arrivée, c'est déjà écrire ». Le chemin « fichier illisible » demande ce
consentement par son bouton « Set Aside and… » ; le chemin « fichier
absent » le prend sans le demander. Si l'outil écrit le fichier en place,
il finit son écriture dans le fichier renommé : les vraies données se
retrouvent dans `data.json.<date>.bak`, que Rature ne lit jamais, et
l'appareil part d'une journée vide (aggravé par SY2). Probable, non
reproduit : le comportement exact de l'outil de synchro.

**Preuve.**

```python
def test_m2_missing_then_half_delivered_is_set_aside_without_being_said(startup):
    startup.folder.mkdir()
    startup.application.do_activate()
    assert startup.dialog.get_message() == "The data file is missing."
    startup.dialog.press("Start Empty")
    (startup.folder / "data.json").write_text('{"version": 5, "date": "2026-')
    startup.dialog.press("Start Empty")
    names = sorted(p.name for p in startup.folder.iterdir())
    assert names[1].startswith("data.json.") and names[1].endswith(".bak")
    assert storage.load(data_dir=startup.folder).day.tasks == []
```

```text
['data.json', 'data.json.20261211-131138.bak']
```

**Contre-vérification.** Confirmé par un test de `core` : fichier
absent, puis `data.json` à moitié écrit, puis `start_empty` : renommé
`data.json.20260824-100000.bak`, journée vide écrite ; même chose en
cours d'exécution par `save_device_data`. Nuancé : rien n'est perdu, le
fichier est gardé et journalisé. Le défaut reste l'écart entre ce que le
message annonce et ce qui est fait (§3.6 : « renommer un fichier en cours
d'arrivée, c'est déjà écrire »). Atteignable surtout à cause de SY4
(aucune patience au démarrage). L'ancien UI8 (fichier illisible : la
confirmation ne dit pas la mise de côté) relève du même remède et y est
fondu.

**Piste.** Quand la relecture de confirmation ne trouve plus la situation
annoncée (absent devenu illisible), revenir au message de la nouvelle
situation au lieu d'agir.

**Effort.** S.

### UI5. « Start Empty » accepté, écriture ratée : rien ne change, en boucle (rétrogradé en détail)

**Scénario.** Démarrage, fichier absent. L'utilisateur refuse plusieurs
fois (« Try Again » trois fois, « Start Empty » puis « Cancel » deux
fois), puis accepte. L'écriture échoue (disque virtuel qui refuse, dossier
en lecture seule). `_save_confirmed` avale l'`OSError` (`app.py:408-414`),
la fenêtre s'ouvre sur une journée vide avec « Changes could not be saved
to disk. ». Le dossier reste vide. Au lancement suivant : le même message.

**Pourquoi c'est un défaut.** C'est le symptôme rapporté sur le Dell
(« refusé plusieurs fois, puis accepté, sans effet »), que les axes 0 et 1
n'avaient pu qu'énoncer comme hypothèse. Côté interface, deux écarts :
l'écran montre une journée vide comme si elle avait démarré, et la
bannière ne dit ni que rien n'existe sur le disque ni que la question
reviendra. Le journal ne garde pas l'erreur système (`_logger.warning`
sans l'exception, `app.py:414`) : impossible de savoir après coup si c'est
`EPERM`, `EACCES` ou `ENOSPC`. Les refus répétés, eux, ne posent aucun
problème : un seul `hold`, neuf dialogues successifs, aucun empilement.

**Preuve.**

```python
def test_m3_refused_many_times_then_accepted_with_a_failed_write_loops(startup, ...):
    startup.folder.mkdir()
    startup.application.do_activate()
    for _ in range(3):
        startup.dialog.press("Try Again")
    for _ in range(2):
        startup.dialog.press("Start Empty"); startup.dialog.press("Cancel")
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", refuse)   # PermissionError 1
        startup.dialog.press("Start Empty"); startup.dialog.press("Start Empty")
    (window,) = startup.windows()
    assert window.day_view.banner.get_title() == "Changes could not be saved to disk."
    assert window.app.session.day.tasks == []
    assert list(startup.folder.iterdir()) == []
    ...                                          # next launch
    assert startup.dialog.get_message() == "The data file is missing."
```

```text
dialogs 9 holds 1 releases 1
```

**Contre-vérification.** Rétrogradé en détail. §3.6 décrit ce
comportement : « Un échec de cette écriture relève de la situation 3 »
et « Au démarrage, l'application s'ouvre avec la bannière ». Revenir au
même message au lancement suivant, sans geste réussi entre-temps, en
découle. Restent deux points : la bannière ne dit pas que la question
reviendra, et le journal n'a pas d'errno (recoupe SY10). La reproduction
garde sa valeur : « accepté, sans effet » peut venir d'une écriture
refusée, ce que le journal actuel ne permet pas de distinguer.

**Piste.** Après une confirmation dont l'écriture échoue, le dire dans un
message (avec l'erreur système et le chemin) plutôt que d'ouvrir une
journée vide ; journaliser l'exception complète.

**Effort.** S.

### UI6. Formulaire d'une récurrente supprimée ailleurs : « Save » muet

**Scénario.** Le Dell ouvre « Edit » sur la récurrente « water the
plants ». Le téléphone la supprime. La minuterie fusionne la suppression
et reconstruit la liste derrière le formulaire, qui reste ouvert.
L'utilisateur modifie le texte et clique « Save ». `_gesture` relit : le
fichier n'a pas changé depuis la minuterie, donc pas de refus prévu
(`GestureRefusedError`), mais un `KeyError` brut (`app.py:976-978`) que
`_perform` traite comme un bogue : journalisé, rien d'affiché
(`window.py:505-507`). Le formulaire reste ouvert. Chaque nouveau clic
refait la même chose.

**Pourquoi c'est un défaut.** La spec §3.6 dit qu'une telle exception
« est un bogue » : l'interface aurait dû rendre la commande impossible.
Le commentaire du formulaire (`recurring_form.py:31-35`) suppose que le
`KeyError` est « avalé » proprement ; il l'est, mais en silence et sans
issue. Plus généralement : le toast « This task changed on another
device. » ne sort que si le changement est arrivé depuis la dernière
minuterie, moins de 5 s ; tout widget qui garde un identifiant au-delà
d'une minuterie tombe dans le chemin « bogue ».

**Preuve.**

```python
def test_g3_recurring_form_save_on_a_template_deleted_elsewhere(window, app, ...):
    item = app.add_recurring("water the plants", [0, 1, 2, 3, 4, 5, 6])
    form = RecurringForm(app=app, run_action=window._run_app_action, item=item)
    form.present(window.recurring_view)
    _other(app).delete_recurring(item.id)
    _tick(window)                    # the list behind the form is rebuilt
    form.text_entry.set_text("water the plants twice")
    for _ in range(3):
        form.save_button.emit("clicked"); process_events()
```

```text
toasts [] closed [] errors ['refused business command',
  'refused business command', 'refused business command']
```

Sans minuterie entre la suppression et le premier clic (`test_g3b`) : un
toast, puis le chemin « bogue » au clic suivant.

**Contre-vérification.** Confirmé par test : la minuterie de 5 s tourne
sous le formulaire ouvert, car `editor_open` ne regarde que le menu de
la ligne (`recurring_row.py:77-79`) ; après la fusion, deux « Save »
donnent deux lignes `ERROR refused business command` avec la trace du
`KeyError`, sans toast, et le formulaire reste ouvert. Précision : le
commentaire `recurring_form.py:31-35` dit vrai (le `KeyError` est avalé)
mais il est périmé, il parle encore de la minuterie de 60 s. L'écart réel
est avec §3.6, « Refus métier » : un `KeyError` arrivé là est un bogue.
Nuancé : la suppression faite ailleurs l'emporte, seul le texte tapé dans
le formulaire est perdu.

**Piste.** À la reconstruction de la vue des récurrentes, fermer le
formulaire dont l'élément a disparu en le disant (toast), ou désactiver
« Save » ; même règle pour tout widget qui survit à une relecture.

**Effort.** S.

### UI7. Un clic ailleurs pendant un renommage est perdu

**Scénario.** L'utilisateur renomme A (champ ouvert). Pendant ce temps, le
téléphone écrit : la minuterie est suspendue tant que le renommage est
ouvert, donc le changement attend. L'utilisateur clique « rayer » sur B.
À l'appui, le bouton prend le focus, le champ le perd, le renommage est
validé (`inline_rename.py:52`) : `_gesture` relit, fusionne, et programme
la reconstruction (`_refresh_soon`, au repos de la boucle). Elle passe
avant le relâchement : le bouton enfoncé est détruit, le clic n'existe
plus. A est renommée, B n'est pas rayée.

**Pourquoi c'est un défaut.** Le geste est perdu sans message (l'écran dit
vrai : B n'est pas rayée). Les conditions sont étroites mais naturelles :
plus le renommage dure, plus il est probable qu'un changement attende.

**Preuve.** Vrais clics, avec témoin :

```python
def test_x1_a_real_click_during_a_rename_on_a_changed_file_is_lost(window, app):
    for text in ("A", "B"):
        type_into(window.day_view.entry, text)
    row_a, row_b = _rows(window)
    x, y = _screen_point(window, row_b.strike_button)
    row_a.rename_button.emit("clicked"); process_events()
    row_a.rename_entry.set_text("A renamed")
    _other(app).add("from the other device")
    window._on_reread_tick()                       # skipped: rename open
    _xdo("mousemove", "--sync", str(x), str(y)); _spin(0.2)
    _xdo("mousedown", "1"); _spin(0.15); _xdo("mouseup", "1"); _spin(0.3)
```

```text
after a real click on B's strike button:
  [('A renamed', False), ('B', False), ('from the other device', False)]
control, file unchanged: [('A renamed', False), ('B', True)]
```

**Contre-vérification.** Confirmé avec de vrais événements X, témoin
compris (sans changement ailleurs, B est rayée). Déterministe, pas une
affaire de chance : la relecture est suspendue pendant le renommage, les
changements s'accumulent, et l'appui lui-même déclenche la
reconstruction, dans une idle, avant le relâchement. Second chemin, lu et
non testé : texte inchangé, mais `_catch_up_waiting` posé par la
minuterie de 60 s ; le rattrapage différé (`window.py:275-286`)
reconstruit de la même façon. UI1 et UI7 ont une même cause et un même
remède.

**Piste.** Même remède que UI1 (lignes mises à jour en place) ; à défaut,
ne pas reconstruire tant qu'un bouton de la liste est enfoncé.

**Effort.** S si traité avec UI1.

### UI15. Des décisions de comportement restent dans `ui/`

**Scénario.** Le compagnon Android (`origin/feat/android-companion`) est
une deuxième interface sur le même `core`. Pour se comporter comme le
bureau, il a dû recopier, au lieu de les demander à `App` :

| Décision | Bureau | Compagnon |
|---|---|---|
| Erreur de lecture : quel titre, quel détail | `application.py:133-163`, `171-203` | `companion.py:376-408`, mêmes textes |
| `OSError` à la relecture : avalée, journalisée une fois, sans bannière | `window.py:331-340`, `267-273` | `companion.py:324-330` (« As on the desktop ») |
| « Nouveau jour » : la date affichée a changé | `window.py:523-528` | `companion.py:335-347` |
| Bannière d'échec d'écriture : `write_failed` avant et après | `window.py:512-516` | `companion.py:318`, `333` |

Deux autres décisions n'existent que dans `ui/` : `has_local_data=False`
forcé à la jonction depuis un message (`application.py:213`, cause de
UI2), et le choix `App.open if preview.has_data else App.start_empty`
(`application.py:238`). Les totaux de Statistics sont sommés dans
`statistics_window.py:72-88` (somme simple, §3.14).

**Pourquoi c'est un défaut.** `ARCHITECTURE.md:309-310` : « A graphical
application can be written calling only `App`: no product-behaviour
decision is left to make in `ui/`. » La recopie prouve le contraire.
Ces règles ne sont testées que par `tests/ui`, qui demandent le SDK
(ADR 0002, CLAUDE.md §6) : UI2 et UI3 en sont nés, hors de portée des
tests de `core`. Le chemin A ajoute une dizaine d'états (5.3) : sans
changement, deux machines à états à tenir d'accord à la main.

**Preuve.** Le tableau ci-dessus, lu sur `151a86f` et sur
`origin/feat/android-companion` (`git show
origin/feat/android-companion:android/src/rature_android/companion.py`).
Les textes sont encore identiques ; les sorties diffèrent déjà par choix
(le compagnon n'offre jamais « Start Empty », `companion.py:9-11`).

**Contre-vérification.** Confirmé. Les copies divergent déjà : le
bureau dit « nouveau jour » si la date affichée avance (`window.py:525`,
`>`), le compagnon si elle change (`companion.py:343`, `!=`). Le
sous-agent relève une recopie de plus, le classement des exceptions dans
`perform` (depuis `window.py:485-507`). Atténuation : l'ADR 0010 a
délibérément placé dans la fenêtre la politique « journaliser une fois »
de l'`OSError`.

**Piste.** `core` rend une situation énumérée (panne, sorties permises,
patience, nouveau jour, échec d'écriture) que chaque interface traduit en
textes ; `ui/` ne garde que les mots et les widgets.

**Effort.** M.

## 5. Livrables de l'axe

### 5.1 Messages de panne : texte, choix, effet réel

« Démarrage » : avant toute fenêtre, message sans parent. « Exécution » :
message attaché à la fenêtre, levé par un geste, le retour du focus ou la
minuterie (après 30 s pour un fichier absent ou illisible). Les textes sont
relevés par les tests (`test_m1`, `test_m9`), pas recopiés du code.

| Situation | Texte (titre / détail) | Choix | Effet réel | Écart |
|---|---|---|---|---|
| Démarrage, `data.json` absent | « The data file is missing. » / « No data file was found in this folder: ‹dossier› » | **Try Again** (défaut) | relit (`application.py:165-167`) ; si le fichier revient, la copie privée y est fusionnée et peut être écrite (`app.py:446`, `app.py:700-735`) | aucun |
| | | **Start Empty**, puis « Start from an empty day? » / « Changes made on your other synced devices will come back at their next sync. » [Cancel (défaut, Échap), Start Empty] | relit (`app.py:374-377`) ; toujours absent : journée vide écrite, copie privée remplacée ; devenu illisible : **mis de côté** puis journée vide ; devenu lisible : ouvert tel quel, sans un mot (`test_m4`) | SY2/C6 (en cours) ; **UI4** ; écriture ratée : **UI5** |
| | | **Quit** (Échap) | quitte, rien d'écrit | aucun |
| Démarrage, `data.json` illisible | « The data file cannot be read. » / « It may still be syncing, or it may be damaged: ‹chemin› » | Try Again | relit | « may still be syncing » sans aucune attente automatique (SY4) |
| | | **Set Aside and Start Empty**, puis la même confirmation, bouton « Start Empty » | `set_aside` sous `data.json.‹date›.bak`, journée vide écrite (`app.py:378-383`) | **UI4** : la confirmation et la suite ne disent ni la mise de côté ni le nom |
| | | Quit (Échap) | quitte | aucun |
| Démarrage, dossier choisi injoignable | « Rature cannot reach its data folder. » / « It may have been moved or deleted, or access to it removed: ‹dossier› » | Try Again | relit | pCloud pas prêt ressemble à un dossier perdu (C9) |
| | | **Choose a Folder…** | sélecteur du portail ; dossier avec données : « Use the data in this folder? » ; sans : « Start from an empty day? » + « …wait until its first sync has finished before copying. » puis journée vide écrite (`application.py:217-239`) | « before copying » alors que rien n'est copié (**UI2**) |
| | | Quit (Échap) | quitte | aucun |
| Démarrage, version future | « This file was saved by a newer version of Rature. » / « Opening it could overwrite data. Update Rature to open this file: ‹chemin› » | Quit | quitte | aucun |
| Démarrage, `OSError` (situation 4) | « Rature could not use its data folder. » / « Check that this folder can be read and written, and that the disk is not full: ‹dossier› » | Quit | quitte, exception au journal | aucun |
| Exécution, `data.json` absent | mêmes textes | **Try Again** (défaut, Échap) | `App.try_again` ; le geste n'est pas rejoué | aucun |
| | | **Save This Device's Data**, puis « Save this device's data? » / même détail | relit ; toujours absent : écrit la mémoire ; devenu illisible : **mis de côté** puis mémoire écrite (`app.py:396-406`) | **UI4** (même mécanisme) |
| | | Quit | quitte, la mémoire part avec | voulu (clic volontaire, Échap protège) |
| Exécution, `data.json` illisible | mêmes textes | **Set Aside and Save This Device's Data**, puis « Save this device's data? » | mise de côté, puis mémoire écrite | **UI4** |
| Exécution, dossier injoignable | mêmes textes que le démarrage | Try Again (défaut, Échap) | relit | `EACCES` : pas de message avant un geste ; dossier disparu : message dès la minuterie, sans patience (**UI3**) |
| | | **Choose a Folder…** | fenêtre fermée, **mémoire abandonnée**, dossier vide : journée vide (`application.py:205-239`) | **UI2** |
| Exécution, version future | mêmes textes | Quit | quitte ; un changement resté en mémoire est perdu (`test_m8`) | **UI9** |
| Exécution, `OSError` (mise de côté refusée) | « Rature could not use its data folder. » / même détail | **Close** | relit ; le message de la situation 2 revient | **UI12** |
| Échec d'écriture (situation 3) | bannière « Changes could not be saved to disk. » | aucun bouton | disparaît à la prochaine écriture réussie (`window.py:509-516`) | après « Start Empty » raté, journée vide affichée comme démarrée (**UI5**) |
| Copies de conflit (§3.17) | bannière « Two devices changed the data at the same time. Both versions were kept. » | Open Folder | ouvre le dossier par le portail | jamais montrée sur `~/pCloudDrive` (C8) ; ne dit pas que Rature ne lit jamais ces copies, ni quoi en faire |

**Refuser plusieurs fois puis accepter** (`test_m3`) : chaque refus ouvre
un dialogue neuf, un seul `hold` pour toute la boucle, rien d'écrit avant
la confirmation. L'acceptation finale fait ce que la ligne « Start Empty »
dit, avec trois issues selon l'état du fichier à cet instant : absent
(journée vide, ou UI5 si l'écriture échoue), arrivé à moitié (UI4), arrivé
entier (ouvert sans un mot). Aucun empilement de dialogues trouvé.

**Échap** : « Quit » au démarrage, « Try Again » en cours d'exécution,
« Cancel » sur les confirmations : conforme à §3.6.

### 5.2 Geste en cours et relecture automatique

| Geste en cours | Garde contre la relecture | Résultat | Preuve |
|---|---|---|---|
| Saisie dans un champ d'ajout | aucune ; le champ n'est pas reconstruit | texte gardé ; si l'autre appareil fige la liste, champ insensible et focus perdu (UI10) | `test_g4` |
| Renommage en ligne | minuterie suspendue (`window.py:322-327`), retour du focus différé (`window.py:258-265`) | appliqué par identifiant à la bonne tâche ; élément disparu : refus et toast. Un clic ailleurs pendant le renommage est perdu si le fichier a changé (UI7) | `test_x1`, `test_x2` |
| Menu de ligne ouvert | minuterie suspendue | bonne tâche (le menu appartient à la ligne). À la fermeture, une relecture en attente part sans patience (variante de SY4, `window.py:275-286`, `window.py:299-301`) | tests du dépôt |
| Clic direct dans une ligne (rayer, ←, envoyer au jour) | **aucune** | clic perdu ou appliqué à la voisine, focus clavier déplacé (UI1) | `test_x4`, `test_g1`, `test_g2` |
| Glisser-déposer | minuterie suspendue pendant le glisser (`window.py:318-327`) | cible calculée sur l'écran figé : peut atterrir ailleurs si l'autre appareil a réordonné (UI11). La minuterie de 60 s et le retour du focus ne regardent pas le glisser ; seul un passage du jour pendant le glisser reconstruirait | `test_g6` |
| Formulaire de récurrente (édition) | aucune ; la liste est reconstruite derrière | supprimée ailleurs : « Save » muet, en boucle (UI6) ; modifiée ailleurs : « Save » remplace toute la récurrente (règle de fusion, limite connue) | `test_g3`, `test_g3b` |
| Dialogues Dossier de données et jonction | aucune | rien de mal appliqué : `App.join` relit puis compare l'aperçu (`app.py:822-828`) | lecture du code |
| Message de §3.6 ouvert | minuterie de 5 s suspendue (`window.py:325`) ; celle de 60 s non | un passage du jour peut se faire en mémoire derrière le message ; rien n'est écrit avant la sortie choisie | lecture du code |
| Annulation (Ctrl+Z, bouton) | cible choisie avant la relecture (`app.py:1033-1035`) | entrée sortie du journal ailleurs : refus, jamais une autre suppression | tests du dépôt (`core`) |
| Geste refusé | sans objet | le toast ne sort que si le changement date de moins d'une minuterie ; au-delà, les lignes ont déjà été reconstruites, sauf un widget qui survit (UI6) | `test_g3` contre `test_g3b` |
| Geste fait deux fois | GTK n'exécute qu'un gestionnaire à la fois, aucune boucle imbriquée (dialogues asynchrones) | jamais observé ni trouvé dans le code : `InlineRename.commit` remet `_editing` à faux avant d'appeler (`inline_rename.py:68-79`) ; Entrée et Maj+Entrée séparés (`day_view.py:118-130`). L'issue #248 (même tâche ajoutée deux fois après un échec d'écriture) est un autre mécanisme | lecture du code |

Bilan : la relecture n'écrase aucun geste (un geste relit avant d'écrire,
SY8 mis à part), et n'applique jamais un geste à un autre élément que
celui qu'il vise **dans le code**. Le défaut est en amont du code : ce que
l'utilisateur vise à l'écran peut changer sous lui (UI1, UI7, UI11).

### 5.3 Ce que le chemin A demandera à l'interface

Hypothèse de départ (axe 0, chemin A, à confirmer par l'essai de
VertOurs) : une copie locale fait foi ; Rature lit et écrit le fichier de
pCloud par son API, en tâche de fond. Aucune maquette ici, seulement les
états que l'interface devra distinguer et dire.

**États à afficher.** « Bloquant » veut dire un message qui arrête tout ;
tous les autres laissent travailler sur la copie locale.

| État | Quand | Ce que l'interface doit dire | Bloquant ? | Remplace aujourd'hui |
|---|---|---|---|---|
| Jamais connecté | premier lancement, aucun jeton | « Connect to pCloud » ou « Use on this device only » | oui, une fois | dossier par défaut implicite, « Data Folder… » |
| Connexion en cours | navigateur ouvert pour l'autorisation | attente, avec « Cancel » | oui, le temps de la connexion | sans équivalent |
| Premier téléchargement | appareil neuf, copie locale vide | « Getting your data from pCloud… » ; **ne jamais montrer une journée vide** pendant ce temps | oui, court | « The data file is missing. » + « Start Empty » (cause de l'incident du Dell, SY4/C5) |
| À jour | dernière lecture et dernier envoi réussis | rien, ou l'heure du dernier échange dans un menu | non | rien |
| Envoi en attente | un geste écrit en local, pas encore envoyé | indice discret (nombre de changements, ou icône) ; disparaît à l'envoi | non | sans équivalent (C2 : sur `~/pCloudDrive`, rien ne le montre) |
| Hors ligne | réseau absent ou pCloud injoignable | « Offline. Changes are kept on this device and sent later. » | non | « Rature cannot reach its data folder. » bloquant (UI2, UI3) |
| Fichier absent dans pCloud | supprimé ou jamais envoyé | le recréer depuis la copie locale, et le dire après coup (Keepass2Android, C7) | non | « The data file is missing. » + « Start Empty » |
| Fichier illisible dans pCloud | envoi coupé, autre outil | garder la copie locale, mettre le distant de côté, le dire | non, sauf si la copie locale manque aussi | « The data file cannot be read. » + « Set Aside and… » |
| Version plus récente dans pCloud | autre appareil mis à jour | « Update Rature » ; envois suspendus, la copie locale reste utilisable | à trancher (question 3) | situation 1, « Quit » seul (UI9) |
| Connexion expirée ou retirée | jeton refusé par l'API | « Reconnect to pCloud » ; changements gardés | non | sans équivalent |
| Envoi refusé | quota plein, erreur serveur | « Changes could not be sent to pCloud » ; nouvel essai plus tard | non | bannière « Changes could not be saved to disk. » (sens différent) |
| Écriture locale ratée | disque plein, droits | « Changes could not be saved on this device. » | non (bannière actuelle) | bannière actuelle, inchangée |
| Fusion faite | un autre appareil a écrit | rien (les lignes changent) ; ne pas reconstruire sous le pointeur (UI1) | non | relecture de 5 s |
| Horloge douteuse | date du fichier très en avance (SY3) | « This device's clock looks wrong » avant de fusionner | à trancher | une ligne `WARNING` au journal |
| Déconnexion volontaire | « Sign out » | ce qui reste sur l'appareil, ce qui reste dans pCloud | confirmation | « Choose a Folder… », jonction |

**Ce qui resservira.**

- La bannière unique et sa fonction de priorité (`window.py:565-589`) :
  « hors ligne », « envoi en attente » et « reconnecter » sont des
  bannières de plus dans la même file, pas des fenêtres
- L'enrobage unique `_perform` (`window.py:475-537`) : le seul endroit qui
  traduit une erreur de `core` en état affiché
- Le toast « This task changed on another device. » et
  `GestureRefusedError`
- Les gardes « menu ouvert, renommage, glisser » de la minuterie, et
  `take_reloaded` : une fusion venue de l'API reconstruira par le même
  chemin
- Les dialogues de jonction (`data_folder.py`), pour « ce compte pCloud a
  déjà des données : les prendre ou envoyer les miennes »

**Ce qui deviendra inutile.**

- Le message « cannot reach » et son « Choose a Folder… », la clé
  GSettings `data-folder`, le portail de documents, `examine_folder`,
  `confirm_folder` (sauf mode « sur cet appareil seulement »)
- La bannière des copies de conflit : l'API n'en crée pas
- « Start Empty » et « Save This Device's Data » : la copie locale fait
  foi, il n'y a plus rien à recommencer à vide
- Les 30 s de patience pour un fichier « à moitié livré » : un
  téléchargement par API rend un contenu entier ou une erreur

**Ce qui gênera.**

- **Les lectures et écritures sont faites dans les gestionnaires GLib**,
  sur le fil de l'interface (minuterie, retour du focus, chaque geste). Un
  appel réseau à cet endroit gèlerait la fenêtre le temps de la requête
  (point 4). Il faudra un échange en tâche de fond qui rend la main par
  `GLib.idle_add`, et `App` devra séparer « écrire la copie locale »
  (synchrone, rapide) de « envoyer » (asynchrone)
- **Le modèle « message bloquant »** de §3.6 suppose que le fichier
  partagé fait foi. Avec la copie locale qui fait foi, presque tous ces
  messages deviennent des états non bloquants : c'est une refonte de §3.6,
  pas un changement de textes
- **La correspondance « erreur, message, sortie » vit dans `ui/`**, deux
  fois : `application.py:133-163` pour le bureau,
  `companion.py:382-406` sur la branche Android (mêmes textes, logique
  recopiée). Le chemin A ajoute une dizaine d'états ; les décrire une
  fois dans `core` (un état énuméré que chaque interface affiche) évitera
  deux machines à états qui divergent
- **La reconstruction complète des lignes** (UI1) : avec des échanges plus
  fréquents en tâche de fond, elle tomberait plus souvent sous le
  pointeur

### 5.4 Coût sur le fil principal et sources GLib (point 4)

**Conditions.** Xeon 2,3 GHz, 4 cœurs, Xvfb (rendu logiciel), disque
local du conteneur, pas FUSE. Ordres de grandeur, pas les chiffres du PC
de VertOurs. Médianes, sauf mention.

**Jeu de données.** Un an simulé par `App` et une horloge (test p1) :
365 jours, 8 à 14 ajouts par jour, 6 à 10 rayées, une suppression, un
renvoi à la réserve, 0 à 3 pour demain, 15 récurrentes, réserve taillée
chaque jour entre 80 et 150 éléments. Résultat : `data.json` de 112 Ko,
364 archives (3,1 Mo), 17 tâches du jour, 101 en réserve, 610 traces
`removed`. **Cas extrême** : la même génération sans tailler la réserve
donne 2630 éléments en réserve et un `data.json` de 603 Ko, car la bascule
renvoie chaque soir les tâches non faites dans la réserve. Taille réelle
de la réserve de VertOurs : inconnue (question 5).

| Opération | Gestionnaire | Réaliste | Réserve de 2630 |
|---|---|---|---|
| Minuterie de 5 s, fichier inchangé | `_on_reread_tick` | 0,4 à 0,7 ms | 4,5 ms |
| dont `App.poll` (lecture entière, SHA-256, 2 parcours de dossier) | | 0,25 ms | 0,7 ms |
| Minuterie de 5 s, fichier changé ailleurs (fusion, 4 vues reconstruites) | `_on_reread_tick` puis idle | 107 ms (max 154) | 1 554 ms (max 2 828) |
| dont `App.poll` (lecture, fusion, sans écriture) | | 17 ms | 119 ms |
| `_refresh_all` (4 vues) | idle de `_refresh_soon` | 60 à 88 ms | 1 330 ms |
| vue Réserve seule | | 57 ms (101 lignes) | 1 023 ms (2630 lignes) |
| vue Jour seule | | 30 ms | 36 ms |
| Rayer une tâche (relecture, écriture, vue Jour) | clic | 33 ms | 42 ms |
| Un geste, côté `core` seul | | 7,5 ms | 19 ms |
| Ouvrir Statistics (lit les 364 archives) | action du menu | 190 à 220 ms | 200 à 300 ms |
| Statistics, mise à jour à chaque jour archivé | `_refresh_archive_windows` | 87 à 110 ms | 110 à 120 ms |
| Ouvrir Archives | action du menu | 245 ms | 315 à 450 ms |
| Une frappe dans la recherche des archives (après le délai de 150 ms de `GtkSearchEntry`) | `search-changed` | 115 à 150 ms, cache ou non | 155 à 190 ms |
| Copier les 364 archives à la jonction | réponse du dialogue | 88 ms | 159 ms |

**Appels système** (test p3, compteurs sur `os` et `storage`) :

- Tick, fichier inchangé : 1 lecture entière de `data.json`, 2 `scandir`
  (dossier et `archive/`, pour les copies de conflit), aucune écriture
- Un geste : 1 lecture, 2 remplacements atomiques (`data.json` dans le
  dossier de données, copie privée dans `$XDG_STATE_HOME`), 4 `fsync`
  dont 2 sur le dossier de données (fichier, puis dossier), 4 `scandir`
- Premier geste d'un jour : l'archive en plus, soit 3 remplacements et
  6 `fsync`

**Lecture.** La minuterie de 5 s coûte moins d'une milliseconde tant que
le fichier ne change pas : elle n'est pas un problème. Le coût vient de
la reconstruction complète des lignes, proportionnelle à leur nombre
(environ 0,5 ms par ligne de réserve). Au volume réaliste, chaque
changement venu de l'autre appareil gèle la fenêtre une centaine de
millisecondes ; avec une réserve qui grossit sans être taillée, plus
d'une seconde (UI14). Même piste que UI1 : mettre à jour les lignes en
place, par identifiant. La recherche des archives coûte autant en cache
qu'au premier passage : c'est la reconstruction des résultats, pas la
lecture des fichiers.

**Sources GLib à la fermeture** (test p6, intervalles ramenés à 1 s) :

- Les quatre sources sont gardées (`_timer_id`, `_reread_id`,
  `_refresh_source_id`, `_catch_up_source_id`) et retirées dans
  `_on_destroy` (`window.py:233-241`). Mais « destroy » n'arrive pas :
  non émis après `close()`, ni 2,5 s plus tard, comme le dit le
  commentaire de `window.py:288-293`
- Le vrai mécanisme est `_left_application` : chaque minuterie s'arrête
  à son tick suivant. Mesuré : après `close()`, les deux identifiants
  passent à 0, les sources disparaissent du contexte, et l'ancien `App`
  ne reçoit aucun appel à `poll` ni à `ensure_day`
- Le seul cas où cela compte : « Choose a Folder… » depuis un message de
  §3.6, qui ferme les fenêtres et garde le processus
  (`application.py:226-235`). À la fermeture ordinaire, le processus se
  termine
- Une idle de `_refresh_soon` en attente au moment du `close()` s'exécute
  après : elle reconstruit les lignes d'une fenêtre fermée, sans effet
  visible. Si cette reconstruction validait un renommage resté en attente
  et que la lecture échouait, `_perform` lèverait `AttributeError`
  (UI13). Sortie du test :

```
after close: get_application=None, destroy emitted=False, idle pending=True
after 2.5 s: timer_id=0 reread_id=0 timer source=None reread source=None calls into App={'poll': 0, 'ensure_day': 0} destroy emitted=False
_perform on the closed window, read failure: AttributeError: 'NoneType' object has no attribute 'report_read_failure'
```

**Rien de bloquant dans un gestionnaire ?** Aucune boucle imbriquée,
aucune attente, aucun fil d'exécution dans `ui/` (recherche de `sleep`,
`iteration(`, `MainLoop`, `.run(`, `Thread`, `wait(` : rien). En
revanche, **toutes les entrées-sorties sont synchrones, dans des
gestionnaires GLib** : minuterie de 5 s, retour du focus (`catch_up`),
chaque geste, ouverture de Statistics et d'Archives, recherche, copie des
archives à la jonction. Sur disque local, aucune ne dépasse 250 ms au
volume réaliste. Sur `~/pCloudDrive` (FUSE), **à vérifier** : une lecture
d'un fichier que pCloud n'a pas encore en cache, ou un `fsync` qui
attendrait l'envoi, gèlerait la fenêtre le temps de l'opération ; la
première ouverture de Statistics lirait 364 fichiers par ce chemin. Pour
le chemin A, ces chiffres disent que la copie locale est assez rapide
pour rester synchrone, et que seul l'échange avec l'API doit sortir du fil
principal (5.3, « Ce qui gênera »).

Cœur du test jetable (p2 à p4) :

```python
app = App.open(folder, clock=clock)
med, worst = _ms(app.poll, 200)                     # tick, fichier inchangé
for _ in range(15):                                 # tick, fichier changé
    App.open(folder, clock=clock).add("other device")
    now[0] += timedelta(seconds=1)
    t0 = time.perf_counter()
    window._on_reread_tick(); process_events()
    ticks.append((time.perf_counter() - t0) * 1000)
med, worst = _ms(lambda: (window._refresh_all(), process_events()), 20)
```

### 5.5 Logique dans `ui/` et API dépréciées (point 5)

**Logique métier dans `ui/`.** Voir UI15. Ce qui reste dans `ui/` et
relève bien de l'interface : la cible d'un dépôt (`reorder.py`), le
maintien de la place et du focus (`list_helpers.py`), le bouton « Save »
grisé sans texte ni jour (`recurring_form.py:111-114`, que `core` refuse
aussi), le nettoyage des espaces avant d'envoyer un texte (`core` le
refait). La priorité de la bannière (`window.py:565-589`) est une règle
de §3.6, mais d'affichage : acceptable dans `ui/`, à condition que les
états qu'elle lit viennent de `core` (aujourd'hui, deux sur trois sont
calculés dans la fenêtre : `_write_failure_active`, `_new_day_pending`).

**API dépréciées.** Méthode : les attributs `deprecated` des GIR de
conda-forge (GTK 4.24.2, libadwaita 1.10, GLib 2.90) confrontés à chaque
classe, propriété et signal des 17 fichiers `.ui` (héritage compris), et
à chaque `Gtk.`, `Adw.`, `Gdk.`, `Gio.`, `GLib.` et nom de méthode du
Python de `ui/`. Script recopié ci-dessous.

- **`.ui`** : rien de déprécié. `RatureEditableRow` est une classe Python
  (`editable_row.py:34`, un `Gtk.ListBoxRow`), sa propriété `child` est
  celle de `GtkListBoxRow`
- **Python** : une seule classe dépréciée nommée, `Gtk.StyleContext`
  (dépréciée en 4.10), pour `Gtk.StyleContext.add_provider_for_display`
  (`application.py:61`). Cette fonction n'est **pas** marquée dépréciée
  dans le GIR et GTK 4 n'offre pas d'autre moyen de charger une feuille de
  style globale : écarté (section 9)
- Les 40 noms de méthode qui recoupent une méthode dépréciée ailleurs
  (`set_title`, `append`, `set_heading`…) ont été triés à la main : tous
  appelés sur une classe où ils ne le sont pas (`Adw.AlertDialog` et non
  `Adw.MessageDialog`, `Gtk.Button.set_icon_name` et non
  `Adw.ActionRow`, `Gtk.Adjustment.get_value`…). Ni `Adw.MessageDialog`
  ni `Gtk.UriLauncher` (CLAUDE.md §9) ne sont utilisés
- **À l'exécution** : la suite `tests/ui` avec `G_ENABLE_DIAGNOSTIC=1`,
  sans capture et avec `-W always::DeprecationWarning`, n'affiche aucun
  avertissement de dépréciation. Mais un témoin qui crée un `Gtk.InfoBar`
  (déprécié) n'en affiche pas non plus : ce contrôle ne prouve rien ici.
  Seul avertissement vu : `gdk_frame_timings_submitted() called on
  submitted frame`, propre au moteur X11 sous Xvfb (écarté)
- Les versions du SDK 51 diffèrent de celles de conda-forge : à refaire
  une fois dans le SDK (checklist manuelle)

Cœur du script (`check.py`, hors dépôt) :

```python
for cl in ns_el.findall(f"{C}class"):          # Gtk-4.0, Adw-1, Gdk, Gio, GLib
    info = {"dep": cl.get("deprecated") == "1", "parent": cl.get("parent"),
            "props": {p.get("name"): p.get("deprecated") == "1"
                      for p in cl.findall(f"{C}property")}, ...}
for ui in (REPO / "data/ui").glob("*.ui"):     # chaque <object>, <property>,
    walk(ET.parse(ui).getroot(), None)         # <signal>, en remontant l'héritage
for ref in re.findall(r"\b(Gtk|Adw|Gdk|Gio|GLib)\.(\w+)", code): ...
for meth in re.findall(r"\.(\w+)\(", code): ...   # recoupements triés à la main
```

## 6. Points forts

- **Un seul point de traduction des erreurs** : `_perform`
  (`window.py:475-537`) attrape tout ce que `core` lève pendant un geste
  et le change en état affiché. Aucun gestionnaire ne contourne ce chemin
- **Une seule bannière**, recalculée à chaque appel avec une priorité
  claire (`window.py:565-589`) : jamais deux messages empilés
- **Les gardes de la minuterie** (menu ouvert, renommage, glisser,
  message affiché) et le rattrapage différé après la fermeture d'un menu
  (`_catch_up_waiting`, idle) : la leçon du retrait de l'ADR 0007 est
  appliquée
- **Les gestes visent un identifiant, pas une position** : dans le
  tableau 5.2, aucun geste n'est appliqué deux fois ni à une autre tâche
  que celle visée côté `core` ; les défauts sont dans la reconstruction
  de l'écran (UI1, UI7, UI11), pas dans les données
- **Un geste refusé le dit** : `GestureRefusedError` donne un toast au
  lieu d'appliquer à l'aveugle (sauf UI6)
- **Rien de bloquant** : aucune boucle imbriquée, aucune attente, aucun
  fil ; tous les dialogues sont asynchrones. Un seul `hold()` pour toute
  la suite de dialogues, relâché au bon moment (m3)
- **Échap n'écrit jamais** : Quit au démarrage, Try Again en cours
  d'exécution, réponse de fermeture inoffensive dans les dialogues du
  dossier
- **Les sources GLib sont suivies** et les minuteries s'arrêtent d'elles-
  mêmes quand la fenêtre quitte l'application (p6)
- **La relecture d'un fichier inchangé coûte moins d'une milliseconde**
  (5.4) : la minuterie de 5 s est soutenable
- **Aucune API dépréciée** dans les `.ui` ni dans le Python (5.5) ;
  `tests/ui` : 120 tests en 9 s, messages et relecture compris

## 7. Questions pour VertOurs

1. **Ergonomie des messages de panne.** Les refondre maintenant (sur la
   synchro par dossier) ou attendre l'essai du chemin A, où presque tous
   deviennent des états non bloquants (5.3) ? Recommandation : corriger
   seulement les écarts texte et effet (UI2 et UI4 ; UI3 et UI5 suivent §3.6) maintenant, refondre
   avec le chemin A
2. **« Choose a Folder… » en cours d'exécution** (UI2) : copier les
   données de cet appareil dans le dossier choisi, comme la jonction
   depuis le menu, ou abandonner la mémoire comme aujourd'hui (et alors le
   dire dans le texte) ?
3. **Chemin A, version plus récente dans pCloud** : bloquer comme
   aujourd'hui (Quit seul, UI9), ou laisser travailler sur la copie
   locale avec les envois suspendus ?
4. **Clic perdu pendant une relecture** (UI1, UI7) : déjà vécu sur le vrai
   bureau ? Ma preuve est faite sous X11 et Xvfb ; Wayland peut se
   comporter autrement
5. **Taille de la réserve en usage réel** (5.4) : au-delà de quelques
   centaines d'éléments, chaque changement venu d'ailleurs gèle la
   fenêtre plus d'une seconde (UI14)
6. **UI15** : d'accord pour que `core` rende une « situation » énumérée
   (sans textes) pour les pannes et les bannières, avant d'ajouter les
   états du chemin A ?
7. **Horloge douteuse** (5.3, SY3) : dans le chemin A, message bloquant
   avant la fusion, ou simple avertissement ?
8. **`Ctrl+Z` dans le champ d'ajout** (UI17) : voulu ? La spec §3.11 n'a
   pas été lue (consigne de la revue)
9. **Dossier choisi qui disparaît** (UI3) : étendre les 30 s de patience,
   aujourd'hui réservées au fichier (ADR 0010), au dossier choisi, et
   garder le silence sur une erreur de droits pendant l'exécution comme
   le veut §3.6 ? Avec pCloud Drive, c'est la panne la plus courante

## 8. Vu en passant, hors axe

- `core/app.py:1033-1035` : `undo_last_deletion` choisit sa cible avant
  la relecture. Effet si l'autre appareil a touché la même tâche : non
  creusé (axe synchro)
- 13 échecs de `tests/static/test_translations.py` dans un venv sans
  `msgfmt` : environnement, pas défaut. Un `pytest.importorskip` ou un
  `skipif(shutil.which("msgfmt") is None)` rendrait la suite lisible
  hors CI (piste, non vérifiée)
- `storage.has_conflict_copies` parcourt aussi `archive/` à chaque lecture
  (2 `scandir` par tick) : 0,2 ms en local, à mesurer sur
  `~/pCloudDrive`
- ROADMAP, chantier 10 : « La relecture automatique n'attend pas les
  dialogues ». UI6 en est une conséquence concrète ; la note de la
  ROADMAP ne dit pas que le refus devient muet
- Issue #248 (une tâche dont l'écriture a échoué reste dans le champ et
  peut être ajoutée deux fois) : seul cas connu de geste fait deux fois,
  déjà suivi, non refait ici

## 9. Constats écartés

- **`Gtk.StyleContext.add_provider_for_display` déprécié** : la classe
  l'est, la fonction non (GIR), et GTK 4 n'a pas d'autre moyen
- **Avertissement `gdk_frame_timings_submitted()`** : propre au moteur
  X11 sous Xvfb
- **Contrôle `G_ENABLE_DIAGNOSTIC=1`** : non concluant (le témoin
  `Gtk.InfoBar` ne déclenche rien non plus), remplacé par la lecture des
  GIR
- **« La relecture écrase un geste en cours »** : non reproduit. Le geste
  relit avant d'appliquer, par identifiant (SY8 mis à part, axe 1)
- **« Un geste est fait deux fois »** : non reproduit (hors #248)
- **« Les sources GLib survivent à la fermeture »** : réfuté (p6)
- **« Statistics recalcule tout à chaque relecture »** : réfuté, une fois
  par jour archivé seulement
- **« La recherche des archives relit les fichiers à chaque frappe »** :
  réfuté, cache dès la première frappe ; le coût est la reconstruction
  des résultats
- **Premier essai de clic réel sans effet (x3)** : expliqué par x4
  (pointeur immobile), fondu dans UI1
- **UI2 « à corriger »** (mon premier classement) : abandonné. La
  contre-vérification prouve la perte quand l'ancien dossier n'existe
  plus ; relevé en bloquant
- **UI3 « panne muette » comme défaut de code** : la moitié « droits »
  est conforme à §3.6 et à l'ADR 0010 ; gardé en détail
- **UI5 « à corriger »** : comportement décrit par §3.6 (situation 3) ;
  gardé en détail pour la bannière et le journal
- **UI1 « tombe sur la voisine » comme effet de la reconstruction** :
  c'est le décalage de toute mise à jour en direct ; seuls le clic perdu
  et le focus déplacé tiennent à la reconstruction
- **UI6 « le commentaire dit le contraire »** : il dit vrai (le
  `KeyError` est avalé), il est seulement périmé (minuterie de 60 s)

## 10. Checklist de test manuel

Sur un dossier de test, jamais sur `~/.local/share/rature` ni
`~/.var/app/` sans sauvegarde.

- [ ] Rendu des messages de §3.6 et des dialogues du dossier (UI16) :
      boutons, bouton destructif, Échap, Entrée
- [ ] Deux appareils sur le vrai bureau (Wayland) : écrire sur l'autre,
      cliquer sur une tâche au moment de la relecture (UI1). Clic perdu ?
      voisine rayée ? focus déplacé ?
- [ ] Renommage ouvert, changement sur l'autre appareil, clic sur le
      bouton d'une autre ligne (UI7)
- [ ] pCloud Drive arrêté pendant l'exécution, puis `chmod 000` sur un
      dossier de test choisi (UI3) : quel message, au bout de combien de
      temps ?
- [ ] « Choose a Folder… » depuis le message « cannot reach », en cours
      d'exécution (UI2) : ce qui est proposé, où vont les données
- [ ] Dossier de test en lecture seule, fichier absent, « Start Empty »
      (UI5) : ce qui s'affiche, ce qui revient au lancement suivant
- [ ] Formulaire de récurrente ouvert, la supprimer sur l'autre appareil,
      attendre 5 s, « Save » (UI6)
- [ ] `Ctrl+Z` en tapant dans le champ d'ajout juste après une
      suppression (UI17)
- [ ] Sur `~/pCloudDrive` : temps d'ouverture de Statistics et
      d'Archives, latence d'un geste, ressenti à chaque relecture (5.4)
- [ ] `build-aux/ui-tests.sh` dans le SDK GNOME 51, et revérifier les
      dépréciations avec ses GIR (écart 1.1)
