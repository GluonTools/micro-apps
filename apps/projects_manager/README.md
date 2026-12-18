<img src="icon.svg" alt="" width="64" align="right">

# Projects Manager

Create research projects with the same folder layout every time, and keep
track of where each project stands (developing, in review, published,
inactive, ...). All projects live as folders in one projects folder; the app
lists them, shows their status in colour and opens them in your file manager.

## Install

    automatall install projects_manager

It needs GTK 3, plus a C compiler and the GObject-introspection and Cairo
headers to build PyGObject; the manager checks them and offers the install
command. Start it from the app menu, or with `projects-manager`.

## How to use

### Create a project

Under **Create New Project**:

1. **Project Name**: the name of the project folder. The line under the window
   says **Name OK** or what is wrong (characters `< > : " / \ | ? *` are not
   allowed).
2. **Target Folder**: where the project folder is created. It starts at your
   default projects folder; type another path, press **Browse...**, or drag a
   folder onto the line. The folder is created if it does not exist.
3. **Initial Status**: the status the project starts with.
4. Press **📁 Create Template**.

Every new project gets the same template:

    <Project Name>/
      Bibliography/
      Code/
      Notes/
      Boards/
      Article/
        preprint/
        reviews/
        reviews_answer/
        published_version/
      Blog/
      .project_metadata.json

`.project_metadata.json` is a hidden file that holds the project's status and
its creation and last-change dates. The template is fixed in the code; it
cannot be changed from the app.

### Follow your projects

**Your Projects** lists every folder in the default projects folder, sorted by
name. Each row shows a coloured dot with the status, the project name, and:

- **📂 Open**: opens the project folder in your file manager.
- a status menu: pick a new status to save it in the project's metadata file.

The statuses are **Inactive**, **Developing**, **Preprint**, **In Review**,
**Answering Review** and **Published**. "Active" projects are simply those
whose status is not Inactive; nothing is moved or hidden when a project
becomes inactive, it only changes colour (grey). The **Status Legend** under
the list shows the colours.

The list reloads by itself every 10 seconds, so folders you add or remove
elsewhere show up.

### Other buttons

- **⚙ Settings**: choose the **Default Projects Folder** (type it, press
  **Browse...**, or drag a folder onto the window) and the **Default Project
  Status**, then press **Save**.
- **📊 Export List**: saves the list of projects (name, path, status, created
  and modified dates) to a JSON file you choose, `projects_list.json` by
  default.

## Where it keeps its data

- Settings: `~/.config/automatall/projects_manager/settings.yaml` (or under
  `$XDG_CONFIG_HOME` if set). Until you save settings once, the default
  projects folder is `~/Documents/Projects`.
- Each project's status: `.project_metadata.json` inside the project folder.

## Good to know

- The list always shows the **default** projects folder. A project created in
  another Target Folder is created, but does not appear in the list.
- Every subfolder of the projects folder is listed, also folders the app did
  not create. Those show as Developing, and changing their status does
  nothing because they have no metadata file.
- If the default projects folder does not exist yet, the list says **Error
  loading projects** until you create a first project in it.
- The status menus (in the rows, under Initial Status and in Settings) may
  open with nothing selected, even though the project has a status; the
  coloured dot shows the real one. With nothing picked under Initial Status,
  a new project starts as Developing.
- Because the list reloads every 10 seconds, a status menu that is open at
  that moment closes.
- The app never deletes projects.

## Develop

    uv run --project apps/projects_manager projects-manager   # run from a checkout
    uv run run_tests.py projects_manager                       # its tests, headless
