"""
ragnarok/desktop/overlay.py
───────────────────────────
Google-Assistant-style Floating Overlay Pill for Ragnarok AI (PyQt6).

Appears centered near the bottom of the primary display over any active app:
  - Frameless, translucent, always-on-top rounded dark glass pill with cyan glow
  - Live status dot (cyan=Listening, amber=Thinking, emerald=Ready, red=Error)
  - Instant text input (Enter to ask Ragnarok), mic button (one-shot voice capture),
    and expandable answer preview
  - Never freezes the UI: `/api/chat` and voice recording run in worker threads
  - Press `Esc` or click `×` to dismiss cleanly
"""

from __future__ import annotations

import argparse
import logging
import sys
import threading
from typing import Any

import httpx

logger = logging.getLogger(__name__)


def is_overlay_available() -> bool:
    """Return True if PyQt6 is installed for the floating overlay pill."""
    try:
        import PyQt6.QtWidgets  # noqa: F401
        return True
    except ImportError:
        return False


def build_overlay_stylesheet() -> str:
    """Ragnarok dark-glass + cyan-accent stylesheet for the floating pill."""
    return """
        QWidget#RagnarokPill {
            background-color: rgba(13, 14, 19, 236);
            border: 1.5px solid rgba(0, 240, 255, 190);
            border-radius: 26px;
        }
        QLabel#StatusLabel {
            color: #00f0ff;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.5px;
        }
        QLabel#ResponseLabel {
            color: #e6f6ff;
            font-size: 13px;
            padding: 4px 2px;
        }
        QLineEdit#PromptInput {
            background-color: rgba(255, 255, 255, 18);
            border: 1px solid rgba(0, 240, 255, 80);
            border-radius: 16px;
            color: #f4fbff;
            padding: 7px 14px;
            font-size: 13px;
            selection-background-color: #00f0ff;
            selection-color: #0d0e13;
        }
        QLineEdit#PromptInput:focus {
            border: 1.5px solid rgba(0, 240, 255, 230);
        }
        QPushButton {
            background-color: rgba(0, 240, 255, 28);
            color: #00f0ff;
            border: 1px solid rgba(0, 240, 255, 120);
            border-radius: 16px;
            font-size: 13px;
            font-weight: 600;
            padding: 5px 10px;
        }
        QPushButton:hover {
            background-color: rgba(0, 240, 255, 65);
        }
        QPushButton#CloseBtn {
            background: transparent;
            border: none;
            color: #8aa2ad;
            font-size: 16px;
            padding: 2px 6px;
        }
        QPushButton#CloseBtn:hover {
            color: #00f0ff;
        }
    """


_OVERLAY_CLIENT: httpx.Client | None = None
_OVERLAY_CLIENT_LOCK = threading.Lock()
_CACHED_TOKENS: dict[str, str] = {}


def _get_overlay_client(timeout: float = 90.0) -> httpx.Client:
    global _OVERLAY_CLIENT
    with _OVERLAY_CLIENT_LOCK:
        if _OVERLAY_CLIENT is None or _OVERLAY_CLIENT.is_closed:
            _OVERLAY_CLIENT = httpx.Client(
                timeout=timeout,
                limits=httpx.Limits(max_keepalive_connections=4, max_connections=8),
            )
        return _OVERLAY_CLIENT


def ask_ragnarok_api(prompt: str, base_url: str = "http://127.0.0.1:8000", timeout: float = 90.0) -> str:
    """Send a prompt to the local Ragnarok `/api/chat` server with keep-alive pooling & token caching."""
    url = base_url.rstrip("/")
    client = _get_overlay_client(timeout=timeout)
    token = _CACHED_TOKENS.get(url, "")
    if not token:
        tok_res = client.get(f"{url}/api/security/token")
        tok_res.raise_for_status()
        token = tok_res.json().get("token", "")
        _CACHED_TOKENS[url] = token

    res = client.post(
        f"{url}/api/chat",
        headers={"X-Ragnarok-Token": token},
        json={"message": prompt},
        timeout=timeout,
    )
    if res.status_code == 401:
        tok_res = client.get(f"{url}/api/security/token")
        tok_res.raise_for_status()
        token = tok_res.json().get("token", "")
        _CACHED_TOKENS[url] = token
        res = client.post(
            f"{url}/api/chat",
            headers={"X-Ragnarok-Token": token},
            json={"message": prompt},
            timeout=timeout,
        )
    res.raise_for_status()
    data = res.json()
    return str(data.get("answer") or "(no response)")


def launch_overlay(
    *,
    base_url: str = "http://127.0.0.1:8000",
    initial_prompt: str = "",
    auto_listen: bool = False,
) -> int:
    """Run the PyQt6 floating Assistant Overlay Pill until closed."""
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
    from PyQt6.QtGui import QGuiApplication, QKeySequence, QShortcut
    from PyQt6.QtWidgets import (
        QApplication,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    class _Bridge(QObject):
        status_changed = pyqtSignal(str, str)  # (label, color_hex)
        response_ready = pyqtSignal(str)
        prompt_captured = pyqtSignal(str)

    app = QApplication.instance() or QApplication(sys.argv)
    bridge = _Bridge()

    window = QWidget()
    window.setObjectName("RagnarokPill")
    window.setWindowTitle("Ragnarok Assistant")
    window.setWindowFlags(
        Qt.WindowType.FramelessWindowHint
        | Qt.WindowType.WindowStaysOnTopHint
        | Qt.WindowType.Tool
    )
    window.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    window.setFixedWidth(560)

    outer = QVBoxLayout(window)
    outer.setContentsMargins(18, 12, 18, 14)
    outer.setSpacing(8)

    header = QHBoxLayout()
    dot = QLabel("●")
    dot.setStyleSheet("color: #00f0ff; font-size: 13px;")
    status_lbl = QLabel("JUNE • READY")
    status_lbl.setObjectName("StatusLabel")
    close_btn = QPushButton("×")
    close_btn.setObjectName("CloseBtn")
    close_btn.setFixedSize(26, 26)
    close_btn.clicked.connect(window.close)
    header.addWidget(dot)
    header.addWidget(status_lbl)
    header.addStretch(1)
    header.addWidget(close_btn)
    outer.addLayout(header)

    resp_lbl = QLabel("")
    resp_lbl.setObjectName("ResponseLabel")
    resp_lbl.setWordWrap(True)
    resp_lbl.setVisible(False)
    outer.addWidget(resp_lbl)

    row = QHBoxLayout()
    row.setSpacing(8)
    prompt_input = QLineEdit()
    prompt_input.setObjectName("PromptInput")
    prompt_input.setPlaceholderText("Ask June anything or press 🎤...")
    mic_btn = QPushButton("🎤")
    mic_btn.setFixedWidth(40)
    send_btn = QPushButton("Ask")
    send_btn.setFixedWidth(64)
    row.addWidget(prompt_input, 1)
    row.addWidget(mic_btn)
    row.addWidget(send_btn)
    outer.addLayout(row)

    window.setStyleSheet(build_overlay_stylesheet())

    def _set_status(text: str, color: str) -> None:
        status_lbl.setText(text)
        dot.setStyleSheet(f"color: {color}; font-size: 13px;")

    def _show_response(text: str) -> None:
        resp_lbl.setText(text[:900])
        resp_lbl.setVisible(bool(text))
        window.adjustSize()
        _position_bottom_center()

    def _position_bottom_center() -> None:
        screen = QGuiApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - window.width()) // 2
        y = geo.y() + geo.height() - window.height() - 48
        window.move(x, y)

    bridge.status_changed.connect(_set_status)
    bridge.response_ready.connect(_show_response)

    def _submit(text: str | None = None) -> None:
        query = (text if text is not None else prompt_input.text()).strip()
        if not query:
            return
        prompt_input.setText("")
        bridge.status_changed.emit("THINKING...", "#f59e0b")

        def _worker() -> None:
            try:
                ans = ask_ragnarok_api(query, base_url=base_url)
                bridge.status_changed.emit("JUNE • DONE", "#10b981")
                bridge.response_ready.emit(ans)
            except Exception as exc:
                bridge.status_changed.emit("ERROR", "#ef4444")
                bridge.response_ready.emit(f"Could not reach Ragnarok backend: {exc}")

        threading.Thread(target=_worker, daemon=True, name="ragnarok-overlay-ask").start()

    def _listen_once() -> None:
        bridge.status_changed.emit("LISTENING...", "#00f0ff")

        def _mic_worker() -> None:
            try:
                from ragnarok.skills import voice_listen
                text = voice_listen.run({"duration_sec": 5})
                cleaned = (text or "").strip()
                if cleaned and not cleaned.lower().startswith("error"):
                    bridge.prompt_captured.emit(cleaned)
                else:
                    bridge.status_changed.emit("JUNE • READY", "#00f0ff")
            except Exception as exc:
                bridge.status_changed.emit("MIC ERROR", "#ef4444")
                bridge.response_ready.emit(str(exc))

        threading.Thread(target=_mic_worker, daemon=True, name="ragnarok-overlay-mic").start()

    bridge.prompt_captured.connect(lambda t: (prompt_input.setText(t), _submit(t)))
    prompt_input.returnPressed.connect(lambda: _submit())
    send_btn.clicked.connect(lambda: _submit())
    mic_btn.clicked.connect(_listen_once)

    esc_shortcut = QShortcut(QKeySequence("Escape"), window)
    esc_shortcut.activated.connect(window.close)

    window.adjustSize()
    _position_bottom_center()
    window.show()
    window.raise_()
    window.activateWindow()
    prompt_input.setFocus()

    if initial_prompt.strip():
        QTimer.singleShot(120, lambda: _submit(initial_prompt.strip()))
    elif auto_listen:
        QTimer.singleShot(150, _listen_once)

    return int(app.exec())


def main() -> None:
    parser = argparse.ArgumentParser(description="Ragnarok Floating Assistant Overlay Pill")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--prompt", default="", help="Optional initial prompt to submit immediately")
    parser.add_argument("--listen", action="store_true", help="Start listening on the mic immediately")
    parser.add_argument("--check", action="store_true", help="Print overlay availability and exit")
    args = parser.parse_args()

    if args.check:
        print({"overlay_available": is_overlay_available()})
        return
    if not is_overlay_available():
        print("PyQt6 is not installed. Run: .venv/bin/pip install PyQt6", file=sys.stderr)
        sys.exit(1)

    sys.exit(
        launch_overlay(
            base_url=f"http://127.0.0.1:{args.port}",
            initial_prompt=args.prompt,
            auto_listen=args.listen,
        )
    )


if __name__ == "__main__":
    main()
