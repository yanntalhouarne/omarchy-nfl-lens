.pragma library

// Pure model, 32-team NFL catalog, broadcast resolver, YouTube highlights builder,
// multi-position NFL player stat schemas, and URL safety for NFLLens.

var MAX_FOLLOWED_TEAMS = 8

var TEAMS = [
  // AFC (16 teams)
  { code: "BAL", espnId: 33, espnAbbr: "BAL", city: "Baltimore",     name: "Ravens",      conf: "AFC", color: "#29126f", alt: "#d4af37" },
  { code: "BUF", espnId: 2,  espnAbbr: "BUF", city: "Buffalo",       name: "Bills",       conf: "AFC", color: "#00338d", alt: "#d50a0a" },
  { code: "CIN", espnId: 4,  espnAbbr: "CIN", city: "Cincinnati",    name: "Bengals",     conf: "AFC", color: "#fb4f14", alt: "#000000" },
  { code: "CLE", espnId: 5,  espnAbbr: "CLE", city: "Cleveland",     name: "Browns",      conf: "AFC", color: "#472a08", alt: "#ff3c00" },
  { code: "DEN", espnId: 7,  espnAbbr: "DEN", city: "Denver",        name: "Broncos",     conf: "AFC", color: "#0a2343", alt: "#fc4c02" },
  { code: "HOU", espnId: 34, espnAbbr: "HOU", city: "Houston",       name: "Texans",      conf: "AFC", color: "#021018", alt: "#eb0028" },
  { code: "IND", espnId: 11, espnAbbr: "IND", city: "Indianapolis",  name: "Colts",       conf: "AFC", color: "#003b75", alt: "#ffffff" },
  { code: "JAX", espnId: 30, espnAbbr: "JAX", city: "Jacksonville",  name: "Jaguars",     conf: "AFC", color: "#007487", alt: "#d7a22a" },
  { code: "KC",  espnId: 12, espnAbbr: "KC",  city: "Kansas City",   name: "Chiefs",      conf: "AFC", color: "#e31837", alt: "#ffb612" },
  { code: "LAC", espnId: 24, espnAbbr: "LAC", city: "Los Angeles",   name: "Chargers",    conf: "AFC", color: "#0080c6", alt: "#ffc20e" },
  { code: "LV",  espnId: 13, espnAbbr: "LV",  city: "Las Vegas",     name: "Raiders",     conf: "AFC", color: "#1c1f24", alt: "#a5acaf" },
  { code: "MIA", espnId: 15, espnAbbr: "MIA", city: "Miami",         name: "Dolphins",    conf: "AFC", color: "#008e97", alt: "#fc4c02" },
  { code: "NE",  espnId: 17, espnAbbr: "NE",  city: "New England",   name: "Patriots",    conf: "AFC", color: "#002a5c", alt: "#c60c30" },
  { code: "NYJ", espnId: 20, espnAbbr: "NYJ", city: "New York",      name: "Jets",        conf: "AFC", color: "#115740", alt: "#ffffff" },
  { code: "PIT", espnId: 23, espnAbbr: "PIT", city: "Pittsburgh",    name: "Steelers",    conf: "AFC", color: "#18181b", alt: "#ffb612" },
  { code: "TEN", espnId: 10, espnAbbr: "TEN", city: "Tennessee",     name: "Titans",      conf: "AFC", color: "#4495d2", alt: "#001532" },

  // NFC (16 teams)
  { code: "ARI", espnId: 22, espnAbbr: "ARI", city: "Arizona",       name: "Cardinals",   conf: "NFC", color: "#a40227", alt: "#ffffff" },
  { code: "ATL", espnId: 1,  espnAbbr: "ATL", city: "Atlanta",       name: "Falcons",     conf: "NFC", color: "#a71930", alt: "#000000" },
  { code: "CAR", espnId: 29, espnAbbr: "CAR", city: "Carolina",      name: "Panthers",    conf: "NFC", color: "#0085ca", alt: "#000000" },
  { code: "CHI", espnId: 3,  espnAbbr: "CHI", city: "Chicago",       name: "Bears",       conf: "NFC", color: "#0b1c3a", alt: "#e64100" },
  { code: "DAL", espnId: 6,  espnAbbr: "DAL", city: "Dallas",        name: "Cowboys",     conf: "NFC", color: "#002a5c", alt: "#b0b7bc" },
  { code: "DET", espnId: 8,  espnAbbr: "DET", city: "Detroit",       name: "Lions",       conf: "NFC", color: "#0076b6", alt: "#bbbbbb" },
  { code: "GB",  espnId: 9,  espnAbbr: "GB",  city: "Green Bay",     name: "Packers",     conf: "NFC", color: "#204e32", alt: "#ffb612" },
  { code: "LAR", espnId: 14, espnAbbr: "LAR", city: "Los Angeles",   name: "Rams",        conf: "NFC", color: "#003594", alt: "#ffd100" },
  { code: "MIN", espnId: 16, espnAbbr: "MIN", city: "Minnesota",     name: "Vikings",     conf: "NFC", color: "#4f2683", alt: "#ffc62f" },
  { code: "NO",  espnId: 18, espnAbbr: "NO",  city: "New Orleans",   name: "Saints",      conf: "NFC", color: "#8c7444", alt: "#000000" },
  { code: "NYG", espnId: 19, espnAbbr: "NYG", city: "New York",      name: "Giants",      conf: "NFC", color: "#003c7f", alt: "#c9243f" },
  { code: "PHI", espnId: 21, espnAbbr: "PHI", city: "Philadelphia",  name: "Eagles",      conf: "NFC", color: "#06424d", alt: "#a5acaf" },
  { code: "SEA", espnId: 26, espnAbbr: "SEA", city: "Seattle",       name: "Seahawks",    conf: "NFC", color: "#002a5c", alt: "#69be28" },
  { code: "SF",  espnId: 25, espnAbbr: "SF",  city: "San Francisco", name: "49ers",       conf: "NFC", color: "#aa0000", alt: "#b3995d" },
  { code: "TB",  espnId: 27, espnAbbr: "TB",  city: "Tampa Bay",     name: "Buccaneers",  conf: "NFC", color: "#bd1c36", alt: "#3e3a35" },
  { code: "WSH", espnId: 28, espnAbbr: "WSH", city: "Washington",    name: "Commanders",  conf: "NFC", color: "#5a1414", alt: "#ffb612" }
]

var TEAM_ALIASES = {
  WAS: "WSH",
  JAC: "JAX",
  LA: "LAR",
  OAK: "LV",
  SD: "LAC",
  STL: "LAR"
}

var USER_SERVICES = [
  { id: "nfl_plus",      name: "NFL+",               shortName: "NFL+",    url: "https://www.nfl.com/plus/",                         bg: "#013369", fg: "#ffffff", accent: "#d50a0a" },
  { id: "sunday_ticket", name: "NFL Sunday Ticket",  shortName: "ST",      url: "https://tv.youtube.com/learn/nflsundayticket/",     bg: "#991b1b", fg: "#ffffff", accent: "#facc15" },
  { id: "youtube_tv",    name: "YouTube TV",         shortName: "YTTV",    url: "https://tv.youtube.com/",                           bg: "#cc0000", fg: "#ffffff", accent: "#ffffff" },
  { id: "prime",         name: "Prime Video",        shortName: "Prime",   url: "https://www.amazon.com/gp/video/sports",            bg: "#0073b1", fg: "#ffffff", accent: "#38bdf8" },
  { id: "peacock",       name: "Peacock",            shortName: "Peacock", url: "https://www.peacocktv.com/sports/nfl",              bg: "#111827", fg: "#ffffff", accent: "#facc15" },
  { id: "paramount",     name: "Paramount+",         shortName: "P+",      url: "https://www.paramountplus.com/shows/nfl-on-cbs/",   bg: "#0064ff", fg: "#ffffff", accent: "#93c5fd" },
  { id: "espn",          name: "ESPN",               shortName: "ESPN",    url: "https://www.espn.com/watch/",                       bg: "#c8102e", fg: "#ffffff", accent: "#ffffff" },
  { id: "netflix",       name: "Netflix",            shortName: "Netflix", url: "https://www.netflix.com/",                          bg: "#141414", fg: "#ffffff", accent: "#e50914" },
  { id: "hulu",          name: "Hulu + Live TV",     shortName: "Hulu",    url: "https://www.hulu.com/live-tv",                      bg: "#15803d", fg: "#ffffff", accent: "#4ade80" },
  { id: "fubo",          name: "Fubo",               shortName: "Fubo",    url: "https://www.fubo.tv/welcome/leagues/nfl",           bg: "#ea580c", fg: "#ffffff", accent: "#ffffff" },
  { id: "sling",         name: "Sling TV",           shortName: "Sling",   url: "https://watch.sling.com/",                          bg: "#0369a1", fg: "#ffffff", accent: "#38bdf8" },
  { id: "dazn",          name: "DAZN",               shortName: "DAZN",    url: "https://www.dazn.com/",                             bg: "#18181b", fg: "#f8fafc", accent: "#facc15" }
]

var EXTRA_SERVICES = {
  youtube:  { id: "youtube",  name: "YouTube Highlights", shortName: "Highlights", url: "https://www.youtube.com/@NFL",                            bg: "#cc0000", fg: "#ffffff", accent: "#ffffff" },
  fox:      { id: "fox",      name: "FOX Sports",         shortName: "FOX",        url: "https://www.foxsports.com/live",                         bg: "#002244", fg: "#ffffff", accent: "#f59e0b" },
  cbs:      { id: "cbs",      name: "CBS Sports",         shortName: "CBS",        url: "https://www.cbssports.com/nfl/",                         bg: "#0055a4", fg: "#ffffff", accent: "#93c5fd" },
  nbc:      { id: "nbc",      name: "NBC Sports",         shortName: "NBC",        url: "https://www.nbcsports.com/watch",                        bg: "#1e3a8a", fg: "#ffffff", accent: "#facc15" },
  abc:      { id: "abc",      name: "ABC",                shortName: "ABC",        url: "https://abc.com/watch-live",                             bg: "#1f2937", fg: "#ffffff", accent: "#e5e7eb" },
  nfln:     { id: "nfln",     name: "NFL Network",        shortName: "NFLN",       url: "https://www.nfl.com/network/watch/nfl-network-live",     bg: "#0f172a", fg: "#ffffff", accent: "#ef4444" },
  regional: { id: "regional", name: "Local Broadcast",    shortName: "Local",      url: "https://www.nfl.com/plus/",                              bg: "#334155", fg: "#f8fafc", accent: "#94a3b8" }
}

var ALLOWED_WATCH_HOSTS = {
  "www.nfl.com": true,
  "nfl.com": true,
  "www.pro-football-reference.com": true,
  "pro-football-reference.com": true,
  "tv.youtube.com": true,
  "www.youtube.com": true,
  "www.peacocktv.com": true,
  "peacocktv.com": true,
  "peacocktv.app.link": true,
  "www.paramountplus.com": true,
  "paramountplus.com": true,
  "www.amazon.com": true,
  "amazon.com": true,
  "www.primevideo.com": true,
  "primevideo.com": true,
  "www.espn.com": true,
  "espn.com": true,
  "espn.smart.link": true,
  "www.foxsports.com": true,
  "foxsports.com": true,
  "www.cbssports.com": true,
  "cbssports.com": true,
  "abc.com": true,
  "www.abc.com": true,
  "www.nbc.com": true,
  "www.nbcsports.com": true,
  "nbcsports.com": true,
  "www.netflix.com": true,
  "netflix.com": true,
  "www.hulu.com": true,
  "hulu.com": true,
  "www.fubo.tv": true,
  "fubo.tv": true,
  "watch.sling.com": true,
  "www.dazn.com": true,
  "dazn.com": true
}

function toArray(val) {
  if (!val) return []
  if (Array.isArray(val)) return val
  if (typeof val.length === "number") {
    var out = []
    for (var i = 0; i < val.length; i++) out.push(val[i])
    return out
  }
  return []
}

function truncateText(str, maxLen) {
  var s = String(str === undefined || str === null ? "" : str).replace(/[\r\n\t]+/g, " ").trim()
  var lim = Math.max(8, Number(maxLen) || 80)
  return s.length > lim ? (s.slice(0, lim - 1) + "…") : s
}

function neutralizeMarkup(str) {
  return String(str === undefined || str === null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
}

function mergeInlineSettings(existing, patch) {
  var out = {}
  if (existing && typeof existing === "object") {
    var keys = Object.keys(existing)
    for (var i = 0; i < keys.length; i++) out[keys[i]] = existing[keys[i]]
  }
  if (patch && typeof patch === "object") {
    var pkeys = Object.keys(patch)
    for (var j = 0; j < pkeys.length; j++) out[pkeys[j]] = patch[pkeys[j]]
  }
  return out
}

function normalizeTeamCode(raw) {
  var s = String(raw || "").trim().toUpperCase()
  if (!s) return ""
  if (TEAM_ALIASES[s]) s = TEAM_ALIASES[s]
  for (var i = 0; i < TEAMS.length; i++) {
    if (TEAMS[i].code === s || TEAMS[i].espnAbbr === s || String(TEAMS[i].espnId) === s) {
      return TEAMS[i].code
    }
  }
  return ""
}

function getTeam(raw) {
  var code = normalizeTeamCode(raw)
  for (var i = 0; i < TEAMS.length; i++) {
    if (TEAMS[i].code === code) return TEAMS[i]
  }
  return null
}

function getTeamsByConference(conf) {
  var out = []
  for (var i = 0; i < TEAMS.length; i++) {
    if (!conf || TEAMS[i].conf === conf) out.push(TEAMS[i])
  }
  return out
}

function getServiceDef(serviceId) {
  for (var i = 0; i < USER_SERVICES.length; i++) {
    if (USER_SERVICES[i].id === serviceId) return USER_SERVICES[i]
  }
  if (EXTRA_SERVICES[serviceId]) return EXTRA_SERVICES[serviceId]
  return null
}

function sanitizeWatchUrl(rawUrl) {
  var s = String(rawUrl || "").trim()
  if (!s || s.length > 512) return ""
  // Allow '&' only inside query strings after '?', forbid shell chars / whitespace / control bytes.
  if (/[\x00-\x1f\x7f\s"'<>`\\;|$]/.test(s)) return ""
  var m = /^https:\/\/([a-z0-9.-]+)(?:\/[^\s#?]*(?:\?[^\s#]*)?)?$/i.exec(s)
  if (!m) return ""
  var host = m[1].toLowerCase()
  if (!ALLOWED_WATCH_HOSTS[host]) return ""
  return s
}

function buildNflPlusUrl(game) {
  if (game && String(game.state || "").toLowerCase() === "post") {
    return "https://www.nfl.com/plus/games"
  }
  return "https://www.nfl.com/plus/"
}

function buildEspnBoxscoreUrl(game) {
  var eid = game && (game.espnId || game.id)
  if (eid && /^[0-9]{6,14}$/.test(String(eid))) {
    return "https://www.espn.com/nfl/boxscore/_/gameId/" + String(eid)
  }
  return "https://www.espn.com/nfl/scoreboard"
}

function buildYoutubeHighlightsUrl(game) {
  if (!game) return "https://www.youtube.com/@NFL"
  var awayTeam = getTeam(game.away && game.away.abbr)
  var homeTeam = getTeam(game.home && game.home.abbr)
  var awayName = (awayTeam && awayTeam.name) || String((game.away && game.away.name) || "NFL")
  var homeName = (homeTeam && homeTeam.name) || String((game.home && game.home.name) || "NFL")
  var parts = ["NFL", "Full", "Game", "Highlights", awayName, "vs", homeName]
  var ep = Number(game.epochSec) || 0
  if (ep > 0) {
    var d = new Date(ep * 1000)
    var mons = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    parts.push(mons[d.getMonth()], String(d.getDate()), String(d.getFullYear()))
  }
  var q = parts.map(function(p) {
    return encodeURIComponent(String(p).replace(/[^a-zA-Z0-9 -]/g, "").trim())
  }).filter(function(p) { return p.length > 0 }).join("+")
  return sanitizeWatchUrl("https://www.youtube.com/results?search_query=" + q) || "https://www.youtube.com/@NFL"
}

function _serviceOwnedMap(myServices) {
  var map = {}
  var arr = toArray(myServices)
  for (var i = 0; i < arr.length; i++) {
    var id = String(arr[i] || "").trim().toLowerCase()
    if (id) map[id] = true
  }
  return map
}

function _resolveDirectUrl(serviceId, defUrl, game) {
  if (serviceId === "nfl_plus") {
    return buildNflPlusUrl(game)
  }
  if (game && game.videoLinks && typeof game.videoLinks === "object") {
    var direct = sanitizeWatchUrl(game.videoLinks[serviceId] || "")
    if (direct) return direct
  }
  if (serviceId === "espn") {
    var eid = game && (game.espnId || game.id)
    if (eid && /^[0-9]{6,14}$/.test(String(eid))) {
      return "https://www.espn.com/nfl/game/_/gameId/" + String(eid)
    }
  }
  return sanitizeWatchUrl(defUrl)
}

// Map an NFL game's broadcasts array [{name, market, type}] into concrete clickable watch services.
function resolveWatchOptions(broadcasts, myServices, game) {
  var list = toArray(broadcasts)
  var ownedMap = _serviceOwnedMap(myServices)
  var seen = {}
  var options = []

  function addService(serviceId, reason, priority, customLabel) {
    var def = getServiceDef(serviceId)
    if (!def) return
    var safeUrl = _resolveDirectUrl(serviceId, def.url, game)
    if (!safeUrl) return
    var isDirect = safeUrl !== def.url
    if (seen[serviceId]) {
      if (priority < seen[serviceId].priority) {
        seen[serviceId].priority = priority
        if (reason) seen[serviceId].reason = reason
      }
      return
    }
    var entry = {
      id: def.id,
      name: customLabel || def.name,
      shortName: def.shortName,
      url: safeUrl,
      direct: isDirect,
      bg: def.bg,
      fg: def.fg,
      accent: def.accent,
      reason: truncateText(reason || "", 40),
      owned: Boolean(ownedMap[serviceId]),
      priority: priority
    }
    seen[serviceId] = entry
    options.push(entry)
  }

  var hasExclusiveStream = false
  var hasAnyVideo = false

  for (var i = 0; i < list.length; i++) {
    var b = list[i] || {}
    var bType = String(b.type || "").toLowerCase()
    if (bType.indexOf("radio") !== -1) continue

    var name = truncateText(b.name || "", 48)
    var low = name.toLowerCase()
    if (!low) continue
    hasAnyVideo = true

    if (low.indexOf("prime") !== -1 || low.indexOf("amazon") !== -1) {
      hasExclusiveStream = true
      addService("prime", "Prime Video", 1)
      addService("nfl_plus", "NFL+ Mobile", 4)
    } else if (low.indexOf("netflix") !== -1) {
      hasExclusiveStream = true
      addService("netflix", "Netflix", 1)
      addService("nfl_plus", "NFL+ Mobile", 4)
    } else if (low.indexOf("peacock") !== -1) {
      hasExclusiveStream = true
      addService("peacock", "Peacock", 1)
    } else if (low.indexOf("paramount") !== -1) {
      addService("paramount", "Paramount+", 1)
    } else if (low === "cbs" || low.indexOf("cbs") === 0) {
      addService("paramount", "CBS / Paramount+", 1)
      addService("cbs", "CBS", 2)
      addService("youtube_tv", "via CBS", 2)
      addService("sunday_ticket", "Out of market", 3)
      addService("hulu", "via CBS", 5)
      addService("fubo", "via CBS", 6)
    } else if (low === "fox" || low.indexOf("fox") === 0) {
      addService("fox", "FOX", 1)
      addService("youtube_tv", "via FOX", 2)
      addService("sunday_ticket", "Out of market", 3)
      addService("hulu", "via FOX", 4)
      addService("fubo", "via FOX", 5)
      addService("sling", "via FOX", 6)
    } else if (low === "nbc" || low.indexOf("nbc") === 0) {
      addService("peacock", "NBC / Peacock", 1)
      addService("nbc", name, 2)
      addService("youtube_tv", "via NBC", 2)
      addService("hulu", "via NBC", 4)
      addService("fubo", "via NBC", 5)
    } else if (low.indexOf("espn") !== -1) {
      addService("espn", name, 1)
      addService("youtube_tv", "via " + name, 2)
      addService("hulu", "via " + name, 4)
      addService("sling", "via " + name, 5)
      addService("fubo", "via " + name, 6)
    } else if (low === "abc") {
      addService("espn", "ESPN / ABC", 1)
      addService("abc", "ABC", 2)
      addService("youtube_tv", "via ABC", 2)
      addService("hulu", "via ABC", 4)
      addService("fubo", "via ABC", 5)
    } else if (low.indexOf("nfl net") !== -1 || low === "nfln") {
      addService("nfln", "NFL Network", 1)
      addService("nfl_plus", "NFL+ / NFLN", 2)
      addService("youtube_tv", "via NFL Network", 3)
      addService("sling", "via NFL Network", 5)
      addService("fubo", "via NFL Network", 6)
    } else if (low.indexOf("nfl+") !== -1 || low.indexOf("nfl plus") !== -1) {
      addService("nfl_plus", "NFL+", 1)
    } else if (low.indexOf("youtube") !== -1) {
      addService("youtube", "YouTube", 1)
      addService("youtube_tv", "YouTube TV", 2)
    } else if (low.indexOf("dazn") !== -1) {
      addService("dazn", name, 2)
    } else {
      addService("nfl_plus", "NFL+", 2)
      addService("sunday_ticket", "Out of market", 3)
      addService("regional", name, 7, name)
    }
  }

  if (!hasAnyVideo) {
    addService("nfl_plus", "NFL+ / TBD", 2)
    addService("sunday_ticket", "Out of market", 3)
  } else if (!hasExclusiveStream && !seen["nfl_plus"]) {
    addService("nfl_plus", "NFL+ Mobile / Replay", 4)
  }

  options.sort(function(a, b) {
    if (a.owned !== b.owned) return a.owned ? -1 : 1
    if (a.priority !== b.priority) return a.priority - b.priority
    return a.name.localeCompare(b.name)
  })
  return options
}

// Clickable replay & highlights links for completed Past games.
function buildPastWatchOptions(game, myServices) {
  var ownedMap = _serviceOwnedMap(myServices)
  var ytDef = getServiceDef("youtube")
  var nflDef = getServiceDef("nfl_plus")
  var espnDef = getServiceDef("espn")
  return [
    {
      id: "youtube",
      name: "YouTube Highlights",
      shortName: "Highlights",
      url: buildYoutubeHighlightsUrl(game),
      direct: true,
      bg: ytDef.bg,
      fg: ytDef.fg,
      accent: ytDef.accent,
      reason: "Full game highlights",
      owned: true
    },
    {
      id: "nfl_plus",
      name: "NFL+ Replay",
      shortName: "Replay",
      url: buildNflPlusUrl(game),
      direct: false,
      bg: nflDef.bg,
      fg: nflDef.fg,
      accent: nflDef.accent,
      reason: "Full & condensed replay",
      owned: Boolean(ownedMap["nfl_plus"])
    },
    {
      id: "espn",
      name: "ESPN Box Score",
      shortName: "Box Score",
      url: buildEspnBoxscoreUrl(game),
      direct: Boolean(game && (game.espnId || game.id)),
      bg: espnDef.bg,
      fg: espnDef.fg,
      accent: espnDef.accent,
      reason: "Stats & play-by-play",
      owned: Boolean(ownedMap["espn"])
    }
  ]
}

function compactBadges(watchOptions, maxCount) {
  var opts = toArray(watchOptions)
  var lim = Math.max(1, Number(maxCount) || 3)
  var out = []
  for (var i = 0; i < opts.length && out.length < lim; i++) {
    out.push(opts[i])
  }
  return out
}

function computeBarState(configured, liveGames, upcomingGames) {
  if (!configured) return "unconfigured"
  var live = toArray(liveGames)
  if (live.length > 0) return "live"
  var up = toArray(upcomingGames)
  if (up.length > 0) return "upcoming"
  return "idle"
}

function formatGameShort(game, spoilerFree) {
  if (!game) return "NFL"
  var away = normalizeTeamCode(game.away && game.away.abbr) || String((game.away && game.away.abbr) || "AWY")
  var home = normalizeTeamCode(game.home && game.home.abbr) || String((game.home && game.home.abbr) || "HME")
  if (game.state === "in") {
    if (spoilerFree) return away + " @ " + home + " LIVE"
    return away + " " + String(game.away.score || 0) + "-" + String(game.home.score || 0) + " " + home
  }
  return away + " @ " + home
}

function formatTipoffLabel(epochSec, nowEpochSec) {
  var ep = Number(epochSec) || 0
  if (ep <= 0) return ""
  var d = new Date(ep * 1000)
  var now = nowEpochSec > 0 ? new Date(nowEpochSec * 1000) : new Date()
  var sameDay = d.getFullYear() === now.getFullYear() && d.getMonth() === now.getMonth() && d.getDate() === now.getDate()
  var tom = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1)
  var isTom = d.getFullYear() === tom.getFullYear() && d.getMonth() === tom.getMonth() && d.getDate() === tom.getDate()

  var hrs = d.getHours()
  var mins = d.getMinutes()
  var ampm = hrs >= 12 ? "PM" : "AM"
  var h12 = hrs % 12
  if (h12 === 0) h12 = 12
  var timeStr = String(h12) + ":" + (mins < 10 ? "0" : "") + String(mins) + " " + ampm

  if (sameDay) return "Today · " + timeStr
  if (isTom) return "Tomorrow · " + timeStr
  var days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
  var mons = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
  return days[d.getDay()] + ", " + mons[d.getMonth()] + " " + String(d.getDate()) + " · " + timeStr
}

function formatShortDate(epochSec) {
  var ep = Number(epochSec) || 0
  if (ep <= 0) return ""
  var d = new Date(ep * 1000)
  var mons = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
  return mons[d.getMonth()] + " " + String(d.getDate())
}

function quarterLabel(idx) {
  var n = Number(idx) || 0
  if (n < 4) return "Q" + String(n + 1)
  if (n === 4) return "OT"
  return String(n - 3) + "OT"
}

function teamStatWinner(awayNum, homeNum, lowerBetter) {
  var a = Number(awayNum) || 0
  var h = Number(homeNum) || 0
  if (a === h || (a <= 0 && h <= 0)) return "tie"
  if (lowerBetter) return a < h ? "away" : "home"
  return a > h ? "away" : "home"
}

function findStandingsRecord(standingsData, teamCode) {
  if (!standingsData) return ""
  var code = normalizeTeamCode(teamCode)
  if (!code) return ""
  var groups = [toArray(standingsData.afc), toArray(standingsData.nfc)]
  for (var g = 0; g < groups.length; g++) {
    var list = groups[g]
    for (var i = 0; i < list.length; i++) {
      var row = list[i]
      if (!row) continue
      if (normalizeTeamCode(row.abbr) === code && row.w !== undefined && row.l !== undefined) {
        var w = Math.max(0, Number(row.w) || 0)
        var l = Math.max(0, Number(row.l) || 0)
        var t = Math.max(0, Number(row.t) || 0)
        return t > 0 ? (String(w) + "-" + String(l) + "-" + String(t)) : (String(w) + "-" + String(l))
      }
    }
  }
  return ""
}

function resolveTeamRecord(gameSide, statsSide, standingsData, gameState) {
  var rec = truncateText((gameSide && gameSide.record) || "", 16)
  if (rec) return rec
  rec = truncateText((statsSide && statsSide.record) || "", 16)
  if (rec) return rec
  var st = String(gameState || "pre").toLowerCase()
  if (st !== "post") {
    var abbr = (gameSide && gameSide.abbr) || (statsSide && statsSide.abbr) || ""
    rec = findStandingsRecord(standingsData, abbr)
    if (rec) return rec
  }
  return ""
}

function teamStatShare(awayNum, homeNum) {
  var a = Math.max(0, Number(awayNum) || 0)
  var h = Math.max(0, Number(homeNum) || 0)
  if (a + h <= 0) return { awayPct: 0.5, homePct: 0.5 }
  var ap = Math.max(0.08, Math.min(0.92, a / (a + h)))
  return { awayPct: ap, homePct: 1.0 - ap }
}

function defaultStandingsConf(followedTeams) {
  var arr = toArray(followedTeams)
  if (arr.length > 0) {
    var tm = getTeam(arr[0])
    if (tm && tm.conf === "AFC") return "AFC"
    if (tm && tm.conf === "NFC") return "NFC"
  }
  return "AFC"
}

function shortSeasonTag(seasonStr) {
  var s = String(seasonStr || "").trim()
  if (/^(19|20)[0-9]{2}$/.test(s)) return s
  var m = /^20([0-9]{2}-[0-9]{2})$/.exec(s)
  if (m) return m[1]
  var m2 = /^19([0-9]{2}-[0-9]{2})$/.exec(s)
  if (m2) return m2[1]
  return ""
}

// Position-adaptive column & tile schemas for NFL player stats and Last 10 Games logs.
function getPlayerStatSchema(statCategory) {
  var cat = String(statCategory || "passing").toLowerCase()
  if (cat === "rushing") {
    return {
      category: "rushing",
      tiles: [
        { key: "yds", label: "RUSH YDS", hi: true },
        { key: "td", label: "RUSH TD", hi: false },
        { key: "avg", label: "YDS/CAR", hi: false },
        { key: "car", label: "CAR", hi: false },
        { key: "rec", label: "REC", hi: false },
        { key: "recYds", label: "REC YDS", hi: false }
      ],
      splitCols: [
        { key: "gp", header: "GP", hi: false, bold: false },
        { key: "car", header: "CAR", hi: false, bold: false },
        { key: "yds", header: "YDS", hi: true, bold: true },
        { key: "avg", header: "AVG", hi: false, bold: false },
        { key: "td", header: "TD", hi: false, bold: true },
        { key: "lng", header: "LNG", hi: false, bold: false },
        { key: "rec", header: "REC", hi: false, bold: false },
        { key: "recYds", header: "RYDS", hi: false, bold: false },
        { key: "recTd", header: "RTD", hi: false, bold: false },
        { key: "fum", header: "FUM", hi: false, bold: false }
      ],
      gameCols: [
        { key: "car", header: "CAR", width: 32, hi: false, bold: false },
        { key: "yds", header: "YDS", width: 38, hi: true, bold: true },
        { key: "avg", header: "AVG", width: 34, hi: false, bold: false },
        { key: "td", header: "TD", width: 26, hi: false, bold: true },
        { key: "lng", header: "LNG", width: 30, hi: false, bold: false },
        { key: "rec", header: "REC", width: 30, hi: false, bold: false },
        { key: "tgts", header: "TGTS", width: 32, hi: false, bold: false },
        { key: "recYds", header: "RYDS", width: 38, hi: false, bold: false },
        { key: "recTd", header: "RTD", width: 26, hi: false, bold: false }
      ]
    }
  }
  if (cat === "receiving") {
    return {
      category: "receiving",
      tiles: [
        { key: "yds", label: "REC YDS", hi: true },
        { key: "rec", label: "REC", hi: false },
        { key: "td", label: "REC TD", hi: false },
        { key: "avg", label: "YDS/REC", hi: false },
        { key: "tgts", label: "TGTS", hi: false },
        { key: "lng", label: "LNG", hi: false }
      ],
      splitCols: [
        { key: "gp", header: "GP", hi: false, bold: false },
        { key: "rec", header: "REC", hi: false, bold: true },
        { key: "tgts", header: "TGTS", hi: false, bold: false },
        { key: "yds", header: "YDS", hi: true, bold: true },
        { key: "avg", header: "AVG", hi: false, bold: false },
        { key: "td", header: "TD", hi: false, bold: true },
        { key: "lng", header: "LNG", hi: false, bold: false },
        { key: "fd", header: "FD", hi: false, bold: false },
        { key: "fum", header: "FUM", hi: false, bold: false }
      ],
      gameCols: [
        { key: "rec", header: "REC", width: 32, hi: false, bold: true },
        { key: "tgts", header: "TGTS", width: 34, hi: false, bold: false },
        { key: "yds", header: "YDS", width: 40, hi: true, bold: true },
        { key: "avg", header: "AVG", width: 36, hi: false, bold: false },
        { key: "td", header: "TD", width: 28, hi: false, bold: true },
        { key: "lng", header: "LNG", width: 32, hi: false, bold: false },
        { key: "car", header: "CAR", width: 30, hi: false, bold: false },
        { key: "rushYds", header: "RUSH", width: 36, hi: false, bold: false }
      ]
    }
  }
  if (cat === "defensive") {
    return {
      category: "defensive",
      tiles: [
        { key: "tot", label: "TKL", hi: true },
        { key: "solo", label: "SOLO", hi: false },
        { key: "sacks", label: "SACKS", hi: false },
        { key: "ints", label: "INT", hi: false },
        { key: "pd", label: "PD", hi: false },
        { key: "ff", label: "FF", hi: false }
      ],
      splitCols: [
        { key: "gp", header: "GP", hi: false, bold: false },
        { key: "tot", header: "TOT", hi: true, bold: true },
        { key: "solo", header: "SOLO", hi: false, bold: false },
        { key: "ast", header: "AST", hi: false, bold: false },
        { key: "sacks", header: "SACK", hi: false, bold: true },
        { key: "tfl", header: "TFL", hi: false, bold: false },
        { key: "ints", header: "INT", hi: false, bold: true },
        { key: "pd", header: "PD", hi: false, bold: false },
        { key: "ff", header: "FF", hi: false, bold: false },
        { key: "td", header: "TD", hi: false, bold: false }
      ],
      gameCols: [
        { key: "tot", header: "TOT", width: 32, hi: true, bold: true },
        { key: "solo", header: "SOLO", width: 34, hi: false, bold: false },
        { key: "ast", header: "AST", width: 30, hi: false, bold: false },
        { key: "sacks", header: "SACK", width: 36, hi: false, bold: true },
        { key: "tfl", header: "TFL", width: 30, hi: false, bold: false },
        { key: "ints", header: "INT", width: 28, hi: false, bold: true },
        { key: "pd", header: "PD", width: 28, hi: false, bold: false },
        { key: "ff", header: "FF", width: 28, hi: false, bold: false },
        { key: "fr", header: "FR", width: 28, hi: false, bold: false }
      ]
    }
  }
  if (cat === "kicking") {
    return {
      category: "kicking",
      tiles: [
        { key: "fg", label: "FG", hi: true },
        { key: "fgPct", label: "FG%", hi: false },
        { key: "lng", label: "LNG", hi: false },
        { key: "fg50", label: "50+", hi: false },
        { key: "xp", label: "XP", hi: false },
        { key: "pts", label: "PTS", hi: false }
      ],
      splitCols: [
        { key: "gp", header: "GP", hi: false, bold: false },
        { key: "fg", header: "FG", hi: true, bold: true },
        { key: "fgPct", header: "FG%", hi: false, bold: true },
        { key: "fg20", header: "20-29", hi: false, bold: false },
        { key: "fg30", header: "30-39", hi: false, bold: false },
        { key: "fg40", header: "40-49", hi: false, bold: false },
        { key: "fg50", header: "50+", hi: false, bold: false },
        { key: "lng", header: "LNG", hi: false, bold: false },
        { key: "xp", header: "XP", hi: false, bold: false },
        { key: "pts", header: "PTS", hi: false, bold: true }
      ],
      gameCols: [
        { key: "fg", header: "FG", width: 42, hi: true, bold: true },
        { key: "fgPct", header: "FG%", width: 40, hi: false, bold: false },
        { key: "fg40", header: "40-49", width: 42, hi: false, bold: false },
        { key: "fg50", header: "50+", width: 38, hi: false, bold: false },
        { key: "lng", header: "LNG", width: 34, hi: false, bold: false },
        { key: "xp", header: "XP", width: 38, hi: false, bold: false },
        { key: "pts", header: "PTS", width: 34, hi: false, bold: true }
      ]
    }
  }
  if (cat === "punting") {
    return {
      category: "punting",
      tiles: [
        { key: "avg", label: "AVG", hi: true },
        { key: "net", label: "NET", hi: false },
        { key: "punts", label: "PUNTS", hi: false },
        { key: "in20", label: "IN20", hi: false },
        { key: "lng", label: "LNG", hi: false },
        { key: "tb", label: "TB", hi: false }
      ],
      splitCols: [
        { key: "gp", header: "GP", hi: false, bold: false },
        { key: "punts", header: "PUNTS", hi: false, bold: false },
        { key: "yds", header: "YDS", hi: false, bold: false },
        { key: "avg", header: "AVG", hi: true, bold: true },
        { key: "net", header: "NET", hi: false, bold: true },
        { key: "lng", header: "LNG", hi: false, bold: false },
        { key: "in20", header: "IN20", hi: false, bold: false },
        { key: "in20Pct", header: "IN20%", hi: false, bold: false },
        { key: "tb", header: "TB", hi: false, bold: false }
      ],
      gameCols: [
        { key: "punts", header: "PNT", width: 34, hi: false, bold: false },
        { key: "yds", header: "YDS", width: 42, hi: false, bold: false },
        { key: "avg", header: "AVG", width: 38, hi: true, bold: true },
        { key: "net", header: "NET", width: 38, hi: false, bold: true },
        { key: "lng", header: "LNG", width: 34, hi: false, bold: false },
        { key: "in20", header: "IN20", width: 36, hi: false, bold: false },
        { key: "tb", header: "TB", width: 30, hi: false, bold: false }
      ]
    }
  }
  // Default: passing (QB)
  return {
    category: "passing",
    tiles: [
      { key: "yds", label: "PASS YDS", hi: true },
      { key: "td", label: "PASS TD", hi: false },
      { key: "ints", label: "INT", hi: false },
      { key: "cmpPct", label: "CMP%", hi: false },
      { key: "rtg", label: "RTG", hi: false },
      { key: "qbr", label: "QBR", hi: false }
    ],
    splitCols: [
      { key: "gp", header: "GP", hi: false, bold: false },
      { key: "cmp", header: "CMP", hi: false, bold: false },
      { key: "att", header: "ATT", hi: false, bold: false },
      { key: "cmpPct", header: "CMP%", hi: false, bold: false },
      { key: "yds", header: "YDS", hi: true, bold: true },
      { key: "avg", header: "AVG", hi: false, bold: false },
      { key: "td", header: "TD", hi: false, bold: true },
      { key: "ints", header: "INT", hi: false, bold: false },
      { key: "sacks", header: "SCK", hi: false, bold: false },
      { key: "rtg", header: "RTG", hi: false, bold: true }
    ],
    gameCols: [
      { key: "cAtt", header: "C/ATT", width: 44, hi: false, bold: false },
      { key: "yds", header: "YDS", width: 38, hi: true, bold: true },
      { key: "cmpPct", header: "CMP%", width: 38, hi: false, bold: false },
      { key: "td", header: "TD", width: 26, hi: false, bold: true },
      { key: "ints", header: "INT", width: 26, hi: false, bold: false },
      { key: "sacks", header: "SCK", width: 28, hi: false, bold: false },
      { key: "rtg", header: "RTG", width: 38, hi: false, bold: true },
      { key: "rushYds", header: "RUSH", width: 36, hi: false, bold: false },
      { key: "rushTd", header: "RTD", width: 26, hi: false, bold: false }
    ]
  }
}

function computeLast10Averages(games, statCategory) {
  var arr = toArray(games)
  if (arr.length === 0) return null
  var n = arr.length
  var cat = String(statCategory || "passing").toLowerCase()
  var wins = 0, losses = 0, ties = 0

  function num(raw) {
    var s = String(raw === undefined || raw === null ? "" : raw).replace(/,/g, "").trim()
    if (!s || s === "-") return 0
    var v = Number(s)
    return isNaN(v) ? 0 : v
  }
  function parsePair(raw) {
    var m = /^([0-9]+)[\/-]([0-9]+)$/.exec(String(raw || "").trim())
    if (!m) return [0, 0]
    return [Number(m[1]) || 0, Number(m[2]) || 0]
  }
  function avg1(total) { return (total / n).toFixed(1) }
  function fmtInt(total) { return String(Math.round(total)) }
  function fmtDec1(total) {
    var r = Math.round(total * 10) / 10
    return (r % 1 === 0) ? String(r) : r.toFixed(1)
  }

  for (var i = 0; i < n; i++) {
    var g = arr[i] || {}
    if (g.result === "W") wins++
    else if (g.result === "L") losses++
    else if (g.result === "T") ties++
  }

  var out = {
    count: n,
    wins: wins,
    losses: losses,
    ties: ties,
    summary: "",
    cols: {}
  }

  if (cat === "rushing") {
    var car = 0, yds = 0, td = 0, lng = 0, rec = 0, tgts = 0, recYds = 0, recTd = 0
    for (var ri = 0; ri < n; ri++) {
      var rg = arr[ri] || {}
      car += num(rg.car); yds += num(rg.yds); td += num(rg.td)
      lng = Math.max(lng, num(rg.lng))
      rec += num(rg.rec); tgts += num(rg.tgts); recYds += num(rg.recYds); recTd += num(rg.recTd)
    }
    var rAvg = car > 0 ? (yds / car).toFixed(1) : "-"
    out.cols = {
      car: avg1(car),
      yds: avg1(yds),
      avg: rAvg,
      td: fmtInt(td),
      lng: fmtInt(lng),
      rec: avg1(rec),
      tgts: avg1(tgts),
      recYds: avg1(recYds),
      recTd: fmtInt(recTd)
    }
    out.summary = avg1(yds) + " rush/g · " + fmtInt(td + recTd) + " TD"
    return out
  }

  if (cat === "receiving") {
    var wRec = 0, wTgts = 0, wYds = 0, wTd = 0, wLng = 0, wCar = 0, wRush = 0
    for (var wi = 0; wi < n; wi++) {
      var wg = arr[wi] || {}
      wRec += num(wg.rec); wTgts += num(wg.tgts); wYds += num(wg.yds); wTd += num(wg.td)
      wLng = Math.max(wLng, num(wg.lng))
      wCar += num(wg.car); wRush += num(wg.rushYds)
    }
    var wAvg = wRec > 0 ? (wYds / wRec).toFixed(1) : "-"
    out.cols = {
      rec: avg1(wRec),
      tgts: avg1(wTgts),
      yds: avg1(wYds),
      avg: wAvg,
      td: fmtInt(wTd),
      lng: fmtInt(wLng),
      car: avg1(wCar),
      rushYds: avg1(wRush)
    }
    out.summary = avg1(wRec) + " rec · " + avg1(wYds) + " yds/g · " + fmtInt(wTd) + " TD"
    return out
  }

  if (cat === "defensive") {
    var dTot = 0, dSolo = 0, dAst = 0, dSack = 0, dTfl = 0, dInt = 0, dPd = 0, dFf = 0, dFr = 0
    for (var di = 0; di < n; di++) {
      var dg = arr[di] || {}
      dTot += num(dg.tot); dSolo += num(dg.solo); dAst += num(dg.ast)
      dSack += num(dg.sacks); dTfl += num(dg.tfl); dInt += num(dg.ints)
      dPd += num(dg.pd); dFf += num(dg.ff); dFr += num(dg.fr)
    }
    out.cols = {
      tot: avg1(dTot),
      solo: avg1(dSolo),
      ast: avg1(dAst),
      sacks: fmtDec1(dSack),
      tfl: fmtInt(dTfl),
      ints: fmtInt(dInt),
      pd: fmtInt(dPd),
      ff: fmtInt(dFf),
      fr: fmtInt(dFr)
    }
    out.summary = avg1(dTot) + " tkl/g · " + fmtDec1(dSack) + " SCK · " + fmtInt(dInt) + " INT"
    return out
  }

  if (cat === "kicking") {
    var fgm = 0, fga = 0, f40m = 0, f40a = 0, f50m = 0, f50a = 0, kLng = 0, xpm = 0, xpa = 0, kPts = 0
    for (var ki = 0; ki < n; ki++) {
      var kg = arr[ki] || {}
      var fgP = parsePair(kg.fg); fgm += fgP[0]; fga += fgP[1]
      var p40 = parsePair(kg.fg40); f40m += p40[0]; f40a += p40[1]
      var p50 = parsePair(kg.fg50); f50m += p50[0]; f50a += p50[1]
      var xpP = parsePair(kg.xp); xpm += xpP[0]; xpa += xpP[1]
      kLng = Math.max(kLng, num(kg.lng))
      kPts += num(kg.pts)
    }
    var kPct = fga > 0 ? ((fgm / fga) * 100).toFixed(1) + "%" : "-"
    out.cols = {
      fg: String(fgm) + "-" + String(fga),
      fgPct: kPct,
      fg40: String(f40m) + "-" + String(f40a),
      fg50: String(f50m) + "-" + String(f50a),
      lng: fmtInt(kLng),
      xp: String(xpm) + "-" + String(xpa),
      pts: avg1(kPts)
    }
    out.summary = String(fgm) + "-" + String(fga) + " FG (" + kPct + ") · " + avg1(kPts) + " pts/g"
    return out
  }

  if (cat === "punting") {
    var punts = 0, pYds = 0, pAvgSum = 0, pNetSum = 0, pCnt = 0, pLng = 0, pIn20 = 0, pTb = 0
    for (var pi = 0; pi < n; pi++) {
      var pg = arr[pi] || {}
      punts += num(pg.punts); pYds += num(pg.yds)
      var av = num(pg.avg); var nv = num(pg.net)
      if (av > 0) { pAvgSum += av; pNetSum += nv; pCnt++ }
      pLng = Math.max(pLng, num(pg.lng))
      pIn20 += num(pg.in20); pTb += num(pg.tb)
    }
    var gAvg = pCnt > 0 ? (pAvgSum / pCnt).toFixed(1) : "-"
    var nAvg = pCnt > 0 ? (pNetSum / pCnt).toFixed(1) : "-"
    out.cols = {
      punts: avg1(punts),
      yds: avg1(pYds),
      avg: gAvg,
      net: nAvg,
      lng: fmtInt(pLng),
      in20: fmtInt(pIn20),
      tb: fmtInt(pTb)
    }
    out.summary = gAvg + " avg · " + nAvg + " net · " + fmtInt(pIn20) + " In20"
    return out
  }

  // Default: passing (QB)
  var cmp = 0, att = 0, pY = 0, pTd = 0, pInt = 0, pSck = 0, rtgSum = 0, rtgCnt = 0, qRush = 0, qRTd = 0
  for (var qi = 0; qi < n; qi++) {
    var qg = arr[qi] || {}
    var ca = parsePair(qg.cAtt)
    cmp += ca[0]; att += ca[1]
    pY += num(qg.yds); pTd += num(qg.td); pInt += num(qg.ints); pSck += num(qg.sacks)
    var rtv = num(qg.rtg)
    if (rtv > 0) { rtgSum += rtv; rtgCnt++ }
    qRush += num(qg.rushYds); qRTd += num(qg.rushTd)
  }
  var cPct = att > 0 ? ((cmp / att) * 100).toFixed(1) + "%" : "-"
  var rtgAvg = rtgCnt > 0 ? (rtgSum / rtgCnt).toFixed(1) : "-"
  out.cols = {
    cAtt: String(Math.round(cmp / n)) + "/" + String(Math.round(att / n)),
    yds: avg1(pY),
    cmpPct: cPct,
    td: fmtInt(pTd),
    ints: fmtInt(pInt),
    sacks: fmtInt(pSck),
    rtg: rtgAvg,
    rushYds: avg1(qRush),
    rushTd: fmtInt(qRTd)
  }
  out.summary = avg1(pY) + " yds/g · " + fmtInt(pTd) + " TD · " + fmtInt(pInt) + " INT"
  return out
}

function buildDemoState() {
  var now = 1798610400
  return {
    configured: true,
    teams: ["KC", "SF"],
    myServices: ["nfl_plus", "youtube_tv", "prime", "peacock", "paramount"],
    nowEpochSec: now,
    liveGames: [
      {
        id: "401873158",
        espnId: "401873158",
        week: "Week 17",
        videoLinks: {},
        epochSec: now - 4800,
        state: "in",
        statusText: "Q3 · 6:42",
        venue: "GEHA Field at Arrowhead Stadium",
        home: { abbr: "KC", name: "Chiefs", score: 21, record: "11-5" },
        away: { abbr: "BUF", name: "Bills", score: 17, record: "13-2" },
        broadcasts: [
          { name: "CBS", market: "National", type: "TV" },
          { name: "Paramount+", market: "National", type: "Streaming" }
        ]
      }
    ],
    upcomingGames: [
      {
        id: "401873161",
        espnId: "401873161",
        week: "Week 17",
        videoLinks: {},
        epochSec: now + 86400,
        state: "pre",
        statusText: "8:20 PM",
        venue: "Levi's Stadium",
        home: { abbr: "SF", name: "49ers", score: 0, record: "13-2" },
        away: { abbr: "DET", name: "Lions", score: 0, record: "12-3" },
        broadcasts: [
          { name: "NBC", market: "National", type: "TV" },
          { name: "Peacock", market: "National", type: "Streaming" }
        ]
      },
      {
        id: "401873174",
        espnId: "401873174",
        week: "Week 18",
        videoLinks: {},
        epochSec: now + 86400 * 7,
        state: "pre",
        statusText: "4:25 PM",
        venue: "Empower Field at Mile High",
        home: { abbr: "DEN", name: "Broncos", score: 0, record: "10-5" },
        away: { abbr: "KC", name: "Chiefs", score: 0, record: "11-5" },
        broadcasts: [
          { name: "FOX", market: "National", type: "TV" }
        ]
      },
      {
        id: "401873178",
        espnId: "401873178",
        week: "Week 18",
        videoLinks: {},
        epochSec: now + 86400 * 8,
        state: "pre",
        statusText: "8:15 PM",
        venue: "Lumen Field",
        home: { abbr: "SEA", name: "Seahawks", score: 0, record: "9-6" },
        away: { abbr: "SF", name: "49ers", score: 0, record: "13-2" },
        broadcasts: [
          { name: "ESPN", market: "National", type: "TV" },
          { name: "ABC", market: "National", type: "TV" }
        ]
      }
    ],
    recentGames: [
      {
        id: "401873153",
        espnId: "401873153",
        week: "Week 16",
        videoLinks: {},
        epochSec: now - 86400 * 3,
        state: "post",
        statusText: "Final",
        venue: "GEHA Field at Arrowhead Stadium",
        home: { abbr: "KC", name: "Chiefs", score: 20, winner: true, record: "10-5" },
        away: { abbr: "SF", name: "49ers", score: 9, winner: false, record: "13-2" },
        broadcasts: [{ name: "FOX", market: "National", type: "TV" }]
      },
      {
        id: "401873131",
        espnId: "401873131",
        week: "Week 15",
        videoLinks: {},
        epochSec: now - 86400 * 10,
        state: "post",
        statusText: "Final",
        venue: "Levi's Stadium",
        home: { abbr: "SF", name: "49ers", score: 27, winner: true, record: "13-1" },
        away: { abbr: "LAR", name: "Rams", score: 17, winner: false, record: "9-5" },
        broadcasts: [{ name: "Prime Video", market: "National", type: "Streaming" }]
      },
      {
        id: "401873120",
        espnId: "401873120",
        week: "Week 15",
        videoLinks: {},
        epochSec: now - 86400 * 10,
        state: "post",
        statusText: "Final",
        venue: "M&T Bank Stadium",
        home: { abbr: "BAL", name: "Ravens", score: 24, winner: true, record: "11-3" },
        away: { abbr: "KC", name: "Chiefs", score: 21, winner: false, record: "9-5" },
        broadcasts: [{ name: "CBS", market: "National", type: "TV" }]
      }
    ],
    leagueGames: [
      {
        id: "401873158",
        espnId: "401873158",
        week: "Week 17",
        videoLinks: {},
        epochSec: now - 4800,
        state: "in",
        statusText: "Q3 · 6:42",
        venue: "GEHA Field at Arrowhead Stadium",
        home: { abbr: "KC", name: "Chiefs", score: 21, record: "11-5" },
        away: { abbr: "BUF", name: "Bills", score: 17, record: "13-2" },
        broadcasts: [{ name: "CBS", market: "National", type: "TV" }, { name: "Paramount+", market: "National", type: "Streaming" }]
      },
      {
        id: "401873156",
        espnId: "401873156",
        week: "Week 17",
        videoLinks: {},
        epochSec: now + 3600,
        state: "pre",
        statusText: "8:15 PM",
        venue: "Paycor Stadium",
        home: { abbr: "CIN", name: "Bengals", score: 0, record: "10-5" },
        away: { abbr: "BAL", name: "Ravens", score: 0, record: "11-4" },
        broadcasts: [{ name: "Prime Video", market: "National", type: "Streaming" }]
      },
      {
        id: "401873161",
        espnId: "401873161",
        week: "Week 17",
        videoLinks: {},
        epochSec: now + 86400,
        state: "pre",
        statusText: "8:20 PM",
        venue: "Levi's Stadium",
        home: { abbr: "SF", name: "49ers", score: 0, record: "13-2" },
        away: { abbr: "DET", name: "Lions", score: 0, record: "12-3" },
        broadcasts: [{ name: "NBC", market: "National", type: "TV" }, { name: "Peacock", market: "National", type: "Streaming" }]
      },
      {
        id: "401873153",
        espnId: "401873153",
        week: "Week 16",
        videoLinks: {},
        epochSec: now - 86400 * 3,
        state: "post",
        statusText: "Final",
        venue: "GEHA Field at Arrowhead Stadium",
        home: { abbr: "KC", name: "Chiefs", score: 20, winner: true, record: "10-5" },
        away: { abbr: "SF", name: "49ers", score: 9, winner: false, record: "13-2" },
        broadcasts: [{ name: "FOX", market: "National", type: "TV" }]
      }
    ]
  }
}

function buildDemoGameStats(eventId) {
  var eid = String(eventId || "")
  if (eid === "401873161" || eid === "401873156") {
    return {
      ok: true,
      eventId: eid,
      state: "pre",
      statusText: "8:20 PM",
      hasBoxscore: false,
      away: {
        abbr: "DET",
        name: "Lions",
        score: 0,
        record: "12-3",
        linescores: [],
        boxscore: { passing: [], rushing: [], receiving: [], defensive: [] },
        leaders: [
          { id: "3046779", category: "PASS", name: "J. Goff", fullName: "Jared Goff", pos: "QB", value: "3,890 YDS · 31 TD" },
          { id: "4429795", category: "RUSH", name: "J. Gibbs", fullName: "Jahmyr Gibbs", pos: "RB", value: "1,564 YDS · 20 TD" },
          { id: "4374302", category: "REC",  name: "A. St. Brown", fullName: "Amon-Ra St. Brown", pos: "WR", value: "1,210 YDS · 11 TD" },
          { id: "4428209", category: "TACK", name: "J. Campbell", fullName: "Jack Campbell", pos: "LB", value: "121 TKL" }
        ]
      },
      home: {
        abbr: "SF",
        name: "49ers",
        score: 0,
        record: "13-2",
        linescores: [],
        boxscore: { passing: [], rushing: [], receiving: [], defensive: [] },
        leaders: [
          { id: "4361741", category: "PASS", name: "B. Purdy", fullName: "Brock Purdy", pos: "QB", value: "3,742 YDS · 29 TD" },
          { id: "3117251", category: "RUSH", name: "C. McCaffrey", fullName: "Christian McCaffrey", pos: "RB", value: "1,288 YDS · 13 TD" },
          { id: "3040151", category: "REC",  name: "G. Kittle", fullName: "George Kittle", pos: "TE", value: "1,045 YDS · 9 TD" },
          { id: "3121544", category: "TACK", name: "F. Warner", fullName: "Fred Warner", pos: "LB", value: "118 TKL" }
        ]
      },
      teamStats: [
        { key: "ppg",    label: "Pts / Game",     awayDisplay: "29.4",  homeDisplay: "27.8",  awayNum: 29.4,  homeNum: 27.8,  lowerBetter: false },
        { key: "oppg",   label: "Opp Pts / G",    awayDisplay: "20.1",  homeDisplay: "18.4",  awayNum: 20.1,  homeNum: 18.4,  lowerBetter: true },
        { key: "ypg",    label: "Total Yds / G",  awayDisplay: "396.2", homeDisplay: "384.5", awayNum: 396.2, homeNum: 384.5, lowerBetter: false },
        { key: "passpg", label: "Pass Yds / G",   awayDisplay: "252.4", homeDisplay: "249.1", awayNum: 252.4, homeNum: 249.1, lowerBetter: false },
        { key: "rushpg", label: "Rush Yds / G",   awayDisplay: "143.8", homeDisplay: "135.4", awayNum: 143.8, homeNum: 135.4, lowerBetter: false },
        { key: "yall",   label: "Yds Allowed / G", awayDisplay: "318.0", homeDisplay: "298.6", awayNum: 318.0, homeNum: 298.6, lowerBetter: true }
      ]
    }
  }

  return {
    ok: true,
    eventId: eid || "401873153",
    state: eid === "401873158" ? "in" : "post",
    statusText: eid === "401873158" ? "Q3 · 6:42" : "Final",
    hasBoxscore: true,
    away: {
      abbr: "SF",
      name: "49ers",
      score: 9,
      record: "13-2",
      linescores: ["3", "3", "0", "3"],
      boxscore: {
        passing: [
          { id: "4361741", name: "B. Purdy", fullName: "Brock Purdy", cAtt: "20/33", yds: "206", avg: "6.2", td: "0", ints: "2", sacks: "3-22", rtg: "53.3" }
        ],
        rushing: [
          { id: "3117251", name: "C. McCaffrey", fullName: "Christian McCaffrey", car: "12", yds: "28", avg: "2.3", td: "0", lng: "9" },
          { id: "4361741", name: "B. Purdy", fullName: "Brock Purdy", car: "4", yds: "9", avg: "2.3", td: "0", lng: "6" }
        ],
        receiving: [
          { id: "3040151", name: "G. Kittle", fullName: "George Kittle", rec: "6", tgts: "9", yds: "74", avg: "12.3", td: "0", lng: "24" },
          { id: "4360438", name: "B. Aiyuk", fullName: "Brandon Aiyuk", rec: "5", tgts: "8", yds: "62", avg: "12.4", td: "0", lng: "19" }
        ],
        defensive: [
          { id: "3121544", name: "F. Warner", fullName: "Fred Warner", tot: "11", solo: "8", sacks: "0", tfl: "1", pd: "1", td: "0" },
          { id: "4040605", name: "N. Bosa", fullName: "Nick Bosa", tot: "5", solo: "4", sacks: "1", tfl: "2", pd: "0", td: "0" }
        ]
      },
      leaders: []
    },
    home: {
      abbr: "KC",
      name: "Chiefs",
      score: 20,
      record: "10-5",
      linescores: ["0", "6", "7", "7"],
      boxscore: {
        passing: [
          { id: "3139477", name: "P. Mahomes", fullName: "Patrick Mahomes", cAtt: "23/35", yds: "196", avg: "5.6", td: "2", ints: "1", sacks: "1-7", rtg: "87.3" }
        ],
        rushing: [
          { id: "4361529", name: "I. Pacheco", fullName: "Isiah Pacheco", car: "20", yds: "65", avg: "3.3", td: "0", lng: "14" },
          { id: "3139477", name: "P. Mahomes", fullName: "Patrick Mahomes", car: "5", yds: "12", avg: "2.4", td: "0", lng: "7" }
        ],
        receiving: [
          { id: "15847", name: "T. Kelce", fullName: "Travis Kelce", rec: "6", tgts: "8", yds: "60", avg: "10.0", td: "1", lng: "18" },
          { id: "4683062", name: "X. Worthy", fullName: "Xavier Worthy", rec: "5", tgts: "7", yds: "54", avg: "10.8", td: "1", lng: "30" }
        ],
        defensive: [
          { id: "4035687", name: "N. Bolton", fullName: "Nick Bolton", tot: "12", solo: "9", sacks: "0", tfl: "1", pd: "0", td: "0" },
          { id: "3044859", name: "C. Jones", fullName: "Chris Jones", tot: "4", solo: "3", sacks: "2", tfl: "2", pd: "1", td: "0" }
        ]
      },
      leaders: []
    },
    teamStats: [
      { key: "totYds",  label: "Total Yards",    awayDisplay: "221",   homeDisplay: "289",   awayNum: 221,  homeNum: 289,  lowerBetter: false },
      { key: "passYds", label: "Passing Yards",  awayDisplay: "184",   homeDisplay: "189",   awayNum: 184,  homeNum: 189,  lowerBetter: false },
      { key: "rushYds", label: "Rushing Yards",  awayDisplay: "37",    homeDisplay: "100",   awayNum: 37,   homeNum: 100,  lowerBetter: false },
      { key: "fd",      label: "1st Downs",      awayDisplay: "11",    homeDisplay: "19",    awayNum: 11,   homeNum: 19,   lowerBetter: false },
      { key: "third",   label: "3rd Down Eff",   awayDisplay: "4-13",  homeDisplay: "7-14",  awayNum: 30.8, homeNum: 50.0, lowerBetter: false },
      { key: "fourth",  label: "4th Down Eff",   awayDisplay: "1-2",   homeDisplay: "1-1",   awayNum: 50.0, homeNum: 100,  lowerBetter: false },
      { key: "ypp",     label: "Yards / Play",   awayDisplay: "4.2",   homeDisplay: "4.6",   awayNum: 4.2,  homeNum: 4.6,  lowerBetter: false },
      { key: "to",      label: "Turnovers",      awayDisplay: "3",     homeDisplay: "1",     awayNum: 3,    homeNum: 1,    lowerBetter: true },
      { key: "pen",     label: "Penalties",      awayDisplay: "11-91", homeDisplay: "5-40",  awayNum: 91,   homeNum: 40,   lowerBetter: true },
      { key: "top",     label: "Time of Poss.",  awayDisplay: "27:38", homeDisplay: "32:22", awayNum: 1658, homeNum: 1942, lowerBetter: false }
    ]
  }
}

function buildDemoStandings() {
  return {
    ok: true,
    season: "2026",
    afc: [
      { seed: 1,  abbr: "BUF", name: "Bills",    w: 13, l: 2,  t: 0, pct: ".867", pf: "448", pa: "329", streak: "W3", diff: "+119" },
      { seed: 2,  abbr: "BAL", name: "Ravens",   w: 11, l: 4,  t: 0, pct: ".733", pf: "412", pa: "318", streak: "W2", diff: "+94" },
      { seed: 3,  abbr: "KC",  name: "Chiefs",   w: 10, l: 5,  t: 0, pct: ".667", pf: "365", pa: "294", streak: "W2", diff: "+71" },
      { seed: 4,  abbr: "HOU", name: "Texans",   w: 10, l: 5,  t: 0, pct: ".667", pf: "348", pa: "305", streak: "W1", diff: "+43" },
      { seed: 5,  abbr: "CIN", name: "Bengals",  w: 10, l: 5,  t: 0, pct: ".667", pf: "401", pa: "342", streak: "W4", diff: "+59" },
      { seed: 6,  abbr: "DEN", name: "Broncos",  w: 10, l: 5,  t: 0, pct: ".667", pf: "339", pa: "285", streak: "L1", diff: "+54" },
      { seed: 7,  abbr: "LAC", name: "Chargers", w: 9,  l: 6,  t: 0, pct: ".600", pf: "332", pa: "290", streak: "W1", diff: "+42" },
      { seed: 8,  abbr: "PIT", name: "Steelers", w: 9,  l: 6,  t: 0, pct: ".600", pf: "318", pa: "301", streak: "L2", diff: "+17" },
      { seed: 9,  abbr: "MIA", name: "Dolphins", w: 8,  l: 7,  t: 0, pct: ".533", pf: "325", pa: "330", streak: "W1", diff: "-5" },
      { seed: 10, abbr: "IND", name: "Colts",    w: 7,  l: 8,  t: 0, pct: ".467", pf: "310", pa: "338", streak: "L1", diff: "-28" },
      { seed: 11, abbr: "JAX", name: "Jaguars",  w: 6,  l: 9,  t: 0, pct: ".400", pf: "298", pa: "344", streak: "L2", diff: "-46" },
      { seed: 12, abbr: "NE",  name: "Patriots", w: 6,  l: 9,  t: 0, pct: ".400", pf: "284", pa: "336", streak: "W1", diff: "-52" },
      { seed: 13, abbr: "NYJ", name: "Jets",     w: 5,  l: 10, t: 0, pct: ".333", pf: "279", pa: "349", streak: "L3", diff: "-70" },
      { seed: 14, abbr: "CLE", name: "Browns",   w: 4,  l: 11, t: 0, pct: ".267", pf: "252", pa: "354", streak: "L2", diff: "-102" },
      { seed: 15, abbr: "LV",  name: "Raiders",  w: 4,  l: 11, t: 0, pct: ".267", pf: "260", pa: "368", streak: "L4", diff: "-108" },
      { seed: 16, abbr: "TEN", name: "Titans",   w: 3,  l: 12, t: 0, pct: ".200", pf: "238", pa: "375", streak: "L3", diff: "-137" }
    ],
    nfc: [
      { seed: 1,  abbr: "SF",  name: "49ers",      w: 13, l: 2,  t: 0, pct: ".867", pf: "418", pa: "276", streak: "L1", diff: "+142" },
      { seed: 2,  abbr: "DET", name: "Lions",      w: 12, l: 3,  t: 0, pct: ".800", pf: "441", pa: "302", streak: "W4", diff: "+139" },
      { seed: 3,  abbr: "PHI", name: "Eagles",     w: 11, l: 4,  t: 0, pct: ".733", pf: "396", pa: "299", streak: "W2", diff: "+97" },
      { seed: 4,  abbr: "TB",  name: "Buccaneers", w: 10, l: 5,  t: 0, pct: ".667", pf: "374", pa: "330", streak: "W1", diff: "+44" },
      { seed: 5,  abbr: "GB",  name: "Packers",    w: 10, l: 5,  t: 0, pct: ".667", pf: "389", pa: "312", streak: "W3", diff: "+77" },
      { seed: 6,  abbr: "MIN", name: "Vikings",    w: 10, l: 5,  t: 0, pct: ".667", pf: "362", pa: "316", streak: "W1", diff: "+46" },
      { seed: 7,  abbr: "LAR", name: "Rams",       w: 9,  l: 6,  t: 0, pct: ".600", pf: "345", pa: "328", streak: "L1", diff: "+17" },
      { seed: 8,  abbr: "SEA", name: "Seahawks",   w: 9,  l: 6,  t: 0, pct: ".600", pf: "341", pa: "331", streak: "W2", diff: "+10" },
      { seed: 9,  abbr: "WSH", name: "Commanders", w: 8,  l: 7,  t: 0, pct: ".533", pf: "338", pa: "340", streak: "L1", diff: "-2" },
      { seed: 10, abbr: "ATL", name: "Falcons",    w: 7,  l: 8,  t: 0, pct: ".467", pf: "315", pa: "342", streak: "L2", diff: "-27" },
      { seed: 11, abbr: "DAL", name: "Cowboys",    w: 7,  l: 8,  t: 0, pct: ".467", pf: "320", pa: "355", streak: "W1", diff: "-35" },
      { seed: 12, abbr: "CHI", name: "Bears",      w: 6,  l: 9,  t: 0, pct: ".400", pf: "294", pa: "336", streak: "L2", diff: "-42" },
      { seed: 13, abbr: "ARI", name: "Cardinals",  w: 6,  l: 9,  t: 0, pct: ".400", pf: "302", pa: "358", streak: "L1", diff: "-56" },
      { seed: 14, abbr: "NO",  name: "Saints",     w: 5,  l: 10, t: 0, pct: ".333", pf: "281", pa: "352", streak: "L3", diff: "-71" },
      { seed: 15, abbr: "CAR", name: "Panthers",   w: 4,  l: 11, t: 0, pct: ".267", pf: "264", pa: "379", streak: "L2", diff: "-115" },
      { seed: 16, abbr: "NYG", name: "Giants",     w: 3,  l: 12, t: 0, pct: ".200", pf: "240", pa: "382", streak: "L4", diff: "-142" }
    ]
  }
}

function buildDemoPlayerState() {
  return {
    query: "Patrick Mahomes",
    results: [
      { id: "3139477", name: "Patrick Mahomes", team: "KC", pos: "QB", jersey: "15", pfrUrl: "https://www.pro-football-reference.com/players/M/MahoPa00.htm" },
      { id: "4429795", name: "Jahmyr Gibbs", team: "DET", pos: "RB", jersey: "0", pfrUrl: "https://www.pro-football-reference.com/players/G/GibbJa01.htm" }
    ],
    selected: {
      ok: true,
      id: "3139477",
      name: "Patrick Mahomes",
      team: "KC",
      teamName: "Chiefs",
      pos: "QB",
      jersey: "15",
      height: "6' 2\"",
      weight: "225 lbs",
      age: 31,
      active: true,
      statCategory: "passing",
      pfrUrl: "https://www.pro-football-reference.com/players/M/MahoPa00.htm",
      season: {
        label: "Regular Season",
        season: "2026",
        gp: "15",
        cmp: "325",
        att: "505",
        cmpPct: "64.4",
        yds: "3,746",
        avg: "7.4",
        td: "26",
        ints: "9",
        lng: "73",
        sacks: "19",
        rtg: "96.4",
        qbr: "59.3"
      },
      lastSeason: {
        label: "Last Season",
        season: "2025",
        gp: "14",
        cmp: "315",
        att: "502",
        cmpPct: "62.7",
        yds: "3,587",
        avg: "7.1",
        td: "22",
        ints: "11",
        lng: "61",
        sacks: "34",
        rtg: "89.6",
        qbr: "68.5"
      },
      career: {
        label: "Career",
        season: "Career",
        gp: "141",
        cmp: "3418",
        att: "5178",
        cmpPct: "66.0",
        yds: "39,685",
        avg: "7.7",
        td: "293",
        ints: "94",
        lng: "89",
        sacks: "237",
        rtg: "100.3",
        qbr: "-"
      },
      last10Games: [
        { eventId: "401873153", epochSec: 1798406700, atVs: "vs", opponent: "SF",  result: "W", score: "20-9",  cAtt: "23/35", yds: "196", cmpPct: "65.7", td: "2", ints: "1", sacks: "1", rtg: "87.3",  rushYds: "12", rushTd: "0" },
        { eventId: "401873120", epochSec: 1797801900, atVs: "@",  opponent: "BAL", result: "L", score: "21-24", cAtt: "25/38", yds: "268", cmpPct: "65.8", td: "2", ints: "1", sacks: "2", rtg: "92.8",  rushYds: "24", rushTd: "0" },
        { eventId: "401873101", epochSec: 1797197100, atVs: "vs", opponent: "LAC", result: "W", score: "27-20", cAtt: "24/34", yds: "281", cmpPct: "70.6", td: "2", ints: "0", sacks: "1", rtg: "114.6", rushYds: "18", rushTd: "1" },
        { eventId: "401873082", epochSec: 1796592300, atVs: "@",  opponent: "LV",  result: "W", score: "31-17", cAtt: "26/37", yds: "312", cmpPct: "70.3", td: "3", ints: "0", sacks: "0", rtg: "123.1", rushYds: "14", rushTd: "0" },
        { eventId: "401873065", epochSec: 1795987500, atVs: "vs", opponent: "DEN", result: "W", score: "24-16", cAtt: "21/33", yds: "244", cmpPct: "63.6", td: "2", ints: "1", sacks: "2", rtg: "93.2",  rushYds: "21", rushTd: "0" },
        { eventId: "401873044", epochSec: 1795382700, atVs: "@",  opponent: "HOU", result: "L", score: "17-23", cAtt: "20/36", yds: "215", cmpPct: "55.6", td: "1", ints: "2", sacks: "3", rtg: "59.4",  rushYds: "19", rushTd: "0" },
        { eventId: "401873021", epochSec: 1794777900, atVs: "vs", opponent: "CIN", result: "W", score: "28-24", cAtt: "27/39", yds: "326", cmpPct: "69.2", td: "3", ints: "1", sacks: "1", rtg: "109.7", rushYds: "28", rushTd: "0" },
        { eventId: "401873005", epochSec: 1794173100, atVs: "@",  opponent: "TEN", result: "W", score: "30-13", cAtt: "22/30", yds: "261", cmpPct: "73.3", td: "2", ints: "0", sacks: "1", rtg: "121.7", rushYds: "15", rushTd: "0" },
        { eventId: "401872984", epochSec: 1793568300, atVs: "vs", opponent: "MIA", result: "W", score: "26-20", cAtt: "24/35", yds: "252", cmpPct: "68.6", td: "2", ints: "0", sacks: "1", rtg: "108.3", rushYds: "11", rushTd: "0" },
        { eventId: "401872962", epochSec: 1792963500, atVs: "@",  opponent: "BUF", result: "L", score: "24-27", cAtt: "23/36", yds: "274", cmpPct: "63.9", td: "2", ints: "1", sacks: "2", rtg: "94.0",  rushYds: "31", rushTd: "0" }
      ]
    },
    topPlayersSource: "yahoo_fantasy",
    topPlayers: [
      { rank: 1,  id: "4429795", name: "Jahmyr Gibbs",        team: "DET", pos: "RB", jersey: "0",  gp: "14", passYds: "-",    passTd: "-",  rushYds: "1,564", rushTd: "20", rec: "62",  recYds: "571",   td: "23" },
      { rank: 2,  id: "3918298", name: "Josh Allen",          team: "BUF", pos: "QB", jersey: "17", gp: "15", passYds: "3,668", passTd: "27", rushYds: "524",  rushTd: "12", rec: "1",   recYds: "1",     td: "39" },
      { rank: 3,  id: "3915511", name: "Joe Burrow",          team: "CIN", pos: "QB", jersey: "9",  gp: "15", passYds: "4,133", passTd: "36", rushYds: "146",  rushTd: "5",  rec: "-",   recYds: "-",     td: "41" },
      { rank: 4,  id: "3916387", name: "Lamar Jackson",       team: "BAL", pos: "QB", jersey: "8",  gp: "15", passYds: "3,540", passTd: "30", rushYds: "782",  rushTd: "7",  rec: "-",   recYds: "-",     td: "37" },
      { rank: 5,  id: "4362628", name: "Ja'Marr Chase",       team: "CIN", pos: "WR", jersey: "1",  gp: "15", passYds: "-",    passTd: "-",  rushYds: "14",   rushTd: "0",  rec: "103", recYds: "1,327", td: "9"  },
      { rank: 6,  id: "4430878", name: "Jaxon Smith-Njigba",  team: "SEA", pos: "WR", jersey: "11", gp: "15", passYds: "-",    passTd: "-",  rushYds: "24",   rushTd: "0",  rec: "98",  recYds: "1,290", td: "10" },
      { rank: 7,  id: "3139477", name: "Patrick Mahomes",     team: "KC",  pos: "QB", jersey: "15", gp: "15", passYds: "3,746", passTd: "26", rushYds: "284",  rushTd: "3",  rec: "-",   recYds: "-",     td: "29" },
      { rank: 8,  id: "3929630", name: "Saquon Barkley",      team: "PHI", pos: "RB", jersey: "26", gp: "15", passYds: "-",    passTd: "-",  rushYds: "1,490", rushTd: "14", rec: "38",  recYds: "312",   td: "16" },
      { rank: 9,  id: "4036378", name: "Jordan Love",         team: "GB",  pos: "QB", jersey: "10", gp: "15", passYds: "4,147", passTd: "31", rushYds: "81",   rushTd: "4",  rec: "-",   recYds: "-",     td: "35" },
      { rank: 10, id: "4374302", name: "Amon-Ra St. Brown",   team: "DET", pos: "WR", jersey: "14", gp: "15", passYds: "-",    passTd: "-",  rushYds: "18",   rushTd: "0",  rec: "99",  recYds: "1,210", td: "11" },
      { rank: 11, id: "4040715", name: "Jalen Hurts",         team: "PHI", pos: "QB", jersey: "1",  gp: "15", passYds: "3,280", passTd: "22", rushYds: "645",  rushTd: "13", rec: "-",   recYds: "-",     td: "35" },
      { rank: 12, id: "4262921", name: "Justin Jefferson",    team: "MIN", pos: "WR", jersey: "18", gp: "15", passYds: "-",    passTd: "-",  rushYds: "9",    rushTd: "0",  rec: "94",  recYds: "1,318", td: "9"  },
      { rank: 13, id: "4427366", name: "Bijan Robinson",      team: "ATL", pos: "RB", jersey: "7",  gp: "15", passYds: "-",    passTd: "-",  rushYds: "1,310", rushTd: "11", rec: "56",  recYds: "440",   td: "14" },
      { rank: 14, id: "4361741", name: "Brock Purdy",         team: "SF",  pos: "QB", jersey: "13", gp: "15", passYds: "3,742", passTd: "29", rushYds: "212",  rushTd: "3",  rec: "-",   recYds: "-",     td: "32" },
      { rank: 15, id: "4241389", name: "CeeDee Lamb",         team: "DAL", pos: "WR", jersey: "88", gp: "15", passYds: "-",    passTd: "-",  rushYds: "52",   rushTd: "0",  rec: "96",  recYds: "1,195", td: "8"  },
      { rank: 16, id: "3117251", name: "Christian McCaffrey", team: "SF",  pos: "RB", jersey: "23", gp: "15", passYds: "-",    passTd: "-",  rushYds: "1,288", rushTd: "13", rec: "59",  recYds: "498",   td: "16" },
      { rank: 17, id: "3046779", name: "Jared Goff",          team: "DET", pos: "QB", jersey: "16", gp: "15", passYds: "3,890", passTd: "31", rushYds: "42",   rushTd: "1",  rec: "-",   recYds: "-",     td: "32" },
      { rank: 18, id: "4432577", name: "C.J. Stroud",         team: "HOU", pos: "QB", jersey: "7",  gp: "15", passYds: "3,690", passTd: "27", rushYds: "168",  rushTd: "2",  rec: "-",   recYds: "-",     td: "29" },
      { rank: 19, id: "4426348", name: "Jayden Daniels",      team: "WSH", pos: "QB", jersey: "5",  gp: "15", passYds: "3,410", passTd: "25", rushYds: "740",  rushTd: "6",  rec: "-",   recYds: "-",     td: "31" },
      { rank: 20, id: "4685415", name: "Brock Bowers",        team: "LV",  pos: "TE", jersey: "89", gp: "15", passYds: "-",    passTd: "-",  rushYds: "11",   rushTd: "0",  rec: "97",  recYds: "1,084", td: "7"  }
    ]
  }
}
