"""Place lookup tables for the location hierarchy.

area -> city -> county -> region -> state

Each table maps a place to the place one level up. A location tag or a
student's location must use a name listed here, so a typo fails validation
instead of silently never matching.

Current scope: Palm Beach County only, in the South region.
"""

from __future__ import annotations

# Sections within a city -> city. None defined yet.
AREA_TO_CITY: dict[str, str] = {}

# Incorporated municipalities of Palm Beach County.
CITY_TO_COUNTY: dict[str, str] = {
    city: "Palm Beach County"
    for city in [
        "Atlantis", "Belle Glade", "Boca Raton", "Boynton Beach",
        "Briny Breezes", "Cloud Lake", "Delray Beach", "Glen Ridge", "Golf",
        "Greenacres", "Gulf Stream", "Haverhill", "Highland Beach",
        "Hypoluxo", "Juno Beach", "Jupiter", "Jupiter Inlet Colony",
        "Lake Clarke Shores", "Lake Park", "Lake Worth Beach", "Lantana",
        "Loxahatchee Groves", "Manalapan", "Mangonia Park",
        "North Palm Beach", "Ocean Ridge", "Pahokee", "Palm Beach",
        "Palm Beach Gardens", "Palm Beach Shores", "Palm Springs",
        "Riviera Beach", "Royal Palm Beach", "South Bay",
        "South Palm Beach", "Tequesta", "Wellington", "Westlake",
        "West Palm Beach",
    ]
}

COUNTY_TO_REGION: dict[str, str] = {
    "Palm Beach County": "South",
}

REGION_TO_STATE: dict[str, str] = {
    "North": "FL",
    "Central": "FL",
    "South": "FL",
}

STATES: set[str] = {"FL"}
