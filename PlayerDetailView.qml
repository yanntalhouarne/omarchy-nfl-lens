import QtQuick
import QtQuick.Layouts
import qs.Commons
import qs.Commons as Commons
import qs.Ui
import "NflModel.js" as Model

// Dedicated in-panel NFL Player Detail page:
//   - Back button + Pro-Football-Reference link + Refresh
//   - Player identity & 6 position-adaptive headline stat tiles
//   - Season, Last Season, and Career stats table
//   - Last 10 Games game log with dynamic columns + L10 averages/totals footer
Item {
  id: root

  required property var strings
  property var player: null
  property bool loading: false
  property string errorText: ""

  property string logoDir: ""
  property int logosVersion: 0
  property var verifiedLogos: ({})

  property color fg: "#e8edf6"
  property color muted: "#7c89a1"
  property color accent: "#22d3ee"
  property color okCol: "#34d399"
  property color warnCol: "#fbbf24"
  property color critCol: "#f87171"
  property color cardBg: Qt.rgba(1, 1, 1, 0.04)
  property color cardBorder: Qt.rgba(1, 1, 1, 0.11)

  signal backRequested()
  signal refreshRequested(string athleteId)
  signal openWebRequested(string url, string label)

  readonly property var pl: player || ({})
  readonly property var schema: Model.getPlayerStatSchema(pl.statCategory)
  readonly property var seas: (pl && pl.season && pl.season.gp) ? pl.season : null
  readonly property var lastSeas: (pl && pl.lastSeason && pl.lastSeason.gp) ? pl.lastSeason : null
  readonly property var car: (pl && pl.career && pl.career.gp) ? pl.career : null
  readonly property var primaryStats: seas || lastSeas || car || ({})
  readonly property var gamesArr: Model.toArray(pl ? pl.last10Games : [])
  readonly property var l10Avg: Model.computeLast10Averages(gamesArr, pl.statCategory)

  implicitHeight: bodyCol.implicitHeight

  function _t(key) {
    return root.strings ? root.strings.t(key) : ""
  }

  function _radius() {
    var cr = Style.cornerRadius
    if (cr <= 0) return Style.space(4)
    return Math.min(cr, Style.space(8))
  }

  function _fmtGameDate(epochSec) {
    var ep = Number(epochSec) || 0
    if (ep <= 0) return "-"
    var d = new Date(ep * 1000)
    return Qt.locale(Commons.I18n.formatLocale).toString(d, "MMM d")
  }

  Column {
    id: bodyCol
    width: parent.width
    spacing: Style.space(8)

    // ==================== TOP NAVIGATION BAR ====================
    RowLayout {
      width: parent.width
      spacing: Style.space(6)

      Button {
        text: root._t("action.back")
        iconText: Commons.I18n.rightToLeft ? "󰁔" : "󰁍"
        fontSize: Math.max(9, Style.font.caption - 1)
        iconSize: Math.max(10, Style.font.caption)
        bordered: true
        horizontalPadding: Style.space(8)
        verticalPadding: Style.space(3)
        foreground: root.accent
        accent: root.accent
        onClicked: root.backRequested()
      }

      Item { Layout.fillWidth: true }

      PfrBadge {
        visible: Boolean(root.pl.pfrUrl)
        compact: false
        label: root._t("players.pfr")
        themeAccent: root.accent
        themeFg: root.fg
        themeMuted: root.muted
        Layout.alignment: Qt.AlignVCenter
        onClicked: root.openWebRequested(String(root.pl.pfrUrl || ""), String(root.pl.name || "Pro-Football-Reference"))
      }

      Button {
        text: ""
        iconText: "󰑐"
        iconSize: Style.font.caption
        bordered: true
        horizontalPadding: Style.space(5)
        verticalPadding: Style.space(3)
        tooltipText: Model.neutralizeMarkup(root._t("action.refresh"))
        foreground: root.loading ? root.accent : root.muted
        accent: root.accent
        onClicked: if (root.pl.id) root.refreshRequested(String(root.pl.id))
      }
    }

    // Error Banner
    Rectangle {
      visible: root.errorText.length > 0
      width: parent.width
      radius: root._radius()
      color: Qt.rgba(root.critCol.r, root.critCol.g, root.critCol.b, 0.14)
      border.width: Style.spacing.hairline
      border.color: Qt.rgba(root.critCol.r, root.critCol.g, root.critCol.b, 0.45)
      implicitHeight: dErrTxt.implicitHeight + Style.space(12)

      PlainText {
        id: dErrTxt
        anchors.fill: parent
        anchors.margins: Style.space(6)
        text: root.errorText
        color: root.critCol
        font.family: Style.font.family
        font.pixelSize: Style.font.caption
        wrapMode: Text.WordWrap
      }
    }

    // ==================== PLAYER PROFILE & SPLITS CARD ====================
    Rectangle {
      width: parent.width
      radius: root._radius()
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder
      implicitHeight: profileCol.implicitHeight + Style.space(18)

      Column {
        id: profileCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Style.space(9)
        spacing: Style.space(8)

        // Player Identity Header
        RowLayout {
          width: parent.width
          spacing: Style.space(9)

          TeamBadge {
            teamCode: String(root.pl.team || "NFL")
            logoDir: root.logoDir
            logosVersion: root.logosVersion
            verifiedLogos: root.verifiedLogos
            compact: false
            Layout.alignment: Qt.AlignVCenter
          }

          Column {
            Layout.fillWidth: true
            spacing: Style.space(2)

            PlainText {
              width: parent.width
              elide: Text.ElideRight
              text: String(root.pl.name || "")
              color: root.fg
              font.family: Style.font.family
              font.pixelSize: Style.font.body + 3
              font.bold: true
            }

            PlainText {
              width: parent.width
              elide: Text.ElideRight
              text: {
                var bits = []
                if (root.pl.teamName) bits.push(String(root.pl.teamName))
                else if (root.pl.team) bits.push(String(root.pl.team))
                if (root.pl.jersey) bits.push("#" + String(root.pl.jersey))
                if (root.pl.pos) bits.push(String(root.pl.pos))
                if (root.pl.height) bits.push(String(root.pl.height))
                if (root.pl.weight) bits.push(String(root.pl.weight))
                if (Number(root.pl.age) > 0) bits.push(root._t("players.age").arg(root.pl.age))
                return bits.join(" · ")
              }
              color: root.muted
              font.family: Style.font.family
              font.pixelSize: Style.font.caption
            }
          }
        }

        // 6 Position-Adaptive Headline Stat Tiles
        RowLayout {
          width: parent.width
          spacing: Style.space(6)

          Repeater {
            model: root.schema.tiles

            delegate: Rectangle {
              required property var modelData
              Layout.fillWidth: true
              Layout.preferredWidth: 1
              implicitHeight: Style.space(44)
              radius: Style.space(5)
              color: modelData.hi
                ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.12)
                : Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.045)
              border.width: Style.spacing.hairline
              border.color: modelData.hi
                ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.45)
                : root.cardBorder

              Column {
                anchors.centerIn: parent
                spacing: 1

                PlainText {
                  anchors.horizontalCenter: parent.horizontalCenter
                  text: String((root.primaryStats && root.primaryStats[modelData.key]) || "-")
                  color: modelData.hi ? root.accent : root.fg
                  font.family: Style.font.family
                  font.pixelSize: Style.font.body + 2
                  font.bold: true
                }

                PlainText {
                  anchors.horizontalCenter: parent.horizontalCenter
                  text: modelData.label
                  color: root.muted
                  font.family: Style.font.family
                  font.pixelSize: Math.max(8, Style.font.caption - 2)
                  font.bold: true
                }
              }
            }
          }
        }

        // Season / Last Season / Career Table
        Rectangle {
          visible: Boolean(root.seas || root.lastSeas || root.car)
          width: parent.width
          radius: Style.space(5)
          color: Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03)
          border.width: Style.spacing.hairline
          border.color: root.cardBorder
          implicitHeight: avgTbl.implicitHeight + Style.space(12)

          Column {
            id: avgTbl
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: Style.space(6)
            spacing: Style.space(4)

            RowLayout {
              width: parent.width
              spacing: Style.space(2)

              PlainText {
                Layout.preferredWidth: Style.space(114)
                text: root._t("players.colSplit")
                color: root.muted
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: true
              }

              Repeater {
                model: root.schema.splitCols
                delegate: PlainText {
                  required property var modelData
                  Layout.fillWidth: true
                  Layout.preferredWidth: 1
                  horizontalAlignment: Text.AlignRight
                  text: modelData.header
                  color: modelData.hi ? root.accent : root.muted
                  font.family: Style.font.family
                  font.pixelSize: Math.max(8, Style.font.caption - 2)
                  font.bold: true
                }
              }
            }

            Rectangle { width: parent.width; height: Style.spacing.hairline; color: root.cardBorder }

            Repeater {
              model: {
                var rows = []
                if (root.seas) rows.push({ name: root._t("players.seasonSplit"), yearTag: Model.shortSeasonTag(root.seas.season), data: root.seas, tier: "primary" })
                if (root.lastSeas) rows.push({ name: root._t("players.lastSeasonSplit"), yearTag: Model.shortSeasonTag(root.lastSeas.season), data: root.lastSeas, tier: root.seas ? "secondary" : "primary" })
                if (root.car) rows.push({ name: root._t("players.careerSplit"), yearTag: "", data: root.car, tier: (!root.seas && !root.lastSeas) ? "primary" : "muted" })
                return rows
              }

              delegate: RowLayout {
                id: detSplitRow
                required property var modelData
                readonly property var d: modelData.data
                readonly property bool isPrimary: modelData.tier === "primary"
                readonly property bool isSecondary: modelData.tier === "secondary"
                readonly property color rowCol: isPrimary ? root.fg : (isSecondary ? Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.86) : root.muted)
                width: avgTbl.width
                spacing: Style.space(2)

                Row {
                  Layout.preferredWidth: Style.space(114)
                  spacing: Style.space(4)
                  clip: true

                  PlainText {
                    text: detSplitRow.modelData.name
                    color: detSplitRow.isPrimary ? root.accent : (detSplitRow.isSecondary ? root.fg : root.muted)
                    font.family: Style.font.family
                    font.pixelSize: Style.font.caption
                    font.bold: detSplitRow.isPrimary
                    anchors.verticalCenter: parent.verticalCenter
                  }
                  PlainText {
                    visible: Boolean(detSplitRow.modelData.yearTag)
                    text: detSplitRow.modelData.yearTag
                    color: Qt.rgba(root.muted.r, root.muted.g, root.muted.b, 0.85)
                    font.family: Style.font.family
                    font.pixelSize: Math.max(8, Style.font.caption - 2)
                    anchors.verticalCenter: parent.verticalCenter
                  }
                }

                Repeater {
                  model: root.schema.splitCols
                  delegate: PlainText {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    horizontalAlignment: Text.AlignRight
                    text: String((detSplitRow.d && detSplitRow.d[modelData.key]) || "-")
                    color: (detSplitRow.isPrimary && modelData.hi) ? root.accent : detSplitRow.rowCol
                    font.family: Style.font.family
                    font.pixelSize: Style.font.caption
                    font.bold: detSplitRow.isPrimary && Boolean(modelData.bold)
                  }
                }
              }
            }
          }
        }
      }
    }

    // ==================== LAST 10 GAMES TABLE CARD ====================
    Rectangle {
      width: parent.width
      radius: root._radius()
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder
      implicitHeight: glCardCol.implicitHeight + Style.space(16)

      Column {
        id: glCardCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Style.space(8)
        spacing: Style.space(5)

        // Section Header
        RowLayout {
          width: parent.width
          spacing: Style.space(6)

          PlainText {
            text: "󰋚"
            color: root.accent
            font.family: Style.font.family
            font.pixelSize: Style.font.caption
          }

          PlainText {
            text: root._t("players.last10Title")
            color: root.fg
            font.family: Style.font.family
            font.pixelSize: Style.font.caption
            font.bold: true
          }

          Rectangle {
            visible: Boolean(root.l10Avg && (root.l10Avg.wins + root.l10Avg.losses + root.l10Avg.ties) > 0)
            radius: Style.space(3)
            color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.14)
            border.width: Style.spacing.hairline
            border.color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.42)
            implicitWidth: wlBadgeTxt.implicitWidth + Style.space(10)
            implicitHeight: Style.space(17)

            PlainText {
              id: wlBadgeTxt
              anchors.centerIn: parent
              text: {
                if (!root.l10Avg) return ""
                var base = String(root.l10Avg.wins) + "-" + String(root.l10Avg.losses)
                return root.l10Avg.ties > 0 ? (base + "-" + String(root.l10Avg.ties)) : base
              }
              color: root.accent
              font.family: Style.font.family
              font.pixelSize: Math.max(8, Style.font.caption - 2)
              font.bold: true
            }
          }

          Item { Layout.fillWidth: true }

          PlainText {
            visible: Boolean(root.l10Avg && root.l10Avg.summary)
            text: root.l10Avg ? String(root.l10Avg.summary || "") : ""
            color: root.muted
            font.family: Style.font.family
            font.pixelSize: Math.max(9, Style.font.caption - 1)
          }
        }

        // Empty State
        PlainText {
          visible: root.gamesArr.length === 0
          width: parent.width
          padding: Style.space(12)
          horizontalAlignment: Text.AlignHCenter
          text: root.loading ? root._t("players.loading") : root._t("players.noRecentGames")
          color: root.muted
          font.family: Style.font.family
          font.pixelSize: Style.font.caption
        }

        // Dynamic Column Header Row
        Rectangle {
          visible: root.gamesArr.length > 0
          width: parent.width
          implicitHeight: Style.space(20)
          radius: Style.space(3)
          color: Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.06)

          RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Style.space(6)
            anchors.rightMargin: Style.space(6)
            spacing: Style.space(4)

            PlainText { Layout.preferredWidth: Style.space(44); text: root._t("players.colDate"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(48); text: root._t("players.colOpp"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.fillWidth: true; text: root._t("players.colRes"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }

            Repeater {
              model: root.schema.gameCols
              delegate: PlainText {
                required property var modelData
                Layout.preferredWidth: Style.space(modelData.width)
                horizontalAlignment: Text.AlignRight
                text: modelData.header
                color: modelData.hi ? root.accent : (modelData.bold ? root.fg : root.muted)
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: true
              }
            }
          }
        }

        // Last 10 Game Rows
        Flickable {
          visible: root.gamesArr.length > 0
          width: parent.width
          height: Math.min(Style.space(236), glRowsCol.implicitHeight)
          contentWidth: width
          contentHeight: glRowsCol.implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: glRowsCol
            width: parent.width
            spacing: 1

            Repeater {
              model: root.gamesArr

              delegate: Rectangle {
                id: gLogRow
                required property var modelData
                required property int index
                readonly property string res: String(modelData.result || "")
                readonly property bool isWin: res === "W"
                readonly property bool isLoss: res === "L"
                readonly property bool isTie: res === "T"

                width: glRowsCol.width
                implicitHeight: Style.space(22)
                radius: Style.space(3)
                color: index % 2 === 1 ? Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.03) : "transparent"

                RowLayout {
                  anchors.fill: parent
                  anchors.leftMargin: Style.space(6)
                  anchors.rightMargin: Style.space(6)
                  spacing: Style.space(4)

                  PlainText {
                    Layout.preferredWidth: Style.space(44)
                    elide: Text.ElideRight
                    text: root._fmtGameDate(gLogRow.modelData.epochSec)
                    color: root.muted
                    font.family: Style.font.family
                    font.pixelSize: Math.max(8, Style.font.caption - 2)
                  }

                  Row {
                    Layout.preferredWidth: Style.space(48)
                    spacing: Style.space(3)
                    clip: true

                    PlainText {
                      text: String(gLogRow.modelData.atVs || "vs")
                      color: Qt.rgba(root.muted.r, root.muted.g, root.muted.b, 0.80)
                      font.family: Style.font.family
                      font.pixelSize: Math.max(8, Style.font.caption - 2)
                      anchors.verticalCenter: parent.verticalCenter
                    }
                    PlainText {
                      text: String(gLogRow.modelData.opponent || "-")
                      color: root.fg
                      font.family: Style.font.family
                      font.pixelSize: Math.max(9, Style.font.caption - 1)
                      font.bold: true
                      anchors.verticalCenter: parent.verticalCenter
                    }
                  }

                  Row {
                    Layout.fillWidth: true
                    spacing: Style.space(4)
                    clip: true

                    Rectangle {
                      visible: gLogRow.isWin || gLogRow.isLoss || gLogRow.isTie
                      radius: Style.space(2)
                      width: Style.space(15)
                      height: Style.space(15)
                      anchors.verticalCenter: parent.verticalCenter
                      color: gLogRow.isWin
                        ? Qt.rgba(root.okCol.r, root.okCol.g, root.okCol.b, 0.18)
                        : (gLogRow.isTie
                          ? Qt.rgba(root.warnCol.r, root.warnCol.g, root.warnCol.b, 0.18)
                          : Qt.rgba(root.critCol.r, root.critCol.g, root.critCol.b, 0.18))
                      border.width: Style.spacing.hairline
                      border.color: gLogRow.isWin ? root.okCol : (gLogRow.isTie ? root.warnCol : root.critCol)

                      PlainText {
                        anchors.centerIn: parent
                        text: gLogRow.res
                        color: gLogRow.isWin ? root.okCol : (gLogRow.isTie ? root.warnCol : root.critCol)
                        font.family: Style.font.family
                        font.pixelSize: Math.max(7, Style.font.caption - 3)
                        font.bold: true
                      }
                    }

                    PlainText {
                      text: String(gLogRow.modelData.score || "")
                      color: root.muted
                      font.family: Style.font.family
                      font.pixelSize: Math.max(8, Style.font.caption - 2)
                      anchors.verticalCenter: parent.verticalCenter
                    }
                  }

                  Repeater {
                    model: root.schema.gameCols
                    delegate: PlainText {
                      required property var modelData
                      Layout.preferredWidth: Style.space(modelData.width)
                      horizontalAlignment: Text.AlignRight
                      text: String((gLogRow.modelData && gLogRow.modelData[modelData.key]) || "-")
                      color: modelData.hi ? root.fg : (modelData.bold ? root.fg : root.muted)
                      font.family: Style.font.family
                      font.pixelSize: Math.max(8, Style.font.caption - 2)
                      font.bold: Boolean(modelData.bold)
                    }
                  }
                }
              }
            }
          }
        }

        // Last 10 Games Averages / Totals Footer Row
        Rectangle {
          visible: Boolean(root.l10Avg)
          width: parent.width
          implicitHeight: Style.space(22)
          radius: Style.space(3)
          color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.08)
          border.width: Style.spacing.hairline
          border.color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.25)

          RowLayout {
            anchors.fill: parent
            anchors.leftMargin: Style.space(6)
            anchors.rightMargin: Style.space(6)
            spacing: Style.space(4)

            PlainText {
              Layout.fillWidth: true
              text: root._t("players.last10Avg")
              color: root.accent
              font.family: Style.font.family
              font.pixelSize: Math.max(9, Style.font.caption - 1)
              font.bold: true
            }

            Repeater {
              model: root.schema.gameCols
              delegate: PlainText {
                required property var modelData
                Layout.preferredWidth: Style.space(modelData.width)
                horizontalAlignment: Text.AlignRight
                text: (root.l10Avg && root.l10Avg.cols && root.l10Avg.cols[modelData.key]) ? String(root.l10Avg.cols[modelData.key]) : "-"
                color: modelData.hi ? root.accent : (modelData.bold ? root.fg : root.muted)
                font.family: Style.font.family
                font.pixelSize: Math.max(8, Style.font.caption - 2)
                font.bold: Boolean(modelData.hi || modelData.bold)
              }
            }
          }
        }
      }
    }
  }
}
