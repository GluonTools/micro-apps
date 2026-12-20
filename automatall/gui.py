"""Graphical manager: browse the catalog, install, update, remove and launch apps.

Built on Tkinter so the manager has nothing to compile. Slow work (git, uv)
runs on a worker thread; its output streams into the log panel.
"""
from __future__ import annotations

import queue
import shlex
import sys
import threading
from typing import Callable

try:
    import tkinter as tk
    from tkinter import font as tkfont
    from tkinter import messagebox, ttk
except ImportError:  # Debian/Ubuntu ship Tk separately from Python
    tk = None

from . import selfupdate
from .catalog import App, CatalogError, Source, default_source
from .environment import unsnap
from .manager import Manager, ManagerError, with_privileges

ALL = "All categories"


LIST_ICON, DETAILS_ICON = 20, 48
MANAGER_ICON = selfupdate.ICON


def load_icon(path, size: int):
    """A PhotoImage of an icon file scaled to `size` pixels high, or None if Tk cannot read it."""
    if path is None:
        return None
    try:
        if str(path).endswith(".svg"):
            return tk.PhotoImage(file=str(path), format=f"svg -scaletoheight {size}")
        image = tk.PhotoImage(file=str(path))
        factor = max(1, image.height() // size)
        return image.subsample(factor, factor) if factor > 1 else image
    except tk.TclError:
        return None


class ManagerWindow:
    def __init__(self, root: "tk.Tk", source: Source):
        self.root = root
        self.events: queue.Queue = queue.Queue()
        self.manager = Manager(source, log=lambda line: self.events.put(("log", line)))
        self.busy = False
        self.rows: dict[str, dict] = {}   # app id -> status snapshot from the worker
        self.mine: selfupdate.SelfUpdate | None = None   # an update of the manager itself

        root.title("Automatall")
        self.icons: dict[tuple[str, int], object] = {}
        window_icon = load_icon(MANAGER_ICON, 64)
        if window_icon is not None:
            root.iconphoto(True, window_icon)
            self.icons[("automatall", 64)] = window_icon
        root.geometry("980x700")
        root.minsize(760, 480)
        self._build()
        self._poll()
        self.reload(refresh=False)

    # ----- layout -----

    def _build(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        base = tkfont.nametofont("TkDefaultFont")
        self.title_font = base.copy()
        self.title_font.configure(size=base.cget("size") + 4, weight="bold")
        style.configure("Treeview", rowheight=26)

        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill="both", expand=True)

        # Filters
        bar = ttk.Frame(outer)
        bar.pack(fill="x")
        ttk.Label(bar, text="Search").pack(side="left", padx=(0, 6))
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self._render())
        entry = ttk.Entry(bar, textvariable=self.search)
        entry.pack(side="left", fill="x", expand=True)
        entry.focus_set()
        self.category = tk.StringVar(value=ALL)
        self.category_box = ttk.Combobox(bar, textvariable=self.category, state="readonly", width=18, values=[ALL])
        self.category_box.pack(side="left", padx=(8, 0))
        self.category_box.bind("<<ComboboxSelected>>", lambda _: self._render())
        self.installed_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text="Installed only", variable=self.installed_only,
                        command=self._render).pack(side="left", padx=8)
        self.refresh_button = ttk.Button(bar, text="Fetch updates", command=lambda: self.reload(refresh=True))
        self.refresh_button.pack(side="left")

        # The manager's own update, shown only when there is one
        self.self_bar = ttk.Frame(outer, padding=(8, 6), style="Update.TFrame")
        style.configure("Update.TFrame", background="#fff1d6")
        style.configure("Update.TLabel", background="#fff1d6", foreground="#6b3d00")
        self.self_icon = ttk.Label(self.self_bar, style="Update.TLabel")
        self.self_icon.pack(side="left", padx=(0, 8))
        self.self_label = ttk.Label(self.self_bar, style="Update.TLabel")
        self.self_label.pack(side="left")
        self.self_button = ttk.Button(self.self_bar, text="Update and Restart", command=self.update_manager)
        self.self_button.pack(side="right")
        self.self_bar_anchor = bar

        # Bottom: status line, then the log above it
        self.status = ttk.Label(outer, foreground="#555")
        self.status.pack(side="bottom", anchor="w", pady=(6, 0))
        log_frame = ttk.LabelFrame(outer, text="Output", padding=4)
        log_frame.pack(side="bottom", fill="x", pady=(10, 0))
        self.log = tk.Text(log_frame, height=8, wrap="word", state="disabled",
                           font=tkfont.nametofont("TkFixedFont"), borderwidth=0)
        log_scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=log_scroll.set)
        self.log.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="left", fill="y")

        # Catalog list | details
        panes = ttk.PanedWindow(outer, orient="horizontal")
        panes.pack(fill="both", expand=True, pady=(10, 0))

        list_frame = ttk.Frame(panes)
        self.tree = ttk.Treeview(list_frame, columns=("category", "status"), selectmode="browse")
        self.tree.heading("#0", text="App")
        self.tree.heading("category", text="Category")
        self.tree.heading("status", text="Status")
        self.tree.column("#0", width=240)
        self.tree.column("category", width=100, stretch=False)
        self.tree.column("status", width=150, stretch=False)
        self.tree.tag_configure("installed", foreground="#1d6b2f")
        self.tree.tag_configure("update", foreground="#a35a00")
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._show_details())
        self.tree.bind("<Double-1>", lambda _: self._default_action())
        panes.add(list_frame, weight=3)

        details = ttk.Frame(panes, padding=(12, 0, 0, 0))
        header = ttk.Frame(details)
        header.pack(anchor="w", fill="x")
        self.d_icon = ttk.Label(header)
        self.d_icon.pack(side="left", padx=(0, 10))
        self.d_name = ttk.Label(header, font=self.title_font)
        self.d_name.pack(side="left", anchor="w")
        self.d_desc = ttk.Label(details, wraplength=320, justify="left")
        self.d_desc.pack(anchor="w", pady=(4, 0))
        buttons = ttk.Frame(details)
        buttons.pack(anchor="w", pady=12)
        self.b_install = ttk.Button(buttons, text="Install", command=self.install_selected)
        self.b_launch = ttk.Button(buttons, text="Launch", command=self.launch_selected)
        self.b_update = ttk.Button(buttons, text="Update", command=self.update_selected)
        self.b_remove = ttk.Button(buttons, text="Remove", command=self.remove_selected)
        for b in (self.b_install, self.b_launch, self.b_update, self.b_remove):
            b.pack(side="left", padx=(0, 6))
        self.d_meta = ttk.Label(details, justify="left", foreground="#555")
        self.d_meta.pack(anchor="w")
        self.d_deps = ttk.Label(details, justify="left")
        self.d_deps.pack(anchor="w", pady=(8, 0))
        panes.add(details, weight=2)

        self._show_details()

    # ----- worker plumbing -----

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self._append_log(payload)
                elif kind == "call":
                    payload()
        except queue.Empty:
            pass
        self.root.after(80, self._poll)

    def _append_log(self, line: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _in_background(self, work: Callable[[], object], done: Callable[[object], None] | None = None,
                       label: str = "Working…") -> None:
        if self.busy:
            return
        self._set_busy(True, label)

        def target():
            try:
                result = work()
            except (CatalogError, ManagerError, OSError) as e:
                self.events.put(("log", f"error: {e}"))
                self.events.put(("call", lambda e=e: messagebox.showerror("Automatall", str(e), parent=self.root)))
                result = None
            self.events.put(("call", lambda: self._finish(done, result)))

        threading.Thread(target=target, daemon=True).start()

    def _finish(self, done, result) -> None:
        self._set_busy(False)
        if done:
            done(result)

    def _set_busy(self, busy: bool, label: str = "") -> None:
        self.busy = busy
        self.root.configure(cursor="watch" if busy else "")
        self.refresh_button.state(["disabled"] if busy else ["!disabled"])
        self.self_button.state(["disabled"] if busy else ["!disabled"])
        if busy:
            self.status.configure(text=label)
        self._show_details()

    # ----- data -----

    def _snapshot(self) -> dict[str, dict]:
        """Runs on the worker: everything the list needs, so the UI thread never waits."""
        catalog = self.manager.catalog
        tools = self.manager.installed_tools()
        outdated = {a.id for a in self.manager.outdated()}
        rows = {}
        for app in catalog.apps.values():
            missing = [d for d in app.system_dependencies if not d.is_satisfied()]
            rows[app.id] = {"app": app, "installed": tools.get(app.package),
                            "outdated": app.id in outdated, "missing": missing}
        for error in catalog.errors:
            self.events.put(("log", f"warning: {error}"))
        try:     # a new machine, or a cleared ~/.local/share: put the menu entries and icons back
            for app in self.manager.repair_launchers(tools):
                self.events.put(("log", f"Put {app.name} back in the app menu"))
        except Exception as error:
            self.events.put(("log", f"warning: could not check the app-menu entries: {error}"))
        mine = self.manager.self_update()
        self.events.put(("call", lambda: self._show_self_update(mine)))
        return rows

    def reload(self, refresh: bool) -> None:
        def work():
            if refresh:
                self.manager.reload(refresh=True)
            return self._snapshot()  # loads the catalog on first use
        self._in_background(work, self._loaded, "Fetching the catalog…" if refresh else "Loading the catalog…")

    def _loaded(self, rows) -> None:
        if rows is None:
            return
        self.rows = rows
        categories = sorted({r["app"].category for r in rows.values()})
        self.category_box.configure(values=[ALL, *categories])
        self._render()

    def _render(self) -> None:
        selected = self._selected_id()
        self.tree.delete(*self.tree.get_children())
        query = self.search.get().strip().lower()
        category = self.category.get()
        shown = 0
        for app_id, row in sorted(self.rows.items(), key=lambda kv: kv[1]["app"].name.lower()):
            app: App = row["app"]
            if category != ALL and app.category != category:
                continue
            if self.installed_only.get() and not row["installed"]:
                continue
            if query and query not in " ".join([app.id, app.name, app.description, *app.tags]).lower():
                continue
            if row["outdated"]:
                status, tag = f"v{row['installed']} · update", "update"
            elif row["installed"]:
                status, tag = f"Installed v{row['installed']}", "installed"
            else:
                status, tag = "Not installed", ""
            icon = self.icon(app, LIST_ICON)
            self.tree.insert("", "end", iid=app_id, text=" " + app.name, values=(app.category, status), tags=(tag,),
                             **({"image": icon} if icon else {}))
            shown += 1
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
        installed = sum(1 for r in self.rows.values() if r["installed"])
        updates = sum(1 for r in self.rows.values() if r["outdated"])
        self.status.configure(text=f"{shown} of {len(self.rows)} apps shown · {installed} installed · "
                                   f"{updates} with updates · catalog: {self.manager.source}")
        self._show_details()

    def _show_self_update(self, mine) -> None:
        self.mine = mine
        if mine is None:
            self.self_bar.pack_forget()
            return
        self.self_label.configure(text=f"A new version of Automatall, this manager, is available ({mine.change}).")
        small = self.icons.get(("automatall", LIST_ICON)) or load_icon(MANAGER_ICON, LIST_ICON)
        if small is not None:
            self.icons[("automatall", LIST_ICON)] = small
            self.self_icon.configure(image=small)
        self.self_bar.pack(fill="x", pady=(10, 0), after=self.self_bar_anchor)

    def update_manager(self) -> None:
        if not self.mine:
            return

        def work():
            self.manager.update_self()
            return True

        def done(ok):
            if ok:
                selfupdate.restart_gui()
                self.root.destroy()
        self._in_background(work, done, "Updating Automatall…")

    def icon(self, app: App, size: int):
        """The app's icon file at `size` pixels, or None (Tk 9 reads SVG; older Tk only PNG/GIF)."""
        key = (app.id, size)
        if key not in self.icons:
            self.icons[key] = load_icon(app.icon_file, size)
        return self.icons[key]

    def _selected_id(self) -> str | None:
        selection = self.tree.selection()
        return selection[0] if selection else None

    def _selected(self) -> dict | None:
        app_id = self._selected_id()
        return self.rows.get(app_id) if app_id else None

    def _show_details(self) -> None:
        row = self._selected()
        buttons = (self.b_install, self.b_launch, self.b_update, self.b_remove)
        if row is None:
            self.d_name.configure(text="Select an app")
            self.d_icon.configure(image="")
            for label in (self.d_desc, self.d_meta, self.d_deps):
                label.configure(text="")
            for b in buttons:
                b.state(["disabled"])
            return
        app: App = row["app"]
        self.d_name.configure(text=app.name)
        self.d_icon.configure(image=self.icon(app, DETAILS_ICON) or "")
        self.d_desc.configure(text=app.description)
        meta = [f"Category: {app.category}", f"Version: {app.version}"]
        if app.tags:
            meta.append("Tags: " + ", ".join(app.tags))
        if row["installed"]:
            meta.append(f"Installed: v{row['installed']}" + ("  (update available)" if row["outdated"] else ""))
        self.d_meta.configure(text="\n".join(meta))
        if app.system_dependencies:
            missing = {d.name for d in row["missing"]}
            lines = ["System dependencies:"] + [
                f"  {'✗' if d.name in missing else '✓'} {d.description}" + (" (optional)" if d.optional else "")
                for d in app.system_dependencies]
            self.d_deps.configure(text="\n".join(lines))
        else:
            self.d_deps.configure(text="No system dependencies")
        installed = bool(row["installed"])
        enable = {
            self.b_install: not installed,
            self.b_launch: installed and bool(app.command),
            self.b_update: installed and row["outdated"],
            self.b_remove: installed,
        }
        for button, on in enable.items():
            button.state(["!disabled"] if on and not self.busy else ["disabled"])

    # ----- actions -----

    def _default_action(self) -> None:
        row = self._selected()
        if row and row["installed"]:
            self.launch_selected()

    def install_selected(self) -> None:
        row = self._selected()
        if row is None:
            return
        app: App = row["app"]
        missing = self.manager.missing_dependencies(app)
        privileged = None
        if missing:
            names = "\n".join(f"  • {d.description}" + (" (optional)" if d.optional else "")
                              for d in missing.required + missing.optional)
            if missing.command:
                answer = messagebox.askyesnocancel(
                    "System packages needed",
                    f"{app.name} needs these system packages:\n\n{names}\n\n"
                    f"Install them now? You will be asked for your password.\n\n{shlex.join(missing.command)}",
                    parent=self.root)
                if answer is None:
                    return
                if answer:
                    try:
                        privileged = with_privileges(missing.command, graphical=True)
                    except ManagerError as e:
                        messagebox.showerror("Automatall", str(e), parent=self.root)
                        return
            if privileged is None and missing.required:
                if not missing.command:
                    messagebox.showerror("Automatall", f"{app.name} needs these system packages, and no package is "
                                         f"known for this system. Install them by hand:\n\n{names}", parent=self.root)
                return

        def work():
            if privileged:
                self.manager.run(privileged)
            still = [d for d in self.manager.missing_dependencies(app).required]
            if still:
                raise ManagerError(f"{app.name} still misses: " + ", ".join(d.name for d in still))
            self.manager.install(app)
            return self._snapshot()
        self._in_background(work, self._loaded, f"Installing {app.name}…")

    def update_selected(self) -> None:
        row = self._selected()
        if row:
            app = row["app"]

            def work():
                self.manager.update([app])
                return self._snapshot()
            self._in_background(work, self._loaded, f"Updating {app.name}…")

    def remove_selected(self) -> None:
        row = self._selected()
        if row and messagebox.askyesno("Automatall", f"Remove {row['app'].name}?", parent=self.root):
            app = row["app"]

            def work():
                self.manager.remove(app)
                return self._snapshot()
            self._in_background(work, self._loaded, f"Removing {app.name}…")

    def launch_selected(self) -> None:
        row = self._selected()
        if row:
            try:
                self.manager.launch(row["app"])
            except ManagerError as e:
                messagebox.showerror("Automatall", str(e), parent=self.root)


def run_gui(source: Source | None = None) -> int:
    if tk is None:
        print("The graphical manager needs Tkinter, which this Python lacks.\n"
              "Either install it (Debian/Ubuntu: sudo apt install python3-tk) or reinstall the manager on a\n"
              "uv-managed Python, which includes it:\n"
              "  uv tool install --managed-python --force git+https://github.com/agussomacal/Automatall.git",
              file=sys.stderr)
        return 1
    root = tk.Tk(className=selfupdate.WM_CLASS)
    ManagerWindow(root, source or default_source())
    root.mainloop()
    return 0


def main() -> int:
    unsnap()
    selfupdate.ensure_menu_entry()
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
