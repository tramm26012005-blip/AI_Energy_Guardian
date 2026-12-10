import sqlite3
import os

db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "energy_guardian.db")
conn = sqlite3.connect(db_path)
c = conn.cursor()

c.execute("PRAGMA table_info(users)")
cols = [r[1] for r in c.fetchall()]
print("Current users cols:", cols)

if "failed_attempts" not in cols:
    c.execute("ALTER TABLE users ADD COLUMN failed_attempts INTEGER DEFAULT 0")
    print("Added failed_attempts to users")

if "last_failed_at" not in cols:
    c.execute("ALTER TABLE users ADD COLUMN last_failed_at TEXT DEFAULT ''")
    print("Added last_failed_at to users")

c.execute("PRAGMA table_info(audit_logs)")
log_cols = [r[1] for r in c.fetchall()]
print("Current audit_logs cols:", log_cols)

if "severity" not in log_cols:
    c.execute("ALTER TABLE audit_logs ADD COLUMN severity TEXT DEFAULT 'INFO'")
    print("Added severity to audit_logs")

if "ip_address" not in log_cols:
    c.execute("ALTER TABLE audit_logs ADD COLUMN ip_address TEXT DEFAULT '127.0.0.1'")
    print("Added ip_address to audit_logs")

conn.commit()
conn.close()
print("Migration completed successfully!")
