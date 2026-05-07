import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
import numpy as np


def make_funding_chart(county_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))

    df = county_df.copy().sort_values("yi_funding", ascending=False)

    ax.bar(df["county"], df["yi_funding"])
    ax.set_title("Optimized Funding by County")
    ax.set_ylabel("Funding")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig


def make_need_capacity_chart(county_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))

    df = county_df.copy().sort_values("county_need", ascending=False)

    x = range(len(df))
    width = 0.4

    ax.bar([i - width / 2 for i in x], df["county_need"], width, label="Need")
    ax.bar([i + width / 2 for i in x], df["housing_supply_scenario"], width, label="Housing Supply")

    ax.set_xticks(list(x))
    ax.set_xticklabels(df["county"], rotation=45, ha="right")
    ax.set_title("Need vs Housing Supply by County")
    ax.set_ylabel("Families / Units")
    ax.legend()
    fig.tight_layout()
    return fig


def make_people_chart(county_df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 5))

    df = county_df.copy().sort_values("actual_people_moved", ascending=False)

    x = range(len(df))
    width = 0.4

    ax.bar([i - width / 2 for i in x], df["gini_people_floor"], width, label="Gini Floor")
    ax.bar([i + width / 2 for i in x], df["actual_people_moved"], width, label="Actual People Moved")

    ax.set_xticks(list(x))
    ax.set_xticklabels(df["county"], rotation=45, ha="right")
    ax.set_title("Gini Floor vs Actual People Moved")
    ax.set_ylabel("Families")
    ax.legend()
    fig.tight_layout()
    return fig


def make_sankey(route_df: pd.DataFrame):
    if route_df.empty:
        return None

    df = route_df.copy()
    df = df[df["families_moved"] > 0].copy()

    if df.empty:
        return None

    county_color_map = {
        "Cherokee": "#4E79A7",
        "Clayton": "#F28E2B",
        "Henry": "#E15759",
        "Gwinnett": "#76B7B2",
        "Fulton": "#59A14F",
        "Cobb": "#EDC948",
        "DeKalb": "#B07AA1",
        "Douglas": "#FF9DA7",
        "Rockdale": "#9C755F",
        "Coweta": "#BAB0AC",
        "Fayette": "#D37295",
        "Paulding": "#8CD17D",
        "Butts": "#499894",
    }

    left_nodes = [f"From: {c}" for c in df["origin_county"].unique()]
    right_nodes = [f"To: {c}" for c in df["destination_county"].unique()]
    labels = left_nodes + right_nodes

    label_to_idx = {label: i for i, label in enumerate(labels)}

    sources = [label_to_idx[f"From: {src}"] for src in df["origin_county"]]
    targets = [label_to_idx[f"To: {dst}"] for dst in df["destination_county"]]
    values = df["families_moved"].tolist()

    node_colors = []
    for label in labels:
        county_name = label.replace("From: ", "").replace("To: ", "")
        node_colors.append(county_color_map.get(county_name, "#CCCCCC"))

    link_colors = ["rgba(180, 180, 180, 0.65)"] * len(df)

    fig = go.Figure(
        data=[
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=18,
                    thickness=18,
                    line=dict(color="black", width=0.3),
                    label=labels,
                    color=node_colors,
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=values,
                    color=link_colors,
                    customdata=df["transportation_cost"],
                    hovertemplate=(
                        "%{source.label} → %{target.label}<br>"
                        "Families moved: %{value:.1f}<br>"
                        "Transportation cost: %{customdata:,.2f}<extra></extra>"
                    ),
                ),
            )
        ]
    )

    fig.update_layout(
        title="Household Movement Flow by County",
        font_size=12,
        height=550,
        margin=dict(l=10, r=10, t=50, b=10),
    )

    return fig


def make_pct_need_served_chart(df):
    if "pct_need_served" not in df.columns:
        df = df.copy()
        df["pct_need_served"] = (
            df["actual_people_moved"] /
            df["county_need"].replace(0, 1e-9)
        ) * 100

    df = df.sort_values("pct_need_served", ascending=False)

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.bar(df["county"], df["pct_need_served"])
    ax.set_title("% Need Covered by County")
    ax.set_ylabel("Percent (%)")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()

    return fig


def make_scenario_comparison_pct_chart(comparison_df: pd.DataFrame):
    """
    Expects columns:
    - county
    - scenario_name
    - pct_need_served
    """
    if comparison_df.empty:
        return None

    plot_df = comparison_df.copy()
    scenario_names = list(plot_df["scenario_name"].unique())
    counties = list(plot_df["county"].unique())

    x = np.arange(len(counties))
    n_scenarios = len(scenario_names)
    width = 0.8 / max(n_scenarios, 1)

    fig, ax = plt.subplots(figsize=(12, 6))

    for idx, scenario_name in enumerate(scenario_names):
        sub = (
            plot_df[plot_df["scenario_name"] == scenario_name]
            .set_index("county")
            .reindex(counties)
            .reset_index()
        )
        ax.bar(
            x + (idx - (n_scenarios - 1) / 2) * width,
            sub["pct_need_served"],
            width=width,
            label=scenario_name,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(counties, rotation=45, ha="right")
    ax.set_ylabel("Percent (%)")
    ax.set_title("Scenario Comparison: % Need Covered by County")
    ax.legend()
    fig.tight_layout()
    return fig


def make_scenario_comparison_funding_chart(comparison_df: pd.DataFrame):
    """
    Expects columns:
    - county
    - scenario_name
    - yi_funding
    """
    if comparison_df.empty:
        return None

    plot_df = comparison_df.copy()
    scenario_names = list(plot_df["scenario_name"].unique())
    counties = list(plot_df["county"].unique())

    x = np.arange(len(counties))
    n_scenarios = len(scenario_names)
    width = 0.8 / max(n_scenarios, 1)

    fig, ax = plt.subplots(figsize=(12, 6))

    for idx, scenario_name in enumerate(scenario_names):
        sub = (
            plot_df[plot_df["scenario_name"] == scenario_name]
            .set_index("county")
            .reindex(counties)
            .reset_index()
        )
        ax.bar(
            x + (idx - (n_scenarios - 1) / 2) * width,
            sub["yi_funding"],
            width=width,
            label=scenario_name,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(counties, rotation=45, ha="right")
    ax.set_ylabel("Funding")
    ax.set_title("Scenario Comparison: Funding by County")
    ax.legend()
    fig.tight_layout()
    return fig