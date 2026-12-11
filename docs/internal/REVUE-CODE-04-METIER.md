# Revue de code, axe 4 : logique métier et dates

## 1. En-tête

- Axe : 4 sur 8, logique métier et dates
- Date : 11 décembre 2026
- Commit revu : `901039770c9458f32cc8a7098ec87f2c75d7a6b3` (`main`, PR #259 et #260 comprises)
- Branche du rapport : `review/04-metier`
- Documents lus : `CLAUDE.md`, `docs/adr/0008-prepare-tomorrow.md`,
  `SPECIFICATION.md` §2.1 à §2.7, `STATE.md` (« Avancement »),
  `MODE-AUTONOME.md` (§2 point 5 et §5), passages de `ROADMAP.md` par
  mots-clés, un passage de l'ADR 0010 (journal de suppressions)
- Code lu en entier (lignes) : `core/dates.py` (57), `recurrence.py` (85),
  `session.py` (967), `stats.py` (58), `search.py` (43), `export.py` (34),
  `models.py` (454), `app.py` (1288, parties synchro survolées seulement) ;
  `merge.py:171-272` pour un constat de statistiques
- Tests du périmètre (3656 lignes) : listés et lus là où un constat le
  demandait (`test_core_rollover`, `test_core_rollover_deterministic`,
  `test_core_stats`, `test_core_search`, `test_core_every_other_week`)
- Issues ouvertes : #249, #248, #245, #242 (aucune ne touche cet axe)

**Contrôles de référence** (venv, groupe `dev`) :

| Contrôle | Résultat |
|---|---|
| `ruff check .` | vert |
| `ruff format --check .` | vert (131 fichiers) |
| `mypy` | vert (13 fichiers) |
| `pytest --cov --ignore=tests/ui` | 1357 réussis, 8 ignorés (root), 13 échecs, couverture 100 % |

Les 13 échecs sont tous dans `tests/static/test_translations.py` : `msgfmt`
absent du conteneur. Écart local connu (`MODE-AUTONOME.md` §2 point 5).

**`ruff check --select DTZ src/`** (et `--preview`) : aucun résultat.
Jugement : `app.py:170` lit l'heure par `datetime.now().astimezone()`,
donc une heure locale avec décalage, et tout le reste reçoit cette heure
en paramètre. Sur `tests/`, 21 `DTZ001`, tous voulus : heures naïves pour
tester la bascule de 04:00 sur l'heure murale, ou pour vérifier qu'une
heure naïve est refusée.

## 2. Verdict

Le cœur fait ce que dit la spec : les 45 règles des §2.1 à §2.7 du
périmètre sont implémentées et conformes, 38 testées directement. Dates
saines (04:00, changements d'heure, minuit, bissextiles, semaine 53) et
passage du jour déterministe prouvé. Aucun constat bloquant. Les trois
plus graves : ME1, le refus d'un texte vide n'existe que dans `ui/`, en
cinq endroits, sans test ; ME2, un retour à la ligne dans une tâche casse
la copie texte ; ME3, la recherche ne trouve pas « œuf » en tapant « oeuf ».

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| ME1 | À corriger | prouvé | `session.py:236` ; `ui/day_view.py:133` | `core` accepte une tâche vide ou faite d'espaces ; seul `ui/` la refuse, en cinq endroits, sans test | non |
| ME2 | Détail | prouvé (cœur), à vérifier (saisie) | `export.py:130` | Une tâche contenant un retour à la ligne casse « une ligne par tâche » de la copie texte | non |
| ME3 | Détail | prouvé | `search.py:86-88` | La recherche ignore les lettres sans accent combinant : « oeuf » ne trouve pas « œuf », « lodz » pas « Łódź » | non |
| ME4 | Détail | prouvé | `session.py:41-43` | Le dédoublonnage du passage du jour distingue « Café » NFC et NFD | non |
| ME5 | Détail | prouvé | `stats.py:52-54` ; `merge.py:258` | Une tâche supprimée sur les deux appareils compte deux ajouts et deux suppressions | ADR 0010, « The day » |
| ME6 | Détail | prouvé | `app.py:715-731` | Un geste fait après 04:00, avant la vérification périodique, va dans la journée de la veille | docstring de `App.reread` |
| ME7 | Détail | prouvé | `app.py:549-568` | `App.search_archives` n'a aucun appelant hors tests et ne retire pas les espaces de la requête | non |
| ME8 | Détail | prouvé | `session.py:379` | `Session.reorder` n'a aucun appelant hors tests | non |
| ME9 | Détail | prouvé | tests | Règles sans test direct : récurrentes d'un jour intermédiaire, dérayer sur liste figée, priorité absente de la copie, renvoi absent des comptages | non |

## 4. Fiches

### ME1 : le refus d'une tâche vide vit seulement dans `ui/`

- **Scénario** : `Session.add("   ", now=…)` ou `App.add("")` enregistre
  une tâche numérotée sans texte. Même chose pour `add_struck`,
  `add_to_reserve`, `add_to_tomorrow`, `add_recurring`, `edit_recurring`,
  `rename`, `rename_reserve`, `rename_tomorrow`. Un fichier qui contient
  un texte vide se recharge sans plainte (`validation.py:48-52` ne
  vérifie que le type).
- **Pourquoi** : la protection existe, mais dans `ui/` seulement, recopiée
  en cinq endroits (`day_view.py:133`, `reserve_view.py:87`,
  `tomorrow_view.py:120`, `recurring_form.py:113-118`,
  `inline_rename.py:72`), et aucun test ne la vérifie (aucune saisie vide
  dans `tests/ui/`). Le formulaire des récurrentes ne fait que griser
  « Save » : `_on_save_clicked` (`recurring_form.py:117-118`) n'a pas de
  contrôle à lui. C'est la dérive que `CLAUDE.md` §6 décrit : la
  logique remonte dans la partie non vérifiable. Une sixième entrée, ou
  le compagnon Android, devra y penser seule.
- **Preuve** (test jetable, échoue) :

  ```python
  def test_core_refuses_an_empty_task() -> None:
      session = Session(Day(date=D24))
      try:
          session.add("   ", now=STAMP)
      except ValueError:
          return
      raise AssertionError("core stored a blank task")
  ```

  Résultat : `AssertionError: core stored a blank task`.

- **Piste** : un contrôle unique dans `core` (texte vide après `strip()`
  refusé par `ValueError`), testé ; `ui/` garde son retour silencieux.
  Décider d'abord si `core` enregistre le texte tel quel ou retiré de ses
  espaces (§2.3 dit « telle quelle »).
- **Effort** : S.
- **Contre-vérification** : confirmé. Aucun utilisateur n'y arrive
  aujourd'hui par l'écran ; le risque vient d'un autre appelant ou d'un
  fichier écrit par un autre appareil. « À corriger » reste défendable,
  dans le haut de la fourchette.

## 5. Livrables propres à l'axe : tableau règle, code, test

Limité aux règles des §2.1 à §2.7 qui touchent le périmètre. Les règles
d'interface pure de §2.3 (confirmation, félicitations, chiffres affichés)
relèvent de l'axe 3. « Indirect » : vrai par construction, sans test qui
le dise.

| # | Règle | Code | Test | Impl. | Testée | Conforme |
|---|---|---|---|---|---|---|
| 1 | §2.1.1-2 Dictée une par une, liste numérotée | `session.py:236` | `test_add_assigns_sequential_numbers` | oui | oui | oui |
| 2 | §2.1.3 Figer bloque ajout, tirage, retour de Demain | `session.py:237,252,471,605` | `test_add_on_a_frozen_list_is_refused`, `test_draw_is_refused_while_the_day_is_frozen`, `test_move_to_today_is_refused_on_a_frozen_list` | oui | oui | oui |
| 3 | §2.1.3 Rayer, dérayer, renommer, priorité, supprimer, réordonner restent possibles | `session.py:266-406` (aucun contrôle du verrou) | `test_strike_rename_delete_reorder_work_while_frozen`, `test_marking_is_allowed_on_a_frozen_list_and_a_struck_task` ; dérayer : aucun | oui | partiel (ME9) | oui |
| 4 | §2.1.4-5 Rayées en haut, en cours dessous | `session.py:226` | `test_view_is_the_struck_block_then_the_active_tasks` | oui | oui | oui |
| 5 | §2.1.6 Renommer, déplacer sans discussion | `session.py:282,392` | `test_rename_changes_the_text_and_keeps_the_number`, `test_move_before_*` | oui | oui | oui |
| 6 | §2.2 Journal : id, numéro, origine, horodatage, texte | `session.py:297`, `models.py:367` | `test_delete_moves_a_full_entry_to_the_journal` | oui | oui | oui |
| 7 | §2.2 Supprimée : ni copie, ni recherche | `export.py:120`, `search.py:91` | `test_a_deleted_task_never_appears`, `test_a_deleted_task_is_never_matched` | oui | oui | oui |
| 8 | §2.2 Statistiques : un nombre, jamais un contenu | `stats.py:22-58` | indirect (`DayCounts` n'a que des entiers) | oui | indirect | oui |
| 9 | §2.2 Annulation : restauration à l'identique, entrée retirée | `session.py:319-377` | `test_undo_*` (9) | oui | oui | oui |
| 10 | §2.3 Entrée cryptique enregistrée telle quelle | `session.py:239` | `test_add_stores_text_verbatim`, `test_cryptic_text_is_stored_verbatim` | oui | oui | oui |
| 11 | §2.3 Pas de tri automatique | aucun tri dans `core` | indirect | oui | indirect | oui |
| 12 | §2.4 Maj+Entrée : ajout déjà rayé | `session.py:244` | `test_add_struck_*` (5) | oui | oui | oui |
| 13 | §2.4 Numéro donné à l'entrée dans la journée ; aucun dans Demain | `session.py:239,476,612-630` ; `models.py:238` | `test_draw_assigns_the_next_number`, `test_move_to_today_gives_the_next_number_at_the_end`, `test_prepared_tasks_enter_after_the_recurring_ones_in_their_order`, `test_prepared_task_has_no_number_and_no_strike` | oui | oui | oui |
| 14 | §2.4 Numéro jamais changé ni réattribué | `session.py` (aucune écriture de `num`) | `test_a_deleted_number_is_never_reused`, `test_undo_does_not_reuse_the_freed_number`, `test_send_to_reserve_never_reuses_the_number`, `test_move_to_tomorrow_leaves_no_trace_and_never_reuses_the_number` | oui | oui | oui (exception d'annulation après fusion, ADR 0010) |
| 15 | §2.4 Ordre d'affichage indépendant du numéro | `session.py:379-406` | `test_reorder_applies_a_permutation`, `test_marking_a_task_keeps_the_order_and_the_numbers` | oui | oui | oui |
| 16 | §2.5 Ordre de la réserve : fin de liste, deux groupes au passage | `session.py:429,451,852-902` | `test_add_to_reserve_appends_with_the_given_date`, `test_rollover_appends_reserve_tasks_then_day_tasks_in_day_order` | oui | oui | oui |
| 17 | §2.5 Tirage = déplacement, `source_id` gardé | `session.py:470` | `test_draw_moves_the_item_into_the_day` | oui | oui | oui |
| 18 | §2.5 Renvoi manuel : cinq règles | `session.py:488,924` | `test_send_to_reserve_*` (8) | oui | oui | oui |
| 19 | §2.5 Renvoi et décalage : absents des comptages §2.6 | `stats.py:52` (tâche hors de `day.tasks`) | aucun | oui | indirect (ME9) | oui |
| 20 | §2.5 Priorité : marqueur seul, suit la tâche partout | `session.py:287,437,475,531,592,864,884` | `test_core_priority` (19) | oui | oui | oui |
| 21 | §2.5 Priorité absente des statistiques et de la copie | `stats.py`, `export.py` (champ jamais lu) | aucun | oui | indirect (ME9) | oui |
| 22 | §2.5 Récurrentes injectées au passage du jour | `session.py:696,762` | `test_recurring_are_injected_for_the_new_days_weekday` | oui | oui | oui |
| 23 | §2.5 Une semaine sur deux, `null` = chaque semaine | `recurrence.py:93-110`, `models.py:338` | `test_core_every_other_week` (22) | oui | oui | oui |
| 24 | §2.5 Tâche préparée : champs, origine, jamais récurrente | `models.py:238-280` | `test_prepared_task_*` (6) | oui | oui | oui |
| 25 | §2.5 Demain : gestes, sans dédoublonnage, sans verrou | `session.py:520-558` | `test_core_tomorrow:32-106` | oui | oui | oui |
| 26 | §2.5 Trois gestes d'entrée, deux de sortie | `session.py:560-640` | `test_core_tomorrow:120-318` | oui | oui | oui |
| 27 | §2.5 Récurrentes affichées dans Demain : référence + 1, parité | `session.py:724`, `app.py:1247` | `test_recurring_due_tomorrow_*` (4) | oui | oui | oui |
| 28 | §2.5 Demain hors statistiques, copie, archives | `session.py:761-772` | `test_prepared_tasks_never_reach_the_old_days_steps` | oui | oui | oui |
| 29 | §2.5 Date de référence locale, bascule 04:00, sans compensation | `session.py:36`, `app.py:170` | `test_core_rollover:34-51,365-404`, `test_core_rollover_deterministic:598-651` | oui | oui | oui |
| 30 | §2.5 Passage, étapes 1 à 7 | `session.py:747-902` | `test_core_rollover:71-304` | oui | oui | oui |
| 31 | §2.5 Plusieurs jours : une fois, sous sa date, récurrentes du seul jour courant | `session.py:747,762` | `test_multi_day_*` (3) ; récurrentes : seulement avec un modèle quotidien (`test_rolling_over_through_an_intermediate_date_gives_the_same_items`) | oui | partiel (ME9) | oui |
| 32 | §2.5 Passage déterministe | `session.py:79,747-850` | `test_core_rollover_deterministic` (43 fonctions) | oui | oui | oui |
| 33 | §2.5 Écriture différée | `app.py:527-543,641-663` | `test_open_runs_a_due_rollover_in_memory_and_writes_nothing`, `test_the_timer_rollover_writes_nothing`, `test_the_first_gesture_writes_the_archive_then_the_main_file_once` | oui | oui | oui |
| 34 | §2.5 Aucun passage anticipé | `session.py:743` | `test_roll_over_when_not_due_raises` | oui | oui | oui |
| 35 | §2.6 Ajoutées, rayées, supprimées, renvoyées | `stats.py:35-58` | `test_core_stats` (6) | oui | oui | oui, sauf ME5 (limite connue) |
| 36 | §2.6 Tâche préparée comptée à son entrée seulement | `stats.py:52` | indirect | oui | indirect | oui |
| 37 | §2.7.1 Retour en réserve avec le texte renommé | `session.py:862,936` | `test_a_renamed_reserve_task_returns_with_the_new_text` | oui | oui | oui |
| 38 | §2.7.2 `weekdays` jamais vide | `models.py:334` | `test_recurring_item_rejects_empty_weekdays`, `test_edit_recurring_rejects_invalid_weekdays_and_keeps_the_old` | oui | oui | oui |
| 39 | §2.7.3 Supprimer une tâche tirée détruit l'item | `session.py:297` | `test_a_deleted_reserve_task_does_not_return_to_the_reserve` | oui | oui | oui |
| 40 | §2.7.4 Seul le passage du jour dédoublonne | `session.py:426,876-889` | `test_add_to_reserve_never_de_duplicates`, `test_day_tasks_are_deduped_on_trimmed_casefolded_text`, `test_internal_spaces_are_not_normalised_for_the_dedup` | oui | oui | oui, sauf ME4 |
| 41 | §2.7.5 Archive sous la date du jour archivé | `session.py:773` (renvoie l'ancien jour) | `test_multi_day_archives_one_file_under_the_old_date` | oui | oui | oui |
| 42 | §2.7.6 Horodatages avec décalage | `models.py:191,389`, `session.py:46` | `test_struck_task_round_trips_and_keeps_the_offset`, `test_*_rejects_a_naive_*` | oui | oui | oui |
| 43 | §2.7.7 Parité depuis un lundi fixe, lundi calculé dans `core`, conservé | `recurrence.py:88-142` | `test_core_every_other_week` | oui | oui | oui |
| 44 | §2.7.8 Un doublon prioritaire marque l'item existant | `session.py:882-889` | `test_a_marked_duplicate_*`, `test_an_unmarked_duplicate_never_clears_a_priority` | oui | oui | oui |
| 45 | §2.7.9 Suppression dans Demain définitive | `session.py:543` | `test_delete_from_tomorrow_leaves_no_journal_entry` | oui | oui | oui |

§2.7.10 (sauvegarde avant migration) relève de `storage.py`, axe 2 : non
examiné.

**Code sans règle des §2.1 à §2.7** : `App.search_archives` et
`Session.reorder`, sans appelant hors tests (ME7, ME8). Le reste du code
sans règle ici (fusion, traces, `_keep_one`, annulation à plusieurs
entrées) suit l'ADR 0010.

**Règle sans code** : aucune trouvée.

## 6. Détails

- **ME2** : `Session.add("first line\nsecond line")` puis `day_text` donne
  `['[ ] 1  first line', 'second line', '[ ] 2  next']`. Un champ GTK 4
  colle un texte multiligne tel quel tant que `truncate-multiline` vaut
  `false` (valeur par défaut, jamais réglée dans `data/`) : à vérifier à
  l'écran (section 11). Piste : remplacer les fins de ligne par une
  espace à la saisie, dans `core` avec ME1.
- **ME3** : `fold` (NFKD puis retrait des marques combinantes) ne touche
  pas aux lettres qui n'ont pas de décomposition : `œ`, `æ`, `ł`, `ø`,
  `đ`. Pour un francophone, « oeuf » ne trouve pas « œuf », ni « coeur »
  « cœur » (et l'inverse). Prouvé par test jetable.
- **ME4** : `_norm` ne normalise pas l'Unicode. « Café » saisi en NFC et
  en NFD donne deux items de réserve. Rare sous GTK (saisie en NFC),
  possible par copier-coller. Piste : `unicodedata.normalize("NFC")`
  dans `_norm`, accents gardés.
- **ME5** : le journal fusionne par `(id, deleted_at)` : une tâche
  supprimée à deux heures différentes sur deux appareils donne
  `DayCounts(added=2, struck=0, deleted=2, to_reserve=0)` pour une seule
  tâche. Limite écrite dans l'ADR 0010 ; la docstring de `stats.py` ne
  la mentionne pas.
- **ME6** : horloge à 08:00 le lendemain, fichier inchangé, aucun `poll`
  encore : `App.add` range la tâche dans la journée de la veille ; le
  `poll` suivant l'archive sous la veille et la renvoie en réserve (ou
  dans l'archive si elle était rayée). Fenêtre de 5 secondes au plus
  (relecture), 60 si la lecture échoue. Voulu (« the gesture applies to
  the day on screen »), mais §2.5 ne le dit pas : question 1.
- **ME7** : `App.search_archives(" lait ")` renvoie `[]` alors que
  `search_archives("lait")` trouve le jour ; la docstring de
  `search.day_matches` demande une requête « already-stripped ». L'écran
  appelle `archive_matches` après `strip()`, donc aucun effet visible
  aujourd'hui. Sur-ingénierie : à retirer, ou à faire `strip()` lui-même.
- **ME8** : `Session.reorder` (permutation complète) n'est appelé que par
  des tests ; l'application n'utilise que `move_before`. Code plus
  général que le besoin.
- **ME9** : tests manquants, chacun de taille S : modèles dus seulement un
  jour intermédiaire non injectés (test jetable vert,
  `test_multi_day_injects_only_the_opening_day_templates`) ; dérayer sur
  une liste figée ; priorité absente de `day_text` ; tâche renvoyée ou
  décalée absente de `day_counts`.
- `reference_date` et `rollover_due` acceptent une heure naïve, alors que
  `_stamp` et `utc` la refusent. Sans effet (l'horloge réelle a toujours
  un décalage), mais le contrat n'est pas le même partout.


**Code des tests jetables** (`tests/revue_jetable/`, supprimé ; les
imports sont ceux de `rature.core`, `PARIS = ZoneInfo("Europe/Paris")`,
`STAMP` une heure de Paris du 24 août 2026, `D24 = date(2026, 8, 24)`).
Ceux qui échouent prouvent ME2 à ME7 ; les autres, verts, confirment les
points forts.

```python
def test_same_result_whatever_the_opening_hour_and_offset() -> None:  # vert
    moments = [
        datetime(2026, 8, 25, 4, 0, tzinfo=PARIS),
        datetime(2026, 8, 25, 23, 59, tzinfo=PARIS),
        datetime(2026, 8, 25, 9, 0, tzinfo=timezone(timedelta(hours=-10))),
        datetime(2026, 8, 26, 3, 59, tzinfo=timezone(timedelta(hours=14))),
    ]
    base = _filled_session()  # récurrente, tirage, ajout, rayée, supprimée, Demain
    results = []
    for moment in moments:
        session = copy.deepcopy(base)
        old = session.roll_over(moment)
        results.append((Store.from_session(session).to_dict(), old.to_dict()))
    assert all(result == results[0] for result in results)


def test_multi_day_injects_only_the_opening_day_templates() -> None:  # vert
    session = Session(Day(date=D24))
    for weekday in range(7):
        session.add_recurring(f"day {weekday}", [weekday], now=STAMP)
    session.roll_over_to(date(2026, 8, 29))
    assert [t.text for t in session.day.tasks] == ["day 5"]


def test_every_other_week_alternates_across_leap_day_and_iso_53() -> None:  # vert
    item = RecurringItem(
        text="x", weekdays=[3], every_other_week_from=date(2026, 12, 21)
    )
    thursdays = [date(2026, 12, 24) + timedelta(weeks=n) for n in range(80)]
    assert [is_due(item, d) for d in thursdays] == [n % 2 == 0 for n in range(80)]


def test_a_newline_in_a_task_breaks_the_one_line_per_task_copy() -> None:  # ME2
    session = Session(Day(date=D24))
    session.add("first line\nsecond line", now=STAMP)
    session.add("next", now=STAMP)
    assert len(day_text(session).split("\n")[2:]) == 2  # 3


def test_search_folds_letters_without_a_combining_mark() -> None:  # ME3
    for written, typed in (
        ("Un œuf", "oeuf"),
        ("Łódź", "lodz"),
        ("Øresund", "oresund"),
    ):
        assert typed in fold(written)  # 'oeuf' in 'un œuf' : faux


def test_rollover_dedup_treats_nfc_and_nfd_as_different_texts() -> None:  # ME4
    nfc, nfd = (unicodedata.normalize(f, "Café") for f in ("NFC", "NFD"))
    session = Session(Day(date=D24), reserve=[ReserveItem(text=nfc, created=D24)])
    session.add(nfd, now=STAMP)
    session.roll_over_to(date(2026, 8, 25))
    assert len(session.reserve) == 1  # 2


def test_a_task_deleted_on_both_devices_counts_once() -> None:  # ME5
    session = Session(Day(date=D24))
    task = session.add("shared", now=STAMP)
    here, there = copy.deepcopy(session), copy.deepcopy(session)
    here.delete(task.id, now=STAMP)
    there.delete(task.id, now=STAMP + timedelta(minutes=5))
    counts = day_counts(merge_days(here.day, there.day))
    assert (counts.added, counts.deleted) == (1, 1)  # (2, 2)


def test_a_gesture_after_four_before_the_timer_lands_in_the_old_day(
    data_dir,
) -> None:  # ME6, vert
    clock = [datetime(2026, 8, 24, 22, 0, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: clock[0])
    app.add("evening")
    clock[0] = datetime(2026, 8, 25, 8, 0, tzinfo=PARIS)
    task = app.add("dictated at 08:00")  # aucun poll encore
    assert app.session.day.date == D24 and task in app.session.day.tasks
    app.poll()
    assert task.text in [i.text for i in app.session.reserve]


def test_search_archives_does_not_strip_the_query(data_dir) -> None:  # ME7
    clock = [datetime(2026, 8, 24, 10, 0, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: clock[0])
    app.add("lait")
    clock[0] = datetime(2026, 8, 25, 10, 0, tzinfo=PARIS)
    app.ensure_day()
    app.add("x")  # le premier geste écrit l'archive
    assert app.search_archives(" lait ") == [D24]  # []
```

Autres tests jetables verts : date de référence au 29 février et à
minuit, lundi d'un dimanche 02:00, récurrente modifiée ou supprimée
(journée en cours intacte, effet au passage suivant), emoji et texte de
100 000 caractères relus à l'identique, texte supprimé absent de la
recherche et de la copie, passage du jour par `App` identique à 04:01 et
à 23:01.

## 7. Points forts à ne pas casser

- Une seule horloge injectable (`App.clock`), lue dans `app.py` et nulle
  part dans `session.py` : tout le métier se teste à heure fixe.
- `reference_date` soustrait 4 heures à l'heure murale : changement
  d'heure, minuit et années bissextiles tombent juste sans code spécial.
- Parité calculée en semaines depuis un lundi fixe, avec division
  entière : juste avant le lundi stocké et à travers la semaine 53.
- `roll_over_to` ne lit aucune horloge : même résultat à 04:00 ou 23:59,
  dans tous les fuseaux (test jetable vert sur quatre heures et trois
  décalages).
- Chaque règle de §2.7 a son test nommé d'après elle.

## 8. Questions pour VertOurs

1. Un geste fait juste après 04:00, avant la vérification périodique,
   doit-il aller dans la journée affichée (la veille, comportement
   actuel) ou dans la nouvelle journée (§2.5, « une liste remplie à 01:00
   appartient à la veille », et donc une tâche dictée à 04:01 au jour
   même) ?
2. Une tâche vide ou faite d'espaces doit-elle être refusée par `core`
   (ME1) ? Et les espaces de début et de fin : retirés par `core`, ou
   gardés « tels quels » (§2.3) comme aujourd'hui quand on contourne
   l'écran ?
3. La recherche doit-elle rapprocher « oe » et « œ », « ae » et « æ »
   (ME3) ? §3.13 parle d'accents ; une ligature n'en est pas un.
4. Une horloge système avancée par erreur (année suivante) fait passer
   le jour vers cette date, puis plus aucun passage jusqu'à elle : les
   tâches s'accumulent dans une journée datée du futur. Accepté, ou
   faut-il un garde-fou ?

## 9. Vu en passant, hors de cet axe

- Axe 1 : `_tomorrow_traces_for` reconduit aussi les traces `tomorrow`
  posées par l'étape 7 du passage précédent ; elles deviennent des traces
  `day` d'identifiants absents de la journée (sans effet constaté,
  fichier plus lourd).
- Axe 3 : aucune saisie vide, ni retour à la ligne collé, n'est testé dans
  `tests/ui/` (lié à ME1 et ME2).
- Axe 2 : `app.py:505` compare la date locale de `written_at` (horloge)
  à `file.day.date` : le seuil de 30 jours de la copie privée dépend du
  fuseau de l'appareil.

## 10. Constats écartés par la contre-vérification

Aucun. Seul ME1 relevait de la contre-vérification (aucun constat
bloquant) ; un sous-agent neuf l'a confirmé dans le code, avec deux
précisions reprises dans sa fiche (`add_struck` et `edit_recurring`
acceptent aussi un texte vide ; le formulaire des récurrentes ne fait
que griser son bouton).

## 11. Non vérifiable ici : test manuel pour VertOurs

- [ ] Coller un texte de deux lignes dans le champ du jour, de la réserve,
      de Demain, puis « Copy » : la tâche tient-elle sur une ligne ?
- [ ] Taper une tâche à 04:00 pile, puis attendre une minute : où est-elle ?
- [ ] Ouvrir le capot du portable après 04:00, taper une tâche aussitôt,
      sans verrouillage d'écran : reste-t-elle dans le jour affiché ?
- [ ] Changer de fuseau horaire système avec Rature ouvert, puis passer
      04:00 du nouveau fuseau : le jour passe-t-il sans redémarrer ?
- [ ] Chercher « oeuf » dans les archives après avoir saisi « œuf »
      (copié depuis un navigateur).
