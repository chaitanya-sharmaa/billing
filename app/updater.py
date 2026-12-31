"""Lightweight, offline-safe GitHub Releases update checker."""

from __future__ import annotations

import json
import re
import threading
import urllib.request
from typing import Callable, Optional, Tuple

LATEST_RELEASE_API = "https://api.github.com/repos/chaitanya-sharmaa/billing/releases/latest"
LATEST_DOWNLOAD_URL = (
    "https://github.com/chaitanya-sharmaa/billing/releases/latest/download/SaiYatraCargoBilling_Setup.zip"
)
RELEASES_PAGE_URL = "https://github.com/chaitanya-sharmaa/billing/releases/latest"


def _parse_version(text: str) -> Tuple[int, ...]:
    nums = re.findall(r"\d+", text or "")
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums[:4])


def is_newer_version(latest: str, current: str) -> bool:
    """Return True if ``latest`` semantic version is strictly greater than ``current``."""
    return _parse_version(latest) > _parse_version(current)


def fetch_latest_release(current_version: str, timeout: float = 5.0) -> Optional[Tuple[str, str]]:
    """Return ``(latest_version, download_url)`` if a newer release exists, else ``None``."""
    req = urllib.request.Request(
        LATEST_RELEASE_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"SaiYatraCargoBilling/{current_version}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    tag = str(data.get("tag_name") or "").strip()
    if not tag or not is_newer_version(tag, current_version):
        return None

    download_url = str(data.get("html_url") or RELEASES_PAGE_URL)
    assets = data.get("assets") or []
    for preferred in ("SaiYatraCargoBilling_Setup.zip", "SaiYatraCargoBilling_Setup.exe"):
        for asset in assets:
            if asset.get("name") == preferred and asset.get("browser_download_url"):
                return (tag.lstrip("vV"), str(asset["browser_download_url"]))
    for asset in assets:
        name = str(asset.get("name") or "").lower()
        if name.endswith(".zip") and asset.get("browser_download_url"):
            return (tag.lstrip("vV"), str(asset["browser_download_url"]))

    return (tag.lstrip("vV"), download_url)


def check_for_updates_async(
    current_version: str,
    on_update: Callable[[str, str], None],
) -> None:
    """Check GitHub Releases in a daemon thread; call ``on_update(version, url)`` only if newer."""

    def _worker() -> None:
        result = fetch_latest_release(current_version)
        if result is not None:
            latest_ver, url = result
            on_update(latest_ver, url)

    threading.Thread(target=_worker, name="update-checker", daemon=True).start()
