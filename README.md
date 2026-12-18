# Automatall

A catalog of small personal apps and a manager that installs only the ones you
need on each machine. Every app is installed into an environment of its own
(`uv tool install`), so apps never share or fight over Python dependencies, and
each one gets a launcher in the system app menu.

## Set up a machine

The only prerequisite is [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
uv tool install --managed-python git+https://github.com/agussomacal/Automatall.git
automatall menu-entry        # optional: put the manager itself in the app menu
```

`--managed-python` gives the manager a Python that includes Tkinter, which the
graphical manager needs (Debian and Ubuntu ship Tkinter separately as `python3-tk`).

## Use it

The graphical manager is `automatall-gui` (or `uv run main.py` from a checkout).
It lists the catalog, shows each app's system dependencies, and installs,
updates, removes and launches apps.

The same from the command line:

```bash
automatall list                     # the catalog; `--installed` for yours
automatall info pdf_compressor      # details and system dependencies
automatall install symlink_creator  # checks system packages, then installs
automatall run symlink_creator      # or start it from the app menu
automatall update                   # fetch the catalog, reinstall apps that changed
automatall remove symlink_creator
```

Before installing, the manager checks the app's system dependencies (GTK,
Ghostscript, the headers PyGObject is compiled against, …) and offers the
`apt`/`dnf`/`pacman`/`brew` command that installs the missing ones.

By default the catalog is this GitHub repository. To use another one, pass
`--catalog`, set `AUTOMATALL_CATALOG`, or write it to `~/.config/automatall/config.yaml`:

```yaml
catalog: https://github.com/agussomacal/Automatall.git#master   # URL#branch, or a local folder
```

Run from a checkout, the manager uses that checkout as its catalog.

## How the repository is organised

```
automatall/            the manager (CLI, GUI, catalog, installer)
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
  - pygobject-build        # presets from automatall/system_deps.yaml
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
uv run automatall install -e symlink_creator     # editable: runs your working tree
uv run --project apps/symlink_creator python -m unittest discover -s apps/symlink_creator/tests
uv run python -m unittest discover -s tests      # the manager's tests
```

`update` reinstalls an app when its committed files change (or its version in
`pyproject.toml` does); editable installs always run the working tree.

New apps: the **App Generator** app (`apps/app_template`) creates the folder
above with a GTK 3 skeleton. Run it from the checkout (`automatall install -e app_template`)
or set `AUTOMATALL_APPS_DIR`.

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
- APP: clean latex: find unused references/equations etc and change them.
- APP: syncthin
- APP: sanitize .bib files (check for published preprints; clean entries)
- Add READMES for each app and add a ask button beside each app that shows you the readme.

- APP: epub 2 pdf
- APP: organize in space clickable icons that open the associated folder.
