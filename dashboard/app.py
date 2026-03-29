from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Virginia Food Inspection Risk Explorer",
    page_icon=":bar_chart:",
    layout="wide",
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_CANDIDATES = [
    PROJECT_ROOT / "data" / "processed" / "va_food_inspections.parquet",
    PROJECT_ROOT / "cleaned_inspections.parquet",
]

COLOR_SCALE = {
    "Priority": "#d95f02",
    "Priority Foundation": "#1b9e77",
    "Core": "#7570b3",
}


def resolve_data_path() -> Path:
    for candidate in DATA_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No processed parquet file found for the dashboard.")


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    df = pd.read_parquet(resolve_data_path())
    df["InspectionDate"] = pd.to_datetime(df["InspectionDate"], errors="coerce")
    df["Year"] = df["InspectionDate"].dt.year

    for column in ["healthDistrict", "permitType", "status", "purpose", "class", "violationType"]:
        if column in df.columns:
            df[column] = df[column].astype("string").str.strip()
            df.loc[df[column].isin(["", "nan", "None", "<NA>"]), column] = pd.NA

    df["class"] = df["class"].replace({"Priority ": "Priority", "Priority  ": "Priority"})
    df["Zip"] = (
        df.get("Zip", pd.Series(index=df.index, dtype="string"))
        .astype("string")
        .str.extract(r"(\d{5})", expand=False)
    )
    df["facilityRiskRating"] = pd.to_numeric(df.get("facilityRiskRating"), errors="coerce")
    if "isRepeat" in df.columns:
        df["isRepeat"] = df["isRepeat"].fillna(False).astype(bool)
    else:
        df["isRepeat"] = df["violationType"].fillna("").str.contains("Repeat", case=False, na=False)
    if "isCorrected" in df.columns:
        df["isCorrected"] = df["isCorrected"].fillna(False).astype(bool)
    else:
        df["isCorrected"] = df["violationType"].fillna("").str.contains("COS", case=False, na=False)
    df["isPriority"] = df["class"].eq("Priority")
    return df


def pct(value: float) -> str:
    return f"{value:.1%}"


def percent_axis(fig, column: str, title: str) -> None:
    fig.update_layout(yaxis_tickformat=".0%", yaxis_title=title)


def build_sidebar(df: pd.DataFrame) -> dict[str, object]:
    st.sidebar.header("Filter the analysis")
    years = sorted(df["Year"].dropna().unique().tolist())
    districts = sorted(df["healthDistrict"].dropna().unique().tolist())
    permit_types = (
        df["permitType"]
        .value_counts()
        .head(12)
        .index
        .tolist()
    )
    classes = [item for item in ["Priority", "Priority Foundation", "Core"] if item in df["class"].dropna().unique()]
    purposes = sorted(df["purpose"].dropna().unique().tolist())

    year_range = st.sidebar.slider(
        "Year range",
        min_value=int(min(years)),
        max_value=int(max(years)),
        value=(int(min(years)), int(max(years))),
    )
    selected_districts = st.sidebar.multiselect("Health district", districts)
    selected_types = st.sidebar.multiselect(
        "Facility type",
        permit_types,
        help="Starts with the 12 most common facility types to keep the filter practical.",
    )
    selected_classes = st.sidebar.multiselect("Violation class", classes)
    selected_purposes = st.sidebar.multiselect("Inspection purpose", purposes)
    risk_range = st.sidebar.slider("Facility risk rating", 1.0, 4.0, (1.0, 4.0), step=1.0)
    only_permitted = st.sidebar.checkbox("Currently permitted only", value=True)
    facility_search = st.sidebar.text_input("Facility name contains")

    st.sidebar.caption(
        "Note: this project analyzes recorded violation rows, not a complete census of all inspections."
    )

    return {
        "year_range": year_range,
        "districts": selected_districts,
        "permit_types": selected_types,
        "classes": selected_classes,
        "purposes": selected_purposes,
        "risk_range": risk_range,
        "only_permitted": only_permitted,
        "facility_search": facility_search,
    }


def apply_filters(df: pd.DataFrame, filters: dict[str, object]) -> pd.DataFrame:
    filtered = df.copy()
    year_start, year_end = filters["year_range"]
    filtered = filtered[filtered["Year"].between(year_start, year_end)]

    if filters["districts"]:
        filtered = filtered[filtered["healthDistrict"].isin(filters["districts"])]
    if filters["permit_types"]:
        filtered = filtered[filtered["permitType"].isin(filters["permit_types"])]
    if filters["classes"]:
        filtered = filtered[filtered["class"].isin(filters["classes"])]
    if filters["purposes"]:
        filtered = filtered[filtered["purpose"].isin(filters["purposes"])]

    risk_low, risk_high = filters["risk_range"]
    filtered = filtered[
        filtered["facilityRiskRating"].isna()
        | filtered["facilityRiskRating"].between(risk_low, risk_high)
    ]

    if filters["only_permitted"]:
        filtered = filtered[filtered["status"].fillna("").str.lower() == "permitted"]

    facility_search = filters["facility_search"]
    if facility_search:
        filtered = filtered[
            filtered["permitName"].fillna("").str.contains(facility_search, case=False, na=False)
        ]

    return filtered


def district_profile(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("healthDistrict")
        .agg(
            violation_records=("permitNumber", "size"),
            facilities=("permitNumber", "nunique"),
            priority_share=("class", lambda s: (s == "Priority").mean()),
            repeat_share=("isRepeat", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .assign(records_per_facility=lambda d: d["violation_records"] / d["facilities"])
        .query("facilities >= 50")
        .sort_values("records_per_facility", ascending=False)
        .reset_index()
    )


def facility_profile(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("permitType")
        .agg(
            violation_records=("permitNumber", "size"),
            facilities=("permitNumber", "nunique"),
            priority_share=("class", lambda s: (s == "Priority").mean()),
            repeat_share=("isRepeat", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .assign(records_per_facility=lambda d: d["violation_records"] / d["facilities"])
        .query("violation_records >= 500")
        .sort_values("priority_share", ascending=False)
        .reset_index()
    )


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.set_index("InspectionDate")
        .resample("M")
        .agg(
            violation_records=("permitNumber", "size"),
            priority_share=("isPriority", "mean"),
            corrected_share=("isCorrected", "mean"),
        )
        .reset_index()
    )


def repeat_leaderboard(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby(["permitName", "healthDistrict", "permitType"], dropna=False)
        .agg(
            violation_records=("permitNumber", "size"),
            repeat_violations=("isRepeat", "sum"),
            priority_violations=("isPriority", "sum"),
            corrected_onsite=("isCorrected", "sum"),
        )
        .query("violation_records >= 15")
        .sort_values(["repeat_violations", "violation_records"], ascending=False)
        .head(20)
        .reset_index()
    )


def kpi_row(df: pd.DataFrame) -> None:
    total_records = len(df)
    total_facilities = int(df["permitNumber"].nunique())
    priority_share = float(df["isPriority"].mean())
    repeat_share = float(df["isRepeat"].mean())
    corrected_share = float(df["isCorrected"].mean())

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Violation records", f"{total_records:,}")
    col2.metric("Facilities represented", f"{total_facilities:,}")
    col3.metric("Priority share", pct(priority_share))
    col4.metric("Repeat-coded share", pct(repeat_share))
    col5.metric("Corrected on site", pct(corrected_share))


def overview_tab(df: pd.DataFrame) -> None:
    kpi_row(df)
    trend = monthly_trend(df)
    district = district_profile(df)

    left, right = st.columns([1.4, 1])
    with left:
        fig = px.line(
            trend,
            x="InspectionDate",
            y="violation_records",
            title="Monthly recorded violation volume",
            markers=True,
        )
        fig.update_layout(height=360, xaxis_title="", yaxis_title="Violation records")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        class_mix = (
            df["class"]
            .value_counts(dropna=False)
            .rename_axis("class")
            .reset_index(name="records")
        )
        class_mix = class_mix[class_mix["class"].notna()]
        fig = px.bar(
            class_mix,
            x="class",
            y="records",
            color="class",
            color_discrete_map=COLOR_SCALE,
            title="Violation mix by class",
        )
        fig.update_layout(height=360, showlegend=False, xaxis_title="", yaxis_title="Records")
        st.plotly_chart(fig, use_container_width=True)

    if not district.empty:
        lead = district.iloc[0]
        st.info(
            f"{lead['healthDistrict']} currently shows the highest observed burden in the filtered view "
            f"at {lead['records_per_facility']:.1f} violation records per facility. This is a burden indicator, "
            "not a causal explanation."
        )


def geography_tab(df: pd.DataFrame) -> None:
    district = district_profile(df)
    if district.empty:
        st.warning("Not enough district coverage remains after filtering to compare geographies.")
        return

    left, right = st.columns(2)
    with left:
        burden = district.head(12).sort_values("records_per_facility")
        fig = px.bar(
            burden,
            x="records_per_facility",
            y="healthDistrict",
            orientation="h",
            title="Highest violation burden per facility",
            labels={"records_per_facility": "Violation records per facility", "healthDistrict": ""},
        )
        fig.update_layout(height=440)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        severity = district.sort_values("priority_share", ascending=False).head(12).sort_values("priority_share")
        fig = px.bar(
            severity,
            x="priority_share",
            y="healthDistrict",
            orientation="h",
            title="Highest Priority-share districts",
            labels={"priority_share": "Priority share", "healthDistrict": ""},
        )
        percent_axis(fig, "priority_share", "Priority share")
        fig.update_layout(height=440)
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        district[[
            "healthDistrict",
            "violation_records",
            "facilities",
            "records_per_facility",
            "priority_share",
            "repeat_share",
            "corrected_share",
        ]],
        use_container_width=True,
        hide_index=True,
    )


def facility_tab(df: pd.DataFrame) -> None:
    facility = facility_profile(df)
    if facility.empty:
        st.warning("Not enough facility-type volume remains after filtering for a stable comparison.")
        return

    fig = px.scatter(
        facility,
        x="records_per_facility",
        y="priority_share",
        size="violation_records",
        color="repeat_share",
        hover_name="permitType",
        title="Facility types: burden vs severity",
        labels={
            "records_per_facility": "Violation records per facility",
            "priority_share": "Priority share",
            "repeat_share": "Repeat-coded share",
        },
        color_continuous_scale="Sunsetdark",
    )
    fig.update_layout(height=460)
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        facility[[
            "permitType",
            "violation_records",
            "facilities",
            "records_per_facility",
            "priority_share",
            "repeat_share",
            "corrected_share",
        ]],
        use_container_width=True,
        hide_index=True,
    )


def repeat_tab(df: pd.DataFrame) -> None:
    leaderboard = repeat_leaderboard(df)
    district = district_profile(df)

    left, right = st.columns([1.1, 1])
    with left:
        if not leaderboard.empty:
            chart_data = leaderboard.head(12).sort_values("repeat_violations")
            fig = px.bar(
                chart_data,
                x="repeat_violations",
                y="permitName",
                orientation="h",
                color="priority_violations",
                title="Facilities with the most repeat-coded violations",
                labels={"permitName": "", "repeat_violations": "Repeat-coded violations"},
                color_continuous_scale="OrRd",
            )
            fig.update_layout(height=460)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No facility repeat leaderboard is available for the current filter set.")

    with right:
        fig = px.scatter(
            district,
            x="repeat_share",
            y="corrected_share",
            size="violation_records",
            color="priority_share",
            hover_name="healthDistrict",
            title="District repeat vs correction profile",
            labels={
                "repeat_share": "Repeat-coded share",
                "corrected_share": "Corrected-on-site share",
                "priority_share": "Priority share",
            },
            color_continuous_scale="Tealgrn",
        )
        fig.update_layout(height=460)
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

    st.dataframe(leaderboard, use_container_width=True, hide_index=True)


def data_explorer_tab(df: pd.DataFrame) -> None:
    st.markdown(
        """
        **How to read this project**

        - Each row is a reported violation record, not a complete inspection scorecard.
        - District and facility comparisons are descriptive and should not be treated as causal.
        - 2025 is year-to-date, so annual comparisons should be interpreted carefully.
        """
    )

    st.download_button(
        "Download filtered records as CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="va_food_inspection_filtered_records.csv",
        mime="text/csv",
    )
    st.dataframe(df, use_container_width=True, hide_index=True)


def main() -> None:
    df = load_data()

    st.title("Virginia Food Inspection Risk Explorer")
    st.caption(
        "A portfolio case study on where recorded food-safety violation burden, severity, and repeat issues appear most concentrated across Virginia."
    )
    st.markdown(
        """
        This dashboard is the presentation layer for the broader analytics project. It focuses on three practical questions:
        where violation burden is heaviest, which facility types show a harsher severity mix, and where repeat issues persist.
        """
    )

    filters = build_sidebar(df)
    filtered = apply_filters(df, filters)

    if filtered.empty:
        st.warning("No records match the current filters. Adjust the sidebar to continue.")
        return

    tabs = st.tabs(
        [
            "Overview",
            "Geography",
            "Facility Types",
            "Repeat & Correction",
            "Data Explorer",
        ]
    )

    with tabs[0]:
        overview_tab(filtered)
    with tabs[1]:
        geography_tab(filtered)
    with tabs[2]:
        facility_tab(filtered)
    with tabs[3]:
        repeat_tab(filtered)
    with tabs[4]:
        data_explorer_tab(filtered)


if __name__ == "__main__":
    main()
