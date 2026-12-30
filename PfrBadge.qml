import QtQuick
import QtQuick.Layouts
import qs.Commons
import qs.Commons as Commons

// Clickable Pro-Football-Reference icon/button badge (zero remote images).
// compact: true  -> tiny crisp amber "PFR" emblem next to player rows & box scores
// compact: false -> full "PFR · Pro-Football-Reference ↗" pill button on player profile cards
Rectangle {
  id: root

  property bool compact: true
  property string label: "Pro-Football-Reference"
  property color themeAccent: Commons.Color.accent
  property color themeFg: Commons.Color.popups.text
  property color themeMuted: Commons.Color.muted

  signal clicked()

  readonly property color pfrAmber: "#b45309"
  readonly property color pfrHighlight: "#f59e0b"

  radius: compact ? Style.space(3) : Math.min(Style.cornerRadius > 0 ? Style.cornerRadius : Style.space(5), Style.space(6))
  implicitWidth: compact ? Style.space(26) : (fullRow.implicitWidth + Style.space(14))
  implicitHeight: compact ? Style.space(16) : Style.space(26)

  color: {
    if (compact) {
      return ma.containsMouse
        ? pfrAmber
        : Qt.rgba(pfrAmber.r, pfrAmber.g, pfrAmber.b, 0.25)
    }
    return ma.containsMouse
      ? Qt.rgba(pfrAmber.r, pfrAmber.g, pfrAmber.b, 0.30)
      : Qt.rgba(pfrAmber.r, pfrAmber.g, pfrAmber.b, 0.16)
  }
  border.width: Style.spacing.hairline
  border.color: ma.containsMouse
    ? pfrHighlight
    : Qt.rgba(pfrHighlight.r, pfrHighlight.g, pfrHighlight.b, compact ? 0.52 : 0.60)

  // Compact inline PFR icon
  PlainText {
    visible: root.compact
    anchors.centerIn: parent
    text: "PFR"
    color: ma.containsMouse ? "#ffffff" : root.pfrHighlight
    font.family: Style.font.family
    font.pixelSize: Math.max(8, Style.font.caption - 3)
    font.bold: true
  }

  // Full clickable Pro-Football-Reference button
  RowLayout {
    id: fullRow
    visible: !root.compact
    anchors.centerIn: parent
    spacing: Style.space(6)

    Rectangle {
      Layout.preferredWidth: Style.space(24)
      Layout.preferredHeight: Style.space(15)
      radius: Style.space(3)
      color: root.pfrAmber

      PlainText {
        anchors.centerIn: parent
        text: "PFR"
        color: "#ffffff"
        font.family: Style.font.family
        font.pixelSize: Math.max(7, Style.font.caption - 3)
        font.bold: true
      }
    }

    PlainText {
      text: root.label
      color: ma.containsMouse ? "#ffffff" : root.themeFg
      font.family: Style.font.family
      font.pixelSize: Math.max(9, Style.font.caption - 1)
      font.bold: true
    }

    PlainText {
      text: "󰏌"
      color: ma.containsMouse ? root.pfrHighlight : root.themeMuted
      font.family: Style.font.family
      font.pixelSize: Math.max(9, Style.font.caption - 1)
    }
  }

  MouseArea {
    id: ma
    anchors.fill: parent
    hoverEnabled: true
    cursorShape: Qt.PointingHandCursor
    onClicked: root.clicked()
  }
}
