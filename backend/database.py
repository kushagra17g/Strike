import sqlite3
from pathlib import Path

# Database Location: ~/.autostrike/autostrike.db
DB_DIR = Path.home() / ".autostrike"
DB_PATH = DB_DIR / "autostrike.db"

def init_db():
    if not DB_DIR.exists():
        DB_DIR.mkdir(parents=True)
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Scans table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scans (
            scan_id TEXT PRIMARY KEY,
            target TEXT,
            start_time TEXT,
            end_time TEXT,
            status TEXT,
            phase TEXT
        )
    ''')
    
    # Findings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS findings (
            finding_id TEXT PRIMARY KEY,
            scan_id TEXT,
            source_tools TEXT,
            severity TEXT,
            title TEXT,
            endpoint TEXT,
            description TEXT,
            remediation TEXT,
            proof_request TEXT,
            proof_response TEXT,
            cve_id TEXT,
            timestamp TEXT,
            FOREIGN KEY(scan_id) REFERENCES scans(scan_id)
        )
    ''')
    
    # Scan Logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS scan_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id TEXT,
            timestamp TEXT,
            severity TEXT,
            tool TEXT,
            message TEXT,
            FOREIGN KEY(scan_id) REFERENCES scans(scan_id)
        )
    ''')
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
