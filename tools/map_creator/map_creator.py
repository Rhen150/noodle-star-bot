import tkinter as tk
from tkinter import ttk, simpledialog, filedialog, messagebox
import json
import math
import os

PRESETS = {
    "Path": {"terrain": "path", "enter_cost": 1, "security": 0, "blocked": False, "visual": "#d9d9d9"},
    "Wall": {"terrain": "wall", "enter_cost": 9999, "security": 5, "blocked": True, "visual": "#4a4a4a"},
    "Gate": {"terrain": "gate", "enter_cost": 2, "security": 3, "blocked": False, "visual": "#8b6b2f"},
    "Water": {"terrain": "water", "enter_cost": 3, "security": 0, "blocked": True, "visual": "#5aa3ff"},
    "Mountain": {"terrain": "mountain", "enter_cost": 5, "security": 2, "blocked": True, "visual": "#9b9b9b"},
    "Spawn": {"terrain": "spawn", "enter_cost": 1, "security": 0, "blocked": False, "visual": "#ffd966"},
    "Forest": {"terrain": "forest", "enter_cost": 3, "security": 0, "blocked": False, "visual": "#2d6a1e"},
    "Wetland": {"terrain": "wetland", "enter_cost": 4, "security": 0, "blocked": False, "visual": "#5e8c61"},
    "Dunes": {"terrain": "dunes", "enter_cost": 3, "security": 0, "blocked": False, "visual": "#e2c87d"},
    "Heath": {"terrain": "heath", "enter_cost": 2, "security": 0, "blocked": False, "visual": "#a3b86c"},
    "Beach": {"terrain": "beach", "enter_cost": 2, "security": 0, "blocked": False, "visual": "#f5e6a8"},
    "Cave": {"terrain": "cave", "enter_cost": 4, "security": 1, "blocked": False, "visual": "#5c4033"},
    "River": {"terrain": "river", "enter_cost": 9999, "security": 0, "blocked": True, "visual": "#3d7abf"},
    "Lake": {"terrain": "lake", "enter_cost": 9999, "security": 0, "blocked": True, "visual": "#2a5fa5"},
    "Cliff": {"terrain": "cliff", "enter_cost": 9999, "security": 0, "blocked": True, "visual": "#7a6e5e"},
    "Swamp": {"terrain": "swamp", "enter_cost": 5, "security": 0, "blocked": False, "visual": "#4a5c3a"},
    "Bridge": {"terrain": "bridge", "enter_cost": 2, "security": 0, "blocked": False, "visual": "#a0826d"},
    "Eraser": {"terrain": "path", "enter_cost": 1, "security": 0, "blocked": False, "visual": "#d9d9d9"},
}

# Terrains that count as points of interest in the left panel
POI_TERRAINS = {
    "gate", "spawn", "mountain", "water", "forest", "wetland", "dunes",
    "heath", "beach", "cave", "river", "lake", "cliff", "swamp", "bridge",
}

# Predefined action types — multiple can be active on one tile
ACTION_TYPES = [
    "bank", "mine", "fish", "shop", "craft",
    "forage", "trade", "duel", "rest",
]


def default_tile():
    return {
        "terrain": "path",
        "enter_cost": 1,
        "size": 0,
        "security": 0,
        "blocked": False,
        "spawn": False,
        "events": [],
        "name": "",
        "action_types": [],
        "quest_types": [],
        "visual": PRESETS["Path"]["visual"],
    }


# Defaults for compact format (values that should be omitted when equal)
COMPACT_DEFAULTS = {
    "enter_cost": 1,
    "size": 0,
    "security": 0,
    "blocked": False,
    "spawn": False,
    "name": "",
    "events": [],
    "action_types": [],
    "quest_types": [],
}


def terrain_to_visual(terrain: str) -> str:
    """Map terrain type to visual color."""
    for preset_name, preset in PRESETS.items():
        if preset["terrain"] == terrain:
            return preset["visual"]
    return PRESETS["Path"]["visual"]


def tile_is_interesting(tile: dict) -> bool:
    """Check if a tile has any interesting data (name, actions, quests, events, spawn)."""
    return bool(
        tile.get("name")
        or tile.get("action_types")
        or tile.get("quest_types")
        or tile.get("events")
        or tile.get("spawn")
    )


def edge_cost(a, b):
    return math.ceil((a.get("enter_cost", 1) + b.get("enter_cost", 1)) / 2)


TILE_SIZES = {
    "Small":  (32, 32),
    "Medium": (66, 48),
    "Large":  (110, 80),
}


class MapCreator:
    def __init__(self, root, cols=20, rows=15, tile_size="Medium"):
        self.root = root
        self.cols = cols
        self.rows = rows
        self.cell_w, self.cell_h = TILE_SIZES[tile_size]
        self.tile_size_name = tile_size
        self.width = cols * self.cell_w
        self.height = rows * self.cell_h

        self.grid = [[default_tile() for _ in range(cols)] for _ in range(rows)]
        self.selected_tool = "Select"
        self.paint_value = None  # ("security", 3) or ("enter_cost", 5) or ("size", 2), etc.
        self.selected_cell = None  # (row, col) of the currently selected tile
        self.last_selected = None

        self._build_ui()
        self._draw()
        self._refresh_poi_list()

    # =================================================================
    # UI construction
    # =================================================================

    def _build_ui(self):
        # --- Top toolbar: structural presets ---
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        self.select_btn = ttk.Button(
            toolbar, text="Select", command=lambda: self._select_tool("Select")
        )
        self.select_btn.pack(side=tk.LEFT, padx=2, pady=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        structural = ["Path", "Wall", "Gate", "Water", "Mountain", "Spawn", "Eraser"]
        for name in structural:
            b = ttk.Button(toolbar, text=name, command=lambda n=name: self._select_tool(n))
            b.pack(side=tk.LEFT, padx=2, pady=2)

        ttk.Button(toolbar, text="Save", command=self.save).pack(side=tk.RIGHT, padx=4)
        ttk.Button(toolbar, text="Load", command=self.load).pack(side=tk.RIGHT)
        ttk.Button(toolbar, text="Resize", command=self._resize_grid).pack(side=tk.RIGHT, padx=4)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.RIGHT, fill=tk.Y, padx=4)
        for sz_name in ("Large", "Medium", "Small"):
            b = ttk.Button(toolbar, text=sz_name[0],  width=2,
                           command=lambda n=sz_name: self._set_tile_size(n))
            b.pack(side=tk.RIGHT, padx=1)
        ttk.Label(toolbar, text="Tile:").pack(side=tk.RIGHT, padx=(4, 0))

        # --- Second toolbar: natural terrain presets ---
        toolbar_nat = ttk.Frame(self.root)
        toolbar_nat.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(toolbar_nat, text="Terrain:").pack(side=tk.LEFT, padx=(6, 2))
        natural = [
            "Forest", "Wetland", "Dunes", "Heath", "Beach",
            "Cave", "River", "Lake", "Cliff", "Swamp", "Bridge",
        ]
        for name in natural:
            b = ttk.Button(toolbar_nat, text=name, command=lambda n=name: self._select_tool(n))
            b.pack(side=tk.LEFT, padx=2, pady=2)

        # --- Second toolbar: value paint brushes ---
        toolbar2 = ttk.Frame(self.root)
        toolbar2.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(toolbar2, text="Paint Security:").pack(side=tk.LEFT, padx=(6, 2))
        for i in range(6):
            b = ttk.Button(toolbar2, text=str(i), width=2,
                           command=lambda v=i: self._select_value_tool("security", v))
            b.pack(side=tk.LEFT, padx=1)

        ttk.Separator(toolbar2, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        ttk.Label(toolbar2, text="Paint Size:").pack(side=tk.LEFT, padx=(0, 2))
        for i in range(5):
            b = ttk.Button(toolbar2, text=str(i), width=2,
                           command=lambda v=i: self._select_value_tool("size", v))
            b.pack(side=tk.LEFT, padx=1)

        ttk.Separator(toolbar2, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)

        ttk.Label(toolbar2, text="Traversal:").pack(side=tk.LEFT, padx=(0, 2))
        ttk.Button(toolbar2, text="Loc", width=4,
                   command=lambda: self._select_value_tool("blocked", False)).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar2, text="Block", width=5,
                   command=lambda: self._select_value_tool("blocked", True)).pack(side=tk.LEFT, padx=1)

        # --- Main 3-column layout ---
        body = ttk.Frame(self.root)
        body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Left panel: POI list
        left = ttk.LabelFrame(body, text="Points of Interest", width=200)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(4, 0), pady=4)
        left.pack_propagate(False)

        self.poi_listbox = tk.Listbox(left, activestyle="none", width=28)
        self.poi_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        poi_scroll = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self.poi_listbox.yview)
        poi_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.poi_listbox.config(yscrollcommand=poi_scroll.set)
        self.poi_listbox.bind("<<ListboxSelect>>", self._on_poi_select)
        # Store (row, col) per listbox index
        self._poi_coords = []

        # Centre: canvas
        canvas_frame = ttk.Frame(body)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)

        self.canvas = tk.Canvas(canvas_frame, width=self.width, height=self.height, bg="#222222")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<Motion>", self._on_motion)

        # Right panel: property inspector
        right = ttk.LabelFrame(body, text="Tile Properties", width=220)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 4), pady=4)
        right.pack_propagate(False)

        self._prop_frame = right
        self._prop_widgets = {}
        self._build_property_panel(right)

        # --- Status bar ---
        self.status = ttk.Label(self.root, text="Tool: Select")
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def _build_property_panel(self, parent):
        """Build the right-side property editor widgets."""
        pad = {"padx": 6, "pady": 2}

        ttk.Label(parent, text="(select a tile)").pack(**pad)
        self._prop_widgets["hint"] = parent.winfo_children()[-1]

        # Name
        ttk.Label(parent, text="Name:").pack(anchor=tk.W, **pad)
        self._name_var = tk.StringVar()
        name_entry = ttk.Entry(parent, textvariable=self._name_var, width=22)
        name_entry.pack(**pad)
        name_entry.bind("<Return>", self._on_prop_name)
        name_entry.bind("<FocusOut>", self._on_prop_name)
        self._prop_widgets["name"] = name_entry

        # Action types (checkboxes — multiple can be active)
        ttk.Label(parent, text="Action Types:").pack(anchor=tk.W, **pad)
        action_frame = ttk.Frame(parent)
        action_frame.pack(anchor=tk.W, **pad)
        self._action_vars = {}
        for i, act in enumerate(ACTION_TYPES):
            var = tk.BooleanVar()
            cb = ttk.Checkbutton(action_frame, text=act, variable=var,
                                  command=self._on_prop_action_types)
            cb.grid(row=i // 3, column=i % 3, sticky=tk.W, padx=2)
            self._action_vars[act] = var

        # Quest types (comma-separated custom tags)
        ttk.Label(parent, text="Quest Types:").pack(anchor=tk.W, **pad)
        self._quest_var = tk.StringVar()
        quest_entry = ttk.Entry(parent, textvariable=self._quest_var, width=22)
        quest_entry.pack(**pad)
        quest_entry.bind("<Return>", self._on_prop_quest_types)
        quest_entry.bind("<FocusOut>", self._on_prop_quest_types)
        self._prop_widgets["quest"] = quest_entry
        ttk.Label(parent, text="(comma-separated)", font=("", 8)).pack(anchor=tk.W, padx=6)

        ttk.Separator(parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=4)

        # Terrain (read-only label showing current terrain)
        ttk.Label(parent, text="Terrain:").pack(anchor=tk.W, **pad)
        self._terrain_var = tk.StringVar()
        ttk.Label(parent, textvariable=self._terrain_var).pack(anchor=tk.W, **pad)

        # Blocked toggle
        self._blocked_var = tk.BooleanVar()
        blocked_cb = ttk.Checkbutton(parent, text="Blocked (impassable)",
                                      variable=self._blocked_var,
                                      command=self._on_prop_blocked)
        blocked_cb.pack(anchor=tk.W, **pad)
        self._prop_widgets["blocked"] = blocked_cb

        # Enter cost
        ttk.Label(parent, text="Enter cost:").pack(anchor=tk.W, **pad)
        self._cost_var = tk.StringVar()
        cost_entry = ttk.Entry(parent, textvariable=self._cost_var, width=10)
        cost_entry.pack(anchor=tk.W, **pad)
        cost_entry.bind("<Return>", self._on_prop_cost)
        cost_entry.bind("<FocusOut>", self._on_prop_cost)
        self._prop_widgets["cost"] = cost_entry

        # Size
        ttk.Label(parent, text="Size (0-4):").pack(anchor=tk.W, **pad)
        self._size_var = tk.IntVar()
        size_spin = ttk.Spinbox(parent, from_=0, to=4, textvariable=self._size_var, width=5,
                                 command=self._on_prop_size)
        size_spin.pack(anchor=tk.W, **pad)
        size_spin.bind("<Return>", lambda e: self._on_prop_size())
        self._prop_widgets["size"] = size_spin

        # Security
        ttk.Label(parent, text="Security (0-5):").pack(anchor=tk.W, **pad)
        self._sec_var = tk.IntVar()
        sec_spin = ttk.Spinbox(parent, from_=0, to=5, textvariable=self._sec_var, width=5,
                                command=self._on_prop_security)
        sec_spin.pack(anchor=tk.W, **pad)
        sec_spin.bind("<Return>", lambda e: self._on_prop_security())
        self._prop_widgets["security"] = sec_spin

        # Spawn toggle
        self._spawn_var = tk.BooleanVar()
        spawn_cb = ttk.Checkbutton(parent, text="Spawn point", variable=self._spawn_var,
                                    command=self._on_prop_spawn)
        spawn_cb.pack(anchor=tk.W, **pad)
        self._prop_widgets["spawn"] = spawn_cb

        # Events
        ttk.Label(parent, text="Events:").pack(anchor=tk.W, **pad)
        self._events_var = tk.StringVar()
        ev_entry = ttk.Entry(parent, textvariable=self._events_var, width=22)
        ev_entry.pack(**pad)
        ev_entry.bind("<Return>", self._on_prop_events)
        ev_entry.bind("<FocusOut>", self._on_prop_events)
        self._prop_widgets["events"] = ev_entry
        ttk.Label(parent, text="(comma-separated)", font=("", 8)).pack(anchor=tk.W, padx=6)

        # Coordinate display (read-only)
        ttk.Separator(parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)
        self._coord_var = tk.StringVar(value="")
        ttk.Label(parent, textvariable=self._coord_var, font=("", 8)).pack(anchor=tk.W, **pad)

    # =================================================================
    # Tool selection
    # =================================================================

    def _select_tool(self, name):
        self.selected_tool = name
        self.paint_value = None
        self.status.config(text=f"Tool: {name}")

    def _select_value_tool(self, prop, value):
        """Activate a value paint brush (security, size, or blocked)."""
        self.selected_tool = "ValuePaint"
        self.paint_value = (prop, value)
        display = {"security": "Security", "size": "Size", "blocked": "Traversal"}
        if prop == "blocked":
            label = "Block" if value else "Loc"
        else:
            label = str(value)
        self.status.config(text=f"Paint {display.get(prop, prop)}: {label}")

    def _set_tile_size(self, name):
        """Switch between Small / Medium / Large tile display sizes."""
        if name == self.tile_size_name:
            return
        self.tile_size_name = name
        self.cell_w, self.cell_h = TILE_SIZES[name]
        self.width = self.cols * self.cell_w
        self.height = self.rows * self.cell_h
        self.canvas.config(width=self.width, height=self.height)
        self._draw()

    def _resize_grid(self):
        """Prompt for new row/col counts and resize the grid, preserving existing tiles."""
        new_cols = simpledialog.askinteger("Resize", "Columns:", initialvalue=self.cols, minvalue=1, maxvalue=100)
        if new_cols is None:
            return
        new_rows = simpledialog.askinteger("Resize", "Rows:", initialvalue=self.rows, minvalue=1, maxvalue=100)
        if new_rows is None:
            return
        if new_cols == self.cols and new_rows == self.rows:
            return

        new_grid = [[default_tile() for _ in range(new_cols)] for _ in range(new_rows)]
        for r in range(min(self.rows, new_rows)):
            for c in range(min(self.cols, new_cols)):
                new_grid[r][c] = self.grid[r][c]

        self.grid = new_grid
        self.cols = new_cols
        self.rows = new_rows
        self.width = new_cols * self.cell_w
        self.height = new_rows * self.cell_h
        self.canvas.config(width=self.width, height=self.height)
        self.selected_cell = None
        self._draw()
        self._refresh_poi_list()

    # =================================================================
    # Canvas events
    # =================================================================

    def _on_click(self, event):
        col = int(event.x / self.cell_w)
        row = int(event.y / self.cell_h)
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            return
        if self.selected_tool == "Select":
            self._select_cell(row, col)
        elif self.selected_tool == "ValuePaint":
            self._paint_value(row, col)
        else:
            self._paint(row, col)

    def _on_drag(self, event):
        col = int(event.x / self.cell_w)
        row = int(event.y / self.cell_h)
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            return
        if self.selected_tool == "ValuePaint":
            self._paint_value(row, col)
        elif self.selected_tool != "Select":
            self._paint(row, col)

    def _on_motion(self, event):
        col = int(event.x / self.cell_w)
        row = int(event.y / self.cell_h)
        if 0 <= col < self.cols and 0 <= row < self.rows:
            tile = self.grid[row][col]
            bl = "block" if tile.get("blocked") else "loc"
            txt = f"{row},{col} terrain={tile['terrain']} size={tile.get('size', 0)} {bl} sec={tile['security']}"
            if self.last_selected:
                r, c = self.last_selected
                other = self.grid[r][c]
                ec = edge_cost(tile, other)
                txt += f" | edge_cost to last_selected={ec}"
            self.status.config(text=txt)

    def _on_right_click(self, event):
        col = int(event.x / self.cell_w)
        row = int(event.y / self.cell_h)
        if not (0 <= col < self.cols and 0 <= row < self.rows):
            return
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Select this tile", command=lambda: self._select_cell(row, col))
        menu.add_command(label="Mark as reference", command=lambda: self._select_last(row, col))
        menu.add_separator()
        menu.add_command(label="Edit raw JSON", command=lambda: self._edit_tile_json(row, col))
        menu.post(event.x_root, event.y_root)

    # =================================================================
    # Selection and property panel
    # =================================================================

    def _select_cell(self, row, col):
        """Select a tile and populate the right property panel."""
        self.selected_cell = (row, col)
        tile = self.grid[row][col]

        self._name_var.set(tile.get("name", ""))

        # Action types checkboxes
        active_actions = tile.get("action_types", [])
        for act, var in self._action_vars.items():
            var.set(act in active_actions)

        # Quest types
        quest = tile.get("quest_types", [])
        self._quest_var.set(", ".join(quest) if quest else "")

        self._terrain_var.set(tile.get("terrain", "path"))
        self._blocked_var.set(tile.get("blocked", False))
        self._cost_var.set(str(tile.get("enter_cost", 1)))
        self._size_var.set(tile.get("size", 0))
        self._sec_var.set(tile.get("security", 0))
        self._spawn_var.set(tile.get("spawn", False))
        events = tile.get("events", [])
        self._events_var.set(", ".join(events) if events else "")
        self._coord_var.set(f"Row: {row}  Col: {col}")

        self._draw()

    def _on_prop_name(self, event=None):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        self.grid[r][c]["name"] = self._name_var.get().strip()
        self._draw()
        self._refresh_poi_list()

    def _on_prop_action_types(self):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        active = [act for act, var in self._action_vars.items() if var.get()]
        self.grid[r][c]["action_types"] = active
        self._refresh_poi_list()

    def _on_prop_quest_types(self, event=None):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        raw = self._quest_var.get().strip()
        tags = [t.strip() for t in raw.split(",") if t.strip()] if raw else []
        self.grid[r][c]["quest_types"] = tags
        self._refresh_poi_list()

    def _on_prop_blocked(self):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        self.grid[r][c]["blocked"] = self._blocked_var.get()
        self._draw()
        self._refresh_poi_list()

    def _on_prop_cost(self, event=None):
        if not self.selected_cell:
            return
        try:
            val = float(self._cost_var.get())
        except ValueError:
            return
        r, c = self.selected_cell
        self.grid[r][c]["enter_cost"] = val
        self._draw()
        self._refresh_poi_list()

    def _on_prop_size(self):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        self.grid[r][c]["size"] = self._size_var.get()
        self._draw()
        self._refresh_poi_list()

    def _on_prop_security(self):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        self.grid[r][c]["security"] = self._sec_var.get()
        self._draw()
        self._refresh_poi_list()

    def _on_prop_spawn(self):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        val = self._spawn_var.get()
        if val:
            # Clear other spawns
            for rr in range(self.rows):
                for cc in range(self.cols):
                    if (rr, cc) != (r, c):
                        self.grid[rr][cc]["spawn"] = False
            self.grid[r][c]["spawn"] = True
            self.grid[r][c]["terrain"] = "spawn"
            self.grid[r][c]["visual"] = PRESETS["Spawn"]["visual"]
        else:
            self.grid[r][c]["spawn"] = False
        self._terrain_var.set(self.grid[r][c]["terrain"])
        self._draw()
        self._refresh_poi_list()

    def _on_prop_events(self, event=None):
        if not self.selected_cell:
            return
        r, c = self.selected_cell
        raw = self._events_var.get().strip()
        if raw:
            tags = [t.strip() for t in raw.split(",") if t.strip()]
        else:
            tags = []
        self.grid[r][c]["events"] = tags
        self._refresh_poi_list()

    # =================================================================
    # POI list (left panel)
    # =================================================================

    def _refresh_poi_list(self):
        """Rebuild the points-of-interest listbox from the grid."""
        self.poi_listbox.delete(0, tk.END)
        self._poi_coords = []

        for r in range(self.rows):
            for c in range(self.cols):
                tile = self.grid[r][c]
                # A tile is a POI if it has a name, special terrain, events, spawn, actions, or quests
                is_poi = (
                    tile.get("name")
                    or tile.get("terrain") in POI_TERRAINS
                    or tile.get("events")
                    or tile.get("spawn")
                    or tile.get("action_types")
                    or tile.get("quest_types")
                )
                if not is_poi:
                    continue

                name = tile.get("name") or tile.get("terrain", "?")
                terrain = tile.get("terrain", "?")
                bl = "block" if tile.get("blocked") else "loc"
                size = tile.get("size", 0)
                sec = tile.get("security", 0)
                label = f"({r},{c}) {name}  t={terrain} sz={size} {bl} s={sec}"
                if tile.get("spawn"):
                    label += " [SPAWN]"
                if tile.get("action_types"):
                    label += f" act={','.join(tile['action_types'])}"
                if tile.get("quest_types"):
                    label += f" qst={','.join(tile['quest_types'])}"
                if tile.get("events"):
                    label += f" ev={','.join(tile['events'])}"
                self.poi_listbox.insert(tk.END, label)
                self._poi_coords.append((r, c))

    def _on_poi_select(self, event):
        """When user clicks a POI in the list, select that cell."""
        sel = self.poi_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx < len(self._poi_coords):
            r, c = self._poi_coords[idx]
            self._select_cell(r, c)

    # =================================================================
    # Painting
    # =================================================================

    def _paint(self, row, col):
        preset = PRESETS.get(self.selected_tool, PRESETS["Path"])
        t = self.grid[row][col]
        t["terrain"] = preset["terrain"]
        t["enter_cost"] = preset["enter_cost"]
        t["security"] = preset["security"]
        t["blocked"] = preset["blocked"]
        t["visual"] = preset["visual"]
        if self.selected_tool == "Spawn":
            for r in range(self.rows):
                for c in range(self.cols):
                    if (r, c) != (row, col):
                        self.grid[r][c]["spawn"] = False
            t["spawn"] = True
        elif self.selected_tool == "Eraser":
            name = t.get("name", "")
            t.update(default_tile())
            t["name"] = name  # preserve name on erase
        self._draw()
        self._refresh_poi_list()

        # If this cell is currently selected, refresh the property panel too
        if self.selected_cell == (row, col):
            self._select_cell(row, col)

    def _paint_value(self, row, col):
        """Paint a single property value onto a tile without changing terrain."""
        if not self.paint_value:
            return
        prop, value = self.paint_value
        self.grid[row][col][prop] = value
        self._draw()
        self._refresh_poi_list()
        if self.selected_cell == (row, col):
            self._select_cell(row, col)

    # =================================================================
    # Drawing
    # =================================================================

    def _wrap_text(self, text, max_width, font):
        """Break text into lines that fit within max_width pixels."""
        # Rough estimate: measure via a scratch canvas item
        tid = self.canvas.create_text(0, 0, text="", font=font, anchor="nw")
        words = text.replace("_", " ").split()
        lines = []
        current = ""
        for word in words:
            test = f"{current} {word}".strip()
            self.canvas.itemconfig(tid, text=test)
            bbox = self.canvas.bbox(tid)
            w = bbox[2] - bbox[0] if bbox else 0
            if w > max_width and current:
                lines.append(current)
                current = word
            else:
                current = test
        if current:
            lines.append(current)
        self.canvas.delete(tid)
        return "\n".join(lines)

    def _draw(self):
        self.canvas.delete("all")
        cw, ch = self.cell_w, self.cell_h
        is_small = self.tile_size_name == "Small"
        name_font_size = 7 if is_small else 8
        stat_font_size = 7 if is_small else 8

        for r in range(self.rows):
            for c in range(self.cols):
                t = self.grid[r][c]
                x0 = c * cw
                y0 = r * ch
                x1 = x0 + cw
                y1 = y0 + ch
                color = t.get("visual", "#ffffff")

                # Highlight selected cell
                outline = "#333333"
                width = 1
                if self.selected_cell == (r, c):
                    outline = "#00ff00"
                    width = 2

                self.canvas.create_rectangle(x0, y0, x1, y1, fill=color,
                                             outline=outline, width=width)

                # Overlay indicators
                if t.get("spawn"):
                    self.canvas.create_text(x0 + cw / 2, y0 + ch / 2,
                                            text="S", font=("", 10, "bold"))

                # Name — wraps on medium/large, truncated on small
                if t.get("name"):
                    name_font = ("", name_font_size)
                    if is_small:
                        self.canvas.create_text(x0 + cw / 2, y0 + ch - 2,
                                                text=t["name"][:4], font=name_font,
                                                fill="#000000", anchor=tk.S)
                    else:
                        wrapped = self._wrap_text(t["name"], cw - 6, name_font)
                        self.canvas.create_text(x0 + cw / 2, y0 + ch - 4,
                                                text=wrapped, font=name_font,
                                                fill="#000000", anchor=tk.S,
                                                justify=tk.CENTER, width=cw - 6)

                # Show size / security / block|loc in top-left corner
                sz = t.get("size", 0)
                sec = t.get("security", 0)
                bl = "B" if t.get("blocked") else "L"
                overlay = f"{sz}/{sec}/{bl}"
                self.canvas.create_text(x0 + 2, y0 + 2,
                                        text=overlay, anchor="nw",
                                        fill="#000000", font=("", stat_font_size))

    # =================================================================
    # Right-click helpers
    # =================================================================

    def _select_last(self, row, col):
        self.last_selected = (row, col)
        self.status.config(text=f"Reference tile: {row},{col}")

    def _edit_tile_json(self, row, col):
        t = self.grid[row][col]
        s = json.dumps(t, indent=2)
        res = simpledialog.askstring("Edit JSON", "Edit tile JSON:", initialvalue=s)
        if res:
            try:
                obj = json.loads(res)
                self.grid[row][col] = obj
                self._draw()
                self._refresh_poi_list()
                if self.selected_cell == (row, col):
                    self._select_cell(row, col)
            except Exception as e:
                messagebox.showerror("Error", f"Invalid JSON: {e}")

    # =================================================================
    # Save / Load
    # =================================================================

    def _has_traversable_neighbor(self, row: int, col: int) -> bool:
        """Check if this tile has an adjacent non-blocked neighbor."""
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                neighbor = self.grid[nr][nc]
                if not neighbor.get("blocked", False):
                    return True
        return False

    def _should_include_tile(self, tile: dict, row: int, col: int) -> bool:
        """Determine if a tile should be included in compact output."""
        # Always include tiles with interesting data
        if tile_is_interesting(tile):
            return True
        # Include traversable (non-blocked) tiles
        if not tile.get("blocked", False):
            return True
        # Include blocked tiles that have a traversable neighbor
        if self._has_traversable_neighbor(row, col):
            return True
        return False

    def _compact_tile(self, tile: dict, x: int, y: int) -> dict:
        """Create a compact tile dict, omitting defaults and visual."""
        out = {"x": x, "y": y}

        # Always include terrain (not in COMPACT_DEFAULTS since we need it to derive visual)
        if tile.get("terrain", "path") != "path":
            out["terrain"] = tile["terrain"]

        # Only include fields that differ from defaults
        for key, default_val in COMPACT_DEFAULTS.items():
            val = tile.get(key, default_val)
            # Handle list comparison
            if isinstance(default_val, list):
                if val and val != default_val:
                    out[key] = val
            elif val != default_val:
                out[key] = val

        return out

    def save(self):
        data = {
            "metadata": {"width": self.cols, "height": self.rows},
            "tiles": [],
        }
        for r in range(self.rows):
            for c in range(self.cols):
                tile = self.grid[r][c]
                if self._should_include_tile(tile, r, c):
                    compact = self._compact_tile(tile, c, r)
                    data["tiles"].append(compact)

        f = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not f:
            return
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        messagebox.showinfo("Saved", f"Saved to {f} ({len(data['tiles'])} tiles)")

    def _expand_tile(self, tile_data: dict) -> dict:
        """Expand a compact tile dict by applying defaults and deriving visual."""
        tile = default_tile()

        # Copy all provided fields
        for key in ["terrain", "enter_cost", "size", "security", "blocked",
                    "spawn", "name", "events", "action_types", "quest_types"]:
            if key in tile_data:
                tile[key] = tile_data[key]

        # Derive visual from terrain
        tile["visual"] = terrain_to_visual(tile["terrain"])

        return tile

    def load(self):
        f = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not f:
            return
        with open(f, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        if data.get("metadata"):
            meta = data["metadata"]
            w = meta.get("width", self.cols)
            h = meta.get("height", self.rows)
            if w != self.cols or h != self.rows:
                if not messagebox.askyesno("Resize grid",
                        f"File grid {w}x{h} differs from current {self.cols}x{self.rows}. Resize?"):
                    return
                self.cols, self.rows = w, h
                self.width = self.cols * self.cell_w
                self.height = self.rows * self.cell_h
                self.canvas.config(width=self.width, height=self.height)

        # Start with a grid of default blocked filler tiles (mountain)
        filler = PRESETS.get("Mountain", PRESETS["Wall"])
        self.grid = []
        for r in range(self.rows):
            row = []
            for c in range(self.cols):
                tile = default_tile()
                tile["terrain"] = filler["terrain"]
                tile["blocked"] = True
                tile["enter_cost"] = filler["enter_cost"]
                tile["security"] = filler.get("security", 0)
                tile["visual"] = filler["visual"]
                row.append(tile)
            self.grid.append(row)

        # Load tiles from file, expanding compact format
        for t in data.get("tiles", []):
            x = t.get("x")
            y = t.get("y")
            if x is None or y is None:
                continue
            if 0 <= x < self.cols and 0 <= y < self.rows:
                self.grid[y][x] = self._expand_tile(t)

        self.selected_cell = None
        self._draw()
        self._refresh_poi_list()


def main():
    root = tk.Tk()
    root.title("Map Creator")
    root.geometry("1800x900")
    app = MapCreator(root)
    root.mainloop()


if __name__ == "__main__":
    main()
