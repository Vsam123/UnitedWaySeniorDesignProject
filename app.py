import streamlit as st
import pandas as pd
from io import BytesIO

from app.model_t_final import run_model_t_final
from app.charts import (
    make_funding_chart,
    make_need_capacity_chart,
    make_people_chart,
    make_pct_need_served_chart,
    make_sankey,
)
from app.maps import make_all_maps
from app.formatters import currency, number

COUNTIES = [
    "Butts", "Cherokee", "Clayton", "Cobb", "Coweta", "DeKalb",
    "Douglas", "Fayette", "Fulton", "Gwinnett", "Henry", "Paulding", "Rockdale"
]

st.set_page_config(
    page_title="United Way Housing Stability Optimization Dashboard",
    layout="wide"
)

st.markdown(
    """
    <style>
        [data-testid="stSidebar"] {
            min-width: 560px !important;
            max-width: 560px !important;
            width: 560px !important;
        }

        [data-testid="stSidebar"] > div:first-child {
            min-width: 560px !important;
            max-width: 560px !important;
            width: 560px !important;
            overflow-x: hidden !important;
        }

        [data-testid="stSidebarUserContent"] {
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            width: 100% !important;
            box-sizing: border-box !important;
        }

        [data-testid="stSidebar"] .stNumberInput,
        [data-testid="stSidebar"] .stSlider,
        [data-testid="stSidebar"] .stMultiSelect,
        [data-testid="stSidebar"] .stDataFrame,
        [data-testid="stSidebar"] .stExpander {
            width: 100% !important;
            max-width: 100% !important;
            box-sizing: border-box !important;
        }

        [data-testid="stSidebar"] iframe {
            max-width: 100% !important;
        }
    </style>
    """,
    unsafe_allow_html=True
)



def build_export_excel(scenario_df, county_df, route_df, gini_df):
    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        scenario_df.to_excel(writer, sheet_name="scenario_summary", index=False)
        county_df.to_excel(writer, sheet_name="county_summary", index=False)
        route_df.to_excel(writer, sheet_name="route_details", index=False)
        gini_df.to_excel(writer, sheet_name="gini_floor_summary", index=False)

    buffer.seek(0)
    return buffer


def prepare_county_df(county_df: pd.DataFrame) -> pd.DataFrame:
    df = county_df.copy()
    if "pct_need_served" not in df.columns:
        df["pct_need_served"] = (
            df["actual_people_moved"] / df["county_need"].replace(0, 1e-9)
        ) * 100
    return df


def build_saved_payload(scenario_name: str, applied_scenario: dict, result: dict) -> dict:
    county_df = prepare_county_df(result["county_summary"])

    return {
        "scenario_name": scenario_name,
        "applied_scenario": applied_scenario.copy(),
        "scenario_summary": result["scenario_summary"].copy(),
        "county_summary": county_df.copy(),
        "route_details": result["route_details"].copy(),
        "gini_floor_summary": result["gini_floor_summary"].copy(),
        "maps": make_all_maps(county_df),
    }


def get_comparison_summary_row(payload: dict) -> dict:
    scenario = payload["scenario_summary"].iloc[0]
    county_df = payload["county_summary"]
    route_df = payload["route_details"]
    applied = payload["applied_scenario"]

    total_families_moved = route_df["families_moved"].sum() if not route_df.empty else 0.0
    within_county = (
        route_df.loc[
            route_df["origin_county"] == route_df["destination_county"],
            "families_moved"
        ].sum()
        if not route_df.empty else 0.0
    )
    cross_county = (
        route_df.loc[
            route_df["origin_county"] != route_df["destination_county"],
            "families_moved"
        ].sum()
        if not route_df.empty else 0.0
    )
    cross_county_pct = (cross_county / total_families_moved * 100) if total_families_moved > 0 else 0.0

    return {
        "Scenario Name": payload["scenario_name"],
        "Budget": applied["budget_B"],
        "Capacity Multiplier": applied["capacity_multiplier"],
        "County-Specific Capacity Multipliers": (
            ", ".join(
                [f"{county}: {float(mult):.2f}x" for county, mult in applied.get("target_county_capacity_multipliers", {}).items()]
            )
            if applied.get("target_county_capacity_multipliers", {})
            else "None"
        ),
        "Excluded Funding Counties": ", ".join(applied["excluded_funding_counties"]) if applied["excluded_funding_counties"] else "None",
        "Excluded Destination Counties": ", ".join(applied["excluded_destination_counties"]) if applied["excluded_destination_counties"] else "None",
        "Best Alpha": scenario["best_model_alpha"],
        "Best Gini Coefficient": scenario["best_model_gini_coefficient"],
        "Best Model Impact": scenario["best_model_impact"],
        "Current Impact": scenario["current_impact"],
        "Total Need": scenario["total_need"],
        "Total Housing": scenario["total_housing"],
        "Total Served by Gini Floor": scenario["total_served_by_gini_floor"],
        "Mean Cost per Family": scenario["mean_cost_per_family"],
        "Budget / Mean Cost": scenario["budget_over_mean_cost"],
        "Total Families Moved": total_families_moved,
        "Within-County Families": within_county,
        "Cross-County Families": cross_county,
        "Cross-County %": cross_county_pct,
        "Average % Need Covered": county_df["pct_need_served"].mean(),
    }


def format_comparison_summary(summary_row: dict) -> pd.DataFrame:
    df = pd.DataFrame(list(summary_row.items()), columns=["Metric", "Value"])

    currency_metrics = {
        "Budget",
        "Mean Cost per Family",
    }
    percent_metrics = {
        "Cross-County %",
        "Average % Need Covered",
    }
    number_metrics = {
        "Best Alpha",
        "Best Gini Coefficient",
        "Best Model Impact",
        "Current Impact",
        "Total Need",
        "Total Housing",
        "Total Served by Gini Floor",
        "Budget / Mean Cost",
        "Total Families Moved",
        "Within-County Families",
        "Cross-County Families",
        "Target County Boost",
        "Capacity Multiplier",
    }

    formatted_values = []
    for _, row in df.iterrows():
        metric = row["Metric"]
        value = row["Value"]

        if metric in currency_metrics and isinstance(value, (int, float)):
            formatted_values.append(currency(value))
        elif metric in percent_metrics and isinstance(value, (int, float)):
            formatted_values.append(f"{value:,.1f}%")
        elif metric in number_metrics and isinstance(value, (int, float)):
            formatted_values.append(number(value))
        else:
            formatted_values.append(value)

    df["Value"] = formatted_values
    return df


def get_display_county_table(df: pd.DataFrame) -> pd.DataFrame:
    display = df.copy()
    display["yi_funding"] = display["yi_funding"].round(2)
    display["gini_people_floor"] = display["gini_people_floor"].round(1)
    display["actual_people_moved"] = display["actual_people_moved"].round(1)
    display["county_need"] = display["county_need"].round(1)
    display["housing_supply_base"] = display["housing_supply_base"].round(1)
    display["housing_supply_scenario"] = display["housing_supply_scenario"].round(1)
    display["pct_need_served"] = display["pct_need_served"].round(1)
    return display

def prepare_compare_map(fig, height=430):
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=40, b=0)
    )
    return fig

DEFAULT_SCENARIO = {
    "budget_B": 520000.0,
    "capacity_multiplier": 1.0,
    "target_counties": [],
    "target_county_capacity_multipliers": {},
    "excluded_funding_counties": [],
    "excluded_destination_counties": [],
}

if "applied_scenario" not in st.session_state:
    st.session_state.applied_scenario = DEFAULT_SCENARIO.copy()

if "result" not in st.session_state:
    with st.spinner("Running optimization..."):
        st.session_state.result = run_model_t_final(**st.session_state.applied_scenario)

if "saved_scenarios" not in st.session_state:
    st.session_state.saved_scenarios = {}


st.title("United Way Housing Stability Optimization Dashboard")
st.caption("Interactive housing stability allocation dashboard with scenario controls")
# ---------------------------
# SIDEBAR CONTROLS
# ---------------------------
st.sidebar.header("Scenario Controls")

applied = st.session_state.applied_scenario
saved_target_counties = applied.get("target_counties", [])
saved_target_multipliers = applied.get("target_county_capacity_multipliers", {})

county_multiplier_df = pd.DataFrame({
    "County": COUNTIES,
    "Apply": [county in saved_target_counties for county in COUNTIES],
    "Capacity Multiplier": [float(saved_target_multipliers.get(county, 1.00)) for county in COUNTIES],
})

with st.sidebar.form("scenario_form"):
    budget_B = st.number_input(
        "Budget",
        min_value=100000.0,
        max_value=2000000.0,
        value=float(applied["budget_B"]),
        step=10000.0,
        help=(
            "Total funding available for the scenario. "
            "Higher budgets generally allow more households to be served, subject to need, cost, and housing capacity."
        )
    )

    capacity_multiplier = st.slider(
        "Global Capacity Multiplier",
        min_value=0.10,
        max_value=5.00,
        value=float(applied["capacity_multiplier"]),
        step=0.05,
        help=(
            "Scales available housing capacity across all counties. "
            "1.00 keeps current capacity unchanged. "
            "Values above 1.00 increase available capacity. "
            "Values below 1.00 reduce available capacity."
        )
    )

    target_counties = []
    target_county_capacity_multipliers = {}

    with st.expander("County-Specific Capacity Multipliers", expanded=False):
        st.caption(
            "Check counties to override. 1.00 means no extra county-specific change "
            "(other than the Global Capacity Multiplier)."
        )

        edited_county_df = st.data_editor(
            county_multiplier_df,
            hide_index=True,
            use_container_width=True,
            height=300,
            column_config={
                "County": st.column_config.TextColumn(
                    "County",
                    disabled=True,
                    width="small",
                ),
                "Apply": st.column_config.CheckboxColumn(
                    "Use",
                    width="small",
                ),
                "Capacity Multiplier": st.column_config.NumberColumn(
                    "Multiplier",
                    min_value=0.10,
                    max_value=5.00,
                    step=0.01,
                    format="%.2f",
                    width="small",
                ),
            },
            key="county_multiplier_editor"
        )

        selected_rows = edited_county_df[edited_county_df["Apply"]].copy()
        target_counties = selected_rows["County"].tolist()
        target_county_capacity_multipliers = {
            row["County"]: float(row["Capacity Multiplier"])
            for _, row in selected_rows.iterrows()
        }

    excluded_funding_counties = st.multiselect(
        "Exclude Counties from Funding",
        options=COUNTIES,
        default=applied["excluded_funding_counties"],
        help="Prevents selected counties from receiving direct funding allocation."
    )

    excluded_destination_counties = st.multiselect(
        "Exclude Counties as Destinations",
        options=COUNTIES,
        default=applied["excluded_destination_counties"],
        help="Prevents selected counties from receiving households as movement destinations."
    )

    run_clicked = st.form_submit_button(
        "Run Scenario",
        type="primary",
        help="Applies the current scenario inputs and reruns the optimization model."
    )

if run_clicked:
    new_scenario = {
        "budget_B": budget_B,
        "capacity_multiplier": float(capacity_multiplier),
        "target_counties": target_counties,
        "target_county_capacity_multipliers": target_county_capacity_multipliers,
        "excluded_funding_counties": excluded_funding_counties,
        "excluded_destination_counties": excluded_destination_counties,
    }

    st.session_state.applied_scenario = new_scenario

    with st.spinner("Running optimization..."):
        st.session_state.result = run_model_t_final(**new_scenario)

result = st.session_state.result
scenario_df = result["scenario_summary"]
county_df = prepare_county_df(result["county_summary"])
route_df = result["route_details"]
gini_df = result["gini_floor_summary"]

scenario = scenario_df.iloc[0]

maps = make_all_maps(county_df)

# ---------------------------
# EXECUTIVE SUMMARY
# ---------------------------
st.subheader("Executive Summary", anchor=False)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Best Alpha", number(scenario["best_model_alpha"]))
k2.metric("Best Gini Coefficient", number(scenario["best_model_gini_coefficient"]))
k3.metric("Best Model Impact", number(scenario["best_model_impact"]))
k4.metric("Current Budget", currency(scenario["current_budget_B"]))

with st.expander("Scenario Summary", expanded=True):
    target_counties_display = scenario.get("target_counties", [])
    target_capacity_display = scenario.get("target_county_capacity_multipliers", {})

    if target_counties_display:
        targets_text = ", ".join(
            [
                f"{county}: {float(target_capacity_display.get(county, 1.0)):.2f}x"
                for county in target_counties_display
            ]
        )
    else:
        targets_text = "None"

    scenario_summary_display = pd.DataFrame([
        {"Metric": "Current Impact", "Value": number(scenario["current_impact"])},
        {"Metric": "Total Need", "Value": number(scenario["total_need"])},
        {"Metric": "Total Housing", "Value": number(scenario["total_housing"])},
        {"Metric": "Total Served by Gini Floor", "Value": number(scenario["total_served_by_gini_floor"])},
        {"Metric": "Mean Cost per Family", "Value": currency(scenario["mean_cost_per_family"])},
        {"Metric": "Budget / Mean Cost", "Value": number(scenario["budget_over_mean_cost"])},
        {"Metric": "Same-County Weight", "Value": number(scenario["same_county_weight_M"])},
        {"Metric": "Capacity Multiplier", "Value": number(scenario["capacity_multiplier"])},
        {"Metric": "County-Specific Capacity Multipliers", "Value": targets_text},
        {"Metric": "Excluded from Funding", "Value": scenario["excluded_funding_counties"]},
        {"Metric": "Excluded as Destinations", "Value": scenario["excluded_destination_counties"]},
    ])

    st.dataframe(
        scenario_summary_display,
        use_container_width=True,
        hide_index=True,
        height=420
    )

st.divider()

# ---------------------------
# FUNDING ALLOCATION
# ---------------------------
st.subheader("Funding Allocation", anchor=False)
st.pyplot(make_funding_chart(county_df), use_container_width=True)

st.divider()

# ---------------------------
# EQUITY / SERVICE COVERAGE
# ---------------------------
st.subheader("Equity and Service Coverage", anchor=False)

equity_tab1, equity_tab2, equity_tab3, equity_tab4 = st.tabs([
    "Chart View",
    "Map View 2026",
    "Map View 2025",
    "Difference Map",
])

with equity_tab1:
    e1, e2 = st.columns(2)
    st.caption(
        "Chart View shows county-level service coverage and compares the equity floor against actual optimized households served."
    )
    with e1:
        st.pyplot(make_pct_need_served_chart(county_df), use_container_width=True)
    with e2:
        st.pyplot(make_people_chart(county_df), use_container_width=True)

with equity_tab2:
    st.caption(
        "Map View 2026 shows the optimized percentage of need served by county under the current scenario."
    )
    st.plotly_chart(maps["pct_2026"], use_container_width=True)

with equity_tab3:
    st.caption(
        "Map View 2025 shows the historical baseline percentage of need served using the 2025 reference data."
    )
    st.plotly_chart(maps["pct_2025"], use_container_width=True)

with equity_tab4:
    st.caption(
        "Difference Map shows the change in percentage points between the optimized 2026 result and the 2025 baseline."
    )
    st.plotly_chart(maps["pct_diff"], use_container_width=True)

st.divider()

# ---------------------------
# NEED VS HOUSING SUPPLY
# ---------------------------
st.subheader("Need vs Housing Supply", anchor=False)
st.pyplot(make_need_capacity_chart(county_df), use_container_width=True)

st.divider()

# ---------------------------
# HOUSEHOLD MOVEMENT
# ---------------------------
st.subheader("Household Movement", anchor=False)
st.info(
    "This section shows how households are assigned from origin counties to destination counties. "
    "Within-county movement means households are served in their original county. "
    "Cross-county movement means households are assigned to available housing capacity in another county. "
    "The sliders only filter the visualization and do not rerun the optimization."
)

if not route_df.empty:
    total_families_moved = route_df["families_moved"].sum()
    within_county_families = route_df.loc[
        route_df["origin_county"] == route_df["destination_county"],
        "families_moved"
    ].sum()
    cross_county_families = route_df.loc[
        route_df["origin_county"] != route_df["destination_county"],
        "families_moved"
    ].sum()
    cross_county_pct = (
        (cross_county_families / total_families_moved) * 100
        if total_families_moved > 0 else 0
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Families Moved", number(total_families_moved))
    m2.metric("Within-County", number(within_county_families))
    m3.metric("Cross-County", number(cross_county_families))
    m4.metric("Cross-County %", f"{cross_county_pct:,.1f}%")

    display_routes = route_df.copy()
    display_routes = display_routes.sort_values("families_moved", ascending=False)

    if not display_routes.empty:
        max_flow = float(display_routes["families_moved"].max())
        min_route_flow = st.slider(
            "Minimum families moved",
            min_value=0.0,
            max_value=max_flow,
            value=min(1.0, max_flow),
            step=1.0
        )

        display_routes = display_routes[display_routes["families_moved"] >= min_route_flow]
        num_routes_available = len(display_routes)

        if num_routes_available == 0:
            st.info("No movement routes remain after applying the current filters.")
        else:
            if num_routes_available == 1:
                max_routes = 1
            else:
                max_routes = st.slider(
                    "Maximum routes to display",
                    min_value=1,
                    max_value=min(100, num_routes_available),
                    value=min(25, num_routes_available),
                    step=1
                )

            display_routes = display_routes.head(max_routes).copy()
            display_routes["families_moved"] = display_routes["families_moved"].round(1)
            display_routes["transportation_cost"] = display_routes["transportation_cost"].round(2)
            display_routes["distance"] = display_routes["distance"].round(2)
            display_routes["gamma"] = display_routes["gamma"].round(3)

            sankey_fig = make_sankey(display_routes)

            flow_tab, table_tab = st.tabs(["Sankey Flow", "Route Table"])

            with flow_tab:
                if sankey_fig is not None:
                    st.plotly_chart(sankey_fig, use_container_width=True)
                else:
                    st.info("No movement routes available.")

            with table_tab:
                st.dataframe(
                    display_routes[[
                        "route",
                        "families_moved",
                        "distance",
                        "gamma",
                        "transportation_cost"
                    ]],
                    use_container_width=True,
                    hide_index=True
                )
    else:
        st.info("No feasible household movement routes found.")
else:
    st.info("No feasible household movement routes found.")

st.divider()

# ---------------------------
# DETAILED TABLES
# ---------------------------
st.subheader("Detailed Tables", anchor=False)

detail_tab1, detail_tab2 = st.tabs(["County Summary", "Gini Floor Summary"])

with detail_tab1:
    st.dataframe(
        get_display_county_table(county_df),
        use_container_width=True,
        hide_index=True,
        height=520
    )

with detail_tab2:
    st.dataframe(
        gini_df,
        use_container_width=True,
        hide_index=True,
        height=520
    )

st.divider()

# ---------------------------
# EXPORT
# ---------------------------
st.subheader("Export Results", anchor=False)
export_excel = build_export_excel(scenario_df, county_df, route_df, gini_df)

st.download_button(
    "Download Results Workbook (.xlsx)",
    data=export_excel,
    file_name="final_model_t_results.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.divider()

# ---------------------------
# SAVE CURRENT SCENARIO
# ---------------------------
st.subheader("Save Current Scenario", anchor=False)

if "scenario_save_name" not in st.session_state:
    st.session_state.scenario_save_name = ""

with st.form("save_scenario_form"):
    scenario_save_name = st.text_input(
        "Scenario Name",
        value=st.session_state.scenario_save_name,
        placeholder="Example: Scenario A - $500k baseline",
        key="scenario_save_name_input"
    )

    overwrite_existing = st.checkbox("Overwrite existing scenario with same name", value=False)
    save_clicked = st.form_submit_button("Save Current Scenario")

if save_clicked:
    cleaned_name = scenario_save_name.strip()

    if cleaned_name == "":
        st.warning("Enter a scenario name before saving.")
    elif cleaned_name in st.session_state.saved_scenarios and not overwrite_existing:
        st.warning("A saved scenario with that name already exists. Check overwrite or use a different name.")
    else:
        payload = build_saved_payload(
            scenario_name=cleaned_name,
            applied_scenario=st.session_state.applied_scenario,
            result=st.session_state.result,
        )
        st.session_state.saved_scenarios[cleaned_name] = payload
        st.session_state.scenario_save_name = ""
        st.success(f'Saved "{cleaned_name}".')

if st.session_state.saved_scenarios:
    saved_names = list(st.session_state.saved_scenarios.keys())
    st.caption(f"Saved scenarios: {', '.join(saved_names)}")

    delete_name = st.selectbox(
        "Delete Saved Scenario",
        options=["None"] + list(st.session_state.saved_scenarios.keys()),
        key="delete_saved_scenario_select"
    )

    if delete_name != "None":
        if st.button("Delete Selected Scenario", key="delete_saved_scenario_button"):
            del st.session_state.saved_scenarios[delete_name]
            st.success(f'Deleted "{delete_name}".')
            st.rerun()

st.divider()

# ---------------------------
# SCENARIO COMPARISON LAB
# ---------------------------
st.subheader("Scenario Comparison Lab", anchor=False)

if not st.session_state.saved_scenarios:
    st.info("Save scenarios to compare them here.")
else:
    available_saved = list(st.session_state.saved_scenarios.keys())

    comp_col1, comp_col2 = st.columns(2)

    with comp_col1:
        scenario_a = st.selectbox(
            "Scenario A",
            options=available_saved,
            index=0,
            key="scenario_compare_a"
        )

    with comp_col2:
        scenario_b_default_index = 1 if len(available_saved) > 1 else 0
        scenario_b = st.selectbox(
            "Scenario B",
            options=available_saved,
            index=scenario_b_default_index,
            key="scenario_compare_b"
        )

    payload_a = st.session_state.saved_scenarios[scenario_a]
    payload_b = st.session_state.saved_scenarios[scenario_b]

    summary_a = get_comparison_summary_row(payload_a)
    summary_b = get_comparison_summary_row(payload_b)

    compare_tab1, compare_tab2, compare_tab3, compare_tab4 = st.tabs([
        "Summary",
        "Maps",
        "Movement",
        "County Detail",
    ])

    with compare_tab1:
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown(f"#### {scenario_a}")
            st.dataframe(
                format_comparison_summary(summary_a),
                use_container_width=True,
                hide_index=True,
                height=520
            )

        with col_b:
            st.markdown(f"#### {scenario_b}")
            st.dataframe(
                format_comparison_summary(summary_b),
                use_container_width=True,
                hide_index=True,
                height=520
            )

    with compare_tab2:
        map_view = st.selectbox(
            "Map Comparison View",
            options=[
                "Pct Served 2026",
                "Difference Map",
                "Funding 2026",
            ],
            key="compare_map_view"
        )

        map_key_lookup = {
            "Pct Served 2026": "pct_2026",
            "Difference Map": "pct_diff",
            "Funding 2026": "fund_2026",
        }

        selected_map_key = map_key_lookup[map_view]

        maps_a = payload_a["maps"]
        maps_b = payload_b["maps"]

        fig_a = prepare_compare_map(maps_a[selected_map_key], height=430)
        fig_b = prepare_compare_map(maps_b[selected_map_key], height=430)

        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown(f"#### {scenario_a}")
            st.plotly_chart(
                fig_a,
                use_container_width=True,
                key=f"compare_map_a_{scenario_a}_{selected_map_key}",
                config={"displayModeBar": False}
            )

        with col_b:
            st.markdown(f"#### {scenario_b}")
            st.plotly_chart(
                fig_b,
                use_container_width=True,
                key=f"compare_map_b_{scenario_b}_{selected_map_key}",
                config={"displayModeBar": False}
            )

    with compare_tab3:
        st.caption(
            "Movement comparison shows the saved optimized household flows for each selected scenario. "
            "These charts do not rerun the optimization."
        )
        movement_max = float(
            max(
                payload_a["route_details"]["families_moved"].max() if not payload_a["route_details"].empty else 0.0,
                payload_b["route_details"]["families_moved"].max() if not payload_b["route_details"].empty else 0.0,
            )
        )

        if movement_max <= 0:
            st.info("No movement routes available for either saved scenario.")
        else:

            def prep_routes_for_compare(route_df: pd.DataFrame):
                if route_df.empty:
                    return route_df.copy()

                df = route_df.copy()
                df = df.sort_values("families_moved", ascending=False)
                df["families_moved"] = df["families_moved"].round(1)
                df["transportation_cost"] = df["transportation_cost"].round(2)
                df["distance"] = df["distance"].round(2)
                df["gamma"] = df["gamma"].round(3)
                return df

            route_a = prep_routes_for_compare(payload_a["route_details"])
            route_b = prep_routes_for_compare(payload_b["route_details"])

            col_a, col_b = st.columns(2)

            with col_a:
                st.markdown(f"#### {scenario_a}")
                if not route_a.empty:
                    sankey_a = make_sankey(route_a)
                    if sankey_a is not None:
                        st.plotly_chart(
                            sankey_a,
                            use_container_width=True,
                            key=f"compare_sankey_a_{scenario_a}"
                        )
                    st.dataframe(
                        route_a[["route", "families_moved", "distance", "gamma", "transportation_cost"]],
                        use_container_width=True,
                        hide_index=True,
                        height=520
                    )
                else:
                    st.info("No movement routes available under the current comparison filter.")

            with col_b:
                st.markdown(f"#### {scenario_b}")
                if not route_b.empty:
                    sankey_b = make_sankey(route_b)
                    if sankey_b is not None:
                        st.plotly_chart(
                            sankey_b,
                            use_container_width=True,
                            key=f"compare_sankey_b_{scenario_b}"
                        )
                    st.dataframe(
                        route_b[["route", "families_moved", "distance", "gamma", "transportation_cost"]],
                        use_container_width=True,
                        hide_index=True,
                        height=520
                    )
                else:
                    st.info("No movement routes available under the current comparison filter.")

    with compare_tab4:
        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown(f"#### {scenario_a}")
            st.dataframe(
                get_display_county_table(payload_a["county_summary"]),
                use_container_width=True,
                hide_index=True,
                height=520
            )

        with col_b:
            st.markdown(f"#### {scenario_b}")
            st.dataframe(
                get_display_county_table(payload_b["county_summary"]),
                use_container_width=True,
                hide_index=True,
                height=520
            )