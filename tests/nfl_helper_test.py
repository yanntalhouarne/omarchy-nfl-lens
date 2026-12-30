#!/usr/bin/env python3
"""Unit tests for NFLLens helper (config safety, ESPN NFL, Yahoo Fantasy, PFR, logo cache, TLS deadlines)."""

from __future__ import annotations

import datetime
import gzip
import http.server
import json
import os
import socketserver
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HELPER_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "helpers"))
sys.path.insert(0, HELPER_DIR)
import nfl_helper  # noqa: E402


# Minimal valid 1x1 PNG (>100 bytes padded) for logo cache verification.
MINIMAL_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\x0bIDATx\x9cc\x60\x00\x00\x00\x02\x00\x01\xe2!\xbc3"
    + b"\x00" * 96
    + b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _make_self_signed_cert(tmp_dir: str) -> tuple[str, str]:
    cert = os.path.join(tmp_dir, "cert.pem")
    key = os.path.join(tmp_dir, "key.pem")
    subprocess.check_call(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", key, "-out", cert,
            "-days", "1", "-nodes",
            "-subj", "/CN=127.0.0.1",
            "-addext", "subjectAltName=IP:127.0.0.1",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return cert, key


class NflHelperTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._orig_cfg = os.environ.get("XDG_CONFIG_HOME")
        self._orig_cache = os.environ.get("XDG_CACHE_HOME")
        os.environ["XDG_CONFIG_HOME"] = os.path.join(self._tmp.name, "cfg")
        os.environ["XDG_CACHE_HOME"] = os.path.join(self._tmp.name, "cache")

    def tearDown(self) -> None:
        if self._orig_cfg is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._orig_cfg
        if self._orig_cache is None:
            os.environ.pop("XDG_CACHE_HOME", None)
        else:
            os.environ["XDG_CACHE_HOME"] = self._orig_cache
        self._tmp.cleanup()

    def test_config_validation_aliases_permissions_and_bounds(self) -> None:
        saved = nfl_helper.save_config(
            ["kc", "WAS", "INVALID", "JAC", "LA", "OAK", "SD", "sf", "det", "buf", "phi"],
            ["nfl_plus", "paramount", "bad_service", "sunday_ticket"],
        )
        self.assertEqual(saved["teams"], ["KC", "WSH", "JAX", "LAR", "LV", "LAC", "SF", "DET"])
        self.assertEqual(saved["myServices"], ["nfl_plus", "paramount", "sunday_ticket"])

        cfg_file = nfl_helper._config_path()
        mode = stat.S_IMODE(os.stat(cfg_file).st_mode)
        self.assertEqual(mode, 0o600)

        loaded = nfl_helper.load_config()
        self.assertEqual(loaded, saved)

    def test_refuses_non_https_and_untrusted_hosts(self) -> None:
        with self.assertRaises(ValueError):
            nfl_helper.fetch_espn_json("http://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard")
        with self.assertRaises(ValueError):
            nfl_helper.fetch_espn_json("https://evil.example.com/scoreboard")
        self.assertEqual(nfl_helper._sanitize_deeplink("https://evil.example.com/watch"), "")
        self.assertEqual(nfl_helper._sanitize_deeplink("javascript:alert(1)"), "")
        self.assertTrue(nfl_helper._sanitize_deeplink("https://www.nfl.com/plus/"))
        self.assertTrue(nfl_helper._sanitize_deeplink("https://www.pro-football-reference.com/players/M/MahoPa00.htm"))

    def test_snapshot_live_merge_and_32_team_logo_cache(self) -> None:
        cert, key = _make_self_signed_cert(self._tmp.name)

        now = int(time.time())
        future_iso = datetime.datetime.fromtimestamp(now + 7200, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        past_iso = datetime.datetime.fromtimestamp(now - 86400 * 3, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

        scoreboard_payload = {
            "week": {"number": 17},
            "events": [
                {
                    "id": "401873158",
                    "date": future_iso,
                    "competitions": [{
                        "id": "401873158",
                        "date": future_iso,
                        "venue": {"fullName": "Arrowhead Stadium"},
                        "status": {"period": 3, "displayClock": "6:42", "type": {"state": "in", "shortDetail": "Q3 · 6:42"}},
                        "competitors": [
                            {"homeAway": "home", "score": "21", "records": [{"type": "total", "summary": "11-5"}], "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                            {"homeAway": "away", "score": "17", "records": [{"type": "total", "summary": "13-2"}], "team": {"abbreviation": "BUF", "shortDisplayName": "Bills"}},
                        ],
                        "broadcasts": [{"market": "national", "names": ["CBS"]}],
                    }],
                }
            ],
        }

        schedule_payload = {
            "events": [
                {
                    "id": "401873158",
                    "date": future_iso,
                    "week": {"number": 17, "text": "Week 17"},
                    "competitions": [{
                        "id": "401873158",
                        "date": future_iso,
                        "status": {"type": {"state": "pre", "shortDetail": "4:25 PM"}},
                        "competitors": [
                            {"homeAway": "home", "score": {"value": 0}, "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                            {"homeAway": "away", "score": {"value": 0}, "team": {"abbreviation": "BUF", "shortDisplayName": "Bills"}},
                        ],
                        "broadcasts": [
                            {"type": {"shortName": "TV"}, "market": {"type": "National"}, "media": {"shortName": "CBS"}},
                            {"type": {"shortName": "Radio"}, "market": {"type": "National"}, "media": {"shortName": "Westwood One"}},
                        ],
                    }],
                },
                {
                    "id": "401873174",
                    "date": future_iso,
                    "week": {"number": 18, "text": "Week 18"},
                    "competitions": [{
                        "id": "401873174",
                        "date": future_iso,
                        "status": {"type": {"state": "pre", "shortDetail": "4:25 PM"}},
                        "competitors": [
                            {"homeAway": "home", "score": {"value": 0}, "team": {"abbreviation": "LA", "shortDisplayName": "Rams"}},
                            {"homeAway": "away", "score": {"value": 0}, "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                        ],
                        "broadcasts": [
                            {"type": {"shortName": "TV"}, "market": {"type": "National"}, "media": {"shortName": "FOX"}},
                        ],
                    }],
                },
                {
                    "id": "401873153",
                    "date": past_iso,
                    "week": {"number": 16, "text": "Week 16"},
                    "competitions": [{
                        "id": "401873153",
                        "date": past_iso,
                        "status": {"type": {"state": "post", "shortDetail": "Final"}},
                        "competitors": [
                            {"homeAway": "home", "winner": True, "score": {"value": 20}, "record": [{"type": "total", "displayValue": "10-5"}], "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                            {"homeAway": "away", "winner": False, "score": {"value": 9}, "record": [{"type": "total", "displayValue": "13-2"}], "team": {"abbreviation": "SF", "shortDisplayName": "49ers"}},
                        ],
                        "broadcasts": [
                            {"type": {"shortName": "TV"}, "market": {"type": "National"}, "media": {"shortName": "FOX"}},
                        ],
                    }],
                },
            ]
        }

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path.endswith("/scoreboard"):
                    body = json.dumps(scoreboard_payload).encode("utf-8")
                    ct = "application/json"
                elif self.path.endswith("/teams/12/schedule"):
                    body = json.dumps(schedule_payload).encode("utf-8")
                    ct = "application/json"
                elif self.path.startswith("/logos/") and self.path.endswith(".png"):
                    body = MINIMAL_PNG
                    ct = "image/png"
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", ct)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt: str, *args) -> None:
                pass

        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cert, key)
        client_ctx = ssl.create_default_context(cafile=cert)

        httpd = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            snap = nfl_helper.build_snapshot(
                {"teams": ["KC"], "myServices": ["nfl_plus", "paramount"]},
                force=True,
                base_url=f"https://127.0.0.1:{port}",
                logo_base_url=f"https://127.0.0.1:{port}/logos",
                allow_test_host="127.0.0.1",
                ssl_ctx=client_ctx,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()

        self.assertTrue(snap["ok"])
        self.assertEqual(snap["logosReady"], 32)
        self.assertEqual(len(snap["verifiedLogos"]), 32)
        self.assertIn("KC", snap["verifiedLogos"])
        self.assertIn("WSH", snap["verifiedLogos"])
        self.assertTrue(os.path.isfile(os.path.join(snap["logoDir"], "KC.png")))

        self.assertEqual(len(snap["liveGames"]), 1)
        lg = snap["liveGames"][0]
        self.assertEqual(lg["home"]["score"], 21)
        self.assertEqual(lg["away"]["abbr"], "BUF")
        self.assertTrue(all("Westwood" not in b["name"] for b in lg["broadcasts"]))

        self.assertEqual(len(snap["upcomingGames"]), 1)
        self.assertEqual(snap["upcomingGames"][0]["home"]["abbr"], "LAR")

        self.assertEqual(len(snap["recentGames"]), 1)
        self.assertEqual(snap["recentGames"][0]["away"]["abbr"], "SF")

    def test_game_stats_parsing_and_event_id_validation(self) -> None:
        for bad in ("", "abc", "../etc/passwd", "401873153&foo=1", "123"):
            with self.assertRaises(ValueError):
                nfl_helper.fetch_game_stats(bad)

        post_summary = {
            "header": {
                "competitions": [{
                    "status": {"type": {"state": "post", "shortDetail": "Final"}},
                    "competitors": [
                        {
                            "homeAway": "home",
                            "score": "20",
                            "record": [{"type": "total", "displayValue": "10-5"}],
                            "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"},
                            "linescores": [{"displayValue": "0"}, {"displayValue": "6"}, {"displayValue": "7"}, {"displayValue": "7"}],
                        },
                        {
                            "homeAway": "away",
                            "score": "9",
                            "record": [{"type": "total", "displayValue": "13-2"}],
                            "team": {"abbreviation": "SF", "shortDisplayName": "49ers"},
                            "linescores": [{"displayValue": "3"}, {"displayValue": "3"}, {"displayValue": "0"}, {"displayValue": "3"}],
                        },
                    ],
                }]
            },
            "boxscore": {
                "players": [
                    {
                        "team": {"abbreviation": "KC"},
                        "statistics": [
                            {
                                "name": "passing",
                                "labels": ["C/ATT", "YDS", "AVG", "TD", "INT", "SACKS", "QBR", "RTG"],
                                "athletes": [
                                    {"athlete": {"id": "3139477", "displayName": "Patrick Mahomes"}, "stats": ["23/35", "196", "5.6", "2", "1", "1-7", "49.2", "87.3"]},
                                ],
                            },
                            {
                                "name": "rushing",
                                "labels": ["CAR", "YDS", "AVG", "TD", "LONG"],
                                "athletes": [
                                    {"athlete": {"id": "4361529", "displayName": "Isiah Pacheco"}, "stats": ["20", "65", "3.3", "0", "14"]},
                                ],
                            },
                            {
                                "name": "receiving",
                                "labels": ["REC", "YDS", "AVG", "TD", "LONG", "TGTS"],
                                "athletes": [
                                    {"athlete": {"id": "15847", "displayName": "Travis Kelce"}, "stats": ["6", "60", "10.0", "1", "18", "8"]},
                                ],
                            },
                            {
                                "name": "defensive",
                                "labels": ["TOT", "SOLO", "SACKS", "TFL", "PD", "QB HTS", "TD"],
                                "athletes": [
                                    {"athlete": {"id": "4035687", "displayName": "Nick Bolton"}, "stats": ["12", "9", "0", "1", "0", "0", "0"]},
                                ],
                            },
                        ],
                    }
                ],
                "teams": [
                    {
                        "team": {"abbreviation": "SF"},
                        "statistics": [
                            {"name": "totalYards", "displayValue": "221"},
                            {"name": "netPassingYards", "displayValue": "184"},
                            {"name": "rushingYards", "displayValue": "37"},
                            {"name": "firstDowns", "displayValue": "11"},
                            {"name": "thirdDownEff", "displayValue": "4-13"},
                            {"name": "fourthDownEff", "displayValue": "1-2"},
                            {"name": "yardsPerPlay", "displayValue": "4.2"},
                            {"name": "turnovers", "displayValue": "3"},
                            {"name": "totalPenaltiesYards", "displayValue": "11-91"},
                            {"name": "possessionTime", "displayValue": "27:38"},
                        ],
                    },
                    {
                        "team": {"abbreviation": "KC"},
                        "statistics": [
                            {"name": "totalYards", "displayValue": "289"},
                            {"name": "netPassingYards", "displayValue": "189"},
                            {"name": "rushingYards", "displayValue": "100"},
                            {"name": "firstDowns", "displayValue": "19"},
                            {"name": "thirdDownEff", "displayValue": "7-14"},
                            {"name": "fourthDownEff", "displayValue": "1-1"},
                            {"name": "yardsPerPlay", "displayValue": "4.6"},
                            {"name": "turnovers", "displayValue": "1"},
                            {"name": "totalPenaltiesYards", "displayValue": "5-40"},
                            {"name": "possessionTime", "displayValue": "32:22"},
                        ],
                    },
                ],
            },
        }
        parsed = nfl_helper.parse_game_summary("401873153", post_summary)
        self.assertTrue(parsed["ok"])
        self.assertTrue(parsed["hasBoxscore"])
        self.assertEqual(parsed["home"]["linescores"], ["0", "6", "7", "7"])
        self.assertEqual(parsed["home"]["boxscore"]["passing"][0]["name"], "Patrick Mahomes")
        self.assertEqual(parsed["home"]["boxscore"]["passing"][0]["cAtt"], "23/35")
        self.assertEqual(parsed["home"]["boxscore"]["rushing"][0]["car"], "20")
        self.assertEqual(parsed["home"]["boxscore"]["receiving"][0]["rec"], "6")
        self.assertEqual(parsed["home"]["boxscore"]["defensive"][0]["tot"], "12")

        by_key = {s["key"]: s for s in parsed["teamStats"]}
        self.assertEqual(by_key["totYds"]["homeDisplay"], "289")
        self.assertAlmostEqual(by_key["third"]["homeNum"], 50.0)
        self.assertTrue(by_key["to"]["lowerBetter"])
        self.assertTrue(by_key["pen"]["lowerBetter"])
        self.assertEqual(by_key["pen"]["awayNum"], 91.0)
        self.assertEqual(by_key["top"]["awayNum"], 27 * 60 + 38)

        # Pre-game summary: falls back cleanly to season averages & PASS/RUSH/REC/TACK leaders.
        pre_summary = {
            "header": {
                "competitions": [{
                    "status": {"type": {"state": "pre", "shortDetail": "8:15 PM"}},
                    "competitors": [
                        {"homeAway": "home", "score": "0", "team": {"abbreviation": "CIN", "shortDisplayName": "Bengals"}},
                        {"homeAway": "away", "score": "0", "team": {"abbreviation": "BAL", "shortDisplayName": "Ravens"}},
                    ],
                }]
            },
            "boxscore": {
                "teams": [
                    {"team": {"abbreviation": "BAL"}, "statistics": [{"name": "totalPointsPerGame", "displayValue": "22.2"}, {"name": "totalPointsPerGameAllowed", "displayValue": "25.7"}]},
                    {"team": {"abbreviation": "CIN"}, "statistics": [{"name": "totalPointsPerGame", "displayValue": "27.4"}, {"name": "totalPointsPerGameAllowed", "displayValue": "23.1"}]},
                ]
            },
            "leaders": [
                {
                    "team": {"abbreviation": "CIN"},
                    "leaders": [
                        {"name": "passingYards", "leaders": [{"displayValue": "376/536, 4,133 YDS, 36 TD, 8 INT", "athlete": {"id": "3915511", "displayName": "Joe Burrow"}}]},
                        {"name": "totalTackles", "leaders": [{"displayValue": "117", "athlete": {"id": "4428209", "displayName": "Barrett Carter"}}]},
                    ],
                }
            ],
        }
        pre_parsed = nfl_helper.parse_game_summary("401873156", pre_summary)
        self.assertFalse(pre_parsed["hasBoxscore"])
        self.assertEqual(pre_parsed["home"]["leaders"][0]["category"], "PASS")
        self.assertEqual(pre_parsed["home"]["leaders"][0]["value"], "4,133 YDS · 36 TD")
        self.assertEqual(pre_parsed["home"]["leaders"][1]["category"], "TACK")
        self.assertEqual(pre_parsed["home"]["leaders"][1]["value"], "117 TKL")
        pre_keys = {s["key"]: s for s in pre_parsed["teamStats"]}
        self.assertEqual(pre_keys["ppg"]["homeDisplay"], "27.4")
        self.assertTrue(pre_keys["oppg"]["lowerBetter"])

    def test_standings_parsing_afc_nfc_and_ties(self) -> None:
        raw = {
            "season": {"displayName": "2026"},
            "children": [
                {
                    "name": "American Football Conference",
                    "standings": {
                        "entries": [
                            {
                                "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"},
                                "stats": [
                                    {"name": "playoffSeed", "value": 3, "displayValue": "3"},
                                    {"name": "wins", "value": 10, "displayValue": "10"},
                                    {"name": "losses", "value": 5, "displayValue": "5"},
                                    {"name": "ties", "value": 0, "displayValue": "0"},
                                    {"name": "winPercent", "value": 0.667, "displayValue": ".667"},
                                    {"name": "pointsFor", "value": 365, "displayValue": "365"},
                                    {"name": "pointsAgainst", "value": 294, "displayValue": "294"},
                                    {"name": "streak", "displayValue": "W2"},
                                    {"name": "pointDifferential", "displayValue": "+71"},
                                ],
                            },
                            {
                                "team": {"abbreviation": "BUF", "shortDisplayName": "Bills"},
                                "stats": [
                                    {"name": "playoffSeed", "value": 1, "displayValue": "1"},
                                    {"name": "wins", "value": 13, "displayValue": "13"},
                                    {"name": "losses", "value": 2, "displayValue": "2"},
                                    {"name": "ties", "value": 0, "displayValue": "0"},
                                    {"name": "winPercent", "value": 0.867, "displayValue": ".867"},
                                    {"name": "pointsFor", "value": 448, "displayValue": "448"},
                                    {"name": "pointsAgainst", "value": 329, "displayValue": "329"},
                                    {"name": "streak", "displayValue": "W3"},
                                    {"name": "pointDifferential", "displayValue": "119"},
                                ],
                            },
                        ]
                    },
                },
                {
                    "name": "National Football Conference",
                    "standings": {
                        "entries": [
                            {
                                "team": {"abbreviation": "WAS", "shortDisplayName": "Commanders"},
                                "stats": [
                                    {"name": "playoffSeed", "value": 7, "displayValue": "7"},
                                    {"name": "wins", "value": 8, "displayValue": "8"},
                                    {"name": "losses", "value": 6, "displayValue": "6"},
                                    {"name": "ties", "value": 1, "displayValue": "1"},
                                    {"name": "winPercent", "value": 0.567, "displayValue": ".567"},
                                    {"name": "pointsFor", "value": 330, "displayValue": "330"},
                                    {"name": "pointsAgainst", "value": 325, "displayValue": "325"},
                                    {"name": "streak", "displayValue": "T1"},
                                    {"name": "differential", "displayValue": "+5"},
                                ],
                            }
                        ]
                    },
                },
            ],
        }
        parsed = nfl_helper.parse_standings(raw)
        self.assertTrue(parsed["ok"])
        self.assertEqual(parsed["season"], "2026")
        self.assertEqual([t["abbr"] for t in parsed["afc"]], ["BUF", "KC"])
        self.assertEqual(parsed["afc"][0]["diff"], "+119")
        self.assertEqual(parsed["afc"][0]["pf"], "448")
        self.assertEqual(parsed["nfc"][0]["abbr"], "WSH")
        self.assertEqual(parsed["nfc"][0]["t"], 1)

    def test_png_dimension_bounds_pruning_and_header_wall_deadline(self) -> None:
        self.assertTrue(nfl_helper._is_valid_bounded_png(MINIMAL_PNG))
        bomb_png = (
            b"\x89PNG\r\n\x1a\n"
            b"\x00\x00\x00\rIHDR"
            + (10000).to_bytes(4, "big")
            + (10000).to_bytes(4, "big")
            + b"\x08\x06\x00\x00\x00\x00\x00\x00\x00"
            + b"\x00" * 120
        )
        self.assertFalse(nfl_helper._is_valid_bounded_png(bomb_png))
        self.assertFalse(nfl_helper._is_valid_bounded_png(b"\x89PNG\r\n\x1a\nshort"))

        ldir = nfl_helper._logos_dir()
        os.makedirs(ldir, mode=0o700, exist_ok=True)
        valid_path = os.path.join(ldir, "KC.png")
        bomb_path = os.path.join(ldir, "SF.png")
        huge_path = os.path.join(ldir, "BUF.png")
        sym_target = os.path.join(self._tmp.name, "outside.png")
        sym_path = os.path.join(ldir, "DET.png")

        with open(valid_path, "wb") as f:
            f.write(MINIMAL_PNG)
        with open(bomb_path, "wb") as f:
            f.write(bomb_png)
        with open(huge_path, "wb") as f:
            f.write(MINIMAL_PNG + b"\x00" * (nfl_helper.MAX_LOGO_BYTES + 16))
        with open(sym_target, "wb") as f:
            f.write(MINIMAL_PNG)
        os.symlink(sym_target, sym_path)

        self.assertTrue(nfl_helper._is_valid_cached_logo(valid_path))
        self.assertFalse(nfl_helper._is_valid_cached_logo(bomb_path))
        self.assertFalse(nfl_helper._is_valid_cached_logo(huge_path))
        self.assertFalse(nfl_helper._is_valid_cached_logo(sym_path))

        scan_dir, verified = nfl_helper._scan_cached_logos(prune_invalid=True)
        self.assertEqual(scan_dir, ldir)
        self.assertEqual(verified, ["KC"])
        self.assertTrue(os.path.isfile(valid_path))
        self.assertFalse(os.path.lexists(bomb_path))
        self.assertFalse(os.path.lexists(huge_path))
        self.assertFalse(os.path.lexists(sym_path))

        # Slow-drip response headers must be interrupted by wall_deadline
        cert, key = _make_self_signed_cert(self._tmp.name)
        stop_evt = threading.Event()

        class SlowHeaderHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                try:
                    self.wfile.write(b"HTTP/1.1 200 OK\r\n")
                    self.wfile.flush()
                    for i in range(40):
                        if stop_evt.wait(0.15):
                            return
                        self.wfile.write(f"X-Drip-{i}: slow\r\n".encode("ascii"))
                        self.wfile.flush()
                except OSError:
                    pass

            def log_message(self, fmt: str, *args) -> None:
                pass

        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cert, key)
        client_ctx = ssl.create_default_context(cafile=cert)

        httpd = socketserver.TCPServer(("127.0.0.1", 0), SlowHeaderHandler)
        httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        t0 = time.monotonic()
        try:
            with self.assertRaises(TimeoutError):
                nfl_helper._fetch_https_bytes(
                    f"https://127.0.0.1:{port}/slow",
                    "127.0.0.1",
                    ssl_ctx=client_ctx,
                    wall_deadline=t0 + 0.6,
                )
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 2.0)
        finally:
            stop_evt.set()
            httpd.shutdown()
            httpd.server_close()

    def test_pfr_csv_resolution_and_player_search(self) -> None:
        for bad in ("", "abc", "../etc/passwd", "1234567890123"):
            with self.assertRaises(ValueError):
                nfl_helper.fetch_player_stats(bad)

        csv_sample = "\n".join([
            "AlleJo00,Josh Allen,2014,0,,,,,2015",
            "AlleJo02,Josh Allen,2018-2026,1,,,,,2165",
            "MahoPa00,Patrick Mahomes,2017-2026,1,,,,,2173",
            "GibbJa01,Jahmyr Gibbs,2023-2026,1,,,,,2072",
            "SmitJa06,Jaxon Smith-Njigba,2023-2026,1,,,,,2061",
            "badid,Invalid Row,2025,1,,,,,1",
        ])
        pfr_idx = nfl_helper.parse_pfr_csv(csv_sample)
        self.assertEqual(
            nfl_helper.resolve_pfr_url("Josh Allen", pfr_idx),
            "https://www.pro-football-reference.com/players/A/AlleJo02.htm",
        )
        self.assertEqual(
            nfl_helper.resolve_pfr_url("Patrick Mahomes II", pfr_idx),
            "https://www.pro-football-reference.com/players/M/MahoPa00.htm",
        )
        self.assertEqual(
            nfl_helper.resolve_pfr_url("Jahmyr Gibbs", pfr_idx),
            "https://www.pro-football-reference.com/players/G/GibbJa01.htm",
        )
        self.assertTrue(
            nfl_helper.resolve_pfr_url("Unknown Rookie", pfr_idx).startswith(
                "https://www.pro-football-reference.com/search/search.fcgi?search="
            )
        )

        search_res = nfl_helper.parse_player_search({
            "items": [
                {
                    "id": "3139477",
                    "displayName": "Patrick Mahomes",
                    "jersey": "15",
                    "position": {"abbreviation": "QB"},
                    "teamRelationships": [{"core": {"abbreviation": "KC"}}],
                }
            ]
        }, pfr_idx)
        self.assertEqual(len(search_res), 1)
        self.assertEqual(search_res[0]["team"], "KC")
        self.assertEqual(search_res[0]["pfrUrl"], "https://www.pro-football-reference.com/players/M/MahoPa00.htm")

    def test_multi_position_player_stats_and_gamelog_duplicate_labels(self) -> None:
        # 1. RB (Jahmyr Gibbs) with duplicate YDS/AVG/TD/LNG labels in gamelog + merged receiving season stats
        rb_stats = {
            "categories": [
                {
                    "name": "rushing",
                    "labels": ["GP", "CAR", "YDS", "AVG", "TD", "LNG", "FD", "FUM", "LST"],
                    "statistics": [
                        {"season": {"year": 2025, "displayName": "2025"}, "teamSlug": "detroit-lions", "teamId": "8", "stats": ["17", "250", "1,412", "5.6", "16", "70", "71", "2", "1"]},
                        {"season": {"year": 2026, "displayName": "2026"}, "teamSlug": "detroit-lions", "teamId": "8", "stats": ["14", "311", "1,564", "5.0", "20", "78", "78", "3", "3"]},
                    ],
                    "totals": ["63", "986", "5,144", "5.2", "59", "78", "259", "6", "4"],
                },
                {
                    "name": "receiving",
                    "labels": ["GP", "REC", "TGTS", "YDS", "AVG", "TD", "LNG", "FD", "FUM", "LST"],
                    "statistics": [
                        {"season": {"year": 2025, "displayName": "2025"}, "teamSlug": "detroit-lions", "teamId": "8", "stats": ["17", "52", "63", "517", "9.9", "4", "54", "24", "0", "0"]},
                        {"season": {"year": 2026, "displayName": "2026"}, "teamSlug": "detroit-lions", "teamId": "8", "stats": ["14", "62", "74", "571", "9.2", "3", "42", "28", "0", "0"]},
                    ],
                    "totals": ["63", "243", "306", "2,020", "8.3", "13", "54", "97", "2", "2"],
                },
            ]
        }
        rb_gamelog = {
            "labels": ["CAR", "YDS", "AVG", "TD", "LNG", "REC", "TGTS", "YDS", "AVG", "TD", "LNG"],
            "names": [
                "rushingAttempts", "rushingYards", "yardsPerRushAttempt", "rushingTouchdowns", "longRushing",
                "receptions", "receivingTargets", "receivingYards", "yardsPerReception", "receivingTouchdowns", "longReception",
            ],
            "events": {
                "401873150": {
                    "gameDate": "2026-12-27T18:00:00.000+00:00",
                    "atVs": "@",
                    "opponent": {"abbreviation": "WAS"},
                    "gameResult": "W",
                    "score": "34-20",
                },
                "401870001": {
                    "gameDate": "2026-12-29T18:00:00.000+00:00",
                    "atVs": "vs",
                    "opponent": {"abbreviation": "GB"},
                    "gameResult": "W",
                    "score": "21-10",
                },
            },
            "seasonTypes": [
                {
                    "displayName": "2026 Regular Season",
                    "categories": [
                        {"displayName": "Regular Season Stats", "events": [{"eventId": "401873150", "stats": ["22", "145", "6.6", "2", "54", "5", "6", "48", "9.6", "1", "19"]}]},
                    ],
                },
                {
                    "displayName": "2026 Preseason",
                    "categories": [
                        {"displayName": "Preseason", "events": [{"eventId": "401870001", "stats": ["5", "20", "4.0", "0", "8", "1", "1", "5", "5.0", "0", "5"]}]},
                    ],
                },
            ],
        }
        rb_prof = nfl_helper.parse_player_profile(
            "4429795",
            {"athlete": {"displayName": "Jahmyr Gibbs", "position": {"abbreviation": "RB"}, "team": {"abbreviation": "DET", "shortDisplayName": "Lions"}}},
            rb_stats,
            None,
            gamelog_raw=rb_gamelog,
        )
        self.assertEqual(rb_prof["statCategory"], "rushing")
        self.assertEqual(rb_prof["season"]["yds"], "1,564")
        self.assertEqual(rb_prof["season"]["rec"], "62")
        self.assertEqual(rb_prof["season"]["recYds"], "571")
        self.assertEqual(rb_prof["lastSeason"]["yds"], "1,412")
        self.assertEqual(rb_prof["career"]["recYds"], "2,020")
        self.assertEqual(len(rb_prof["last10Games"]), 1)
        g0 = rb_prof["last10Games"][0]
        self.assertEqual(g0["opponent"], "WSH")
        self.assertEqual(g0["yds"], "145")
        self.assertEqual(g0["td"], "2")
        self.assertEqual(g0["recYds"], "48")
        self.assertEqual(g0["recTd"], "1")

        # 2. Kicker with tab-padded ESPN labels ('20-29\t', '40-49\t')
        k_stats = {
            "categories": [{
                "name": "kicking",
                "labels": ["GP", "FG", "FG%", "1-19\t", "20-29\t", "30-39", "40-49\t", "50+", "LNG", "XPM", "XPA", "PTS"],
                "statistics": [
                    {"season": {"year": 2026, "displayName": "2026"}, "teamSlug": "dallas-cowboys", "teamId": "6", "stats": ["15", "24-30", "80.0", "0-0", "7-7", "4-4", "6-7", "7-12", "60", "42", "45", "114"]},
                ],
                "totals": ["49", "100-113", "88.5", "0-0", "22-22", "25-25", "22-26", "31-40", "65", "121", "127", "421"],
            }]
        }
        k_prof = nfl_helper.parse_player_profile(
            "3953687",
            {"athlete": {"displayName": "Brandon Aubrey", "position": {"abbreviation": "PK"}, "team": {"abbreviation": "DAL", "shortDisplayName": "Cowboys"}}},
            k_stats,
        )
        self.assertEqual(k_prof["statCategory"], "kicking")
        self.assertEqual(k_prof["season"]["fg"], "24-30")
        self.assertEqual(k_prof["season"]["fg40"], "6-7")
        self.assertEqual(k_prof["season"]["fg50"], "7-12")
        self.assertEqual(k_prof["season"]["xp"], "42-45")

        # 3. End-to-end fetch_player_stats over TLS populates player cache + PFR URL
        cert, key = _make_self_signed_cert(self._tmp.name)
        bio_body = json.dumps({"athlete": {"displayName": "Jahmyr Gibbs", "position": {"abbreviation": "RB"}, "team": {"abbreviation": "DET", "shortDisplayName": "Lions"}}}).encode("utf-8")
        stats_body = json.dumps(rb_stats).encode("utf-8")
        gl_body = json.dumps(rb_gamelog).encode("utf-8")
        pfr_body = b"GibbJa01,Jahmyr Gibbs,2023-2026,1,,,,,2072\n"

        class PlayerHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path.endswith("/athletes/4429795"):
                    body, ct = bio_body, "application/json"
                elif self.path.endswith("/athletes/4429795/stats"):
                    body, ct = stats_body, "application/json"
                elif self.path.endswith("/athletes/4429795/gamelog"):
                    body, ct = gl_body, "application/json"
                elif self.path.endswith("/pfr.csv"):
                    body, ct = pfr_body, "text/csv"
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", ct)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt: str, *args) -> None:
                pass

        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cert, key)
        client_ctx = ssl.create_default_context(cafile=cert)
        httpd = socketserver.TCPServer(("127.0.0.1", 0), PlayerHandler)
        httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            fetched = nfl_helper.fetch_player_stats(
                "4429795",
                force=True,
                athlete_base=f"https://127.0.0.1:{port}/athletes",
                pfr_url=f"https://127.0.0.1:{port}/pfr.csv",
                allow_test_host="127.0.0.1",
                ssl_ctx=client_ctx,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()

        self.assertTrue(fetched["ok"])
        self.assertEqual(fetched["statCategory"], "rushing")
        self.assertEqual(fetched["pfrUrl"], "https://www.pro-football-reference.com/players/G/GibbJa01.htm")
        self.assertTrue(os.path.isfile(os.path.join(nfl_helper._cache_dir(), "player_4429795_v1.json")))

    def test_yahoo_fantasy_nfl_top_players_offseason_and_espn_fallback(self) -> None:
        yahoo_payload = {
            "fantasy_content": {
                "game": [
                    {"game_key": "470", "season": "2026"},
                    {
                        "players": {
                            "0": {
                                "player": [
                                    [
                                        {"name": {"full": "Jahmyr Gibbs"}},
                                        {"editorial_team_abbr": "Det"},
                                        {"uniform_number": "0"},
                                        {"display_position": "RB"},
                                    ],
                                    {
                                        "player_stats": {
                                            "stats": [
                                                {"stat": {"stat_id": "0", "value": "14"}},
                                                {"stat": {"stat_id": "4", "value": "0"}},
                                                {"stat": {"stat_id": "5", "value": "0"}},
                                                {"stat": {"stat_id": "9", "value": "1564"}},
                                                {"stat": {"stat_id": "10", "value": "20"}},
                                                {"stat": {"stat_id": "11", "value": "62"}},
                                                {"stat": {"stat_id": "12", "value": "571"}},
                                                {"stat": {"stat_id": "13", "value": "3"}},
                                            ]
                                        }
                                    },
                                ]
                            },
                            "1": {
                                "player": [
                                    [
                                        {"name": {"full": "Josh Allen"}},
                                        {"editorial_team_abbr": "Buf"},
                                        {"uniform_number": "17"},
                                        {"display_position": "QB"},
                                    ],
                                    {
                                        "player_stats": {
                                            "stats": [
                                                {"stat": {"stat_id": "0", "value": "15"}},
                                                {"stat": {"stat_id": "4", "value": "3668"}},
                                                {"stat": {"stat_id": "5", "value": "27"}},
                                                {"stat": {"stat_id": "9", "value": "524"}},
                                                {"stat": {"stat_id": "10", "value": "12"}},
                                                {"stat": {"stat_id": "11", "value": "0"}},
                                                {"stat": {"stat_id": "12", "value": "0"}},
                                                {"stat": {"stat_id": "13", "value": "0"}},
                                            ]
                                        }
                                    },
                                ]
                            },
                            "count": 2,
                        }
                    },
                ]
            }
        }
        yahoo_offseason_empty = {
            "fantasy_content": {
                "game": [
                    {"game_key": "470", "season": "2027"},
                    {
                        "players": {
                            "0": {
                                "player": [
                                    [{"name": {"full": "Jahmyr Gibbs"}}, {"editorial_team_abbr": "Det"}, {"display_position": "RB"}],
                                    {"player_stats": {"stats": [{"stat": {"stat_id": "0", "value": "-"}}]}},
                                ]
                            },
                            "count": 1,
                        }
                    },
                ]
            }
        }
        parsed = nfl_helper.parse_yahoo_top_players(yahoo_payload, limit=20)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["name"], "Jahmyr Gibbs")
        self.assertEqual(parsed[0]["team"], "DET")
        self.assertEqual(parsed[0]["passYds"], "-")
        self.assertEqual(parsed[0]["rushYds"], "1,564")
        self.assertEqual(parsed[0]["rushTd"], "20")
        self.assertEqual(parsed[0]["rec"], "62")
        self.assertEqual(parsed[0]["recYds"], "571")
        self.assertEqual(parsed[0]["td"], "23")
        self.assertEqual(parsed[1]["passYds"], "3,668")
        self.assertEqual(parsed[1]["passTd"], "27")
        self.assertEqual(parsed[1]["td"], "39")

        espn_fallback_payload = {
            "categories": [
                {"name": "general", "names": ["gamesPlayed"]},
                {"name": "passing", "names": ["passingYards", "passingTouchdowns"]},
                {"name": "rushing", "names": ["rushingYards", "rushingTouchdowns"]},
                {"name": "receiving", "names": ["receptions", "receivingYards", "receivingTouchdowns"]},
            ],
            "athletes": [
                {
                    "athlete": {"id": "4036378", "displayName": "Jordan Love", "teamShortName": "GB", "position": {"abbreviation": "QB"}},
                    "categories": [
                        {"name": "general", "totals": ["15"]},
                        {"name": "passing", "totals": ["4,147", "31"]},
                        {"name": "rushing", "totals": ["81", "4"]},
                        {"name": "receiving", "totals": ["0", "0", "0"]},
                    ],
                }
            ],
        }

        cert, key = _make_self_signed_cert(self._tmp.name)
        y_season_body = json.dumps(yahoo_offseason_empty).encode("utf-8")
        y_last_body = json.dumps(yahoo_payload).encode("utf-8")
        e_body = json.dumps(espn_fallback_payload).encode("utf-8")
        mode = {"fail_yahoo": False}

        class TopHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path.startswith("/yahoo-season"):
                    if mode["fail_yahoo"]:
                        self.send_response(503)
                        self.end_headers()
                        return
                    body = y_season_body
                elif self.path.startswith("/yahoo-last"):
                    body = y_last_body
                elif self.path.startswith("/espn-top"):
                    body = e_body
                elif self.path.startswith("/search"):
                    if "Gibbs" in self.path:
                        res = {"items": [{"id": "4429795", "displayName": "Jahmyr Gibbs", "teamRelationships": [{"core": {"abbreviation": "DET"}}]}]}
                    else:
                        res = {"items": [{"id": "3918298", "displayName": "Josh Allen", "teamRelationships": [{"core": {"abbreviation": "BUF"}}]}]}
                    body = json.dumps(res).encode("utf-8")
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt: str, *args) -> None:
                pass

        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cert, key)
        client_ctx = ssl.create_default_context(cafile=cert)
        httpd = socketserver.TCPServer(("127.0.0.1", 0), TopHandler)
        httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            # Offseason empty season falls back to Yahoo lastseason + resolves ESPN IDs
            res = nfl_helper.fetch_top_players(
                force=True,
                yahoo_url=f"https://127.0.0.1:{port}/yahoo-season",
                yahoo_lastseason_url=f"https://127.0.0.1:{port}/yahoo-last",
                espn_fallback_url=f"https://127.0.0.1:{port}/espn-top",
                search_url=f"https://127.0.0.1:{port}/search",
                allow_test_host="127.0.0.1",
                ssl_ctx=client_ctx,
            )
            self.assertTrue(res["ok"])
            self.assertEqual(res["source"], "yahoo_fantasy")
            self.assertEqual(res["players"][0]["id"], "4429795")
            self.assertEqual(res["players"][1]["id"], "3918298")

            # Yahoo 503 with cleared cache falls back to ESPN passing yards leaders
            os.unlink(nfl_helper._top_players_cache_path())
            mode["fail_yahoo"] = True
            fb = nfl_helper.fetch_top_players(
                force=True,
                yahoo_url=f"https://127.0.0.1:{port}/yahoo-season",
                yahoo_lastseason_url=f"https://127.0.0.1:{port}/yahoo-last",
                espn_fallback_url=f"https://127.0.0.1:{port}/espn-top",
                search_url=f"https://127.0.0.1:{port}/search",
                allow_test_host="127.0.0.1",
                ssl_ctx=client_ctx,
            )
            self.assertTrue(fb["ok"])
            self.assertEqual(fb["source"], "espn_passing")
            self.assertEqual(fb["players"][0]["id"], "4036378")
            self.assertEqual(fb["players"][0]["passYds"], "4,147")
            self.assertEqual(fb["players"][0]["td"], "35")
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_snapshot_standings_backfill_with_ties(self) -> None:
        cert, key = _make_self_signed_cert(self._tmp.name)
        now = int(time.time())
        future_iso = datetime.datetime.fromtimestamp(now + 86400, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        past_iso = datetime.datetime.fromtimestamp(now - 86400 * 7, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

        sb_payload = {"events": []}
        sched_payload = {
            "events": [
                {
                    "id": "401873200",
                    "date": future_iso,
                    "competitions": [{
                        "id": "401873200",
                        "date": future_iso,
                        "status": {"type": {"state": "pre", "shortDetail": "1:00 PM"}},
                        "competitors": [
                            {"homeAway": "home", "score": {"value": 0}, "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                            {"homeAway": "away", "score": {"value": 0}, "team": {"abbreviation": "WAS", "shortDisplayName": "Commanders"}},
                        ],
                    }],
                },
                {
                    "id": "401873100",
                    "date": past_iso,
                    "competitions": [{
                        "id": "401873100",
                        "date": past_iso,
                        "status": {"type": {"state": "post", "shortDetail": "Final"}},
                        "competitors": [
                            {"homeAway": "home", "winner": True, "score": {"value": 24}, "team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}},
                            {"homeAway": "away", "winner": False, "score": {"value": 17}, "team": {"abbreviation": "DEN", "shortDisplayName": "Broncos"}},
                        ],
                    }],
                },
            ]
        }
        standings_payload = {
            "season": {"displayName": "2026"},
            "children": [
                {
                    "name": "American Football Conference",
                    "standings": {"entries": [{"team": {"abbreviation": "KC", "shortDisplayName": "Chiefs"}, "stats": [{"name": "wins", "value": 10}, {"name": "losses", "value": 5}, {"name": "ties", "value": 0}]}]},
                },
                {
                    "name": "National Football Conference",
                    "standings": {"entries": [{"team": {"abbreviation": "WSH", "shortDisplayName": "Commanders"}, "stats": [{"name": "wins", "value": 8}, {"name": "losses", "value": 6}, {"name": "ties", "value": 1}]}]},
                },
            ],
        }

        class RecHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path.endswith("/scoreboard"):
                    body = json.dumps(sb_payload).encode("utf-8")
                elif self.path.endswith("/teams/12/schedule"):
                    body = json.dumps(sched_payload).encode("utf-8")
                elif self.path.endswith("/standings"):
                    body = json.dumps(standings_payload).encode("utf-8")
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, fmt: str, *args) -> None:
                pass

        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cert, key)
        client_ctx = ssl.create_default_context(cafile=cert)
        httpd = socketserver.TCPServer(("127.0.0.1", 0), RecHandler)
        httpd.socket = server_ctx.wrap_socket(httpd.socket, server_side=True)
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            snap = nfl_helper.build_snapshot(
                {"teams": ["KC"], "myServices": ["nfl_plus"]},
                force=True,
                base_url=f"https://127.0.0.1:{port}",
                standings_url=f"https://127.0.0.1:{port}/standings",
                allow_test_host="127.0.0.1",
                ssl_ctx=client_ctx,
                fetch_logos=False,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()

        self.assertEqual(snap["upcomingGames"][0]["home"]["record"], "10-5")
        self.assertEqual(snap["upcomingGames"][0]["away"]["record"], "8-6-1")
        # Post-game missing records are never overwritten with today's standings
        self.assertEqual(snap["recentGames"][0]["home"]["record"], "")


if __name__ == "__main__":
    unittest.main()
