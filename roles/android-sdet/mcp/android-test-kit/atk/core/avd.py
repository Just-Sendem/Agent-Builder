"""Emulator (AVD) lifecycle: the part device MCPs such as mobile-mcp leave out.
Wraps sdkmanager, avdmanager, emulator and adb from the Android SDK."""
from __future__ import annotations

import os
import time

from .shell import run


def _sdk_tool(*parts: str) -> str:
    home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if home:
        path = os.path.join(home, *parts)
        if os.path.exists(path):
            return path
    return parts[-1]


def list_avds(dry_run: bool = False) -> dict:
    res = run([_sdk_tool("emulator", "emulator"), "-list-avds"], dry_run=dry_run, timeout=60)
    if res.get("ok"):
        res["avds"] = [ln.strip() for ln in res["stdout"].splitlines()
                       if ln.strip() and not ln.startswith(("INFO", "WARNING"))]
    return res


def devices(dry_run: bool = False) -> dict:
    res = run(["adb", "devices", "-l"], dry_run=dry_run, timeout=30)
    if res.get("ok"):
        out = []
        for ln in res["stdout"].splitlines()[1:]:
            parts = ln.split()
            if len(parts) >= 2:
                info = dict(p.split(":", 1) for p in parts[2:] if ":" in p)
                out.append({"serial": parts[0], "state": parts[1], **info,
                            "emulator": parts[0].startswith("emulator-")})
        res["devices"] = out
    return res


def create(name: str, api: int = 34, tag: str = "google_apis", abi: str = "x86_64",
           device: str = "pixel_6", dry_run: bool = False) -> dict:
    image = f"system-images;android-{api};{tag};{abi}"
    steps = [
        run([_sdk_tool("cmdline-tools", "latest", "bin", "sdkmanager"), image],
            dry_run=dry_run, timeout=1800),
        run([_sdk_tool("cmdline-tools", "latest", "bin", "avdmanager"), "create", "avd",
             "-n", name, "-k", image, "-d", device, "--force"], dry_run=dry_run, timeout=300),
    ]
    return {"ok": all(s.get("ok", s.get("dry_run")) for s in steps), "image": image,
            "steps": steps}


def boot_cmd(name: str, headless: bool = True, wipe: bool = False,
             port: int | None = None) -> list[str]:
    cmd = [_sdk_tool("emulator", "emulator"), "-avd", name, "-no-snapshot-save",
           "-no-boot-anim", "-gpu", "swiftshader_indirect" if headless else "auto"]
    if headless:
        cmd += ["-no-window", "-no-audio"]
    if wipe:
        cmd.append("-wipe-data")
    if port:
        cmd += ["-port", str(port)]
    return cmd


def wait_for_boot(serial: str | None = None, timeout_s: int = 300,
                  dry_run: bool = False) -> dict:
    base = ["adb"] + (["-s", serial] if serial else [])
    if dry_run:
        return {"dry_run": True, "command": " ".join(base + ["wait-for-device", "shell",
                                                              "getprop", "sys.boot_completed"])}
    deadline = time.time() + timeout_s
    run(base + ["wait-for-device"], timeout=timeout_s)
    while time.time() < deadline:
        r = run(base + ["shell", "getprop", "sys.boot_completed"], timeout=15)
        if r.get("stdout", "").strip() == "1":
            return {"ok": True, "serial": serial, "waited_s": round(timeout_s - (deadline - time.time()), 1)}
        time.sleep(3)
    return {"ok": False, "serial": serial, "error": f"not booted after {timeout_s}s"}


def prepare_for_tests(serial: str | None = None, dry_run: bool = False) -> dict:
    """Disable animations and keep the screen on: standard UI-test hygiene."""
    base = ["adb"] + (["-s", serial] if serial else [])
    cmds = [
        ["shell", "settings", "put", "global", "window_animation_scale", "0"],
        ["shell", "settings", "put", "global", "transition_animation_scale", "0"],
        ["shell", "settings", "put", "global", "animator_duration_scale", "0"],
        ["shell", "svc", "power", "stayon", "true"],
        ["shell", "input", "keyevent", "82"],  # dismiss keyguard
    ]
    steps = [run(base + c, dry_run=dry_run, timeout=30) for c in cmds]
    return {"ok": all(s.get("ok", s.get("dry_run")) for s in steps), "steps": steps}
