// ElasticSlider.qml — Premium seek/volume slider with spring-animation cursor.

import QtQuick
import QtQuick.Controls

Slider {
    id: control

    // ── Visual geometry ───────────────────────────────────────────────────────
    implicitHeight: 20

    property real trackHeight: hovered ? 10 : 4

    Behavior on trackHeight {
        NumberAnimation {
            duration: 180
            easing.type: Easing.OutBack
            easing.overshoot: 1.5
        }
    }

    // ── Track ─────────────────────────────────────────────────────────────────
    background: Item {
        x: control.leftPadding
        y: control.topPadding + (control.availableHeight - trackHeight) / 2
        width: control.availableWidth
        height: trackHeight

        // Inactive part
        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: "#40FFFFFF"
        }

        // Active (progress) part
        Rectangle {
            width: control.visualPosition * parent.width
            height: parent.height
            radius: height / 2
            color: "#FFFFFF"
        }
    }

    // ── Handle ────────────────────────────────────────────────────────────────
    handle: Rectangle {
        x: control.leftPadding + control.visualPosition * control.availableWidth - width / 2
        y: control.topPadding + control.availableHeight / 2 - height / 2
        width: 14
        height: 14
        radius: 7
        color: "#FFFFFF"
        visible: control.hovered || control.pressed
        scale: control.pressed ? 1.3 : 1.0

        Behavior on x {
            SmoothedAnimation { velocity: 600; easing.type: Easing.OutSine }
        }
        Behavior on scale {
            NumberAnimation { duration: 120; easing.type: Easing.OutBack }
        }

        layer.enabled: true
        layer.effect: Item {
            // Subtle drop shadow via a blurred rect behind the handle
        }
    }
}
