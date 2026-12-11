# Revue de code 02 : persistance, migrations et pannes

> **EN COURS.** Rapport rempli point par point de la checklist. Points 1 à 3
> faits ; 4 à 6, contre-vérification et verdict à venir. Ne pas en tirer de
> conclusion avant que cette ligne disparaisse.

## 1. En-tête

- Axe : 2 sur 8, persistance, migrations et pannes sur un seul appareil
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du
  6 décembre 2026)
- Branche du rapport : `review/02-persistance`
- Rapports repris : `REVUE-CODE-01-SYNCHRO.md` (axe 1, constats SY…) et
  `REVUE-AXE-0.md` (axe 0, constats C…). Leurs constats sont cités par
  leur ID, pas refaits. SY2/C6 et SY4/C5 ont un correctif en cours ailleurs :
  pas re-signalés
- Fichiers lus en entier : `core/storage.py` (695 lignes),
  `core/migrations.py` (154), `core/validation.py` (92), `core/models.py`
  (454), `logging_setup.py` (53), `core/app.py` lignes 1 à 1000 (le reste :
  les gestes, parcourus), ADR 0003 et 0005, ADR 0009 (addenda du
  1er novembre, du 17 novembre et du 6 décembre, sections « Unreadable or
  missing file » et « Strict type validation »), spec §2.7.10 et §2.9,
  `STATE.md` (« Avancement » seulement)
- Lus en partie : `core/session.py` (`Day`, `from_dict`, `roll_over`),
  `ui/application.py` (lignes 100 à 330 : messages de §3.6),
  `ui/window.py` (`_perform`, relectures, bannière, fermeture), la liste
  des tests de `test_core_storage`, `test_core_migrations`,
  `test_core_no_hard_link`, `test_core_private_copy`,
  `test_core_validation`, `tests/conftest.py`,
  `tests/data/formats/generate.py`
- Issues ouvertes qui touchent l'axe : #248 (saisie gardée après un échec
  d'écriture), #249 (`copy_aside` sur un lien symbolique cassé)
- Contrôles de référence (venv local, Python 3.13.18, conteneur en root) :
  - `ruff check .` : vert ; `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont dans
    `tests/static/test_translations.py` (`msgfmt` absent du conteneur,
    écart connu). Les 8 tests ignorés le sont parce que le conteneur tourne
    en root, qui ignore les droits : les pannes de droits de cette revue
    sont donc simulées par monkeypatch, jamais par `chmod`
- Tests jetables : `tests/revue_jetable/`, jamais commités, supprimés en
  fin de session ; le code utile est recopié dans les fiches et l'annexe

## 2. Verdict

À venir.

## 3. Tableau des constats

Provisoire (points 1 à 3).

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà vu |
|---|---|---|---|---|---|
| PE1 | À corriger | Prouvé | `core/app.py:688-691`, `core/app.py:961-984`, `ui/window.py:691` | Un geste dont l'écriture a échoué n'est réessayé que par le geste suivant : la minuterie réessaie une fusion, jamais un geste, même disque réparé. Fermer la fenêtre ensuite perd tout ce qui a été fait depuis l'échec, sans écriture tentée ni avertissement | En partie : limite écrite en §2.9 (« n'existe qu'en mémoire ») ; #248 (double ajout). Le non-réessai et la perte à la fermeture ne sont écrits nulle part |
| PE2 | À corriger | Prouvé | `core/storage.py:194-197`, `ui/window.py:487-489`, `core/app.py:414` | Un échec d'écriture ne dit jamais pourquoi : le journal donne le chemin, jamais l'erreur (`ENOSPC`, `EACCES`, `EROFS`…). Trois échecs n'écrivent même aucune ligne : archive illisible, `fsync` du dossier, ouverture du dossier. La fenêtre rattrape l'`OSError` d'un geste sans la journaliser | En partie : SY10 parle des lectures et écritures réussies, pas de la cause des échecs |
| PE3 | Détail | Prouvé | `core/storage.py:193-201` | `fsync` du dossier en échec après `os.replace` : le fichier est écrit mais l'écriture est déclarée en échec (bannière), l'empreinte reste l'ancienne, la copie privée garde un geste de retard, aucune ligne au journal. Se répare à la relecture suivante | Oui, axe 1 « vu en passant » (soupçon) : prouvé ici |
| PE4 | Détail | Prouvé | `core/app.py:898-910` | Avant un geste, toute `OSError` de la relecture devient « Rature cannot reach its data folder » avec « Choose a Folder… », y compris un disque plein pendant la sauvegarde avant migration d'un fichier qu'un autre appareil a écrit dans un format plus ancien | Voisin de C9 (pCloud pas prêt pris pour un dossier perdu) |
| PE5 | Détail | Prouvé | `core/app.py:227-233` | Un JSON très imbriqué (plus de mille niveaux) lève `RecursionError`, qu'aucun appelant ne rattrape : au démarrage, pas de message ; pendant la minuterie, l'exception sort d'un rappel GLib. Fichier fabriqué seulement | Non |
| PE6 | Détail | Prouvé | `core/storage.py:186`, `core/app.py:983` | Un texte avec un demi-caractère UTF-16 échappé (`\ud83d`) se charge, puis toute écriture lève `UnicodeEncodeError`, prise par la fenêtre pour un « refused business command ». Le fichier ne s'écrit plus jamais. Fichier modifié à la main seulement | Non |
| PE7 | Détail | Prouvé | `core/migrations.py:51-53`, `core/migrations.py:68-70` | Les migrations 1 → 2 et 2 → 3 changent un `{}` ou un `""` en liste vide, en silence ; la 4 → 5 le laisse à la validation, qui le refuse. Une archive ancienne abîmée s'affiche vide au lieu d'illisible | Non |
| PE8 | Détail | Prouvé | `core/session.py:174-189`, `core/models.py` (`from_dict`) | Validation des types, pas de la cohérence : deux tâches de même identifiant, ou un compteur en retard sur les numéros, se chargent ; la tâche suivante reprend alors un numéro existant | Non |

## 4. Fiches des constats bloquants et à corriger

À venir.

## Annexe A. Résultats par point de la checklist

Harnais commun aux tests jetables :

```python
PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)

class Clock:
    def __init__(self): self.now = START
    def __call__(self): return self.now
    def tick(self, **kwargs): self.now += timedelta(**kwargs)

def fail(code):
    def raiser(*_a, **_k):
        raise OSError(code, os.strerror(code))
    return raiser
```

### A.1 Panne à chaque étape d'une écriture (point 1)

Un appareil écrit « A », puis le geste « B » tombe en panne à une étape.
Ensuite : la panne disparaît, une relecture de la minuterie, puis
l'application est fermée et rouverte.

| Étape en panne | Disque après | Lisible | Temporaire laissé | Empreinte = disque | Copie privée | Après la minuterie | Après réouverture |
|---|---|---|---|---|---|---|---|
| Création du temporaire, `ENOSPC` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `fsync` du fichier, `EIO` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `os.replace`, `EPERM` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `os.replace`, `ENOSPC` | A | Oui | Non | Oui | A | Échec affiché, disque A | **A (B perdu)** |
| `fsync` du dossier, `EIO` | A, B | Oui | Non | **Non** | **A** | Échec levé côté `App` | A, B |
| Ouverture du dossier, `EACCES` | A, B | Oui | Non | **Non** | **A** | Échec levé côté `App` | A, B |

Le fichier reste lisible à chaque étape, sans temporaire orphelin :
l'écriture atomique tient. Avant le remplacement, mémoire et disque restent
cohérents (la mémoire a un geste d'avance, marqué `write_failed`). Après le
remplacement, c'est l'inverse : disque juste, état faux (PE3).

```python
@pytest.mark.parametrize("step", list(STEPS))
def test_a_failed_gesture_write_at_each_step(step, data_dir, monkeypatch):
    clock = Clock()
    app = App.open(data_dir, clock=clock)
    app.add("A")
    with monkeypatch.context() as mp:
        STEPS[step](mp)           # monkeypatch of os.replace, os.fsync, os.open…
        with pytest.raises(OSError):
            app.add("B")
    disk = storage.load(data_dir=data_dir)            # readable at every step
    clock.tick(seconds=5)
    app.poll()
    reopened = App.open(data_dir, clock=clock)
```

Pannes pendant l'écriture des archives (passage du jour en attente) :

| Scénario | Résultat |
|---|---|
| Deux archives en attente, la seconde échoue (`ENOSPC`) | La première est écrite et sort de la file, `data.json` intact, la seconde reste en attente. Tué puis rouvert : l'archive se fusionne avec elle-même, aucun doublon, la réserve juste |
| Archive écrite, `data.json` en échec, tué | Rouvert le lendemain : l'archive est refusionnée à l'identique (passage du jour déterministe), réserve et journée justes. Seul le geste du jour est perdu (PE1) |
| Archive existante illisible (`EIO`) | Rien n'est écrit, la bannière s'affiche, **aucune ligne au journal** (PE2) |

### A.2 Lecture (point 2)

| Contenu de `data.json` | Résultat |
|---|---|
| Chacun des 2 204 préfixes d'un vrai fichier de 2 205 octets (version 5, tous les types d'éléments) | 2 204 « illisible », le fichier entier se charge |
| Vide, saut de ligne seul, 64 octets nuls | Illisible |
| Latin-1, UTF-16, UTF-8 avec BOM | Illisible (refusé, jamais mal lu) |
| `[]`, `null`, `"data"` | Illisible |
| `version` : `5.0`, `"5"`, `0`, 5 000 chiffres, `NaN` | Illisible |
| `version` : 6 | « Version plus récente » (`FutureVersionError`) |
| Champ inconnu, en tête ou dans un élément ; champ manquant | Illisible |
| Chaque valeur d'un vrai fichier remplacée par chacune de 13 valeurs (`null`, booléen, entiers, flottant, textes, date impossible, listes, objets) : environ 2 000 fichiers | **Aucun plantage** : soit illisible, soit chargé avec une valeur du bon type |
| Imbrication de 100 000 crochets | **`RecursionError` non rattrapée** (PE5) |
| `"text": "call \ud83d"` | Se charge ; toute écriture échoue ensuite (PE6) |
| Deux tâches de même `id` ; `counter` à 1 | Se chargent ; numéro en double au geste suivant (PE8) |
| Format plus ancien | Voir A.3 |

```python
def test_every_prefix_of_a_real_file_is_refused(data_dir):
    full = real_v5(data_dir)            # a real file, every kind of entry
    storage.forget_private_copy()
    results = Counter(outcome(data_dir, full[:size]) for size in range(len(full)))
    assert results == {"unreadable": len(full) - 1, "loaded": 1}

def test_every_field_with_every_wrong_type(data_dir):
    full = json.loads(real_v5(data_dir))
    for path in _paths(full):           # every key and index, recursively
        for value in VALUES:
            data = copy.deepcopy(full); _set(data, path, value)
            assert not outcome(data_dir, json.dumps(data).encode()).startswith("CRASH")
```

### A.3 Migrations (point 3)

| Essai | Résultat |
|---|---|
| Les 7 échantillons de `tests/data/formats/` (versions 1 à 5), ouverts le jour même puis un geste | Chaque champ de chaque tâche, suppression, item de réserve, récurrente et tâche préparée est identique avant et après, en mémoire puis sur le disque. `data.json.v<N>.bak` égal octet pour octet à l'original, droits `0o600`, aucun pour la version 5. Archives intactes et lisibles |
| Les mêmes, ouverts le lendemain | Le passage du jour archive toutes les tâches et suppressions de l'échantillon |
| Tué juste avant le lien de la sauvegarde | Temporaire `.data.json.v4.bak.<pid>.tmp` laissé ; au lancement suivant il est supprimé et la sauvegarde refaite, entière |
| Lien refusé, tué au milieu de la création exclusive | **Sauvegarde tronquée** (2 363 octets sur 4 726), gardée au lancement suivant ; après le premier geste, plus aucune copie entière du fichier version 4. Limite écrite (ADR 0009, addendum du 6 décembre ; §2.7.10) |
| Migrations 1 → 2 et 2 → 3 sur `{}` ou `""` | Deviennent `[]` (PE7) ; la 4 → 5 laisse la valeur, refusée ensuite |

```python
@pytest.mark.parametrize("tag", TAGS)
def test_a_real_sample_keeps_every_field_through_open_and_write(tag, tmp_path):
    folder = tmp_path / "data"
    shutil.copytree(FORMATS / tag, folder)
    original = (folder / "data.json").read_bytes()
    raw = json.loads(original)
    app = App.open(folder, clock=lambda: SAME_DAY)
    assert _store_view(Store.from_session(app.session)) == _raw_view(raw)
    app.add("after the migration")
    ...
    if raw["version"] < 5:
        assert (folder / f"data.json.v{raw['version']}.bak").read_bytes() == original
```

Le processus tué l'est par `SIGKILL` dans un sous-processus, au point
voulu (remplacement de `os.link`, ou d'un `write` qui n'écrit que la
moitié du contenu).
