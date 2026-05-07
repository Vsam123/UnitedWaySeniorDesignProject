import os
from app.model_t_final import run_model_t

# Output folder
OUTPUT_DIR = "outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Run baseline model (original)
result = run_model_t(
    budget=1_000_000,
    capacity_multiplier=1.0,
    target_county=None,
    target_county_multiplier=1.0,
    seed=42
)

scenario_df = result["scenario_summary"]
county_df = result["county_summary"]
route_df = result["route_details"]

# Save CSVs
scenario_path = os.path.join(OUTPUT_DIR, "model_t_scenario_summary.csv")
county_path = os.path.join(OUTPUT_DIR, "model_t_county_summary.csv")
route_path = os.path.join(OUTPUT_DIR, "model_t_route_details.csv")

scenario_df.to_csv(scenario_path, index=False)
county_df.to_csv(county_path, index=False)
route_df.to_csv(route_path, index=False)

print("Saved:")
print(scenario_path)
print(county_path)
print(route_path)