import re
from io import BytesIO

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Data Quality Studio", page_icon="🧹", layout="wide")
st.title("🧹 Data Cleaning & Structural Validation System")
st.caption("Upload a CSV, clean common data-quality issues, validate its structure, and export the results.")

SCHEMA = {
    "customer_id": "string", "full_name": "string", "email": "email",
    "phone": "phone", "age": "integer", "city": "string",
    "signup_date": "date", "purchase_amount": "numeric",
}

def normalize_columns(df):
    out = df.copy()
    out.columns = [re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") for c in out.columns]
    return out

def clean_data(df):
    out = normalize_columns(df)
    actions = []
    for col in out.select_dtypes(include=["object", "string"]).columns:
        out[col] = out[col].astype("string").str.strip().str.replace(r"\\s+", " ", regex=True)
        out[col] = out[col].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "NULL": pd.NA})
    if "email" in out:
        out["email"] = out["email"].astype("string").str.lower()
        actions.append("Trimmed and lowercased email addresses")
    for col in ["full_name", "city"]:
        if col in out:
            out[col] = out[col].astype("string").str.title()
            actions.append(f"Standardized {col} capitalization")
    if "phone" in out:
        out["phone"] = out["phone"].astype("string").str.replace(r"\\D", "", regex=True).replace("", pd.NA)
        actions.append("Kept digits only in phone values")
    for col in ["age", "purchase_amount"]:
        if col in out:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    if "age" in out:
        out["age"] = out["age"].round().astype("Int64")
    if "signup_date" in out:
        out["signup_date"] = pd.to_datetime(out["signup_date"], errors="coerce", dayfirst=True)
        actions.append("Parsed signup dates; invalid dates flagged as missing")
    before = len(out)
    out = out.drop_duplicates()
    actions.append(f"Removed {before-len(out)} exact duplicate row(s)")
    if "customer_id" in out:
        before = len(out)
        out = out.drop_duplicates(subset=["customer_id"], keep="first")
        actions.append(f"Removed {before-len(out)} duplicate customer ID row(s), keeping first")
    return out, actions

def validate(df):
    rows = []
    for col, expected in SCHEMA.items():
        if col not in df:
            rows.append([col, expected, "Missing required column", "FAIL", "Add the required column"])
            continue
        s = df[col]
        invalid = 0
        detail = "Column exists"
        if expected == "email":
            invalid = int((s.notna() & ~s.astype("string").str.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$", na=False)).sum())
            detail = f"{invalid} invalid email(s)"
        elif expected == "phone":
            invalid = int((s.notna() & ~s.astype("string").str.match(r"^\\d{10}$", na=False)).sum())
            detail = f"{invalid} phone value(s) not exactly 10 digits"
        elif expected == "integer":
            n = pd.to_numeric(s, errors="coerce")
            invalid = int((s.notna() & (n.isna() | (n % 1 != 0) | (n < 0) | (n > 120))).sum())
            detail = f"{invalid} invalid age(s); expected integer 0–120"
        elif expected == "numeric":
            n = pd.to_numeric(s, errors="coerce")
            invalid = int((s.notna() & (n.isna() | (n < 0))).sum())
            detail = f"{invalid} invalid amount(s); expected non-negative"
        elif expected == "date":
            invalid = int((s.notna() & pd.to_datetime(s, errors="coerce").isna()).sum())
            detail = f"{invalid} invalid date(s)"
        rows.append([col, expected, detail, "PASS" if invalid == 0 else "FAIL",
                     "No action required" if invalid == 0 else "Review invalid values"])
    for col in sorted(set(df.columns) - set(SCHEMA)):
        rows.append([col, "Not specified", "Unexpected column", "WARN", "Confirm whether it is needed"])
    for col in ["customer_id", "full_name", "email"]:
        if col in df:
            missing = int(df[col].isna().sum())
            rows.append([col, "Mandatory field", f"{missing} missing value(s)",
                         "PASS" if missing == 0 else "FAIL", "Investigate missing values"])
    if "customer_id" in df:
        dup = int(df["customer_id"].duplicated(keep=False).sum())
        rows.append(["customer_id", "Unique", f"{dup} row(s) in duplicate IDs",
                     "PASS" if dup == 0 else "FAIL", "Investigate duplicate identifiers"])
    return pd.DataFrame(rows, columns=["Field", "Expected structure", "Result", "Status", "Recommendation"])

uploaded = st.file_uploader("Upload your customer CSV file", type=["csv"])
if uploaded:
    try:
        original = pd.read_csv(uploaded, dtype={"Customer ID": "string", "customer_id": "string", "Phone": "string", "phone": "string"})
        cleaned, actions = clean_data(original)
        report = validate(cleaned)
        st.subheader("Original dataset")
        a, b, c = st.columns(3)
        a.metric("Original rows", len(original))
        b.metric("Columns", len(original.columns))
        c.metric("Missing cells", int(original.isna().sum().sum()))
        st.dataframe(original.head(100), use_container_width=True)

        st.subheader("Cleaning summary")
        for action in actions:
            st.write("• " + action)
        x, y, z = st.columns(3)
        x.metric("Rows after cleaning", len(cleaned))
        y.metric("Rows removed", len(original)-len(cleaned))
        z.metric("Missing cells after cleaning", int(cleaned.isna().sum().sum()))

        st.subheader("Structural validation report")
        st.dataframe(report, use_container_width=True)
        p, f, w = st.columns(3)
        p.metric("Passed checks", int((report.Status == "PASS").sum()))
        f.metric("Failed checks", int((report.Status == "FAIL").sum()))
        w.metric("Warnings", int((report.Status == "WARN").sum()))

        st.subheader("Cleaned dataset")
        st.dataframe(cleaned.head(100), use_container_width=True)
        st.download_button("Download cleaned CSV", cleaned.to_csv(index=False).encode("utf-8"),
                           "cleaned_dataset.csv", "text/csv")
        st.download_button("Download validation report", report.to_csv(index=False).encode("utf-8"),
                           "validation_report.csv", "text/csv")
        buf = BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            cleaned.to_excel(writer, index=False, sheet_name="Cleaned_Data")
            report.to_excel(writer, index=False, sheet_name="Validation_Report")
        st.download_button("Download complete Excel report", buf.getvalue(),
                           "data_quality_report.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as exc:
        st.error(f"Could not process this file: {exc}")
else:
    st.info("Upload a CSV to begin, or use the included sample_customer_data.csv.")
    st.write("Expected columns: " + ", ".join(SCHEMA))
    st.caption("The app flags missing or invalid values rather than inventing customer information.")
