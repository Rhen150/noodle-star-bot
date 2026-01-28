"""Data models for the tile-grid map."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Tile:
    """A single tile on the world grid."""
    x: int
    y: int
    terrain: str = "path"
    enter_cost: float = 1
    size: int = 0
    security: int = 0
    blocked: bool = False
    spawn: bool = False
    name: str = ""
    events: list[str] = field(default_factory=list)
    action_types: list[str] = field(default_factory=list)
    quest_types: list[str] = field(default_factory=list)


# Default values for Tile fields (used for compact serialization)
TILE_DEFAULTS = {
    "terrain": "path",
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


@dataclass
class TileMap:
    """
    The complete tile-grid map: width, height, and a dict of tiles.

    Provides lookup helpers for adjacency, neighbors, named tiles,
    and travel time calculations.
    """
    width: int
    height: int
    tiles: dict[tuple[int, int], Tile] = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)

    # Default terrain for missing/filler tiles
    _filler_terrain: str = field(default="mountain", init=False, repr=False)

    def __post_init__(self):
        # Allow metadata to override filler terrain
        if "filler_terrain" in self.metadata:
            self._filler_terrain = self.metadata["filler_terrain"]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_tile(self, x: int, y: int) -> Tile:
        """
        Get the tile at (x, y).

        Returns a blocked filler tile for missing coordinates within bounds,
        or raises IndexError for out-of-bounds access.
        """
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError(f"Coordinates ({x}, {y}) out of bounds for {self.width}x{self.height} grid")

        if (x, y) in self.tiles:
            return self.tiles[(x, y)]

        # Return a filler blocked tile for missing positions
        return Tile(
            x=x,
            y=y,
            terrain=self._filler_terrain,
            blocked=True,
            enter_cost=9999,
        )

    def get_neighbors(self, x: int, y: int) -> list[Tile]:
        """
        Return adjacent non-blocked tiles (4-directional: up, down, left, right).
        """
        neighbors = []
        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height:
                tile = self.get_tile(nx, ny)
                if not tile.blocked:
                    neighbors.append(tile)
        return neighbors

    def get_named_tile(self, name: str) -> Optional[Tile]:
        """
        Find a tile by name (case-insensitive).

        Returns None if no tile has that name.
        """
        name_lower = name.lower().strip()
        for tile in self.tiles.values():
            if tile.name.lower() == name_lower:
                return tile
        return None

    def get_tiles_by_action(self, action: str) -> list[Tile]:
        """
        Return all tiles that have the given action_type.
        """
        action_lower = action.lower().strip()
        return [
            tile for tile in self.tiles.values()
            if any(a.lower() == action_lower for a in tile.action_types)
        ]

    def get_spawn(self) -> Optional[Tile]:
        """
        Return the spawn tile, or None if no spawn is set.
        """
        for tile in self.tiles.values():
            if tile.spawn:
                return tile
        return None

    def are_adjacent(self, x1: int, y1: int, x2: int, y2: int) -> bool:
        """
        Check whether two coordinates are orthogonally adjacent.
        """
        return abs(x1 - x2) + abs(y1 - y2) == 1

    def travel_time(self, x1: int, y1: int, x2: int, y2: int) -> Optional[float]:
        """
        Calculate travel time between two adjacent non-blocked tiles.

        Returns base_step_time + destination.enter_cost, or None if:
        - Tiles are not adjacent
        - Either tile is blocked
        - Either tile is out of bounds
        """
        if not self.are_adjacent(x1, y1, x2, y2):
            return None

        try:
            src = self.get_tile(x1, y1)
            dst = self.get_tile(x2, y2)
        except IndexError:
            return None

        if src.blocked or dst.blocked:
            return None

        base_step_time = self.metadata.get("base_step_time", 0.5)
        return base_step_time + dst.enter_cost
