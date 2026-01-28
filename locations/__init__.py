"""Locations package for the Noodletopia world map."""

from .models import Edge, Location, LocationGraph
from .loader import load_location_graph

__all__ = [
    "Edge",
    "Location",
    "LocationGraph",
    "load_location_graph",
]
