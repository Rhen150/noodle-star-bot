"""
CSV-to-JSON converter for the Noodletopia world map.

Reads a grid-based CSV where each cell is "Name,size,loc|block" and
produces a locations.json with nodes and directed edges.

Usage:
    python locations/csv_to_json.py                          # defaults
    python locations/csv_to_json.py input.csv output.json    # custom paths

Defaults:
    input:  locations/Noodletopia - Sheet1.csv
    output: locations/locations.json
"""

import csv
import json
import sys
from pathlib import Path
from typing import Optional

from models import Edge, Location, LocationGraph


# =============================================================================
# Configuration
# =============================================================================

# Base time added to every step (minutes)
BASE_STEP_TIME = 0.5

# Extra time to enter a location based on its size (minutes)
ENTER_COST = {
    0: 0,
    1: 1,
    2: 2,
    3: 4,
    4: 7,
}

# 4-directional movement
DIRECTIONS = [
    (-1, 0),  # up
    (1, 0),   # down
    (0, -1),  # left
    (0, 1),   # right
]


# =============================================================================
# Parsing
# =============================================================================


def _parse_cell(cell: str) -> Optional[tuple]:
    """
    Parse a single CSV cell into (name, size, cell_type).

    Expected format: "LocationName,size,loc|block"
    Returns None for empty or invalid cells.
    """
    cell = cell.strip()
    if not cell:
        return None

    parts = cell.split(",")
    if len(parts) != 3:
        print(f"  Warning: skipping malformed cell: '{cell}'")
        return None

    name = parts[0].strip()

    try:
        size = int(parts[1].strip())
    except ValueError:
        print(f"  Warning: invalid size in cell: '{cell}'")
        return None

    cell_type = parts[2].strip().lower()
    if cell_type not in ("loc", "block"):
        print(f"  Warning: invalid type in cell: '{cell}'")
        return None

    return (name, size, cell_type)


def _calculate_travel_time(destination_size: int) -> float:
    """Travel time = base step + enter cost of destination."""
    return BASE_STEP_TIME + ENTER_COST.get(destination_size, 0)


def parse_csv(filepath: Path) -> LocationGraph:
    """
    Parse a grid CSV into a LocationGraph.

    First pass: create Location nodes from 'loc' cells.
    Second pass: create directed Edges between adjacent 'loc' cells.
    """
    graph = LocationGraph()
    graph.metadata = {
        "source_file": filepath.name,
        "base_step_time": BASE_STEP_TIME,
        "enter_costs": ENTER_COST,
    }

    # --- First pass: read grid, create nodes ---
    grid: list[list[Optional[tuple]]] = []

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row_idx, row in enumerate(reader):
            grid_row = []
            for col_idx, cell in enumerate(row):
                parsed = _parse_cell(cell)
                grid_row.append(parsed)

                if parsed and parsed[2] == "loc":
                    name, size, _ = parsed
                    loc_id = name.lower()

                    if loc_id in graph.locations:
                        print(f"  Warning: duplicate ID '{loc_id}' at ({row_idx},{col_idx})")
                        loc_id = f"{loc_id}_{row_idx}_{col_idx}"

                    graph.locations[loc_id] = Location(
                        id=loc_id,
                        name=name,
                        display_name=name.replace("_", " "),
                        size=size,
                        row=row_idx,
                        col=col_idx,
                    )
            grid.append(grid_row)

    # --- Second pass: create edges ---
    for row_idx, grid_row in enumerate(grid):
        for col_idx, cell in enumerate(grid_row):
            if not cell or cell[2] != "loc":
                continue

            from_id = cell[0].lower()
            if from_id not in graph.locations:
                from_id = f"{from_id}_{row_idx}_{col_idx}"

            for d_row, d_col in DIRECTIONS:
                nr, nc = row_idx + d_row, col_idx + d_col
                if nr < 0 or nr >= len(grid):
                    continue
                if nc < 0 or nc >= len(grid[nr]):
                    continue

                neighbor = grid[nr][nc]
                if not neighbor or neighbor[2] != "loc":
                    continue

                to_id = neighbor[0].lower()
                if to_id not in graph.locations:
                    to_id = f"{to_id}_{nr}_{nc}"

                graph.edges.append(Edge(
                    from_id=from_id,
                    to_id=to_id,
                    travel_time=_calculate_travel_time(neighbor[1]),
                ))

    return graph


# =============================================================================
# Validation
# =============================================================================


def validate_graph(graph: LocationGraph) -> list[str]:
    """Return a list of warning strings for common graph issues."""
    warnings = []

    connected = set()
    for edge in graph.edges:
        connected.add(edge.from_id)
        connected.add(edge.to_id)

    for loc_id in graph.locations:
        if loc_id not in connected:
            warnings.append(f"Isolated location: '{loc_id}'")

    edge_set = {(e.from_id, e.to_id) for e in graph.edges}
    for edge in graph.edges:
        if (edge.to_id, edge.from_id) not in edge_set:
            warnings.append(f"One-way edge: {edge.from_id} -> {edge.to_id}")

    return warnings


# =============================================================================
# JSON output
# =============================================================================


def graph_to_dict(graph: LocationGraph) -> dict:
    """Serialize a LocationGraph to a JSON-compatible dict."""
    return {
        "metadata": graph.metadata,
        "locations": {
            loc_id: {
                "id": loc.id,
                "name": loc.name,
                "display_name": loc.display_name,
                "size": loc.size,
                "row": loc.row,
                "col": loc.col,
            }
            for loc_id, loc in graph.locations.items()
        },
        "edges": [
            {
                "from": edge.from_id,
                "to": edge.to_id,
                "travel_time": edge.travel_time,
            }
            for edge in graph.edges
        ],
    }


# =============================================================================
# CLI
# =============================================================================


def main() -> int:
    script_dir = Path(__file__).parent

    input_path = Path(sys.argv[1]) if len(sys.argv) >= 2 else script_dir / "Noodletopia - Sheet1.csv"
    output_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else script_dir / "locations.json"

    if not input_path.exists():
        print(f"Error: input not found: {input_path}")
        return 1

    print(f"Reading: {input_path}")
    graph = parse_csv(input_path)
    print(f"  {len(graph.locations)} locations, {len(graph.edges)} edges")

    warnings = validate_graph(graph)
    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  - {w}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(graph_to_dict(graph), f, indent=2)
    print(f"Written: {output_path}")

    print("\nLocations:")
    for loc in sorted(graph.locations.values(), key=lambda l: (l.row, l.col)):
        print(f"  {loc.display_name} (size {loc.size}) @ row {loc.row}, col {loc.col}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
