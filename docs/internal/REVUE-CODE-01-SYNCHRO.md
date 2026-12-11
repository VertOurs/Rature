# Revue de code 01 : synchro et fusion entre appareils

## 1. En-tête

- Axe : 1 sur 8, synchro et fusion entre appareils
- Date : 11 décembre 2026
- Commit revu : `151a86ffe74b41bdd813b3f6136e0683e5c46506` (main du
  6 décembre 2026, soit `v2.4.1` plus 7 commits)
- Fichiers lus en entier : `src/rature/core/merge.py` (366 lignes),
  `core/app.py` (1197), `core/storage.py` (695), `docs/SYNCING.md`,
  ADR 0010 et 0005, `CADRAGE-FUSION.md`, spec §2.9, §3.6 et §3.17
- Fichiers lus en partie : `core/session.py` (gestes, traces, passage du
  jour), `core/models.py`, `core/migrations.py`, `ui/window.py` (relecture,
  `_perform`), `ui/application.py` (messages de §3.6), ADR 0009 (essai du
  portail, addenda), spec §2.5 et §3.1 par mots-clés, les tests
  `test_core_merge`, `test_core_overwriting_sync`, `test_core_private_copy`
- Lus pour ce qui touche l'axe seulement : `ui/data_folder.py` (dialogues,
  rien qui concerne la fusion), `test_core_automatic_reread` et
  `test_core_chosen_folder` (titres des tests). `test_core_join_folder`
  (47 tests) n'est pas lu : la jonction de dossier, qui ne fusionne pas par
  décision (ADR 0010), n'est pas revue ici
- Contrôles de référence (venv local, Python 3.13) :
  - `ruff check .` : vert
  - `ruff format --check .` : vert (131 fichiers)
  - `mypy` : vert (13 fichiers)
  - `pytest --cov --ignore=tests/ui` : 1331 passés, 8 ignorés, 13 échecs,
    couverture 100 %. Les 13 échecs sont tous dans
    `tests/static/test_translations.py` et viennent de `msgfmt` absent du
    conteneur (écart local connu, MODE-AUTONOME.md §2, point 5)
- Issues ouvertes qui touchent l'axe : #242 (archives), #249 (`copy_aside`),
  #248 (saisie après un échec d'écriture). ROADMAP : chantier 10, « Idées
  relevées pendant la fusion »
- Tests jetables : 13 fichiers dans `tests/revue_jetable/`, plus ceux de la
  contre-vérification, supprimés en fin de session ; le code utile est
  recopié dans les fiches

## 2. Verdict

La fusion de `merge.py` est saine à deux appareils quand les horloges sont
justes et que les fichiers arrivent : commutative, idempotente, convergente
(400 tirages), 0 suppression ressuscitée sur 106 en essai aléatoire. Elle ne
tient pas encore le modèle KeePass. Les trois constats les plus graves :
**SY2**, « Start Empty » vide la copie privée de l'appareil, son seul filet ;
**SY3**, une date venue du futur entraîne tous les appareils, sans retour ni
alerte ; **SY1**, un geste daté par une horloge en retard est annulé à la
fusion suivante (une suppression revient).
Le symptôme « les ajouts passent, pas les suppressions » se reproduit sans
bogue de fusion, avec une synchro manuelle à écrasement : il faut deux passes
après un conflit de fichier (section 5.1). Contre-vérification : aucun
constat réfuté, plusieurs corrigés (section 10).

## 3. Tableau des constats

| ID | Gravité | Confiance | Fichier:ligne | Constat | Déjà connu |
|---|---|---|---|---|---|
| SY2 | Bloquant | Prouvé | `core/app.py:374-383`, `core/app.py:601-622` | « Start Empty » écrit la journée vide puis écrase la copie privée avec elle, sans la fusionner : les changements non synchronisés de l'appareil sont détruits. L'ADR 0010 dit l'inverse (« the copy waits for the next startup on a file ») | Non |
| SY3 | Bloquant | Prouvé | `core/merge.py:125-128`, `core/merge.py:160`, `core/app.py:465`, `core/app.py:719-721` | Un fichier daté du futur (horloge d'un appareil en avance d'un jour ou plus) fait passer tous les appareils à cette date : traces purgées, copies privées ignorées, plus de passage du jour avant cette date. Au mieux une ligne `WARNING`, et aucune si l'appareil en avance n'a fait aucun geste. Un appareil fermé y perd son dernier changement écrasé | En partie : « date venue du futur » notée au journal (ADR 0010) |
| SY1 | À corriger | Prouvé | `core/session.py:272-314`, `core/merge.py:296`, `core/merge.py:207` | Un geste est daté par l'horloge brute : fait après avoir vu la version de l'autre appareil, mais avec une horloge en retard sur le `modified` de l'élément, il est annulé à la fusion suivante (suppression qui revient, rayure ou renommage perdus), sans ligne au journal | Oui pour le principe : limite acceptée « tout repose sur l'horloge » (ADR 0010, D2). Sa conséquence sur un geste fait en connaissance de cause n'y est pas décrite |
| SY6 | À corriger | Prouvé | `core/session.py:877-889` avec `core/merge.py:125-128` | Passage du jour pendant une fusion : une tâche du jour au même texte qu'un item de réserve est écartée comme doublon, puis la fusion remplace cet item par sa version renommée ailleurs. La tâche n'existe plus nulle part | Non (l'ADR annonce un doublon possible, pas une perte) |
| SY5 | À corriger | Prouvé | `core/merge.py:216-224`, `core/merge.py:293-297` | Les traces vivent 30 jours. Une version plus vieille que cela (appareil resté ouvert en veille, ou utilisé hors ligne, ou fichier périmé qui gagne l'écrasement) ramène ce qui a été supprimé avant. Rien ne détecte une version périmée (seule la copie privée a une limite d'âge) | Non (la durée de 30 jours est connue, pas sa conséquence) |
| SY4 | À corriger | Prouvé | `core/app.py:421-425`, `core/app.py:675-686`, `core/app.py:898-920` | Fichier absent ou vide un instant : seule la minuterie de 5 s patiente 30 s. Au démarrage, avant un geste et au retour du focus, le message bloquant sort tout de suite, avec « Start Empty » comme sortie (voir SY2) | Oui : décision écrite (ADR 0010, « Automatic re-read ») ; c'est sa combinaison avec SY2 qui pose problème |
| SY7 | À corriger | Prouvé | `core/merge.py` (ensemble), aucun test à trois appareils | La fusion n'est pas associative : à trois appareils, le résultat dépend de l'ordre des fusions dans 136 tirages sur 400 (ordre des listes, numéros, journal des suppressions, et avec un passage du jour, contenu de la réserve et de la journée). Les appareils convergent quand même | Non |
| SY8 | À corriger | Prouvé | `core/app.py:961-984`, `core/app.py:737-747`, `core/app.py:601-619` | Aucune relecture juste avant le remplacement du fichier : ce qui arrive entre la lecture et `os.replace` est écrasé. La fenêtre contient l'écriture des archives et leurs `fsync` : 1 à 2 ms mesurées sur disque local, non mesurée sur disque réseau. Le rattrapage repose en entier sur la mémoire ou la copie privée de l'autre appareil | Oui : limite écrite et acceptée (§2.9, ADR 0009) |
| SY9 | À corriger | Prouvé sur un système de fichiers commun, à vérifier sur `~/pCloudDrive` | `core/app.py:349`, `core/storage.py:187`, `core/storage.py:423-451` | Dans un dossier réellement partagé (modèle KeePass), un appareil qui démarre supprime le fichier temporaire qu'un autre est en train d'écrire : l'écriture de l'autre échoue. Le nom du fichier temporaire ne dépend que du numéro de processus | Non |
| SY10 | À corriger | Probable | `core/app.py:601-623`, `core/app.py:675-698` | Le journal ne dit ni les lectures, ni les écritures de `data.json`, ni l'empreinte, ni la copie privée ; aucune ligne `DEBUG` n'existe dans le code. La copie privée n'a qu'une génération. Une perte ne se reconstitue pas après coup | Non |

## 4. Fiches des constats bloquants et à corriger

Les tests jetables partagent ce harnais (deux appareils, chacun son dossier,
son dossier d'état et son horloge ; l'outil de synchro est une copie de
fichier entier) :

```python
PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)

class World:
    def __init__(self, root, monkeypatch):
        self.root, self.now, self.monkeypatch = root, START, monkeypatch
    def tick(self, **kwargs):
        self.now += timedelta(**kwargs)

class Device:
    def __init__(self, world, name, *, skew=timedelta(0)):
        self.world, self.name, self.skew = world, name, skew
        self.data_dir = world.root / name / "data"
        self.state_home = world.root / name / "state"
        self.app = None
    def clock(self):
        return self.world.now + self.skew
    def use(self):  # its own private copy
        self.world.monkeypatch.setenv("XDG_STATE_HOME", str(self.state_home))
    def open(self):
        self.use()
        self.app = App.open(self.data_dir, clock=self.clock)
    def close(self):
        self.app = None
    def do(self, gesture):
        self.use()
        return gesture(self.app)
    def poll(self):
        self.use()
        self.app.poll()
    def texts(self, key="tasks"):
        store = Store.from_session(self.app.session).to_dict()
        return [item["text"] for item in store[key]]

def deliver(source, target, name="data.json"):
    """The sync tool overwrites target's file with source's."""
    path = target.data_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source.data_dir / name, path)

def pair(world, *, skew=timedelta(0)):
    """PC and phone sharing one file with tasks a, b, c."""
    pc, phone = Device(world, "pc"), Device(world, "phone", skew=skew)
    pc.open()
    for text in ("a", "b", "c"):
        world.tick(seconds=10)
        pc.do(lambda app, text=text: app.add(text))
    deliver(pc, phone)
    phone.open()
    return pc, phone

def task_id(device, text):
    return next(t.id for t in device.app.session.day.tasks if t.text == text)
```

### SY1. Un geste daté par une horloge en retard est annulé à la fusion

**Scénario.** Le téléphone retarde de 5 secondes sur le PC.

1. Le PC ajoute la tâche « d ». Le fichier arrive sur le téléphone, qui
   l'affiche.
2. Deux secondes plus tard, le téléphone supprime « d ». Elle disparaît du
   téléphone.
3. Le fichier du téléphone arrive sur le PC : le PC garde « d ».
4. Le fichier du PC revient sur le téléphone : « d » réapparaît. L'entrée du
   journal des suppressions a disparu aussi.

Même chose pour une rayure ou un renommage (ils sont perdus), et dans
l'autre sens (PC en retard, ou téléphone en avance).

**Pourquoi c'est un défaut.** L'appareil qui agit a vu la version de
l'autre : son geste vient après, sans ambiguïté. Il est pourtant daté
`utc(now)` (`session.py:272`, `280`, `285`, `295`, `314`), et la fusion
garde l'élément quand sa date dépasse la trace (`merge.py:296`), puis
retire l'entrée du journal (`merge.py:207`). Le geste est perdu en silence :
l'appareil qui réimpose sa version n'écrit aucune ligne, l'autre écrit
« merged the data file: 1 added » (« 1 replaced » pour une rayure ou un
renommage), plus l'avertissement « time in the future » si l'écart dépasse
5 minutes. L'ADR 0010 accepte comme limite que « tout repose sur l'horloge
des appareils » (D2) : le principe est donc connu. Ce qu'il ne décrit pas,
c'est qu'un geste fait en connaissance de cause soit annulé, ce qui heurte
sa règle 1. La règle du retour (`_enter`, `session.py:117-132`) applique
déjà le remède à un seul cas.

**Preuve.**

```python
@pytest.mark.parametrize("skew_s", [-180, -5, -1, 0])
def test_trace(world, skew_s, capsys):
    pc, phone = pair(world, skew=timedelta(seconds=skew_s))
    world.tick(minutes=5)
    pc.do(lambda app: app.add("d"))
    deliver(pc, phone)
    phone.poll()
    world.tick(seconds=2)
    phone.do(lambda app: app.delete(task_id(phone, "d")))
    deliver(phone, pc); pc.poll()
    deliver(pc, phone); phone.poll()
    print(skew_s, pc.texts(), phone.texts())
```

```text
phone clock -180 s   pc=['a','b','c','d'] phone=['a','b','c','d']   deletions: 0
phone clock   -5 s   pc=['a','b','c','d'] phone=['a','b','c','d']   deletions: 0
phone clock   -1 s   pc=['a','b','c']     phone=['a','b','c']       deletions: 1
phone clock   +0 s   pc=['a','b','c']     phone=['a','b','c']       deletions: 1
```

Deux autres tests échouent de la même façon : téléphone en avance de
3 minutes qui renomme, PC qui supprime une minute après (la tâche revient
des deux côtés) ; téléphone en retard de 3 minutes qui raye une tâche que le
PC vient de renommer (la rayure est perdue).

**Portée mesurée.** Il faut que le geste tombe moins de « l'écart
d'horloge » après la dernière modification de l'élément ailleurs. Essai
aléatoire à deux appareils (40 graines, environ 105 suppressions) : 0
résurrection sans écart, 1 avec 5 s, 60 s ou 300 s de retard. Rare avec des
horloges réglées par le réseau (écart sous la seconde), systématique si une
horloge est fausse de plusieurs minutes. D'où « à corriger » et non
« bloquant » : la perte est réelle et muette, mais hors d'atteinte tant que
les horloges sont justes.

**Piste.** Dater chaque geste au plus tard de « maintenant » et de la date
déjà portée par l'élément plus une microseconde ; dater une trace de retrait
après le `modified` de l'élément retiré. Ajouter un test à horloges
décalées.

**Effort.** S à M (une règle dans `Session`, des tests).

### SY2. « Start Empty » détruit la copie privée de l'appareil

**Scénario.**

1. Le Dell ajoute des tâches. Chaque écriture met à jour sa copie privée.
2. Rature est fermé. `data.json` disparaît du dossier (outil de synchro,
   disque virtuel pas prêt).
3. Au lancement : « The data file is missing ». L'utilisateur finit par
   choisir « Start Empty ».
4. `App.start_empty` crée une journée vide et appelle `_save`, qui écrit
   `data.json` vide puis `_keep_private_copy` : la copie privée contient
   maintenant la journée vide.
5. Au lancement suivant, il n'y a plus rien à fusionner. Les tâches, la
   réserve, Demain et les récurrentes de cet appareil ne reviennent que si
   un autre appareil les détient encore.

**Pourquoi c'est un défaut.** La copie privée est le filet prévu pour ce
cas précis (fichier écrasé ou perdu pendant que Rature est fermé). L'ADR 0010
écrit : « the copy waits for the next startup on a file ». Le code la
remplace dans l'appel même qui suit la confirmation. Le texte de
confirmation promet que les changements des autres appareils reviendront ;
il ne dit pas que ceux de cet appareil sont jetés. Aucun test ne couvre
« Start Empty » avec une copie privée.

**Preuve.**

```python
def test_f1b_next_startup_after_start_empty_brings_the_copy_back(world):
    dell = Device(world, "dell")
    dell.open()
    dell.do(lambda app: app.add("only on the dell"))
    dell.close()
    (dell.data_dir / "data.json").unlink()
    world.tick(minutes=10)
    dell.use()
    dell.app = App.start_empty(dell.data_dir, clock=dell.clock)
    dell.close()
    dell.open()
    assert dell.texts() == ["only on the dell"]
```

```text
E   AssertionError: assert [] == ['only on the dell']
```

Variante : juste après `start_empty`, `private-copy.json` ne contient déjà
plus « only on the dell » (test `f1`, même échec).

**Piste.** Dans `start_empty`, fusionner la copie privée du même dossier
(avec la règle d'âge existante) dans la journée de départ avant d'écrire, ou
à défaut la mettre de côté au lieu de l'écraser. Le dire dans le texte de
confirmation.

**Effort.** S.

### SY3. Une date venue du futur entraîne tous les appareils

**Scénario.**

1. Un appareil a son horloge en avance de 40 jours (pile de carte mère,
   date réglée à la main).
2. Il ouvre Rature : passage du jour vers cette date, puis un geste.
3. Son fichier arrive sur le PC. La fusion fait d'abord passer la version la
   plus ancienne à la date de l'autre (`merge.py:125-128`), donc le PC passe
   au 16 janvier 2027.
4. Les traces de plus de 30 jours avant cette date sont purgées
   (`merge.py:160`) : ici, toutes. Les copies privées des autres appareils
   seront ignorées (`app.py:465`). Le passage du jour n'est plus dû pendant
   40 jours (`rollover_due` compare l'horloge à la date du fichier).
5. Les éléments touchés par cet appareil portent un `modified` du futur :
   pendant 40 jours, toute modification faite ailleurs sur eux perd (SY1).

Trois aggravations, vues à la contre-vérification et rejouées :

- l'appareil en avance n'a besoin d'aucun geste : ouvert, il écrit sa
  fusion datée du futur dès qu'il reçoit un fichier changé
  (`app.py:730-731`). Dans ce cas l'autre appareil n'écrit **aucun**
  avertissement : `latest_time` (`merge.py:91-104`) ne regarde pas la date
  de la journée
- un appareil fermé dont le dernier geste a été écrasé par ce fichier le
  perd : au démarrage, sa copie privée est ignorée (« ignored a private copy
  older than 30 days »)
- corriger l'horloge ne répare rien : la journée reste au 16 janvier 2027

**Pourquoi c'est un défaut.** Un seul appareil mal réglé change l'état de
tous, sans retour possible et sans question posée. Le résultat dépend de
l'horloge d'un PC. La seule réaction possible est la ligne « the data file
holds a time in the future » (`app.py:719-721`), que personne ne lit. Une
avance d'un seul jour suffit à clore la journée en cours partout ; la purge
des traces est proportionnelle à l'avance (totale au-delà de 30 jours).

**Preuve.**

```python
def test_f3_a_date_from_the_future(world, caplog):
    pc = Device(world, "pc")
    other = Device(world, "other", skew=timedelta(days=40))
    pc.open()
    pc.do(lambda app: app.add("a"))
    pc.do(lambda app: app.add_to_reserve("r"))
    rid = pc.app.session.reserve[0].id
    pc.do(lambda app: app.delete_from_reserve(rid))
    deliver(pc, other)
    other.open()
    other.do(lambda app: app.add("from the future"))
    deliver_all(other, pc)   # data.json and the archives
    pc.poll()
    assert pc.app.session.day.date == pc.clock().date()
```

```text
E   AssertionError: {'day on the pc': '2027-01-16', 'today': '2026-12-07',
E     'traces left': 0, 'rollover due': False,
E     'warnings': ['the data file holds a time in the future: 2027-01-16 08:00:00+00:00']}
```

**Piste.** Refuser de fusionner un fichier dont la journée dépasse la date
de l'horloge de plus d'un jour : le traiter comme une lecture en échec, avec
un message qui nomme la date, et laisser l'utilisateur décider. Même garde
pour un `modified` très en avance.

**Effort.** M.

### SY4. Aucune patience hors de la minuterie

**Scénario.** L'outil de synchro remplace `data.json` en deux temps
(suppression puis création, ou création vide puis contenu), ou le disque
virtuel n'a pas encore chargé le dossier.

- Minuterie de 5 s (`App.poll`, `app.py:922-939`) : silence pendant 30 s.
  C'est le seul chemin patient.
- Démarrage (`App._load`, `app.py:421-425`) : `DataFileMissingError` tout de
  suite, donc le message bloquant, avec « Start Empty » (SY2).
- Avant un geste (`try_again`, `app.py:898-910`) et au retour du focus
  (`catch_up`, `app.py:912-920`) : message bloquant tout de suite. Le geste
  n'est pas écrit.
- Après les 30 s : même message, attaché à la fenêtre, sorties « Try
  Again », « Save This Device's Data » (non destructrice : elle relit puis
  écrit la mémoire) et « Quit ».

**Pourquoi c'est un défaut.** Ce n'est pas un oubli : l'ADR 0010 écrit « The
reads before a gesture and on focus return do not change », et rien n'est
écrit ni perdu par le message lui-même. La tolérance a été ajoutée pour un
fichier « à moitié livré » (R10), mais un lancement ou un clic qui tombe au
même instant montre un message alarmant dont une sortie détruit des données.
Au démarrage, Rature connaît pourtant un indice fort : une copie privée de
ce même dossier existe, donc le fichier existait.

**Preuve.**

```python
def test_f2_a_file_absent_for_an_instant_at_startup(world):
    pc = Device(world, "pc"); pc.open()
    pc.do(lambda app: app.add("a")); pc.close()
    (pc.data_dir / "data.json").unlink()
    pc.use()
    with pytest.raises(DataFileMissingError):
        App.open(pc.data_dir, clock=pc.clock)      # passes: no retry

def test_f2b_a_file_absent_for_an_instant_before_a_gesture(world):
    pc = Device(world, "pc"); pc.open()
    pc.do(lambda app: app.add("a"))
    (pc.data_dir / "data.json").unlink()
    pc.poll()                                       # quiet for 30 s
    with pytest.raises(DataFileMissingError):
        pc.do(lambda app: app.add("b"))             # passes: not quiet
    (pc.data_dir / "data.json").write_bytes(b"")
    with pytest.raises(DataFileUnreadableError):
        pc.do(lambda app: app.catch_up())           # passes: not quiet
```

Les deux tests passent : ils constatent le comportement.

**Piste.** Au démarrage, réessayer quelques secondes avant le message quand
une copie privée du même dossier existe, et le dire dans le message. Avant
un geste, s'appuyer sur la même tolérance que la minuterie.

**Effort.** S à M (une partie touche `ui/`, à voir avec l'axe 3).

### SY5. Une version de plus de 30 jours ramène ce qui a été supprimé

**Scénario.**

1. Un appareil reçoit le fichier, puis ne sert plus (ou son outil de synchro
   ne tourne plus).
2. Sur le PC, un item de réserve est supprimé. Sa trace vit 30 jours,
   comptés depuis la date de la journée écrite (`merge.py:216-224`).
3. 32 jours plus tard, le vieux fichier gagne l'écrasement de l'outil de
   synchro (conflit résolu « dans le mauvais sens », dossier local resté en
   retard).
4. Le PC fusionne : l'item est dans le fichier, plus aucune trace ne le
   retire (`merge.py:293-297`). Il revient, et repart vers tous les
   appareils.

Variantes rejouées à la contre-vérification (suppression, puis 35 jours) :
l'item revient aussi quand l'autre appareil est resté **ouvert** (portable
en veille : la mémoire n'a aucune limite d'âge), ou a été utilisé hors ligne
peu avant (copie privée récente). Seul cas protégé : appareil fermé, jamais
utilisé, qui reçoit d'abord le fichier à jour. Ce n'est pas une perte : un
élément supprimé revient.

**Pourquoi c'est un défaut.** La copie privée a une limite d'âge
(`app.py:465`) justement pour cela, mais le fichier relu n'en a aucune :
rien ne compare la date de sa journée à l'horizon des traces. Dans le
montage actuel, le dossier local du téléphone est un tel fichier dès que le
téléphone reste plus de 30 jours sans synchroniser.

**Preuve.**

```python
def test_f4_a_stale_file_brings_back_what_was_deleted_long_ago(world):
    pc, old = Device(world, "pc"), Device(world, "old")
    pc.open()
    pc.do(lambda app: app.add_to_reserve("given up"))
    deliver(pc, old)
    world.tick(days=1)
    rid = pc.app.session.reserve[0].id
    pc.do(lambda app: app.delete_from_reserve(rid))
    for _ in range(32):
        world.tick(days=1)
        pc.poll()
        pc.do(lambda app: app.add_struck("daily"))
    deliver(old, pc)
    pc.poll()
    assert pc.texts("reserve") == [], "the deleted item is back"
```

```text
E   AssertionError: the deleted item is back
E   assert ['given up'] == []
```

**Piste.** Quand la journée du fichier relu est plus ancienne que celle de
la mémoire de plus de `TRACE_DAYS` (ou l'inverse), ne pas fusionner élément
par élément : la version récente fait foi, avec une ligne au journal.

**Effort.** M.

### SY6. Un doublon écarté au passage du jour, puis perdu à la fusion

**Scénario.**

1. La réserve contient « call the bank ». L'appareil A ajoute dans la
   journée une tâche « call the bank » (même texte).
2. L'appareil B renomme l'item de réserve en « read ».
3. La nuit passe. B passe le jour et écrit. Son fichier arrive sur A.
4. A fusionne : sa version, plus ancienne, passe d'abord le jour
   (`merge.py:125-128`). La tâche non rayée est comparée à la réserve de A,
   où l'item s'appelle encore « call the bank » : doublon, elle n'est pas
   renvoyée en réserve (`session.py:877-889`).
5. La fusion garde ensuite la version de B de l'item : « read ». « call the
   bank » n'existe plus nulle part.

**Pourquoi c'est un défaut.** Règle 1 de l'ADR : jamais de perte
silencieuse. L'ADR annonce pour ce contrôle « a duplicate in the reserve
remains possible », pas une perte. Conditions étroites (même texte,
renommage concurrent, une nuit), mais la perte est réelle et muette.

**Preuve.**

```python
def test_f5_rollover_duplicate_against_an_item_renamed_elsewhere(world):
    a, b = Device(world, "a"), Device(world, "b")
    a.open()
    a.do(lambda app: app.add_to_reserve("call the bank"))
    deliver(a, b); b.open()
    world.tick(minutes=5)
    a.do(lambda app: app.add("call the bank"))
    world.tick(minutes=5)
    rid = b.app.session.reserve[0].id
    b.do(lambda app: app.rename_reserve(rid, "read"))
    world.tick(days=1)
    b.poll()
    b.do(lambda app: app.add("morning"))
    deliver_all(b, a)
    a.poll()
    everything = a.texts("reserve") + a.texts("tasks") + a.texts("tomorrow")
    assert "call the bank" in everything
```

```text
E   AssertionError: lost: ['read', 'morning']
```

**Piste.** Dans le passage du jour fait pour une fusion, ne pas appliquer le
contrôle de doublon contre la réserve d'une seule version : le faire après
la fusion des réserves, ou renvoyer la tâche et laisser le doublon.

**Effort.** M (touche le passage du jour, à voir avec l'axe 4).

### SY7. La fusion n'est pas associative : à trois appareils, l'ordre compte

**Scénario.** Trois appareils partent du même fichier et font chacun des
gestes. Selon que A fusionne d'abord avec B ou avec C, le résultat diffère.

**Pourquoi c'est un défaut.** L'associativité n'est promise nulle part : la
règle 2 de l'ADR (« même résultat sur les deux appareils, jamais selon le
moment où la fusion tourne ») n'est écrite, tenue et testée que pour deux
versions. VertOurs a cinq appareils. Les écarts
observés ne perdent rien (hors SY6), et les trois appareils finissent
toujours par s'accorder, mais sur un état qui dépend de l'ordre d'arrivée
des fichiers. Aucun test du dépôt ne met trois appareils en jeu.

**Preuve.** Générateur aléatoire de `tests/core/test_core_merge.py`
(`_Device`, `_GESTURES`), trois appareils, 400 graines :

```python
def test_p2_three_devices_any_order_gives_one_result(seed, monkeypatch):
    a, b, c = (dev.store() for dev in devices(seed, 3, monkeypatch))
    ab_c = merge(merge(a, b).store, c).store.to_dict()
    a_bc = merge(a, merge(b, c).store).store.to_dict()
    ac_b = merge(merge(a, c).store, b).store.to_dict()
    assert ab_c == a_bc == ac_b
```

```text
136 seeds of 400 differ by merge order
  tasks: order         56      reserve: order       47
  tasks: content       44      tomorrow: order      17   (content = numéros)
  recurring: order     12      reserve: members     11
  counter              11      removed               9
  tasks: members        7      deletions             5
```

Sans passage du jour parmi les gestes : 115 sur 400, et plus aucune
différence de contenu des listes (ordre, numéros, journal seulement).
Exemples lus : une suppression faite sur deux appareils et annulée sur un
troisième laisse une ou deux entrées au journal selon l'ordre (les
statistiques comptent 1 ou 2) ; une tâche issue d'une récurrente supprimée
ailleurs reste ou non dans la journée ; deux tâches échangent leurs numéros.

Rejoué à la contre-vérification sur 600 tirages : 34 % d'écarts avec
passage du jour, 28 % sans ; sur 33 écarts d'appartenance, 30 sont des
doublons de même texte et 3 un texte absent d'un des résultats (mécanisme
de SY6).

Convergence : chaque appareil fusionne à tour de rôle la version des deux
autres ; les 400 tirages se stabilisent sur une seule version en 3 tours au
plus (2 tours pour 393).

**Piste.** Ajouter des tests de propriété à trois appareils (convergence
exigée, écarts tolérés listés), puis décider écart par écart : accepté et
écrit dans l'ADR, ou corrigé.

**Effort.** M.

### SY8. Rien ne protège l'écriture entre la relecture et le remplacement

**Scénario.**

1. Un geste commence : `_gesture` relit le fichier (`app.py:973`).
2. Il applique le geste, écrit les archives en attente avec leurs `fsync`
   (`app.py:611-615`), puis écrit `data.json` par fichier temporaire et
   `os.replace` (`app.py:616-619`).
3. Une livraison de l'outil de synchro qui tombe entre 1 et 2 est écrasée.
   Même chose pour l'écriture d'une fusion (`_write_merge`, `app.py:737-747`).

**Pourquoi c'est un défaut.** C'est une limite écrite et acceptée (spec
§2.9, ADR 0009), qui donne « quelques millisecondes ». Mesuré à la
contre-vérification sur disque local : 0,7 ms, 1,8 ms avec une archive en
attente. Sur un disque réseau la durée n'est pas mesurée, et dans le modèle
KeePass (écriture directe) la fenêtre devient le temps d'un envoi : c'est là
que la limite cesse d'être négligeable. Le rattrapage repose en entier sur l'appareil écrasé : sa mémoire
s'il est ouvert, sa copie privée sinon. Sans copie privée utilisable (SY2,
dossier rejoint, plus de 30 jours, état effacé), la perte est définitive.

**Preuve.**

```python
def test_f6b_same_with_the_phone_closed_and_no_private_copy(world, monkeypatch):
    pc, phone = Device(world, "pc"), Device(world, "phone")
    pc.open(); pc.do(lambda app: app.add("a"))
    deliver(pc, phone); phone.open()
    phone.do(lambda app: app.add("from the phone"))
    phone.close()
    (phone.state_home / "rature" / "private-copy.json").unlink()
    real_save = storage.save
    def save_after_a_delivery(store, **kwargs):
        deliver(phone, pc)        # lands after the read, before the replace
        return real_save(store, **kwargs)
    monkeypatch.setattr(storage, "save", save_after_a_delivery)
    pc.do(lambda app: app.add("from the pc"))
    monkeypatch.setattr(storage, "save", real_save)
    deliver(pc, phone)
    phone.open()
    assert "from the phone" in phone.texts(), "lost for good"
```

```text
E   AssertionError: lost for good
E   assert 'from the phone' in ['a', 'from the pc']
```

Avec le téléphone ouvert, ou sa copie privée intacte, la tâche revient (test
`f6`, qui passe) : c'est le comportement voulu par l'ADR.

**Piste.** Relire l'empreinte juste avant `os.replace` et refusionner si
elle a changé. Avec l'API de pCloud, écrire sous condition (empreinte ou
révision attendue) si l'API le permet : à vérifier par l'axe 0.

**Effort.** S pour la relecture locale, M à L pour une écriture
conditionnelle par API.

### SY9. Fichiers temporaires dans un dossier réellement partagé

**Scénario.** Deux `App` sur le même dossier (ce que serait un dossier écrit
directement par plusieurs appareils).

1. L'appareil 1 écrit : `.data.json.<pid>.tmp` existe pendant l'écriture.
2. L'appareil 2 démarre à ce moment : `remove_stale_temp_files`
   (`app.py:349`, `storage.py:423-451`) supprime ce fichier, qu'il prend
   pour un reste de plantage.
3. Le `os.replace` de l'appareil 1 échoue (`FileNotFoundError`) : bannière
   d'échec d'écriture, le changement reste en mémoire.

Le nom ne porte que le numéro de processus (`storage.py:187`). Dans un bac à
sable Flatpak, les processus sont numérotés à partir de 1 : deux appareils
ont de bonnes chances d'utiliser le même nom (à vérifier sur un vrai
Flatpak, non prouvé ici).

**Pourquoi c'est un défaut.** Sans conséquence tant que chaque appareil a
son dossier local et que `.*.tmp` est exclu de la synchro : c'est le modèle
de l'ADR 0009, et sur une même machine l'application est à instance unique.
Le cas ne se présente que sur un système de fichiers commun à deux
machines. `~/pCloudDrive` en est-il un pour ces fichiers ? Non vérifié ici
(axe 0). Dans ce cas : une bannière et un nouvel essai, pas de perte.

**Preuve.**

```python
def test_g1_startup_removes_the_other_devices_temp_file(world, monkeypatch):
    first, second = Device(world, "first"), Device(world, "second")
    second.data_dir = first.data_dir          # one folder, two devices
    first.open(); first.do(lambda app: app.add("a"))
    real_replace = os.replace
    def replace_after_the_other_starts(src, dst):
        if str(dst).endswith("data.json") and "state" not in str(dst):
            second.open()                     # starts during the write
        return real_replace(src, dst)
    monkeypatch.setattr(os, "replace", replace_after_the_other_starts)
    first.use()
    first.app.add("b")
```

```text
E   FileNotFoundError: [Errno 2] No such file or directory:
E     '.../first/data/.data.json.7582.tmp' -> '.../first/data/data.json'
```

**Piste.** Un nom temporaire propre à l'appareil et au lancement, et ne
supprimer au démarrage que les fichiers temporaires assez vieux. Sans objet
si l'accès passe par l'API (pas de fichier temporaire sur le cloud).

**Effort.** S.

### SY10. Le journal et la copie privée ne permettent pas de reconstituer une perte

**Constat.** `grep -rn "_logger.debug" src/rature` ne trouve rien :
`RATURE_LOG_LEVEL=DEBUG` donne les mêmes lignes que `INFO`. Le journal dit
le démarrage, les fusions qui changent quelque chose (quatre nombres), les
échecs. Il dit aussi l'écriture d'une archive (« archived ») et le passage du jour.
Il ne dit pas : une lecture, un fichier changé et son empreinte, une fusion
égale au fichier, une écriture réussie de `data.json`, la copie privée lue
ou écrite, la date de la journée lue. La copie privée n'a qu'une génération,
remplacée à chaque écriture (`app.py:622`).

**Pourquoi c'est un défaut.** Devant l'incident du Dell, on ne peut dire ni
quel appareil a écrit quoi, ni dans quel ordre. Le journal va sur la sortie
d'erreur, donc il n'existe que si l'application a été lancée depuis un
terminal. « Confiance probable » : raisonnement sur le code, pas de test.

**Piste.** Des lignes `DEBUG` sans texte de tâche (empreinte courte, date de
la journée, nombres d'éléments) à chaque lecture changée et à chaque
écriture. Deux ou trois générations de la copie privée.

**Effort.** S.

## 5. Livrables propres à l'axe

### 5.1 Lien avec les symptômes

| Symptôme | Constats qui peuvent l'expliquer |
|---|---|
| Entre PC ça marchait ; depuis le téléphone, une fois sur deux | **Reproduit sans bogue de fusion** (tableau 5.2, ligne 9). Avec une synchro manuelle qui écrase le fichier le plus ancien, tout conflit de fichier coûte une passe de plus : la première passe écrase le fichier d'un appareil, cet appareil refusionne et réécrit, et seule la passe suivante porte son changement. Entre PC sur `~/pCloudDrive`, il n'y a pas de passe manuelle, donc pas ce délai. S'ajoutent SY1 (horloges) et SY8 |
| Les ajouts passent, une suppression ne disparaît que là où elle a été faite | Même mécanisme : après la première passe, l'ajout du PC est sur le téléphone, la suppression du téléphone n'est pas sur le PC (ligne 9). Aussi SY1 si l'horloge d'un appareil retarde ou avance, SY5 pour un appareil resté plus de 30 jours sans synchro. Avec des horloges justes et des fichiers livrés, la suppression se propage (lignes 1 à 3, 10, 11) |
| Dell : fichier absent annoncé, « partir de zéro » proposé | SY4 : aucune patience au démarrage. La cause de l'absence elle-même (disque virtuel pas prêt, remplacement en deux temps, suppression propagée) relève de l'axe 0 |
| Refusé plusieurs fois, puis accepté, sans effet | Aucun constat de cet axe ne l'explique à lui seul. Vu dans le code : `_save_confirmed` (`app.py:408-414`) avale l'échec d'écriture, donc si le dossier refuse l'écriture, la fenêtre s'ouvre vide avec une bannière et le message revient au lancement suivant. À confirmer par le journal (axes 0 et 2) |
| Les dernières tâches ajoutées sur le Dell sont perdues | SY2 : « Start Empty » a remplacé la copie privée du Dell par la journée vide |
| Depuis, Rature ne marche plus sur le Dell ni sur le PC fixe NixOS | Aucun constat ne l'explique. Sans journal ni message relevé, on ne sait pas quelle erreur sort. Hypothèses à départager par le protocole 5.4 : fichier absent ou vide côté cloud (message de §3.6), écriture refusée par le disque virtuel, version plus ancienne sur un PC (message « newer version ») |
| FolderSync oblige à synchroniser à la main | Hors fusion (axe 0). La fusion, elle, supporte le retard, au prix d'une passe de plus par conflit |

### 5.2 Tableau de scénarios à deux appareils

Chaque ligne est un test jetable. « Livre » veut dire : l'outil de synchro
copie le fichier entier par-dessus celui de l'autre.

| N° | Étapes | Attendu selon l'ADR 0010 | Obtenu |
|---|---|---|---|
| 1 | Le PC supprime « b », livre au téléphone ouvert | « b » disparaît du téléphone | Conforme |
| 2 | Le PC supprime « b » ; le téléphone, qui ne l'a pas vu, ajoute « d » et son fichier écrase celui du PC ; aller-retour | « b » reste supprimée, « d » présente, des deux côtés | Conforme |
| 3 | Comme 2, PC fermé pendant l'écrasement | La copie privée ramène la suppression au démarrage | Conforme |
| 4 | Téléphone en avance de 3 min renomme « b » ; le PC le voit puis supprime 1 min après | « b » supprimée partout | **Écart (SY1)** : la tâche revient des deux côtés |
| 5 | Téléphone en retard de 3 min ; le PC renomme, le téléphone le voit puis raye 1 min après | Tâche rayée partout | **Écart (SY1)** : rayure perdue |
| 6 | Téléphone en retard de 3 min ; le PC ajoute « d », le téléphone la voit puis la supprime | « d » supprimée partout | **Écart (SY1)** : « d » revient |
| 7 | Synchro bidirectionnelle automatique, gestes croisés (2 suppressions, 2 ajouts), 4 passes | Même contenu des deux côtés | Conforme |
| 8 | Le PC écrit pendant qu'une livraison du téléphone arrive entre sa lecture et son écriture | Rattrapé par la mémoire ou la copie privée du téléphone | Conforme, et **perte définitive sans copie privée (SY8)** |
| 9 | Synchro manuelle : le téléphone supprime « b », le PC ajoute « d », puis une passe à la fois | Convergence après échange | Conforme, mais **deux passes** : après la première, le téléphone a « d » et le PC a encore « b » |
| 10 | Le téléphone supprime « b », pas de synchro avant la nuit, les deux passent le jour, puis synchro | « b » ne revient pas en réserve | Conforme |
| 11 | Comme 10, téléphone fermé trois nuits | Idem | Conforme |
| 12 | Rayée ici, renommée ensuite là | La modification la plus récente gagne en entier (limite connue) | Conforme : la rayure est perdue |
| 13 | Supprimée ici, renommée ensuite là | La tâche survit, l'entrée du journal part | Conforme |
| 14 | Deux ajouts en même temps | Deux tâches, deux numéros | Conforme |
| 15 | Chacun raye une tâche différente, les deux passent le jour avant la synchro | `data.json` juste ; l'archive n'en garde qu'une (limite connue) | Conforme : l'archive a perdu une tâche rayée (issue #242) |
| 16 | Item de réserve supprimé sur le PC, fichier périmé du téléphone qui écrase, puis téléphone rouvert | Item supprimé partout | Conforme |
| 17 | Fichier livré vide, puis complet 20 s après (minuterie seule) | Silence, puis lecture | Conforme. Au démarrage ou avant un geste : **message immédiat (SY4)** |
| 18 | Un fichier au format 4 (Rature plus ancien) écrase un dossier en format 5 | Non décrit pour ce cas | Les rayures et renommages faits en format 4 sont perdus (daté 1970, tout gagne contre eux), un item supprimé en format 4 revient, `data.json.v4.bak` apparaît dans le dossier |
| 19 | Fichier daté de 40 jours dans le futur | Une ligne au journal | **Écart (SY3)** |
| 20 | Fichier de plus de 30 jours qui écrase | Non décrit | **Écart (SY5)** |
| 21 | Tâche au même texte qu'un item de réserve renommé ailleurs, puis la nuit | Au pire un doublon | **Écart (SY6)** : tâche perdue |

Propriétés de la fusion pure (400 tirages aléatoires par propriété) :

| Propriété | Résultat |
|---|---|
| Déterministe (aucune horloge, aucun fichier lus) | Oui : `merge.py` ne lit que ses deux arguments |
| Commutative : `fusion(A, B) == fusion(B, A)` | Oui, 400 sur 400, aussi avec 7 min d'écart d'horloge |
| Idempotente : `fusion(A, A) == A`, `fusion(fusion(A, B), B) == fusion(A, B)` | Oui, 400 sur 400 |
| Convergente à deux appareils (aller-retour) | Oui (tests du dépôt T3, et 40 graines avec horloges décalées) |
| Convergente à trois appareils (échanges répétés) | Oui, 3 tours au plus |
| Associative (trois appareils, ordre indifférent) | **Non**, 136 sur 400 (SY7) |
| Pas d'écritures sans fin entre appareils ouverts | Aucune observée : 200 essais à deux appareils (5 écarts d'horloge, 40 graines) se stabilisent en moins de 4 échanges |

Types d'éléments (point 7) : tâches du jour, Demain, réserve, récurrentes,
ordre des trois listes, état figé, compteur, journal des suppressions et
traces sont tous fusionnés. Aucun réglage ne voyage dans `data.json`. Les
archives ne sont fusionnées que par l'appareil qui les écrit ; une archive
livrée ensuite par l'outil de synchro remplace l'autre (issue #242).

### 5.3 Ce que la fusion doit garantir pour le modèle KeePass

Modèle visé : chaque appareil lit et écrit le fichier du cloud lui-même,
sans dossier synchronisé entre les deux.

| Garantie | État au commit revu |
|---|---|
| Fusion déterministe, commutative, idempotente | Tenue |
| Convergence quel que soit le nombre d'appareils et l'ordre | Convergence tenue ; résultat dépendant de l'ordre à trois et plus (SY7) |
| Lire, fusionner, écrire sans écraser ce qui est arrivé entre-temps | **Manque** : pas de contrôle juste avant l'écriture, ni d'écriture conditionnelle (SY8). C'est le cœur de la « synchronisation » de KeePass |
| Une base locale par appareil, pour retrouver ses changements écrasés et travailler hors ligne | En partie : la copie privée existe, une seule génération, détruite par « Start Empty » (SY2), jamais utilisée seule (un dossier injoignable bloque l'application) |
| Ne pas dépendre d'horloges accordées pour un geste fait en connaissance de cause | **Manque** (SY1) |
| Résister à un appareil mal réglé | **Manque** (SY3) |
| Reconnaître une version périmée | **Manque** pour le fichier (SY5) ; tenu pour la copie privée |
| Tolérer un fichier absent, vide ou partiel pendant un transfert | En partie : minuterie seule (SY4). Un téléchargement par API rend un contenu entier ou une erreur, ce qui réduit le problème |
| Aucun fichier de travail dans l'espace commun | **Manque** en écriture directe sur un dossier partagé (SY9) ; sans objet par API |
| Archives fusionnées, pas seulement `data.json` | **Manque** (issue #242) |
| Refuser d'écrire sur un format plus récent | Tenue (`FutureVersionError`) |
| Pouvoir dire après coup ce qui s'est passé | **Manque** (SY10) |

En résumé : les règles de fusion par élément sont réutilisables telles
quelles. Ce qui manque est autour d'elles : l'écriture sous condition, la
base locale durable, et les gardes sur les horloges et les versions
périmées.

### 5.4 Protocole de test sur deux vrais appareils

But : départager la fusion, les horloges et le transport. À faire sur le
Dell Fedora et le téléphone, puis une fois sur le PC fixe NixOS.

Commande de lancement sur PC, depuis un terminal :

```sh
flatpak run --env=RATURE_LOG_LEVEL=DEBUG io.github.vertours.Rature 2> rature.log
```

À savoir : au commit revu, `DEBUG` n'ajoute aucune ligne à `INFO` (SY10).
Les lignes utiles existent quand même.

Avant de commencer, à relever une fois :

1. Version sur chaque PC : `flatpak info io.github.vertours.Rature | grep -i version`
   (commande non essayée dans le conteneur de cette revue).
2. Heure de chaque appareil à la seconde, côte à côte (`date` sur PC,
   l'horloge avec secondes sur le téléphone). Noter l'écart.
3. Contenu du dossier sur le PC : `ls -la --time-style=full-iso <dossier>`
   et `ls -la <dossier>/archive | tail`. Noter la taille de `data.json`.
4. Si Rature ne démarre pas : le texte exact du message, et le contenu de
   `rature.log`. S'arrêter là et envoyer ces relevés.
5. Sauvegarder le dossier de données et
   `~/.var/app/io.github.vertours.Rature/.local/state/rature/private-copy.json`
   (simple copie ailleurs), avant tout essai.

Essais, dans l'ordre. À chaque étape, relever : ce qui s'affiche sur chaque
appareil, `sha256sum <dossier>/data.json` sur le PC, et les nouvelles lignes
de `rature.log`.

| N° | Geste | À relever | Ce que cela montre |
|---|---|---|---|
| 1 | PC : ajouter « essai 1 ». Synchroniser le téléphone une fois | La tâche apparaît-elle sur le téléphone ? En combien de temps ? | Le transport PC vers téléphone |
| 2 | Téléphone : ajouter « essai 2 ». Synchroniser une fois. Attendre 10 s sur le PC | La tâche apparaît-elle sur le PC ? Ligne `merged the data file: 1 added…` ? | Le transport téléphone vers PC, la relecture de 5 s |
| 3 | Téléphone : supprimer « essai 1 » (créée il y a plus de 5 min). Synchroniser une fois | Disparaît-elle du PC ? Ligne `merged the data file: 0 added, 1 removed…` ? | La suppression seule, sans conflit ni question d'horloge |
| 4 | PC : ajouter « essai 4 ». **Sans synchroniser**, téléphone : supprimer « essai 2 ». Puis synchroniser **une** fois | État des deux appareils. Attendu d'après la simulation : « essai 4 » sur le téléphone, « essai 2 » encore sur le PC | Le conflit de fichier (ligne 9 du tableau 5.2) |
| 5 | Ouvrir le compagnon 10 s, puis synchroniser une **deuxième** fois | « essai 2 » disparaît-elle du PC ? | Si oui : le symptôme est le coût d'une passe par conflit, pas la fusion |
| 6 | PC : ajouter « essai 6 ». Synchroniser. Dans les 10 s, téléphone : la supprimer. Synchroniser deux fois | Revient-elle sur le téléphone ? Ligne `merged the data file: 1 added` côté téléphone ou PC ? | SY1 (écart d'horloge relevé au début) |
| 7 | PC : fermer Rature. Téléphone : ajouter « essai 7 », synchroniser. PC : relancer | « essai 7 » présente au démarrage ? Lignes `starting, data directory`, `merged the data file` | La lecture au démarrage sur `~/pCloudDrive` |
| 8 | PC : relancer Rature juste après l'ouverture de session, avant que pCloud ait fini de démarrer | Message « The data file is missing » ? Si oui : **Try Again** après une minute, ne pas choisir « Start Empty » | SY4, et la cause de l'incident du Dell |

Lignes du journal à chercher :

- `starting, data directory: …` : le dossier réellement utilisé
- `merged the data file: N added, N removed, N replaced, N renumbered`
- `the data file holds a time in the future: …` : horloge en avance
  ailleurs de plus de 5 minutes
- `the data file is missing: …` et `the data file cannot be read: …`
- `ignored the private copy of another data folder`, `ignored a private
  copy older than 30 days`
- `failed to write …`, `could not write the merged data in …`, `could not
  keep the private copy: …`
- `day rolled over from … to …`
- `a gesture no longer applies to the fresh data`

## 6. Détails

- Fichier au format 4 qui écrase un dossier en format 5 (tableau 5.2,
  ligne 18) : les gestes faits sur l'ancienne version perdent contre tout,
  et `data.json.v4.bak` est créé dans le dossier partagé
- Égalité parfaite : en pratique seulement au 1er janvier 1970 (éléments
  migrés). Le plus petit JSON gagne, donc `"done": false` l'emporte sur
  `"done": true` : arbitraire, une seule fois, à la migration
  (`core/models.py:446-454`)
- Journal des suppressions : le nombre d'entrées dépend de l'ordre des
  fusions à trois appareils (statistiques à 1 ou 2 pour une même tâche)
- Une récurrente supprimée sur un appareil laisse sa tâche du jour sur un
  autre qui passe le jour sans l'avoir vu : la trace vise le modèle, pas la
  tâche injectée
- À trois appareils, une tâche peut changer de numéro plus d'une fois
- `_CONFLICT_COPY_NAME` (`core/storage.py:50`) reconnaît tout nom contenant
  `conflicted` ou `.sync-conflict-`. Les noms de FolderSync ne sont pas
  vérifiés ici. Les copies ne sont jamais fusionnées (décision D10)
- Les 30 secondes de patience se comptent à l'horloge murale (déjà dans la
  ROADMAP)
- Une ligne de journal toutes les 5 s pendant une relecture en échec (déjà
  dans la ROADMAP)
- L'avertissement « time in the future » ne voit que les horloges en avance
  des autres ; rien ne signale que l'horloge de cet appareil retarde sur le
  fichier qu'il lit
- `test_core_overwriting_sync` donne la même horloge aux deux appareils et
  ne vérifie pas qu'un élément supprimé le reste

## 7. Points forts à ne pas casser

- `merge.py` est pur : ni horloge ni fichier, deux arguments intacts, et le
  passage du jour déterministe (identifiants `uuid5`) fait que deux appareils
  qui passent le même jour s'accordent
- Empreinte SHA-256 du contenu plutôt que date du fichier, et « n'écrire que
  si le résultat diffère » : aucun aller-retour sans fin observé
- Traces par liste avec la règle du retour, journal des suppressions utilisé
  comme trace : les suppressions tiennent face à un fichier périmé de moins
  de 30 jours et à un écrasement, appareil fermé compris
- Une version ancienne n'écrit jamais sur un format plus récent ; un fichier
  illisible n'est jamais renommé ni remplacé d'office
- Les tests aléatoires à graines fixes (T1 à T3, synchro à écrasement) :
  c'est leur générateur qui a permis les essais de cette revue

## 8. Questions pour VertOurs

1. FolderSync : quel réglage de conflit (le plus récent gagne, ignorer,
   garder les deux) et quel sens de synchro ? La ligne 9 du tableau suppose
   « le plus récent écrase ».
2. Quel message exact s'affiche aujourd'hui sur le Dell et sur le PC fixe ?
   « ne marche plus » peut être trois erreurs différentes (5.1).
3. Les horloges : un des appareils a-t-il l'heure réglée à la main, ou un
   double démarrage avec Windows ?
4. Un geste fait après avoir vu la version de l'autre doit-il toujours
   gagner, quelle que soit l'horloge (SY1) ? La spec ne le dit pas.
5. Fichier daté du futur (SY3) : refuser et demander, ou suivre comme
   aujourd'hui ?
6. Un appareil resté plus de 30 jours sans synchroniser (SY5) : sa version
   doit-elle perdre d'office ?
7. « Start Empty » alors qu'une copie privée existe (SY2) : la restaurer
   d'office, ou le proposer ?
8. Les écarts à trois appareils (SY7) sont-ils acceptables tant que tout
   converge sans perte ?
9. La spec §2.9 et `docs/SYNCING.md` écartent `~/pCloudDrive` : le montage
   actuel est hors de ce que le code annonce supporter. Est-ce voulu en
   attendant le modèle KeePass ?

## 9. Vu en passant, hors de cet axe

- Axe 0 : `~/pCloudDrive` est déclaré non supporté par l'ADR 0009 (addendum
  du 17 novembre 2026), la spec §2.9 et `docs/SYNCING.md`
- Axe 0 : sur `feat/android-companion`, le compagnon appelle le même
  `rature.core` (même fusion, copie privée dans un `state_dir` passé à
  `App.open`). Les constats SY1 à SY8 valent donc aussi pour le téléphone.
  Branche non revue : simple constat par `git diff --stat` et lecture de
  l'appel
- Axe 0 : les affirmations sur Keepass2Android et pCloud (accès propre,
  dossier « Applications ») ne sont pas vérifiées dans cette revue
- Axe 2 : dans `_atomic_write_json`, le `fsync` du dossier vient après
  `os.replace`, hors du `try` (`core/storage.py:193-201`) : s'il échoue sur
  un disque virtuel, le fichier est écrit mais l'écriture est signalée en
  échec. À vérifier sur `~/pCloudDrive`
- Axe 2 : `_save_confirmed` avale l'échec d'écriture de « Start Empty »
  (`core/app.py:408-414`)
- Axe 2 : issues #248 et #249 ouvertes
- Axe 3 : la relecture de 5 s n'attend ni les dialogues ni une saisie en
  cours dans le champ d'ajout (`ui/window.py:309-329`) ; le risque de
  reconstruction pendant une saisie est à regarder (point 12 de la
  checklist, non traité ici)
- Axe 4 : le contrôle de doublon du passage du jour (SY6)
- Axe 5 : aucun test à trois appareils, à horloges décalées, ni de propriété
  « ce qui est supprimé le reste » ; aucun test de « Start Empty » avec une
  copie privée
- Axe 5 : le garde-fou `.claude/hooks` refuse toute commande contenant
  `git tag`, lecture comprise

## 10. Constats écartés par la contre-vérification

Un sous-agent neuf a tenté de réfuter SY1 à SY10 dans le code, avec ses
propres tests jetables. **Aucun constat n'est réfuté en entier**, et
tous les numéros de ligne sont exacts. Ce qu'il a fait corriger :

- SY1 : rétrogradé de bloquant à « à corriger ». Affirmation retirée :
  « l'ADR n'accepte que le cas des gestes simultanés ». L'ADR accepte une
  limite générale sur les horloges (D2). Lignes de journal précisées
- SY3 : aggravé. Trois points ajoutés (aucun geste nécessaire et alors aucun
  avertissement, perte d'un changement par copie privée ignorée, pas de
  retour après correction de l'horloge). Rejoué ici : confirmé
- SY4 : c'est une décision écrite de l'ADR 0010, pas un oubli. Gardé pour sa
  combinaison avec SY2
- SY5 : variantes ajoutées (appareil resté ouvert, appareil utilisé hors
  ligne) et un cas protégé reconnu
- SY7 : l'associativité n'est promise nulle part ; formulation corrigée
- SY8 : limite écrite et acceptée ; fenêtre mesurée à 1 ou 2 ms sur disque
  local. L'affirmation « pas quelques millisecondes sur un disque réseau »
  est retirée faute de mesure
- SY9 : confiance réduite. Prouvé seulement sur un système de fichiers
  commun ; l'instance unique l'exclut sur une même machine
- SY10 : « ni les écritures » était trop large, les archives sont
  journalisées

Soupçons écartés par mes propres tests avant le rapport : une suppression
qui ne tiendrait pas face à un écrasement (lignes 2, 3 et 16 du tableau
5.2), des écritures sans fin entre deux appareils ouverts, une fusion non
commutative ou non idempotente.

## 11. Non vérifiable ici : checklist de test manuel

- [ ] Le protocole 5.4, essais 1 à 8, sur le Dell et le téléphone
- [ ] Écart d'horloge réel entre les cinq appareils
- [ ] Comportement de `~/pCloudDrive` : remplacement de fichier vu des
      autres PC (fichier absent ou vide un instant ?), délai avant qu'un
      autre PC voie une écriture, lecture hors ligne
- [ ] Réglage de conflit de FolderSync et noms de ses copies de conflit
- [ ] Numéro de processus de Rature dans le bac à sable Flatpak sur deux PC
      (`flatpak run --command=sh io.github.vertours.Rature -c 'echo $$'`,
      commande non vérifiée)
- [ ] Message affiché aujourd'hui sur le Dell et le PC fixe, et `rature.log`
- [ ] Présence et date de `private-copy.json` sur chaque PC
- [ ] Rendu des messages de §3.6 pendant ces essais (axe 3)
