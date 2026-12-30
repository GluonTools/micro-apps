# <img src="micro_apps/icon.svg" alt="" width="40" align="top"> Micro Apps

<!-- footprint-ai:start -->
[![AI footprint](.footprint-ai/badge.svg)](.footprint-ai/SUMMARY.md)
<!-- footprint-ai:end -->

A catalog of small personal apps and a manager that installs only the ones you
need on each machine. Every app is installed into an environment of its own
(`uv tool install`), so apps never share or fight over Python dependencies, and
each one gets a launcher in the system app menu.

## Apps

Each app's page says what it does, how to use it and where it keeps its data.

| | App | What it does |
| --- | --- | --- |
| <img src="https://raw.githubusercontent.com/GluonTools/musiqiya/main/icon.svg" alt="" width="32"> | [Musiqiya](https://github.com/GluonTools/musiqiya) | Find music on YouTube, download the sound, and listen from your own files: playlists, stars, statistics shared across your devices, and an [Android version](https://github.com/GluonTools/musiqiya/blob/main/mobile/README.md) |
| <img src="https://raw.githubusercontent.com/GluonTools/sync-master/main/icon.svg" alt="" width="32"> | [Sync Master](https://github.com/GluonTools/sync-master) | Keep folders in step between your computer and a USB stick or external drive, without a server; nothing changes until you accept |
| <img src="apps/duplicate_cleaner/icon.svg" alt="" width="32"> | [Duplicate Cleaner](apps/duplicate_cleaner/README.md) | Find files with identical contents in a folder and move the extra copies to the trash |
| <img src="apps/symlink_creator/icon.svg" alt="" width="32"> | [Symlink Creator](apps/symlink_creator/README.md) | Create symbolic links without the terminal |
| <img src="apps/the_file_land/icon.svg" alt="" width="32"> | [The File Land](apps/the_file_land/README.md) | Place files and folders on a map as markers and open them from there |
| <img src="apps/projects_manager/icon.svg" alt="" width="32"> | [Projects Manager](apps/projects_manager/README.md) | Create projects with the same folder layout every time and track their status |
| <img src="apps/latex_tools/icon.svg" alt="" width="32"> | [LatexTools](apps/latex_tools/README.md) | Clean up LaTeX files: one sentence per line or wrapped lines, unused labels, equation numbers without a label |
| <img src="apps/pdf_compressor/icon.svg" alt="" width="32"> | [PDF Compressor](apps/pdf_compressor/README.md) | Make PDF files smaller with Ghostscript |
| <img src="apps/pdf_concatenator/icon.svg" alt="" width="32"> | [PDF Concatenator](apps/pdf_concatenator/README.md) | Join several PDF files into one |
| <img src="apps/pdf_sanitizer/icon.svg" alt="" width="32"> | [PDF Sanitizer](apps/pdf_sanitizer/README.md) | Remove hidden text and metadata from a PDF by turning its pages into images |
| <img src="apps/app_template/icon.svg" alt="" width="32"> | [App Generator](apps/app_template/README.md) | Create the skeleton of a new app for this catalog |
| <img src="apps/calculator/icon.svg" alt="" width="32"> | [Calculator](apps/calculator/README.md) | A basic four-function calculator (an example app) |
| <img src="apps/hello_world/icon.svg" alt="" width="32"> | [Hello World](apps/hello_world/README.md) | The smallest example app |
| <img src="apps/infinite_snake/icon.svg" alt="" width="32"> | [Infinite Snake](apps/infinite_snake/README.md) | A Tron-style light-bike game for up to six players on one keyboard, or against the computer |

## Set up a machine

The only prerequisite is [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv tool install --managed-python git+https://github.com/GluonTools/micro-apps.git && micro-apps menu-entry
```

Then open **Micro Apps** from the system app menu, or run `micro-apps-gui`. The
second half of the command adds the menu entry, as `uv` cannot do it while
installing; the manager also adds it the first time it runs
(`micro-apps menu-entry --remove` takes it out for good). Run from a checkout (`uv run main.py`),
it does the same, starting the checkout. Each time it starts, it also puts
back the menu entries and icons of installed apps that are missing or out of
date, so a new machine or a cleared `~/.local/share` needs nothing by hand.

`--managed-python` gives the manager a Python that includes Tkinter, which the
graphical manager needs (Debian and Ubuntu ship Tkinter separately as `python3-tk`).

### Coming from Automatall

Micro Apps is the new name of Automatall. Install it as above, then remove the
old manager:

```bash
uv tool uninstall automatall
```

Installed apps and their settings stay as they are: the folders
(`~/.config/automatall`, `~/.local/share/automatall`) and the apps' package
names (`automatall-<app>`) keep the old name. If you set `AUTOMATALL_CATALOG` or
a `catalog:` in `config.yaml`, point it to the new repository (the variable is
now `MICRO_APPS_CATALOG`).

## Use it

The graphical manager is `micro-apps-gui` (or `uv run main.py` from a checkout).
It lists the catalog, shows each app's system dependencies, and installs,
updates, removes and launches apps. When the catalog has a newer version of
the manager itself, a bar above the list offers **Update and Restart**.

The same from the command line:

```bash
micro-apps list                     # the catalog; `--installed` for yours
micro-apps info pdf_compressor      # details and system dependencies
micro-apps install symlink_creator  # checks system packages, then installs
micro-apps run symlink_creator      # or start it from the app menu
micro-apps update                   # fetch the catalog, reinstall apps that changed, and the manager
micro-apps remove symlink_creator
```

Before installing, the manager checks the app's system dependencies (GTK,
Ghostscript, the headers PyGObject is compiled against, …) and offers the
`apt`/`dnf`/`pacman`/`brew` command that installs the missing ones.

By default the catalog is this GitHub repository. To use another one, pass
`--catalog`, set `MICRO_APPS_CATALOG`, or write it to `~/.config/automatall/config.yaml`:

```yaml
catalog: https://github.com/GluonTools/micro-apps.git#main   # URL#branch, or a local folder
```

Run from a checkout, the manager uses that checkout as its catalog.

## How the repository is organised

```
micro_apps/            the manager (CLI, GUI, catalog, installer)
  system_deps.yaml     shared system-dependency presets
catalog.yaml           apps that live in other git repositories
apps/<id>/
  app.yaml             what the manager shows and checks
  pyproject.toml       package name, version, Python dependencies, command
  src/<id>/            the code; app.py has main()
  tests/
```

`app.yaml`:

```yaml
name: "PDF Compressor"
description: "Compress PDF files using Ghostscript"
category: media
tags: [pdf, compression]
icon: icon.png             # optional: a file in the app folder, or an icon-theme name
python: "3.13"             # optional: pin the interpreter (e.g. for packages without newer wheels)
system_dependencies:
  - pygobject-build        # presets from micro_apps/system_deps.yaml
  - gtk3
  - ghostscript
  - name: my-tool          # or defined inline
    description: "My tool"
    check: {binary: my-tool}       # binary | pkg_config | typelib | library
    packages: {apt: my-tool, dnf: my-tool}
```

`pyproject.toml` declares the command the app is started with:

```toml
[project.gui-scripts]
pdf-compressor = "pdf_compressor.app:main"
```

Apps keep user settings in `~/.config/automatall/<id>/` and other data in
`~/.local/share/automatall/<id>/`, never in their own folder: an installed app's
folder is replaced on every update.

## Develop

```bash
uv run main.py                                   # manager GUI on this checkout
uv run micro-apps install -e symlink_creator     # editable: runs your working tree
```

### Tests

```bash
uv run run_tests.py                     # the manager and every app: unit + GUI tests (~1 min)
uv run run_tests.py --integration       # also real installs into a throwaway sandbox (minutes)
uv run run_tests.py manager pdf_compressor # only these suites
uv run run_tests.py --show -v           # watch the GUI tests on your display, with all output
```

GUI tests never open windows on your screen: the runner starts private headless
displays and a private D-Bus session, and hides your `DISPLAY`/`WAYLAND_DISPLAY`
from the tests. With Xvfb installed (`sudo apt install xvfb`, recommended) every
toolkit draws on a private X display; without it GTK uses Broadway, Qt its
offscreen platform and SDL its dummy driver, and the manager's own Tk GUI tests
are skipped.

To run anything else the same way, for example an app you want to screenshot:

```bash
uv run python -m tests.headless gtk4 -- uv run --project apps/duplicate_cleaner duplicate-cleaner
```
 A plain `python -m unittest` runs only the
fast unit tests. Tiers and displays are explained in [tests/headless.py](tests/headless.py).

An app's GUI tests check `"gui" in MICRO_APPS_TEST_TIERS` before opening any
window; see [apps/duplicate_cleaner/tests](apps/duplicate_cleaner/tests).

`update` reinstalls an app when its committed files change (or its version in
`pyproject.toml` does); editable installs always run the working tree.

New apps: the **App Generator** app (`apps/app_template`) creates the folder
above with a GTK 3 skeleton. Run it from the checkout (`micro-apps install -e app_template`)
or set `MICRO_APPS_DIR`.

### Apps in their own repository

An app can move to a repository of its own without changing how it is installed.
That repository needs the same `app.yaml` and `pyproject.toml`; list it in
`catalog.yaml`:

```yaml
external:
  - id: my_tool
    repo: https://github.com/<you>/my-tool.git
    ref: main      # optional
    path: .        # optional: folder inside the repository
```

# Roadmap

- APP: overleaf connector to local files and git.
- APP: syncthin
- APP: sanitize .bib files (check for published preprints; clean entries)
- Manager: a help button beside each app that shows its README.
- Musiqiya: see [its roadmap](https://github.com/GluonTools/musiqiya#roadmap).

- APP: epub 2 pdf
- APP: organize in space clickable icons that open the associated folder.
