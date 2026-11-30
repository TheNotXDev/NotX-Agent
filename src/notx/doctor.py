"""Local environment diagnostics; does not make network requests."""
from __future__ import annotations
import os,platform,sys
from .config import CONFIG_DIR,CONFIG_FILE,load_config
from .safety import is_stopped

def run_diagnostics()->list[tuple[str,bool,str]]:
    checks=[]
    checks.append(("Python",sys.version_info >= (3,11),platform.python_version()))
    checks.append(("Platform",True,f"{platform.system()} {platform.machine()}"))
    try:
        CONFIG_DIR.mkdir(parents=True,exist_ok=True)
        probe=CONFIG_DIR/".write-test"
        probe.write_text("ok",encoding="utf-8"); probe.unlink()
        checks.append(("Config directory",True,str(CONFIG_DIR)))
    except OSError as exc: checks.append(("Config directory",False,str(exc)))
    try:
        cfg=load_config()
        checks.append(("Configuration",True,str(CONFIG_FILE)))
        provider=cfg.get("provider",{})
        ready=bool(provider.get("name") and provider.get("model"))
        checks.append(("AI provider",ready,(provider.get("name") or "not configured")+" / "+(provider.get("model") or "no model")))
    except RuntimeError as exc:
        checks.append(("Configuration",False,str(exc)))
    checks.append(("Emergency stop",not is_stopped(),"stopped" if is_stopped() else "not stopped"))
    return checks
