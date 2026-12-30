# NFLLens

Follow your favorite NFL teams directly from the [Omarchy](https://omarchy.org) top bar — official NFL team logos, live scores, upcoming schedules, past games with 1-click YouTube highlights, inline streaming logos (**NFL+**, **NFL Sunday Ticket**, **YouTube TV**, **Prime Video**, **Peacock**, **Paramount+**, **ESPN**, **FOX**, **CBS**, **NBC**, **ABC**, **NFL Network**, **Netflix**, **Hulu + Live TV**, **Fubo**, **Sling TV**, **DAZN**, and local broadcasts), and 1-click streaming links.

![NFLLens preview](preview.png)

## Features

- **Follow 1 or multiple NFL teams (up to 8):** Pick any teams from the AFC and NFC with **official NFL team logos** cached locally (`Teams & Services` drawer, with a `← Back` button and always-visible tabs).
- **Live & Upcoming Games (`Games` tab):** Shows team logos, live scores, quarter/clock, local kickoff dates and times, venue, and **inline vector logos** of the streaming/TV services carrying each game.
- **Watch launcher & team records:** Clicking any game reveals each team's W–L(–T) record (including upcoming games, live games, and historical records on past games) and expands a **Watch Service Picker** covering **NFL+**, **NFL Sunday Ticket**, **YouTube TV**, **Prime Video**, **Peacock**, **Paramount+**, **ESPN** (direct game link), **FOX**, **CBS**, **NBC**, **ABC**, **NFL Network**, **Netflix**, **Hulu + Live TV**, **Fubo**, **Sling TV**, and **DAZN**.
- **In-panel Player Box Score & Team Stats:** Every expanded game includes **Player Stats (`Box Score`)** with **`Passing`**, **`Rushing`**, **`Receiving`**, and **`Defense`** category sub-tabs plus **Team Stats** right inside the panel — view quarter-by-quarter linescores (`Q1`–`Q4`/`OT`/`T`) and head-to-head team comparison bars (`Total Yards`, `Passing Yards`, `Rushing Yards`, `1st Downs`, `3rd Down Eff`, `4th Down Eff`, `Yards / Play`, `Turnovers`, `Penalties`, `Time of Possession`), or season leaders (`PASS`, `RUSH`, `REC`, `TACK`) & team averages before kickoff.
- **Star your subscriptions (`My Streaming Services`):** Toggle which streaming services you already pay for so they are highlighted on every game row and sorted first in the watch picker.
- **Past Games (`Past` tab) & 1-Click YouTube Highlights:** Browse recent completed games with W/L/T badges, an inline red **`▶ Highlights`** button next to every game (opens YouTube full-game highlights), and expandable **NFL+ Replay** & **ESPN Box Score** links.
- **1-Click Hide Scores (Spoiler-Free Mode):** Toggle **`Hide Scores`** right on the main window (or press `H`) to hide live and final scores, W/L/T badges, team records, bar-pill scores, tooltips, and box scores/team stats until you explicitly click **`Reveal`** on a single game — while still launching streams spoiler-free.
- **This Week Around the NFL (`League` tab):** Browse the current NFL slate with live scores, broadcast logos, and click-to-watch launching.
- **AFC & NFC Standings (`Standings` tab):** Full AFC and NFC conference tables with official team logos, `W`, `L`, `T`, `PCT`, `PF`, `PA`, color-coded `STRK` & `DIFF`, `#1` First-Round Bye and `1–7` Playoff cutoff line, and automatic row highlighting for your followed teams.
- **Player Lookup, League Top 5 / Top 20 & Full Player Detail Page (`Players` tab):** Displays the **Top 5 NFL players** ranked by **Yahoo Fantasy Football** season ranking (`#1`–`#5`, expandable to **Top 20**, with offseason last-season and ESPN passing-leader fallbacks), plus instant autocomplete search (or click any player in a game Box Score / Leaders list) to inspect **Season**, **Last Season**, and **Career** stats adapted cleanly to each position (`QB`, `RB`, `WR`/`TE`, `DEF`, `K`, `P`). Click the player card to open a dedicated **Player Detail** page showing Season, Last Season, and Career splits alongside their **Last 10 Games** game log (with W–L–T record and L10 averages/totals) and a 1-click **Pro-Football-Reference** link.
- **Compact Icon or Live Pill in the Bar:** Toggle inline between a minimal football icon (tinted orange during live games) and a live score / next matchup pill.
- **Zero API keys required & 7 built-in languages:** English, Danish, German, Spanish, French, Japanese, and Brazilian Portuguese.

## Security & Privacy

- **Fixed HTTPS read-only data sources:** Fetches public NFL data strictly from `https://site.api.espn.com`, `https://site.web.api.espn.com`, `https://pub-api-ro.fantasysports.yahoo.com`, and `https://www.pro-football-reference.com/short/inc/players_search_list.csv` (refuses HTTP, redirects, and arbitrary hosts; enforces strict system CA TLS verification, wall-clock socket deadlines, and bounded response/gzip-decompression caps).
- **Strict watch URL allowlist:** Clicking any streaming, highlights, or Pro-Football-Reference button only launches verified `https://` official domains (`nfl.com`, `pro-football-reference.com`, `youtube.com`, `tv.youtube.com`, `peacocktv.com`, `peacocktv.app.link`, `paramountplus.com`, `amazon.com`, `primevideo.com`, `espn.com`, `espn.smart.link`, `foxsports.com`, `cbssports.com`, `abc.com`, `nbc.com`, `nbcsports.com`, `netflix.com`, `hulu.com`, `fubo.tv`, `watch.sling.com`, `dazn.com`).
- **Local verified logo cache:** Team PNG logos are fetched once from a fixed 32-team table on `https://a.espncdn.com`, verified against PNG magic bytes, `IHDR` pixel dimensions (`<= 1024×1024`), and a 256 KiB size cap both on download and on cached-file scan (invalid/oversized legacy files are pruned and excluded from the helper's `verifiedLogos` allowlist, and `TeamBadge.qml` refuses to load any unverified path), bounded by wall-clock socket/batch deadlines and explicit QML `sourceSize` limits, cached privately (`0600`) in `~/.cache/omarchy/nfl-lens/logos/`, and fall back automatically to local color-coded badges when offline. Streaming service icons are drawn locally with QML `Canvas`, and every text sink uses `PlainText` with markup neutralization on tooltips.
- **Private atomic local storage:** Followed teams and streaming preferences are stored atomically (`0600`) in `~/.config/omarchy/nfl-lens/config.json`.

## Installation & Removal

Install from the Omarchy Plugin Marketplace (or place the plugin directory in `~/.config/omarchy/plugins/io.github.yanntalhouarne.nfl-lens`) and add it to your Omarchy bar:

```bash
omarchy plugin install io.github.yanntalhouarne.nfl-lens
omarchy bar put io.github.yanntalhouarne.nfl-lens --section right
```

To remove NFLLens, uninstall via Omarchy and optionally remove its local preferences and cached team logos (`~/.config/omarchy/nfl-lens` and `~/.cache/omarchy/nfl-lens`):

```bash
omarchy bar remove io.github.yanntalhouarne.nfl-lens
omarchy plugin remove io.github.yanntalhouarne.nfl-lens
```

## Dependencies

- **Python 3** (standard library only — zero third-party Python packages required)
- **`xdg-open`** (standard on Omarchy; opens verified streaming and highlight links in your default browser)
- **`notify-send`** (optional; used only if `desktopNotifications` is enabled)

## Configuration

| Setting | Default | Description |
| --- | --- | --- |
| `barDisplay` | `icon` | `icon` (compact football icon) or `pill` (live score / next game). Toggleable inside the header. |
| `refreshIntervalSec` | `60` | Poll interval in seconds (`30`–`900`). |
| `spoilerFree` | `false` | Hide live & final scores, W/L/T badges, bar-pill scores, and box scores until explicitly revealed. Toggleable directly on the main window (`Hide Scores` button or `H`). |
| `desktopNotifications` | `false` | Send a desktop notification when a followed team kicks off live. |

## License

MIT — see [LICENSE](LICENSE).
