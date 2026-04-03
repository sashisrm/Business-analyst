"""
Data tools — reads CSV/Excel files and returns a structured summary
for the Data Analysis Agent to reason over.
"""

import json
from pathlib import Path

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False


def read_file_summary(file_path: str, max_rows: int = 500) -> dict:
    """
    Read a CSV or Excel file and return a summary dict containing:
    - shape, columns, dtypes, sample rows, basic stats
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if not PANDAS_AVAILABLE:
        return {"error": "pandas not installed", "file": path.name}

    try:
        if suffix == ".csv":
            df = pd.read_csv(file_path, nrows=max_rows)
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(file_path, nrows=max_rows)
        else:
            return {"error": f"Unsupported file type: {suffix}"}
    except Exception as e:
        return {"error": str(e)}

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    stats = {}
    if numeric_cols:
        desc = df[numeric_cols].describe().round(2)
        stats = desc.to_dict()

    # Value counts for low-cardinality string columns
    categorical_summary = {}
    for col in df.select_dtypes(include="object").columns:
        n_unique = df[col].nunique()
        if n_unique <= 20:
            categorical_summary[col] = df[col].value_counts().head(10).to_dict()

    return {
        "file": path.name,
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "sample": df.head(5).fillna("").to_dict(orient="records"),
        "stats": stats,
        "categorical_summary": categorical_summary,
        "missing_values": df.isnull().sum().to_dict(),
    }


def summary_to_context(summary: dict) -> str:
    """Convert a file summary dict to a readable string for the agent."""
    if "error" in summary:
        return f"Error reading file: {summary['error']}"

    lines = [
        f"## Uploaded Dataset: {summary['file']}",
        f"- **Rows:** {summary['rows']}",
        f"- **Columns ({len(summary['columns'])}):** {', '.join(summary['columns'])}",
        "",
        "### Column Types",
    ]
    for col, dtype in summary["dtypes"].items():
        lines.append(f"- `{col}`: {dtype}")

    if summary.get("stats"):
        lines += ["", "### Numeric Statistics"]
        lines.append("```")
        lines.append(json.dumps(summary["stats"], indent=2))
        lines.append("```")

    if summary.get("categorical_summary"):
        lines += ["", "### Categorical Columns (top values)"]
        for col, counts in summary["categorical_summary"].items():
            top = ", ".join(f"{k}: {v}" for k, v in list(counts.items())[:5])
            lines.append(f"- **{col}:** {top}")

    if summary.get("missing_values"):
        missing = {k: v for k, v in summary["missing_values"].items() if v > 0}
        if missing:
            lines += ["", "### Missing Values"]
            for col, count in missing.items():
                lines.append(f"- `{col}`: {count} missing")

    lines += ["", "### Sample Rows (first 5)"]
    lines.append("```json")
    lines.append(json.dumps(summary["sample"], indent=2))
    lines.append("```")

    return "\n".join(lines)
