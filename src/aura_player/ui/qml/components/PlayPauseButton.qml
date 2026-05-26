// PlayPauseButton.qml — Animated Play ↔ Pause icon morphing transition.
// SVG path points interpolate between the two states.

import QtQuick

Canvas {
    id: root
    width: 36
    height: 36

    property bool paused: true
    signal clicked()

    // Interpolation factor: 0 = play triangle, 1 = pause bars
    property real morphT: paused ? 0 : 1

    Behavior on morphT {
        NumberAnimation { duration: 220; easing.type: Easing.InOutCubic }
    }

    onMorphTChanged: requestPaint()
    onPausedChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.fillStyle = "#FFFFFF"

        var t = morphT

        // Play state: triangle pointing right
        // Pause state: two vertical rectangles

        // Left shape
        // Play: triangle left edge  → Pause: left bar
        var lx1 = lerp(8,   8,   t)   // top-left x
        var ly1 = lerp(6,   6,   t)   // top-left y
        var lx2 = lerp(28,  14,  t)   // tip / top-right x
        var ly2 = lerp(18,  6,   t)   // tip / top-right y
        var lx3 = lerp(8,   14,  t)   // bottom-right x
        var ly3 = lerp(30,  30,  t)   // bottom-right y
        var lx4 = lerp(8,   8,   t)   // bottom-left x
        var ly4 = lerp(30,  30,  t)   // bottom-left y

        ctx.beginPath()
        ctx.moveTo(lx1, ly1)
        ctx.lineTo(lx2, ly2)
        ctx.lineTo(lx3, ly3)
        ctx.lineTo(lx4, ly4)
        ctx.closePath()
        ctx.fill()

        // Right shape (invisible in play mode, morphs to right pause bar)
        if (t > 0.05) {
            var rx1 = lerp(28, 20,  t)
            var ry1 = lerp(18,  6,  t)
            var rx2 = lerp(28, 28,  t)
            var ry2 = lerp(18,  6,  t)
            var rx3 = lerp(8,  28,  t)
            var ry3 = lerp(30, 30,  t)
            var rx4 = lerp(8,  20,  t)
            var ry4 = lerp(30, 30,  t)
            ctx.globalAlpha = t
            ctx.beginPath()
            ctx.moveTo(rx1, ry1)
            ctx.lineTo(rx2, ry2)
            ctx.lineTo(rx3, ry3)
            ctx.lineTo(rx4, ry4)
            ctx.closePath()
            ctx.fill()
            ctx.globalAlpha = 1
        }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }

    function lerp(a, b, t) { return a + (b - a) * t }
}
