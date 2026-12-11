# Revue de code 03 : interface GTK et état affiché

> **EN COURS.** Ce rapport est rempli point par point de la checklist ; il
> n'est pas encore relu ni contre-vérifié.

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
