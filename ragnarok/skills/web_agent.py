"""
ragnarok/skills/web_agent.py
────────────────────────────
Innovation #9 — Headless Autonomous Web Browser Agent

Uses Playwright (async Chromium) in headless mode.  An LLM-driven reasoning
loop decides which action to take next based on a pruned accessibility tree,
repeating until the task is solved or max_steps is reached.

Security:
  • Only http:// and https:// URLs are allowed.
  • Optional domain block-list to prevent navigation to disallowed sites.

Skill usage:
    run({"task": "Find the Python version on python.org",
         "url": "https://www.python.org",
         "max_steps": 10})
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import textwrap
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ragnarok.skills.registry import SkillManifest

logger = logging.getLogger(__name__)

# ── Action schema ─────────────────────────────────────────────────────────────

ALLOWED_ACTIONS = {
    "navigate",
    "click",
    "type",
    "press_key",
    "wait",
    "new_tab",
    "switch_tab",
    "close_tab",
    "list_tabs",
    "extract_text",
    "scroll",
    "done",
    "fail",
}

BLOCKED_DOMAINS: set[str] = set()   # extend via config if desired


def _is_safe_url(url: str) -> bool:
    """Block non-HTTP schemes, domain block-list, and SSRF targets (loopback/private/metadata)."""
    from ragnarok.safety.ssrf import SSRFBlockedError, check_ssrf

    url = (url or "").strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return False
    for blocked in BLOCKED_DOMAINS:
        if blocked.lower() in url.lower():
            return False
    try:
        check_ssrf(url)
        return True
    except SSRFBlockedError as exc:
        logger.warning("web_agent blocked SSRF URL '%s': %s", url, exc)
        return False


_SENSITIVE_FIELD_RE = re.compile(
    r"\b(password|passwd|passcode|pin|cvv|cvc|otp|card[- _]?number|credit[- _]?card|ssn|routing[- _]?number)\b",
    re.IGNORECASE,
)


async def _extract_som_elements(page: Any, max_elements: int = 150) -> str:
    """
    Set-of-Mark (SoM) interactive DOM indexer.
    Filters out hidden/opacity:0/disabled/off-screen elements and excludes password
    inputs so credentials are never surfaced to models.
    """
    js = """(maxItems) => {
        const selectors = [
            'a', 'button', 'input', 'textarea', 'select',
            '[role="button"]', '[role="link"]', '[role="textbox"]',
            '[aria-label]', 'ytd-video-renderer a#video-title'
        ].join(', ');
        const seen = new Set();
        const els = Array.from(document.querySelectorAll(selectors));
        const out = [];
        let idx = 1;
        for (const el of els) {
            if (idx > maxItems) break;
            if (seen.has(el)) continue;
            seen.add(el);
            const tag = el.tagName.toLowerCase();
            if (tag === 'input' && (el.getAttribute('type') || '').toLowerCase() === 'password') continue;
            if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
            const style = window.getComputedStyle(el);
            if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity || '1') <= 0.01) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width <= 0 || rect.height <= 0) continue;
            if (rect.bottom < 0 || rect.top > window.innerHeight * 2) continue;
            const id = 'e' + idx++;
            el.setAttribute('data-ragnarok-id', id);
            const label = (
                el.getAttribute('aria-label')
                || el.innerText
                || el.getAttribute('title')
                || el.getAttribute('placeholder')
                || el.getAttribute('name')
                || ''
            ).trim().replace(/\\s+/g, ' ').slice(0, 70);
            out.push(`[${id}] <${tag}> ${label || '(unlabeled)'}`);
        }
        return out.join('\\n');
    }"""
    try:
        res = await page.evaluate(js, max_elements)
        return str(res or "")
    except Exception:
        return ""


def _detect_human_gate(tree_text: str, url: str) -> str | None:
    """Detect CAPTCHA, 2FA, or anti-bot gates that require human takeover."""
    combined = f"{url}\n{tree_text}".lower()
    markers = ("captcha", "verify you are human", "cloudflare turnstile", "recaptcha", "hcaptcha", "two-factor")
    for m in markers:
        if m in combined:
            return f"HUMAN_TAKEOVER_REQUIRED: Detected '{m}' gate on {url}. Please complete verification in an interactive browser."
    return None


async def _extract_a11y_tree(page: Any, max_tokens: int = 500) -> str:
    """
    Extract actionable elements from the page accessibility tree.
    Returns a compact text representation pruned to ~max_tokens characters.
    """
    try:
        snapshot = await page.accessibility.snapshot()
        lines: list[str] = []

        def _walk(node: dict | None, depth: int = 0) -> None:
            if not node or depth > 6:
                return
            role = node.get("role", "")
            name = node.get("name", "")
            value = node.get("value", "")

            # Only include actionable or informative roles
            if role in (
                "link", "button", "textbox", "combobox", "checkbox",
                "radio", "menuitem", "tab", "heading", "StaticText",
                "text", "paragraph",
            ) and name:
                indent = "  " * depth
                label = name[:80]
                if value:
                    label += f" (value={value[:40]})"
                lines.append(f"{indent}[{role}] {label}")

            for child in node.get("children", []):
                _walk(child, depth + 1)

        _walk(snapshot)
        tree_text = "\n".join(lines)
        # Prune to max_tokens characters
        if len(tree_text) > max_tokens * 4:
            tree_text = tree_text[: max_tokens * 4] + "\n... (truncated)"
        return tree_text or "(empty accessibility tree)"
    except Exception as exc:
        logger.warning("a11y tree extraction failed: %s", exc)
        return "(accessibility tree unavailable)"


# ── BrowserSession ────────────────────────────────────────────────────────────

class BrowserSession:
    """Wraps a Playwright browser lifecycle."""

    def __init__(
        self,
        headless: bool = True,
        timeout_ms: int = 30_000,
        user_data_dir: str | None = None,
        cdp_url: str | None = None,
    ) -> None:
        self.headless = headless
        self.timeout_ms = timeout_ms
        self.user_data_dir = user_data_dir
        self.cdp_url = cdp_url
        self._playwright: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._is_cdp: bool = False
        self.page: Any = None

    async def start(self) -> None:
        """Launch Chromium (or attach via CDP / persistent profile) and open a page."""
        from playwright.async_api import async_playwright  # noqa: PLC0415
        self._playwright = await async_playwright().start()

        # 1. Try attaching to user's already-running Chrome via CDP if configured/listening
        if self.cdp_url:
            try:
                self._browser = await self._playwright.chromium.connect_over_cdp(self.cdp_url)
                self._is_cdp = True
                contexts = self._browser.contexts
                self._context = contexts[0] if contexts else await self._browser.new_context()
                pages = self._context.pages
                self.page = pages[-1] if pages else await self._context.new_page()
                self.page.set_default_timeout(self.timeout_ms)
                logger.info("Attached to live Chrome over CDP: %s", self.cdp_url)
                return
            except Exception as exc:
                logger.debug("CDP attach skipped (%s): %s", self.cdp_url, exc)

        # 2. Persistent visible profile (keeps YouTube/Google logins & cookies across turns)
        use_sandbox = os.environ.get("RAGNAROK_CHROMIUM_NO_SANDBOX") != "1"
        if self.user_data_dir:
            profile_path = Path(self.user_data_dir).expanduser()
            profile_path.mkdir(parents=True, exist_ok=True)
            launch_kwargs: dict[str, Any] = {
                "user_data_dir": str(profile_path),
                "headless": self.headless,
                "chromium_sandbox": use_sandbox,
                "args": ["--start-maximized", "--hide-crash-restore-bubble"],
                "viewport": None,
            }
            if Path("/opt/google/chrome/chrome").exists():
                launch_kwargs["executable_path"] = "/opt/google/chrome/chrome"
            self._context = await self._playwright.chromium.launch_persistent_context(**launch_kwargs)
            pages = self._context.pages
            self.page = pages[0] if pages else await self._context.new_page()
            self.page.set_default_timeout(self.timeout_ms)
            logger.info("BrowserSession started persistent profile (headless=%s)", self.headless)
            return

        # 3. Standard ephemeral Chromium launch with sandbox enabled by default
        self._browser = await self._playwright.chromium.launch(
            headless=self.headless,
            chromium_sandbox=use_sandbox,
            args=["--hide-crash-restore-bubble"],
        )
        self.page = await self._browser.new_page()
        self.page.set_default_timeout(self.timeout_ms)
        logger.debug("BrowserSession started (headless=%s)", self.headless)

    async def stop(self) -> None:
        """Close browser/context and playwright instance."""
        try:
            if self._context and not self._is_cdp:
                await self._context.close()
            if self._browser and not self._is_cdp:
                await self._browser.close()
            if self._playwright:
                await self._playwright.stop()
        except Exception as exc:
            logger.warning("BrowserSession stop error: %s", exc)

    async def navigate(self, url: str) -> str:
        if not _is_safe_url(url):
            return f"BLOCKED: unsafe URL '{url}'"
        try:
            resp = await self.page.goto(url, wait_until="domcontentloaded")
            status = resp.status if resp else "?"
            return f"Navigated to {url} (HTTP {status})"
        except Exception as exc:
            return f"Navigation failed: {exc}"

    async def click(self, selector_or_text: str) -> str:
        try:
            clean = selector_or_text.strip().strip("[]")
            if clean.startswith("e") and clean[1:].isdigit():
                som_sel = f'[data-ragnarok-id="{clean}"]'
                loc = self.page.locator(som_sel).first
                try:
                    await loc.scroll_into_view_if_needed(timeout=2000)
                except Exception:
                    pass
                await self.page.click(som_sel, timeout=5000)
                return f"Clicked Set-of-Mark element '{clean}'"
            escaped_aria = json.dumps(selector_or_text)
            # Strategy ladder across main frame and child iframes
            scopes = [self.page] + list(getattr(self.page, "frames", []) or [])
            for scope in scopes:
                for attempt in (
                    lambda s=scope: s.get_by_role("button", name=selector_or_text).first.click(timeout=3000),
                    lambda s=scope: s.get_by_role("link", name=selector_or_text).first.click(timeout=3000),
                    lambda s=scope: s.get_by_text(selector_or_text, exact=False).first.click(timeout=3000),
                    lambda s=scope: s.locator(f"[aria-label*={escaped_aria} i]").first.click(timeout=3000),
                    lambda s=scope: s.click(selector_or_text, timeout=3000),
                ):
                    try:
                        await attempt()
                        return f"Clicked '{selector_or_text}'"
                    except Exception:
                        continue
            return f"Click failed: element '{selector_or_text}' not found or not clickable"
        except Exception as exc:
            return f"Click failed: {exc}"

    async def type_text(self, selector_or_text: str, text: str, press_enter: bool = True) -> str:
        # Refuse typing into password / PIN / OTP / card fields (OWASP LLM06)
        if _SENSITIVE_FIELD_RE.search(selector_or_text or ""):
            return f"BLOCKED: Refusing to type into sensitive credential/payment field '{selector_or_text}'."
        try:
            clean = selector_or_text.strip().strip("[]")
            filled = False
            if clean.startswith("e") and clean[1:].isdigit():
                som_sel = f'[data-ragnarok-id="{clean}"]'
                inp_type = await self.page.locator(som_sel).first.get_attribute("type") or ""
                if inp_type.lower() == "password":
                    return f"BLOCKED: Refusing to type into password input '{clean}'."
                await self.page.fill(som_sel, text, timeout=5000)
                filled = True
            else:
                for attempt in (
                    lambda: self.page.get_by_placeholder(selector_or_text, exact=False).first.fill(text, timeout=4000),
                    lambda: self.page.get_by_label(selector_or_text, exact=False).first.fill(text, timeout=4000),
                    lambda: self.page.get_by_text(selector_or_text, exact=False).first.fill(text, timeout=4000),
                    lambda: self.page.fill(selector_or_text, text, timeout=5000),
                ):
                    try:
                        await attempt()
                        filled = True
                        break
                    except Exception:
                        continue
            if not filled:
                return f"Type failed: input '{selector_or_text}' not found"
            if press_enter:
                try:
                    await self.page.keyboard.press("Enter")
                except Exception:
                    pass
            return f"Typed '{text}' into '{selector_or_text}'" + (" and pressed Enter" if press_enter else "")
        except Exception as exc:
            return f"Type failed: {exc}"

    async def press_key(self, key: str) -> str:
        try:
            await self.page.keyboard.press(key.strip() or "Enter")
            return f"Pressed key '{key}'"
        except Exception as exc:
            return f"Key press failed: {exc}"

    async def wait(self, seconds: float = 1.5) -> str:
        secs = max(0.2, min(float(seconds), 10.0))
        await asyncio.sleep(secs)
        return f"Waited {secs:.1f}s"

    async def new_tab(self, url: str = "") -> str:
        if self._context is None:
            return "New tab failed: no active browser context"
        self.page = await self._context.new_page()
        self.page.set_default_timeout(self.timeout_ms)
        if url:
            return await self.navigate(url)
        return "Opened new browser tab"

    async def switch_tab(self, index: int = 0) -> str:
        if self._context is None:
            return "Switch tab failed: no active browser context"
        pages = self._context.pages
        if not pages:
            return "No open tabs"
        idx = max(0, min(int(index), len(pages) - 1))
        self.page = pages[idx]
        try:
            await self.page.bring_to_front()
        except Exception:
            pass
        return f"Switched to tab {idx + 1}: {self.page.url}"

    async def close_tab(self, index: int | None = None) -> str:
        if self._context is None:
            return "Close tab failed: no active browser context"
        pages = self._context.pages
        if not pages:
            return "No open tabs to close"
        if index is None:
            target = self.page if self.page in pages else pages[-1]
            tab_num = pages.index(target) + 1
        else:
            zero_idx = int(index) - 1
            if zero_idx < 0 or zero_idx >= len(pages):
                return f"Tab {index} not found (open tabs: 1–{len(pages)})"
            target = pages[zero_idx]
            tab_num = zero_idx + 1
        closed_url = target.url
        await target.close()
        remaining = self._context.pages
        if remaining:
            self.page = remaining[min(tab_num - 1, len(remaining) - 1)]
            try:
                await self.page.bring_to_front()
            except Exception:
                pass
            return f"Closed tab {tab_num} ({closed_url}). Remaining: {len(remaining)} tab(s), active: {self.page.url}"
        self.page = None
        return f"Closed tab {tab_num} ({closed_url}). No tabs remaining."

    async def list_tabs(self) -> str:
        if self._context is None or not self._context.pages:
            return "No open tabs"
        lines = []
        for i, p in enumerate(self._context.pages, start=1):
            marker = " [active]" if p == self.page else ""
            lines.append(f"{i}: {p.url}{marker}")
        return "Open tabs:\n" + "\n".join(lines)

    async def search_in_page(self, query: str) -> str:
        q = (query or "").strip()
        if not q:
            return "Search failed: empty query"
        selectors = [
            'input[type="search"]',
            'input[name="search_query"]',
            'input[name="q"]',
            'textarea[name="q"]',
            '[role="searchbox"]',
            'input[placeholder*="search" i]',
            'input[aria-label*="search" i]',
            'input[name*="search" i]',
        ]
        for sel in selectors:
            try:
                loc = self.page.locator(sel).first
                if await loc.count() > 0 and await loc.is_visible():
                    await loc.click(timeout=3000)
                    await loc.fill(q, timeout=3000)
                    await loc.press("Enter", timeout=3000)
                    try:
                        await self.page.wait_for_timeout(1200)
                    except Exception:
                        pass
                    return f"Searched for '{q}' on {self.page.url}"
            except Exception:
                continue
        return f"Could not find a visible search box on {self.page.url}"

    async def extract_text(self) -> str:
        try:
            text = await self.page.inner_text("body")
            # Return first 2000 chars
            return text.strip()[:2000]
        except Exception as exc:
            return f"Extract failed: {exc}"

    async def scroll(self, direction: str = "down") -> str:
        delta = 600 if direction == "down" else -600
        await self.page.evaluate(f"window.scrollBy(0, {delta})")
        return f"Scrolled {direction}"


# ── WebAgentLoop ──────────────────────────────────────────────────────────────

class WebAgentLoop:
    """
    Multi-step LLM-driven reasoning loop over a Playwright browser session.
    """

    ACTION_SYSTEM = textwrap.dedent("""\
        You are an autonomous web browsing agent controlling a live browser. You receive:
          1. The user's task
          2. The current page URL
          3. The accessibility tree + Set-of-Mark interactive elements ([e1], [e2], ...)

        Decide the SINGLE best next action and respond ONLY with valid JSON:
        {
          "action": "<one of: navigate | click | type | press_key | scroll | wait | new_tab | switch_tab | close_tab | list_tabs | extract_text | done | fail>",
          "target": "<URL, [eN] ID, button/link text, aria-label, CSS selector, key name, or down/up>",
          "text": "<text to type — only for 'type' action>",
          "press_enter": true,
          "reason": "<one sentence why>"
        }

        Tips:
        - Prefer [eN] element IDs from Interactive Elements when visible.
        - On YouTube: search input is usually input[name="search_query"] or [eN] Search; after typing, press_enter submits search. Click a video title link to play it; click Like/Subscribe buttons by their [eN] or aria-label.
        - When the requested action(s) are complete, use action "done" and put a concise summary in "reason".
        - If blocked by login/CAPTCHA, use "fail" or explain in "reason".
    """)

    def __init__(self, model: str | None = None) -> None:
        from ragnarok.config import settings  # late import
        self._explicit_model = model
        self.model = model or settings.model_main

    def _decide(self, task: str, url: str, tree: str, history: str) -> dict:
        """Ask the LLM to decide the next action."""
        from ragnarok import llm  # late import
        chosen_model = self._explicit_model or llm.select_model_for_task(task, task_type="fast")
        user_msg = (
            f"Task: {task}\n"
            f"Current URL: {url}\n"
            f"Accessibility tree:\n{tree}\n"
        )
        if history:
            user_msg += f"\nAction history:\n{history[-600:]}"

        try:
            raw = llm.chat(
                messages=[
                    {"role": "system", "content": self.ACTION_SYSTEM},
                    {"role": "user",   "content": user_msg},
                ],
                model=chosen_model,
                temperature=0.1,
            ) or "{}"
        except Exception as exc:
            logger.warning("WebAgent LLM call failed: %s", exc)
            return {"action": "fail", "reason": str(exc)}

        # llm.chat returns ChatResult; extract .content
        if hasattr(raw, "content"):
            raw = raw.content or "{}"

        # Parse JSON — handle markdown fences
        json_str = raw
        if "```" in raw:
            for part in raw.split("```"):
                if "{" in part:
                    json_str = part.strip().lstrip("json").strip()
                    break
        try:
            return json.loads(json_str)
        except Exception:
            # Try to extract JSON from text
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(raw[start:end])
                except Exception:
                    pass
            return {"action": "fail", "reason": f"LLM returned non-JSON: {raw[:200]}"}

    async def _try_fast_action(self, session: BrowserSession, task: str) -> str | None:
        """Zero-LLM fast path for direct single-action browser commands."""
        raw = task.strip()
        low = raw.lower()
        if not session.page:
            return None
        if re.fullmatch(r"(?:please\s+)?(?:list|show)(?:\s+all)?(?:\s+open)?\s+tabs", low):
            return await session.list_tabs()
        m_close = re.fullmatch(r"(?:please\s+)?close(?:\s+the)?(?:\s+tab(?:\s+(\d+))?|(?:\s+(\d+)(?:st|nd|rd|th)?\s+tab)|(?:\s+(?:current|this)\s+tab))", low)
        if m_close:
            num = m_close.group(1) or m_close.group(2)
            return await session.close_tab(int(num) if num else None)
        m_tab = re.fullmatch(r"(?:please\s+)?(?:switch|go)(?:\s+to)?\s+tab\s+(\d+)|tab\s+(\d+)", low)
        if m_tab:
            num = int(m_tab.group(1) or m_tab.group(2))
            return await session.switch_tab(max(0, num - 1))
        if re.fullmatch(r"(?:please\s+)?scroll\s+(?:down(?:\s+a\s+bit)?|to\s+bottom)", low):
            return await session.scroll("down")
        if re.fullmatch(r"(?:please\s+)?scroll\s+(?:up(?:\s+a\s+bit)?|to\s+top)", low):
            return await session.scroll("up")
        if re.fullmatch(r"(?:please\s+)?(?:pause|resume)(?:\s+(?:the\s+)?video)?", low):
            return await session.press_key("k")
        if re.fullmatch(r"(?:please\s+)?(?:mute|unmute)(?:\s+(?:the\s+)?video)?", low):
            return await session.press_key("m")
        if re.fullmatch(r"(?:please\s+)?fullscreen", low):
            return await session.press_key("f")
        if re.fullmatch(r"(?:please\s+)?like(?:\s+(?:this|the)\s+video)?", low):
            return await session.click('like this video')
        if re.fullmatch(r"(?:please\s+)?subscribe(?:\s+to\s+(?:this\s+)?channel)?", low):
            return await session.click('Subscribe')
        if re.fullmatch(r"(?:please\s+)?next\s+video", low):
            return await session.click('a.ytp-next-button')
        m_search = re.match(
            r"^(?:(?:on\s+(?:the\s+)?(?:visible|shared|current)?\s*screen|in\s+(?:the\s+)?(?:app|application|page|browser))[,\s]+)?(?:can\s+you\s+)?(?:please\s+)?search(?:\s+for)?\s+(.+?)(?:\s+in\s+(?:the\s+)?(?:app|application|page|browser|screen))?$",
            raw,
            re.IGNORECASE,
        )
        if m_search:
            q = m_search.group(1).strip(" '\"?.")
            if q:
                res = await session.search_in_page(q)
                if not res.startswith("Could not find"):
                    return res
        m_press = re.match(r"^(?:please\s+)?press\s+(enter|return|escape|esc|tab|space|backspace|arrowup|arrowdown|arrowleft|arrowright)$", raw, re.IGNORECASE)
        if m_press:
            key_map = {"return": "Enter", "esc": "Escape", "space": "Space"}
            k = m_press.group(1)
            return await session.press_key(key_map.get(k.lower(), k.capitalize()))
        m_click = re.match(r"^(?:please\s+)?(?:click(?:\s+on)?|tap)\s+(.+?)\s*$", raw, re.IGNORECASE)
        if m_click:
            tgt = m_click.group(1).strip(" '\"?.")
            if tgt:
                return await session.click(tgt)
        return None

    async def _execute_loop(
        self,
        session: BrowserSession,
        task: str,
        start_url: str,
        max_steps: int = 10,
    ) -> str:
        """Execute multi-step reasoning against an already-started BrowserSession."""
        history_lines: list[str] = []
        if start_url and start_url.lower() != "current":
            nav_result = await session.navigate(start_url)
            history_lines.append(f"[navigate] {nav_result}")
        else:
            fast_res = await self._try_fast_action(session, task)
            if fast_res is not None:
                return f"Task completed: {fast_res}"

        for step in range(max_steps):
            url = session.page.url if session.page else start_url
            tree = await _extract_a11y_tree(session.page)
            som = await _extract_som_elements(session.page)
            gate = _detect_human_gate(tree, url)
            if gate:
                return gate
            from ragnarok.safety.prompt_injection import PromptInjectionDefender
            raw_obs = f"{tree}\n\nInteractive Elements (Set-of-Mark):\n{som}" if som else tree
            combined_obs = PromptInjectionDefender.wrap_untrusted(raw_obs, source=url)
            history = "\n".join(history_lines)

            decision = self._decide(task, url, combined_obs, history)
            action = decision.get("action", "fail")
            target = decision.get("target", "")
            text   = decision.get("text", "")
            reason = decision.get("reason", "")

            logger.debug(
                "WebAgent step %d: action=%s target=%s", step + 1, action, target
            )

            if action == "done":
                return f"Task completed: {reason}"

            if action == "fail":
                return f"Task failed: {reason}"

            if action == "navigate":
                result = await session.navigate(target)
            elif action == "click":
                result = await session.click(target)
            elif action == "type":
                press_enter = bool(decision.get("press_enter", True))
                result = await session.type_text(target, text, press_enter=press_enter)
            elif action == "press_key":
                result = await session.press_key(target)
            elif action == "wait":
                result = await session.wait(float(target or 1.5))
            elif action == "new_tab":
                result = await session.new_tab(target)
            elif action == "switch_tab":
                result = await session.switch_tab(max(0, int(target or 1) - 1))
            elif action == "close_tab":
                idx = int(target) if str(target or "").strip().isdigit() else None
                result = await session.close_tab(idx)
            elif action == "list_tabs":
                result = await session.list_tabs()
            elif action == "extract_text":
                result = await session.extract_text()
            elif action == "scroll":
                result = await session.scroll(target or "down")
            else:
                result = f"Unknown action '{action}'"

            history_lines.append(f"[{action}] {result[:200]}")

        return f"Max steps ({max_steps}) reached without completing task."

    async def run_async(
        self,
        task: str,
        start_url: str,
        max_steps: int = 10,
    ) -> str:
        """Run the browser agent loop asynchronously."""
        from ragnarok.config import settings  # late import
        headless = getattr(settings, "web_agent_headless", True)
        timeout_ms = int(getattr(settings, "web_agent_timeout_sec", 30)) * 1000

        session = BrowserSession(headless=headless, timeout_ms=timeout_ms)
        await session.start()
        try:
            return await self._execute_loop(session, task, start_url, max_steps)
        finally:
            await session.stop()

    def run_sync(self, task: str, start_url: str, max_steps: int = 10) -> str:
        """Synchronous wrapper — runs the async loop in a new event loop."""
        loop = None
        try:
            loop = asyncio.new_event_loop()
            return loop.run_until_complete(
                self.run_async(task, start_url, max_steps)
            )
        except Exception as exc:
            logger.exception("WebAgentLoop.run_sync failed: %s", exc)
            return f"ERROR: {exc}"
        finally:
            if loop is not None:
                loop.close()


# ── Singleton ─────────────────────────────────────────────────────────────────

_web_agent: WebAgentLoop | None = None


def get_web_agent() -> WebAgentLoop:
    """Return the module-level WebAgentLoop singleton."""
    global _web_agent
    if _web_agent is None:
        _web_agent = WebAgentLoop()
    return _web_agent


class _LiveBrowserRunner:
    """Keeps one visible persistent BrowserSession alive on a background asyncio loop."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._session: BrowserSession | None = None

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is not None and not self._loop.is_closed():
            return self._loop
        ready = threading.Event()

        def _runner() -> None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            ready.set()
            loop.run_forever()

        self._thread = threading.Thread(target=_runner, daemon=True, name="ragnarok-live-browser")
        self._thread.start()
        ready.wait(timeout=5)
        assert self._loop is not None
        return self._loop

    def is_active(self) -> bool:
        try:
            return bool(self._session and self._session.page and not self._session.page.is_closed())
        except Exception:
            return False

    async def _ensure_session(self) -> BrowserSession:
        if self._session and self._session.page:
            try:
                if not self._session.page.is_closed():
                    return self._session
            except Exception:
                pass
        from ragnarok.config import settings
        timeout_ms = int(getattr(settings, "web_agent_timeout_sec", 30)) * 1000
        cdp_url = os.environ.get("RAGNAROK_CHROME_CDP_URL", "http://127.0.0.1:9222")
        profile_dir = os.environ.get("RAGNAROK_BROWSER_PROFILE", "~/.ragnarok/browser_profile")
        session = BrowserSession(
            headless=False,
            timeout_ms=timeout_ms,
            user_data_dir=profile_dir,
            cdp_url=cdp_url,
        )
        await session.start()
        self._session = session
        return session

    def run_task(self, task: str, url: str = "", max_steps: int = 12) -> str:
        with self._lock:
            loop = self._ensure_loop()

            async def _exec() -> str:
                session = await self._ensure_session()
                agent = get_web_agent()
                return await agent._execute_loop(session, task=task, start_url=url, max_steps=max_steps)

            fut = asyncio.run_coroutine_threadsafe(_exec(), loop)
            return fut.result(timeout=180)


_live_runner: _LiveBrowserRunner | None = None


def get_live_browser() -> _LiveBrowserRunner:
    """Return the module-level persistent live browser runner."""
    global _live_runner
    if _live_runner is None:
        _live_runner = _LiveBrowserRunner()
    return _live_runner


def is_live_browser_active() -> bool:
    """Return True if a live visible browser page is currently open."""
    return _live_runner is not None and _live_runner.is_active()


def run_live(args: dict) -> str:
    """Execute a multi-step interactive browser task in the persistent visible browser."""
    task = str(args.get("task", "")).strip()
    url = str(args.get("url", "")).strip()
    max_steps = int(args.get("max_steps", 12))
    if not task:
        return "ERROR: 'task' parameter is required."
    if url and url.lower() != "current" and not _is_safe_url(url):
        return f"ERROR: URL '{url}' is not allowed (must be http/https)."
    try:
        return get_live_browser().run_task(task=task, url=url, max_steps=max_steps)
    except Exception as exc:
        logger.exception("web_agent.run_live failed: %s", exc)
        return f"ERROR: {exc}"


# ── Skill registration ────────────────────────────────────────────────────────

MANIFEST = SkillManifest(
    name="web_agent",
    description=(
        "Autonomous web browser agent powered by Playwright + LLM. "
        "Opens a visible persistent browser (or attaches to Chrome CDP), searches sites, "
        "plays videos, clicks buttons (like, subscribe, links), scrolls, fills forms, and reads pages."
    ),
    risk_level="high",
    required_permissions=["network", "browser"],
    parameters={
        "task": {
            "type": "string",
            "description": "The browsing task to accomplish (e.g. 'Search lofi beats on YouTube, play the first video, and like it')",
        },
        "url": {
            "type": "string",
            "description": "Starting URL (http:// or https://), or 'current' to act on the currently open browser tab",
        },
        "max_steps": {
            "type": "integer",
            "description": "Maximum browser actions before stopping (default 12)",
        },
        "live": {
            "type": "boolean",
            "description": "If true, use the persistent visible browser window instead of ephemeral headless mode",
        },
    },
    required=["task", "url"],
)


def run(args: dict) -> str:
    """
    Skill entry-point for web_agent.

    Args:
        args: dict with keys:
            task     (str, required): The browsing task description.
            url      (str, optional): Starting URL or 'current' for live browser.
            max_steps (int, optional): Max steps, default 10.
            live     (bool, optional): Use persistent visible browser.

    Returns:
        str: Final answer or error message.
    """
    task = str(args.get("task", "")).strip()
    url  = str(args.get("url",  "")).strip()
    max_steps = int(args.get("max_steps", 10))
    use_live = bool(args.get("live", False)) or url.lower() == "current"

    if not task:
        return "ERROR: 'task' parameter is required."
    if use_live:
        return run_live({"task": task, "url": url, "max_steps": max_steps})
    if not url:
        return "ERROR: 'url' parameter is required."
    if not _is_safe_url(url):
        return f"ERROR: URL '{url}' is not allowed (must be http/https)."

    try:
        agent = get_web_agent()
        return agent.run_sync(task=task, start_url=url, max_steps=max_steps)
    except Exception as exc:
        logger.exception("web_agent skill failed: %s", exc)
        return f"ERROR: {exc}"
