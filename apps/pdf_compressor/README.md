<img src="icon.svg" alt="" width="64" align="right">

# PDF Compressor

Makes a PDF smaller by rewriting it with Ghostscript at a chosen quality
preset. The original file is kept; the result is saved as a new file next to
it.

## Install

    micro-apps install pdf_compressor

It needs Ghostscript (the `gs` command) and GTK 3, plus a C compiler,
pkg-config and the GObject-introspection and Cairo development headers
(PyGObject is compiled during the install). The manager checks them and offers
the install command. Start it from the app menu, or with `pdf-compressor`.

## How to use

1. Choose the file: type its path in **Input PDF** or click **Browse...**.
   The app shows its size and "✓ Valid PDF" when the file can be used.
2. The **Output** field fills in by itself with
   `<name>_compressed.pdf` in the same folder as the input.
3. Pick a **Preset**:

   | Preset                 | Ghostscript setting | What it gives                               |
   |------------------------|---------------------|---------------------------------------------|
   | Screen (Smallest)      | `/screen`           | Low quality, smallest size (~72 dpi)        |
   | eBook (Balanced)       | `/ebook`            | Medium quality, medium size (~150 dpi), the default |
   | Printer (High Quality) | `/printer`          | High quality, larger size (~300 dpi)        |
   | PrePress (Best)        | `/prepress`         | Best quality, largest size (color preserved) |
   | Default                | `/default`          | Ghostscript's default settings              |

4. Click **🗜️ Compress PDF**. When it is done, a dialog shows the original
   size, the new size, the reduction and where the file was saved.

**Clear** empties all fields.

## Good to know

- The work is done by `gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4
  -dPDFSETTINGS=<preset>`. The input file is never changed.
- The output always goes to `<name>_compressed.pdf` next to the input. Typing
  another path in **Output**, or choosing one with its **Browse...** button,
  currently has no effect.
- If the output file already exists, it is overwritten without asking.
- After compressing one file, click **Clear** before choosing another one;
  otherwise the output name of the first file is kept and that file is
  overwritten.
- A PDF that is already compact can come out larger; the reduction then shows
  as 0%.
- The window does not respond while Ghostscript runs. A run that takes more
  than 5 minutes is stopped.
- Nothing is stored: no settings, no history.

## Develop

    uv run --project apps/pdf_compressor pdf-compressor   # run from a checkout
    uv run run_tests.py pdf_compressor                    # its tests, headless
