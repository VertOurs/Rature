# Revue de code, axe 8 : accessibilité, traductions et intégration GNOME

## 1. En-tête

- Axe : 8 sur 8, accessibilité, traductions et intégration GNOME
- Date : 11 décembre 2026
- Commit : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (`main`, correctifs #259 et #260 compris)
- Fichiers lus : les 17 `data/ui/*.ui`, `data/*.desktop.in`, `data/*.metainfo.xml.in`,
  `data/*.gschema.xml`, `data/style.css`, `data/icons/`, `po/` (`LINGUAS`, `POTFILES.in`,
  `meson.build`, six catalogues contrôlés par outil), `src/rature/i18n.py`,
  `src/rature.in`, `src/rature/core/dates.py`, `src/rature/ui/*.py` (lignes, vues,
  fenêtres, raccourcis, focus), `tests/static/test_i18n.py`, `test_translations.py`,
  `test_focus_kept_on_add.py`, `test_ui_wiring.py` (noms accessibles). Documents :
  `CLAUDE.md`, `CONTRIBUTING.md` (Interface, Translations), `STATE.md` (Avancement),
  `ROADMAP.md` (par mots-clés), `MODE-AUTONOME.md` (§2 et §5).
- Références : la page GTK « Accessibility » lue dans son source
  (`docs/reference/gtk/section-accessibility.md`, miroir GitHub de GTK). La page HIG
  « Accessibility » n'a pas pu être lue (`developer.gnome.org` refusé par le réseau de la
  session, pas de miroir trouvé) : aucune citation HIG ici, seulement des renvois.
- Issues ouvertes (`gh api`) : #249, #248, #245, #242, aucune sur cet axe.
- Contrôles de référence (venv, groupe `dev`) :
  - `ruff check .` : passe
  - `ruff format --check .` : passe (131 fichiers)
  - `mypy` : passe (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1370 passés, 8 ignorés (droits, sous root), couverture 100 %
- Outils ajoutés au conteneur (apt) : `gettext` 0.21, `appstream` 1.0.2,
  `desktop-file-utils`, GTK 4.14.5, libadwaita 1.5, PyGObject (Python 3.12 système),
  `at-spi2-core`, `pyatspi`, Xvfb, `xdotool`, locales `fr_FR de_DE es_ES pt_BR ru_RU eo
  it_IT en_GB en_US`.
- **Bancs jetables** (dans `tests/revue_jetable/`, supprimés en fin de revue, code utile
  recopié ci-dessous) : la vraie `RatureWindow`, les fenêtres Archives et Statistiques et
  le formulaire des récurrentes, affichés sous Xvfb ; arbre d'accessibilité lu par
  `pyatspi` depuis un autre processus ; vraies touches Tab envoyées par `xdotool`.
  Limites : GTK 4.14.5 et libadwaita 1.5, pas le runtime GNOME 51 ; le constructeur de
  `shortcuts.ui` (libadwaita 1.8) est simulé ; polices du conteneur. Chaque mécanisme
  invoqué a été relu dans le code de GTK et libadwaita `main` : même logique.

## 2. Verdict

Traductions et intégration solides (catalogues complets, validateurs verts, boutons à icône
nommés) ; l'accessibilité clavier et lecteur d'écran a des trous réels, aucun bloquant.
Les trois plus graves : **AC1**, au clavier, Tab dans la barre latérale change de vue et
n'atteint jamais le champ d'ajout ; **AC6**, colonnes des Statistiques décalées dans toutes
les langues (chiffres sous la mauvaise colonne en allemand) ; **AC2**, l'état « rayé »
n'est annoncé par aucun état ni nom. Dix constats « à corriger », tous d'effort S ou M.

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| AC1 | À corriger | Prouvé | `data/ui/window.ui:61`, `src/rature/ui/window.py:688` | Au clavier, chaque Tab dans la barre latérale sélectionne la ligne suivante et change de vue ; Tab n'atteint jamais le champ « Add a task… » | Non |
| AC2 | À corriger | Prouvé (arbre), probable (parole d'Orca) | `src/rature/ui/task_row.py:68`, `archive_task_row.py:34` | L'état « rayé » n'est porté que par un attribut de mise en forme du texte : aucun état, nom ni description ; à la navigation, rayée et non rayée s'annoncent pareil | Non |
| AC3 | À corriger | Prouvé (arbre), à vérifier (parole d'Orca) | `src/rature/ui/editable_row.py:34`, `archive_task_row.py:21`, `statistics_row.py:16` | Lignes personnalisées sans nom accessible : « Strike through », « More options »… ne disent jamais quelle tâche | Non |
| AC4 | À corriger | Prouvé | `data/ui/day_view.ui:58`, `tomorrow_view.ui:16`, `reserve_view.ui:14`, `recurring_form.ui:45`, `archives_window.ui:21` | Les cinq champs de saisie n'ont pas de nom accessible, seulement un texte indicatif | Non |
| AC5 | À corriger | Prouvé | `src/rature/ui/editable_row.py:198` | Réordonner les tâches (Jour, Demain, Réserve) n'est possible qu'au glisser-déposer : aucun chemin clavier | Non |
| AC6 | À corriger | Prouvé | `data/ui/statistics_window.ui:43`, `statistics_row.ui:24` | Colonnes des Statistiques décalées : 65 px en allemand (chiffres sous la mauvaise colonne), 30 px en français, 24 px en anglais | Non |
| AC7 | À corriger | Prouvé | `data/ui/statistics_window.ui:43`, `statistics_row.ui:17` | Tableau des Statistiques : chiffres sans en-tête associé pour un lecteur d'écran | Non |
| AC8 | À corriger | Prouvé | `src/rature/i18n.py:53`, `src/rature.in:50` | Langue sans catalogue (italien…) : interface anglaise, dates et jours dans la langue du bureau ; `LANGUAGE=en_GB:fr` : l'inverse | ROADMAP chantier 4 (cohérence de langue), cas non couvert |
| AC9 | À corriger | Prouvé | `data/ui/recurring_form.ui:7`, `:51` | Formulaire des récurrentes : dialogue sans titre accessible, « Days » relié à aucun des sept boutons | Non |
| AC10 | À corriger | Prouvé | `src/rature/ui/application.py:473`, `window.py:705` | Quitter par Ctrl+Q n'enregistre pas la taille de la fenêtre (la croix, si) | Non |

## 4. Fiches

### AC1 : Tab dans la barre latérale change de vue, le champ du jour est hors d'atteinte

- **Scénario** : lancer Rature. GTK donne le focus au premier widget focalisable, la ligne
  « Day » de la barre latérale. Pour taper une tâche, on presse Tab : 1er Tab, la vue
  Demain s'affiche ; 2e, Réserve ; 3e, Récurrentes ; ensuite le focus tourne dans
  Récurrentes (« Add a recurring task », la liste, « Main menu », la ligne Recurring) sans
  fin. Le champ « Add a task… » n'est atteignable que par Shift+Tab ×2 depuis le
  lancement, ou par Ctrl+1 puis onze Tab (vu par la contre-vérification), ce que rien
  n'indique.
- **Pourquoi c'est un défaut** : dans une `GtkListBox` en sélection simple, poser le focus
  clavier sur une ligne la sélectionne (`gtk_list_box_row_focus` →
  `gtk_list_box_row_set_focus` → `gtk_list_box_update_selection`, GTK `main` comme
  4.14.5), et Tab va de ligne en ligne (`GtkListBox:tab-behavior`, défaut
  `GTK_LIST_TAB_ALL`, propriété « Since: 4.18 »). `window.py:688` change de page sur
  `row-selected`. Le premier geste de la méthode, dicter une tâche, n'a donc pas de chemin
  clavier naturel, et parcourir la fenêtre au clavier déplace l'utilisateur de vue.
- **Preuve** (`focus_probe.py`, vraies touches via `xdotool`) :

  ```text
  initial focus: ListBoxRow '' | shown view: Day
     1 ListBoxRow ''                 | shown view: Tomorrow
     2 ListBoxRow ''                 | shown view: Reserve
     3 ListBoxRow ''                 | shown view: Recurring
     4 Button 'Add a recurring task' | shown view: Recurring
     5 ScrolledWindow ''             | shown view: Recurring
     6 ToggleButton ''               | shown view: Recurring   (Main menu)
     7 ListBoxRow ''                 | shown view: Recurring   (puis 4 à 7 en boucle)
  Tab presses done: 12, Day entry reached: False
  (MODE=shift) shift+Tab 1: Main menu | shift+Tab 2: DAY ENTRY
  ```

  Code utile :

  ```python
  def press(key):
      subprocess.Popen(["xdotool", "key", key])
      spin(0.15)


  subprocess.Popen(["xdotool", "search", "--name", "FocusProbe", "windowfocus"])
  for n in range(1, 13):
      press("Tab")
      print(describe(win.get_focus()), win.split_view.get_content().get_title())
  ```

- **Piste** : que Tab quitte la barre latérale en une fois (`tab-behavior` de
  `GtkListBox`, GTK 4.18 ou plus : présence dans le runtime 51 à vérifier) et que les
  flèches seules changent de vue ; décider du focus initial (question Q3).
- **Effort** : S.

### AC2 : l'état « rayé » n'est annoncé par aucun état ni nom

- **Scénario** : ouvrir les Archives sur un jour qui contient une tâche rayée et une tâche
  non rayée ; parcourir la liste avec Orca.
- **Pourquoi c'est un défaut** : rayer est le geste central de l'application. L'état n'est
  porté que par la classe `rature-struck` (`text-decoration-line: line-through`). GTK la
  traduit en attribut de texte (`strikethrough:true`, exposé par l'interface texte
  d'AT-SPI : vu par la contre-vérification), qu'un lecteur d'écran ne lit qu'à la demande
  ou selon réglage : à la navigation normale, rayée et non rayée s'annoncent pareil
  (probable, à écouter). Dans la vue Jour, l'état se devine aussi par l'étiquette du
  bouton voisin (« Undo the strike » au lieu de « Strike through ») ; dans les Archives
  (aucun bouton, §3.5), il ne reste que l'attribut. Les deux blocs (rayées, actives) sont
  deux `GtkListBox` sans nom.
- **Preuve** (banc AT-SPI, Archives puis Jour) :

  ```text
  list | name=''
    list item | name=''
      label | name='1'
      label | name='Archived task'        <- rayée
  list | name=''
    list item | name=''
      label | name='2'
      label | name='Archived open task'   <- non rayée : même arbre, aucun état
  ...
  list item | name=''
    label | name='Buy bread'              <- rayée ; seul indice, le bouton suivant
    push button | name='Undo the strike'
  ```

  Aucun état `checked`, aucune description, aucune relation ; seul l'attribut de texte
  `strikethrough:true` distingue les deux libellés. Code utile (`a11y_dump.py`,
  lancé pendant que la fenêtre tourne, sous `dbus-run-session`, `at-spi-bus-launcher` et
  Xvfb) :

  ```python
  def walk(acc, depth=0):
      print(
          "  " * depth,
          acc.getRoleName(),
          repr(acc.name),
          acc.description,
          [r.getRelationType() for r in acc.getRelationSet()],
          acc.getAttributes(),
      )
      for i in range(acc.childCount):
          walk(acc.getChildAtIndex(i), depth + 1)


  for app in pyatspi.Registry.getDesktop(0):
      for win in app:
          if win.name == "A11yProbe":
              walk(win)
  ```

- **Piste** : exposer l'état sur la ligne (nom ou description qui le dit, ou état coché
  sur le bouton de rayure) et nommer les deux listes. Chaînes nouvelles, six catalogues.
- **Effort** : S.

### AC3 : lignes sans nom, boutons de ligne sans contexte

- **Scénario** : vue Jour, trois tâches, Orca. Tab parcourt « Send back to the reserve »,
  « Strike through », « More options », puis les mêmes noms pour la tâche suivante.
- **Pourquoi c'est un défaut** : `Gtk.ListBoxRow` a le rôle `list-item`, qui ne prend pas
  son nom dans son contenu (`gtk/gtkatcontext.c` : `ROLE_LIST_ITEM = NAME_FROM_AUTHOR`).
  Aucune ligne personnalisée ne pose de nom : `TaskRow`, `PreparedRow`, `ReserveRow` (via
  `EditableRow`), `ArchiveTaskRow`, `StatisticsRow`, ni les quatre entrées de la barre
  latérale. Après une action, le focus revient sur une ligne (`keeping_place`, voulu) :
  un élément sans nom. Ce qu'Orca en dit dépend de ses heuristiques : à vérifier à
  l'oreille. Contre-exemple dans le dépôt : `RecurringRow` et `ArchiveDateRow`
  (`AdwActionRow`) sont nommées, la bibliothèque pose `labelled-by`.
- **Preuve** (banc AT-SPI) :

  ```text
  list item | name=''
    push button | name='Send back to the reserve'
    label | name='3'
    label | name='Water the plants'
    push button | name='Strike through'
    push button | name='More options'
  ...
  list item | name='Take out the bins' | rel=[LABELLED_BY['Take out the bins'], DESCRIBED_BY['Mon Thu']]
  ```

- **Piste** : relier chaque ligne à son libellé (`labelled-by` vers `text_label`, dans
  `EditableRow` et les gabarits) ; les boutons de ligne héritent alors d'un contexte.
- **Effort** : S.

### AC4 : champs de saisie sans nom accessible

- **Scénario** : Orca, focus dans le champ d'ajout de la vue Jour, ou dans la recherche des
  Archives.
- **Pourquoi c'est un défaut** : GTK demande que chaque champ ait la relation
  `LABELLED_BY` vers le libellé qui le décrit (section-accessibility, « Application
  development rules ») ; `placeholder-text` n'entre pas dans le calcul du nom, il n'est
  exposé que comme attribut. Orca peut le lire tant que le champ est vide ; ce n'est pas
  un nom, et il disparaît dès qu'on tape.
- **Preuve** (banc AT-SPI) :

  ```text
  text  | name='' | attrs=['placeholder-text:Add a task…']
  text  | name='' | attrs=['placeholder-text:Add a task for tomorrow…']
  text  | name='' | attrs=['placeholder-text:Add to the reserve…']
  text  | name='' | attrs=['placeholder-text:Task text']          (formulaire)
  entry | name='' | attrs=['placeholder-text:Search the archives…']
  ```

  `test_icon_only_buttons_have_an_accessible_name` ne couvre que les boutons.
- **Piste** : un nom accessible traduisible par champ, et le test statique étendu aux
  `GtkEntry` et `GtkSearchEntry`.
- **Effort** : S.

### AC5 : réordonner n'a aucun chemin clavier

- **Scénario** : au clavier seul, placer la tâche 5 avant la tâche 2 (Jour), ou réordonner
  la Réserve ou Demain. Aucun raccourci, aucune entrée de menu.
- **Pourquoi c'est un défaut** : une fonction du produit réservée à la souris (principe
  WCAG 2.1.1 « Clavier » ; HIG non consultée ici). Les autres déplacements ont tous un
  équivalent clavier (bouton ←, « Send to the day », « Move to tomorrow »).
- **Preuve** : le seul appel d'interface aux réordonnancements est dans le gestionnaire de
  dépôt :

  ```text
  $ grep -rn "_move_before_in_core\|move_before\|move_reserve_before\|move_tomorrow_before" src/rature/ui/ | grep -v "def "
  src/rature/ui/editable_row.py:198:  self.run_action(lambda: self._move_before_in_core(source._model.id, target_id))
  (le reste : définitions et commentaires)
  ```

  Les menus de ligne (`task_row.ui`, `reserve_row.ui`, `prepared_row.ui`) offrent Rename,
  priorité, Move to tomorrow/today, Delete.
- **Piste** : un chemin clavier vers le `move_before` existant, sur la ligne focalisée,
  annoncé aux technologies d'assistance. Périmètre à trancher (question Q4).
- **Effort** : M.

### AC6 : colonnes des Statistiques décalées, surtout traduites

- **Scénario** : Statistiques en allemand : les chiffres de « Hinzugefügt » finissent
  65 px à droite de leur en-tête, sous « Durchgestrichen ». Français : 30 px. Anglais :
  24 px.
- **Pourquoi c'est un défaut** : l'en-tête, chaque ligne et le total sont trois `GtkBox`
  séparées ; l'alignement repose sur des `width-chars` égaux. Or un libellé n'est jamais
  plus étroit que son texte, et chaque catalogue a au moins un en-tête plus long que sa
  colonne ; la classe `heading` (gras) élargit aussi les caractères. Un chiffre sous la
  mauvaise colonne fausse la lecture de la seule donnée de la fenêtre.
- **Preuve** : longueurs traduites (`msgfmt` puis `GNUTranslations`) :

  ```text
  de  Added->Hinzugefügt (11 > 8); Struck->Durchgestrichen (15 > 8); To reserve->In die Reserve (14 > 10)
  eo  Added->Aldonitaj (9 > 8); Struck->Forstrekitaj (12 > 8); Deleted->Forigitaj (9 > 8)
  es  Deleted->Eliminadas (10 > 8); To reserve->A la reserva (12 > 10)
  fr  Deleted->Supprimées (10 > 8)
  pt_BR Added->Adicionadas (11 > 8); Deleted->Excluídas (9 > 8); To reserve->Para a reserva (14 > 10)
  ru  Added->Добавлено (9 > 8); Struck->Зачёркнуто (10 > 8)
  ```

  Mesure (`stats_probe.py`, vraie `StatisticsWindow`, catalogue compilé, bord droit en px) :

  ```text
  de  'Hinzugefügt'      header right= 241  cell '3' right= 306  offset=+65px
      'Durchgestrichen'  header right= 374  cell '1' right= 390  offset=+16px
  fr  'Ajoutées'         header right= 276  cell '3' right= 306  offset=+30px
  en  'Added'            header right= 282  cell '3' right= 306  offset=+24px
  ```

  Code utile :

  ```python
  locale.bindtextdomain("rature", str(tmp / "locale"))
  locale.textdomain("rature")
  win = StatisticsWindow(app=core)
  win.present()  # après un jour archivé


  def right(w):
      ok, b = w.compute_bounds(win)
      return round(b.get_x() + b.get_width())


  for header, cell in zip(headers[1:], cells[1:]):
      print(header.get_label(), right(header), right(cell), right(cell) - right(header))
  ```

  Polices du conteneur, pas celles du runtime : les pixels varient, le mécanisme non.
- **Piste** : une contrainte de largeur commune par colonne, partagée par l'en-tête, les
  lignes et le total (groupe de taille ou grille), à la place des `width-chars`.
- **Effort** : S.

### AC7 : tableau des Statistiques sans en-têtes associés

- **Scénario** : Orca dans la fenêtre Statistiques ; une ligne se lit « Thursday 10 December
  2 1 0 1 », le total « Total 2 1 0 1 ».
- **Pourquoi c'est un défaut** : « Added », « Struck », « Deleted », « To reserve » sont
  des `GtkLabel` posés au-dessus, sans rôle de tableau ni relation avec les cellules ; à
  l'oreille, les chiffres n'ont pas de sens.
- **Preuve** (banc AT-SPI) :

  ```text
  label | name='Day'    label | name='Added'   label | name='Struck' ...
  list | name=''
    list item | name=''
      label | name='Thursday 10 December'
      label | name='2'   label | name='1'   label | name='0'   label | name='1'
  label | name='Total'  label | name='2' ...
  ```

- **Piste** : un nom par ligne qui reprend la date, les intitulés et les valeurs (avec
  `ngettext`), ou une description par cellule qui cite sa colonne. À traiter avec AC6.
- **Effort** : S à M.

### AC8 : interface et dates dans deux langues différentes

- **Scénario 1** : bureau en italien (`LANG=it_IT.UTF-8`), pas de `it.po`. Interface en
  anglais ; titre du jour, jours des récurrentes et copie en texte en italien.
  **Scénario 2** : `LANGUAGE=en_GB:fr` ; gettext trouve le catalogue français, mais
  `align_time_locale` aligne `LC_TIME` sur `en_GB` : interface française, dates anglaises.
- **Pourquoi c'est un défaut** : `i18n.py` pose la règle « strftime month and weekday names
  must be in the interface language » et la ROADMAP (chantier 4) demande « jamais une
  traduction partielle ». `message_language` lit la langue demandée, pas celle que gettext
  a trouvée. Le scénario 1 touche toute langue hors des six livrées.
- **Preuve** : `test_language_mix.py`, qui rejoue les étapes de `rature.in` dans un
  sous-processus avec les vrais catalogues compilés :

  ```text
  {'ui': 'every two weeks', 'date': 'venerdì 11 dicembre', 'days': 'lun gio'}
  {'ui': 'une semaine sur deux', 'date': 'Friday 11 December', 'days': 'Mon Thu'}
  2 failed, 1 passed   (le cas français cohérent passe)
  ```

  Code utile :

  ```python
  _CHILD = r"""
  import gettext, json, locale, os, sys
  from datetime import date
  sys.path.insert(0, os.environ["SRC"])
  from rature.core.dates import long_date, use_catalogue_format
  from rature.i18n import align_time_locale
  from rature.ui.weekdays import subtitle
  locale.setlocale(locale.LC_ALL, "")
  use_catalogue_format(enabled=align_time_locale(environ=os.environ) is not None)
  gettext.bindtextdomain("rature", os.environ["LOCALEDIR"])
  gettext.textdomain("rature")
  _ = gettext.gettext
  print(json.dumps({"ui": _("every two weeks"),
                    "date": long_date(date(2026, 12, 11)),
                    "days": subtitle([0, 3])}))
  """
  # lancé avec LANG=it_IT.UTF-8, puis LANG=en_GB.UTF-8 LANGUAGE=en_GB:fr
  ```

- **Piste** : déduire la langue des dates de la langue que gettext a réellement trouvée
  (catalogue présent, sinon anglais source). Choix à confirmer (question Q2).
- **Effort** : S.

### AC9 : formulaire des récurrentes, dialogue sans titre et jours sans libellé

- **Scénario** : « Add a recurring task » avec Orca. Le dialogue s'ouvre sans titre
  annoncé ; « Days » est lu comme un texte isolé, puis sept boutons « Mon » … « Sun ».
- **Pourquoi c'est un défaut** : « Recurring task » vit dans un `AdwWindowTitle`
  (`title-widget`), pas dans la propriété `title` de l'`AdwDialog`, qui sert de nom
  accessible ; `days_box` n'a pas de relation `labelled-by` vers « Days ».
- **Preuve** (banc AT-SPI) :

  ```text
  dialog | name=''
    text | name='' | attrs=['placeholder-text:Task text']
    label | name='Days'
    toggle button | name='Mon' | desc='Monday'
  ```

- **Piste** : `title` sur l'`AdwDialog` (l'en-tête l'affiche alors seul) ; `days_box`
  relié à son libellé, avec un rôle de groupe.
- **Effort** : S.

### AC10 : Ctrl+Q n'enregistre pas la taille de la fenêtre

- **Scénario** : agrandir la fenêtre, quitter par Ctrl+Q (raccourci affiché dans la
  fenêtre d'aide), relancer : ancienne taille. Fermée par la croix, la taille est gardée.
- **Pourquoi c'est un défaut** : la géométrie n'est écrite que dans `_on_close_request`
  (`window.py:705`). `app.quit` (`application.py:473`) arrête la boucle, et GTK détruit
  les fenêtres sans émettre `close-request`.
- **Preuve** (`quit_probe.py`, vraie boucle de `RatureApplication`, GSettings en mémoire) :

  ```text
  left through quit:  saved window-width=800  window-height=600 (resized to 1111x777)
  left through close: saved window-width=1111 window-height=777 (resized to 1111x777)
  ```

  Code utile :

  ```python
  def leave():
      win.set_default_size(1111, 777)
      self.activate_action("quit", None) if WAY == "quit" else win.close()


  GLib.timeout_add(1000, leave)
  app.run([])
  print(Gio.Settings.new(APP_ID).get_int("window-width"))
  ```

- **Piste** : enregistrer la géométrie sur un chemin commun aux deux sorties (l'action
  quitter ferme d'abord les fenêtres, ou l'écriture se fait à la destruction).
- **Effort** : S.

## 5. Livrables propres à l'axe : checklist manuelle

Dix points, sur le Flatpak installé. Orca : Super+Alt+S. Inspecteur GTK :
Ctrl+Shift+D (onglet Accessibility, et sa surcouche qui signale les défauts).

1. [ ] Clavier seul, au lancement : dire où est le focus, puis presser Tab quatre fois.
   La vue change-t-elle à chaque Tab (AC1) ?
2. [ ] Clavier seul : ajouter trois tâches, en rayer une, en renommer une (menu, Entrée),
   en supprimer une, annuler (Ctrl+Z), sans souris. Noter chaque blocage.
3. [ ] Clavier seul : déplacer une tâche avant une autre (AC5) ; ouvrir puis fermer les
   Archives et les Statistiques (Ctrl+W ? Échap ? Alt+F4 ?).
4. [ ] Orca, vue Jour : naviguer jusqu'à une tâche rayée. Orca dit-il qu'elle est rayée
   (AC2) ? Puis demander les attributs du texte (Orca+F, raccourci non vérifié ici).
   Même essai dans les Archives.
5. [ ] Orca : Tab sur les boutons d'une ligne. La tâche concernée est-elle annoncée
   (AC3) ? Que dit Orca quand le focus revient sur une ligne après une rayure ?
6. [ ] Orca : focus dans « Add a task… » et dans la recherche des Archives. Qu'est-ce qui
   est lu (AC4) ? Ouvrir « Add a recurring task » : le titre est-il annoncé (AC9) ?
7. [ ] Orca, Statistiques : lire une ligne et le total (AC7).
8. [ ] Contraste élevé (Paramètres, Accessibilité) : texte rayé, numéros (`dim-label`),
   étoile de priorité, ligne glissée (opacité 0,3), bandeau. Tout reste-t-il lisible ?
9. [ ] Grand texte (Paramètres, Accessibilité), puis inspecteur, échelle de police 2 :
   vue Jour, formulaire (sept boutons de jours), passage en mode étroit, Statistiques en
   français et en allemand (AC6).
10. [ ] Redimensionner, quitter par Ctrl+Q, relancer : taille gardée (AC10) ?

## 6. Détails

- **D1** (prouvé) `tests/static/test_focus_kept_on_add.py:17` et `:23` : accepte un `grab_focus()`
  sur n'importe quel widget, et ne couvre pas `tomorrow_view.py`.
  `test_focus_guard_blind_spots.py` : remplacer `self.entry.grab_focus()` par
  `self.copy_button.grab_focus()` passe encore ; `_FILES` vaut
  `['day_view.py', 'reserve_view.py']`.
- **D2** (prouvé) `src/rature/ui/recurring_view.py:57` : seule vue sans `keeping_place`.
  Après « Delete » sur la 2e récurrente, le focus part sur la 1re ligne ; après « Edit »
  puis « Save », il échoue sur « Main menu » (`recurring_focus_probe.py`).
- **D3** (prouvé) `data/ui/recurring_form.ui:21` : le formulaire s'ouvre avec le focus sur
  « Cancel », pas dans le champ de texte.
- **D4** (probable) Archives et Statistiques (`AdwWindow`) : ni Ctrl+W ni Échap ne les
  ferment ; ni `gtkwindow.c` ni `adw-window.c` ne posent ces raccourcis (seulement
  l'action `window.close`).
- **D5** (prouvé, portée à vérifier) `data/icons/` : pas d'icône symbolique
  (`…-symbolic.svg`), seulement `scalable/apps`.
- **D6** (prouvé) `data/io.github.vertours.Rature.metainfo.xml.in` : ni `<supports>` ni
  `<requires>` (`control` clavier et pointeur, `display_length`) ; les logithèques ne
  peuvent rien dire du matériel pris en charge.
- **D7** (prouvé) `data/ui/statistics_row.ui:7` et `statistics_row.py` : le commentaire
  annonce des « locale-formatted integers », le code fait `str()` (« 1234 » et non
  « 1 234 » en français pour un total).
- **D8** (prouvé) `src/rature/ui/application.py:461` : `Adw.AboutDialog` sans crédits de
  traduction ni description ; l'origine machine des catalogues n'est visible que dans les
  en-têtes `.po`.
- **D9** (prouvé) `data/screenshots/` : six tailles différentes (747×623 à 1293×865), et
  des URL sur `main`, pas sur une étiquette de version.
- **D10** (prouvé) `tests/static/test_ui_wiring.py:111` : le commentaire « GTK exposes a
  tooltip as the accessible description, not the name » contredit la doc GTK (le nom est
  pris « from its tooltip » sans `label` ni `labelled-by`) et `gtkatcontext.c` (étape
  2.I). Les noms explicites restent la bonne pratique ; le commentaire induit en erreur.

## 7. Points forts à ne pas casser

- Chaque bouton à icône seule a un nom accessible traduit, y compris ceux dont l'état
  change (gel, rayure, posés en Python), et un test statique le garantit (PR #170).
- Six catalogues complets et à jour, `msgfmt --check` en CI, formats de date traduits avec
  commentaires aux traducteurs et test des codes `strftime` ; génitif russe correct.
- CSS sans aucune couleur codée en dur ; point de rupture en `sp` (suit la taille du
  texte) ; largeurs en caractères plutôt qu'en pixels.
- Focus gardé à sa place après chaque reconstruction (Jour, Demain, Réserve,
  Statistiques) ; Entrée, Shift+Entrée (modificateurs masqués) et Échap bien distingués.
- `desktop-file-validate`, `appstreamcli validate` et `glib-compile-schemas --strict`
  passent ; raccourcis de la fenêtre d'aide identiques à ceux du code.

## 8. Questions pour VertOurs

- **Q1** CONTRIBUTING : « Every frequent action has a shortcut ». Rayer, l'action la plus
  fréquente, se fait par Tab jusqu'au bouton puis Espace. Est-ce conforme à l'intention ?
- **Q2** Langue sans catalogue (AC8) : dates en anglais, comme l'interface, ou dans la
  langue du bureau, comme aujourd'hui ?
- **Q3** Focus au lancement : la méthode commence par dicter. Le champ « Add a task… »
  doit-il avoir le focus d'emblée (AC1) ?
- **Q4** Réordonner au clavier (AC5) : limite acceptée, ou à couvrir ?
- **Q5** Orca est-il une cible déclarée ? La réponse fixe la priorité de AC2, AC3, AC4,
  AC7 et AC9.

## 9. Vu en passant, hors de cet axe

- [3] Un renommage en cours, sans Entrée, est perdu à la fermeture (Ctrl+Q comme la croix)
  dans `quit_probe.py` ; le banc ne donne pas le focus clavier au champ, donc à vérifier
  en vrai (la règle « perdre le focus valide » joue peut-être à la souris).
- [6] GTK 4.14.5 et PyGObject d'Ubuntu 24.04 : un `Gtk-CRITICAL gtk_widget_init_template:
  assertion 'template != NULL'` à chaque ligne dérivée d'`EditableRow` (classe
  intermédiaire sans gabarit). La CI dans le SDK 51 (`fatal-criticals`) est verte : sans
  doute propre à cette version, à vérifier si un paquet de distribution (AUR, COPR,
  Mageia) vise un GTK plus ancien.

## 10. Constats écartés par la contre-vérification

Sous-agent neuf, au premier plan, sur AC1 à AC10 : aucun réfuté, neuf confirmés, un
nuancé.

- **AC2, reformulé** : la version initiale disait l'état « invisible » et les deux tâches
  « identiques » dans l'arbre. Faux sur un point : le barré est exposé comme attribut de
  texte (`strikethrough:true`). Constat maintenu sous sa forme exacte : aucun état, nom ni
  description, donc rien d'annoncé à la navigation normale.
- Nuances intégrées sans changer la gravité : AC1 (Ctrl+1 puis onze Tab atteignent aussi
  le champ), AC4 (le texte indicatif peut être lu tant que le champ est vide).
- Écartée avant contre-vérification, par la preuve elle-même : « l'étoile Priority et le
  bouton ← masqués par `set_child_visible(False)` restent annoncés ». Le banc AT-SPI montre
  qu'ils sortent de l'arbre (non mappés).

## 11. Non vérifiable ici

- La parole réelle d'Orca (AC2, AC3, AC4) : l'arbre est prouvé, pas ce qu'Orca en lit.
- Le runtime GNOME 51 (GTK et libadwaita plus récents que ceux du banc), dont la présence
  de `GtkListBox:tab-behavior` pour AC1.
- Le rendu avec les polices du runtime (valeurs en pixels de AC6), le contraste élevé et
  le grand texte : section 5, points 8 et 9.
- La conformité aux pages HIG, non lisibles depuis cette session.
- Que les captures d'écran montrent l'interface actuelle (menu « Data Folder… » ajouté
  après elles, #229).

## Annexe : contrôles des points 2 et 3

- `msgfmt --check --statistics` : 155 messages traduits dans chacun des six catalogues,
  aucun flou, aucun non traduit.
- Catalogues à jour : `.pot` régénéré par `xgettext` sur `po/POTFILES.in` (mots-clés du
  préréglage `glib`), puis `msgmerge` à blanc : toujours 155 traduits, aucune entrée
  obsolète. Aucune chaîne visible non marquée dans les `.ui` (seul « Rature » est
  `translatable="no"`, volontaire) ni dans le code Python ; chaînes Python en phrases
  entières, `%s` en fin de phrase.
- Pluriels : aucune chaîne n'affiche de nombre aujourd'hui, donc aucun `ngettext` manquant.
- Formats de date rendus avec les vraies locales : `de` « Freitag, 11. Dezember », `es`
  « viernes, 11 de diciembre », `pt_BR` « sexta, 11 de dezembro », `ru` « Пятница,
  11 декабря », `eo` « vendredo, la 11-a de Decembro », `fr` « vendredi 11 décembre ».
- `desktop-file-validate` sur le `.desktop` fusionné : aucun message.
- `appstreamcli validate --pedantic` (source et fusionné, avec et sans réseau) : réussi ;
  seul avis pédant `cid-contains-uppercase-letter`, conséquence de l'identifiant figé
  (CLAUDE.md §3), non retenu.
- `glib-compile-schemas --strict --dry-run data/` : réussi.
