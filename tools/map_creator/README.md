# Map Creator

Simple Tkinter-based map editor for the noodle-star-bot project.

Features:
- Grid editor with presets: Path, Wall, Gate, Water, Mountain, Spawn, Eraser
- Left-click to paint, drag to paint multiple cells
- Right-click context menu to set security (0-5), enter_cost, add event tags, toggle spawn, or edit tile JSON
- Edge walk-cost calculation: ceil(average of enter_costs of the two tiles)
- Save and load JSON (tiles list + metadata)

Usage:
Run the editor locally with:

```powershell
python tools\map_creator\map_creator.py
```

Notes:
- This is a lightweight prototype intended to export grid maps into JSON. You can adapt the exported format to match your project's `locations/` schema or write a small converter.
- Gates/walls/mountains are visual presets; gate behavior is represented by its tile properties and enter_cost. Security is a numeric 0-5 value that affects dueling odds externally.
