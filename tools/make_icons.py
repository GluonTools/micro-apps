"""The icon family: a rounded square in the app's colour with a white symbol.

    python3 tools/make_icons.py          # rewrites apps/<id>/icon.svg and micro_apps/icon.svg

Colours by kind: red for PDF tools, blue for files and folders, green for
syncing and games, purple for media and making apps, teal for writing, grey for
examples.
To add an app, add a line to APPS (128×128 canvas, symbol within ~20–108).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def w(width=7):
    return f'stroke="#fff" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" fill="none"'
W = w()
F = 'fill="#fff"'

APPS = {
    # id: (name, top colour, bottom colour, glyph)
    "micro-apps": ("Micro Apps", "#5e5c64", "#3d3846", f'''
        <rect x="30" y="30" width="30" height="30" rx="7" {F}/><rect x="68" y="30" width="30" height="30" rx="7" {F} opacity=".75"/>
        <rect x="30" y="68" width="30" height="30" rx="7" {F} opacity=".75"/><rect x="68" y="68" width="30" height="30" rx="7" {F}/>'''),
    "musiqiya": ("Musiqiya", "#c061cb", "#813d9c", f'''
        <path d="M48 84 V34 l34 -8 v48" {W}/><circle cx="38" cy="86" r="12" {F}/><circle cx="72" cy="76" r="12" {F}/>
        <path d="M108 104 c-14 0 -22 -9 -18 -24 c14 0 22 9 18 24 z" fill="#8ff0a4"/>
        <path d="M107 103 c-4 -6 -8 -11 -14 -19" stroke="#26a269" stroke-width="2.5" fill="none" stroke-linecap="round"/>'''),
    "pdf_compressor": ("PDF Compressor", "#ed333b", "#a51d2d", f'''
        <path d="M44 26 h30 l16 16 v60 h-46 z" {W}/><path d="M74 26 v16 h16" {W}/>
        <path d="M22 64 h14 M30 56 l8 8 -8 8 M106 64 h-14 M98 56 l-8 8 8 8" {w(6)}/>'''),
    "pdf_concatenator": ("PDF Concatenator", "#ed333b", "#a51d2d", f'''
        <path d="M24 30 h28 v40 h-28 z M76 30 h28 v40 h-28 z" {W}/>
        <path d="M38 78 v8 q0 8 8 8 h36 q8 0 8 -8 v-8 M64 94 v12" {W}/>'''),
    "pdf_sanitizer": ("PDF Sanitizer", "#ed333b", "#a51d2d", f'''
        <path d="M34 24 h30 l16 16 v34 M34 24 v76 h26" {W}/><path d="M64 24 v16 h16" {W}/>
        <path d="M86 70 l18 6 v12 q0 12 -18 20 q-18 -8 -18 -20 v-12 z" {F}/><path d="M78 88 l6 6 10 -12" stroke="#a51d2d" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'''),
    "duplicate_cleaner": ("Duplicate Cleaner", "#ffa348", "#c64600", f'''
        <rect x="26" y="24" width="44" height="56" rx="6" {W} opacity=".55"/><rect x="48" y="44" width="44" height="56" rx="6" {W}/>
        <path d="M88 26 l14 14 M102 26 l-14 14" {w(6)}/>'''),
    "symlink_creator": ("Symlink Creator", "#62a0ea", "#1a5fb4", f'''
        <path d="M54 74 l20 -20" {W}/><path d="M60 46 l8 -8 a14 14 0 0 1 20 20 l-8 8 M68 82 l-8 8 a14 14 0 0 1 -20 -20 l8 -8" {W}/>'''),
    "the_file_land": ("The File Land", "#f6d32d", "#c88800", f'''
        <path d="M64 20 l36 20 v44 l-36 20 l-36 -20 v-44 z" {W}/>
        <path d="M64 44 a12 12 0 0 1 12 12 c0 10 -12 22 -12 22 s-12 -12 -12 -22 a12 12 0 0 1 12 -12 z" {F}/>'''),
    "projects_manager": ("Projects Manager", "#3584e4", "#1c71d8", f'''
        <path d="M22 40 q0 -8 8 -8 h22 l8 8 h38 q8 0 8 8 v42 q0 8 -8 8 h-68 q-8 0 -8 -8 z" {W}/>
        <path d="M40 62 l6 6 10 -12 M64 64 h24 M40 82 h48" {w(6)}/>'''),
    "latex_tools": ("LatexTools", "#33b2a4", "#1a7268", f'''
        <path d="M84 28 h-52 l26 34 -26 34 h40" {W}/>
        <path d="M94 62 l5 13 13 5 -13 5 -5 13 -5 -13 -13 -5 13 -5 z" {F}/>'''),
    "sync_master": ("Sync Master", "#2ec27e", "#26a269", f'''
        <path d="M30 60 a34 34 0 0 1 60 -20 M98 68 a34 34 0 0 1 -60 20" {W}/>
        <path d="M92 26 v16 h-16 M36 102 v-16 h16" {W}/><rect x="56" y="50" width="16" height="28" rx="3" {F}/>'''),
    "app_template": ("App Generator", "#9141ac", "#613583", f'''
        <rect x="26" y="34" width="60" height="60" rx="10" {W}/><path d="M56 50 v28 M42 64 h28" {W}/>
        <path d="M96 22 l4 10 10 4 -10 4 -4 10 -4 -10 -10 -4 10 -4 z" {F}/>'''),
    "calculator": ("Calculator", "#77767b", "#5e5c64", f'''
        <rect x="30" y="22" width="68" height="84" rx="10" {W}/><rect x="42" y="34" width="44" height="16" rx="3" {F}/>
        <path d="M46 66 v12 M40 72 h12 M76 66 l8 8 M84 66 l-8 8 M40 92 h12 M76 90 h8 M76 96 h8" {w(5)}/>'''),
    "hello_world": ("Hello World", "#33c7de", "#1c8a9c", f'''
        <path d="M24 34 q0 -10 10 -10 h60 q10 0 10 10 v36 q0 10 -10 10 h-36 l-18 16 v-16 h-6 q-10 0 -10 -10 z" {W}/>
        <circle cx="46" cy="52" r="5" {F}/><circle cx="64" cy="52" r="5" {F}/><circle cx="82" cy="52" r="5" {F}/>'''),
    "infinite_snake": ("Infinite Snake", "#57e389", "#26a269", f'''
        <path d="M64 64 c-10 -14 -20 -22 -30 -22 a22 22 0 0 0 0 44 c10 0 20 -8 30 -22 c10 -14 20 -22 30 -22 a22 22 0 0 1 0 44 c-10 0 -20 -8 -30 -22" {w(9)}/>
        <circle cx="94" cy="86" r="11" {F}/><circle cx="98" cy="83" r="3" fill="#1e7a4f"/>
        <path d="M104 90 l7 3 m-7 -3 l6 6" stroke="#e01b24" stroke-width="2.5" stroke-linecap="round"/>'''),
}

for app_id, (name, top, bottom, glyph) in APPS.items():
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
  <title>{name}</title>
  <defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>
  <rect x="4" y="8" width="120" height="118" rx="28" fill="#000" opacity=".18"/>
  <rect x="4" y="4" width="120" height="118" rx="28" fill="url(#bg)"/>
  <rect x="4" y="4" width="120" height="118" rx="28" fill="none" stroke="#fff" stroke-opacity=".15" stroke-width="2"/>
  <g>{glyph}</g>
</svg>
'''
    target = ROOT / "micro_apps" / "icon.svg" if app_id == "micro-apps" else ROOT / "apps" / app_id / "icon.svg"
    if app_id != "micro-apps" and not (target.parent / "app.yaml").exists():
        print(f"{app_id}: lives in its own repository; copy its icon there:")
        target = ROOT / "build" / "icons" / f"{app_id}.svg"
        target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(svg)
    print(target.relative_to(ROOT))
