import assert from "node:assert/strict"
import fs from "node:fs"
import path from "node:path"
import vm from "node:vm"
import { fileURLToPath } from "node:url"

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const src = fs.readFileSync(path.join(__dirname, "..", "NflModel.js"), "utf8")
  .replace(/^\.pragma library\s*/m, "")

const ctx = { Date, Math, Number, String, Boolean, Array, Object, RegExp, encodeURIComponent }
vm.createContext(ctx)
vm.runInContext(src, ctx)

// 1. All 32 NFL teams present (16 AFC, 16 NFC) and alias/ID normalization works.
assert.equal(ctx.TEAMS.length, 32)
assert.equal(ctx.getTeamsByConference("AFC").length, 16)
assert.equal(ctx.getTeamsByConference("NFC").length, 16)
assert.equal(ctx.normalizeTeamCode("WAS"), "WSH")
assert.equal(ctx.normalizeTeamCode("jac"), "JAX")
assert.equal(ctx.normalizeTeamCode("LA"), "LAR")
assert.equal(ctx.normalizeTeamCode("OAK"), "LV")
assert.equal(ctx.normalizeTeamCode("SD"), "LAC")
assert.equal(ctx.normalizeTeamCode("STL"), "LAR")
assert.equal(ctx.normalizeTeamCode("12"), "KC")
assert.equal(ctx.normalizeTeamCode("25"), "SF")
assert.equal(ctx.normalizeTeamCode("INVALID"), "")

// 2. CBS maps to Paramount+ + CBS + YouTube TV + NFL Sunday Ticket, sorting owned first.
const cbsOpts = ctx.resolveWatchOptions(
  [{ name: "CBS", market: "National", type: "TV" }],
  ["youtube_tv", "paramount"],
  { espnId: "401873158" }
)
const cbsIds = cbsOpts.map(o => o.id)
assert.ok(cbsIds.includes("paramount"))
assert.ok(cbsIds.includes("cbs"))
assert.ok(cbsIds.includes("youtube_tv"))
assert.ok(cbsIds.includes("sunday_ticket"))
assert.equal(cbsOpts[0].owned, true)
assert.equal(cbsOpts[1].owned, true)

// 3. Prime Video & Netflix exclusive streaming broadcasts.
const primeOpts = ctx.resolveWatchOptions(
  [{ name: "Prime Video", market: "National", type: "Streaming" }],
  ["prime"],
  { espnId: "401873156" }
)
assert.equal(primeOpts[0].id, "prime")
assert.equal(primeOpts[0].owned, true)

const nfOpts = ctx.resolveWatchOptions(
  [{ name: "Netflix", market: "National", type: "Streaming" }],
  ["netflix"],
  { espnId: "401873157" }
)
assert.equal(nfOpts[0].id, "netflix")

// 4. NBC maps to Peacock + NBC + YouTube TV; FOX maps to FOX + Sunday Ticket + YouTube TV.
const nbcOpts = ctx.resolveWatchOptions([{ name: "NBC", market: "National", type: "TV" }], ["peacock"])
assert.equal(nbcOpts[0].id, "peacock")
assert.ok(nbcOpts.some(o => o.id === "nbc"))

const foxOpts = ctx.resolveWatchOptions([{ name: "FOX", market: "National", type: "TV" }], ["sunday_ticket"])
assert.equal(foxOpts[0].id, "sunday_ticket")
assert.ok(foxOpts.some(o => o.id === "fox"))

// 5. Radio is filtered out, ESPN gets direct game URL from espnId.
const espnOpts = ctx.resolveWatchOptions([
  { name: "Westwood One", market: "National", type: "Radio" },
  { name: "ESPN", market: "National", type: "TV" }
], ["youtube_tv"], { espnId: "401873178" })
assert.equal(espnOpts[0].id, "youtube_tv")
const espnEntry = espnOpts.find(o => o.id === "espn")
assert.ok(espnEntry)
assert.equal(espnEntry.url, "https://www.espn.com/nfl/game/_/gameId/401873178")
assert.ok(!espnOpts.some(o => o.name.includes("Westwood")))

// 6. YouTube Highlights URL & Past game replay/box-score options.
const pastGame = {
  id: "401873153",
  espnId: "401873153",
  state: "post",
  epochSec: 1798406700,
  away: { abbr: "SF", name: "49ers", score: 9 },
  home: { abbr: "KC", name: "Chiefs", score: 20 }
}
const ytUrl = ctx.buildYoutubeHighlightsUrl(pastGame)
assert.ok(ytUrl.startsWith("https://www.youtube.com/results?search_query=NFL+Full+Game+Highlights+49ers+vs+Chiefs+"))
const pastOpts = ctx.buildPastWatchOptions(pastGame, ["nfl_plus"])
assert.equal(pastOpts[0].id, "youtube")
assert.equal(pastOpts[0].url, ytUrl)
assert.equal(pastOpts[1].id, "nfl_plus")
assert.equal(pastOpts[1].url, "https://www.nfl.com/plus/games")
assert.equal(pastOpts[2].id, "espn")
assert.equal(pastOpts[2].url, "https://www.espn.com/nfl/boxscore/_/gameId/401873153")

// 7. Strict HTTPS watch URL allowlist rejects unsafe schemes, shell chars, and unknown domains.
assert.equal(ctx.sanitizeWatchUrl("https://tv.youtube.com/"), "https://tv.youtube.com/")
assert.equal(ctx.sanitizeWatchUrl("https://www.nfl.com/plus/"), "https://www.nfl.com/plus/")
assert.equal(ctx.sanitizeWatchUrl("https://www.paramountplus.com/shows/nfl-on-cbs/"), "https://www.paramountplus.com/shows/nfl-on-cbs/")
assert.equal(ctx.sanitizeWatchUrl("https://www.foxsports.com/live"), "https://www.foxsports.com/live")
assert.equal(ctx.sanitizeWatchUrl("https://www.pro-football-reference.com/players/M/MahoPa00.htm"), "https://www.pro-football-reference.com/players/M/MahoPa00.htm")
assert.equal(ctx.sanitizeWatchUrl("http://www.nfl.com/plus/"), "")
assert.equal(ctx.sanitizeWatchUrl("javascript:alert(1)"), "")
assert.equal(ctx.sanitizeWatchUrl("file:///etc/passwd"), "")
assert.equal(ctx.sanitizeWatchUrl("https://evil.example.com/watch"), "")
assert.equal(ctx.sanitizeWatchUrl("https://www.nfl.com/plus/;rm -rf /"), "")

// 8. Markup neutralization for untrusted tooltip sinks.
assert.equal(
  ctx.neutralizeMarkup('<img src="https://x.invalid/a"> & <b>Hi</b>'),
  '&lt;img src="https://x.invalid/a"&gt; &amp; &lt;b&gt;Hi&lt;/b&gt;'
)

// 9. Bar state and spoiler-free formatting.
const demo = ctx.buildDemoState()
assert.equal(ctx.computeBarState(true, demo.liveGames, demo.upcomingGames), "live")
assert.equal(ctx.computeBarState(true, [], demo.upcomingGames), "upcoming")
assert.equal(ctx.computeBarState(false, [], []), "unconfigured")
assert.equal(ctx.formatGameShort(demo.liveGames[0], false), "BUF 17-21 KC")
assert.equal(ctx.formatGameShort(demo.liveGames[0], true), "BUF @ KC LIVE")

// 10. Game stats helpers (quarter labels, winner highlighting including lowerBetter, shares, demo stats).
assert.equal(ctx.quarterLabel(0), "Q1")
assert.equal(ctx.quarterLabel(3), "Q4")
assert.equal(ctx.quarterLabel(4), "OT")
assert.equal(ctx.quarterLabel(5), "2OT")
assert.equal(ctx.teamStatWinner(221, 289, false), "home")
assert.equal(ctx.teamStatWinner(3, 1, true), "home")
assert.equal(ctx.teamStatWinner(10, 10, false), "tie")
const share = ctx.teamStatShare(30, 70)
assert.ok(Math.abs(share.awayPct - 0.3) < 0.001 && Math.abs(share.homePct - 0.7) < 0.001)
const demoStats = ctx.buildDemoGameStats("401873153")
assert.equal(demoStats.hasBoxscore, true)
assert.ok(demoStats.home.boxscore.passing.length >= 1)
assert.ok(demoStats.home.boxscore.rushing.length >= 1)
assert.ok(demoStats.home.boxscore.receiving.length >= 1)
assert.ok(demoStats.home.boxscore.defensive.length >= 1)
assert.ok(demoStats.teamStats.length >= 9)
const demoPreStats = ctx.buildDemoGameStats("401873161")
assert.equal(demoPreStats.hasBoxscore, false)
assert.equal(demoPreStats.home.leaders.length, 4)

// 11. Standings defaults & demo standings (16 AFC, 16 NFC) + tie-aware record resolution.
assert.equal(ctx.defaultStandingsConf(["KC"]), "AFC")
assert.equal(ctx.defaultStandingsConf(["SF", "KC"]), "NFC")
assert.equal(ctx.defaultStandingsConf([]), "AFC")
const demoSt = ctx.buildDemoStandings()
assert.equal(demoSt.afc.length, 16)
assert.equal(demoSt.nfc.length, 16)
assert.equal(demoSt.afc[0].seed, 1)

assert.equal(ctx.findStandingsRecord(demoSt, "KC"), "10-5")
assert.equal(ctx.findStandingsRecord(demoSt, "WAS"), "8-7")
assert.equal(ctx.findStandingsRecord({ afc: [{ abbr: "PIT", w: 9, l: 5, t: 1 }], nfc: [] }, "PIT"), "9-5-1")
assert.equal(ctx.findStandingsRecord(demoSt, "INVALID"), "")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "11-5" }, { record: "10-5" }, demoSt, "pre"), "11-5")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "" }, { record: "10-5" }, demoSt, "pre"), "10-5")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "" }, null, demoSt, "pre"), "10-5")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "" }, null, demoSt, "in"), "10-5")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "" }, null, demoSt, "post"), "")
assert.equal(ctx.resolveTeamRecord({ abbr: "KC", record: "9-5" }, null, demoSt, "post"), "9-5")

// 12. Player schemas, shortSeasonTag, Last 10 averages across NFL categories, and demo player state.
assert.equal(ctx.shortSeasonTag("2026"), "2026")
assert.equal(ctx.shortSeasonTag("2025"), "2025")
assert.equal(ctx.shortSeasonTag("Career"), "")
for (const cat of ["passing", "rushing", "receiving", "defensive", "kicking", "punting"]) {
  const schema = ctx.getPlayerStatSchema(cat)
  assert.equal(schema.category, cat)
  assert.equal(schema.tiles.length, 6)
  assert.ok(schema.splitCols.length >= 8)
  assert.ok(schema.gameCols.length >= 7)
}

assert.equal(ctx.computeLast10Averages([], "passing"), null)
const demoPlayer = ctx.buildDemoPlayerState()
assert.equal(demoPlayer.selected.season.season, "2026")
assert.equal(demoPlayer.selected.lastSeason.season, "2025")
assert.equal(demoPlayer.selected.last10Games.length, 10)
assert.equal(demoPlayer.topPlayersSource, "yahoo_fantasy")
assert.equal(demoPlayer.topPlayers.length, 20)
assert.equal(demoPlayer.topPlayers[0].rank, 1)
assert.equal(demoPlayer.topPlayers[19].rank, 20)
const l10Pass = ctx.computeLast10Averages(demoPlayer.selected.last10Games, "passing")
assert.equal(l10Pass.count, 10)
assert.equal(l10Pass.wins, 7)
assert.equal(l10Pass.losses, 3)
assert.equal(l10Pass.ties, 0)
assert.equal(l10Pass.cols.td, "21")
assert.equal(l10Pass.cols.ints, "7")
assert.ok(l10Pass.cols.cmpPct.endsWith("%"))

const l10Rush = ctx.computeLast10Averages([
  { result: "W", car: "20", yds: "120", td: "2", lng: "45", rec: "4", tgts: "5", recYds: "38", recTd: "1" },
  { result: "T", car: "18", yds: "80",  td: "1", lng: "22", rec: "2", tgts: "3", recYds: "12", recTd: "0" }
], "rushing")
assert.equal(l10Rush.wins, 1)
assert.equal(l10Rush.ties, 1)
assert.equal(l10Rush.cols.yds, "100.0")
assert.equal(l10Rush.cols.td, "3")
assert.equal(l10Rush.cols.lng, "45")

const l10Kick = ctx.computeLast10Averages([
  { result: "W", fg: "3-3", fg40: "1-1", fg50: "1-1", lng: "58", xp: "2-2", pts: "11" },
  { result: "L", fg: "1-2", fg40: "0-1", fg50: "0-0", lng: "35", xp: "3-3", pts: "6" }
], "kicking")
assert.equal(l10Kick.cols.fg, "4-5")
assert.equal(l10Kick.cols.fgPct, "80.0%")
assert.equal(l10Kick.cols.lng, "58")

console.log("nfl_model_test.mjs: ALL TESTS PASSED")
