"""Load the tile map from compact tile-grid JSON."""

import json
from pathlib import Path
from typing import Optional

from .models import Tile, TileMap, TILE_DEFAULTS


_LOCATIONS_DIR = Path(__file__).parent
_DEFAULT_JSON = _LOCATIONS_DIR / "NoodleScape_001.json"


def load_tile_map(json_path: Optional[Path] = None) -> TileMap:
    """
    Load and return a TileMap from a compact tile-grid JSON file.

    Args:
        json_path: Path to the JSON file. Defaults to locations/NoodleScape_001.json.

    Returns:
        A fully-populated TileMap ready to query.
    """
    path = json_path or _DEFAULT_JSON

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    metadata = data.get("metadata", {})
    width = metadata.get("width", 20)
    height = metadata.get("height", 15)

    tiles: dict[tuple[int, int], Tile] = {}

    for tile_data in data.get("tiles", []):
        x = tile_data.get("x")
        y = tile_data.get("y")
        if x is None or y is None:
            continue

        # Apply defaults for missing fields
        tile = Tile(
            x=x,
            y=y,
            terrain=tile_data.get("terrain", TILE_DEFAULTS["terrain"]),
            enter_cost=tile_data.get("enter_cost", TILE_DEFAULTS["enter_cost"]),
            size=tile_data.get("size", TILE_DEFAULTS["size"]),
            security=tile_data.get("security", TILE_DEFAULTS["security"]),
            blocked=tile_data.get("blocked", TILE_DEFAULTS["blocked"]),
            spawn=tile_data.get("spawn", TILE_DEFAULTS["spawn"]),
            name=tile_data.get("name", TILE_DEFAULTS["name"]),
            events=tile_data.get("events", TILE_DEFAULTS["events"].copy()),
            action_types=tile_data.get("action_types", TILE_DEFAULTS["action_types"].copy()),
            quest_types=tile_data.get("quest_types", TILE_DEFAULTS["quest_types"].copy()),
        )

        tiles[(x, y)] = tile

    return TileMap(
        width=width,
        height=height,
        tiles=tiles,
        metadata=metadata,
    )
