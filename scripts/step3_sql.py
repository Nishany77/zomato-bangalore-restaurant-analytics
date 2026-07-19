# ============================================================
# STEP 3: Run every query in queries.sql with DuckDB and print
# the results, so the SQL answers can be checked against Python.
# ============================================================
import duckdb

with open(r"D:\Desktop\zomato_project\queries.sql", encoding="utf-8") as f:
    sql = f.read()

con = duckdb.connect()
# split the file into individual statements on ';'
for i, stmt in enumerate([s.strip() for s in sql.split(";") if s.strip()]):
    header = [l for l in stmt.splitlines() if l.strip().startswith("--")]
    title = header[0].lstrip("- ").strip() if header else f"Statement {i}"
    try:
        res = con.execute(stmt)
        if stmt.upper().lstrip("- \n").startswith("CREATE") or "CREATE OR REPLACE" in stmt.upper():
            print(f"\n[{title}] -> table created")
        else:
            print(f"\n===== {title} =====")
            print(res.df().to_string(index=False))
    except Exception as e:
        print(f"\n[{title}] ERROR: {e}")
