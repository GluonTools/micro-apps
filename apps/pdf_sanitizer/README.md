<img src="icon.svg" alt="" width="64" align="right">

# PDF Sanitizer

Removes hidden text, annotations, form data and metadata from a PDF by turning
every page into a picture and building a new PDF from those pictures. What you
see on the page is kept; everything else is gone. The original file is kept;
the result is saved as a new file next to it.

## Install

    micro-apps install pdf_sanitizer

It needs Poppler's PDF tools (`pdftoppm`), ImageMagick (`convert`) and GTK 3,
plus a C compiler, pkg-config and the GObject-introspection and Cairo
development headers (PyGObject is compiled during the install). The manager
checks them and offers the install command. Start it from the app menu, or
with `pdf-sanitizer`.

## How to use

1. Choose the file: type its path in **Input PDF** or click **Browse...**.
   The app shows its size and "✓ Valid PDF" when the file can be used.
2. The **Output PDF** field fills in by itself with `<name>_sanitized.pdf`
   in the same folder as the input.
3. Pick a **Quality**: **Low (72 DPI)**, **Medium (150 DPI)** (the default),
   **High (300 DPI)** or **Very High (600 DPI)**. Higher is sharper, slower and
   gives a bigger file.
4. Click **🛡️ Sanitize PDF**. If the output file already exists, the app asks
   before overwriting it. When it is done, a dialog shows the input and output
   sizes and where the file was saved.

**Clear** empties all fields.

## Good to know

- How it works: `pdftoppm` renders each page to a PNG image at the chosen
  DPI, in a temporary folder that is deleted afterwards; then ImageMagick's
  `convert` puts the images together into the output PDF.
- The result is images only: text can no longer be selected, searched or
  copied, and links and form fields stop working. The file is often larger
  than the original.
- The output always goes to `<name>_sanitized.pdf` next to the input. Typing
  another path in **Output PDF**, or choosing one with its **Browse...**
  button, currently has no effect.
- After sanitizing one file, click **Clear** before choosing another one;
  otherwise the output name of the first file is kept.
- On some Linux distributions ImageMagick's security policy forbids writing
  PDFs, and the run fails with a "not authorized" error. That policy is set in
  ImageMagick's `policy.xml`.
- The window does not respond while it works. Each of the two steps is stopped
  after 5 minutes.
- Nothing is stored: no settings, no history.

## Develop

    uv run --project apps/pdf_sanitizer pdf-sanitizer   # run from a checkout
    uv run run_tests.py pdf_sanitizer                   # its tests, headless
