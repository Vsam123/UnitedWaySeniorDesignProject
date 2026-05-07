# United Way Housing Stability Optimization Dashboard

Interactive housing stability allocation and optimization dashboard for scenario planning, equity analysis, and housing movement modeling across Metro Atlanta counties.

---

# Table of Contents

1. Overview  
2. Installation  
3. Running the Dashboard  
4. Dashboard Sections  
5. Scenario Controls  
6. Executive Summary  
7. Funding Allocation  
8. Equity and Service Coverage  
9. Need vs Housing Supply  
10. Household Movement  
11. Detailed Tables  
12. Export Results  
13. Save Current Scenario  
14. Scenario Comparison Lab  
15. Data Sources  
16. Optimization Methodology  
17. File Structure  
18. Assumptions and Limitations  
19. Intended Use  
20. Recommended Workflow  

---

# 1. Overview

The United Way Housing Stability Optimization Dashboard is an interactive decision-support tool designed to evaluate how housing assistance resources may be allocated across counties under different funding and housing capacity scenarios.

The dashboard combines:

- Housing need estimates
- Housing supply estimates
- Transportation modeling
- Cross-county movement logic
- Equity balancing
- Funding constraints
- Optimization algorithms

The dashboard allows users to:

- Modify funding scenarios
- Adjust housing capacity assumptions
- Exclude counties
- Compare optimization outcomes
- Evaluate equity impacts
- Analyze household movement flows
- Export results
- Save and compare multiple scenarios

---

# 2. Installation

## Clone Repository

```bash
cd <repository-name>
```

## Create Virtual Environment

```bash
python -m venv venv
```

## Activate Environment

### macOS / Linux

```bash
source venv/bin/activate
```

### Windows

```bash
venv\Scripts\activate
```

## Install Requirements

```bash
pip install -r requirements.txt
```

---

# 3. Running the Dashboard

Launch Streamlit:

```bash
streamlit run app.py
```

The dashboard will automatically open in the browser.

Typical local address:

```text
http://localhost:8501
```

---

# 4. Dashboard Sections

The dashboard contains the following major sections:

1. Scenario Controls
2. Executive Summary
3. Funding Allocation
4. Equity and Service Coverage
5. Need vs Housing Supply
6. Household Movement
7. Detailed Tables
8. Export Results
9. Save Current Scenario
10. Scenario Comparison Lab

---

# 5. Scenario Controls

The Scenario Controls panel allows users to define optimization assumptions before running the model.

---

## Budget

### Definition

Total funding available for allocation.

### Purpose

Controls the total amount of resources available for household placement and assistance.

### Interpretation

| Budget | Interpretation |
|---|---|
| $250,000 | Constrained funding scenario |
| $520,000 | Baseline scenario |
| $1,000,000 | Expanded funding scenario |

Higher budgets generally allow more households to be served.

---

## Global Capacity Multiplier

### Definition

Scales housing capacity across all counties.

### Interpretation

| Multiplier | Meaning |
|---|---|
| 1.00 | Baseline housing supply |
| 1.25 | 25% increase in housing capacity |
| 0.80 | 20% reduction in housing capacity |

### Use Cases

- Modeling shelter expansion
- Modeling housing shortages
- Testing emergency housing growth
- Evaluating development projects

---

## County-Specific Capacity Multipliers

### Definition

Overrides the global multiplier for selected counties.

### Example

| County | Multiplier |
|---|---|
| Fulton | 1.50 |
| Clayton | 0.75 |

### Interpretation

- Fulton housing capacity increases by 50%
- Clayton housing capacity decreases by 25%

### Use Cases

- New developments
- Shelter closures
- Pilot programs
- Local housing investments

---

## Exclude Counties from Funding

### Definition

Prevents selected counties from receiving direct funding allocation.

### Purpose

Used to evaluate:

- Alternative funding assumptions
- Policy restrictions
- Scenario stress testing

---

## Exclude Counties as Destinations

### Definition

Prevents households from being assigned to housing within selected counties.

### Purpose

Used to model:

- Housing unavailability
- Transportation restrictions
- Temporary closures
- Policy constraints

---

## Run Scenario

Runs the optimization model using current scenario assumptions.

Updates:

- Charts
- Tables
- Maps
- Movement flows
- Summary metrics

---

# 6. Executive Summary

Displays high-level optimization metrics.

---

## Best Alpha

### Definition

Equity weighting parameter selected by the optimization.

### Interpretation

Controls the balance between:

- Maximum impact
- Geographic equity

Higher alpha values prioritize fairness more heavily.

---

## Best Gini Coefficient

### Definition

Fairness metric measuring inequality of allocation across counties.

### Interpretation

| Value | Meaning |
|---|---|
| 0.0 | Perfect equality |
| Higher values | Greater inequality |

Lower values indicate more equitable distribution.

---

## Best Model Impact

### Definition

Total optimized households served.

### Purpose

Represents the estimated optimization impact under the current scenario.

---

## Current Budget

### Definition

Funding amount used in the active scenario.

---

# 7. Scenario Summary Table

| Metric | Definition |
|---|---|
| Current Impact | Baseline households served before optimization |
| Total Need | Estimated households requiring assistance |
| Total Housing | Total modeled housing capacity |
| Total Served by Gini Floor | Minimum equitable allocation threshold |
| Mean Cost per Family | Average modeled cost per household |
| Budget / Mean Cost | Approximate households supportable |
| Same-County Weight | Preference for within-county placement |
| Capacity Multiplier | Global housing scaling factor |
| County-Specific Capacity Multipliers | County overrides |
| Excluded from Funding | Counties removed from funding |
| Excluded as Destinations | Counties blocked from placement |

---

# 8. Funding Allocation

Displays optimized funding allocation by county.

---

## Chart Interpretation

- Larger bars indicate larger funding allocations.
- Allocation depends on:
  - Housing need
  - Housing supply
  - Equity constraints
  - Transportation costs
  - Optimization rules

---

# 9. Equity and Service Coverage

Evaluates county-level service fairness and coverage.

---

## Percent Need Covered by County

### Formula

```text
(actual_people_moved / county_need) * 100
```

### Interpretation

| Value | Meaning |
|---|---|
| Higher % | More county need covered |
| Lower % | Potential shortage or constraints |

---

## Gini Floor vs Actual People Moved

Compares:

- Minimum equitable allocation
- Actual optimized households served

Used to evaluate whether optimization exceeds minimum fairness thresholds.

---

## Map View 2026

Displays optimized percentage of need served under the current scenario.

---

## Map View 2025

Displays historical baseline service coverage.

---

## Difference Map

### Formula

```text
2026 Coverage - 2025 Coverage
```

### Interpretation

| Value | Meaning |
|---|---|
| Positive | Improved coverage |
| Negative | Reduced coverage |

---

# 10. Need vs Housing Supply

Compares:

- Estimated county housing need
- Available housing supply

---

## Interpretation

| Condition | Meaning |
|---|---|
| Need > Supply | Housing shortage |
| Supply > Need | Excess capacity |

Used to identify bottlenecks and shortages.

---

# 11. Household Movement

Displays how households are assigned between counties.

The movement model evaluates:

- Housing availability
- Transportation costs
- Same-county preference
- Optimization efficiency

---

## Movement Metrics

| Metric | Definition |
|---|---|
| Total Families Moved | Total optimized placements |
| Within-County | Placements within origin county |
| Cross-County | Placements into another county |
| Cross-County % | Percentage relocated |

---

## Sankey Flow Diagram

### Purpose

Visualizes movement flows between counties.

### Interpretation

- Left side = origin counties
- Right side = destination counties
- Wider flows = larger movement volumes

---

## Route Table Columns

| Column | Definition |
|---|---|
| route | Origin-to-destination path |
| families_moved | Number of households assigned |
| distance | Estimated travel distance |
| gamma | Transportation friction parameter |
| transportation_cost | Relative movement cost estimate |

---

# 12. Detailed Tables

---

## County Summary Table

| Column | Definition |
|---|---|
| county | County name |
| yi_funding | Optimized funding allocation |
| gini_people_floor | Minimum equitable allocation |
| actual_people_moved | Optimized households served |
| county_need | Estimated county need |
| housing_supply_base | Baseline housing supply |
| scenario_housing_supply | Adjusted housing supply |
| pct_need_served | Percentage of county need covered |

---

## Gini Floor Summary Table

Displays county-level equity floor calculations used by the optimization engine.

---

# 13. Export Results

Exports an Excel workbook containing:

- Scenario Summary
- County Summary
- Route Details
- Gini Floor Summary

---

# 14. Save Current Scenario

Allows users to save:

- Scenario assumptions
- Charts
- Maps
- Tables
- Movement outputs

for future comparison.

---

# 15. Scenario Comparison Lab

Allows side-by-side comparison of saved scenarios.

Users may compare:

- Funding allocation
- Equity outcomes
- Maps
- Household movement
- County-level metrics

---

# 16. Data Sources

The optimization model uses county-level and ZCTA-level datasets.

---

## Source Files

| File | Purpose |
|---|---|
| ZCTA_to_County_Model_T.csv | ZIP-to-county mapping |
| Subsidized_Housing_Availability_Clean.csv | Housing supply estimates |
| Model_T_Phase_II.xlsx | Optimization inputs |
| Transportation matrices | Movement cost estimation |

---

## Primary Data Categories

The model incorporates:

- Housing need estimates
- Subsidized housing inventory
- County-level demographic information
- Transportation distance estimates
- Geographic mapping data
- Equity allocation metrics

---

## Data Processing Workflow

1. Raw datasets imported
2. ZCTA values mapped to counties
3. Missing values cleaned
4. County-level aggregates generated
5. Transportation matrices calculated
6. Optimization inputs assembled

---

# 17. Optimization Methodology

The optimization engine seeks to:

1. Maximize households served
2. Maintain equity across counties
3. Respect housing capacity constraints
4. Limit excessive movement burden
5. Stay within funding limits

---

## Optimization Variables

| Variable | Definition |
|---|---|
| B | Budget |
| alpha | Equity weighting parameter |
| yi | County funding allocation |
| c_ij | Transportation cost matrix |
| M | Same-county preference weight |

---

## Equity Methodology

The model incorporates a Gini-based equity floor to reduce allocation imbalance across counties.

Purpose:

- Prevent extreme disparities
- Maintain regional fairness
- Balance optimization efficiency with equity

---

## Household Movement Logic

The model may assign households:

- Within their original county
- To neighboring counties
- To counties with excess housing supply

Movement depends on:

- Available capacity
- Transportation friction
- Optimization scoring
- Equity balancing

---

## Transportation Cost Modeling

Transportation costs are estimated using:

- County-to-county movement assumptions
- Relative travel burden
- Distance weighting
- Friction parameter gamma

Higher transportation costs reduce the likelihood of cross-county assignment.

---

# 18. File Structure

```text
project_root/
│
├── app.py
├── requirements.txt
├── README.md
│
├── data/
│   ├── ZCTA_to_County_Model_T.csv
│   ├── Subsidized_Housing_Availability_Clean.csv
│   ├── Model_T_Phase_II.xlsx
│
├── app/
│   ├── model_t_final.py
│   ├── charts.py
│   ├── maps.py
│   ├── formatters.py
```

---

# 19. Assumptions and Limitations

The model assumes:

- County-level aggregation is representative
- Housing supply remains static during scenario execution
- Transportation costs are approximated
- Need estimates remain fixed
- Placement capacity is immediately available

---

## Limitations

The tool does not model:

- Real-time housing market changes
- Dynamic population migration
- Individual household behavior
- Real-time shelter availability
- Operational implementation constraints

Outputs should be interpreted as planning scenarios rather than guaranteed forecasts.

---

# 20. Intended Use

This tool is intended for:

- Scenario analysis
- Strategic planning
- Funding allocation evaluation
- Equity analysis
- Regional housing policy discussion

The dashboard is not intended to replace operational housing placement systems or real-time case management processes.

---

# 21. Recommended Workflow

Recommended usage process:

1. Start with baseline assumptions
2. Run optimization
3. Review funding allocation
4. Review equity metrics
5. Analyze household movement
6. Modify scenario assumptions
7. Save scenarios
8. Compare alternatives
9. Export results

---

# 22. Example Scenario Workflow

## Baseline Scenario

- Budget = $520,000
- Capacity Multiplier = 1.00

## Expansion Scenario

- Budget = $750,000
- Fulton multiplier = 1.50
- Clayton multiplier = 1.25

## Restrictive Scenario

- Capacity Multiplier = 0.80
- Exclude selected destination counties

Compare outputs using:

- Percent need covered
- Cross-county movement
- Funding allocation
- Equity metrics

---

# 23. Interpretation Guidance

---

## High Cross-County Movement

May indicate:

- Housing shortages
- Uneven housing distribution
- Transportation dependency

---

## Low Percent Need Covered

May indicate:

- Insufficient funding
- Housing shortages
- Equity constraints
- Transportation limitations

---

## Large Funding Concentration

May indicate:

- High county need
- High housing efficiency
- Large population demand

---

## High Gini Coefficient

May indicate:

- Uneven service distribution
- Optimization prioritizing impact over equity

---

# 24. Exported Workbook Structure

| Sheet | Description |
|---|---|
| scenario_summary | High-level optimization metrics |
| county_summary | County-level outputs |
| route_details | Household movement routes |
| gini_floor_summary | Equity floor calculations |

---

# 25. Technical Notes

The dashboard uses:

- Streamlit
- Pandas
- Plotly
- Matplotlib
- OpenPyXL

Optimization logic is implemented within:

```text
app/model_t_final.py
```

---

# 26. Future Improvements

Potential future enhancements:

- Real-time data integration
- Dynamic housing inventory
- Transit-aware routing
- Shelter-level granularity
- Predictive demand modeling
- Multi-year forecasting
- Interactive geographic drilldowns

---

# 27. Maintenance Notes

Before publishing updated scenarios, maintainers should review:

- Source datasets
- Transportation assumptions
- Housing inventory updates
- County need estimates
- Equity weighting assumptions

---