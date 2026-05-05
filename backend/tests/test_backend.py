import pytest
from pathlib import Path
import json
from scanner.normalizer import parse_nuclei, normalize_results
import sqlite3
import os

def test_parse_nuclei(tmp_path):
    # Create a dummy nuclei.json
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    nuclei_file = results_dir / "nuclei.json"
    
    mock_finding = {
        "info": {"name": "Test Finding", "severity": "high", "description": "desc", "remediation": "rem", "classification": {"cve-id": ["CVE-001"]}},
        "matched-at": "http://test.com",
        "request": "REQ",
        "response": "RES"
    }
    
    with open(nuclei_file, "w") as f:
        f.write(json.dumps(mock_finding) + "\n")
        
    findings = parse_nuclei(results_dir)
    assert len(findings) == 1
    assert findings[0]["title"] == "Test Finding"
    assert findings[0]["severity"] == "HIGH"
    assert findings[0]["cve_id"] == "CVE-001"

def test_db_initialization():
    DB_PATH = Path.home() / ".autostrike" / "autostrike.db"
    assert DB_PATH.exists()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='scans'")
    assert cursor.fetchone() is not None
    conn.close()
