"""
webclaw subprocess wrapper — ported from 自己ASIN监控-webclaw/main.py fetch_page().

Handles:
  - Browser fingerprint rotation (safari-ios → chrome → firefox)
  - CAPTCHA detection
  - Redirect detection
  - Retry with backoff
"""
import os
import re
import time
import subprocess
from bs4 import BeautifulSoup

from config import (
    WEBCLAW_BIN, WEBCLAW_TIMEOUT, WEBCLAW_RETRIES,
    WEBCLAW_BROWSERS, WEBCLAW_PROXY, WEBCLAW_COOKIE_FILE,
    WEBCLAW_EXTRA_FLAGS, AMAZON_BASE,
)
from delay_manager import delay_manager


def fetch_page(asin: str, marketplace: str = "amazon.com") -> tuple[BeautifulSoup | None, dict]:
    """Fetch an Amazon product detail page via webclaw.

    Rotates browser profiles across retries. safari-ios often bypasses
    CAPTCHAs that block desktop browsers.

    Returns (soup, meta) where meta contains diagnostic info.
    On total failure, returns (None, meta).
    """
    domain = marketplace or "amazon.com"
    url = f"https://www.{domain}/dp/{asin}"

    meta = {
        "browser": "",
        "retries": 0,
        "captcha": False,
        "redirected": False,
        "redirected_to": "",
        "duration_ms": 0,
        "errors": [],
    }

    for attempt in range(WEBCLAW_RETRIES):
        browser = WEBCLAW_BROWSERS[attempt % len(WEBCLAW_BROWSERS)]
        meta["browser"] = browser
        meta["retries"] = attempt

        cmd = [
            WEBCLAW_BIN,
            url,
            "--raw-html",
            "--timeout", str(WEBCLAW_TIMEOUT),
            "--browser", browser,
        ]

        if WEBCLAW_PROXY:
            cmd += ["--proxy", WEBCLAW_PROXY]

        if WEBCLAW_COOKIE_FILE and os.path.isfile(WEBCLAW_COOKIE_FILE):
            cmd += ["--cookie-file", WEBCLAW_COOKIE_FILE]

        cmd += WEBCLAW_EXTRA_FLAGS

        t0 = time.time()
        try:
            # Enforce delay BEFORE each request (not before the first attempt)
            if attempt > 0:
                delay_manager.wait_between_requests()

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=WEBCLAW_TIMEOUT + 15,
                encoding="utf-8",
                errors="replace",
            )
            meta["duration_ms"] = int((time.time() - t0) * 1000)

            if result.returncode == 0 and result.stdout.strip():
                html = result.stdout

                # Strip surrogate characters that break lxml
                html = html.encode("utf-8", errors="surrogateescape").decode(
                    "utf-8", errors="replace"
                )

                soup = BeautifulSoup(html, "lxml")

                # CAPTCHA detection
                if soup.select_one("form[action='/errors/validateCaptcha']"):
                    meta["captcha"] = True
                    meta["errors"].append(f"CAPTCHA detected with browser {browser}")
                    sleep_sec = 10 * (attempt + 1)
                    print(f"  webclaw [{browser}] attempt {attempt+1}: CAPTCHA, sleeping {sleep_sec}s...")
                    time.sleep(sleep_sec)
                    continue

                # Redirect detection via canonical URL
                canonical = soup.select_one("link[rel='canonical']")
                if canonical:
                    href = canonical.get("href", "")
                    m = re.search(r"/dp/([A-Z0-9]{10})", href)
                    if m and m.group(1) != asin:
                        meta["redirected"] = True
                        meta["redirected_to"] = m.group(1)

                return soup, meta

            # Non-zero return or empty stdout
            stderr_tail = result.stderr[-200:] if result.stderr else "(no stderr)"
            msg = f"rc={result.returncode}: {stderr_tail}"
            meta["errors"].append(msg)
            print(f"  webclaw [{browser}] attempt {attempt+1} failed: {msg}")
            time.sleep(5 * (attempt + 1))

        except subprocess.TimeoutExpired:
            meta["duration_ms"] = int((time.time() - t0) * 1000)
            meta["errors"].append(f"timeout after {WEBCLAW_TIMEOUT + 15}s")
            print(f"  webclaw [{browser}] attempt {attempt+1} timed out")
            time.sleep(3 * (attempt + 1))

        except FileNotFoundError:
            meta["errors"].append(f"webclaw binary not found: {WEBCLAW_BIN}")
            print(f"  [FATAL] webclaw binary not found at: {WEBCLAW_BIN}")
            return None, meta

        except Exception as e:
            meta["duration_ms"] = int((time.time() - t0) * 1000)
            meta["errors"].append(str(e))
            print(f"  webclaw [{browser}] attempt {attempt+1} error: {e}")
            time.sleep(3 * (attempt + 1))

    return None, meta


def fetch_search_page(keyword: str, marketplace: str = "amazon.com",
                      page: int = 1) -> tuple[BeautifulSoup | None, dict]:
    """Fetch an Amazon search results page via webclaw."""
    from urllib.parse import quote

    domain = marketplace or "amazon.com"
    url = f"https://www.{domain}/s?k={quote(keyword)}&ref=nb_sb_noss"
    if page > 1:
        url += f"&page={page}"

    meta = {"browser": "", "retries": 0, "captcha": False, "duration_ms": 0, "errors": []}

    for attempt in range(WEBCLAW_RETRIES):
        browser = WEBCLAW_BROWSERS[attempt % len(WEBCLAW_BROWSERS)]
        meta["browser"] = browser
        meta["retries"] = attempt

        cmd = [
            WEBCLAW_BIN,
            url,
            "--raw-html",
            "--timeout", str(WEBCLAW_TIMEOUT),
            "--browser", browser,
        ]
        if WEBCLAW_PROXY:
            cmd += ["--proxy", WEBCLAW_PROXY]
        if WEBCLAW_COOKIE_FILE and os.path.isfile(WEBCLAW_COOKIE_FILE):
            cmd += ["--cookie-file", WEBCLAW_COOKIE_FILE]
        cmd += WEBCLAW_EXTRA_FLAGS

        t0 = time.time()
        try:
            if attempt > 0:
                delay_manager.wait_between_requests()

            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=WEBCLAW_TIMEOUT + 15, encoding="utf-8", errors="replace",
            )
            meta["duration_ms"] = int((time.time() - t0) * 1000)

            if result.returncode == 0 and result.stdout.strip():
                html = result.stdout
                html = html.encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace")
                soup = BeautifulSoup(html, "lxml")

                if soup.select_one("form[action='/errors/validateCaptcha']"):
                    meta["captcha"] = True
                    time.sleep(10 * (attempt + 1))
                    continue

                return soup, meta

            time.sleep(5 * (attempt + 1))

        except subprocess.TimeoutExpired:
            time.sleep(3 * (attempt + 1))
        except Exception as e:
            meta["errors"].append(str(e))
            time.sleep(3 * (attempt + 1))

    return None, meta
