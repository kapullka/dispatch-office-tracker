
# Dispatch Office Tracker (Streamlit + SQLite)

This project is a simple web app to track daily profits per dispatcher across 5 weeks.
It uses SQLite as storage and Streamlit for the web UI.

## Files
- `database.db` - SQLite database with sample data (employees, weeks, profits)
- `app.py` - Streamlit application
- `requirements.txt` - Python packages required

## How to run locally
1. Clone files or download the zip.
2. Create virtualenv and install requirements:
   ```bash
   python -m venv venv
   source venv/bin/activate   # or venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   streamlit run app.py
   ```
4. The app will open in your browser (http://localhost:8501).

## Features
- Add employee (automatically creates profit rows for all 5 weeks × 7 days)
- Remove employee (removes related profit rows)
- For each week: view pivoted table and edit daily profits per employee
- Export DB and CSV

If you want, I can adapt the layout or add an "Excel-like" export per week.
