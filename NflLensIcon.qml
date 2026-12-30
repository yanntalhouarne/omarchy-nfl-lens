import QtQuick

// Custom crisp vector American football icon that scales cleanly in the bar and panel header.
Canvas {
  id: root
  property color iconColor: "#ffffff"
  property real strokeRatio: 0.082

  onIconColorChanged: requestPaint()
  onWidthChanged: requestPaint()
  onHeightChanged: requestPaint()

  onPaint: {
    var ctx = getContext("2d")
    ctx.reset()
    var w = width
    var h = height
    var s = Math.min(w, h)
    if (s <= 0) return

    var cx = w * 0.5
    var cy = h * 0.5
    var lw = Math.max(1.15, s * strokeRatio)
    var innerLw = Math.max(0.9, lw * 0.76)
    var r = (s * 0.5) - lw * 0.75

    ctx.strokeStyle = iconColor
    ctx.lineCap = "round"
    ctx.lineJoin = "round"

    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(-Math.PI / 5)

    // Prolate pointed football silhouette with generous interior room for crisp laces
    var rx = r * 1.08
    var ry = r * 1.04

    function traceBall() {
      ctx.beginPath()
      ctx.moveTo(-rx, 0)
      ctx.quadraticCurveTo(0, -ry, rx, 0)
      ctx.quadraticCurveTo(0, ry, -rx, 0)
      ctx.closePath()
    }

    ctx.lineWidth = lw
    traceBall()
    ctx.stroke()

    // Clip inner stripes and laces neatly inside the ball outline
    ctx.save()
    traceBall()
    ctx.clip()

    ctx.lineWidth = innerLw

    // Curved end-zone stripes near both tips
    var sx = rx * 0.60
    ctx.beginPath()
    ctx.moveTo(-sx, -ry)
    ctx.quadraticCurveTo(-sx + rx * 0.11, 0, -sx, ry)
    ctx.moveTo(sx, -ry)
    ctx.quadraticCurveTo(sx - rx * 0.11, 0, sx, ry)
    ctx.stroke()

    // Center stitch seam + distinctly spaced cross-laces
    var lx = rx * 0.36
    var laceHalf = ry * 0.17
    ctx.beginPath()
    ctx.moveTo(-lx, 0)
    ctx.lineTo(lx, 0)
    var positions = s >= 22 ? [-0.27, -0.09, 0.09, 0.27] : [-0.24, 0.0, 0.24]
    for (var i = 0; i < positions.length; i++) {
      var px = rx * positions[i]
      ctx.moveTo(px, -laceHalf)
      ctx.lineTo(px, laceHalf)
    }
    ctx.stroke()

    ctx.restore()
    ctx.restore()
  }
}
