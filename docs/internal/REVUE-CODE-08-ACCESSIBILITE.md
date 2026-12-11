# Revue de code, axe 8 : accessibilité, traductions et intégration GNOME

**EN COURS** (points 1 à 3 de la checklist faits ; 4 à 6, contre-vérification et version finale à venir)

## 1. En-tête

- Axe : 8 sur 8, accessibilité, traductions et intégration GNOME
- Date : 11 décembre 2026
- Commit : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (`main`, correctifs #259 et #260 compris)
- Fichiers lus : les 17 `data/ui/*.ui`, `data/*.desktop.in`, `data/*.metainfo.xml.in`,
  `data/*.gschema.xml`, `data/style.css`, `po/` (`LINGUAS`, `POTFILES.in`, `meson.build`,
  six catalogues contrôlés par outil), `src/rature/i18n.py`, `src/rature.in`,
  `src/rature/core/dates.py`, `src/rature/ui/*.py` (lignes, vues, fenêtres, raccourcis,
  focus), `tests/static/test_i18n.py`, `test_translations.py`, `test_focus_kept_on_add.py`,
  `test_ui_wiring.py` (partie noms accessibles). Documents : `CLAUDE.md`, `CONTRIBUTING.md`
  (Interface, Translations), `STATE.md` (Avancement), `ROADMAP.md` (par mots-clés),
  `MODE-AUTONOME.md` (§2 et §5).
- Contrôles de référence (venv, groupe `dev`) :
  - `ruff check .` : passe
  - `ruff format --check .` : passe (131 fichiers)
  - `mypy` : passe (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1370 passés, 8 ignorés (droits, sous root), couverture 100 %
- Outils ajoutés au conteneur (apt) : `gettext`, `appstream` 1.0.2, `desktop-file-utils`,
  GTK 4.14.5, libadwaita 1.5, PyGObject (Python 3.12 système), `at-spi2-core`, `pyatspi`,
  Xvfb, locales `fr_FR de_DE es_ES pt_BR ru_RU eo it_IT en_GB en_US`.
- **Banc AT-SPI** : la vraie `RatureWindow` (et les fenêtres Archives, Statistiques, le
  formulaire des récurrentes) affichée sous Xvfb, arbre d'accessibilité lu par `pyatspi`
  depuis un autre processus. Limite : GTK 4.14.5 et libadwaita 1.5, pas le runtime GNOME 51
  (le constructeur de `shortcuts.ui`, qui demande libadwaita 1.8, est simulé). Le calcul du
  nom accessible et la présence dans l'arbre ont été comparés au code de GTK `main` :
  même logique (`gtk_accessible_should_present`, `gtk_at_context_get_text_accumulate`).

## 2. Verdict

À venir (après les points 4 à 6 et la contre-vérification).

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| AC1 | À corriger | Prouvé | `src/rature/ui/archive_task_row.py:33`, `task_row.py:68` | L'état « rayé » n'existe que visuellement (classe CSS) : dans les Archives, une tâche rayée et une non rayée sont identiques pour un lecteur d'écran | Non |
| AC2 | À corriger | Prouvé (arbre), à vérifier (parole d'Orca) | `src/rature/ui/editable_row.py:34`, `archive_task_row.py:20`, `window.ui:66` | Lignes personnalisées sans nom accessible : « Strike through », « More options », « Send back to the reserve » ne disent jamais quelle tâche | Non |
| AC3 | À corriger | Prouvé | `data/ui/day_view.ui:56`, `tomorrow_view.ui:16`, `reserve_view.ui:15`, `recurring_form.ui:46`, `archives_window.ui:20` | Les cinq champs de saisie n'ont pas de nom accessible, seulement un texte indicatif | Non |
| AC4 | À corriger | Prouvé | `data/ui/statistics_window.ui:22`, `statistics_row.ui:6` | Tableau des Statistiques : chiffres sans en-tête associé, lignes sans nom | Non |
| AC5 | À corriger | Prouvé | `src/rature/i18n.py:38`, `src/rature.in:47` | Langue sans catalogue (italien…) : interface anglaise, dates et jours dans la langue du bureau ; `LANGUAGE=en_GB:fr` : interface française, dates anglaises | ROADMAP chantier 4 (cohérence de langue), cas non couvert |
| AC6 | À corriger | Prouvé | `data/ui/recurring_form.ui:7` et `:50` | Formulaire des récurrentes : dialogue sans titre accessible, étiquette « Days » reliée à aucun des sept boutons | Non |

## 4. Fiches

### AC1 : l'état « rayé » est invisible pour un lecteur d'écran

- **Scénario** : ouvrir les Archives sur un jour qui contient une tâche rayée et une tâche
  non rayée ; parcourir la liste avec Orca.
- **Pourquoi c'est un défaut** : rayer est le geste central de l'application. L'état n'est
  porté que par `rature-struck` (`text-decoration-line: line-through`), information
  purement visuelle (HIG accessibilité : ne pas transmettre une information par la seule
  présentation). Dans la vue Jour, il ne se devine que par l'étiquette du bouton voisin
  (« Undo the strike » au lieu de « Strike through ») ; dans les Archives (aucun bouton,
  §3.5) il disparaît complètement. Les deux blocs (rayées, actives) sont deux `GtkListBox`
  sans nom.
- **Preuve** (banc AT-SPI, extrait, Archives puis Jour) :

  ```text
  list | name=''                       <- bloc des rayées
    list item | name=''
      label | name='1'
      label | name='Archived task'     <- rayée
  list | name=''                       <- bloc des actives
    list item | name=''
      label | name='2'
      label | name='Archived open task'  <- non rayée : même arbre, aucun état
  ...
  list item | name=''
    label | name='Buy bread'           <- rayée, seul indice : le bouton suivant
    push button | name='Undo the strike'
  ```

  Aucun état `checked`, aucune description, aucune relation sur la ligne ni sur le libellé.
- **Piste** : exposer l'état sur la ligne (nom ou description qui inclut « struck », ou un
  état coché sur le bouton de rayure) et nommer les deux listes. Chaîne nouvelle, donc six
  catalogues.
- **Effort** : S.

### AC2 : lignes sans nom, boutons de ligne sans contexte

- **Scénario** : vue Jour, trois tâches, navigation au clavier avec Orca. Tab parcourt
  « Send back to the reserve », « Strike through », « More options », puis les mêmes trois
  noms pour la tâche suivante.
- **Pourquoi c'est un défaut** : `Gtk.ListBoxRow` a le rôle `list-item`, qui ne prend pas
  son nom dans son contenu (`gtk/gtkatcontext.c`, table de nommage :
  `ROLE_LIST_ITEM = NAME_FROM_AUTHOR`). Aucune ligne personnalisée ne pose de nom : ni
  `TaskRow`, `PreparedRow`, `ReserveRow` (via `EditableRow`), ni `ArchiveTaskRow`,
  `StatisticsRow`, ni les quatre entrées de la barre latérale. Quand le focus revient sur
  une ligne après une action (`list_helpers.keeping_place`, voulu), il tombe sur un élément
  sans nom. Ce qu'Orca dit alors dépend de ses heuristiques sur les enfants : à vérifier
  à l'oreille. Contre-exemple dans le même dépôt : `RecurringRow` et `ArchiveDateRow`
  (`AdwActionRow`) sont correctement nommées, la bibliothèque pose `labelled-by`.
- **Preuve** (banc AT-SPI, vue Jour puis Récurrentes) :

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

- **Piste** : relier chaque ligne à son libellé (`labelled-by` vers `text_label`) dans les
  gabarits ou dans `EditableRow`, et donner aux boutons de ligne une description qui cite
  la tâche, ou s'appuyer sur la ligne nommée.
- **Effort** : S.

### AC3 : champs de saisie sans nom accessible

- **Scénario** : Orca, focus dans le champ d'ajout de la vue Jour (premier geste de la
  méthode), ou dans la recherche des Archives.
- **Pourquoi c'est un défaut** : un texte indicatif n'est pas un nom (HIG accessibilité,
  GTK : les champs doivent avoir un libellé). GTK n'utilise pas `placeholder-text` dans le
  calcul du nom ; il l'expose seulement comme attribut, que tous les lecteurs ne lisent
  pas, et que l'utilisateur perd de vue dès qu'il tape.
- **Preuve** (banc AT-SPI) :

  ```text
  text  | name='' | attrs=['placeholder-text:Add a task…']
  text  | name='' | attrs=['placeholder-text:Add a task for tomorrow…']
  text  | name='' | attrs=['placeholder-text:Add to the reserve…']
  text  | name='' | attrs=['placeholder-text:Task text']          (formulaire des récurrentes)
  entry | name='' | attrs=['placeholder-text:Search the archives…']
  ```

  Le test `test_icon_only_buttons_have_an_accessible_name` ne couvre que les boutons.
- **Piste** : un `<accessibility><property name="label" translatable="yes">` par champ
  (chaînes nouvelles), et étendre le test statique aux `GtkEntry` et `GtkSearchEntry`.
- **Effort** : S.

### AC4 : tableau des Statistiques sans en-têtes associés

- **Scénario** : Orca dans la fenêtre Statistiques ; une ligne se lit « Thursday 10 December
  2 1 0 1 », le total « Total 2 1 0 1 ».
- **Pourquoi c'est un défaut** : les en-têtes « Added », « Struck », « Deleted »,
  « To reserve » sont des `GtkLabel` posés au-dessus, sans rôle de tableau ni relation avec
  les cellules ; les chiffres n'ont aucun sens à l'oreille. La fenêtre est entièrement
  numérique, c'est toute sa valeur qui se perd.
- **Preuve** (banc AT-SPI) :

  ```text
  label | name='Day'    label | name='Added'   label | name='Struck' ...
  list | name=''
    list item | name=''
      label | name='Thursday 10 December'
      label | name='2'   label | name='1'   label | name='0'   label | name='1'
  label | name='Total'  label | name='2' ...
  ```

- **Piste** : un nom par ligne qui reprend date, intitulés et valeurs (chaîne à pluriels :
  `ngettext`), ou une description par cellule qui cite sa colonne.
- **Effort** : S à M.

### AC5 : interface et dates dans deux langues différentes

- **Scénario 1** : bureau en italien (`LANG=it_IT.UTF-8`), aucune `it.po`. L'interface
  s'affiche en anglais ; le titre du jour, les jours des récurrentes et la copie en texte
  en italien. **Scénario 2** : `LANGUAGE=en_GB:fr` ; gettext tombe sur le catalogue
  français, mais `align_time_locale` aligne `LC_TIME` sur `en_GB` : interface française,
  dates anglaises.
- **Pourquoi c'est un défaut** : `i18n.py:42` pose la règle « strftime month and weekday
  names must be in the interface language » et la ROADMAP (chantier 4) demande « jamais une
  traduction partielle ». `message_language` lit la langue demandée, pas la langue que
  gettext a réellement trouvée. Le scénario 1 touche toute langue hors des six livrées.
- **Preuve** : `tests/revue_jetable/test_language_mix.py` (rejoue les étapes de
  `rature.in` dans un sous-processus avec les vrais catalogues compilés) :

  ```text
  {'ui': 'every two weeks', 'date': 'venerdì 11 dicembre', 'days': 'lun gio'}
  {'ui': 'une semaine sur deux', 'date': 'Friday 11 December', 'days': 'Mon Thu'}
  2 failed, 1 passed   (le cas français cohérent passe)
  ```

  Code utile du test :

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
  # lancé avec LANG=it_IT.UTF-8, puis LANG=en_GB.UTF-8 LANGUAGE=en_GB:fr,
  # LOCALEDIR = po/*.po compilés par msgfmt dans un dossier temporaire
  ```

- **Piste** : déduire la langue des dates de la langue que gettext a effectivement trouvée
  (catalogue présent ou anglais source), pas de la variable d'environnement ; sans
  catalogue, garder des noms anglais. Décision à confirmer (question Q2).
- **Effort** : S.

### AC6 : formulaire des récurrentes, dialogue sans titre et groupe de jours sans libellé

- **Scénario** : « Add a recurring task » avec Orca. Le dialogue s'ouvre sans être annoncé
  par un titre ; le focus arrive dans un champ sans nom (AC3) ; « Days » est lu comme un
  texte isolé, puis sept boutons « Mon » … « Sun ».
- **Pourquoi c'est un défaut** : le titre « Recurring task » vit dans un `AdwWindowTitle`
  (`title-widget`), pas dans la propriété `title` de l'`AdwDialog`, qui sert de nom
  accessible. `days_box` n'a pas de relation `labelled-by` vers « Days ».
- **Preuve** (banc AT-SPI) :

  ```text
  dialog | name=''
    text | name='' | attrs=['placeholder-text:Task text']
    label | name='Days'
    toggle button | name='Mon' | desc='Monday'
    ...
  ```

- **Piste** : poser `title` sur l'`AdwDialog` (l'en-tête l'affiche alors seul) et relier
  `days_box` à son libellé, avec un rôle de groupe.
- **Effort** : S.

## 5. Livrables propres à l'axe

À venir.

## 6. Détails

À venir.

## 7. Points forts à ne pas casser

À venir.

## 8. Questions pour VertOurs

À venir.

## 9. Vu en passant, hors de cet axe

À venir.

## 10. Constats écartés par la contre-vérification

Hypothèse écartée avant contre-vérification, par la preuve elle-même : « l'étoile
Priority et le bouton ← masqués par `set_child_visible(False)` restent annoncés ». Le
banc AT-SPI montre qu'ils sortent de l'arbre (non mappés) : rien à signaler.

## 11. Non vérifiable ici

À venir.

## Annexe : contrôles des points 2 et 3

- `msgfmt --check --statistics` : 155 messages traduits dans chacun des six catalogues,
  aucun flou, aucun non traduit.
- Catalogues à jour : `.pot` régénéré par `xgettext` sur `po/POTFILES.in` (mots-clés du
  préréglage `glib`), puis `msgmerge` à blanc : toujours 155 traduits, aucune entrée
  obsolète (`#~`). Aucune chaîne visible non marquée trouvée dans les `.ui` (seul « Rature »
  est `translatable="no"`, volontaire) ni dans le code Python.
- Pluriels : aucune chaîne n'affiche de nombre aujourd'hui, donc aucun `ngettext` manquant.
- Formats de date des catalogues rendus avec les vraies locales : `de` « Freitag, 11.
  Dezember », `es` « viernes, 11 de diciembre », `pt_BR` « sexta, 11 de dezembro »,
  `ru` « Пятница, 11 декабря » (génitif correct), `eo` « vendredo, la 11-a de Decembro »,
  `fr` « vendredi 11 décembre ».
- `desktop-file-validate` sur le `.desktop` fusionné : aucun message.
- `appstreamcli validate --pedantic` (source et fusionné, avec et sans réseau) : réussi ;
  seul avis pédant `cid-contains-uppercase-letter`, conséquence de l'identifiant figé
  (CLAUDE.md §3), non retenu.
