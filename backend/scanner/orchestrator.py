import asyncio
import asyncio.subprocess
import os
import json
import logging
import uuid
import re
from urllib.parse import urlparse
from datetime import datetime
from database import init_db
import sqlite3
from pathlib import Path
from typing import Optional, Dict, List
from scanner.health import find_tool, REQUIRED_TOOLS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_PATH = Path.home() / ".autostrike" / "autostrike.db"

class ScanPipeline:
    def __init__(self, target: str, scan_depth: str = "full"):
        self.target_url = target
        # Sanitize target for domain-only tools
        parsed = urlparse(target)
        self.target = parsed.netloc if parsed.netloc else target
        # Remove version/path parts if any
        self.target = self.target.split(':')[0]
        
        self.scan_id = str(uuid.uuid4())
        self.scan_depth = scan_depth
        self.results_dir = Path.home() / ".autostrike" / "results" / self.scan_id
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        # Resolve absolute tool paths
        self.paths = {tool: find_tool(tool) for tool in REQUIRED_TOOLS}
        
    def _update_scan_status(self, status: str, phase: str):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        now = datetime.utcnow().isoformat()
        if status == "started":
            c.execute("INSERT INTO scans (scan_id, target, start_time, end_time, status, phase) VALUES (?, ?, ?, ?, ?, ?)",
                      (self.scan_id, self.target, now, None, status, phase))
        elif status == "completed" or status == "failed":
            c.execute("UPDATE scans SET status=?, phase=?, end_time=? WHERE scan_id=?", (status, phase, now, self.scan_id))
        else:
            c.execute("UPDATE scans SET phase=? WHERE scan_id=?", (phase, self.scan_id))
        conn.commit()
        conn.close()

    async def _emit_log(self, tool: str, severity: str, message: str):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        now = datetime.utcnow().isoformat()
        c.execute("INSERT INTO scan_logs (scan_id, timestamp, severity, tool, message) VALUES (?, ?, ?, ?, ?)",
                  (self.scan_id, now, severity, tool, message))
        conn.commit()
        conn.close()

    async def run(self):
        try:
            self._update_scan_status("started", "recon")
            await self._run_recon_phase()
            
            self._update_scan_status("running", "discovery")
            await self._run_discovery_phase()
            
            self._update_scan_status("running", "active")
            await self._run_active_phase()
            
            from scanner.normalizer import normalize_results
            normalize_results(self.scan_id, self.results_dir)
            
            self._update_scan_status("completed", "done")
        except Exception as e:
            await self._emit_log("orchestrator", "ERROR", str(e))
            self._update_scan_status("failed", "error")

    async def _stream_subprocess(self, tool: str, cmd: str, cwd: Optional[Path] = None):
        await self._emit_log(tool, "INFO", f"Executing: {cmd}")
        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )

        async def _read_stream(stream, severity):
            while True:
                line = await stream.readline()
                if not line:
                    break
                # Only emit if line has content
                msg = line.decode().strip()
                if msg:
                   await self._emit_log(tool, severity, msg)

        await asyncio.gather(
            _read_stream(proc.stdout, "INFO"),
            _read_stream(proc.stderr, "DEBUG")
        )
        return await proc.wait()

    async def _run_recon_phase(self):
        subfinder_out = self.results_dir / "subfinder.txt"
        subfinder_bin = self.paths.get("subfinder", "subfinder")
        await self._stream_subprocess("subfinder", f"{subfinder_bin} -d {self.target} -silent -o {subfinder_out}")
        
        if not subfinder_out.exists() or subfinder_out.stat().st_size == 0:
            await self._emit_log("subfinder", "WARNING", "No subdomains found. Using main target.")
            with open(subfinder_out, "w") as f:
                f.write(self.target)

        httpx_out = self.results_dir / "httpx.txt"
        httpx_bin = self.paths.get("httpx", "httpx")
        # Ensure httpx outputs full URLs with protocols
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        await self._stream_subprocess("httpx", f'{httpx_bin} -l {subfinder_out} -silent -H "User-Agent: {ua}" -o {httpx_out}')
        
        # Critical Fix: Ensure every line in httpx.txt has a protocol
        if httpx_out.exists():
            with open(httpx_out, "r") as f:
                urls = [line.strip() for line in f if line.strip()]
            with open(httpx_out, "w") as f:
                for url in urls:
                    if not url.startswith(("http://", "https://")):
                        # Default to http for local/test sites if not detected
                        f.write(f"http://{url}\n")
                        f.write(f"https://{url}\n")
                    else:
                        f.write(f"{url}\n")
        
        # Fallback if httpx fails to find live hosts
        if not httpx_out.exists() or httpx_out.stat().st_size == 0:
             with open(httpx_out, "w") as f:
                f.write(self.target_url if self.target_url.startswith("http") else f"http://{self.target}")

        # Nmap -iL expects hostnames/IPs, not URLs. We must extract them.
        nmap_targets = self.results_dir / "nmap_targets.txt"
        with open(httpx_out, "r") as f_in, open(nmap_targets, "w") as f_out:
            for line in f_in:
                u = urlparse(line.strip())
                host = u.netloc if u.netloc else u.path
                if host:
                    f_out.write(host.split(':')[0] + "\n")

        nmap_out = self.results_dir / "nmap.xml"
        nmap_bin = self.paths.get("nmap", "nmap")
        # Added -Pn (skip host discovery) as many targets block ICMP probes, and --top-ports 100 for speed
        await self._stream_subprocess("nmap", f"{nmap_bin} -Pn -iL {nmap_targets} -oX {nmap_out} --top-ports 100")

    async def _run_discovery_phase(self):
        katana_out = self.results_dir / "katana.txt"
        httpx_out = self.results_dir / "httpx.txt"
        katana_bin = self.paths.get("katana", "katana")
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        # Simplify Katana for better stability: remove -sc and -jc unless specifically needed for WAF bypass.
        # This prevents Chrome-related crashes on simple HTTP targets.
        await self._stream_subprocess("katana", f'{katana_bin} -list {httpx_out} -silent -H "User-Agent: {ua}" -kf all -o {katana_out}')
        
        # Fallback if katana finds nothing
        if not katana_out.exists() or katana_out.stat().st_size == 0:
            with open(katana_out, "w") as f:
                f.write(self.target_url)

        ffuf_bin = self.paths.get("ffuf", "ffuf")
        await self._stream_subprocess("ffuf", f'{ffuf_bin} -u {self.target_url}/FUZZ -w /dev/null -H "User-Agent: {ua}"')

    async def _run_active_phase(self):
        katana_out = self.results_dir / "katana.txt"
        await self._emit_log("orchestrator", "INFO", "Starting concurrent active scans")
        nuclei_task = asyncio.create_task(self._run_nuclei(katana_out))
        zap_task = asyncio.create_task(self._run_zap(katana_out))
        await asyncio.gather(nuclei_task, zap_task, return_exceptions=True)

    async def _run_nuclei(self, urls_file: Path):
        nuclei_out = self.results_dir / "nuclei.json"
        nuclei_bin = self.paths.get("nuclei", "nuclei")
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        # Reverted concurrency to 25 to avoid overwhelming single targets, but kept rate-limit at 150 for speed.
        # This prevents the 100k+ errors we saw with -c 150.
        await self._stream_subprocess("nuclei", f'{nuclei_bin} -l {urls_file} -json-export {nuclei_out} -c 25 -rl 150 -s critical,high,medium -H "User-Agent: {ua}" -stats -si 60')

    async def _run_zap(self, urls_file: Path):
        zap_out = self.results_dir / "zap.json"
        zap_bin = self.paths.get("zap.sh", "zap.sh")
        zap_cwd = Path(zap_bin).parent if os.path.isabs(zap_bin) else None
        
        # ZAP requires a modern User-Agent to bypass some WAFs (like Cloudflare 403s)
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ua_config = f'-config http.userAgent="{ua}"'
        timeout_config = '-config network.connection.timeoutInSecs=60'
        # Use a unique home directory for ZAP to avoid 'home directory already in use' errors
        zap_home = self.results_dir / "zap_home"
        zap_home.mkdir(parents=True, exist_ok=True)
        cmd = f'{zap_bin} -cmd -dir {zap_home} {ua_config} {timeout_config} -quickurl {self.target_url} -quickout {zap_out} -quickprogress'
        
        # ZAP requires being run from its own directory to find libraries
        await self._stream_subprocess("zap", cmd, cwd=zap_cwd)
