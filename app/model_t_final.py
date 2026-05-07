from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import linprog


BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE_DIR / "data" / "model_t" / "inputs"
OUTPUT_DIR = BASE_DIR / "data" / "model_t" / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def run_model_t_final(
    budget_B: float = 520000,
    capacity_multiplier: float = 1.0,
    target_counties: list[str] | None = None,
    target_county_capacity_multipliers: dict[str, float] | None = None,
    excluded_funding_counties: list[str] | None = None,
    excluded_destination_counties: list[str] | None = None,
):
    target_counties = target_counties or []
    target_county_capacity_multipliers = target_county_capacity_multipliers or {}
    excluded_funding_counties = excluded_funding_counties or []
    excluded_destination_counties = excluded_destination_counties or []

    # -----------------------------
    # LOAD COST MATRIX
    # -----------------------------
    raw = pd.read_excel(INPUT_DIR / "Model T Phase II.xlsx", sheet_name="Sheet1", header=None)

    counties = raw.iloc[1, 1:14].tolist()
    matrix_df = raw.iloc[2:15, 1:14].copy()
    matrix_df.index = raw.iloc[2:15, 0].tolist()
    matrix_df.columns = counties

    matrix_df = matrix_df.apply(pd.to_numeric, errors="coerce")
    matrix_df = matrix_df.apply(lambda col: col.fillna(col.mean()))

    c = matrix_df.to_numpy(dtype=float)
    np.save(OUTPUT_DIR / "model_t_phase2_array.npy", c)

    counties = [
        "Butts", "Cherokee", "Clayton", "Cobb", "Coweta", "DeKalb",
        "Douglas", "Fayette", "Fulton", "Gwinnett", "Henry", "Paulding", "Rockdale"
    ]

    current_impact = 578
    M = 2
    alpha_min = 0.5
    alpha_max = 0.8
    alpha_steps = 10
    alpha_list = np.round(np.linspace(alpha_min, alpha_max, alpha_steps), 2)

    B = float(budget_B)

    # -----------------------------
    # LOAD HOUSING SUPPLY
    # -----------------------------
    zcta_to_county = pd.read_csv(INPUT_DIR / "ZCTA to County Model T.csv")
    housing = pd.read_csv(INPUT_DIR / "Subsidized Housing Availability Clean.csv")

    zcta_to_county["ZCTA"] = zcta_to_county["ZCTA"].astype(str).str.strip().str.zfill(5)
    housing["code"] = housing["code"].astype(str).str.strip().str.zfill(5)

    joined_housing = housing.merge(
        zcta_to_county[["County Name", "ZCTA"]],
        left_on="code",
        right_on="ZCTA",
        how="left"
    )

    county_housing = (
        joined_housing.groupby("County Name", as_index=False)["affordable_housing_supply"]
        .sum()
        .rename(columns={
            "County Name": "county",
            "affordable_housing_supply": "total_affordable_housing_supply"
        })
    )

    county_housing = county_housing[county_housing["county"].notna()]
    county_housing["county"] = county_housing["county"].str.strip()
    county_housing = county_housing[county_housing["county"].isin(counties)]
    county_housing = county_housing.set_index("county").reindex(counties).fillna(0).reset_index()

    # -----------------------------
    # LOAD NEED LEVELS
    # -----------------------------
    need_df = pd.read_csv(INPUT_DIR / "Model T Need Levels.csv")
    need_df.columns = need_df.columns.str.strip().str.lower()

    county_col = [col for col in need_df.columns if "county" in col][0]
    need_col = [col for col in need_df.columns if "need" in col][0]

    need_df = need_df[[county_col, need_col]].copy()
    need_df.columns = ["county", "need"]

    need_df["county"] = (
        need_df["county"]
        .astype(str)
        .str.strip()
        .str.replace(" County", "", regex=False)
    )

    need_df["county"] = need_df["county"].replace({
        "Dekalb": "DeKalb"
    })

    need_df = (
        need_df.groupby("county", as_index=False)["need"]
        .sum()
        .set_index("county")
        .reindex(counties)
        .fillna(0)
        .reset_index()
    )

    # -----------------------------
    # LOAD DISTANCES
    # -----------------------------
    distance_df = pd.read_csv(INPUT_DIR / "Haversine Distances Georgia Counties.csv", index_col=0)
    distance_df.index = distance_df.index.astype(str).str.strip()
    distance_df.columns = distance_df.columns.astype(str).str.strip()
    distance_df = distance_df.reindex(index=counties, columns=counties)

    s = need_df["need"].to_numpy(dtype=float)
    h = county_housing["total_affordable_housing_supply"].to_numpy(dtype=float)
    d = distance_df.to_numpy(dtype=float)

    # Match original handling
    s[0] = 0.0000000001

    # -----------------------------
    # APPLY STREAMLIT SCENARIO INPUTS
    # -----------------------------
    h = h * float(capacity_multiplier)

    for county in target_counties:
        if county in counties:
            idx = counties.index(county)
            county_multiplier = float(target_county_capacity_multipliers.get(county, 1.0))
            h[idx] = h[idx] * county_multiplier

    for county in excluded_destination_counties:
        if county in counties:
            idx = counties.index(county)
            h[idx] = 0.0

    county_housing["scenario_housing_supply"] = h

    omega = 19.95 + 0.89 * d + 0.37 * d
    dmax = np.max(d) if np.max(d) > 0 else 1
    gamma = ((dmax - d) / dmax) + 1

    # -----------------------------
    # GINI HELPER
    # -----------------------------
    def gini_from_x(x_matrix):
        arr = np.sum(x_matrix, axis=1) / s
        arr *= 100
        arr = arr.flatten()

        if np.amin(arr) < 0:
            arr = arr - np.amin(arr)

        arr = arr + 1e-9
        arr = np.sort(arr)
        n = len(arr)

        return (np.sum((2 * np.arange(1, n + 1) - n - 1) * arr)) / (n * np.sum(arr))

    # -----------------------------
    # MODEL 1: EQUITY / GINI MODEL
    # -----------------------------
    def solve_gini_model(alpha, c, omega, s, h, B):
        n, m = c.shape
        cost = c + omega

        num_E = n * m
        num_v = n * n
        num_G = n
        total_vars = num_E + num_v + num_G

        def e_idx(i, j):
            return i * m + j

        def v_idx(i, j):
            return num_E + i * n + j

        def g_idx(i):
            return num_E + num_v + i

        obj = np.zeros(total_vars)

        for i in range(n):
            for j in range(n):
                obj[v_idx(i, j)] = 1 / (n ** 2)

        A_ub = []
        b_ub = []
        A_eq = []
        b_eq = []

        # Pairwise proportional service inequality constraints
        for i in range(n):
            for j in range(n):
                if i != j:
                    row = np.zeros(total_vars)
                    for a in range(m):
                        row[e_idx(i, a)] += 1 / s[i]
                    for b in range(m):
                        row[e_idx(j, b)] -= 1 / s[j]
                    row[v_idx(i, j)] -= 1
                    A_ub.append(row)
                    b_ub.append(0)

                    row = np.zeros(total_vars)
                    for b in range(m):
                        row[e_idx(j, b)] += 1 / s[j]
                    for a in range(m):
                        row[e_idx(i, a)] -= 1 / s[i]
                    row[v_idx(i, j)] -= 1
                    A_ub.append(row)
                    b_ub.append(0)

        # Budget band: sum G <= alpha * B
        row = np.zeros(total_vars)
        for i in range(n):
            row[g_idx(i)] = 1
        A_ub.append(row)
        b_ub.append(alpha * B)

        # Budget band: sum G >= (alpha - 0.02) * B
        row = np.zeros(total_vars)
        for i in range(n):
            row[g_idx(i)] = -1
        A_ub.append(row)
        b_ub.append(-(alpha - 0.02) * B)

        # Need constraints
        for i in range(n):
            row = np.zeros(total_vars)
            for j in range(m):
                row[e_idx(i, j)] = 1
            A_ub.append(row)
            b_ub.append(s[i])

        # Housing supply constraints
        for j in range(m):
            row = np.zeros(total_vars)
            for i in range(n):
                row[e_idx(i, j)] = 1
            A_ub.append(row)
            b_ub.append(h[j])

        # Funding definition: G[i] = sum cost[i,j] * E[i,j]
        for i in range(n):
            row = np.zeros(total_vars)
            row[g_idx(i)] = 1
            for j in range(m):
                row[e_idx(i, j)] -= cost[i, j]
            A_eq.append(row)
            b_eq.append(0)

        # Exclude counties from direct funding
        for county in excluded_funding_counties:
            if county in counties:
                i = counties.index(county)

                # G[i] == 0
                row = np.zeros(total_vars)
                row[g_idx(i)] = 1
                A_eq.append(row)
                b_eq.append(0)

                # sum_j E[i,j] == 0
                row = np.zeros(total_vars)
                for j in range(m):
                    row[e_idx(i, j)] = 1
                A_eq.append(row)
                b_eq.append(0)

        bounds = [(0, None)] * total_vars

        result = linprog(
            c=obj,
            A_ub=np.array(A_ub),
            b_ub=np.array(b_ub),
            A_eq=np.array(A_eq),
            b_eq=np.array(b_eq),
            bounds=bounds,
            method="highs"
        )

        if not result.success:
            return None

        sol = result.x

        E_sol = np.array([[sol[e_idx(i, j)] for j in range(m)] for i in range(n)])
        v_sol = np.array([[sol[v_idx(i, j)] for j in range(n)] for i in range(n)])
        G_sol = np.array([sol[g_idx(i)] for i in range(n)])

        return {
            "alpha": alpha,
            "objective": result.fun,
            "E": E_sol,
            "G": G_sol,
            "v": v_sol
        }

    # -----------------------------
    # GET EQUITY FLOORS
    # -----------------------------
    def get_floors(gini_result):
        Pi = gini_result["E"].sum(axis=1)

        pi_df = pd.DataFrame({
            "county": counties,
            "gini_people_floor": Pi,
            "gini_funding": gini_result["G"]
        })

        pi_df.to_csv(OUTPUT_DIR / "gini_people_floor.csv", index=False)

        gini_x_matrix_df = pd.DataFrame(gini_result["E"], index=counties, columns=counties)
        gini_x_matrix_df.to_csv(OUTPUT_DIR / "gini_xij_matrix.csv")

        return gini_result["E"], pi_df

    # -----------------------------
    # MODEL 2: TRANSITIONAL / IMPACT MODEL
    # -----------------------------
    def solve_transitional_model(c, omega, gamma, s, h, B, E_gini, M=2):
        n, m = c.shape
        cost = c + omega

        num_x = n * m
        num_y = n
        total_vars = num_x + num_y

        def x_idx(i, j):
            return i * m + j

        def y_idx(i):
            return num_x + i

        obj = np.zeros(total_vars)

        # Maximize gamma*x + M*same-county becomes minimize negative
        for i in range(n):
            for j in range(m):
                obj[x_idx(i, j)] = -gamma[i, j]

        for i in range(n):
            obj[x_idx(i, i)] -= M

        A_ub = []
        b_ub = []
        A_eq = []
        b_eq = []

        # Need constraints
        for i in range(n):
            row = np.zeros(total_vars)
            for j in range(m):
                row[x_idx(i, j)] = 1
            A_ub.append(row)
            b_ub.append(s[i])

        # Housing supply constraints
        for j in range(m):
            row = np.zeros(total_vars)
            for i in range(n):
                row[x_idx(i, j)] = 1
            A_ub.append(row)
            b_ub.append(h[j])

        # Budget constraint: sum y <= B
        row = np.zeros(total_vars)
        for i in range(n):
            row[y_idx(i)] = 1
        A_ub.append(row)
        b_ub.append(B)

        # Equity floor constraints: sum_j x[i,j] >= sum_j E_gini[i,j]
        for i in range(n):
            row = np.zeros(total_vars)
            for j in range(m):
                row[x_idx(i, j)] = -1
            A_ub.append(row)
            b_ub.append(-E_gini[i, :].sum())

        # Funding definition: y[i] = sum cost[i,j] * x[i,j]
        for i in range(n):
            row = np.zeros(total_vars)
            row[y_idx(i)] = 1
            for j in range(m):
                row[x_idx(i, j)] -= cost[i, j]
            A_eq.append(row)
            b_eq.append(0)

        # Exclude counties from funding
        for county in excluded_funding_counties:
            if county in counties:
                i = counties.index(county)

                # y[i] == 0
                row = np.zeros(total_vars)
                row[y_idx(i)] = 1
                A_eq.append(row)
                b_eq.append(0)

                # sum_j x[i,j] == 0
                row = np.zeros(total_vars)
                for j in range(m):
                    row[x_idx(i, j)] = 1
                A_eq.append(row)
                b_eq.append(0)

        bounds = [(0, None)] * total_vars

        result = linprog(
            c=obj,
            A_ub=np.array(A_ub),
            b_ub=np.array(b_ub),
            A_eq=np.array(A_eq),
            b_eq=np.array(b_eq),
            bounds=bounds,
            method="highs"
        )

        if not result.success:
            return None

        sol = result.x

        x_sol = np.array([[sol[x_idx(i, j)] for j in range(m)] for i in range(n)])
        y_sol = np.array([sol[y_idx(i)] for i in range(n)])

        return {
            "objective": -result.fun,
            "x": x_sol,
            "y": y_sol
        }

    # -----------------------------
    # RUN ALPHA SEARCH
    # -----------------------------
    model_results = {}

    for alpha in alpha_list:
        gini_result = solve_gini_model(alpha, c, omega, s, h, B)

        if gini_result is None:
            continue

        gini_eij, pi_df = get_floors(gini_result)
        maximization_result = solve_transitional_model(c, omega, gamma, s, h, B, gini_eij, M=M)

        if maximization_result is not None:
            model_results[alpha] = {
                "Gini": gini_result,
                "Maximization": maximization_result,
                "pi_df": pi_df
            }

    if len(model_results) == 0:
        raise ValueError("No feasible model solution found.")

    # Match new SciPy notebook logic
    filtered_dict = {}

    for alpha, result_dict in model_results.items():
        if result_dict["Maximization"]["objective"] >= 1.1 * current_impact:
            filtered_dict[alpha] = result_dict

    if len(filtered_dict) == 0:
        raise ValueError(
            "No feasible Transitional Housing model solution found. "
            "Relax minimum impact criterion or scenario assumptions."
        )

    best_key = None
    best_gini = float("inf")
    best_alpha = float("inf")

    for key, val in filtered_dict.items():
        x = val["Maximization"]["x"]
        current_gini_value = gini_from_x(x)
        alpha = float(key)

        if (current_gini_value < best_gini) or (
            np.isclose(current_gini_value, best_gini) and alpha < best_alpha
        ):
            best_gini = current_gini_value
            best_key = key
            best_alpha = alpha

    best_model = filtered_dict[best_key]

    # -----------------------------
    # BUILD OUTPUTS FOR STREAMLIT
    # -----------------------------
    transitional_result = best_model["Maximization"]
    Pi = best_model["Gini"]["E"].sum(axis=1)
    pi_df = best_model["pi_df"]

    transitional_y_df = pd.DataFrame({
        "county": counties,
        "yi_funding": transitional_result["y"],
        "gini_people_floor": Pi,
        "actual_people_moved": transitional_result["x"].sum(axis=1)
    })

    transitional_y_df.to_csv(OUTPUT_DIR / "transitional_county_funding.csv", index=False)

    transitional_x_records = []

    for i in range(len(counties)):
        for j in range(len(counties)):
            if transitional_result["x"][i, j] > 1e-6:
                transitional_x_records.append({
                    "origin_county": counties[i],
                    "destination_county": counties[j],
                    "families_moved": transitional_result["x"][i, j],
                    "distance": d[i, j],
                    "gamma": gamma[i, j],
                    "transportation_cost": omega[i, j]
                })

    transitional_x_df = pd.DataFrame(transitional_x_records)
    transitional_x_df.to_csv(OUTPUT_DIR / "transitional_xij_solution.csv", index=False)

    transitional_y_df["yi_funding"] = np.round(transitional_y_df["yi_funding"], 2)
    transitional_y_df["gini_people_floor"] = np.floor(transitional_y_df["gini_people_floor"])
    transitional_y_df["actual_people_moved"] = np.floor(transitional_y_df["actual_people_moved"])

    scenario_summary = pd.DataFrame([{
        "best_model_alpha": best_model["Gini"]["alpha"],
        "best_model_gini_coefficient": best_gini,
        "best_model_impact": best_model["Maximization"]["objective"],
        "current_budget_B": B,
        "current_impact": current_impact,
        "total_need": float(s.sum()),
        "total_housing": float(h.sum()),
        "total_served_by_gini_floor": float(Pi.sum()),
        "mean_cost_per_family": float(np.nanmean(c + omega)),
        "budget_over_mean_cost": float(B / np.nanmean(c + omega)),
        "same_county_weight_M": M,
        "capacity_multiplier": capacity_multiplier,
        "target_counties": target_counties,
        "target_county_capacity_multipliers": target_county_capacity_multipliers,
        "excluded_funding_counties": ", ".join(excluded_funding_counties) if excluded_funding_counties else "None",
        "excluded_destination_counties": ", ".join(excluded_destination_counties) if excluded_destination_counties else "None",
    }])

    county_summary = transitional_y_df.merge(
        need_df.rename(columns={"need": "county_need"}),
        on="county",
        how="left"
    ).merge(
        county_housing.rename(columns={"total_affordable_housing_supply": "housing_supply_base"}),
        on="county",
        how="left"
    )

    county_summary["housing_supply_scenario"] = county_housing["scenario_housing_supply"]
    county_summary["excluded_from_funding"] = county_summary["county"].isin(excluded_funding_counties)
    county_summary["excluded_as_destination"] = county_summary["county"].isin(excluded_destination_counties)

    route_details = transitional_x_df.copy()

    if not route_details.empty:
        route_details["route"] = (
            route_details["origin_county"] + " → " + route_details["destination_county"]
        )
    else:
        route_details = pd.DataFrame(columns=[
            "origin_county",
            "destination_county",
            "families_moved",
            "distance",
            "gamma",
            "transportation_cost",
            "route"
        ])

    return {
        "scenario_summary": scenario_summary,
        "county_summary": county_summary,
        "route_details": route_details,
        "gini_floor_summary": pi_df,
    }