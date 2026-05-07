import pandas as pd
import plotly.graph_objects as go
import json
from urllib.request import urlopen
from functools import lru_cache


COUNTY_FIPS = {
    "Butts": "13035",
    "Cherokee": "13057",
    "Clayton": "13063",
    "Cobb": "13067",
    "Coweta": "13077",
    "DeKalb": "13089",
    "Douglas": "13097",
    "Fayette": "13113",
    "Fulton": "13121",
    "Gwinnett": "13135",
    "Henry": "13151",
    "Paulding": "13223",
    "Rockdale": "13247",
    "Bartow": "13015",
    "Barrow": "13013",
    "Carroll": "13045",
    "Forsyth": "13117",
    "Hall": "13139",
    "Haralson": "13143",
    "Heard": "13149",
    "Jackson": "13157",
    "Jasper": "13159",
    "Lamar": "13171",
    "Madison": "13195",
    "Meriwether": "13199",
    "Monroe": "13207",
    "Morgan": "13211",
    "Newton": "13217",
    "Oconee": "13219",
    "Pickens": "13227",
    "Pike": "13231",
    "Polk": "13233",
    "Spalding": "13255",
    "Troup": "13285",
    "Walton": "13297",
    "Gilmer": "13123",
    "Dawson": "13085",
    "Lumpkin": "13187",
    "Greene": "13133",
    "Putnam": "13237",
    "Upson": "13293",
    "Harris": "13145",
    "Jones": "13169",
}

STUDY_COUNTIES = [
    "Butts", "Cherokee", "Clayton", "Cobb", "Coweta", "DeKalb",
    "Douglas", "Fayette", "Fulton", "Gwinnett", "Henry",
    "Paulding", "Rockdale"
]

CONTEXT_COUNTIES = [
    "Bartow", "Barrow", "Carroll", "Forsyth", "Hall", "Haralson",
    "Heard", "Jackson", "Jasper", "Lamar", "Madison", "Meriwether",
    "Monroe", "Morgan", "Newton", "Oconee", "Pickens", "Pike",
    "Polk", "Spalding", "Troup", "Walton", "Gilmer", "Dawson",
    "Lumpkin", "Greene", "Putnam", "Upson", "Harris", "Jones"
]

LABEL_POINTS = {
    "Butts": (-83.965, 33.282, "Butts"),
    "Cherokee": (-84.480, 34.245, "Cherokee"),
    "Clayton": (-84.360, 33.575, "Clayton"),
    "Cobb": (-84.575, 33.940, "Cobb"),
    "Coweta": (-84.765, 33.345, "Coweta"),
    "DeKalb": (-84.215, 33.770, "DeKalb"),
    "Douglas": (-84.748, 33.748, "Douglas"),
    "Fayette": (-84.480, 33.435, "Fayette"),
    "Fulton": (-84.395, 33.810, "Fulton"),
    "Gwinnett": (-84.020, 33.960, "Gwinnett"),
    "Henry": (-84.150, 33.445, "Henry"),
    "Paulding": (-84.865, 33.940, "Paulding"),
    "Rockdale": (-84.020, 33.660, "Rockdale"),
}

SOFT_BLUE_SCALE = [
    [0.00, "#eef5fb"],
    [0.05, "#dbeaf7"],
    [0.15, "#bdd7ee"],
    [0.35, "#8fc0e8"],
    [0.65, "#5ea2d6"],
    [1.00, "#2f6fb3"],
]

LEGEND_COLORS = ["#eef5fb", "#dbeaf7", "#bdd7ee", "#8fc0e8", "#5ea2d6", "#2f6fb3"]
X0, X1 = 0.37, 0.63
Y0, Y1 = 0.06, 0.085


@lru_cache(maxsize=1)
def load_geojson():
    with urlopen("https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json") as response:
        return json.load(response)


def build_map_inputs(county_df: pd.DataFrame):
    """
    Build current 2026 map series directly from model outputs.
    2025 and funding baseline values are fixed from user-provided script.
    """
    need_lookup = county_df.set_index("county")["county_need"].to_dict()
    moved_lookup = county_df.set_index("county")["actual_people_moved"].to_dict()
    funding_lookup = county_df.set_index("county")["yi_funding"].to_dict()

    study_df = pd.DataFrame({
        "county": STUDY_COUNTIES
    })

    study_df["current_need"] = study_df["county"].map(need_lookup).fillna(0.0)
    study_df["actual_people_moved"] = study_df["county"].map(moved_lookup).fillna(0.0)
    study_df["yi_funding"] = study_df["county"].map(funding_lookup).fillna(0.0)
    study_df["fips"] = study_df["county"].map(COUNTY_FIPS)

    s = study_df["current_need"].replace(0, 1e-9)

    percentage_helped_2026 = (study_df["actual_people_moved"] / s) * 100

    people_helped_2025 = pd.Series(
        [0, 5, 101, 182, 6, 148, 56, 1, 224, 107, 55, 2, 23],
        index=STUDY_COUNTIES,
        dtype=float
    )

    percentage_helped_2025 = (people_helped_2025.values / s.values) * 100
    difference_pct = percentage_helped_2026.values - percentage_helped_2025

    funding_2026 = study_df["yi_funding"].values
    funding_2025 = [
        0,
        2416.88,
        49386.74,
        110274.49,
        3025.46,
        85257.82,
        33982.50,
        581.82,
        125909.91,
        65522.91,
        28987.78,
        1551.52,
        13102.18
    ]

    return {
        "study_df": study_df,
        "pct_2025": percentage_helped_2025,
        "pct_2026": percentage_helped_2026.values,
        "pct_diff": difference_pct,
        "fund_2025": funding_2025,
        "fund_2026": funding_2026,
    }


def make_map(
    study_df: pd.DataFrame,
    values,
    year_label: str,
    title_prefix: str,
    zmin: float,
    zmax: float,
    colorscale=None
):
    counties_geojson = load_geojson()
    study_fips = [COUNTY_FIPS[c] for c in STUDY_COUNTIES]
    context_fips = [COUNTY_FIPS[c] for c in CONTEXT_COUNTIES]
    colorscale = colorscale or SOFT_BLUE_SCALE

    step = (X1 - X0) / len(LEGEND_COLORS)

    fig = go.Figure()

    fig.add_trace(
        go.Choropleth(
            geojson=counties_geojson,
            locations=context_fips,
            z=[1] * len(context_fips),
            featureidkey="id",
            colorscale=[[0, "#d9d9d9"], [1, "#d9d9d9"]],
            showscale=False,
            marker_line_color="black",
            marker_line_width=1.1,
            hoverinfo="skip",
        )
    )

    if "Funding" in title_prefix:
        hover_text = [
            f"{county}"
            f"<br>Current Need: {need:,.0f} people"
            f"<br>{year_label} Funding: ${val:,.0f}"
            for county, need, val in zip(study_df["county"], study_df["current_need"], values)
        ]
    elif "Difference" in title_prefix:
        hover_text = [
            f"{county}"
            f"<br>Current Need: {need:,.0f} people"
            f"<br>{year_label}: {val:+,.1f} percentage points"
            for county, need, val in zip(study_df["county"], study_df["current_need"], values)
        ]
    else:
        hover_text = [
            f"{county}"
            f"<br>Current Need: {need:,.0f} people"
            f"<br>{year_label}: {val:,.1f}% of need served"
            for county, need, val in zip(study_df["county"], study_df["current_need"], values)
        ]

    fig.add_trace(
        go.Choropleth(
            geojson=counties_geojson,
            locations=study_fips,
            z=values,
            featureidkey="id",
            colorscale=colorscale,
            zmin=zmin,
            zmax=zmax,
            showscale=False,
            marker_line_color="black",
            marker_line_width=1.5,
            text=hover_text,
            hovertemplate="%{text}<extra></extra>",
        )
    )

    fig.add_trace(
        go.Scattergeo(
            lon=[LABEL_POINTS[c][0] for c in STUDY_COUNTIES],
            lat=[LABEL_POINTS[c][1] for c in STUDY_COUNTIES],
            text=[f"<b>{LABEL_POINTS[c][2]}</b>" for c in STUDY_COUNTIES],
            mode="text",
            textfont=dict(size=10, color="black"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    shapes = []

    for idx, color in enumerate(LEGEND_COLORS):
        shapes.append(
            dict(
                type="rect",
                xref="paper",
                yref="paper",
                x0=X0 + idx * step,
                x1=X0 + (idx + 1) * step,
                y0=Y0,
                y1=Y1,
                line=dict(color=color, width=0),
                fillcolor=color,
            )
        )

    shapes.append(
        dict(
            type="rect",
            xref="paper",
            yref="paper",
            x0=X0,
            x1=X1,
            y0=Y0,
            y1=Y1,
            line=dict(color="black", width=1),
            fillcolor="rgba(0,0,0,0)",
        )
    )

    fig.update_layout(
        title=f"{title_prefix} ({year_label})",
        height=600,
        margin=dict(l=0, r=0, t=50, b=0),
        shapes=shapes,
        annotations=[
            dict(
                x=X0 - 0.015,
                y=(Y0 + Y1) / 2,
                xref="paper",
                yref="paper",
                text="Low",
                showarrow=False,
                xanchor="right",
                yanchor="middle",
                font=dict(size=13, color="black"),
            ),
            dict(
                x=X1 + 0.015,
                y=(Y0 + Y1) / 2,
                xref="paper",
                yref="paper",
                text="High",
                showarrow=False,
                xanchor="left",
                yanchor="middle",
                font=dict(size=13, color="black"),
            ),
        ],
    )

    fig.update_geos(
        fitbounds="locations",
        visible=False,
    )

    return fig


def make_all_maps(county_df: pd.DataFrame):
    data = build_map_inputs(county_df)
    study_df = data["study_df"]

    pct_2025 = data["pct_2025"]
    pct_2026 = data["pct_2026"]
    pct_diff = data["pct_diff"]
    fund_2025 = data["fund_2025"]
    fund_2026 = data["fund_2026"]

    pct_zmin = min(pct_2025.min(), pct_2026.min())
    pct_zmax = max(pct_2025.max(), pct_2026.max())

    fig_pct_2025 = make_map(
        study_df,
        pct_2025,
        "2025",
        "Scaled Percentage of People Served",
        pct_zmin,
        pct_zmax,
        colorscale=SOFT_BLUE_SCALE,
    )

    fig_pct_2026 = make_map(
        study_df,
        pct_2026,
        "2026",
        "Simulated Percentage of People Served",
        pct_zmin,
        pct_zmax,
        colorscale=SOFT_BLUE_SCALE,
    )

    fig_pct_diff = make_map(
        study_df,
        pct_diff,
        "2026 - 2025",
        "Difference in Percentage of People Served",
        -50,
        70,
        colorscale=SOFT_BLUE_SCALE,
    )

    fund_zmin = min(min(fund_2025), min(fund_2026))
    fund_zmax = max(max(fund_2025), max(fund_2026))

    fig_fund_2025 = make_map(
        study_df,
        fund_2025,
        "2025",
        "Scaled Funding",
        fund_zmin,
        fund_zmax,
        colorscale=SOFT_BLUE_SCALE,
    )

    fig_fund_2026 = make_map(
        study_df,
        fund_2026,
        "2026",
        "Simulated Funding",
        fund_zmin,
        fund_zmax,
        colorscale=SOFT_BLUE_SCALE,
    )

    return {
        "pct_2025": fig_pct_2025,
        "pct_2026": fig_pct_2026,
        "pct_diff": fig_pct_diff,
        "fund_2025": fig_fund_2025,
        "fund_2026": fig_fund_2026,
    }