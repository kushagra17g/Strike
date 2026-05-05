import shutil
import subprocess
import time

REQUIRED_TOOLS = {
    "subfinder": ["subfinder", "-version"],
    "httpx": ["httpx", "-version"],
    "nmap": ["nmap", "-V"],
    "katana": ["katana", "-version"],
    "ffuf": ["ffuf", "-V"],
    "nuclei": ["nuclei", "-version"],
    "zap.sh": ["zap.sh", "-cmd", "-version"] 
}

def check_health_debug():
    for tool, version_cmd in REQUIRED_TOOLS.items():
        print(f"Checking {tool}...", end="", flush=True)
        t1 = time.time()
        tool_path = shutil.which(tool)
        if tool_path:
            print(f" found at {tool_path}. Running version check...", end="", flush=True)
            try:
                result = subprocess.run(version_cmd, capture_output=True, text=True, timeout=5)
                print(f" done in {time.time()-t1:.2f}s")
            except Exception as e:
                print(f" failed after {time.time()-t1:.2f}s with error: {e}")
        else:
            print(f" missing (checked in {time.time()-t1:.2f}s)")

if __name__ == "__main__":
    check_health_debug()
