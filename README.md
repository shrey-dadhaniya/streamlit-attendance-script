# Attendance CSV Transformer

Streamlit app to normalize attendance reports.

## Run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Input format
- Name column: header `Name` (case-insensitive). If missing, the first column is used.
- Remaining columns: dates (e.g., 2025-12-01)
- Each date cell contains lines like:
  - Check-in - 10:02 AM
  - Check-out - 06:07 PM
  - Intervals - 00:00 hrs
  - Working hours - 08:04 hrs
  - Overall hours - 08:04 hrs

## UI features
- Upload multiple CSV files at once.
- Exclude names from the output using the multi-select filter.

## Output columns
Name, Date, Check-in, Check-out, Intervals, Working hours, Overall hours
