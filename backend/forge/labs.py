"""Hands-on labs: one docker compose project per lab, on internal-only networks.

A lab's compose file declares its own networks with `internal: true`, so the
containers can talk to each other but not to the internet or the host's LAN.
Each start generates a fresh flag and passes it to the containers as FORGE_FLAG.
The learner works through a terminal attached to the lab's shell container.
"""
from __future__ import annotations

import asyncio
import fcntl
import hmac
import json
import os
import pty
import re
import secrets
import struct
import subprocess
import termios

import yaml

from .content import Lab

LAB_IMAGE = os.environ.get("FORGE_LAB_IMAGE", "forge-lab:1")
PROJECT_PREFIX = "forge-lab-"
COMPOSE_TIMEOUT = 120


class LabError(Exception):
    """Something the learner can act on (Docker not running, image missing, ...)."""


def project_name(lab: Lab) -> str:
    return PROJECT_PREFIX + re.sub(r"[^a-z0-9-]", "-", lab.id.lower())


def new_flag() -> str:
    return "FORGE{" + secrets.token_hex(12) + "}"


def flags_match(submitted: str, actual: str) -> bool:
    return hmac.compare_digest(submitted.strip().encode(), actual.encode())


def validate_compose(lab: Lab) -> None:
    """Refuse lab definitions that could reach outside the lab.

    Labs are content, and content can be wrong: check the properties the
    isolation depends on rather than trusting the file.
    """
    doc = yaml.safe_load(lab.compose_file.read_text(encoding="utf-8")) or {}
    networks = doc.get("networks") or {}
    if not networks:
        raise LabError(f"lab {lab.id}: compose file must declare its networks")
    for name, net in networks.items():
        if not (net or {}).get("internal"):
            raise LabError(f"lab {lab.id}: network '{name}' must set internal: true")
    services = doc.get("services") or {}
    if lab.shell_service not in services:
        raise LabError(f"lab {lab.id}: shell service '{lab.shell_service}' is not defined")
    lab_dir = lab.compose_file.parent.resolve()
    for name, svc in services.items():
        for banned in ("ports", "privileged", "network_mode", "pid", "ipc", "devices", "cap_add", "build"):
            if banned in svc:
                raise LabError(f"lab {lab.id}: service '{name}' may not use '{banned}'")
        if svc.get("image") != "${FORGE_LAB_IMAGE}":
            raise LabError(f"lab {lab.id}: service '{name}' must use image ${{FORGE_LAB_IMAGE}}")
        if not svc.get("networks"):
            raise LabError(f"lab {lab.id}: service '{name}' must join a declared network")
        for vol in svc.get("volumes") or []:
            if not isinstance(vol, str):
                raise LabError(f"lab {lab.id}: service '{name}' must use short volume syntax")
            parts = vol.split(":")
            source = (lab_dir / parts[0]).resolve()
            if len(parts) != 3 or parts[2] != "ro" or not source.is_relative_to(lab_dir):
                raise LabError(
                    f"lab {lab.id}: service '{name}' may only mount paths inside the lab folder, read-only"
                )


def _compose(lab: Lab, *args: str, flag: str = "", timeout: int = COMPOSE_TIMEOUT) -> subprocess.CompletedProcess:
    env = {**os.environ, "FORGE_FLAG": flag, "FORGE_LAB_IMAGE": LAB_IMAGE}
    cmd = ["docker", "compose", "-p", project_name(lab), "-f", str(lab.compose_file), *args]
    try:
        return subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise LabError("Docker is not installed.") from None
    except subprocess.TimeoutExpired:
        raise LabError("Docker took too long to respond. Is Docker Desktop running?") from None


def image_ready() -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", LAB_IMAGE], capture_output=True, timeout=8).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def start(lab: Lab, flag: str) -> None:
    validate_compose(lab)
    if not image_ready():
        raise LabError("The lab image is missing or Docker is not running. Start Docker, then run docker/build.sh.")
    # always start from a clean slate so a new flag reaches every container
    _compose(lab, "down", "--volumes", "--remove-orphans", flag=flag)
    result = _compose(lab, "up", "--detach", "--pull", "never", flag=flag)
    if result.returncode != 0:
        raise LabError("Could not start the lab:\n" + (result.stderr or result.stdout)[-1500:])


def stop(lab: Lab) -> None:
    _compose(lab, "down", "--volumes", "--remove-orphans")


def running_services(lab: Lab) -> list[str]:
    try:
        result = _compose(lab, "ps", "--status", "running", "--format", "json", timeout=15)
    except LabError:
        return []
    if result.returncode != 0:
        return []
    names = []
    # compose prints either one JSON array or one JSON object per line, depending on version
    text = result.stdout.strip()
    rows = []
    if text.startswith("["):
        rows = json.loads(text)
    else:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    for row in rows:
        names.append(row.get("Service", ""))
    return names


def stop_all() -> None:
    """Stop every lab project (called when the app shuts down)."""
    try:
        result = subprocess.run(
            ["docker", "compose", "ls", "--all", "--format", "json"], capture_output=True, text=True, timeout=15
        )
        projects = [p["Name"] for p in json.loads(result.stdout or "[]") if p["Name"].startswith(PROJECT_PREFIX)]
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return
    for name in projects:
        subprocess.run(["docker", "compose", "-p", name, "down", "--volumes", "--remove-orphans"],
                       capture_output=True, timeout=COMPOSE_TIMEOUT)


class Terminal:
    """A PTY running `docker compose exec` into the lab's shell container."""

    def __init__(self, lab: Lab):
        self.master, slave = pty.openpty()
        self.resize(24, 80)
        env = {**os.environ, "FORGE_FLAG": "", "FORGE_LAB_IMAGE": LAB_IMAGE}
        self.proc = subprocess.Popen(
            ["docker", "compose", "-p", project_name(lab), "-f", str(lab.compose_file),
             "exec", "--user", lab.shell_user, lab.shell_service,
             # exec inherits the container's environment: never hand the flag to the learner's shell
             "env", "-u", "FORGE_FLAG", "bash", "-l"],
            stdin=slave, stdout=slave, stderr=slave, env=env, start_new_session=True, close_fds=True,
        )
        os.close(slave)
        os.set_blocking(self.master, False)

    def resize(self, rows: int, cols: int) -> None:
        rows, cols = max(2, min(rows, 300)), max(2, min(cols, 500))
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def write(self, data: bytes) -> None:
        try:
            os.write(self.master, data)
        except OSError:
            pass

    async def read(self) -> bytes:
        """Next chunk of output; empty bytes when the shell has exited."""
        loop = asyncio.get_running_loop()
        future: asyncio.Future[bytes] = loop.create_future()

        def ready():
            loop.remove_reader(self.master)
            try:
                data = os.read(self.master, 65536)
            except OSError:
                data = b""
            if not future.done():
                future.set_result(data)

        loop.add_reader(self.master, ready)
        try:
            return await future
        except asyncio.CancelledError:
            loop.remove_reader(self.master)
            raise

    def close(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        try:
            os.close(self.master)
        except OSError:
            pass
