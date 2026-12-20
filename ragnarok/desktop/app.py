"""
ragnarok/desktop/app.py
───────────────────────
Standalone Desktop Application Launcher for Ragnarok.

Turns Ragnarok from a browser tab into a real desktop app across Linux, macOS,
and Windows:
  - Single-instance PID lockfile (~/.ragnarok/desktop.lock)
  - Auto-starts the FastAPI backend with health probing & crash watchdog
    (max 5 restarts / 300s) if not already listening
  - Opens inside a native standalone window (`pywebview` when installed, else
    frameless Chromium/Chrome/Edge `--app=` window, else default browser)
  - Cleanly shuts down its own spawned backend when the app exits
  - Generates Linux `.desktop` app-menu launcher (`--install-launcher`) and
    login autostart entry (`--autostart`)
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from ragnarok.desktop.overlay import is_overlay_available
from ragnarok.desktop.tray import DesktopCompanion, find_chromium_app_browser
from ragnarok.voice.wake_daemon import WakeWordDaemon

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_LOCK_FILE = Path.home() / ".ragnarok" / "desktop.lock"
_MAX_WATCHDOG_RESTARTS = 5
_WATCHDOG_WINDOW_SEC = 300.0


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def acquire_single_instance_lock(lock_path: Path = _LOCK_FILE) -> bool:
    """Atomically create a PID lockfile; returns False if another live instance owns it."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(str(os.getpid()))
            return True
        except FileExistsError:
            try:
                old_pid = int(lock_path.read_text(encoding="utf-8").strip())
                if _pid_alive(old_pid) and old_pid != os.getpid():
                    return False
                if old_pid == os.getpid():
                    return True
            except (ValueError, OSError):
                pass
            # Stale lockfile — unlink and retry atomically
            try:
                lock_path.unlink(missing_ok=True)
            except OSError:
                return False
    return False


def release_single_instance_lock(lock_path: Path = _LOCK_FILE) -> None:
    try:
        if lock_path.exists() and lock_path.read_text(encoding="utf-8").strip() == str(os.getpid()):
            lock_path.unlink(missing_ok=True)
    except OSError:
        pass


def is_backend_ready(base_url: str, timeout: float = 1.5) -> bool:
    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.get(f"{base_url.rstrip('/')}/api/security/token")
            return r.status_code == 200
    except Exception:
        return False


def _xdg_escape_exec_arg(arg: str) -> str:
    """Escape an Exec= argument per the XDG Desktop Entry specification."""
    escaped = arg.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$").replace("%", "%%")
    return f'"{escaped}"'


def build_desktop_entry(
    *,
    python_exe: str | None = None,
    project_root: Path = _PROJECT_ROOT,
    port: int = 8000,
) -> str:
    """Generate an XDG `.desktop` entry pointing to Ragnarok's standalone app launcher."""
    py = python_exe or sys.executable
    icon = project_root / "ragnarok_logo.png"
    exec_cmd = f"{_xdg_escape_exec_arg(py)} -m ragnarok.desktop.app --port {port}"
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Ragnarok AI\n"
        "Comment=Local-First Autonomous Personal AI Desktop Assistant\n"
        f"Exec={exec_cmd}\n"
        f"Path={project_root}\n"
        f"Icon={icon}\n"
        "Terminal=false\n"
        "Categories=Utility;Development;ArtificialIntelligence;\n"
        "StartupWMClass=Ragnarok AI\n"
    )


def install_linux_launcher(*, autostart: bool = False, port: int = 8000) -> list[Path]:
    """Install `~/.local/share/applications/ragnarok.desktop` (and optional autostart entry)."""
    written: list[Path] = []
    content = build_desktop_entry(port=port)

    apps_dir = Path.home() / ".local" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = apps_dir / "ragnarok.desktop"
    desktop_file.write_text(content, encoding="utf-8")
    desktop_file.chmod(0o755)
    written.append(desktop_file)

    if autostart:
        auto_dir = Path.home() / ".config" / "autostart"
        auto_dir.mkdir(parents=True, exist_ok=True)
        auto_file = auto_dir / "ragnarok.desktop"
        auto_file.write_text(content, encoding="utf-8")
        auto_file.chmod(0o755)
        written.append(auto_file)

    return written


class RagnarokDesktopApp:
    """Coordinates backend watchdog, standalone window, and tray lifecycle."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8000, *, enable_wake: bool = False) -> None:
        self.host = host
        self.port = port
        self.base_url = f"http://{host}:{port}"
        self.enable_wake = enable_wake
        self.companion = DesktopCompanion(base_url=self.base_url)
        self._server_proc: subprocess.Popen | None = None
        self._overlay_proc: subprocess.Popen | None = None
        self._wake_daemon: WakeWordDaemon | None = None
        self._stop_event = threading.Event()
        self._restart_times: list[float] = []

    def open_overlay(self, prompt: str = "", *, listen: bool = False) -> bool:
        """Spawn the Google-Assistant-style floating PyQt6 pill overlay."""
        if not is_overlay_available():
            self.companion.open_dashboard(app_mode=True)
            return False
        if self._overlay_proc and self._overlay_proc.poll() is None:
            return True  # Overlay already visible
        cmd = [sys.executable, "-m", "ragnarok.desktop.overlay", "--port", str(self.port)]
        if prompt:
            cmd.extend(["--prompt", prompt])
        elif listen:
            cmd.append("--listen")
        self._overlay_proc = subprocess.Popen(
            cmd,
            cwd=str(_PROJECT_ROOT),
            shell=False,
            start_new_session=True,
        )
        return True

    def _start_wake_daemon(self) -> None:
        if self._wake_daemon and self._wake_daemon.is_running():
            return
        self._wake_daemon = WakeWordDaemon(
            base_url=self.base_url,
            on_wake=lambda trailing: self.open_overlay(prompt=trailing, listen=not bool(trailing)),
        )
        self._wake_daemon.start()
        logger.info("Started background 'June' wake-word daemon")

    def _spawn_backend(self) -> None:
        cmd = [
            sys.executable,
            "-m", "ragnarok.ui.server",
            "--no-browser",
            "--host", self.host,
            "--port", str(self.port),
        ]
        self._server_proc = subprocess.Popen(
            cmd,
            cwd=str(_PROJECT_ROOT),
            shell=False,
        )
        logger.info("Spawned Ragnarok backend PID=%d at %s", self._server_proc.pid, self.base_url)

    def _ensure_backend(self, wait_sec: float = 20.0) -> bool:
        if is_backend_ready(self.base_url):
            logger.info("Reusing running Ragnarok backend at %s", self.base_url)
            return True
        self._spawn_backend()
        deadline = time.monotonic() + wait_sec
        while time.monotonic() < deadline:
            if is_backend_ready(self.base_url):
                return True
            if self._server_proc and self._server_proc.poll() is not None:
                return False
            time.sleep(0.35)
        return False

    def _watchdog_loop(self) -> None:
        while not self._stop_event.wait(5.0):
            if self._server_proc is None:
                return  # Using external server; nothing to supervise
            if self._server_proc.poll() is not None and not self._stop_event.is_set():
                now = time.monotonic()
                self._restart_times = [t for t in self._restart_times if (now - t) < _WATCHDOG_WINDOW_SEC]
                if len(self._restart_times) >= _MAX_WATCHDOG_RESTARTS:
                    logger.error("Backend watchdog hit %d restarts in %ds; giving up.", _MAX_WATCHDOG_RESTARTS, int(_WATCHDOG_WINDOW_SEC))
                    return
                self._restart_times.append(now)
                logger.warning("Backend exited unexpectedly; restarting (%d/%d)...", len(self._restart_times), _MAX_WATCHDOG_RESTARTS)
                self._spawn_backend()

    def stop(self) -> None:
        self._stop_event.set()
        if self._wake_daemon:
            self._wake_daemon.stop()
            self._wake_daemon = None
        if self._overlay_proc and self._overlay_proc.poll() is None:
            try:
                self._overlay_proc.terminate()
            except Exception:
                pass
        if self._server_proc and self._server_proc.poll() is None:
            try:
                self._server_proc.terminate()
                self._server_proc.wait(timeout=5)
            except Exception:
                self._server_proc.kill()
        release_single_instance_lock()

    def run_window(self) -> str:
        """Open standalone window (pywebview Qt -> Chromium --app= -> default browser)."""
        url = self.companion.dashboard_url()
        try:
            import webview
            webview.create_window("Ragnarok AI", url, width=1280, height=820, min_size=(900, 600))
            webview.start(gui="qt")
            return "pywebview"
        except Exception as exc:
            logger.warning("pywebview unavailable (%s); falling back to standalone app window", exc)
        return self.companion.open_dashboard(app_mode=True)

    def run(self) -> int:
        if not acquire_single_instance_lock():
            logger.info("Ragnarok desktop app already running; focusing dashboard.")
            self.companion.open_dashboard(app_mode=True)
            return 0
        try:
            if not self._ensure_backend():
                logger.error("Failed to start Ragnarok backend at %s", self.base_url)
                return 1
            if self._server_proc is not None:
                threading.Thread(target=self._watchdog_loop, daemon=True, name="ragnarok-watchdog").start()
            if self.enable_wake:
                self._start_wake_daemon()
            mode = self.run_window()
            logger.info("Ragnarok standalone app launched via mode=%s", mode)
            # If Chromium --app launched externally and we own the backend, keep backend alive until interrupted
            if mode != "pywebview" and self._server_proc is not None:
                try:
                    self._server_proc.wait()
                except KeyboardInterrupt:
                    pass
            return 0
        finally:
            self.stop()

    def diagnostics(self) -> dict[str, Any]:
        return {
            "base_url": self.base_url,
            "backend_ready": is_backend_ready(self.base_url),
            "project_root": str(_PROJECT_ROOT),
            "lock_file": str(_LOCK_FILE),
            "chromium_app_browser": find_chromium_app_browser(),
            "overlay_available": is_overlay_available(),
            "wake_daemon": self._wake_daemon.status() if self._wake_daemon else {"running": False},
            "capabilities": self.companion.capabilities(),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ragnarok Standalone Desktop Application")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--check", action="store_true", help="Print diagnostics and exit")
    parser.add_argument("--install-launcher", action="store_true", help="Install OS app-menu launcher (.desktop on Linux)")
    parser.add_argument("--autostart", action="store_true", help="Also enable login autostart on Linux")
    parser.add_argument("--no-wake", action="store_true", help="Disable background 'June' wake-word daemon")
    parser.add_argument("--overlay", action="store_true", help="Open the floating Assistant Overlay Pill directly")
    args = parser.parse_args()

    desktop = RagnarokDesktopApp(host=args.host, port=args.port, enable_wake=not args.no_wake)
    if args.check:
        print(desktop.diagnostics())
        return
    if args.overlay:
        desktop.open_overlay(listen=True)
        return
    if args.install_launcher:
        if sys.platform.startswith("linux"):
            paths = install_linux_launcher(autostart=args.autostart, port=args.port)
            for p in paths:
                print(f"Installed launcher: {p}")
        else:
            print("Desktop launcher installer currently writes XDG .desktop files on Linux.")
        return

    sys.exit(desktop.run())


if __name__ == "__main__":
    main()
