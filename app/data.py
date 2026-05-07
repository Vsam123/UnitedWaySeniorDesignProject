import numpy as np
import pandas as pd

COUNTIES = [
    "Fulton County",
    "Gwinnett County",
    "Cobb County",
    "DeKalb County",
    "Henry County",
    "Clayton County",
    "Douglas County",
    "Cherokee County",
    "Rockdale County",
    "Coweta County",
    "Fayette County",
    "Paulding County",
    "Butts County"
]

STATE_CODES = ["GA"] * len(COUNTIES)

FIPS_CODES = [
    "13121",  # Fulton
    "13135",  # Gwinnett
    "13067",  # Cobb
    "13089",  # DeKalb
    "13151",  # Henry
    "13063",  # Clayton
    "13097",  # Douglas
    "13057",  # Cherokee
    "13247",  # Rockdale
    "13077",  # Coweta
    "13113",  # Fayette
    "13223",  # Paulding
    "13035"   # Butts
]


def get_county_df() -> pd.DataFrame:
    return pd.DataFrame({
        "county": COUNTIES,
        "state": STATE_CODES,
        "fips": FIPS_CODES
    })


def get_adjacency_matrix() -> np.ndarray:
    n = len(COUNTIES)
    adjacency = np.zeros((n, n), dtype=int)

    for i in range(n):
        adjacency[i, i] = 1

    neighbors = {
        "Fulton County": ["Cobb County", "DeKalb County", "Clayton County", "Douglas County", "Cherokee County", "Coweta County", "Fayette County"],
        "Gwinnett County": ["DeKalb County", "Rockdale County", "Henry County", "Cherokee County"],
        "Cobb County": ["Fulton County", "Paulding County", "Cherokee County", "Douglas County"],
        "DeKalb County": ["Fulton County", "Gwinnett County", "Rockdale County", "Henry County", "Clayton County"],
        "Henry County": ["Clayton County", "DeKalb County", "Rockdale County", "Butts County", "Fayette County", "Gwinnett County"],
        "Clayton County": ["Fulton County", "DeKalb County", "Henry County", "Fayette County", "Coweta County"],
        "Douglas County": ["Fulton County", "Cobb County", "Paulding County", "Coweta County"],
        "Cherokee County": ["Fulton County", "Cobb County", "Gwinnett County", "Paulding County"],
        "Rockdale County": ["DeKalb County", "Gwinnett County", "Henry County"],
        "Coweta County": ["Fulton County", "Clayton County", "Douglas County", "Fayette County"],
        "Fayette County": ["Fulton County", "Clayton County", "Henry County", "Coweta County"],
        "Paulding County": ["Cobb County", "Douglas County", "Cherokee County"],
        "Butts County": ["Henry County"]
    }

    county_to_idx = {county: i for i, county in enumerate(COUNTIES)}

    for source, dests in neighbors.items():
        i = county_to_idx[source]
        for dest in dests:
            j = county_to_idx[dest]
            adjacency[i, j] = 1

    return adjacency


def generate_sample_inputs(seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    n = len(COUNTIES)

    households_need = rng.integers(20, 150, size=n)
    housing_capacity = rng.integers(100, 400, size=n)
    cost_matrix = rng.uniform(1000.0, 10000.0, size=(n, n))
    current_funding = rng.uniform(50_000, 250_000, size=n)

    return {
        "households_need": households_need,
        "housing_capacity": housing_capacity,
        "cost_matrix": cost_matrix,
        "current_funding": current_funding,
    }