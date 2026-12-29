# Data Cleaning & Structural Validation System

A beginner-friendly Data Analyst portfolio project built with Python, Pandas, and Streamlit.

## Features
- Upload a CSV customer dataset
- Normalize column names and text whitespace
- Standardize email, phone, name, and city fields
- Convert age and purchase amount to numeric values
- Parse signup dates
- Remove exact duplicate rows and duplicate customer IDs (keeps first occurrence)
- Validate required columns, data formats, mandatory fields, uniqueness, and value ranges
- Export cleaned CSV, validation report CSV, and combined Excel workbook

## Setup
1. Install Python 3.10 or later.
2. Open a terminal in this project folder.
3. Optional: create a virtual environment with `py -m venv .venv`.
4. Install dependencies: `pip install -r requirements.txt`
5. Run: `streamlit run app.py`
6. Open the local URL shown in the terminal (usually http://localhost:8501).

## Test
Upload `sample_customer_data.csv` to see duplicate IDs, invalid emails, invalid phone numbers, missing values, invalid dates, and out-of-range values.

## Expected input schema
`customer_id, full_name, email, phone, age, city, signup_date, purchase_amount`

Column names are normalized automatically. Missing or invalid values are flagged rather than guessed. Correct business-critical fields only from a trusted source.

## Portfolio description
Built an interactive data quality application using Python, Pandas, and Streamlit to clean customer datasets, detect duplicates and missing values, standardize fields, validate schemas and business rules, and export cleaned data with a validation report.
