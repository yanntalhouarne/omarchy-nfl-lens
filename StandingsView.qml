import QtQuick
import QtQuick.Layouts
import qs.Commons
import qs.Ui
import "NflModel.js" as Model

// AFC / NFC NFL Standings table with official team logos, #1 First-Round Bye badge,
// 1–7 Playoff cutoff divider, and highlighted rows for followed teams.
Item {
  id: root

  required property var strings
  property var standingsData: null
  property bool loading: false
  property string errorText: ""
  property var followedTeams: []
  property string logoDir: ""
  property int logosVersion: 0
  property var verifiedLogos: ({})
  property string conference: "AFC" // "AFC" | "NFC"

  property color fg: "#e8edf6"
  property color muted: "#7c89a1"
  property color accent: "#22d3ee"
  property color okCol: "#34d399"
  property color warnCol: "#fbbf24"
  property color critCol: "#f87171"
  property color cardBg: Qt.rgba(1, 1, 1, 0.04)
  property color cardBorder: Qt.rgba(1, 1, 1, 0.11)

  signal retryRequested()

  readonly property var rows: {
    if (!standingsData) return []
    return conference === "NFC" ? Model.toArray(standingsData.nfc) : Model.toArray(standingsData.afc)
  }
  readonly property string seasonLabel: String((standingsData && standingsData.season) || "")

  implicitHeight: mainCol.implicitHeight

  function _t(key) {
    return root.strings ? root.strings.t(key) : ""
  }

  function _isFollowed(abbr) {
    var arr = Model.toArray(root.followedTeams)
    var norm = Model.normalizeTeamCode(abbr)
    return arr.indexOf(norm) !== -1
  }

  function _streakColor(s) {
    var txt = String(s || "").trim().toUpperCase()
    if (txt.indexOf("W") === 0) return root.okCol
    if (txt.indexOf("L") === 0) return root.critCol
    if (txt.indexOf("T") === 0) return root.warnCol
    return root.muted
  }

  function _diffColor(d) {
    var txt = String(d || "").trim()
    if (txt.indexOf("+") === 0 && txt !== "+0") return root.okCol
    if (txt.indexOf("-") === 0 && txt !== "-0" && txt !== "-") return root.critCol
    return root.muted
  }

  Column {
    id: mainCol
    width: parent.width
    spacing: Style.space(6)

    // Section title + Conference selector
    RowLayout {
      width: parent.width
      spacing: Style.space(6)

      PlainText {
        Layout.fillWidth: true
        text: root._t("standings.section") + (root.seasonLabel ? (" · " + root.seasonLabel) : "")
        color: root.muted
        font.family: Style.font.family
        font.pixelSize: Math.max(9, Style.font.caption - 1)
        font.bold: true
      }

      // AFC / NFC switcher
      Row {
        spacing: Style.space(4)
        Repeater {
          model: [
            { id: "AFC", label: root._t("standings.afcShort") },
            { id: "NFC", label: root._t("standings.nfcShort") }
          ]
          delegate: Rectangle {
            required property var modelData
            readonly property bool active: root.conference === modelData.id
            radius: Style.space(4)
            color: active
              ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.20)
              : root.cardBg
            border.width: Style.spacing.hairline
            border.color: active ? root.accent : root.cardBorder
            implicitWidth: confLbl.implicitWidth + Style.space(14)
            implicitHeight: Style.space(22)

            PlainText {
              id: confLbl
              anchors.centerIn: parent
              text: modelData.label
              color: active ? root.fg : root.muted
              font.family: Style.font.family
              font.pixelSize: Math.max(9, Style.font.caption - 1)
              font.bold: active
            }

            MouseArea {
              anchors.fill: parent
              cursorShape: Qt.PointingHandCursor
              onClicked: root.conference = modelData.id
            }
          }
        }
      }
    }

    // Loading state
    Rectangle {
      visible: root.loading && root.rows.length === 0
      width: parent.width
      implicitHeight: Style.space(56)
      radius: Style.space(5)
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder

      PlainText {
        anchors.centerIn: parent
        text: root._t("standings.loading")
        color: root.muted
        font.family: Style.font.family
        font.pixelSize: Style.font.caption
      }
    }

    // Error / empty state
    Rectangle {
      visible: !root.loading && root.rows.length === 0
      width: parent.width
      implicitHeight: errRow.implicitHeight + Style.space(16)
      radius: Style.space(5)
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
          text: root.errorText || root._t("standings.empty")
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

    // Standings table container
    Rectangle {
      visible: root.rows.length > 0
      width: parent.width
      implicitHeight: tableCol.implicitHeight + Style.space(10)
      radius: Style.space(5)
      color: root.cardBg
      border.width: Style.spacing.hairline
      border.color: root.cardBorder

      Column {
        id: tableCol
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: Style.space(5)
        spacing: Style.space(3)

        // Table Header Row: # TEAM W L T PCT PF PA STRK DIFF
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

            PlainText { Layout.preferredWidth: Style.space(20); horizontalAlignment: Text.AlignHCenter; text: "#"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.fillWidth: true; text: root._t("standings.colTeam"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(22); horizontalAlignment: Text.AlignRight; text: "W"; color: root.fg; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(22); horizontalAlignment: Text.AlignRight; text: "L"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(18); horizontalAlignment: Text.AlignRight; text: "T"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(36); horizontalAlignment: Text.AlignRight; text: "PCT"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(30); horizontalAlignment: Text.AlignRight; text: "PF"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(30); horizontalAlignment: Text.AlignRight; text: "PA"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(34); horizontalAlignment: Text.AlignRight; text: "STRK"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
            PlainText { Layout.preferredWidth: Style.space(38); horizontalAlignment: Text.AlignRight; text: "DIFF"; color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
          }
        }

        // Scrollable 16-team list with #1 Bye & Playoff (1-7) cutoff divider
        Flickable {
          width: parent.width
          height: Math.min(Style.space(436), rowsCol.implicitHeight)
          contentWidth: width
          contentHeight: rowsCol.implicitHeight
          clip: true
          boundsBehavior: Flickable.StopAtBounds

          Column {
            id: rowsCol
            width: parent.width
            spacing: 1

            Repeater {
              model: root.rows
              delegate: Column {
                required property var modelData
                required property int index
                readonly property int seedNum: Number(modelData.seed) || (index + 1)
                readonly property bool isFollowed: root._isFollowed(modelData.abbr)
                readonly property bool isBye: seedNum === 1
                readonly property bool isPlayoff: seedNum >= 1 && seedNum <= 7
                width: rowsCol.width
                spacing: 0

                // Playoff cutoff divider line below #7 (above #8)
                RowLayout {
                  visible: seedNum === 8
                  width: parent.width
                  spacing: Style.space(6)
                  Rectangle { Layout.fillWidth: true; height: Style.spacing.hairline; color: Qt.rgba(root.okCol.r, root.okCol.g, root.okCol.b, 0.45); Layout.alignment: Qt.AlignVCenter }
                  PlainText {
                    text: root._t("standings.playoffCutoff")
                    color: root.okCol
                    font.family: Style.font.family
                    font.pixelSize: Math.max(7, Style.font.caption - 3)
                    font.bold: true
                  }
                  Rectangle { Layout.fillWidth: true; height: Style.spacing.hairline; color: Qt.rgba(root.okCol.r, root.okCol.g, root.okCol.b, 0.45); Layout.alignment: Qt.AlignVCenter }
                }

                Rectangle {
                  width: parent.width
                  implicitHeight: Style.space(26)
                  radius: Style.space(3)
                  color: isFollowed
                    ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.14)
                    : (index % 2 === 1 ? Qt.rgba(root.fg.r, root.fg.g, root.fg.b, 0.025) : "transparent")
                  border.width: isFollowed ? Style.spacing.hairline : 0
                  border.color: isFollowed ? Qt.rgba(root.accent.r, root.accent.g, root.accent.b, 0.55) : "transparent"

                  RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Style.space(6)
                    anchors.rightMargin: Style.space(6)
                    spacing: Style.space(4)

                    // Seed number badge (#1 Bye amber/gold, 2-7 Playoffs green)
                    Rectangle {
                      Layout.preferredWidth: Style.space(20)
                      Layout.preferredHeight: Style.space(18)
                      Layout.alignment: Qt.AlignVCenter
                      radius: Style.space(3)
                      color: isBye
                        ? Qt.rgba(root.warnCol.r, root.warnCol.g, root.warnCol.b, 0.20)
                        : (isPlayoff ? Qt.rgba(root.okCol.r, root.okCol.g, root.okCol.b, 0.14) : "transparent")
                      border.width: isBye ? Style.spacing.hairline : 0
                      border.color: isBye ? Qt.rgba(root.warnCol.r, root.warnCol.g, root.warnCol.b, 0.55) : "transparent"
                      PlainText {
                        anchors.centerIn: parent
                        text: String(seedNum)
                        color: isBye ? root.warnCol : (isPlayoff ? root.okCol : root.muted)
                        font.family: Style.font.family
                        font.pixelSize: Math.max(8, Style.font.caption - 2)
                        font.bold: isPlayoff
                      }
                    }

                    // Official Team Logo + Team Name + optional BYE pill on #1
                    RowLayout {
                      Layout.fillWidth: true
                      spacing: Style.space(5)
                      TeamBadge {
                        teamCode: String(modelData.abbr || "")
                        logoDir: root.logoDir
                        logosVersion: root.logosVersion
                        verifiedLogos: root.verifiedLogos
                        compact: true
                        selected: isFollowed
                        Layout.alignment: Qt.AlignVCenter
                      }
                      PlainText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: String(modelData.name || modelData.abbr || "")
                        color: isFollowed ? root.accent : root.fg
                        font.family: Style.font.family
                        font.pixelSize: Style.font.caption
                        font.bold: isFollowed || isPlayoff
                        Layout.alignment: Qt.AlignVCenter
                      }
                      Rectangle {
                        visible: isBye
                        radius: Style.space(2)
                        color: Qt.rgba(root.warnCol.r, root.warnCol.g, root.warnCol.b, 0.16)
                        border.width: Style.spacing.hairline
                        border.color: Qt.rgba(root.warnCol.r, root.warnCol.g, root.warnCol.b, 0.45)
                        implicitWidth: byeTxt.implicitWidth + Style.space(6)
                        implicitHeight: Style.space(14)
                        Layout.alignment: Qt.AlignVCenter
                        PlainText {
                          id: byeTxt
                          anchors.centerIn: parent
                          text: root._t("standings.byeShort")
                          color: root.warnCol
                          font.family: Style.font.family
                          font.pixelSize: Math.max(7, Style.font.caption - 3)
                          font.bold: true
                        }
                      }
                    }

                    PlainText { Layout.preferredWidth: Style.space(22); horizontalAlignment: Text.AlignRight; text: String(modelData.w || 0); color: root.fg; font.family: Style.font.family; font.pixelSize: Math.max(9, Style.font.caption - 1); font.bold: true }
                    PlainText { Layout.preferredWidth: Style.space(22); horizontalAlignment: Text.AlignRight; text: String(modelData.l || 0); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(9, Style.font.caption - 1) }
                    PlainText { Layout.preferredWidth: Style.space(18); horizontalAlignment: Text.AlignRight; text: String(modelData.t || 0); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(9, Style.font.caption - 1) }
                    PlainText { Layout.preferredWidth: Style.space(36); horizontalAlignment: Text.AlignRight; text: String(modelData.pct || ".000"); color: root.fg; font.family: Style.font.family; font.pixelSize: Math.max(9, Style.font.caption - 1) }
                    PlainText { Layout.preferredWidth: Style.space(30); horizontalAlignment: Text.AlignRight; text: String(modelData.pf || "0"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2) }
                    PlainText { Layout.preferredWidth: Style.space(30); horizontalAlignment: Text.AlignRight; text: String(modelData.pa || "0"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2) }
                    PlainText { Layout.preferredWidth: Style.space(34); horizontalAlignment: Text.AlignRight; text: String(modelData.streak || "-"); color: root._streakColor(modelData.streak); font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
                    PlainText { Layout.preferredWidth: Style.space(38); horizontalAlignment: Text.AlignRight; text: String(modelData.diff || "0"); color: root._diffColor(modelData.diff); font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); font.bold: true }
                  }
                }
              }
            }
          }
        }

        // Playoff & #1 Bye legend
        RowLayout {
          width: parent.width
          spacing: Style.space(10)

          Row {
            spacing: Style.space(4)
            Rectangle { width: Style.space(6); height: width; radius: width / 2; color: root.warnCol; anchors.verticalCenter: parent.verticalCenter }
            PlainText { text: root._t("standings.legendBye"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); anchors.verticalCenter: parent.verticalCenter }
          }
          Row {
            spacing: Style.space(4)
            Rectangle { width: Style.space(6); height: width; radius: width / 2; color: root.okCol; anchors.verticalCenter: parent.verticalCenter }
            PlainText { text: root._t("standings.legendPlayoffs"); color: root.muted; font.family: Style.font.family; font.pixelSize: Math.max(8, Style.font.caption - 2); anchors.verticalCenter: parent.verticalCenter }
          }
          Item { Layout.fillWidth: true }
        }
      }
    }
  }
}
