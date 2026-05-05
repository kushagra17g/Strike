# Master Product Requirements Document (PRD)

**Project Name:** AutoStrike (V1.0)
**Document Status:** Approved for Development
**Product Type:** Automated Web Application Penetration Testing Framework
**Last Updated:** March 2026

---

## ⚠️ Legal & Ethical Notice

AutoStrike is intended exclusively for **authorized penetration testing** on systems the operator has explicit written permission to test. Running this tool against systems without authorization is illegal under the Computer Fraud and Abuse Act (CFAA) and equivalent laws globally. No safeguards against misuse are built into the tool. The operator assumes full legal and ethical responsibility for all scans conducted.

---

## 1. Executive Summary

**Objective:** To build a 100% free, locally-hosted web application that automates the reconnaissance, discovery, and active scanning phases of a web penetration test.

**Value Proposition:** AutoStrike eliminates the tedious, manual execution of CLI security tools. By orchestrating an industry-standard FOSS (Free and Open Source Software) stack, it automates roughly **55% of standard pentest checklist items** (88 out of 161 standard tests). It then normalizes the chaotic output from these tools into a single, real-time interactive dashboard, allowing security engineers to focus exclusively on complex business logic and authorization flaws.

---

## 2. Target Audience

Solo penetration testers, bug bounty hunters, and internal security engineers.

**Primary Use Case:** A user inputs a target domain, starts the pipeline, monitors the scan in real-time via the browser, triages the deduplicated findings, and exports a clean PDF report.

---

## 3. System Architecture & Tech Stack

AutoStrike utilizes a decoupled architecture to ensure heavy scanning processes do not freeze the user interface.

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend UI | React.js + Tailwind CSS | Rendering the interactive dashboard, real-time progress bars, log terminal, and data tables |
| Backend API | Python 3 (FastAPI) | Serving the frontend, routing HTTP requests, and managing WebSocket connections for live logs |
| Scan Engine | Python subprocess & asyncio | Triggering the underlying security tools sequentially and in parallel |
| Data Normalizer | Python | Parsing XML/JSON/TXT outputs from tools into a unified `master_report.json` schema |
| Data Persistence | SQLite (via Python `sqlite3`) | Storing scan history, normalized findings, and run metadata locally |
| Development Environment | Google Antigravity IDE | Agent-driven code generation, multi-agent orchestration across frontend/backend workspaces, automated in-IDE browser testing of the dashboard UI |

---

## 4. The Security Toolchain (The Engine)

The backend must natively execute the following binaries installed on the host system. A **preflight health-check** is run on startup to verify all tools are available before any scan is initiated (see Section 5.6).

| Tool | Purpose |
|---|---|
| Subfinder | Subdomain discovery |
| httpx | Live host verification |
| Nmap | Port and service scanning |
| Katana | JavaScript and endpoint crawling/spidering |
| ffuf + SecLists | Directory and hidden file brute-forcing |
| Nuclei | Template-based CVE, misconfiguration, and default credential scanning |
| OWASP ZAP (Headless API) | Dynamic application security testing (DAST) for injection flaws (XSS, SQLi, etc.) |

---

## 5. Core Features & Specifications

### 5.1. Scan Orchestration Pipeline (Backend)

**Function:** A non-blocking asynchronous pipeline that runs the toolchain.

**Workflow:**

- **Phase 1 — Recon:** Run Subfinder → pipe live domains to httpx → run Nmap on live IPs.
- **Phase 2 — Discovery:** Run Katana to map the site → run ffuf on discovered directories.
- **Phase 3 — Active Scan:** Pass all discovered URLs to Nuclei and ZAP **concurrently**.

**Error Handling:** Must handle tool crashes gracefully. If any tool fails (e.g., ffuf crashes), the pipeline logs the error with `ERROR` severity to the WebSocket terminal and proceeds to the next phase without halting the run.

**Concurrency & Timeout Rules (Phase 3):**
- Nuclei and ZAP run in parallel using `asyncio.gather`.
- ZAP is assigned a hard timeout of **45 minutes** per scan. If exceeded, the process is killed, the partial results are collected, and an `ERROR` log is emitted.
- CPU/memory limits are not enforced in V1.0 but a note is logged if ZAP memory usage exceeds 2GB.

---

### 5.2. Data Normalization Engine (Backend)

**Function:** Unifies the disparate outputs of the toolchain into a single schema.

**Requirement:** Converts Nuclei JSON, ZAP JSON, and Nmap XML into a standardized JSON array (`master_report.json`).

**Unified Finding Schema:**
```json
{
  "finding_id": "uuid",
  "source_tools": ["nuclei", "zap"],
  "severity": "HIGH",
  "title": "Missing Content-Security-Policy Header",
  "endpoint": "https://target.com/login",
  "description": "...",
  "remediation": "...",
  "proof": {
    "request": "GET /login HTTP/1.1\nHost: target.com\n...",
    "response": "HTTP/1.1 200 OK\n..."
  },
  "cve_id": null,
  "timestamp": "2026-03-25T10:00:00Z"
}
```

**Deduplication Logic:** If multiple tools flag the exact same vulnerability on the exact same endpoint (e.g., both ZAP and Nuclei find a missing CSP header on `/login`), they are merged into a single finding. The `source_tools` array will reflect all tools that detected it.

---

### 5.3. Real-Time Telemetry & Live Logs (Frontend)

**Active Scan Monitor:** A dashboard view displayed while a scan is running, containing:

- **Dynamic Progress Bar:** A visual indicator of overall scan completion, weighted by pipeline phase (Phase 1: 20%, Phase 2: 35%, Phase 3: 45%).
- **Estimated Time of Completion (ETC):** A rolling calculation predicting when the scan will end, based on elapsed time and current phase progress.
- **Live WebSocket Terminal:** A styled, auto-scrolling terminal window that prints stdout and stderr logs from backend tools in real-time, color-coded by severity:

| Tag | Color |
|---|---|
| `INFO` | White/Grey |
| `WARN` | Yellow |
| `ERROR` | Red |
| `FINDING` | Green |

---

### 5.4. Vulnerability Triage Dashboard (Frontend)

**Function:** The primary workspace for reviewing normalized findings post-scan.

- **Metric Cards:** Visual counters for Critical, High, Medium, and Low severity vulnerabilities.
- **Interactive Data Table:** A searchable, sortable list of all findings. Defaults to sorting by highest severity. Columns: Severity, Title, Endpoint, Source Tools, Timestamp.
- **Deep-Dive Modal:** Clicking any finding opens a detailed view showing:
  - Vulnerability description
  - Remediation advice
  - Raw HTTP Request/Response proof-of-concept
  - Source tool(s) that identified the finding

---

### 5.5. Automated Reporting & Archive (Frontend)

- **Client-Side PDF Generation:** Uses `jspdf` to generate a professional report directly in the browser. Includes an executive summary chart and a full technical breakdown of findings.
- **Scan History:** A menu allowing users to load and review JSON reports from previously completed scans without re-running the engine. History is sourced from SQLite (see Section 5.7).

---

### 5.6. Preflight Health Check (Backend)

**Function:** On application startup (and optionally on-demand via the UI), the backend verifies all required tool binaries are installed and executable.

**Endpoint:** `GET /api/health`

**Behavior:**
- Checks for: `subfinder`, `httpx`, `nmap`, `katana`, `ffuf`, `nuclei`, `zap.sh` (or ZAP equivalent).
- Returns a JSON object with the status of each tool (`found` / `missing`) and the detected version.
- If any critical tool is missing, the `/api/scan/start` endpoint returns a `503` with a list of missing dependencies.
- The frontend displays a **pre-scan checklist modal** surfacing any missing tools with installation instructions.

---

### 5.7. Data Persistence (Backend)

**Storage Engine:** SQLite via Python's built-in `sqlite3` module. No external database server required.

**Database Location:** `~/.autostrike/autostrike.db` (auto-created on first run).

**Tables:**
- `scans` — Metadata per scan run: `scan_id`, `target`, `start_time`, `end_time`, `status`, `phase`.
- `findings` — All normalized findings linked to a `scan_id`.
- `scan_logs` — Raw log entries per scan (for replaying the terminal in history view).

---

## 6. API & Data Contracts

### HTTP Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Returns preflight tool-check status |
| `POST` | `/api/scan/start` | Starts a new scan pipeline |
| `GET` | `/api/scan/status` | Returns progress %, current phase, and ETC |
| `GET` | `/api/scan/results` | Returns deduplicated `master_report.json` |
| `GET` | `/api/scan/history` | Returns list of all past scan metadata |
| `GET` | `/api/scan/history/{scan_id}` | Returns full findings for a historical scan |

### POST /api/scan/start — Request Body
```json
{
  "target_url": "https://example.com",
  "scan_depth": "full",
  "enabled_phases": ["recon", "discovery", "active"]
}
```

### POST /api/scan/start — Response
```json
{
  "scan_id": "uuid",
  "status": "started",
  "message": "Pipeline initiated successfully"
}
```

**Error Codes:**
- `400` — Invalid or missing `target_url`
- `503` — One or more required tools are missing (see `/api/health`)
- `409` — A scan is already in progress

### WebSocket

| Channel | Description |
|---|---|
| `WS /ws/logs` | Streams live terminal logs (severity-tagged JSON) |

**Log Message Schema:**
```json
{
  "timestamp": "2026-03-25T10:05:00Z",
  "severity": "FINDING",
  "tool": "nuclei",
  "message": "[critical] CVE-2024-XXXX detected on /admin"
}
```

---

## 7. Development Environment — Google Antigravity IDE

AutoStrike will be developed using **Google Antigravity IDE**, leveraging its agent-first architecture for parallel development across the frontend and backend.

**Recommended Multi-Agent Setup (Manager View):**

| Agent | Workspace | Responsibility |
|---|---|---|
| Agent 1 | `/backend` | FastAPI server, scan pipeline, data normalizer, SQLite layer |
| Agent 2 | `/frontend` | React dashboard, WebSocket terminal, triage table, PDF export |
| Agent 3 | `/tests` | Integration tests, mock tool outputs, API contract validation |

**Key Antigravity Features in Use:**
- **Manager View:** Orchestrates all three agents simultaneously, with Agent 1 and Agent 2 running in parallel after the API contracts in Section 6 are locked.
- **Built-in Browser:** Agents can automatically launch the dashboard, interact with UI components, take screenshots, and verify WebSocket live-log rendering without leaving the IDE.
- **MCP Store:** Used to connect to the local SQLite database for validating scan history read/write during development.
- **Review-Driven Mode:** Recommended for Phase 3 (Active Scan agent tasks) to prevent the IDE agent from autonomously executing live security tool commands during development.

---

## 8. Out of Scope (V1.0)

To prevent feature creep, the following are explicitly excluded from this build:

- **Multi-user Authentication/Login** — This is a localhost tool for a single operator.
- **Distributed Cloud Scanning** — Scans execute from the local machine's IP, not distributed across cloud infrastructure.
- **Automated Exploitation** — The tool will identify and provide proof-of-concept for vulnerabilities but will not actively exploit them (e.g., it will flag SQLi but will not dump the database).
- **Resource Throttling Controls** — CPU/memory limits for spawned tools are not enforced in V1.0.
- **Custom Nuclei Template Management** — Users will rely on the default Nuclei community template library.

---

## 9. Open Issues & Decisions Required

| # | Issue | Owner | Status |
|---|---|---|---|
| 1 | Confirm ZAP version (stable vs. nightly) and headless API mode compatibility | Backend Lead | Open |
| 2 | Define SecLists wordlist selection strategy for ffuf (size vs. coverage tradeoff) | Backend Lead | Open |
| 3 | Decide PDF report template design (branding, colour scheme) | Frontend Lead | Open |
| 4 | Confirm SQLite is sufficient for history storage vs. flat JSON files | Architect | Open |

---

*Document Version: 1.1 — Updated to include Google Antigravity IDE integration, data persistence spec, preflight health check, API contracts, ZAP timeout handling, legal notice, and open issues tracker.*
