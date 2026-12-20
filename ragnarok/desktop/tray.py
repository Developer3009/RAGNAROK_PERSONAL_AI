"""
ragnarok/desktop/tray.py
────────────────────────
System Tray & Global Hotkey Companion Launcher for Ragnarok.

Provides an always-accessible OS presence:
  - System tray icon (via `pystray` + `Pillow` if installed)
  - Global hotkey listener (via `pynput` if installed, configured via [desktop].hotkey)
  - Standalone app-window launch (pywebview -> Chrome/Edge --app= -> default browser)
  - Live Auto-Approve toggle from the tray menu
  - Quick clipboard-to-Ragnarok send and headless status check
"""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import webbrowser
from typing import Any

import httpx

from ragnarok.config import settings

logger = logging.getLogger(__name__)


def find_chromium_app_browser() -> str | None:
    """Locate a Chromium-based browser supporting frameless `--app=<url>` window mode."""
    for exe in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        found = shutil.which(exe)
        if found:
            return found
    return None


class DesktopCompanion:
    """Manages system tray icon, global hotkey, standalone window, and local UI communication."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.base_url = base_url.rstrip("/")
        self.hotkey = settings.desktop_config.get("hotkey", "<ctrl>+<alt>+r")
        self._tray_icon: Any = None
        self._hotkey_listener: Any = None

    def _fetch_token(self) -> str | None:
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.get(f"{self.base_url}/api/security/token")
                if r.status_code == 200:
                    return r.json().get("token")
        except Exception:
            pass
        return None

    def dashboard_url(self) -> str:
        tok = self._fetch_token()
        return f"{self.base_url}/#token={tok}" if tok else f"{self.base_url}/"

    def open_dashboard(self, *, app_mode: bool = True) -> str:
        """Open Ragnarok as a standalone app window (Chrome/Edge --app= fallback to browser)."""
        url = self.dashboard_url()
        if app_mode:
            chrome = find_chromium_app_browser()
            if chrome:
                try:
                    subprocess.Popen(
                        [chrome, f"--app={url}", "--window-size=1280,820"],
                        shell=False,
                        start_new_session=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return "app_window"
                except Exception as exc:
                    logger.debug("Chromium --app launch failed (%s); falling back to browser", exc)
        webbrowser.open(url)
        return "browser"

    def toggle_auto_approve(self) -> bool | None:
        """Flip the running server's system-level auto_approve switch."""
        tok = self._fetch_token()
        if not tok:
            return None
        try:
            with httpx.Client(timeout=5.0) as client:
                cur_res = client.get(f"{self.base_url}/api/settings", headers={"X-Ragnarok-Token": tok})
                cur_res.raise_for_status()
                cur = bool((cur_res.json().get("safety") or {}).get("auto_approve", False))
                upd = client.post(
                    f"{self.base_url}/api/settings",
                    headers={"X-Ragnarok-Token": tok},
                    json={"auto_approve": not cur},
                )
                upd.raise_for_status()
                return bool(upd.json().get("auto_approve", not cur))
        except Exception as exc:
            logger.warning("Failed to toggle auto_approve from tray: %s", exc)
            return None

    def send_clipboard_prompt(self, text: str) -> dict[str, Any]:
        """Send a quick clipboard or hotkey prompt to the local Ragnarok server."""
        with httpx.Client(timeout=30.0) as client:
            tok_resp = client.get(f"{self.base_url}/api/security/token")
            tok_resp.raise_for_status()
            token = tok_resp.json()["token"]
            res = client.post(
                f"{self.base_url}/api/clipboard/ask",
                headers={"X-Ragnarok-Token": token},
                json={"text": text},
            )
            res.raise_for_status()
            return res.json()

    def capabilities(self) -> dict[str, bool]:
        """Report which optional desktop GUI/hotkey/window libraries are available."""
        caps = {"pystray": False, "pynput": False, "pywebview": False, "chromium_app": False}
        for key, mod in (("pystray", "pystray"), ("pynput", "pynput"), ("pywebview", "webview")):
            try:
                __import__(mod)
                caps[key] = True
            except ImportError:
                pass
        caps["chromium_app"] = find_chromium_app_browser() is not None
        return caps

    def start(self) -> None:
        """Start hotkey listener (if pynput installed) and tray icon (if pystray installed)."""
        caps = self.capabilities()
        if caps["pynput"]:
            from pynput import keyboard
            self._hotkey_listener = keyboard.GlobalHotKeys({
                self.hotkey: lambda: self.open_dashboard(app_mode=True),
            })
            self._hotkey_listener.start()
            logger.info("Global hotkey registered: %s", self.hotkey)

        if caps["pystray"]:
            import pystray
            from PIL import Image, ImageDraw

            img = Image.new("RGB", (64, 64), (13, 14, 19))
            draw = ImageDraw.Draw(img)
            draw.ellipse([10, 10, 54, 54], outline=(0, 240, 255), width=4)
            draw.ellipse([24, 24, 40, 40], fill=(0, 240, 255))

            menu = pystray.Menu(
                pystray.MenuItem("Open Ragnarok App", lambda *_: self.open_dashboard(app_mode=True)),
                pystray.MenuItem("Toggle Auto-Approve", lambda *_: self.toggle_auto_approve()),
                pystray.MenuItem("Open in Browser", lambda *_: self.open_dashboard(app_mode=False)),
                pystray.MenuItem("Quit Tray", lambda icon, *_: icon.stop()),
            )
            self._tray_icon = pystray.Icon("ragnarok", img, "Ragnarok AI", menu)
            self._tray_icon.run()
        else:
            logger.info("pystray not installed — opening standalone app window for %s", self.base_url)
            self.open_dashboard(app_mode=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ragnarok Desktop Tray & Hotkey Companion")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--check", action="store_true", help="Print capabilities and exit")
    args = parser.parse_args()

    companion = DesktopCompanion(base_url=f"http://127.0.0.1:{args.port}")
    if args.check:
        print({"base_url": companion.base_url, "hotkey": companion.hotkey, "capabilities": companion.capabilities()})
        return
    companion.start()


if __name__ == "__main__":
    main()
