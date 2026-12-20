"""
ragnarok/ui/server.py
─────────────────────
Server entry point for launching the Ragnarok UI.
Runs uvicorn on localhost (127.0.0.1) only.
"""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
import uvicorn

from ragnarok.ui.app import app, ACTIVE_TOKEN, state

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def check_bind_safety(host: str) -> None:
    """Refuse non-loopback binds unless explicitly opted in (OpenUltron parity)."""
    normalized = (host or "").strip().strip("[]").lower()
    if normalized not in _LOOPBACK_HOSTS and os.environ.get("RAGNAROK_ALLOW_REMOTE_BIND") != "1":
        print(
            f"SECURITY ERROR: Refusing to bind Ragnarok to non-loopback host '{host}'. "
            "Use Tailscale Serve + paired phone key, or set RAGNAROK_ALLOW_REMOTE_BIND=1 explicitly.",
            file=sys.stderr,
        )
        sys.exit(1)


def start_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    open_browser: bool = True,
) -> None:
    """Launch the Ragnarok FastAPI web interface with loopback bind guard."""
    check_bind_safety(host)
    # Use URL fragment (#token=) so the token is never sent in HTTP request logs or Referer headers
    url = f"http://{host}:{port}/#token={ACTIVE_TOKEN}"
    print("=" * 64)
    print("  RAGNAROK LOCAL AI AGENT -- WEB INTERFACE (PHASE 7)")
    print("=" * 64)
    print(f"  Interface URL  : http://{host}:{port}/")
    print(f"  Security Token : (active — stored in db/ui_token.txt)")
    print(f"  Binding        : {host}:{port}")
    print("=" * 64)
    print("  Press Ctrl+C to stop the server.")
    print()

    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    state.automations.start()
    try:
        uvicorn.run(app, host=host, port=port, log_level="info")
    finally:
        state.automations.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the Ragnarok Web UI")
    parser.add_argument("--host", default="127.0.0.1", help="Host IP (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open browser")
    args = parser.parse_args()

    start_server(host=args.host, port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
