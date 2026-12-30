import QtQuick
import QtQuick.Layouts
import qs.Commons
import qs.Ui
import "NflModel.js" as Model

// In-panel NFL Player Box Score (Passing / Rushing / Receiving / Defense or pre-game Season Leaders)
// and side-by-side Team Stats + Quarter Linescore view.
Item {
  id: root

  required property var strings
  property string mode: "players" // "players" | "teams"
  property var statsData: null
  property bool loading: false
  property string errorText: ""
  property string logoDir: ""
  property int logosVersion: 0
  property var verifiedLogos: ({})
  property string defaultSide: "away" // "away" | "home"
  property string awayRecord: ""
  property string homeRecord: ""
  property bool hideRecords: false

  property color fg: "#e8edf6"
  property color muted: "#7c89a1"
  property color accent: "#22d3ee"
  property color okCol: "#34d399"
  property color critCol: "#f87171"
  property color cardBg: Qt.rgba(1, 1, 1, 0.04)
  property color cardBorder: Qt.rgba(1, 1, 1, 0.11)

  signal retryRequested()
  signal playerClicked(string athleteId, string playerName)

  property string selectedSide: defaultSide
  property string boxCategory: "passing" // "passing" | "rushing" | "receiving" | "defensive"
  onDefaultSideChanged: selectedSide = defaultSide

  readonly property var awaySide: (statsData && statsData.away) ? statsData.away : null
  readonly property var homeSide: (statsData && statsData.home) ? statsData.home : null
  readonly property string awayRecordText: hideRecords ? "" : Model.resolveTeamRecord(awaySide, { record: awayRecord }, null, statsData && statsData.state)
  readonly property string homeRecordText: hideRecords ? "" : Model.resolveTeamRecord(homeSide, { record: homeRecord }, null, statsData && statsData.state)
  readonly property var activeSide: selectedSide === "home" ? homeSide : awaySide
  readonly property bool hasBoxscore: Boolean(statsData && statsData.hasBoxscore)
  readonly property var activeBoxMap: (activeSide && activeSide.boxscore) ? activeSide.boxscore : ({})
  readonly property var activePlayers: Model.toArray(activeBoxMap[boxCategory])
  readonly property var awayLinescores: awaySide ? Model.toArray(awaySide.linescores) : []
  readonly property var homeLinescores: homeSide ? Model.toArray(homeSide.linescores) : []
  readonly property var teamStatsList: statsData ? Model.toArray(statsData.teamStats) : []
  readonly property int quarterCount: Math.max(awayLinescores.length, homeLinescores.length)

  readonly property var boxCols: {
    if (boxCategory === "rushing") {
      return [
        { key: "car", header: "CAR", width: 38, bold: false, hi: false },
        { key: "yds", header: "YDS", width: 44, bold: true,  hi: true },
        { key: "avg", header: "AVG", width: 38, bold: false, hi: false },
        { key: "td",  header: "TD",  width: 32, bold: true,  hi: false },
        { key: "lng", header: "LNG", width: 34, bold: false, hi: false }
      ]
    }
    if (boxCategory === "receiving") {
      return [
        { key: "rec",  header: "REC",  width: 36, bold: true,  hi: false },
        { key: "tgts", header: "TGTS", width: 38, bold: false, hi: false },
        { key: "yds",  header: "YDS",  width: 44, bold: true,  hi: true },
        { key: "avg",  header: "AVG",  width: 38, bold: false, hi: false },
        { key: "td",   header: "TD",   width: 32, bold: true,  hi: false },
        { key: "lng",  header: "LNG",  width: 34, bold: false, hi: false }
      ]
    }
    if (boxCategory === "defensive") {
      return [
        { key: "tot",   header: "TOT",  width: 36, bold: true,  hi: true },
        { key: "solo",  header: "SOLO", width: 38, bold: false, hi: false },
        { key: "sacks", header: "SACK", width: 38, bold: true,  hi: false },
        { key: "tfl",   header: "TFL",  width: 34, bold: false, hi: false },
        { key: "pd",    header: "PD",   width: 32, bold: false, hi: false },
        { key: "td",    header: "TD",   width: 30, bold: false, hi: false }
      ]
    }
    return [
      { key: "cAtt",  header: "C/ATT", width: 46, bold: false, hi: false },
      { key: "yds",   header: "YDS",   width: 38, bold: true,  hi: true },
      { key: "avg",   header: "AVG",   width: 34, bold: false, hi: false },
      { key: "td",    header: "TD",    width: 28, bold: true,  hi: false },
      { key: "ints",  header: "INT",   width: 28, bold: false, hi: false },
      { key: "sacks", header: "SACK",  width: 38, bold: false, hi: false },
      { key: "rtg",   header: "RTG",   width: 38, bold: true,  hi: false }
    ]
  }

  implicitHeight: bodyCol.implicitHeight

  function _t(key) {
    return root.strings ? root.strings.t(key) : ""
  }

  Column {
    id: bodyCol
    width: parent.width
    spacing: Style.space(6)

    // Loading state
    Rectangle {
      visible: root.loading && !root.statsData
      width: parent.width
      implicitHeight: Style.space(48)
      radius: Style.space(4)
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder

      PlainText {
        anchors.centerIn: parent
        text: root._t("stats.loading")
        color: root.muted
        font.family: Style.font.family
        font.pixelSize: Style.font.caption
      }
    }

    // Error / unavailable state
    Rectangle {
      visible: !root.loading && !root.statsData
      width: parent.width
      implicitHeight: errRow.implicitHeight + Style.space(14)
      radius: Style.space(4)
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder

      RowLayout {
        id: errRow
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.margins: Style.space(8)
        spacing: Style.space(6)

        PlainText {
          Layout.fillWidth: true
          wrapMode: Text.WordWrap
          text: root.errorText || root._t("stats.unavailable")
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
        }

        Button {
          text: root._t("action.refresh")
          fontSize: Math.max(8, Style.font.caption - 2)
          bordered: true
          horizontalPadding: Style.space(7)
          verticalPadding: Style.space(2)
          foreground: root.accent
          accent: root.accent
          onClicked: root.retryRequested()
        }
      }
    }

    // ==================== PLAYER STATS (BOX SCORE OR SEASON LEADERS) ====================
    Column {
      visible: Boolean(root.statsData) && root.mode === "players"
      width: parent.width
      spacing: Style.space(6)

      // Live / Post-game multi-category NFL Box Score
      Column {
        visible: root.hasBoxscore
        width: parent.width
        spacing: Style.space(5)

        // Away / Home team switcher strip
        RowLayout {
          width: parent.width
          spacing: Style.space(5)

          Repeater {
            model: [
              { side: "away", data: root.awaySide },
              { side: "home", data: root.homeSide }
            ]
            delegate: Rectangle {
              required property var modelData
              readonly property bool active: root.selectedSide === modelData.side
              readonly property string code: String((modelData.data && modelData.data.abbr) || "")
              readonly property string tname: String((modelData.data && modelData.data.name) || code)
              readonly property string recVal: modelData.side === "home" ? root.homeRecordText : root.awayRecordText
              readonly property int scoreVal: Number((modelData.data && modelData.data.score) || 0)

              Layout.fillWidth: true
              Layout.preferredWidth: 1
              implicitHeight: Style.space(28)
              radius: Style.space(4)
              color: active
                ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.16)
                : Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.04)
              border.width: Style.spacing.hairline
              border.color: active ? root.accent : root.cardBorder

              RowLayout {
                anchors.fill: parent
                anchors.leftMargin: Style.space(6)
                anchors.rightMargin: Style.space(8)
                spacing: Style.space(5)

                TeamBadge {
                  teamCode: code
                  logoDir: root.logoDir
                  logosVersion: root.logosVersion
                  verifiedLogos: root.verifiedLogos
                  compact: true
                  selected: active
                  Layout.alignment: Qt.AlignVCenter
                }
                PlainText {
                  elide: Text.ElideRight
                  Layout.maximumWidth: Style.space(130)
                  text: tname
                  color: active ? root.fg : root.muted
                  font.family: Style.font.family
                  font.pixelSize: Style.font.caption
                  font.bold: active
                  Layout.alignment: Qt.AlignVCenter
                }
                PlainText {
                  visible: recVal !== ""
                  text: "(" + recVal + ")"
                  color: active
                    ? Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.70)
                    : Qt.rgba(root.muted.r, root.muted.g, root.muted.b, 0.85)
                  font.family: Style.font.family
                  font.pixelSize: Math.max(8, Style.font.caption - 2)
                  Layout.alignment: Qt.AlignVCenter
                }
                Item { Layout.fillWidth: true }
                PlainText {
                  text: String(scoreVal)
                  color: active ? root.accent : root.muted
                  font.family: Style.font.family
                  font.pixelSize: Style.font.bodySmall
                  font.bold: true
                  Layout.alignment: Qt.AlignVCenter
                }
              }

              MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.selectedSide = modelData.side
              }
            }
          }
        }

        // NFL Category Sub-Tabs: Passing · Rushing · Receiving · Defense
        RowLayout {
          width: parent.width
          spacing: Style.space(4)

          Repeater {
            model: [
              { id: "passing",   label: root._t("stats.catPassing") },
              { id: "rushing",   label: root._t("stats.catRushing") },
              { id: "receiving", label: root._t("stats.catReceiving") },
              { id: "defensive", label: root._t("stats.catDefense") }
            ]
            delegate: Rectangle {
              required property var modelData
              readonly property bool active: root.boxCategory === modelData.id
              Layout.fillWidth: true
              Layout.preferredWidth: 1
              implicitHeight: Style.space(22)
              radius: Style.space(4)
              color: active
                ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.18)
                : Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03)
              border.width: Style.spacing.hairline
              border.color: active ? root.accent : root.cardBorder

              PlainText {
                anchors.centerIn: parent
                text: modelData.label
                color: active ? root.fg : root.muted
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: active
              }

              MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.boxCategory = modelData.id
              }
            }
          }
        }

        // Dynamic Box Score column header
        Rectangle {
          width: parent.width
          implicitHeight: Style.space(20)
          radius: Style.space(3)
          color: Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.06)

          RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Style.space(6)
            anchors.rightMargin: Style.space(6)
            spacing: Style.space(4)

            PlainText {
              Layout.fillWidth: true
              text: root._t("stats.colPlayer")
              color: root.muted
              font.family: Style.font.family
              font.pixelSize: Math.max(8, Style.font.caption - 2)
              font.bold: true
            }

            Repeater {
              model: root.boxCols
              delegate: PlainText {
                required property var modelData
                Layout.preferredWidth: Style.space(modelData.width)
                horizontalAlignment: Text.AlignRight
                text: modelData.header
                color: modelData.hi ? root.fg : root.muted
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: true
              }
            }
          }
        }

        // Empty category fallback
        PlainText {
          visible: root.activePlayers.length === 0
          width: parent.width
          padding: Style.space(10)
          horizontalAlignment: Text.AlignHCenter
          text: root._t("stats.unavailable")
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
        }

        // Scrollable player stat rows
        Flickable {
          visible: root.activePlayers.length > 0
          width: parent.width
          height: Math.min(Style.space(196), playersCol.implicitHeight)
          contentWidth: width
          contentHeight: playersCol.implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: playersCol
            width: parent.width
            spacing: 1

            Repeater {
              model: root.activePlayers
              delegate: Rectangle {
                id: pLine
                required property var modelData
                required property int index

                width: playersCol.width
                implicitHeight: Style.space(22)
                radius: Style.space(3)
                color: boxRowMouse.containsMouse
                  ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.12)
                  : (index % 2 === 1 ? Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03) : "transparent")

                MouseArea {
                  id: boxRowMouse
                  anchors.fill: parent
                  hoverEnabled: true
                  cursorShape: Qt.PointingHandCursor
                  onClicked: root.playerClicked(String(pLine.modelData.id || ""), String(pLine.modelData.fullName || pLine.modelData.name || ""))
                }

                RowLayout {
                  anchors.fill: parent
                  anchors.leftMargin: Style.space(6)
                  anchors.rightMargin: Style.space(6)
                  spacing: Style.space(4)

                  PlainText {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: String(pLine.modelData.name || "")
                    color: boxRowMouse.containsMouse ? root.accent : root.fg
                    font.family: Style.font.family
                    font.pixelSize: Math.max(9, Style.font.caption - 1)
                    font.bold: index === 0
                    Layout.alignment: Qt.AlignVCenter
                  }

                  Repeater {
                    model: root.boxCols
                    delegate: PlainText {
                      required property var modelData
                      Layout.preferredWidth: Style.space(modelData.width)
                      horizontalAlignment: Text.AlignRight
                      text: String((pLine.modelData && pLine.modelData[modelData.key]) || "-")
                      color: modelData.hi ? root.accent : (modelData.bold ? root.fg : root.muted)
                      font.family: Style.font.family
                      font.pixelSize: Math.max(9, Style.font.caption - 1)
                      font.bold: Boolean(modelData.bold)
                    }
                  }
                }
              }
            }
          }
        }
      }

      // Upcoming (pre-game) Season Leaders comparison when kickoff hasn't happened yet
      Column {
        visible: !root.hasBoxscore
        width: parent.width
        spacing: Style.space(6)

        RowLayout {
          width: parent.width
          spacing: Style.space(6)

          Repeater {
            model: [
              { data: root.awaySide, record: root.awayRecordText },
              { data: root.homeSide, record: root.homeRecordText }
            ]
            delegate: Rectangle {
              required property var modelData
              readonly property var sideData: modelData.data
              readonly property string recVal: String(modelData.record || "")
              readonly property var leaders: sideData ? Model.toArray(sideData.leaders) : []
              Layout.fillWidth: true
              Layout.preferredWidth: 1
              implicitHeight: ldrCol.implicitHeight + Style.space(12)
              radius: Style.space(4)
              color: Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03)
              border.width: Style.spacing.hairline
              border.color: root.cardBorder

              Column {
                id: ldrCol
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.margins: Style.space(6)
                spacing: Style.space(4)

                RowLayout {
                  width: parent.width
                  spacing: Style.space(5)
                  TeamBadge {
                    teamCode: String((sideData && sideData.abbr) || "")
                    logoDir: root.logoDir
                    logosVersion: root.logosVersion
                    verifiedLogos: root.verifiedLogos
                    compact: true
                    Layout.alignment: Qt.AlignVCenter
                  }
                  PlainText {
                    elide: Text.ElideRight
                    Layout.maximumWidth: Style.space(120)
                    text: String((sideData && sideData.name) || "")
                    color: root.fg
                    font.family: Style.font.family
                    font.pixelSize: Style.font.caption
                    font.bold: true
                    Layout.alignment: Qt.AlignVCenter
                  }
                  PlainText {
                    visible: recVal !== ""
                    text: "(" + recVal + ")"
                    color: root.muted
                    font.family: Style.font.family
                    font.pixelSize: Math.max(8, Style.font.caption - 2)
                    Layout.alignment: Qt.AlignVCenter
                  }
                  Item { Layout.fillWidth: true }
                  PlainText {
                    text: root._t("stats.leaders")
                    color: root.muted
                    font.family: Style.font.family
                    font.pixelSize: Math.max(8, Style.font.caption - 2)
                    Layout.alignment: Qt.AlignVCenter
                  }
                }

                Repeater {
                  model: leaders
                  delegate: Rectangle {
                    required property var modelData
                    width: ldrCol.width
                    implicitHeight: Style.space(20)
                    radius: Style.space(3)
                    color: ldrMouse.containsMouse ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.12) : "transparent"

                    MouseArea {
                      id: ldrMouse
                      anchors.fill: parent
                      hoverEnabled: true
                      cursorShape: Qt.PointingHandCursor
                      onClicked: root.playerClicked(String(modelData.id || ""), String(modelData.fullName || modelData.name || ""))
                    }

                    RowLayout {
                      anchors.fill: parent
                      anchors.leftMargin: Style.space(2)
                      anchors.rightMargin: Style.space(2)
                      spacing: Style.space(5)

                      Rectangle {
                        radius: Style.space(2)
                        color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.14)
                        implicitWidth: Style.space(34)
                        implicitHeight: Style.space(16)
                        PlainText {
                          anchors.centerIn: parent
                          text: String(modelData.category || "")
                          color: root.accent
                          font.family: Style.font.family
                          font.pixelSize: Math.max(7, Style.font.caption - 3)
                          font.bold: true
                        }
                      }
                      PlainText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: String(modelData.name || "")
                        color: ldrMouse.containsMouse ? root.accent : root.fg
                        font.family: Style.font.family
                        font.pixelSize: Math.max(9, Style.font.caption - 1)
                      }
                      PlainText {
                        elide: Text.ElideRight
                        Layout.maximumWidth: Style.space(128)
                        text: String(modelData.value || "")
                        color: root.fg
                        font.family: Style.font.family
                        font.pixelSize: Math.max(8, Style.font.caption - 2)
                        font.bold: true
                      }
                    }
                  }
                }
              }
            }
          }
        }

        PlainText {
          width: parent.width
          horizontalAlignment: Text.AlignHCenter
          text: root._t("stats.pregameHint")
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Math.max(8, Style.font.caption - 2)
        }
      }
    }

    // ==================== TEAM STATS (LINESCORE + HEAD-TO-HEAD COMPARISON) ====================
    Column {
      visible: Boolean(root.statsData) && root.mode === "teams"
      width: parent.width
      spacing: Style.space(6)

      // Quarter-by-quarter Linescore table (for live & finished games)
      Rectangle {
        visible: root.quarterCount > 0
        width: parent.width
        implicitHeight: lsCol.implicitHeight + Style.space(10)
        radius: Style.space(4)
        color: Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03)
        border.width: Style.spacing.hairline
        border.color: root.cardBorder

        Column {
          id: lsCol
          anchors.left: parent.left
          anchors.right: parent.right
          anchors.top: parent.top
          anchors.margins: Style.space(5)
          spacing: Style.space(3)

          RowLayout {
            width: parent.width
            spacing: Style.space(4)
            PlainText { Layout.fillWidth: true; text: root._t("stats.quarters"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            Repeater {
              model: root.quarterCount
              delegate: PlainText {
                required property int index
                Layout.preferredWidth: Style.space(26)
                horizontalAlignment: Text.AlignRight
                text: Model.quarterLabel(index)
                color: root.muted
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: true
              }
            }
            PlainText { Layout.preferredWidth: Style.space(30); horizontalAlignment: Text.AlignRight; text: "T"; color: root.accent; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
          }

          Repeater {
            model: [root.awaySide, root.homeSide]
            delegate: RowLayout {
              required property var modelData
              readonly property var qVals: modelData ? Model.toArray(modelData.linescores) : []
              width: lsCol.width
              spacing: Style.space(4)

              RowLayout {
                Layout.fillWidth: true
                spacing: Style.space(4)
                TeamBadge {
                  teamCode: String((modelData && modelData.abbr) || "")
                  logoDir: root.logoDir
                  logosVersion: root.logosVersion
                  verifiedLogos: root.verifiedLogos
                  compact: true
                  Layout.alignment: Qt.AlignVCenter
                }
                PlainText {
                  Layout.fillWidth: true
                  elide: Text.ElideRight
                  text: String((modelData && modelData.name) || "")
                  color: root.fg
                  font.family: Style.font.family
                  font.pixelSize: Math.max(9, Style.font.caption - 1)
                  font.bold: true
                  Layout.alignment: Qt.AlignVCenter
                }
              }

              Repeater {
                model: root.quarterCount
                delegate: PlainText {
                  required property int index
                  Layout.preferredWidth: Style.space(26)
                  horizontalAlignment: Text.AlignRight
                  text: index < qVals.length ? String(qVals[index]) : "-"
                  color: root.muted
                  font.family: Style.font.family
                  font.pixelSize: Math.max(9, Style.font.caption - 1)
                }
              }

              PlainText {
                Layout.preferredWidth: Style.space(30)
                horizontalAlignment: Text.AlignRight
                text: String((modelData && modelData.score) || 0)
                color: root.fg
                font.family: Style.font.family
                font.pixelSize: Style.font.caption
                font.bold: true
              }
            }
          }
        }
      }

      // Team Matchup header for side-by-side stat bars
      RowLayout {
        width: parent.width
        spacing: Style.space(6)

        TeamBadge {
          teamCode: String((root.awaySide && root.awaySide.abbr) || "")
          logoDir: root.logoDir
          logosVersion: root.logosVersion
          verifiedLogos: root.verifiedLogos
          compact: true
          Layout.alignment: Qt.AlignVCenter
        }
        PlainText {
          text: String((root.awaySide && root.awaySide.name) || "")
          color: root.fg
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
          font.bold: true
          Layout.alignment: Qt.AlignVCenter
        }
        PlainText {
          visible: root.awayRecordText !== ""
          text: "(" + root.awayRecordText + ")"
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Math.max(8, Style.font.caption - 2)
          Layout.alignment: Qt.AlignVCenter
        }
        Item { Layout.fillWidth: true }
        PlainText {
          text: root.hasBoxscore ? root._t("stats.gameComparison") : root._t("stats.seasonAvg")
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Math.max(8, Style.font.caption - 2)
          font.bold: true
          Layout.alignment: Qt.AlignVCenter
        }
        Item { Layout.fillWidth: true }
        PlainText {
          text: String((root.homeSide && root.homeSide.name) || "")
          color: root.fg
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
          font.bold: true
          Layout.alignment: Qt.AlignVCenter
        }
        PlainText {
          visible: root.homeRecordText !== ""
          text: "(" + root.homeRecordText + ")"
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Math.max(8, Style.font.caption - 2)
          Layout.alignment: Qt.AlignVCenter
        }
        TeamBadge {
          teamCode: String((root.homeSide && root.homeSide.abbr) || "")
          logoDir: root.logoDir
          logosVersion: root.logosVersion
          verifiedLogos: root.verifiedLogos
          compact: true
          Layout.alignment: Qt.AlignVCenter
        }
      }

      // Scrollable Team Stat comparison bars
      Flickable {
        visible: root.teamStatsList.length > 0
        width: parent.width
        height: Math.min(Style.space(226), tStatsCol.implicitHeight)
        contentWidth: width
        contentHeight: tStatsCol.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds

        Column {
          id: tStatsCol
          width: parent.width
          spacing: Style.space(5)

          Repeater {
            model: root.teamStatsList
            delegate: Column {
              required property var modelData
              readonly property string winner: Model.teamStatWinner(modelData.awayNum, modelData.homeNum, Boolean(modelData.lowerBetter))
              readonly property var share: Model.teamStatShare(modelData.awayNum, modelData.homeNum)
              readonly property bool hasBar: (Number(modelData.awayNum) || 0) > 0 || (Number(modelData.homeNum) || 0) > 0
              width: tStatsCol.width
              spacing: Style.space(2)

              RowLayout {
                width: parent.width
                spacing: Style.space(6)

                PlainText {
                  Layout.preferredWidth: Style.space(128)
                  text: String(modelData.awayDisplay || "-")
                  color: winner === "away" ? root.accent : (winner === "tie" ? root.fg : root.muted)
                  font.family: Style.font.family
                  font.pixelSize: Math.max(9, Style.font.caption - 1)
                  font.bold: winner === "away"
                }

                PlainText {
                  Layout.fillWidth: true
                  horizontalAlignment: Text.AlignHCenter
                  text: String(modelData.label || "")
                  color: root.muted
                  font.family: Style.font.family
                  font.pixelSize: Math.max(8, Style.font.caption - 2)
                  font.bold: true
                }

                PlainText {
                  Layout.preferredWidth: Style.space(128)
                  horizontalAlignment: Text.AlignRight
                  text: String(modelData.homeDisplay || "-")
                  color: winner === "home" ? root.accent : (winner === "tie" ? root.fg : root.muted)
                  font.family: Style.font.family
                  font.pixelSize: Math.max(9, Style.font.caption - 1)
                  font.bold: winner === "home"
                }
              }

              // Split proportional comparison bar
              Item {
                visible: hasBar
                width: parent.width
                height: Style.space(4)

                Rectangle {
                  anchors.left: parent.left
                  anchors.top: parent.top
                  anchors.bottom: parent.bottom
                  width: Math.max(4, Math.floor((parent.width - 2) * share.awayPct))
                  radius: 2
                  color: winner === "away"
                    ? root.accent
                    : Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.16)
                }

                Rectangle {
                  anchors.right: parent.right
                  anchors.top: parent.top
                  anchors.bottom: parent.bottom
                  width: Math.max(4, Math.floor((parent.width - 2) * share.homePct))
                  radius: 2
                  color: winner === "home"
                    ? root.accent
                    : Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.16)
                }
              }
            }
          }
        }
      }
    }
  }
}
