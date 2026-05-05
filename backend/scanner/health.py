import shutil
import subprocess
import os

REQUIRED_TOOLS = {
    "subfinder": ["subfinder", "-version"],
    "httpx": ["httpx", "-version"],
    "nmap": ["nmap", "-V"],
    "katana": ["katana", "-version"],
    "ffuf": ["ffuf", "-V"],
    "nuclei": ["nuclei", "-version"],
    "zap.sh": ["zap.sh", "-cmd", "-version"] 
}

def find_tool(tool):
    """Deep search for tool in common macOS paths if not in standard PATH."""
    path = shutil.which(tool)
    if not path:
        extra_paths = ["/opt/homebrew/bin", "/usr/local/bin"]
        if tool == "zap.sh":
            extra_paths.extend([
                "/Applications/ZAP.app/Contents/Java",
                "/Applications/OWASP ZAP.app/Contents/Java"
            ])
        for p in extra_paths:
            full_path = os.path.join(p, tool)
            if os.path.exists(full_path):
                return full_path
    return path

def check_health():
    status_report = {}
    all_found = True
    
    for tool, version_cmd in REQUIRED_TOOLS.items():
        tool_path = find_tool(tool)
        if tool_path:
            version = "unknown"
            try:
                # Use absolute path for version check
                cmd = [tool_path if c == tool else c for c in version_cmd]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                output = (result.stdout + result.stderr).strip()
                if output:
                    version = output.split('\n')[0][:50]
            except Exception:
                pass
            status_report[tool] = {"status": "found", "version": version, "path": tool_path}
        else:
            status_report[tool] = {"status": "missing", "version": None, "path": None}
            all_found = False
            
    return {"all_found": all_found, "tools": status_report}
