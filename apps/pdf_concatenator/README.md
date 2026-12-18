<img src="icon.svg" alt="" width="64" align="right">

# PDF Concatenator

Joins several PDF files into one, in the order you choose. You add files by
drag and drop or with a file picker, reorder them, and save the result as a new
PDF. Ghostscript does the merging; the input files are not changed.

## Install

    automatall install pdf_concatenator

It needs Ghostscript (the `gs` command) and GTK 3, plus a C compiler,
pkg-config and the GObject-introspection and Cairo development headers
(PyGObject is compiled during the install). The manager checks them and offers
the install command. Start it from the app menu, or with `pdf-concatenator`.

## How to use

1. Add PDFs: drag them from your file manager onto the **Drop PDF files here**
   area, or click **📂 Browse PDF Files** (you can select several at once).
   They appear under **Added Files** in the order they were added.
2. Reorder: use the **↑** and **↓** buttons on a row to move it up or down.
   Remove one file with its **×** button, or all of them with **Clear All**.
3. **Output Folder** is filled with the folder of the first file you add.
   Change it by typing a path or with **Browse...**.
4. Click **🔗 Merge PDFs** (at least 2 files are needed). A save dialog opens
   in the output folder with the name `merged.pdf`; change the name if you
   like and save. The status line and a dialog show where the file was saved.

## Good to know

- Only files ending in `.pdf` that start with a PDF header are accepted. A
  file that is already in the list is not added twice. Files that fail these
  checks are skipped without a message.
- Merging runs `gs -sDEVICE=pdfwrite`, which rewrites the pages into a new
  PDF. The pages look the same, but things like bookmarks, links or form
  fields may not survive.
- If a file with the chosen name already exists, it is overwritten without
  asking.
- Dropped file names with special characters (accents, `#`, `&`, ...) may not
  be recognised; use **📂 Browse PDF Files** for those.
- The window does not respond while Ghostscript runs. A merge that takes more
  than 5 minutes is stopped.
- Nothing is stored: no settings, no history.

## Develop

    uv run --project apps/pdf_concatenator pdf-concatenator   # run from a checkout
    uv run run_tests.py pdf_concatenator                      # its tests, headless
