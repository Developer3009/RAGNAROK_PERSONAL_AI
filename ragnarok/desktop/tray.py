"""
ragnarok/desktop/tray.py
────────────────────────
System Tray & Global Hotkey Companion Launcher for Ragnarok.

Provides an always-accessible OS presence:
  - System tray icon (via `pystray` + `Pillow` if installed)
  - Global hotkey listener (via `pynput` if installed, configured via [desktop].hotkey)
  - Quick-open Web UI dashboard, clipboard-to-Ragnarok send, and headless status check

Run directly:
    python -m ragnarok.desktop.tray --port 8000
    python -m ragnarok.desktop.tray --check
"""

from __future__ import annotations

import argparse
import logging
import webbrowser
from typing import Any

import httpx

from ragnarok.config import settings

logger = logging.getLogger(__name__)


class DesktopCompanion:
    """Manages system tray icon, global hotkey, and local UI communication."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.base_url = base_url.rstrip("/")
        self.hotkey = settings.desktop_config.get("hotkey", "<ctrl>+<alt>+r")
        self._tray_icon: Any = None
        self._hotkey_listener: Any = None

    def open_dashboard(self) -> None:
        """Open the Ragnarok Web UI with auto-fetched local session token."""
        url = f"{self.base_url}/"
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.get(f"{self.base_url}/api/security/token")
                if r.status_code == 200:
                    tok = r.json().get("token")
                    if tok:
                        url = f"{self.base_url}/#token={tok}"
        except Exception:
            pass
        webbrowser.open(url)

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
        """Report which optional desktop GUI/hotkey libraries are available."""
        has_tray = False
        has_hotkey = False
        try:
            import pystray  # noqa: F401
            has_tray = True
        except ImportError:
            pass
        try:
            import pynput  # noqa: F401
            has_hotkey = True
        except ImportError:
            pass
        return {"pystray": has_tray, "pynput": has_hotkey}

    def start(self) -> None:
        """Start hotkey listener (if pynput installed) and tray icon (if pystray installed)."""
        caps = self.capabilities()
        if caps["pynput"]:
            from pynput import keyboard
            self._hotkey_listener = keyboard.GlobalHotKeys({
                self.hotkey: self.open_dashboard,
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
                pystray.MenuItem("Open Ragnarok Studio", lambda *_: self.open_dashboard()),
                pystray.MenuItem("Quit Tray", lambda icon, *_: icon.stop()),
            )
            self._tray_icon = pystray.Icon("ragnarok", img, "Ragnarok AI", menu)
            self._tray_icon.run()
        else:
            logger.info("pystray not installed — opening dashboard directly at %s", self.base_url)
            self.open_dashboard()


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
