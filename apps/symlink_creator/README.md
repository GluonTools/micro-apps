<img src="icon.svg" alt="" width="64" align="right">

# Symlink Creator

A small window to create a symbolic link (a shortcut that points to a file or
folder) without the terminal. You give it a target, a folder to put the link
in, and a name; it creates the link and checks that it points where it should.

## Install

    automatall install symlink_creator

It needs GTK 3, plus a C compiler and the GObject-introspection and Cairo
headers to build PyGObject; the manager checks them and offers the install
command. Start it from the app menu, or with `symlink-creator`.

## How to use

The window is called **Create Symbolic Link**.

1. **Target**: the file or folder the link will point to. Type the path, drag
   it from your file manager onto the field, or press **Browse...**.
2. **Destination**: the folder where the link will be created. Type it, drag
   a folder onto the field, or press **Browse...**.
3. **Name**: the name of the link. It is filled in from the target's name;
   change it if you want another one.
4. Press **🔗 Create Link**. A message says **Link created successfully!**, or
   shows what went wrong (the target does not exist, the destination is not a
   folder, permission denied, ...).

**Clear** empties all fields.

## Good to know

- If something with the same name already exists in the destination folder
  (a file or another link), it is **deleted without asking** and replaced by
  the new link. If a folder with that name exists, creating the link fails.
- The **Browse...** button next to Target picks files only. To link a folder,
  type its path or drag it onto the field.
- The link stores the target path exactly as written. Use full paths (starting
  with `/`): a relative path is read from the link's folder, so it may point
  somewhere else than you expect.
- The app stores no settings.

## Develop

    uv run --project apps/symlink_creator symlink-creator   # run from a checkout
    uv run run_tests.py symlink_creator                      # its tests, headless
