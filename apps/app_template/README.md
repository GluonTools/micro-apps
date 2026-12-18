<img src="icon.svg" alt="" width="64" align="right">

# App Generator

A small form that creates the folder of a new Automatall app: the catalog entry,
the package file, a GTK 3 window that starts, a test and an icon. It is a tool
for people who write apps for this repository; see the
[main README](../../README.md) for how apps are laid out and installed.

## Install

Install it from a checkout of this repository, in editable mode, so it can find
the checkout's `apps/` folder:

    automatall install -e app_template

It needs GTK 3, plus a C compiler, pkg-config and the GObject-introspection and
Cairo headers to build PyGObject; the manager checks them and offers the install
command. Start it from the app menu, or with `app-template`.

## How to use

1. Fill in **App Name**, for example `PDF Compressor`. The line below it shows
   the normalized id (`pdf_compressor`) or what is wrong with the name.
2. Fill in **Description** (required, at most 500 characters).
3. Fill in **Category**, for example `media`, `files`, `tools` or `examples`
   (lowercase letters and underscores only).
4. Optionally fill in **Tags** (comma separated) and **Icon URL** (an `http://`
   or `https://` link to a PNG).
5. Click **🚀 Generate App**. A dialog "App Created Successfully!" shows where
   the app was written. **Clear** empties the form.

## What it creates

The new app goes into `apps/<id>/` of the checkout:

```
apps/<id>/
  app.yaml               name, description, category, tags, icon,
                         system dependencies (pygobject-build, gtk3)
  pyproject.toml         package automatall-<id>, version 0.1.0,
                         depends on pygobject, command <id with dashes>
  icon.png               downloaded from Icon URL, or a plain purple 32x32 square
  src/<id>/__init__.py   empty
  src/<id>/app.py        a GTK 3 window with one label, and main()
  src/<id>/logic.py      greeting(): a place for code without GUI
  tests/test_<id>.py     one unit test of greeting()
```

The `apps/` folder is found by looking upwards, from the installed code and from
the current folder, for a folder holding `catalog.yaml` and `apps/`. Set
`AUTOMATALL_APPS_DIR` to send new apps somewhere else. It refuses to overwrite an
app folder that already exists.

What to do next:

1. Write the app in `src/<id>/app.py`, and the parts that need no window in
   `logic.py`, with tests in `tests/`.
2. Add Python packages to `dependencies` in `pyproject.toml`, and system packages
   to `system_dependencies` in `app.yaml` (presets are in
   [automatall/system_deps.yaml](../../automatall/system_deps.yaml)).
3. Try it with `automatall install -e <id>` and `uv run run_tests.py <id>`.
4. Add a `README.md` to the app folder and commit it.

## Good to know

- The "App Structure" box in the window shows an old layout (`config.yaml`,
  `dependencies.yaml`, files at the top of the folder). The list above is what is
  really created.
- Installed without `-e`, it usually cannot find the `apps/` folder and shows an
  error, unless it is started from inside the checkout or `AUTOMATALL_APPS_DIR`
  is set.
- A downloaded icon must be at least 1 KB; if the download fails, the purple
  placeholder is used and the status line says so.
- The success dialog says "Refresh the main hub": in the manager that means
  reloading the catalog.

## Develop

    uv run --project apps/app_template app-template   # run from a checkout
    uv run run_tests.py app_template                 # its tests, headless
