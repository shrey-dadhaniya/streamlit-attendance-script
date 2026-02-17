import io
import re
from typing import Dict, List

import pandas as pd
import streamlit as st


KEY_MAP = {
    "checkin": "Check-in",
    "checkout": "Check-out",
    "intervals": "Intervals",
    "workinghours": "Working hours",
    "overallhours": "Overall hours",
}


def normalize_key(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.lower())


def parse_cell(cell: str) -> Dict[str, str]:
    """Parse a single attendance cell into a dict of fields."""
    result = {v: "" for v in KEY_MAP.values()}
    if not isinstance(cell, str):
        return result

    text = str(cell).strip()

    # Normalize line breaks and split.
    lines = [ln.strip() for ln in re.split(r"\r\n|\n|\r", text) if ln.strip()]
    if not lines:
        lines = [text]

    def apply_line(line: str) -> None:
        # Accept variants like "Check-in - 10:02 AM" or "Check in: 10:02 AM"
        # Use spaced dash to avoid splitting the hyphen inside "Check-in".
        match = re.match(r"^\s*(.+?)\s*(?::|\s+[-–—]\s+)\s*(.+)$", line)
        if not match:
            return
        key_raw, value = match.group(1).strip(), match.group(2).strip()
        key = KEY_MAP.get(normalize_key(key_raw))
        if key:
            result[key] = value

    for line in lines:
        apply_line(line)

    # If still empty, try finding key/value pairs in one long line.
    if not any(result.values()):
        key_pattern = r"(Check\s*-?\s*in|Check\s*-?\s*out|Intervals|Working\s*hours|Overall\s*hours)"
        for match in re.finditer(
            rf"{key_pattern}\s*(?::|\s+[-–—]\s+)\s*([^\r\n]+)",
            text,
            re.IGNORECASE,
        ):
            key_raw = match.group(1).strip()
            value = match.group(2).strip()
            key = KEY_MAP.get(normalize_key(key_raw))
            if key:
                result[key] = value
    return result


def detect_name_column(columns: List[str]) -> str:
    for col in columns:
        if str(col).strip().lower() == "name":
            return col
    return columns[0] if columns else ""


def transform(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(
            columns=[
                "Name",
                "Date",
                "Check-in",
                "Check-out",
                "Intervals",
                "Working hours",
                "Overall hours",
            ]
        )

    name_col = detect_name_column(list(df.columns))
    date_cols = [c for c in df.columns if c != name_col]

    rows: List[Dict[str, str]] = []
    for _, row in df.iterrows():
        name = row.get(name_col, "")
        if pd.isna(name):
            name = ""
        for date_col in date_cols:
            cell = row.get(date_col, "")
            if pd.isna(cell) or (isinstance(cell, str) and not cell.strip()):
                continue
            parsed = parse_cell(cell)
            rows.append(
                {
                    "Name": str(name).strip(),
                    "Date": str(date_col).strip(),
                    **parsed,
                }
            )

    return pd.DataFrame(
        rows,
        columns=[
            "Name",
            "Date",
            "Check-in",
            "Check-out",
            "Intervals",
            "Working hours",
            "Overall hours",
        ],
    )


st.set_page_config(page_title="Attendance CSV Transformer", page_icon="🗂️")

st.title("Attendance CSV Transformer")
st.write(
    "Upload the attendance CSV (Name column + date columns). "
    "This will produce a normalized CSV with one row per Name+Date."
)

uploaded_files = st.file_uploader(
    "Upload CSV files",
    type=["csv"],
    accept_multiple_files=True,
)

if uploaded_files:
    dfs: List[pd.DataFrame] = []
    for uploaded in uploaded_files:
        try:
            df = pd.read_csv(uploaded)
        except Exception:
            uploaded.seek(0)
            df = pd.read_csv(uploaded, encoding="utf-8", engine="python")
        dfs.append(df)

    df = pd.concat(dfs, ignore_index=True)

    st.subheader("Preview")
    st.dataframe(df.head(20))

    out_df = transform(df)

    st.subheader("Filter by Name")
    name_values = sorted(
        {n for n in out_df["Name"].dropna().astype(str).str.strip() if n}
    )
    filter_mode = st.radio(
        "Filter mode",
        options=["Exclude selected", "Include only selected"],
        index=0,
        horizontal=True,
    )
    selected_names = st.multiselect(
        "Select names",
        options=name_values,
        default=[],
    )
    if selected_names:
        if filter_mode == "Exclude selected":
            out_df = out_df[~out_df["Name"].isin(selected_names)]
        else:
            out_df = out_df[out_df["Name"].isin(selected_names)]

    st.subheader("Output Preview")
    st.dataframe(out_df.head(50))

    buf = io.StringIO()
    out_df.to_csv(buf, index=False)

    st.download_button(
        "Download normalized CSV",
        data=buf.getvalue(),
        file_name="attendance_normalized.csv",
        mime="text/csv",
    )
else:
    st.info("Upload a CSV to get started.")
