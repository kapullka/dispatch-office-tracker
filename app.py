import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO

DB_PATH = "database.db"

st.set_page_config(page_title="Dispatch Office Tracker", layout="wide")

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def load_employees(conn):
    return pd.read_sql("SELECT * FROM employees ORDER BY id", conn)

def load_weeks(conn):
    return pd.read_sql("SELECT * FROM weeks ORDER BY week_number", conn)

def load_profits(conn, week_id=None):
    q = """
    SELECT p.id, p.employee_id, e.name as employee, p.week_id, w.week_number, p.day, p.profit
    FROM profits p
    JOIN employees e ON e.id = p.employee_id
    JOIN weeks w ON w.id = p.week_id
    """
    if week_id:
        q += " WHERE p.week_id = ?"
        return pd.read_sql(q, conn, params=(week_id,))
    return pd.read_sql(q, conn)

def pivot_week(df):
    if df.empty:
        return df
    return df.pivot_table(index=["employee","employee_id"], columns="day", values="profit", aggfunc='sum').reset_index()

# Header and add employee section
st.title("📊 Dispatch Office — Profit Tracker (SQLite)")
st.markdown("Добавляйте сотрудников, редактируйте дневные значения и экспортируйте данные.")

conn = get_conn()

# Left column: Add employee
with st.sidebar:
    st.header("➕ Add / Remove Employee")
    with st.form("add_employee"):
        name = st.text_input("Dispatcher name")
        monthly = st.number_input("Monthly plan", min_value=0, value=0)
        per_day = st.number_input("Per day", min_value=0, value=0)
        weekly = st.number_input("Weekly plan", min_value=0, value=0)
        submitted = st.form_submit_button("Add Employee")
        if submitted and name.strip():
            cur = conn.cursor()
            cur.execute("INSERT INTO employees (name, monthly_plan, per_day, weekly_plan) VALUES (?, ?, ?, ?)", (name.strip(), monthly, per_day, weekly))
            conn.commit()
            # create profit rows for all weeks (5 weeks x 7 days)
            emp_id = cur.lastrowid
            weeks = cur.execute("SELECT id FROM weeks").fetchall()
            days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
            for w in weeks:
                for d in days:
                    cur.execute("INSERT INTO profits (employee_id, week_id, day, profit) VALUES (?, ?, ?, ?)", (emp_id, w[0], d, 0))
            conn.commit()
            st.success(f"Employee '{name}' added and rows created for all weeks.")

    # remove employee
    emps = load_employees(conn)
    remove = st.selectbox("Select employee to remove", [""] + emps['name'].tolist())
    if st.button("Remove selected"):
        if remove:
            cur = conn.cursor()
            # delete profits then employee
            emp_id = cur.execute("SELECT id FROM employees WHERE name = ?", (remove,)).fetchone()[0]
            cur.execute("DELETE FROM profits WHERE employee_id = ?", (emp_id,))
            cur.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
            conn.commit()
            st.success(f"Removed {remove}.")

st.write("---")

# Main: show tabs for each week
weeks = load_weeks(conn)
tabs = st.tabs([f"Week {int(w)}" for w in weeks['week_number']])

for idx, row in weeks.iterrows():
    week_id = int(row['id'])
    tab = tabs[idx]
    with tab:
        st.subheader(f"Week {int(row['week_number'])} — {row['start_date']} → {row['end_date']}")
        df = load_profits(conn, week_id=week_id)
        pivot = pivot_week(df)
        if pivot.empty:
            st.info("No data yet")
        else:
            # Show pivot table (employee rows, days as cols)
            st.dataframe(pivot.drop(columns=['employee_id']), use_container_width=True)

        st.markdown("#### Edit daily profits for an employee in this week")
        emps = pd.read_sql("SELECT id, name FROM employees ORDER BY name", conn)
        emp_choice = st.selectbox(f"Select employee — Week {int(row['week_number'])}", emps['name'].tolist(), key=f"emp_{week_id}")
        if emp_choice:
            emp_id = emps[emps['name'] == emp_choice]['id'].iloc[0]
            cur = conn.cursor()
            days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
            existing = {r[0]: r[1] for r in cur.execute("SELECT day, profit FROM profits WHERE employee_id = ? AND week_id = ?", (emp_id, week_id)).fetchall()}
            cols = st.columns(7)
            new_vals = {}
            for i,d in enumerate(days):
                with cols[i]:
                    v = st.number_input(d, value=int(existing.get(d,0)), key=f"{week_id}_{emp_id}_{d}")
                    new_vals[d] = int(v)
            if st.button(f"Save {emp_choice} — Week {int(row['week_number'])}", key=f"save_{week_id}_{emp_id}"):
                for d,v in new_vals.items():
                    cur.execute("UPDATE profits SET profit = ? WHERE employee_id = ? AND week_id = ? AND day = ?", (v, emp_id, week_id, d))
                conn.commit()
                st.success("Saved!")
                st.experimental_rerun()

        # Totals and summary for week
        summary = conn.execute("""
            SELECT e.name, SUM(p.profit) as total_week, e.weekly_plan, e.monthly_plan
            FROM profits p JOIN employees e ON e.id = p.employee_id
            WHERE p.week_id = ?
            GROUP BY e.id, e.name, e.weekly_plan, e.monthly_plan
            ORDER BY total_week DESC
        """, (week_id,)).fetchall()
        if summary:
            s_df = pd.DataFrame(summary, columns=['name','total_week','weekly_plan','monthly_plan'])
            s_df['diff_vs_plan'] = s_df['total_week'] - s_df['weekly_plan']
            st.markdown("**Week summary**")
            st.dataframe(s_df, use_container_width=True)

st.write("---")
# Export / download options
st.header("Export / Backup")
if st.button("Export DB as ZIP"):
    # create zip in memory
    import zipfile, io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.write(DB_PATH)
    buf.seek(0)
    st.download_button("Download DB ZIP", data=buf, file_name="database.zip")

# Download CSV of profits
if st.button("Download all profits CSV"):
    df_all = pd.read_sql("SELECT * FROM profits", conn)
    csv = df_all.to_csv(index=False).encode('utf-8')
    st.download_button("Download profits.csv", data=csv, file_name="profits.csv")

conn.close()