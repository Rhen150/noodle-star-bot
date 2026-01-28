"""Data models for the location graph."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Location:
    """A walkable location node on the world map."""
    id: str
    name: str
    display_name: str
    size: int
    row: int
    col: int


@dataclass
class Edge:
    """A directed connection between two locations."""
    from_id: str
    to_id: str
    travel_time: float  # minutes


@dataclass
class LocationGraph:
    """
    The complete world graph: locations + directed edges.

    Provides lookup helpers for adjacency, neighbor lists, and
    location resolution by id or display name.
    """
    locations: Dict[str, Location] = field(default_factory=dict)
    edges: List[Edge] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    # Built on first access via _build_indexes()
    _adjacency: Optional[Dict[str, List[Edge]]] = field(
        default=None, init=False, repr=False
    )
    _alias_map: Optional[Dict[str, str]] = field(
        default=None, init=False, repr=False
    )

    # ------------------------------------------------------------------
    # Index building
    # ------------------------------------------------------------------

    def _build_indexes(self) -> None:
        """Build adjacency list and alias lookup from raw data."""
        # Adjacency: location_id -> list of outgoing edges
        adj: Dict[str, List[Edge]] = {loc_id: [] for loc_id in self.locations}
        for edge in self.edges:
            if edge.from_id in adj:
                adj[edge.from_id].append(edge)
        self._adjacency = adj

        # Alias map: lowered display_name / id / raw name -> location id
        aliases: Dict[str, str] = {}
        for loc in self.locations.values():
            aliases[loc.id] = loc.id
            aliases[loc.display_name.lower()] = loc.id
            aliases[loc.name.lower()] = loc.id
        self._alias_map = aliases

    def _ensure_indexes(self) -> None:
        if self._adjacency is None:
            self._build_indexes()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_neighbors(self, location_id: str) -> List[Edge]:
        """Return outgoing edges from a location."""
        self._ensure_indexes()
        return self._adjacency.get(location_id, [])

    def get_location(self, location_id: str) -> Optional[Location]:
        """Look up a location by exact id."""
        return self.locations.get(location_id)

    def resolve_location(self, name: str) -> Optional[Location]:
        """
        Resolve a location by id, display name, or raw name (case-insensitive).

        Returns None if no match.
        """
        self._ensure_indexes()
        loc_id = self._alias_map.get(name.lower().strip())
        if loc_id is None:
            return None
        return self.locations.get(loc_id)

    def are_adjacent(self, from_id: str, to_id: str) -> bool:
        """Check whether a direct edge exists from from_id to to_id."""
        self._ensure_indexes()
        return any(e.to_id == to_id for e in self._adjacency.get(from_id, []))

    def travel_time(self, from_id: str, to_id: str) -> Optional[float]:
        """Return the travel time for a direct edge, or None if not adjacent."""
        self._ensure_indexes()
        for edge in self._adjacency.get(from_id, []):
            if edge.to_id == to_id:
                return edge.travel_time
        return None
