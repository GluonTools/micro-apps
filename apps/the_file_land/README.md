<img src="icon.svg" alt="" width="64" align="right">

# The File Land

A file explorer drawn as a map. You place your files and folders on a map as
markers, arrange them where you like, and double-click a marker to open it.
The map does not move, copy or delete anything on disk: markers are only
shortcuts.

## Install

    micro-apps install the_file_land

Qt comes with the app. On X11 desktops Qt 6 also needs the xcb-cursor library
(optional; the manager checks it and offers the install command). Start it
from the app menu, or with `the-file-land`.

## How to use

At start, the **Select Map Modality** window asks which kind of map to open:

- **Hexagon Map (Interactive / Procedural)**: the hex modality.
- **High-Definition Image Map (Static Background)**: the image modality. It
  needs a picture to use as the map (PNG, JPG or BMP): type its path or press
  **Browse**.

Press **Launch Application**. The app remembers the last modality chosen.

### Hexagon map

A sea of hexagons (window **The File Land - Hexagon Modality**) on which you
paint land and place files.

- **Right-click** on the map: **📁 Add Folder Link** or **📄 Add File Link**,
  then choose the folder or file. Its marker goes on the hexagon you clicked.
- **Drag a marker** to move it; it snaps to the nearest hexagon.
- **Double-click a marker** to open the file or folder with its usual
  program.
- **Delete** or **Backspace** removes the selected marker from the map.
- **Drag on empty space** to move around; the **mouse wheel** zooms. When
  zoomed far out, markers become dots.
- **Paint Mode**: tick it, pick a terrain (Land, Forest, Mountain, Desert,
  Ocean) and a **Radius** (0 to 4 hexagons), then click or drag on the map to
  paint. Ocean erases. While Paint Mode is on, clicks paint instead of
  selecting.
- The small map in the bottom-right corner shows land and markers; click or
  drag in it to jump there.

### Image map

Your own picture as the map (window **The File Land - Portal Modality**).
Maps open in tabs; the first one is **Main Map**.

- **Right-click**: **📁 Add Folder Link**, **📄 Add File Link**, or **🌀 Add
  Portal**.
- A **portal** is a marker that leads to another map. In **Configure Portal**
  give a **Portal Name**, optionally a **Custom Icon** (**Browse Icon...**)
  and a **Target Map** (**Select Map / Image...**: a picture becomes a new map,
  a `.json` file reopens a saved map; with none, a new empty map is made).
  Press **Create Portal**. **Double-click** a portal to open its map in a new
  tab.
- **Click** a marker to select it, **Ctrl+click** to add or remove it from the
  selection, **Ctrl+drag** on empty space to select with a box. Drag selected
  markers to move them together.
- **Ctrl+scroll** or **Ctrl + Plus / Minus** resizes the selected markers.
- **Delete** or **Backspace** removes the selected markers from the map.
- **Double-click** a file or folder marker to open it.
- **Drag on empty space** to move around; the **mouse wheel** zooms. The small
  map in the bottom-right corner shows where you are; click in it to jump.
- **📷 Change Background** replaces the picture of the current map.
- **❓ Help** lists these shortcuts.
- Close a tab with its **×**; the last tab cannot be closed.

Everything is saved as you go.

## Where it keeps its data

Under `~/.local/share/automatall/the_file_land/` (or `$XDG_DATA_HOME`):

- `global_app_state.json`: the last modality chosen.
- `hex_modality/layout_state.json`: the hexagon map (painted terrain and
  markers).
- `image_modality/maps/`: one `.json` file per image map (`main_map.json` for
  the main one) and copies of the pictures you chose as backgrounds or portal
  targets.

Settings, under `~/.config/automatall/the_file_land/` (or `$XDG_CONFIG_HOME`):
`hex_modality.settings.yaml` and `image_modality.settings.yaml`, created with
default values on first start. You can edit them by hand: colours of the sea,
land and grid, hexagon size, font, the zoom level below which markers become
dots, and `defaults.folder_icon` / `defaults.file_icon` (path to a picture to
use as marker icon). The image modality uses only the font and the icons.

## Good to know

- Markers whose file or folder no longer exists are dropped when a map is
  opened, and are gone from the map after the next save.
- The hexagon map selects one marker at a time.
- For the image modality, the picture chosen in the start window is used only
  the first time, to create the main map. Later the start window still asks
  for a valid picture, but the main map keeps its own; use **📷 Change
  Background** to change it.

## Develop

    uv run --project apps/the_file_land the-file-land   # run from a checkout

It has no tests yet.
