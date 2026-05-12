import sqlite3, os
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db_path = os.path.join(base, "data", "novel_writer.db")
print(f"DB path: {db_path}")
print(f"Exists: {os.path.exists(db_path)}")
c = sqlite3.connect(db_path)
try:
    c.execute("ALTER TABLE characters ADD COLUMN status TEXT DEFAULT '存活'")
    c.commit()
    print("OK: status column added")
except sqlite3.OperationalError as e:
    if "duplicate" in str(e).lower():
        print("SKIP: column already exists")
    else:
        print(f"ERROR: {e}")
c.close()