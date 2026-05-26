// AmbilightGlow.qml — Dynamic background glow driven by video/album art colours.
// Receives dominant colours from AmbilightWorker and renders a blurred radial
// gradient that reacts smoothly to colour changes.

import QtQuick
import Qt5Compat.GraphicalEffects

Item {
    id: root

    // Public API: set from Python bridge or C++ signal
    property color color1: "#1a1a2e"
    property color color2: "#16213e"
    property color color3: "#0f3460"

    // Called from main.qml when a new frame is ready
    // (The Python AmbilightWorker handles actual analysis;
    //  this function is a hook for direct QML updates if needed)
    function updateColors(c1, c2, c3) {
        root.color1 = c1
        root.color2 = c2
        root.color3 = c3
    }

    // Stub: called from main.qml onFrameReady (actual work done in Python worker)
    function updateFromFrame(img) {
        // Actual colour extraction happens in AmbilightWorker (QThread).
        // This slot intentionally left empty; colours arrive via setColors().
    }

    // ── Animated colour transitions ───────────────────────────────────────────
    Behavior on color1 { ColorAnimation { duration: 350; easing.type: Easing.InOutSine } }
    Behavior on color2 { ColorAnimation { duration: 350; easing.type: Easing.InOutSine } }
    Behavior on color3 { ColorAnimation { duration: 350; easing.type: Easing.InOutSine } }

    // ── Radial glow layer 1 (top-left dominant colour) ────────────────────────
    Rectangle {
        id: glowLeft
        width: parent.width * 0.7
        height: parent.height * 0.7
        x: -width * 0.2
        y: -height * 0.2
        color: "transparent"

        RadialGradient {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(root.color1.r, root.color1.g, root.color1.b, 0.55) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }
    }

    // ── Radial glow layer 2 (bottom-right secondary colour) ───────────────────
    Rectangle {
        id: glowRight
        width: parent.width * 0.7
        height: parent.height * 0.7
        x: parent.width * 0.5
        y: parent.height * 0.3
        color: "transparent"

        RadialGradient {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: Qt.rgba(root.color2.r, root.color2.g, root.color2.b, 0.40) }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }
    }

    // ── Overall Gaussian blur on the glow (makes it feel organic) ────────────
    layer.enabled: true
    layer.effect: FastBlur {
        radius: 80
    }
}
