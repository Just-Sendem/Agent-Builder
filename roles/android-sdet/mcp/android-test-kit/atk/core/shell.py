"""Small subprocess helper shared by the wrappers. Every wrapper can return
the exact command instead of running it (dry_run), so an agent can show a
person what will happen before anything costs money or touches a device."""
from __future__ import annotations

import shlex
import shutil
import subprocess


def run(cmd: list[str], dry_run: bool = False, timeout: int | None = None,
        cwd: str | None = None) -> dict:
    printable = " ".join(shlex.quote(c) for c in cmd)
    if dry_run:
        return {"dry_run": True, "command": printable}
    if shutil.which(cmd[0]) is None and not cmd[0].startswith(("./", "/")):
        return {"ok": False, "command": printable, "exit_code": 127,
                "stderr": f"{cmd[0]} not found on PATH", "stdout": ""}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as e:
        return {"ok": False, "command": printable, "exit_code": None,
                "stderr": f"timed out after {timeout}s", "stdout": (e.stdout or "")[-4000:]}
    return {"ok": p.returncode == 0, "command": printable, "exit_code": p.returncode,
            "stdout": p.stdout[-20000:], "stderr": p.stderr[-8000:]}
