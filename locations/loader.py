"""Load the location graph from locations.json."""

import json
from pathlib import Path
from typing import Optional

from .models import Edge, Location, LocationGraph


_LOCATIONS_DIR = Path(__file__).parent
_DEFAULT_JSON = _LOCATIONS_DIR / "locations.json"


def load_location_graph(json_path: Optional[Path] = None) -> LocationGraph:
    """
    Load and return a LocationGraph from a JSON file.

    Args:
        json_path: Path to the JSON file. Defaults to locations/locations.json.

    Returns:
        A fully-populated LocationGraph with indexes ready to query.
    """
    path = json_path or _DEFAULT_JSON

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    graph = LocationGraph()
    graph.metadata = data.get("metadata", {})

    for loc_id, loc_data in data.get("locations", {}).items():
        graph.locations[loc_id] = Location(
            id=loc_data["id"],
            name=loc_data["name"],
            display_name=loc_data["display_name"],
            size=loc_data["size"],
            row=loc_data["row"],
            col=loc_data["col"],
        )

    for edge_data in data.get("edges", []):
        graph.edges.append(Edge(
            from_id=edge_data["from"],
            to_id=edge_data["to"],
            travel_time=edge_data["travel_time"],
        ))

    return graph
