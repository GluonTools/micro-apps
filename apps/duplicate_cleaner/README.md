<img src="icon.svg" alt="" width="64" align="right">

# Duplicate Cleaner

Finds files with identical contents in a folder and moves the extra copies to
the trash. It compares the bytes of the files, not their names, so `photo.jpg`
and `photo (1).jpg` count as duplicates only if they are really the same file.
The window is titled "Duplicate Finder".

## Install

    micro-apps install duplicate_cleaner

It needs GTK 4 and Libadwaita, plus a C compiler, pkg-config and the
GObject-introspection and Cairo development headers (PyGObject is compiled
during the install). The manager checks them and offers the install command.
Start it from the app menu, or with `duplicate-cleaner`.

## How to use

1. Choose a folder: type its path in **Folder:**, click **Browse**, or drag a
   folder from your file manager onto the field.
2. Click **🔍 Scan for Duplicates**. The status line then says how many
   duplicate groups were found.
3. The results fill two lists. For each group of identical files, the one with
   the shortest file name goes to **Files to KEEP**; every other copy goes to
   **Files to DELETE**.
4. To keep a different copy, drag it from **Files to DELETE** onto the
   **Files to KEEP** list. See "Good to know" before doing this when there is
   more than one group.
5. Click **🗑️ Clean Up Selected**, then **Delete** in the confirmation dialog.
   Every file in **Files to DELETE** is moved to the trash.

## Good to know

- **How duplicates are found:** files are first grouped by exact size; files
  that share a size are then read in full and compared by SHA-256 hash. Files
  with the same hash are duplicates. Names, dates and locations are ignored.
- **What cleaning does:** the extra copies are sent to your system trash (with
  the `send2trash` library), not deleted for good. The confirmation dialog says
  "permanently delete" and "cannot be undone", but you can restore them from
  the trash.
- Only files directly inside the chosen folder are scanned; subfolders are not.
  The **Scan Options...** menu entry (subfolders, minimum size, extensions)
  shows a dialog but its settings are not used yet.
- Hidden files (names starting with `.`) are skipped.
- Dragging a file onto **Files to KEEP** swaps it with the *first* file in
  that list, which may belong to another group. That can leave every copy of
  some file in **Files to DELETE**. Check both lists before cleaning.
- Scanning a second time in the same window adds the new results to the old
  ones. Close and reopen the app before scanning again.
- The "~N MB could be freed" figure is only an estimate and can be wrong when
  the duplicate groups have different sizes.
- Nothing is stored: no settings, no history.

## Develop

    uv run --project apps/duplicate_cleaner duplicate-cleaner   # run from a checkout
    uv run run_tests.py duplicate_cleaner                       # its tests, headless
