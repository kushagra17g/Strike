import json
from pathlib import Path
import sqlite3
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

DB_PATH = Path.home() / ".autostrike" / "autostrike.db"

def parse_nuclei(results_dir: Path):
    findings = []
    nuclei_file = results_dir / "nuclei.json"
    if nuclei_file.exists():
        with open(nuclei_file, 'r') as f:
            for line in f:
                if not line.strip(): continue
                try:
                    data = json.loads(line)
                    info = data.get("info", {})
                    findings.append({
                        "source_tool": "nuclei",
                        "severity": str(info.get("severity", "INFO")).upper(),
                        "title": info.get("name", "Nuclei Finding"),
                        "endpoint": data.get("matched-at", ""),
                        "description": info.get("description", ""),
                        "remediation": info.get("remediation", ""),
                        "proof_request": data.get("request", ""),
                        "proof_response": data.get("response", ""),
                        "cve_id": ",".join(info.get("classification", {}).get("cve-id", [])) if info.get("classification") else ""
                    })
                except Exception:
                    pass
    return findings

def parse_zap(results_dir: Path):
    findings = []
    zap_file = results_dir / "zap.json"
    if zap_file.exists():
        try:
            with open(zap_file, 'r') as f:
                data = json.load(f)
                for site in data.get("site", []):
                    site_name = site.get("@name", "")
                    for alert in site.get("alerts", []):
                        # ZAP puts URIs inside the 'instances' array
                        instances = alert.get("instances", [])
                        endpoint = instances[0].get("uri", site_name) if instances else site_name
                        
                        findings.append({
                            "source_tool": "zap",
                            "severity": str(alert.get("riskdesc", "INFO")).split(" ")[0].upper(),
                            "title": alert.get("alert", "ZAP Finding"),
                            "endpoint": endpoint,
                            "description": alert.get("desc", ""),
                            "remediation": alert.get("solution", ""),
                            "proof_request": alert.get("evidence", ""),
                            "proof_response": "",
                            "cve_id": ""
                        })
        except Exception as e:
            if 'logger' in globals():
                logger.error(f"Error parsing ZAP results: {e}")
            else:
                print(f"Error parsing ZAP results: {e}")
    return findings

def parse_nmap(results_dir: Path):
    findings = []
    nmap_file = results_dir / "nmap.xml"
    if nmap_file.exists():
        try:
            tree = ET.parse(nmap_file)
            root = tree.getroot()
            for host in root.findall("host"):
                addr_elem = host.find("address")
                addr = addr_elem.get("addr") if addr_elem is not None else "unknown"
                ports_elem = host.find("ports")
                if ports_elem is not None:
                    for port in ports_elem.findall("port"):
                        portid = port.get("portid")
                        state_elem = port.find("state")
                        state = state_elem.get("state") if state_elem is not None else "unknown"
                        service_elem = port.find("service")
                        service = service_elem.get("name", "unknown") if service_elem is not None else "unknown"
                        if state == "open":
                            findings.append({
                                "source_tool": "nmap",
                                "severity": "INFO",
                                "title": f"Open Port: {portid}/{service}",
                                "endpoint": f"{addr}:{portid}",
                                "description": f"Port {portid} is open and running {service}.",
                                "remediation": "Review if this port needs to be exposed.",
                                "proof_request": "",
                                "proof_response": "",
                                "cve_id": ""
                            })
        except Exception:
            pass
    return findings

def parse_httpx(results_dir: Path):
    findings = []
    httpx_file = results_dir / "httpx.txt"
    if httpx_file.exists():
        try:
            with open(httpx_file, 'r') as f:
                for line in f:
                    url = line.strip()
                    if url:
                        findings.append({
                            "source_tool": "httpx",
                            "severity": "INFO",
                            "title": "Live Host Discovered",
                            "endpoint": url,
                            "description": f"Target is live and responding at {url}.",
                            "remediation": "No action required.",
                            "proof_request": "",
                            "proof_response": "",
                            "cve_id": ""
                        })
        except Exception:
            pass
    return findings

def normalize_results(scan_id: str, results_dir: Path):
    raw_findings = []
    raw_findings.extend(parse_nuclei(results_dir))
    raw_findings.extend(parse_zap(results_dir))
    raw_findings.extend(parse_nmap(results_dir))
    raw_findings.extend(parse_httpx(results_dir))
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    now = datetime.utcnow().isoformat()
    
    # Avoid duplicates from multi-tool finds if necessary, but for now we aggregate
    for f in raw_findings:
        finding_id = str(uuid.uuid4())
        c.execute("""
            INSERT INTO findings 
            (finding_id, scan_id, source_tools, severity, title, endpoint, description, remediation, proof_request, proof_response, cve_id, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            finding_id, scan_id, json.dumps([f["source_tool"]]), f["severity"], f["title"], f["endpoint"],
            f["description"], f["remediation"], f["proof_request"], f["proof_response"], f["cve_id"], now
        ))
    
    conn.commit()
    conn.close()
