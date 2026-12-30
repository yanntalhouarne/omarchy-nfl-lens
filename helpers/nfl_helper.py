#!/usr/bin/env python3
"""NFLLens hardened NFL schedule, live score, stats, standings, and logo helper.

Fetches public read-only NFL data strictly over HTTPS from fixed origins:
  - https://site.api.espn.com                    (scoreboard, schedules, game summaries, standings)
  - https://site.web.api.espn.com                (player search, stats, gamelogs, ESPN leaders fallback)
  - https://pub-api-ro.fantasysports.yahoo.com   (Yahoo Fantasy Football top player rankings)
  - https://www.pro-football-reference.com       (player ID lookup CSV)
  - https://a.espncdn.com                        (hardcoded 32-team transparent PNG logos cached locally)

All network reads enforce TLS verification, refuse redirects, bound response
sizes and wall-clock deadlines, and store config atomically with 0600 perms.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime
import http.client
import io
import json
import os
import re
import socket
import ssl
import stat
import struct
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Any

ESPN_HOST = "site.api.espn.com"
ESPN_WEB_HOST = "site.web.api.espn.com"
ESPN_BASE = f"https://{ESPN_HOST}/apis/site/v2/sports/football/nfl"
ESPN_STANDINGS_URL = f"https://{ESPN_HOST}/apis/v2/sports/football/nfl/standings"
ESPN_PLAYER_SEARCH_URL = f"https://{ESPN_WEB_HOST}/apis/common/v3/search"
ESPN_ATHLETE_BASE = f"https://{ESPN_WEB_HOST}/apis/common/v3/sports/football/nfl/athletes"
ESPN_TOP_PASSERS_URL = (
    f"https://{ESPN_WEB_HOST}/apis/common/v3/sports/football/nfl/statistics/byathlete"
    "?region=us&lang=en&contentorigin=espn&isqualified=true&page=1&limit=20&sort=passing.passingYards:desc"
)
YAHOO_FANTASY_HOST = "pub-api-ro.fantasysports.yahoo.com"
YAHOO_TOP_PLAYERS_URL = (
    f"https://{YAHOO_FANTASY_HOST}/fantasy/v2/game/nfl/"
    "players;sort=AR;sort_type=season;count=20/stats;type=season?format=json"
)
YAHOO_TOP_PLAYERS_LASTSEASON_URL = (
    f"https://{YAHOO_FANTASY_HOST}/fantasy/v2/game/nfl/"
    "players;sort=AR;sort_type=lastseason;count=20/stats;type=lastseason?format=json"
)
LOGO_CDN_HOST = "a.espncdn.com"
PFR_HOST = "www.pro-football-reference.com"
PFR_INDEX_URL = f"https://{PFR_HOST}/short/inc/players_search_list.csv"

MAX_RESPONSE_BYTES = 3 * 1024 * 1024
MAX_PFR_CACHE_BYTES = 6 * 1024 * 1024
MAX_DECOMPRESSED_BYTES = 12 * 1024 * 1024
MAX_LOGO_BYTES = 256 * 1024
MAX_LOGO_DIMENSION = 1024
MAX_LOGO_PIXELS = 1024 * 1024
MAX_CONFIG_BYTES = 16 * 1024
MAX_FOLLOWED_TEAMS = 8
SCHEDULE_CACHE_TTL_SEC = 120
STATS_LIVE_CACHE_TTL_SEC = 25
STATS_POST_CACHE_TTL_SEC = 3600
STANDINGS_CACHE_TTL_SEC = 300
PFR_CACHE_TTL_SEC = 7 * 86400
PLAYER_STATS_CACHE_TTL_SEC = 1800
TOP_PLAYERS_CACHE_TTL_SEC = 1800
REQUEST_TIMEOUT_SEC = 8.0
WALL_DEADLINE_SEC = 12.0
LOGO_BATCH_DEADLINE_SEC = 18.0

_ATHLETE_ID_RE = re.compile(r"^[0-9]{1,10}$")
_PFR_ID_RE = re.compile(r"^[A-Za-z]{4}[A-Za-z0-9]{2}[0-9]{2}$")
_ESPN_EVENT_ID_RE = re.compile(r"^[0-9]{6,14}$")
_UNSAFE_URL_RE = re.compile(r"[\x00-\x1f\x7f\s\"'<>`\\;|$]")

TEAM_ESPN_IDS: dict[str, int] = {
    # AFC (16)
    "BAL": 33, "BUF": 2,  "CIN": 4,  "CLE": 5,  "DEN": 7,  "HOU": 34, "IND": 11, "JAX": 30,
    "KC": 12,  "LAC": 24, "LV": 13,  "MIA": 15, "NE": 17,  "NYJ": 20, "PIT": 23, "TEN": 10,
    # NFC (16)
    "ARI": 22, "ATL": 1,  "CAR": 29, "CHI": 3,  "DAL": 6,  "DET": 8,  "GB": 9,   "LAR": 14,
    "MIN": 16, "NO": 18,  "NYG": 19, "PHI": 21, "SEA": 26, "SF": 25,  "TB": 27,  "WSH": 28,
}

TEAM_LOGO_SLUGS: dict[str, str] = {
    "BAL": "bal", "BUF": "buf", "CIN": "cin", "CLE": "cle", "DEN": "den", "HOU": "hou", "IND": "ind", "JAX": "jax",
    "KC": "kc",   "LAC": "lac", "LV": "lv",   "MIA": "mia", "NE": "ne",   "NYJ": "nyj", "PIT": "pit", "TEN": "ten",
    "ARI": "ari", "ATL": "atl", "CAR": "car", "CHI": "chi", "DAL": "dal", "DET": "det", "GB": "gb",   "LAR": "lar",
    "MIN": "min", "NO": "no",   "NYG": "nyg", "PHI": "phi", "SEA": "sea", "SF": "sf",   "TB": "tb",   "WSH": "wsh",
}

ESPN_ABBR_TO_CODE: dict[str, str] = {
    "WAS": "WSH",
    "JAC": "JAX",
    "LA": "LAR",
    "OAK": "LV",
    "SD": "LAC",
    "STL": "LAR",
}

ALLOWED_SERVICES: set[str] = {
    "nfl_plus",
    "sunday_ticket",
    "youtube_tv",
    "prime",
    "peacock",
    "paramount",
    "espn",
    "netflix",
    "hulu",
    "fubo",
    "sling",
    "dazn",
}

DEFAULT_SERVICES: list[str] = ["nfl_plus", "youtube_tv", "prime", "peacock", "paramount"]

ALLOWED_DEEPLINK_HOSTS: set[str] = {
    "www.nfl.com",
    "nfl.com",
    "www.pro-football-reference.com",
    "pro-football-reference.com",
    "tv.youtube.com",
    "www.youtube.com",
    "www.peacocktv.com",
    "peacocktv.com",
    "peacocktv.app.link",
    "www.paramountplus.com",
    "paramountplus.com",
    "www.amazon.com",
    "amazon.com",
    "www.primevideo.com",
    "primevideo.com",
    "www.espn.com",
    "espn.com",
    "espn.smart.link",
    "www.foxsports.com",
    "foxsports.com",
    "www.cbssports.com",
    "cbssports.com",
    "abc.com",
    "www.abc.com",
    "www.nbc.com",
    "www.nbcsports.com",
    "nbcsports.com",
    "www.netflix.com",
    "netflix.com",
    "www.hulu.com",
    "hulu.com",
    "www.fubo.tv",
    "fubo.tv",
    "watch.sling.com",
    "www.dazn.com",
    "dazn.com",
}


def _trunc(val: Any, limit: int = 80) -> str:
    s = " ".join(str(val if val is not None else "").split())
    if len(s) > limit:
        return s[: limit - 1] + "…"
    return s


def _norm_code(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    s = ESPN_ABBR_TO_CODE.get(s, s)
    return s if s in TEAM_ESPN_IDS else ""


def _sanitize_deeplink(raw_url: Any) -> str:
    s = str(raw_url or "").strip()
    if not s or len(s) > 420 or _UNSAFE_URL_RE.search(s):
        return ""
    parsed = urllib.parse.urlparse(s)
    if parsed.scheme != "https" or parsed.username or parsed.password:
        return ""
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_DEEPLINK_HOSTS:
        return ""
    return s


def _config_dir() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "omarchy", "nfl-lens")


def _config_path() -> str:
    return os.path.join(_config_dir(), "config.json")


def _cache_dir() -> str:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "omarchy", "nfl-lens")


def _logos_dir() -> str:
    return os.path.join(_cache_dir(), "logos")


def _open_private_read(
    path: str,
    max_bytes: int,
    *,
    min_bytes: int = 0,
    read_limit: int | None = None,
) -> bytes | None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return None
        if st.st_uid != os.getuid():
            return None
        if st.st_size < min_bytes or st.st_size > max_bytes:
            return None
        to_read = max_bytes if read_limit is None else max(0, min(max_bytes, int(read_limit)))
        with os.fdopen(fd, "rb") as f:
            fd = -1
            return f.read(to_read)
    finally:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass


def _write_private_atomic(path: str, data: bytes) -> None:
    parent = os.path.dirname(path)
    os.makedirs(parent, mode=0o700, exist_ok=True)
    try:
        os.chmod(parent, 0o700)
    except OSError:
        pass
    fd, tmp_path = tempfile.mkstemp(prefix=".nfl-", suffix=".tmp", dir=parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as f:
            fd = -1
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def load_config() -> dict[str, Any]:
    raw = _open_private_read(_config_path(), MAX_CONFIG_BYTES)
    if not raw:
        return {"teams": [], "myServices": list(DEFAULT_SERVICES)}
    try:
        obj = json.loads(raw.decode("utf-8"))
    except Exception:
        return {"teams": [], "myServices": list(DEFAULT_SERVICES)}
    if not isinstance(obj, dict):
        return {"teams": [], "myServices": list(DEFAULT_SERVICES)}

    teams: list[str] = []
    for item in obj.get("teams") or []:
        c = _norm_code(item)
        if c and c not in teams:
            teams.append(c)
        if len(teams) >= MAX_FOLLOWED_TEAMS:
            break

    raw_svcs = obj.get("myServices")
    if isinstance(raw_svcs, list):
        svcs: list[str] = []
        for s in raw_svcs:
            sid = str(s or "").strip().lower()
            if sid in ALLOWED_SERVICES and sid not in svcs:
                svcs.append(sid)
    else:
        svcs = list(DEFAULT_SERVICES)
    return {"teams": teams, "myServices": svcs}


def save_config(teams_in: list[Any], services_in: list[Any] | None) -> dict[str, Any]:
    teams: list[str] = []
    for item in teams_in or []:
        c = _norm_code(item)
        if c and c not in teams:
            teams.append(c)
        if len(teams) >= MAX_FOLLOWED_TEAMS:
            break

    if services_in is None:
        svcs = load_config().get("myServices", list(DEFAULT_SERVICES))
    else:
        svcs = []
        for s in services_in:
            sid = str(s or "").strip().lower()
            if sid in ALLOWED_SERVICES and sid not in svcs:
                svcs.append(sid)

    cfg = {"teams": teams, "myServices": svcs}
    _write_private_atomic(_config_path(), (json.dumps(cfg, indent=2) + "\n").encode("utf-8"))
    return cfg


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirects refused", headers, fp)


class _DeadlineHTTPSConnection(http.client.HTTPSConnection):
    """HTTPSConnection that enforces a true wall-clock deadline across connect, headers, and body."""

    def __init__(self, host, port=None, *, deadline: float, timeout=REQUEST_TIMEOUT_SEC, context=None, **kwargs):
        remaining = max(0.05, deadline - time.monotonic())
        super().__init__(host, port=port, timeout=min(timeout, remaining), context=context, **kwargs)
        self._deadline = deadline
        self._timed_out = False
        self._abort_timer: threading.Timer | None = None

    def _start_deadline_timer(self) -> None:
        self._cancel_deadline_timer()
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            self._timed_out = True
            self._abort_socket()
            raise TimeoutError("Request exceeded wall-clock deadline")
        timer = threading.Timer(remaining, self._on_deadline)
        timer.daemon = True
        self._abort_timer = timer
        timer.start()

    def _cancel_deadline_timer(self) -> None:
        timer = self._abort_timer
        self._abort_timer = None
        if timer is not None:
            timer.cancel()

    def _abort_socket(self) -> None:
        sock = self.sock
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                sock.close()
            except OSError:
                pass

    def _on_deadline(self) -> None:
        self._timed_out = True
        self._abort_socket()

    def connect(self) -> None:
        self._start_deadline_timer()
        super().connect()
        if self.sock is not None:
            rem = self._deadline - time.monotonic()
            if rem <= 0:
                self._timed_out = True
                self._abort_socket()
                raise TimeoutError("Request exceeded wall-clock deadline")
            self.sock.settimeout(min(REQUEST_TIMEOUT_SEC, rem))

    def getresponse(self):
        if self._timed_out or time.monotonic() > self._deadline:
            self._timed_out = True
            self._abort_socket()
            raise TimeoutError("Response headers exceeded wall-clock deadline")
        if self.sock is not None:
            rem = max(0.05, self._deadline - time.monotonic())
            self.sock.settimeout(min(REQUEST_TIMEOUT_SEC, rem))
        return super().getresponse()

    def close(self) -> None:
        self._cancel_deadline_timer()
        super().close()


class _DeadlineHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, *, context: ssl.SSLContext, deadline: float):
        super().__init__(context=context)
        self._deadline = deadline
        self.last_conn: _DeadlineHTTPSConnection | None = None

    def https_open(self, req):
        def _factory(host, **kwargs):
            conn = _DeadlineHTTPSConnection(host, deadline=self._deadline, context=self._context, **kwargs)
            self.last_conn = conn
            return conn
        return self.do_open(_factory, req)


def _fetch_https_bytes(
    url: str,
    allowed_host: str,
    *,
    max_bytes: int = MAX_RESPONSE_BYTES,
    extra_headers: dict[str, str] | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
    wall_deadline: float | None = None,
) -> tuple[bytes, dict[str, str]]:
    parsed = urllib.parse.urlparse(url)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or (parsed.hostname or "").lower() != allowed_host.lower()
    ):
        raise ValueError(f"Refused URL outside fixed HTTPS origin: {url}")

    deadline = wall_deadline if wall_deadline is not None else (time.monotonic() + WALL_DEADLINE_SEC)
    remaining_total = deadline - time.monotonic()
    if remaining_total <= 0:
        raise TimeoutError("Response exceeded wall-clock deadline")

    ctx = ssl_ctx if ssl_ctx is not None else ssl.create_default_context()
    https_handler = _DeadlineHTTPSHandler(context=ctx, deadline=deadline)
    opener = urllib.request.build_opener(
        https_handler,
        _NoRedirectHandler(),
    )
    headers = {"User-Agent": "NFLLens/1.0 (+https://github.com/yanntalhouarne/omarchy-nfl-lens)"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers, method="GET")

    buf = bytearray()
    try:
        with opener.open(req, timeout=min(REQUEST_TIMEOUT_SEC, max(0.05, remaining_total))) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            while True:
                rem_sec = deadline - time.monotonic()
                if rem_sec <= 0:
                    raise TimeoutError("Response exceeded wall-clock deadline")
                remaining = max_bytes - len(buf)
                if remaining <= 0:
                    raise ValueError("Response exceeded size cap")
                chunk = resp.read1(min(65536, remaining + 1)) if hasattr(resp, "read1") else resp.read(min(65536, remaining + 1))
                if not chunk:
                    break
                buf.extend(chunk)
                if len(buf) > max_bytes:
                    raise ValueError("Response exceeded size cap")
    except Exception:
        if https_handler.last_conn is not None and https_handler.last_conn._timed_out:
            raise TimeoutError("Response exceeded wall-clock deadline") from None
        raise
    finally:
        if https_handler.last_conn is not None:
            https_handler.last_conn._cancel_deadline_timer()
    return bytes(buf), resp_headers


def _safe_decompress_gzip(raw: bytes, max_out: int = MAX_DECOMPRESSED_BYTES) -> bytes:
    decomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
    out = decomp.decompress(raw, max_out + 1)
    if len(out) > max_out or decomp.unconsumed_tail:
        raise ValueError("Decompressed response exceeded size cap")
    tail = decomp.flush(max_out - len(out) + 1)
    if len(out) + len(tail) > max_out:
        raise ValueError("Decompressed response exceeded size cap")
    return out + tail


def fetch_espn_json(url: str, *, allow_test_host: str | None = None, ssl_ctx: ssl.SSLContext | None = None) -> dict[str, Any]:
    raw, resp_headers = _fetch_https_bytes(
        url,
        allow_test_host or ESPN_HOST,
        max_bytes=MAX_RESPONSE_BYTES,
        extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
        ssl_ctx=ssl_ctx,
    )
    if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
        raw = _safe_decompress_gzip(raw)
    obj = json.loads(raw.decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("Expected JSON object from ESPN API")
    return obj


def _is_valid_bounded_png(raw: bytes) -> bool:
    """Validate PNG signature and IHDR pixel dimensions to prevent decoded memory bombs."""
    if len(raw) < 24:
        return False
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    if raw[12:16] != b"IHDR":
        return False
    width, height = struct.unpack(">II", raw[16:24])
    if width < 1 or height < 1:
        return False
    if width > MAX_LOGO_DIMENSION or height > MAX_LOGO_DIMENSION:
        return False
    if width * height > MAX_LOGO_PIXELS:
        return False
    return True


def _is_valid_cached_logo(path: str) -> bool:
    head = _open_private_read(path, MAX_LOGO_BYTES, min_bytes=101, read_limit=32)
    return bool(head and _is_valid_bounded_png(head))


def _scan_cached_logos(*, prune_invalid: bool = True) -> tuple[str, list[str]]:
    ldir = _logos_dir()
    verified: list[str] = []
    for code in sorted(TEAM_ESPN_IDS):
        path = os.path.join(ldir, f"{code}.png")
        if _is_valid_cached_logo(path):
            verified.append(code)
        elif prune_invalid and os.path.lexists(path):
            try:
                os.unlink(path)
            except OSError:
                pass
    return ldir, verified


def _count_cached_logos() -> tuple[str, int]:
    ldir, verified = _scan_cached_logos(prune_invalid=True)
    return ldir, len(verified)


def ensure_team_logos(
    team_codes: list[str],
    *,
    logo_base_url: str | None = None,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
    batch_deadline_sec: float = LOGO_BATCH_DEADLINE_SEC,
) -> tuple[str, int]:
    ldir = _logos_dir()
    os.makedirs(ldir, mode=0o700, exist_ok=True)
    missing: list[str] = []
    ready = 0
    unique_codes: list[str] = []
    for raw in team_codes:
        c = _norm_code(raw)
        if c and c not in unique_codes:
            unique_codes.append(c)

    for c in unique_codes:
        path = os.path.join(ldir, f"{c}.png")
        if _is_valid_cached_logo(path):
            ready += 1
            continue
        if os.path.lexists(path):
            try:
                os.unlink(path)
            except OSError:
                pass
        missing.append(c)

    if not missing:
        return ldir, ready

    base = (logo_base_url or f"https://{LOGO_CDN_HOST}/i/teamlogos/nfl/500").rstrip("/")
    host = allow_test_host or LOGO_CDN_HOST
    batch_deadline = time.monotonic() + max(0.5, float(batch_deadline_sec))

    def _download_one(code: str) -> bool:
        if time.monotonic() >= batch_deadline:
            return False
        slug = TEAM_LOGO_SLUGS.get(code)
        if not slug:
            return False
        urls = [f"{base}/{slug}.png", f"{base}/scoreboard/{slug}.png"]
        for url in urls:
            if time.monotonic() >= batch_deadline:
                return False
            try:
                raw, _ = _fetch_https_bytes(
                    url,
                    host,
                    max_bytes=MAX_LOGO_BYTES,
                    extra_headers={"Accept": "image/png"},
                    ssl_ctx=ssl_ctx,
                    wall_deadline=min(batch_deadline, time.monotonic() + WALL_DEADLINE_SEC),
                )
                if not _is_valid_bounded_png(raw):
                    continue
                _write_private_atomic(os.path.join(ldir, f"{code}.png"), raw)
                return True
            except Exception:
                continue
        return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_download_one, code) for code in missing]
        for fut in futs:
            rem = max(0.0, batch_deadline - time.monotonic())
            try:
                if fut.result(timeout=rem + 0.25):
                    ready += 1
            except Exception:
                fut.cancel()
    return ldir, ready


def _parse_iso_epoch(raw: Any) -> int:
    s = str(raw or "").strip()
    if not s:
        return 0
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return 0


def _extract_score(comp_entry: dict[str, Any]) -> int:
    raw = comp_entry.get("score")
    if isinstance(raw, dict):
        raw = raw.get("value", raw.get("displayValue", 0))
    try:
        return max(0, int(round(float(raw))))
    except Exception:
        return 0


def _extract_record(comp_entry: dict[str, Any]) -> str:
    recs = comp_entry.get("records") or comp_entry.get("record") or []
    if not isinstance(recs, list) or not recs:
        return ""
    fallback = ""
    for item in recs:
        if not isinstance(item, dict):
            continue
        val = _trunc(item.get("summary") or item.get("displayValue") or "", 16)
        if not val:
            continue
        rtype = str(item.get("type") or "").strip().lower()
        rname = str(item.get("name") or "").strip().lower()
        if rtype == "total" or rname == "overall":
            return val
        if not fallback:
            fallback = val
    return fallback


def _extract_broadcasts(comp: dict[str, Any]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(name: str, market: str, btype: str) -> None:
        clean_name = _trunc(name, 48)
        clean_type = _trunc(btype, 24)
        clean_market = _trunc(market, 16)
        if not clean_name:
            return
        if "radio" in clean_type.lower():
            return
        key = clean_name.lower()
        if key in seen:
            return
        seen.add(key)
        out.append({"name": clean_name, "market": clean_market, "type": clean_type})

    for g in comp.get("geoBroadcasts") or []:
        if not isinstance(g, dict):
            continue
        media = g.get("media") if isinstance(g.get("media"), dict) else {}
        market = g.get("market") if isinstance(g.get("market"), dict) else {}
        btype = g.get("type") if isinstance(g.get("type"), dict) else {}
        add(media.get("shortName") or "", market.get("type") or "", btype.get("shortName") or "")

    for b in comp.get("broadcasts") or []:
        if not isinstance(b, dict):
            continue
        if isinstance(b.get("media"), dict):
            market = b.get("market") if isinstance(b.get("market"), dict) else {}
            btype = b.get("type") if isinstance(b.get("type"), dict) else {}
            add(b["media"].get("shortName") or "", market.get("type") or "", btype.get("shortName") or "")
        elif isinstance(b.get("names"), list):
            mkt = str(b.get("market") or "")
            for n in b["names"]:
                add(str(n or ""), mkt, "")

    return out[:10]


def parse_event(ev: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(ev, dict):
        return None
    comps = ev.get("competitions")
    if not isinstance(comps, list) or not comps or not isinstance(comps[0], dict):
        return None
    comp = comps[0]
    competitors = comp.get("competitors")
    if not isinstance(competitors, list) or len(competitors) < 2:
        return None

    home_raw = None
    away_raw = None
    for c in competitors:
        if not isinstance(c, dict):
            continue
        ha = str(c.get("homeAway") or "").lower()
        if ha == "home":
            home_raw = c
        elif ha == "away":
            away_raw = c
    if not home_raw or not away_raw:
        home_raw, away_raw = competitors[0], competitors[1]

    def side(c: dict[str, Any]) -> dict[str, Any]:
        team = c.get("team") if isinstance(c.get("team"), dict) else {}
        raw_abbr = str(team.get("abbreviation") or "").upper()
        code = _norm_code(raw_abbr) or _trunc(raw_abbr, 6)
        return {
            "abbr": code,
            "name": _trunc(team.get("shortDisplayName") or team.get("name") or team.get("displayName") or code, 28),
            "score": _extract_score(c),
            "winner": bool(c.get("winner", False)),
            "record": _extract_record(c),
        }

    st_obj = comp.get("status") if isinstance(comp.get("status"), dict) else {}
    st_type = st_obj.get("type") if isinstance(st_obj.get("type"), dict) else {}
    state = str(st_type.get("state") or "pre").lower()
    if state not in ("pre", "in", "post"):
        state = "pre"

    if state == "in":
        period = int(st_obj.get("period") or 0)
        clock = _trunc(st_obj.get("displayClock") or "", 12)
        short_detail = _trunc(st_type.get("shortDetail") or "", 28)
        if short_detail:
            status_text = short_detail
        elif period > 0 and clock:
            q = f"OT{period - 4}" if period > 4 else f"Q{period}"
            status_text = f"{q} · {clock}"
        else:
            status_text = "LIVE"
    elif state == "post":
        status_text = _trunc(st_type.get("shortDetail") or "Final", 24)
    else:
        status_text = _trunc(st_type.get("shortDetail") or "", 28)

    venue_obj = comp.get("venue") if isinstance(comp.get("venue"), dict) else {}
    venue = _trunc(venue_obj.get("fullName") or "", 48)
    gid = _trunc(ev.get("id") or comp.get("id") or "", 32)
    epoch = _parse_iso_epoch(comp.get("date") or ev.get("date"))
    week_obj = ev.get("week") if isinstance(ev.get("week"), dict) else {}
    week_text = _trunc(week_obj.get("text") or (f"Week {week_obj['number']}" if week_obj.get("number") else ""), 20)

    return {
        "id": gid,
        "espnId": gid,
        "week": week_text,
        "videoLinks": {},
        "epochSec": epoch,
        "state": state,
        "statusText": status_text,
        "venue": venue,
        "home": side(home_raw),
        "away": side(away_raw),
        "broadcasts": _extract_broadcasts(comp),
    }


def _load_team_schedule_cached(
    team_code: str,
    force: bool,
    base_url: str,
    *,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    tid = TEAM_ESPN_IDS[team_code]
    cache_path = os.path.join(_cache_dir(), f"sched_{tid}.json")
    if not force:
        try:
            st = os.lstat(cache_path)
            if stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and (time.time() - st.st_mtime) < SCHEDULE_CACHE_TTL_SEC:
                raw = _open_private_read(cache_path, MAX_RESPONSE_BYTES)
                if raw:
                    return json.loads(raw.decode("utf-8"))
        except OSError:
            pass
    data = fetch_espn_json(f"{base_url}/teams/{tid}/schedule", allow_test_host=allow_test_host, ssl_ctx=ssl_ctx)
    try:
        _write_private_atomic(cache_path, json.dumps(data).encode("utf-8"))
    except OSError:
        pass
    return data


def _merge_broadcasts(primary: list[dict[str, str]], secondary: list[dict[str, str]]) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for src in (primary, secondary):
        for b in src or []:
            key = str(b.get("name") or "").lower()
            if key and key not in seen:
                seen.add(key)
                out.append(b)
    return out[:10]


def build_snapshot(
    cfg: dict[str, Any],
    *,
    force: bool = False,
    base_url: str = ESPN_BASE,
    standings_url: str | None = None,
    logo_base_url: str | None = None,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
    fetch_logos: bool = True,
) -> dict[str, Any]:
    now_epoch = int(time.time())
    teams: list[str] = list(cfg.get("teams") or [])
    my_services: list[str] = list(cfg.get("myServices") or [])

    sb_data = fetch_espn_json(f"{base_url}/scoreboard", allow_test_host=allow_test_host, ssl_ctx=ssl_ctx)
    sb_week_obj = sb_data.get("week") if isinstance(sb_data.get("week"), dict) else {}
    sb_week = _trunc(sb_week_obj.get("text") or (f"Week {sb_week_obj['number']}" if sb_week_obj.get("number") else ""), 20)

    league_games: list[dict[str, Any]] = []
    live_by_id: dict[str, dict[str, Any]] = {}
    for ev in sb_data.get("events") or []:
        g = parse_event(ev)
        if g:
            if not g.get("week") and sb_week:
                g["week"] = sb_week
            league_games.append(g)
            if g["id"]:
                live_by_id[g["id"]] = g

    state_rank = {"in": 0, "pre": 1, "post": 2}
    league_games.sort(key=lambda g: (state_rank.get(g["state"], 1), g["epochSec"]))

    team_games_by_id: dict[str, dict[str, Any]] = {}
    for code in teams:
        if code not in TEAM_ESPN_IDS:
            continue
        sch = _load_team_schedule_cached(code, force=force, base_url=base_url, allow_test_host=allow_test_host, ssl_ctx=ssl_ctx)
        for ev in sch.get("events") or []:
            g = parse_event(ev)
            if not g or not g["id"]:
                continue
            gid = g["id"]
            if gid in live_by_id:
                lg = live_by_id[gid]
                merged = dict(lg)
                merged["broadcasts"] = _merge_broadcasts(lg.get("broadcasts") or [], g.get("broadcasts") or [])
                if not merged.get("venue") and g.get("venue"):
                    merged["venue"] = g["venue"]
                if not merged.get("week") and g.get("week"):
                    merged["week"] = g["week"]
                team_games_by_id[gid] = merged
            elif gid in team_games_by_id:
                team_games_by_id[gid]["broadcasts"] = _merge_broadcasts(
                    team_games_by_id[gid].get("broadcasts") or [], g.get("broadcasts") or []
                )
            else:
                team_games_by_id[gid] = g

    live_games: list[dict[str, Any]] = []
    upcoming_games: list[dict[str, Any]] = []
    recent_games: list[dict[str, Any]] = []

    for g in team_games_by_id.values():
        if g["state"] == "in":
            live_games.append(g)
        elif g["state"] == "pre":
            if g["epochSec"] == 0 or g["epochSec"] >= now_epoch - 14400:
                upcoming_games.append(g)
        elif g["state"] == "post":
            recent_games.append(g)

    live_games.sort(key=lambda g: g["epochSec"])
    upcoming_games.sort(key=lambda g: g["epochSec"])
    recent_games.sort(key=lambda g: g["epochSec"], reverse=True)

    live_slice = live_games[:12]
    upcoming_slice = upcoming_games[:20]
    recent_slice = recent_games[:16]
    league_slice = league_games[:20]

    # Collect current W-L(-T) records from scoreboard, then backfill missing pre/in records from standings.
    team_records: dict[str, str] = {}
    for g in league_games:
        for side_key in ("away", "home"):
            side_obj = g.get(side_key) or {}
            abbr = _norm_code(side_obj.get("abbr"))
            rec = str(side_obj.get("record") or "").strip()
            if abbr and rec:
                team_records[abbr] = rec

    def _missing_current_record() -> bool:
        for g in (*live_slice, *upcoming_slice, *league_slice):
            if g.get("state") not in ("pre", "in"):
                continue
            for side_key in ("away", "home"):
                side_obj = g.get(side_key) or {}
                if not str(side_obj.get("record") or "").strip():
                    abbr = _norm_code(side_obj.get("abbr"))
                    if abbr and abbr not in team_records:
                        return True
        return False

    if _missing_current_record() and (standings_url is not None or allow_test_host is None):
        try:
            st_data = fetch_standings(
                force=force,
                standings_url=standings_url or ESPN_STANDINGS_URL,
                allow_test_host=allow_test_host,
                ssl_ctx=ssl_ctx,
            )
            for conf_key in ("afc", "nfc"):
                for row in st_data.get(conf_key) or []:
                    if not isinstance(row, dict):
                        continue
                    abbr = _norm_code(row.get("abbr"))
                    if abbr and abbr not in team_records and "w" in row and "l" in row:
                        w = max(0, int(row.get("w") or 0))
                        l = max(0, int(row.get("l") or 0))
                        t = max(0, int(row.get("t") or 0))
                        team_records[abbr] = f"{w}-{l}-{t}" if t > 0 else f"{w}-{l}"
        except Exception:
            pass

    if team_records:
        for g in (*live_slice, *upcoming_slice, *league_slice):
            if g.get("state") not in ("pre", "in"):
                continue
            for side_key in ("away", "home"):
                side_obj = g.get(side_key)
                if not isinstance(side_obj, dict):
                    continue
                if not str(side_obj.get("record") or "").strip():
                    abbr = _norm_code(side_obj.get("abbr"))
                    if abbr and abbr in team_records:
                        side_obj["record"] = team_records[abbr]

    # Cache all 32 team logos lazily on first snapshot.
    logo_dir = _logos_dir()
    verified_logos: list[str] = []
    if fetch_logos:
        logo_dir, _ = ensure_team_logos(
            list(TEAM_ESPN_IDS.keys()),
            logo_base_url=logo_base_url,
            allow_test_host=allow_test_host,
            ssl_ctx=ssl_ctx,
        )
        logo_dir, verified_logos = _scan_cached_logos(prune_invalid=True)
    else:
        logo_dir, verified_logos = _scan_cached_logos(prune_invalid=True)

    return {
        "ok": True,
        "configured": len(teams) > 0,
        "teams": teams,
        "myServices": my_services,
        "nowEpochSec": now_epoch,
        "logoDir": logo_dir,
        "logosReady": len(verified_logos),
        "verifiedLogos": verified_logos,
        "liveGames": live_slice,
        "upcomingGames": upcoming_slice,
        "recentGames": recent_slice,
        "leagueGames": league_slice,
    }


def _parse_float(val: Any) -> float:
    s = str(val or "").strip().replace(",", "").replace("%", "")
    if not s or s == "-":
        return 0.0
    if "-" in s and not s.startswith("-"):
        s = s.split("-", 1)[0]
    try:
        return float(s)
    except ValueError:
        return 0.0


def _parse_int_safe(val: Any) -> int:
    s = str(val or "0").strip().replace(",", "")
    if not s or s == "-":
        return 0
    try:
        return int(round(float(s)))
    except ValueError:
        return 0


def _parse_eff_pct(val: str) -> float:
    """Parse NFL 'made-att' efficiency strings like '4-13' into a 0..100 percentage."""
    m = re.match(r"^\s*(\d+)\s*[-/]\s*(\d+)\s*$", str(val or ""))
    if not m:
        return 0.0
    made, att = int(m.group(1)), int(m.group(2))
    return (made / att) * 100.0 if att > 0 else 0.0


def _parse_penalty_yards(val: str) -> float:
    """Parse NFL penalties string '11-91' into penalty yards (91.0) for comparison."""
    m = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", str(val or ""))
    if m:
        return float(m.group(2))
    return _parse_float(val)


def _parse_possession_sec(val: str) -> float:
    """Parse NFL possession time '27:38' into total seconds."""
    m = re.match(r"^\s*(\d+)\s*:\s*(\d+)\s*$", str(val or ""))
    if not m:
        return 0.0
    return float(int(m.group(1)) * 60 + int(m.group(2)))


def _compact_leader_value(cat_key: str, raw_val: str) -> str:
    """Condense verbose ESPN NFL leader displayValue strings for clean pre-game cards."""
    s = _trunc(raw_val, 48)
    if not s:
        return ""
    if cat_key in ("PASS", "RUSH", "REC"):
        yds_m = re.search(r"([0-9,]+\s*YDS)", s, re.IGNORECASE)
        td_m = re.search(r"([0-9]+\s*TD)", s, re.IGNORECASE)
        if yds_m and td_m:
            return f"{yds_m.group(1).upper()} · {td_m.group(1).upper()}"
        if yds_m:
            return yds_m.group(1).upper()
    if cat_key == "TACK" and s.isdigit():
        return f"{s} TKL"
    if cat_key == "SACK" and re.match(r"^[0-9]+(?:\.[0-9]+)?$", s):
        return f"{s} SCK"
    return _trunc(s, 26)


def parse_game_summary(event_id: str, raw: dict[str, Any], pfr_index: dict[str, Any] | None = None) -> dict[str, Any]:
    header = raw.get("header") if isinstance(raw.get("header"), dict) else {}
    comps = header.get("competitions") or []
    comp = comps[0] if comps and isinstance(comps[0], dict) else {}

    st_type = ((comp.get("status") or {}).get("type") or {})
    state = str(st_type.get("state") or "pre").lower()
    if state not in ("pre", "in", "post"):
        state = "pre"
    status_text = _trunc(st_type.get("shortDetail") or st_type.get("description") or "", 28)

    def make_side(c: dict[str, Any] | None) -> dict[str, Any]:
        c = c if isinstance(c, dict) else {}
        tm = c.get("team") if isinstance(c.get("team"), dict) else {}
        abbr = _norm_code(tm.get("abbreviation")) or _trunc(tm.get("abbreviation") or "", 6).upper()
        name = _trunc(tm.get("shortDisplayName") or tm.get("name") or abbr, 24)
        lscores: list[str] = []
        for ls in c.get("linescores") or []:
            if isinstance(ls, dict):
                dv = _trunc(ls.get("displayValue") or ls.get("value") or "", 6)
                if dv:
                    lscores.append(dv)
        rec = _extract_record(c)
        return {
            "abbr": abbr,
            "name": name,
            "score": _extract_score(c),
            "record": rec,
            "linescores": lscores[:8],
            "boxscore": {
                "passing": [],
                "rushing": [],
                "receiving": [],
                "defensive": [],
            },
            "leaders": [],
        }

    home_raw = None
    away_raw = None
    for c in comp.get("competitors") or []:
        if not isinstance(c, dict):
            continue
        ha = str(c.get("homeAway") or "").lower()
        if ha == "home":
            home_raw = c
        elif ha == "away":
            away_raw = c
    away_side = make_side(away_raw)
    home_side = make_side(home_raw)

    by_code: dict[str, dict[str, Any]] = {}
    if away_side["abbr"]:
        by_code[away_side["abbr"]] = away_side
    if home_side["abbr"]:
        by_code[home_side["abbr"]] = home_side

    boxscore = raw.get("boxscore") if isinstance(raw.get("boxscore"), dict) else {}

    # 1. NFL multi-category player box scores (passing, rushing, receiving, defensive)
    for p_team in boxscore.get("players") or []:
        if not isinstance(p_team, dict):
            continue
        t_code = _norm_code((p_team.get("team") or {}).get("abbreviation"))
        target = by_code.get(t_code)
        if not target:
            continue
        for grp in p_team.get("statistics") or []:
            if not isinstance(grp, dict):
                continue
            gname = str(grp.get("name") or "").strip().lower()
            if gname not in ("passing", "rushing", "receiving", "defensive"):
                continue
            labels = [str(lb or "").strip().upper() for lb in (grp.get("labels") or [])]
            idx_map = {lb: i for i, lb in enumerate(labels)}

            def col(arr: list[Any], key: str, default: str = "-") -> str:
                i = idx_map.get(key)
                if i is None or i >= len(arr):
                    return default
                v = _trunc(arr[i], 12)
                return v if v else default

            rows_out: list[dict[str, Any]] = []
            for ath in grp.get("athletes") or []:
                if not isinstance(ath, dict):
                    continue
                info = ath.get("athlete") if isinstance(ath.get("athlete"), dict) else {}
                full_name = _trunc(info.get("displayName") or info.get("shortName") or "", 40)
                name = _trunc(info.get("shortName") or full_name, 24)
                if not name:
                    continue
                aid_str = str(info.get("id") or "").strip()
                aid_clean = aid_str if _ATHLETE_ID_RE.fullmatch(aid_str) else ""
                stats_arr = ath.get("stats") if isinstance(ath.get("stats"), list) else []
                if not stats_arr:
                    continue
                base_row: dict[str, Any] = {
                    "id": aid_clean,
                    "name": name,
                    "fullName": full_name or name,
                    "pfrUrl": resolve_pfr_url(full_name or name, pfr_index),
                }
                if gname == "passing":
                    base_row.update({
                        "cAtt": col(stats_arr, "C/ATT", "0/0"),
                        "yds": col(stats_arr, "YDS", "0"),
                        "avg": col(stats_arr, "AVG", "0.0"),
                        "td": col(stats_arr, "TD", "0"),
                        "ints": col(stats_arr, "INT", "0"),
                        "sacks": col(stats_arr, "SACKS", "0-0"),
                        "rtg": col(stats_arr, "RTG", "-"),
                    })
                elif gname == "rushing":
                    base_row.update({
                        "car": col(stats_arr, "CAR", "0"),
                        "yds": col(stats_arr, "YDS", "0"),
                        "avg": col(stats_arr, "AVG", "0.0"),
                        "td": col(stats_arr, "TD", "0"),
                        "lng": col(stats_arr, "LONG", "0"),
                    })
                elif gname == "receiving":
                    base_row.update({
                        "rec": col(stats_arr, "REC", "0"),
                        "tgts": col(stats_arr, "TGTS", "0"),
                        "yds": col(stats_arr, "YDS", "0"),
                        "avg": col(stats_arr, "AVG", "0.0"),
                        "td": col(stats_arr, "TD", "0"),
                        "lng": col(stats_arr, "LONG", "0"),
                    })
                elif gname == "defensive":
                    base_row.update({
                        "tot": col(stats_arr, "TOT", "0"),
                        "solo": col(stats_arr, "SOLO", "0"),
                        "sacks": col(stats_arr, "SACKS", "0"),
                        "tfl": col(stats_arr, "TFL", "0"),
                        "pd": col(stats_arr, "PD", "0"),
                        "td": col(stats_arr, "TD", "0"),
                    })
                rows_out.append(base_row)

            if gname in ("passing", "rushing", "receiving"):
                rows_out.sort(key=lambda r: -_parse_int_safe(r.get("yds")))
            else:
                rows_out.sort(key=lambda r: (-_parse_float(r.get("tot")), -_parse_float(r.get("sacks"))))
            target["boxscore"][gname] = rows_out[:15]

    has_boxscore = any(
        bool(side["boxscore"][cat])
        for side in (away_side, home_side)
        for cat in ("passing", "rushing", "receiving", "defensive")
    )

    # 2. Pre-game / team leaders (PASS, RUSH, REC, TACK)
    cat_labels = {
        "passingYards": "PASS",
        "rushingYards": "RUSH",
        "receivingYards": "REC",
        "totalTackles": "TACK",
        "sacks": "SACK",
    }
    preferred_order = ("PASS", "RUSH", "REC", "TACK")
    for l_team in raw.get("leaders") or []:
        if not isinstance(l_team, dict):
            continue
        t_code = _norm_code((l_team.get("team") or {}).get("abbreviation"))
        target = by_code.get(t_code)
        if not target:
            continue
        by_cat_ldr: dict[str, dict[str, str]] = {}
        for cat in l_team.get("leaders") or []:
            if not isinstance(cat, dict):
                continue
            cname = str(cat.get("name") or "")
            short_cat = cat_labels.get(cname)
            if not short_cat:
                continue
            entries = cat.get("leaders") or []
            if not entries or not isinstance(entries[0], dict):
                continue
            top = entries[0]
            info = top.get("athlete") if isinstance(top.get("athlete"), dict) else {}
            full_name = _trunc(info.get("displayName") or info.get("shortName") or "", 40)
            pname = _trunc(info.get("shortName") or full_name, 24)
            aid_str = str(info.get("id") or "").strip()
            aid_clean = aid_str if _ATHLETE_ID_RE.fullmatch(aid_str) else ""
            pos = _trunc((info.get("position") or {}).get("abbreviation") or "", 4)
            raw_val = str(top.get("displayValue") or (top.get("mainStat") or {}).get("value") or "")
            val = _compact_leader_value(short_cat, raw_val)
            if pname and val and short_cat not in by_cat_ldr:
                by_cat_ldr[short_cat] = {
                    "id": aid_clean,
                    "category": short_cat,
                    "name": pname,
                    "fullName": full_name or pname,
                    "pfrUrl": resolve_pfr_url(full_name or pname, pfr_index),
                    "pos": pos,
                    "value": val,
                }
        ordered = [by_cat_ldr[k] for k in preferred_order if k in by_cat_ldr]
        if len(ordered) < 4 and "SACK" in by_cat_ldr:
            ordered.append(by_cat_ldr["SACK"])
        target["leaders"] = ordered[:4]

    # 3. Side-by-side NFL team statistics
    t_stat_maps: dict[str, dict[str, str]] = {}
    for t_entry in boxscore.get("teams") or []:
        if not isinstance(t_entry, dict):
            continue
        t_code = _norm_code((t_entry.get("team") or {}).get("abbreviation"))
        if not t_code:
            continue
        smap: dict[str, str] = {}
        for st in t_entry.get("statistics") or []:
            if isinstance(st, dict):
                k = str(st.get("name") or "").strip()
                v = _trunc(st.get("displayValue") or "", 20)
                if k and v:
                    smap[k] = v
        t_stat_maps[t_code] = smap

    amap = t_stat_maps.get(away_side["abbr"], {})
    hmap = t_stat_maps.get(home_side["abbr"], {})
    team_stats: list[dict[str, Any]] = []

    def add_stat_row(
        key: str,
        label: str,
        a_disp: str,
        h_disp: str,
        a_num: float,
        h_num: float,
        lower_better: bool = False,
    ) -> None:
        if not a_disp and not h_disp:
            return
        team_stats.append({
            "key": key,
            "label": label,
            "awayDisplay": a_disp or "-",
            "homeDisplay": h_disp or "-",
            "awayNum": a_num,
            "homeNum": h_num,
            "lowerBetter": lower_better,
        })

    if has_boxscore or "totalYards" in amap or "totalYards" in hmap:
        for key, label, espn_key, low_b, parser in (
            ("totYds",  "Total Yards",    "totalYards",          False, _parse_float),
            ("passYds", "Passing Yards",  "netPassingYards",     False, _parse_float),
            ("rushYds", "Rushing Yards",  "rushingYards",        False, _parse_float),
            ("fd",      "1st Downs",      "firstDowns",          False, _parse_float),
            ("third",   "3rd Down Eff",   "thirdDownEff",        False, _parse_eff_pct),
            ("fourth",  "4th Down Eff",   "fourthDownEff",       False, _parse_eff_pct),
            ("ypp",     "Yards / Play",   "yardsPerPlay",        False, _parse_float),
            ("to",      "Turnovers",      "turnovers",           True,  _parse_float),
            ("pen",     "Penalties",      "totalPenaltiesYards", True,  _parse_penalty_yards),
            ("top",     "Time of Poss.",  "possessionTime",      False, _parse_possession_sec),
        ):
            av = amap.get(espn_key, "")
            hv = hmap.get(espn_key, "")
            add_stat_row(key, label, av, hv, parser(av), parser(hv), lower_better=low_b)
    else:
        for key, label, espn_key, low_b in (
            ("ppg",    "Pts / Game",      "totalPointsPerGame",         False),
            ("oppg",   "Opp Pts / G",     "totalPointsPerGameAllowed",  True),
            ("ypg",    "Total Yds / G",   "yardsPerGame",               False),
            ("passpg", "Pass Yds / G",    "passingYardsPerGame",        False),
            ("rushpg", "Rush Yds / G",    "rushingYardsPerGame",        False),
            ("yall",   "Yds Allowed / G", "yardsPerGameAllowed",        True),
            ("pall",   "Pass Allowed",    "passingYardsPerGameAllowed", True),
            ("rall",   "Rush Allowed",    "rushingYardsPerGameAllowed", True),
        ):
            av = amap.get(espn_key, "")
            hv = hmap.get(espn_key, "")
            add_stat_row(key, label, av, hv, _parse_float(av), _parse_float(hv), lower_better=low_b)

    return {
        "ok": True,
        "eventId": event_id,
        "state": state,
        "statusText": status_text,
        "hasBoxscore": has_boxscore,
        "away": away_side,
        "home": home_side,
        "teamStats": team_stats,
    }


def fetch_game_stats(
    event_id: str,
    *,
    force: bool = False,
    base_url: str = ESPN_BASE,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    eid = str(event_id or "").strip()
    if not _ESPN_EVENT_ID_RE.match(eid):
        raise ValueError("Invalid ESPN event ID")

    cache_path = os.path.join(_cache_dir(), f"stats_{eid}_v1.json")
    if not force:
        try:
            st = os.lstat(cache_path)
            if stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid():
                age = time.time() - st.st_mtime
                if age < STATS_POST_CACHE_TTL_SEC:
                    raw = _open_private_read(cache_path, MAX_RESPONSE_BYTES)
                    if raw:
                        cached = json.loads(raw.decode("utf-8"))
                        if isinstance(cached, dict) and cached.get("ok"):
                            ttl = STATS_POST_CACHE_TTL_SEC if cached.get("state") == "post" else STATS_LIVE_CACHE_TTL_SEC
                            if age < ttl:
                                return cached
        except Exception:
            pass

    data = fetch_espn_json(f"{base_url}/summary?event={eid}", allow_test_host=allow_test_host, ssl_ctx=ssl_ctx)
    pfr_idx = _load_pfr_index(force=False, allow_network=(allow_test_host is None))
    parsed = parse_game_summary(eid, data, pfr_index=pfr_idx)
    try:
        _write_private_atomic(cache_path, json.dumps(parsed).encode("utf-8"))
    except OSError:
        pass
    return parsed


def parse_standings(raw: dict[str, Any]) -> dict[str, Any]:
    afc: list[dict[str, Any]] = []
    nfc: list[dict[str, Any]] = []

    def _fmt_diff(raw_diff: str) -> str:
        s = raw_diff.strip()
        if not s:
            return "0"
        try:
            v = int(round(float(s)))
            if v > 0:
                return f"+{v}"
            return str(v)
        except ValueError:
            return s

    for child in raw.get("children") or []:
        if not isinstance(child, dict):
            continue
        cname = str(child.get("name") or child.get("abbreviation") or "").lower()
        target = afc if ("american" in cname or "afc" in cname) else (nfc if ("national" in cname or "nfc" in cname) else None)
        if target is None:
            continue
        entries = ((child.get("standings") or {}).get("entries")) or []
        for ent in entries:
            if not isinstance(ent, dict):
                continue
            tm = ent.get("team") if isinstance(ent.get("team"), dict) else {}
            abbr = _norm_code(tm.get("abbreviation"))
            if not abbr:
                continue
            name = _trunc(tm.get("shortDisplayName") or tm.get("name") or abbr, 22)
            smap: dict[str, str] = {}
            vmap: dict[str, float] = {}
            for st in ent.get("stats") or []:
                if not isinstance(st, dict):
                    continue
                k = str(st.get("name") or "").strip()
                if not k:
                    continue
                dv = _trunc(st.get("displayValue") or "", 14)
                if dv:
                    smap[k] = dv
                val = st.get("value")
                if isinstance(val, (int, float)):
                    vmap[k] = float(val)

            seed = int(round(vmap.get("playoffSeed", _parse_float(smap.get("playoffSeed", "99")))))
            wins = int(round(vmap.get("wins", _parse_float(smap.get("wins", "0")))))
            losses = int(round(vmap.get("losses", _parse_float(smap.get("losses", "0")))))
            ties = int(round(vmap.get("ties", _parse_float(smap.get("ties", "0")))))
            win_pct_val = vmap.get("winPercent", _parse_float(smap.get("winPercent", "0")))
            pct = smap.get("winPercent") or (f"{win_pct_val:.3f}".lstrip("0") if win_pct_val < 1.0 else "1.000")
            pf = smap.get("pointsFor") or str(int(round(vmap.get("pointsFor", 0.0))))
            pa = smap.get("pointsAgainst") or str(int(round(vmap.get("pointsAgainst", 0.0))))
            diff_raw = smap.get("pointDifferential") or smap.get("differential") or ""

            target.append({
                "seed": seed if 1 <= seed <= 16 else 99,
                "abbr": abbr,
                "name": name,
                "w": wins,
                "l": losses,
                "t": ties,
                "pct": pct,
                "pf": pf,
                "pa": pa,
                "streak": smap.get("streak") or "-",
                "diff": _fmt_diff(diff_raw),
                "home": smap.get("Home") or "-",
                "away": smap.get("Road") or "-",
                "_pctVal": win_pct_val,
            })

    for conf_list in (afc, nfc):
        conf_list.sort(key=lambda r: (r["seed"], -r["_pctVal"], -r["w"], r["abbr"]))
        for idx, row in enumerate(conf_list, start=1):
            if row["seed"] > 16:
                row["seed"] = idx
            row.pop("_pctVal", None)

    season_obj = raw.get("season") if isinstance(raw.get("season"), dict) else {}
    season_label = _trunc(season_obj.get("displayName") or str(season_obj.get("year") or ""), 20)
    return {
        "ok": True,
        "season": season_label,
        "afc": afc[:16],
        "nfc": nfc[:16],
    }


def fetch_standings(
    *,
    force: bool = False,
    standings_url: str = ESPN_STANDINGS_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    cache_path = os.path.join(_cache_dir(), "standings.json")
    if not force:
        try:
            st = os.lstat(cache_path)
            if (
                stat.S_ISREG(st.st_mode)
                and st.st_uid == os.getuid()
                and (time.time() - st.st_mtime) < STANDINGS_CACHE_TTL_SEC
            ):
                raw = _open_private_read(cache_path, MAX_RESPONSE_BYTES)
                if raw:
                    cached = json.loads(raw.decode("utf-8"))
                    if isinstance(cached, dict) and cached.get("ok"):
                        return cached
        except Exception:
            pass

    data = fetch_espn_json(standings_url, allow_test_host=allow_test_host, ssl_ctx=ssl_ctx)
    parsed = parse_standings(data)
    try:
        _write_private_atomic(cache_path, json.dumps(parsed).encode("utf-8"))
    except OSError:
        pass
    return parsed


# ==================== PLAYER SEARCH, SEASON STATS & PRO-FOOTBALL-REFERENCE ====================


def _fold_player_name(name: str, *, strip_suffix: bool = False) -> str:
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode("ascii").lower()
    if strip_suffix:
        s = re.sub(r"\b(?:jr|sr|ii|iii|iv|v)\b\.?", "", s)
    return "".join(ch for ch in s if ch.isalnum())


def parse_pfr_csv(csv_text: str) -> dict[str, dict[str, str]]:
    """Parse Pro-Football-Reference players_search_list.csv into exact & suffix-stripped lookup maps."""
    exact_cand: dict[str, tuple[int, str, str]] = {}
    nosuf_cand: dict[str, tuple[int, str, str]] = {}
    for row in csv.reader(io.StringIO(csv_text)):
        if len(row) < 4:
            continue
        bid = row[0].strip()
        name = row[1].strip()
        years = row[2].strip()
        active = 1 if row[3].strip() == "1" else 0
        if not name or not _PFR_ID_RE.fullmatch(bid):
            continue
        score = (active, years, bid)
        k_exact = _fold_player_name(name, strip_suffix=False)
        if k_exact:
            prev = exact_cand.get(k_exact)
            if prev is None or score > prev:
                exact_cand[k_exact] = score
        k_nosuf = _fold_player_name(name, strip_suffix=True)
        if k_nosuf:
            prev = nosuf_cand.get(k_nosuf)
            if prev is None or score > prev:
                nosuf_cand[k_nosuf] = score
    return {
        "exact": {k: v[2] for k, v in exact_cand.items()},
        "nosuf": {k: v[2] for k, v in nosuf_cand.items()},
    }


def _load_pfr_index(
    *,
    force: bool = False,
    allow_network: bool = True,
    pfr_url: str = PFR_INDEX_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, dict[str, str]]:
    cache_path = os.path.join(_cache_dir(), "pfr_players.json")
    if not force:
        try:
            st = os.lstat(cache_path)
            if stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid():
                age = time.time() - st.st_mtime
                if age < PFR_CACHE_TTL_SEC or not allow_network:
                    raw = _open_private_read(cache_path, MAX_PFR_CACHE_BYTES)
                    if raw:
                        obj = json.loads(raw.decode("utf-8"))
                        if isinstance(obj, dict) and isinstance(obj.get("exact"), dict):
                            return obj
        except Exception:
            pass
    if not allow_network:
        return {"exact": {}, "nosuf": {}}
    try:
        raw, resp_headers = _fetch_https_bytes(
            pfr_url,
            allow_test_host or PFR_HOST,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "text/csv,*/*", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
        )
        if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = _safe_decompress_gzip(raw)
        idx = parse_pfr_csv(raw.decode("utf-8", errors="ignore"))
        if idx["exact"]:
            try:
                _write_private_atomic(cache_path, json.dumps(idx).encode("utf-8"))
            except OSError:
                pass
        return idx
    except Exception:
        raw = _open_private_read(cache_path, MAX_PFR_CACHE_BYTES)
        if raw:
            try:
                obj = json.loads(raw.decode("utf-8"))
                if isinstance(obj, dict) and isinstance(obj.get("exact"), dict):
                    return obj
            except Exception:
                pass
        return {"exact": {}, "nosuf": {}}


def resolve_pfr_url(full_name: str, pfr_index: dict[str, Any] | None = None) -> str:
    clean = _trunc(full_name, 48)
    if not clean:
        return f"https://{PFR_HOST}/"
    if isinstance(pfr_index, dict):
        exact = pfr_index.get("exact") or {}
        nosuf = pfr_index.get("nosuf") or {}
        bid = exact.get(_fold_player_name(clean, strip_suffix=False)) or nosuf.get(_fold_player_name(clean, strip_suffix=True)) or ""
        if isinstance(bid, str) and _PFR_ID_RE.fullmatch(bid):
            return f"https://{PFR_HOST}/players/{bid[0].upper()}/{bid}.htm"
    return f"https://{PFR_HOST}/search/search.fcgi?search={urllib.parse.quote_plus(clean)}"


def _recent_players_path() -> str:
    return os.path.join(_cache_dir(), "recent_players.json")


def load_recent_players() -> list[dict[str, Any]]:
    raw = _open_private_read(_recent_players_path(), MAX_CONFIG_BYTES)
    if not raw:
        return []
    try:
        arr = json.loads(raw.decode("utf-8"))
        if isinstance(arr, list):
            return [x for x in arr if isinstance(x, dict) and _ATHLETE_ID_RE.fullmatch(str(x.get("id") or ""))][:8]
    except Exception:
        pass
    return []


def record_recent_player(profile: dict[str, Any], limit: int = 6) -> list[dict[str, Any]]:
    aid = str(profile.get("id") or "")
    if not _ATHLETE_ID_RE.fullmatch(aid):
        return load_recent_players()
    compact = {
        "id": aid,
        "name": _trunc(profile.get("name") or "", 40),
        "team": _norm_code(profile.get("team")) or _trunc(profile.get("team") or "", 6).upper(),
        "pos": _trunc(profile.get("pos") or "", 6),
        "jersey": _trunc(profile.get("jersey") or "", 4),
        "statCategory": _trunc(profile.get("statCategory") or "passing", 16),
        "pfrUrl": _trunc(profile.get("pfrUrl") or "", 160),
    }
    prev = [x for x in load_recent_players() if str(x.get("id") or "") != aid]
    updated = [compact] + prev[: max(0, limit - 1)]
    try:
        _write_private_atomic(_recent_players_path(), json.dumps(updated).encode("utf-8"))
    except OSError:
        pass
    return updated


def clear_recent_players() -> None:
    try:
        _write_private_atomic(_recent_players_path(), b"[]\n")
    except OSError:
        pass


def parse_player_search(raw: dict[str, Any], pfr_index: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for it in raw.get("items") or []:
        if not isinstance(it, dict):
            continue
        aid = str(it.get("id") or "").strip()
        if not _ATHLETE_ID_RE.fullmatch(aid) or aid in seen:
            continue
        name = _trunc(it.get("displayName") or it.get("name") or "", 40)
        if not name:
            continue
        team_abbr = ""
        rels = it.get("teamRelationships") or []
        if isinstance(rels, list) and rels and isinstance(rels[0], dict):
            core = rels[0].get("core") if isinstance(rels[0].get("core"), dict) else {}
            team_abbr = _norm_code(core.get("abbreviation")) or _trunc(core.get("abbreviation") or "", 6).upper()
        if not team_abbr and isinstance(it.get("team"), dict):
            team_abbr = _norm_code(it["team"].get("abbreviation")) or _trunc(it["team"].get("abbreviation") or "", 6).upper()
        pos_obj = it.get("position")
        pos = _trunc((pos_obj.get("abbreviation") if isinstance(pos_obj, dict) else pos_obj) or "", 6)
        jersey = _trunc(it.get("jersey") or "", 4)
        seen.add(aid)
        out.append({
            "id": aid,
            "name": name,
            "team": team_abbr,
            "pos": pos,
            "jersey": jersey,
            "pfrUrl": resolve_pfr_url(name, pfr_index),
        })
        if len(out) >= 8:
            break
    return out


def search_players(
    query: str,
    *,
    search_url: str = ESPN_PLAYER_SEARCH_URL,
    pfr_url: str = PFR_INDEX_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    q = " ".join(str(query or "").split())[:48]
    if len(q) < 2:
        return {"ok": True, "query": q, "results": []}
    qs = urllib.parse.urlencode({
        "query": q,
        "limit": "8",
        "type": "player",
        "sport": "football",
        "league": "nfl",
    })
    url = f"{search_url}?{qs}"
    deadline = time.monotonic() + WALL_DEADLINE_SEC

    def _fetch_search() -> dict[str, Any]:
        raw, resp_headers = _fetch_https_bytes(
            url,
            allow_test_host or ESPN_WEB_HOST,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
            wall_deadline=deadline,
        )
        if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = _safe_decompress_gzip(raw)
        obj = json.loads(raw.decode("utf-8"))
        return obj if isinstance(obj, dict) else {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_search = pool.submit(_fetch_search)
        f_pfr = pool.submit(
            _load_pfr_index,
            force=False,
            allow_network=True,
            pfr_url=pfr_url,
            allow_test_host=allow_test_host,
            ssl_ctx=ssl_ctx,
        )
        raw_search = f_search.result()
        pfr_idx = f_pfr.result()

    return {
        "ok": True,
        "query": q,
        "results": parse_player_search(raw_search, pfr_idx),
    }


def _choose_stat_category(pos: str, available_cats: dict[str, dict[str, Any]]) -> str:
    p = str(pos or "").strip().upper()
    pos_map = {
        "QB": "passing",
        "RB": "rushing",
        "FB": "rushing",
        "HB": "rushing",
        "WR": "receiving",
        "TE": "receiving",
        "PK": "kicking",
        "K": "kicking",
        "P": "punting",
        "DE": "defensive",
        "DT": "defensive",
        "DL": "defensive",
        "NT": "defensive",
        "LB": "defensive",
        "ILB": "defensive",
        "OLB": "defensive",
        "MLB": "defensive",
        "CB": "defensive",
        "S": "defensive",
        "SS": "defensive",
        "FS": "defensive",
        "DB": "defensive",
        "EDGE": "defensive",
    }
    preferred = pos_map.get(p)
    if preferred and preferred in available_cats:
        return preferred
    for fallback in ("passing", "rushing", "receiving", "defensive", "kicking", "punting"):
        if fallback in available_cats:
            return fallback
    return preferred or "passing"


def _build_label_index_first(labels: list[Any]) -> dict[str, int]:
    """Map stripped uppercase labels -> FIRST occurrence index (avoids later duplicate 'YDS'/'AVG' collisions)."""
    idx_map: dict[str, int] = {}
    for i, lb in enumerate(labels or []):
        key = str(lb or "").strip().upper()
        if key and key not in idx_map:
            idx_map[key] = i
    return idx_map


def _extract_nfl_split(
    category: str,
    vals: list[Any],
    labels: list[Any],
    *,
    label: str,
    season_name: str = "",
    secondary_rec: dict[str, str] | None = None,
) -> dict[str, str]:
    if not isinstance(vals, list) or not vals:
        return {}
    idx_map = _build_label_index_first(labels)

    def get_col(key: str) -> str:
        i = idx_map.get(key)
        if i is None or i >= len(vals):
            return "-"
        v = _trunc(vals[i], 12)
        return v if v else "-"

    gp = get_col("GP")
    if gp in ("", "-", "0"):
        return {}

    base: dict[str, str] = {
        "label": _trunc(label, 24),
        "season": _trunc(season_name, 16),
        "gp": gp,
    }
    if category == "passing":
        base.update({
            "cmp": get_col("CMP"),
            "att": get_col("ATT"),
            "cmpPct": get_col("CMP%"),
            "yds": get_col("YDS"),
            "avg": get_col("AVG"),
            "td": get_col("TD"),
            "ints": get_col("INT"),
            "lng": get_col("LNG"),
            "sacks": get_col("SACK"),
            "rtg": get_col("RTG"),
            "qbr": get_col("QBR"),
        })
    elif category == "rushing":
        rec_src = secondary_rec or {}
        base.update({
            "car": get_col("CAR"),
            "yds": get_col("YDS"),
            "avg": get_col("AVG"),
            "td": get_col("TD"),
            "lng": get_col("LNG"),
            "fd": get_col("FD"),
            "fum": get_col("FUM"),
            "lst": get_col("LST"),
            "rec": rec_src.get("rec", "-"),
            "recYds": rec_src.get("yds", "-"),
            "recTd": rec_src.get("td", "-"),
        })
    elif category == "receiving":
        base.update({
            "rec": get_col("REC"),
            "tgts": get_col("TGTS"),
            "yds": get_col("YDS"),
            "avg": get_col("AVG"),
            "td": get_col("TD"),
            "lng": get_col("LNG"),
            "fd": get_col("FD"),
            "fum": get_col("FUM"),
            "lst": get_col("LST"),
        })
    elif category == "defensive":
        # ESPN defensive labels: GP, TOT, SOLO, AST, SACK, FF, FR, YDS, INT, YDS, AVG, TD, LNG, PD, STF, STFYDS, KB
        base.update({
            "tot": get_col("TOT"),
            "solo": get_col("SOLO"),
            "ast": get_col("AST"),
            "sacks": get_col("SACK"),
            "tfl": get_col("STF") if "STF" in idx_map else get_col("TFL"),
            "ints": get_col("INT"),
            "pd": get_col("PD"),
            "ff": get_col("FF"),
            "fr": get_col("FR"),
            "td": get_col("TD"),
        })
    elif category == "kicking":
        xpm = get_col("XPM")
        xpa = get_col("XPA")
        xp_val = f"{xpm}-{xpa}" if (xpm != "-" and xpa != "-") else get_col("XP")
        base.update({
            "fg": get_col("FG"),
            "fgPct": get_col("FG%"),
            "fg20": get_col("20-29"),
            "fg30": get_col("30-39"),
            "fg40": get_col("40-49"),
            "fg50": get_col("50+"),
            "lng": get_col("LNG"),
            "xp": xp_val,
            "pts": get_col("PTS"),
        })
    elif category == "punting":
        base.update({
            "punts": get_col("PUNTS"),
            "yds": get_col("YDS"),
            "avg": get_col("AVG"),
            "net": get_col("NET"),
            "lng": get_col("LNG"),
            "in20": get_col("IN20"),
            "in20Pct": get_col("IN20%"),
            "tb": get_col("TB"),
        })
    return base


def _group_category_by_year(cat_obj: dict[str, Any]) -> tuple[list[Any], dict[int, tuple[int, int, str, list[Any]]], list[Any]]:
    labels = cat_obj.get("labels") if isinstance(cat_obj.get("labels"), list) else []
    idx_map = _build_label_index_first(labels)
    gp_idx = idx_map.get("GP")

    by_year: dict[int, tuple[int, int, str, list[Any]]] = {}
    for row in cat_obj.get("statistics") or []:
        if not isinstance(row, dict):
            continue
        s_obj = row.get("season") if isinstance(row.get("season"), dict) else {}
        year = _parse_int_safe(s_obj.get("year"))
        if year < 1920 or year > 2100:
            continue
        vals = row.get("stats") if isinstance(row.get("stats"), list) else []
        if not vals:
            continue
        gp_num = _parse_int_safe(vals[gp_idx]) if (gp_idx is not None and gp_idx < len(vals)) else 0
        if gp_num <= 0:
            continue
        slug = str(row.get("teamSlug") or "").lower()
        is_totals = 1 if (row.get("teamId") is None or "totals" in slug) else 0
        s_disp = _trunc(s_obj.get("displayName") or str(year), 16)
        cand = (is_totals, gp_num, s_disp, vals)
        prev = by_year.get(year)
        if prev is None or (cand[0], cand[1]) > (prev[0], prev[1]):
            by_year[year] = cand

    totals = cat_obj.get("totals") if isinstance(cat_obj.get("totals"), list) else []
    return labels, by_year, totals


def _parse_stats_seasons(
    pos: str,
    stats_raw: dict[str, Any],
) -> tuple[str, dict[str, str], dict[str, str], dict[str, str]]:
    """Extract (statCategory, season, lastSeason, career) splits from ESPN NFL /stats or /overview."""
    if not isinstance(stats_raw, dict):
        return _choose_stat_category(pos, {}), {}, {}, {}

    cats_list = stats_raw.get("categories")
    if isinstance(cats_list, list) and cats_list:
        by_name: dict[str, dict[str, Any]] = {}
        for c in cats_list:
            if not isinstance(c, dict):
                continue
            cname = str(c.get("name") or "").strip().lower()
            if cname in ("passing", "rushing", "receiving", "defensive", "kicking", "punting"):
                if c.get("statistics") or c.get("totals"):
                    by_name[cname] = c

        stat_cat = _choose_stat_category(pos, by_name)
        cat_obj = by_name.get(stat_cat)
        if not isinstance(cat_obj, dict):
            return stat_cat, {}, {}, {}

        labels, by_year, totals = _group_category_by_year(cat_obj)

        # For RBs/rushing players, also look up matching-year receiving stats (REC, REC YDS, REC TD).
        rec_by_year: dict[int, dict[str, str]] = {}
        rec_career: dict[str, str] = {}
        if stat_cat == "rushing" and "receiving" in by_name:
            r_labels, r_years, r_totals = _group_category_by_year(by_name["receiving"])
            for yr, (_, _, disp, rvals) in r_years.items():
                rec_by_year[yr] = _extract_nfl_split("receiving", rvals, r_labels, label="Receiving", season_name=disp)
            if r_totals:
                rec_career = _extract_nfl_split("receiving", r_totals, r_labels, label="Career", season_name="Career")

        years_sorted = sorted(by_year.keys())
        season_stats: dict[str, str] = {}
        last_season_stats: dict[str, str] = {}
        if years_sorted:
            y_cur = years_sorted[-1]
            _, _, cur_disp, cur_vals = by_year[y_cur]
            season_stats = _extract_nfl_split(
                stat_cat, cur_vals, labels,
                label="Regular Season", season_name=cur_disp,
                secondary_rec=rec_by_year.get(y_cur),
            )
        if len(years_sorted) >= 2:
            y_prev = years_sorted[-2]
            _, _, prev_disp, prev_vals = by_year[y_prev]
            last_season_stats = _extract_nfl_split(
                stat_cat, prev_vals, labels,
                label="Last Season", season_name=prev_disp,
                secondary_rec=rec_by_year.get(y_prev),
            )
        career_stats = _extract_nfl_split(
            stat_cat, totals, labels,
            label="Career", season_name="Career",
            secondary_rec=rec_career,
        )
        return stat_cat, season_stats, last_season_stats, career_stats

    # Fallback path: /athletes/{id}/overview statistics.splits format
    stat_cat = _choose_stat_category(pos, {})
    stats_block = stats_raw.get("statistics") if isinstance(stats_raw.get("statistics"), dict) else {}
    labels = stats_block.get("labels") if isinstance(stats_block.get("labels"), list) else []
    season_stats = {}
    career_stats = {}
    for sp in stats_block.get("splits") or []:
        if not isinstance(sp, dict):
            continue
        sp_name = str(sp.get("displayName") or "").lower()
        vals = sp.get("stats") if isinstance(sp.get("stats"), list) else []
        if "career" in sp_name and not career_stats:
            career_stats = _extract_nfl_split(stat_cat, vals, labels, label="Career", season_name="Career")
        elif not season_stats:
            season_stats = _extract_nfl_split(stat_cat, vals, labels, label=str(sp.get("displayName") or "Regular Season"))
    return stat_cat, season_stats, {}, career_stats


def parse_player_gamelog(
    gamelog_raw: dict[str, Any] | None,
    stat_category: str = "passing",
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Parse up to `limit` most recent Regular/Postseason NFL games from ESPN /gamelog.

    Uses ESPN's canonical `names` array first so duplicate display labels like
    `YDS`/`AVG`/`TD`/`LNG` (e.g. RB rushing + receiving or QB passing + rushing)
    never collide.
    """
    if not isinstance(gamelog_raw, dict):
        return []

    raw_names = gamelog_raw.get("names") if isinstance(gamelog_raw.get("names"), list) else []
    name_idx = {str(n or "").strip(): i for i, n in enumerate(raw_names) if str(n or "").strip()}
    raw_labels = [str(lb or "").strip().upper() for lb in (gamelog_raw.get("labels") or [])]
    label_idx = _build_label_index_first(raw_labels)
    events_meta = gamelog_raw.get("events") if isinstance(gamelog_raw.get("events"), dict) else {}

    cat = str(stat_category or "passing").lower()
    rows: list[tuple[int, int, dict[str, Any]]] = []
    seen_ids: set[str] = set()
    seq = 0

    for st in gamelog_raw.get("seasonTypes") or []:
        if not isinstance(st, dict):
            continue
        st_name = str(st.get("displayName") or "").lower()
        if "preseason" in st_name:
            continue
        for cobj in st.get("categories") or []:
            if not isinstance(cobj, dict):
                continue
            cname = str(cobj.get("displayName") or "").lower()
            if "preseason" in cname:
                continue
            for ev in cobj.get("events") or []:
                if not isinstance(ev, dict):
                    continue
                eid = str(ev.get("eventId") or "").strip()
                if not eid or eid in seen_ids:
                    continue
                vals = ev.get("stats") if isinstance(ev.get("stats"), list) else []
                if not vals:
                    continue
                seen_ids.add(eid)
                meta = events_meta.get(eid) if isinstance(events_meta.get(eid), dict) else {}
                epoch = _parse_iso_epoch(meta.get("gameDate"))
                opp_obj = meta.get("opponent") if isinstance(meta.get("opponent"), dict) else {}
                opp_raw = str(opp_obj.get("abbreviation") or "").upper()
                opp = _norm_code(opp_raw) or _trunc(opp_raw, 6)
                at_vs_raw = str(meta.get("atVs") or "").strip().lower()
                at_vs = "@" if at_vs_raw == "@" else "vs"
                res_raw = str(meta.get("gameResult") or "").strip().upper()
                result = res_raw if res_raw in ("W", "L", "T") else ""
                score = _trunc(meta.get("score") or "", 16)

                def get_by(cname_key: str, fallback_label: str = "") -> str:
                    i = name_idx.get(cname_key)
                    if i is None and fallback_label:
                        i = label_idx.get(fallback_label)
                    if i is None or i >= len(vals):
                        return "-"
                    v = _trunc(vals[i], 12)
                    return v if v else "-"

                entry: dict[str, Any] = {
                    "eventId": _trunc(eid, 20),
                    "epochSec": epoch,
                    "atVs": at_vs,
                    "opponent": opp,
                    "result": result,
                    "score": score,
                }
                if cat == "rushing":
                    entry.update({
                        "car": get_by("rushingAttempts", "CAR"),
                        "yds": get_by("rushingYards", "YDS"),
                        "avg": get_by("yardsPerRushAttempt", "AVG"),
                        "td": get_by("rushingTouchdowns", "TD"),
                        "lng": get_by("longRushing", "LNG"),
                        "rec": get_by("receptions", "REC"),
                        "tgts": get_by("receivingTargets", "TGTS"),
                        "recYds": get_by("receivingYards"),
                        "recTd": get_by("receivingTouchdowns"),
                    })
                elif cat == "receiving":
                    entry.update({
                        "rec": get_by("receptions", "REC"),
                        "tgts": get_by("receivingTargets", "TGTS"),
                        "yds": get_by("receivingYards", "YDS"),
                        "avg": get_by("yardsPerReception", "AVG"),
                        "td": get_by("receivingTouchdowns", "TD"),
                        "lng": get_by("longReception", "LNG"),
                        "car": get_by("rushingAttempts", "CAR"),
                        "rushYds": get_by("rushingYards"),
                    })
                elif cat == "defensive":
                    entry.update({
                        "tot": get_by("totalTackles", "TOT"),
                        "solo": get_by("soloTackles", "SOLO"),
                        "ast": get_by("assistTackles", "AST"),
                        "sacks": get_by("sacks", "SACK"),
                        "tfl": get_by("stuffs", "STF"),
                        "ints": get_by("interceptions", "INT"),
                        "pd": get_by("passesDefended", "PD"),
                        "ff": get_by("fumblesForced", "FF"),
                        "fr": get_by("fumblesRecovered", "FR"),
                    })
                elif cat == "kicking":
                    entry.update({
                        "fg": get_by("fieldGoalsMade-fieldGoalAttempts", "FG"),
                        "fgPct": get_by("fieldGoalPct", "FG%"),
                        "fg40": get_by("fieldGoalsMade40_49-fieldGoalAttempts40_49", "40-49"),
                        "fg50": get_by("fieldGoalsMade50-fieldGoalAttempts50", "50+"),
                        "lng": get_by("longFieldGoalMade", "LNG"),
                        "xp": get_by("extraPointsMade-extraPointAttempts", "XP"),
                        "pts": get_by("totalKickingPoints", "PTS"),
                    })
                elif cat == "punting":
                    entry.update({
                        "punts": get_by("punts", "PUNTS"),
                        "yds": get_by("puntYards", "YDS"),
                        "avg": get_by("grossAvgPuntYards", "AVG"),
                        "net": get_by("netAvgPuntYards", "NET"),
                        "lng": get_by("longPunt", "LNG"),
                        "in20": get_by("puntsInside20", "IN20"),
                        "tb": get_by("touchbacks", "TB"),
                    })
                else:
                    cmp_v = get_by("completions", "CMP")
                    att_v = get_by("passingAttempts", "ATT")
                    c_att = f"{cmp_v}/{att_v}" if (cmp_v != "-" and att_v != "-") else "-"
                    entry.update({
                        "cAtt": c_att,
                        "yds": get_by("passingYards", "YDS"),
                        "cmpPct": get_by("completionPct", "CMP%"),
                        "td": get_by("passingTouchdowns", "TD"),
                        "ints": get_by("interceptions", "INT"),
                        "sacks": get_by("sacks", "SACK"),
                        "rtg": get_by("QBRating", "RTG"),
                        "rushYds": get_by("rushingYards"),
                        "rushTd": get_by("rushingTouchdowns"),
                    })

                rows.append((epoch, seq, entry))
                seq += 1

    rows.sort(key=lambda item: (-item[0], item[1]))
    cap = max(1, min(20, int(limit)))
    return [item[2] for item in rows[:cap]]


def parse_player_profile(
    athlete_id: str,
    bio_raw: dict[str, Any],
    stats_raw: dict[str, Any],
    pfr_index: dict[str, Any] | None = None,
    gamelog_raw: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ath = bio_raw.get("athlete") if isinstance(bio_raw.get("athlete"), dict) else {}
    name = _trunc(ath.get("displayName") or ath.get("fullName") or "", 40)
    tm = ath.get("team") if isinstance(ath.get("team"), dict) else {}
    team_abbr = _norm_code(tm.get("abbreviation")) or _trunc(tm.get("abbreviation") or "", 6).upper()
    team_name = _trunc(tm.get("shortDisplayName") or tm.get("name") or team_abbr, 24)
    pos = _trunc((ath.get("position") or {}).get("abbreviation") or "", 6)
    jersey = _trunc(ath.get("jersey") or "", 4)
    height = _trunc(ath.get("displayHeight") or "", 12)
    weight = _trunc(ath.get("displayWeight") or "", 12)
    age = _parse_int_safe(ath.get("age")) if ath.get("age") is not None else 0
    active = bool(ath.get("active", True))

    stat_cat, season_stats, last_season_stats, career_stats = _parse_stats_seasons(pos, stats_raw)
    last10_games = parse_player_gamelog(gamelog_raw, stat_category=stat_cat, limit=10)

    return {
        "ok": True,
        "id": athlete_id,
        "name": name,
        "team": team_abbr,
        "teamName": team_name,
        "pos": pos,
        "jersey": jersey,
        "height": height,
        "weight": weight,
        "age": age,
        "active": active,
        "statCategory": stat_cat,
        "pfrUrl": resolve_pfr_url(name, pfr_index),
        "season": season_stats,
        "lastSeason": last_season_stats,
        "career": career_stats,
        "last10Games": last10_games,
    }


def fetch_player_stats(
    athlete_id: str,
    *,
    force: bool = False,
    athlete_base: str = ESPN_ATHLETE_BASE,
    pfr_url: str = PFR_INDEX_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    aid = str(athlete_id or "").strip()
    if not _ATHLETE_ID_RE.fullmatch(aid):
        raise ValueError("Invalid ESPN athlete ID")

    cache_path = os.path.join(_cache_dir(), f"player_{aid}_v1.json")
    if not force:
        try:
            st = os.lstat(cache_path)
            if (
                stat.S_ISREG(st.st_mode)
                and st.st_uid == os.getuid()
                and (time.time() - st.st_mtime) < PLAYER_STATS_CACHE_TTL_SEC
            ):
                raw_c = _open_private_read(cache_path, MAX_RESPONSE_BYTES)
                if raw_c:
                    cached = json.loads(raw_c.decode("utf-8"))
                    if isinstance(cached, dict) and cached.get("ok") and cached.get("name"):
                        cached["recentPlayers"] = record_recent_player(cached)
                        return cached
        except Exception:
            pass

    deadline = time.monotonic() + WALL_DEADLINE_SEC
    base = athlete_base.rstrip("/")
    host = allow_test_host or ESPN_WEB_HOST

    def _get_json(url: str) -> dict[str, Any]:
        raw, resp_headers = _fetch_https_bytes(
            url,
            host,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
            wall_deadline=deadline,
        )
        if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = _safe_decompress_gzip(raw)
        obj = json.loads(raw.decode("utf-8"))
        return obj if isinstance(obj, dict) else {}

    def _get_json_optional(url: str) -> dict[str, Any]:
        try:
            return _get_json(url)
        except Exception:
            return {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        f_bio = pool.submit(_get_json, f"{base}/{aid}")
        f_stats = pool.submit(_get_json_optional, f"{base}/{aid}/stats")
        f_gamelog = pool.submit(_get_json_optional, f"{base}/{aid}/gamelog")
        f_pfr = pool.submit(
            _load_pfr_index,
            force=False,
            allow_network=True,
            pfr_url=pfr_url,
            allow_test_host=allow_test_host,
            ssl_ctx=ssl_ctx,
        )
        bio = f_bio.result()
        stats_data = f_stats.result()
        gamelog_data = f_gamelog.result()
        pfr_idx = f_pfr.result()

    if not stats_data or not stats_data.get("categories"):
        ov = _get_json_optional(f"{base}/{aid}/overview")
        if ov:
            stats_data = ov

    profile = parse_player_profile(aid, bio, stats_data, pfr_idx, gamelog_raw=gamelog_data)
    if not profile["name"]:
        raise ValueError("Could not load player profile right now")

    try:
        _write_private_atomic(cache_path, json.dumps(profile).encode("utf-8"))
    except OSError:
        pass
    profile["recentPlayers"] = record_recent_player(profile)
    return profile


def _top_players_cache_path() -> str:
    return os.path.join(_cache_dir(), "top_players_v1.json")


def _fmt_int_stat(val: Any, *, dash_if_zero: bool = False, with_commas: bool = False) -> str:
    s = str(val if val is not None else "").strip().replace(",", "")
    if not s or s == "-":
        return "-"
    try:
        n = int(round(float(s)))
        if dash_if_zero and n == 0:
            return "-"
        return f"{n:,}" if with_commas else str(n)
    except ValueError:
        return _trunc(s, 8)


def load_cached_top_players(*, max_age_sec: int | None = None) -> dict[str, Any] | None:
    cache_path = _top_players_cache_path()
    try:
        st = os.lstat(cache_path)
        if not (stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()):
            return None
        if max_age_sec is not None and (time.time() - st.st_mtime) >= max_age_sec:
            return None
        raw = _open_private_read(cache_path, MAX_RESPONSE_BYTES)
        if not raw:
            return None
        obj = json.loads(raw.decode("utf-8"))
        if isinstance(obj, dict) and obj.get("ok") and isinstance(obj.get("players"), list) and obj["players"]:
            return obj
    except Exception:
        pass
    return None


def _top_players_have_stats(players: list[dict[str, Any]]) -> bool:
    for p in players:
        if any(
            str(p.get(k) or "-") not in ("", "-", "0")
            for k in ("gp", "passYds", "rushYds", "recYds", "td")
        ):
            return True
    return False


def parse_yahoo_top_players(raw: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
    """Parse Yahoo Fantasy NFL public read-only players sorted by season rank (AR)."""
    if not isinstance(raw, dict):
        return []
    fc = raw.get("fantasy_content")
    if not isinstance(fc, dict):
        return []
    game = fc.get("game")
    if not isinstance(game, list) or len(game) < 2 or not isinstance(game[1], dict):
        return []
    players_obj = game[1].get("players")
    if not isinstance(players_obj, dict):
        return []

    cap = max(1, min(25, int(limit)))
    try:
        count = int(players_obj.get("count") or 0)
    except (TypeError, ValueError):
        count = 0

    out: list[dict[str, Any]] = []
    for idx in range(min(count, cap)):
        wrapper = players_obj.get(str(idx))
        if not isinstance(wrapper, dict):
            continue
        p_arr = wrapper.get("player")
        if not isinstance(p_arr, list) or not p_arr or not isinstance(p_arr[0], list):
            continue
        info: dict[str, Any] = {}
        for chunk in p_arr[0]:
            if isinstance(chunk, dict):
                info.update(chunk)
        name_obj = info.get("name") if isinstance(info.get("name"), dict) else {}
        name = _trunc(name_obj.get("full") or "", 40)
        if not name:
            continue
        team = _norm_code(info.get("editorial_team_abbr")) or _trunc(info.get("editorial_team_abbr") or "", 6).upper()
        pos = _trunc(info.get("display_position") or info.get("primary_position") or "", 10)
        jersey = _trunc(info.get("uniform_number") or "", 4)

        stat_map: dict[str, str] = {}
        if len(p_arr) > 1 and isinstance(p_arr[1], dict):
            ps = p_arr[1].get("player_stats")
            if isinstance(ps, dict):
                for s_entry in ps.get("stats") or []:
                    if isinstance(s_entry, dict) and isinstance(s_entry.get("stat"), dict):
                        sid = str(s_entry["stat"].get("stat_id") or "")
                        sval = str(s_entry["stat"].get("value") or "")
                        if sid:
                            stat_map[sid] = sval

        gp_val = _fmt_int_stat(stat_map.get("0"), dash_if_zero=True)
        py_n = _parse_int_safe(stat_map.get("4"))
        ptd_n = _parse_int_safe(stat_map.get("5"))
        ry_n = _parse_int_safe(stat_map.get("9"))
        rtd_n = _parse_int_safe(stat_map.get("10"))
        rec_n = _parse_int_safe(stat_map.get("11"))
        recy_n = _parse_int_safe(stat_map.get("12"))
        rectd_n = _parse_int_safe(stat_map.get("13"))
        rettd_n = _parse_int_safe(stat_map.get("15"))
        tot_td = ptd_n + rtd_n + rectd_n + rettd_n

        has_pass = py_n != 0 or ptd_n != 0
        has_rush = ry_n != 0 or rtd_n != 0
        has_rec = rec_n != 0 or recy_n != 0 or rectd_n != 0

        out.append({
            "rank": len(out) + 1,
            "id": "",
            "name": name,
            "team": team,
            "pos": pos,
            "jersey": jersey,
            "gp": gp_val,
            "passYds": f"{py_n:,}" if has_pass else "-",
            "passTd": str(ptd_n) if has_pass else "-",
            "rushYds": f"{ry_n:,}" if has_rush else "-",
            "rushTd": str(rtd_n) if has_rush else "-",
            "rec": str(rec_n) if has_rec else "-",
            "recYds": f"{recy_n:,}" if has_rec else "-",
            "td": str(tot_td) if (tot_td > 0 or gp_val != "-") else "-",
        })
    return out


def parse_espn_top_passers(raw: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
    """Fallback parser for ESPN qualified NFL passing yards leaders."""
    if not isinstance(raw, dict):
        return []
    cat_idx: dict[str, dict[str, int]] = {}
    for c in raw.get("categories") or []:
        if not isinstance(c, dict):
            continue
        cname = str(c.get("name") or "")
        names = [str(n or "") for n in (c.get("names") or [])]
        if cname and names:
            cat_idx[cname] = {n: i for i, n in enumerate(names)}

    cap = max(1, min(25, int(limit)))
    out: list[dict[str, Any]] = []
    for entry in raw.get("athletes") or []:
        if not isinstance(entry, dict):
            continue
        ath = entry.get("athlete") if isinstance(entry.get("athlete"), dict) else {}
        aid = str(ath.get("id") or "").strip()
        aid_clean = aid if _ATHLETE_ID_RE.fullmatch(aid) else ""
        name = _trunc(ath.get("displayName") or ath.get("shortName") or "", 40)
        if not name:
            continue
        team = _norm_code(ath.get("teamShortName") or ath.get("teamAbbreviation")) or _trunc(ath.get("teamShortName") or "", 6).upper()
        pos_obj = ath.get("position")
        pos = _trunc((pos_obj.get("abbreviation") if isinstance(pos_obj, dict) else pos_obj) or "QB", 6)
        jersey = _trunc(ath.get("jersey") or "", 4)

        by_cat: dict[str, list[Any]] = {}
        for c in entry.get("categories") or []:
            if isinstance(c, dict) and isinstance(c.get("totals"), list):
                by_cat[str(c.get("name") or "")] = c["totals"]

        def get_raw(cat_name: str, field: str) -> str:
            idx = (cat_idx.get(cat_name) or {}).get(field)
            vals = by_cat.get(cat_name) or []
            if idx is None or idx >= len(vals):
                return "-"
            return _trunc(vals[idx], 10)

        gp_val = _fmt_int_stat(get_raw("general", "gamesPlayed"), dash_if_zero=True)
        py_n = _parse_int_safe(get_raw("passing", "passingYards"))
        ptd_n = _parse_int_safe(get_raw("passing", "passingTouchdowns"))
        ry_n = _parse_int_safe(get_raw("rushing", "rushingYards"))
        rtd_n = _parse_int_safe(get_raw("rushing", "rushingTouchdowns"))
        rec_n = _parse_int_safe(get_raw("receiving", "receptions"))
        recy_n = _parse_int_safe(get_raw("receiving", "receivingYards"))
        rectd_n = _parse_int_safe(get_raw("receiving", "receivingTouchdowns"))
        tot_td = ptd_n + rtd_n + rectd_n

        has_pass = py_n != 0 or ptd_n != 0
        has_rush = ry_n != 0 or rtd_n != 0
        has_rec = rec_n != 0 or recy_n != 0 or rectd_n != 0

        out.append({
            "rank": len(out) + 1,
            "id": aid_clean,
            "name": name,
            "team": team,
            "pos": pos,
            "jersey": jersey,
            "gp": gp_val,
            "passYds": f"{py_n:,}" if has_pass else "-",
            "passTd": str(ptd_n) if has_pass else "-",
            "rushYds": f"{ry_n:,}" if has_rush else "-",
            "rushTd": str(rtd_n) if has_rush else "-",
            "rec": str(rec_n) if has_rec else "-",
            "recYds": f"{recy_n:,}" if has_rec else "-",
            "td": str(tot_td) if (tot_td > 0 or gp_val != "-") else "-",
        })
        if len(out) >= cap:
            break
    return out


def _resolve_espn_id_for_player(
    name: str,
    team_code: str,
    *,
    search_url: str = ESPN_PLAYER_SEARCH_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
    deadline: float | None = None,
) -> str:
    q = " ".join(str(name or "").split())[:48]
    if len(q) < 2:
        return ""
    qs = urllib.parse.urlencode({
        "query": q,
        "limit": "5",
        "type": "player",
        "sport": "football",
        "league": "nfl",
    })
    try:
        raw, resp_headers = _fetch_https_bytes(
            f"{search_url}?{qs}",
            allow_test_host or ESPN_WEB_HOST,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
            wall_deadline=deadline,
        )
        if resp_headers.get("content-encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = _safe_decompress_gzip(raw)
        obj = json.loads(raw.decode("utf-8"))
    except Exception:
        return ""
    candidates = parse_player_search(obj if isinstance(obj, dict) else {}, None)
    if not candidates:
        return ""
    want_exact = _fold_player_name(name, strip_suffix=False)
    want_nosuf = _fold_player_name(name, strip_suffix=True)
    want_team = _norm_code(team_code)

    best_id = ""
    best_score = -1
    for c in candidates:
        cid = str(c.get("id") or "")
        if not _ATHLETE_ID_RE.fullmatch(cid):
            continue
        score = 0
        cf_exact = _fold_player_name(c.get("name") or "", strip_suffix=False)
        cf_nosuf = _fold_player_name(c.get("name") or "", strip_suffix=True)
        if want_exact and cf_exact == want_exact:
            score += 10
        elif want_nosuf and cf_nosuf == want_nosuf:
            score += 8
        if want_team and _norm_code(c.get("team")) == want_team:
            score += 4
        if score > best_score:
            best_score = score
            best_id = cid
    return best_id or str(candidates[0].get("id") or "")


def fetch_top_players(
    *,
    force: bool = False,
    yahoo_url: str = YAHOO_TOP_PLAYERS_URL,
    yahoo_lastseason_url: str = YAHOO_TOP_PLAYERS_LASTSEASON_URL,
    espn_fallback_url: str = ESPN_TOP_PASSERS_URL,
    search_url: str = ESPN_PLAYER_SEARCH_URL,
    allow_test_host: str | None = None,
    ssl_ctx: ssl.SSLContext | None = None,
) -> dict[str, Any]:
    if not force:
        cached = load_cached_top_players(max_age_sec=TOP_PLAYERS_CACHE_TTL_SEC)
        if cached:
            return cached

    deadline = time.monotonic() + WALL_DEADLINE_SEC
    players: list[dict[str, Any]] = []
    source = "yahoo_fantasy"

    def _fetch_yahoo(u: str) -> list[dict[str, Any]]:
        raw_y, hdrs = _fetch_https_bytes(
            u,
            allow_test_host or YAHOO_FANTASY_HOST,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
            wall_deadline=deadline,
        )
        if hdrs.get("content-encoding", "").lower() == "gzip" or raw_y[:2] == b"\x1f\x8b":
            raw_y = _safe_decompress_gzip(raw_y)
        y_obj = json.loads(raw_y.decode("utf-8"))
        return parse_yahoo_top_players(y_obj, limit=20)

    # Primary: Yahoo Fantasy Football season rankings (sort=AR)
    try:
        players = _fetch_yahoo(yahoo_url)
        if players and not _top_players_have_stats(players) and yahoo_lastseason_url:
            prev_players = _fetch_yahoo(yahoo_lastseason_url)
            if prev_players and _top_players_have_stats(prev_players):
                players = prev_players
    except Exception:
        players = []

    if players:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futs = [
                pool.submit(
                    _resolve_espn_id_for_player,
                    p["name"],
                    p["team"],
                    search_url=search_url,
                    allow_test_host=allow_test_host,
                    ssl_ctx=ssl_ctx,
                    deadline=deadline,
                )
                for p in players
            ]
            for p, fut in zip(players, futs):
                try:
                    p["id"] = fut.result()
                except Exception:
                    p["id"] = ""
    else:
        stale = load_cached_top_players(max_age_sec=None)
        if stale:
            return stale
        source = "espn_passing"
        raw_e, hdrs = _fetch_https_bytes(
            espn_fallback_url,
            allow_test_host or ESPN_WEB_HOST,
            max_bytes=MAX_RESPONSE_BYTES,
            extra_headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
            ssl_ctx=ssl_ctx,
            wall_deadline=deadline,
        )
        if hdrs.get("content-encoding", "").lower() == "gzip" or raw_e[:2] == b"\x1f\x8b":
            raw_e = _safe_decompress_gzip(raw_e)
        e_obj = json.loads(raw_e.decode("utf-8"))
        players = parse_espn_top_passers(e_obj, limit=20)

    res = {
        "ok": True,
        "source": source,
        "players": players[:20],
    }
    if res["players"]:
        try:
            _write_private_atomic(_top_players_cache_path(), json.dumps(res).encode("utf-8"))
        except OSError:
            pass
    return res


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NFLLens NFL helper")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("save-config")
    sub.add_parser("ensure-logos")
    snap_p = sub.add_parser("snapshot")
    snap_p.add_argument("--force", action="store_true")
    stats_p = sub.add_parser("game-stats")
    stats_p.add_argument("event_id")
    stats_p.add_argument("--force", action="store_true")
    stand_p = sub.add_parser("standings")
    stand_p.add_argument("--force", action="store_true")
    psearch_p = sub.add_parser("player-search")
    psearch_p.add_argument("query")
    pstats_p = sub.add_parser("player-stats")
    pstats_p.add_argument("athlete_id")
    pstats_p.add_argument("--force", action="store_true")
    top_p = sub.add_parser("top-players")
    top_p.add_argument("--force", action="store_true")
    sub.add_parser("clear-recent-players")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "status":
            cfg = load_config()
            ldir, verified_logos = _scan_cached_logos(prune_invalid=True)
            cached_top = load_cached_top_players(max_age_sec=None)
            print(json.dumps({
                "ok": True,
                "configured": len(cfg["teams"]) > 0,
                "teams": cfg["teams"],
                "myServices": cfg["myServices"],
                "logoDir": ldir,
                "logosReady": len(verified_logos),
                "verifiedLogos": verified_logos,
                "recentPlayers": load_recent_players(),
                "topPlayers": (cached_top.get("players") if cached_top else []),
                "topPlayersSource": (cached_top.get("source") if cached_top else ""),
            }))
            return 0

        if args.cmd == "ensure-logos":
            ensure_team_logos(list(TEAM_ESPN_IDS.keys()))
            ldir, verified_logos = _scan_cached_logos(prune_invalid=True)
            print(json.dumps({
                "ok": True,
                "logoDir": ldir,
                "logosReady": len(verified_logos),
                "verifiedLogos": verified_logos,
            }))
            return 0

        if args.cmd == "save-config":
            raw = sys.stdin.read(MAX_CONFIG_BYTES + 1)
            if len(raw) > MAX_CONFIG_BYTES:
                raise ValueError("Config payload too large")
            payload = json.loads(raw or "{}")
            if not isinstance(payload, dict):
                raise ValueError("Invalid config payload")
            teams_in = payload.get("teams")
            if not isinstance(teams_in, list):
                teams_in = []
            svcs_in = payload.get("myServices")
            if svcs_in is not None and not isinstance(svcs_in, list):
                svcs_in = None
            cfg = save_config(teams_in, svcs_in)
            print(json.dumps({
                "ok": True,
                "configured": len(cfg["teams"]) > 0,
                "teams": cfg["teams"],
                "myServices": cfg["myServices"],
                "logoDir": _logos_dir(),
            }))
            return 0

        if args.cmd == "snapshot":
            cfg = load_config()
            snap = build_snapshot(cfg, force=bool(args.force))
            print(json.dumps(snap))
            return 0

        if args.cmd == "game-stats":
            res = fetch_game_stats(args.event_id, force=bool(args.force))
            print(json.dumps(res))
            return 0

        if args.cmd == "standings":
            res = fetch_standings(force=bool(args.force))
            print(json.dumps(res))
            return 0

        if args.cmd == "player-search":
            print(json.dumps(search_players(args.query)))
            return 0

        if args.cmd == "player-stats":
            print(json.dumps(fetch_player_stats(args.athlete_id, force=bool(args.force))))
            return 0

        if args.cmd == "top-players":
            print(json.dumps(fetch_top_players(force=bool(args.force))))
            return 0

        if args.cmd == "clear-recent-players":
            clear_recent_players()
            print(json.dumps({"ok": True, "recentPlayers": []}))
            return 0
    except Exception as exc:
        print(json.dumps({"ok": False, "error": _trunc(str(exc), 140)}))
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
