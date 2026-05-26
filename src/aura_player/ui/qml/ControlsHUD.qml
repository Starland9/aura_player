// ControlsHUD.qml — Auto-hiding playback controls overlay.
// Fades in on mouse hover (200 ms), hides after 3 s of inactivity.

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"

Item {
    id: hud

    // ── Properties (bound to MpvObject in main.qml) ──────────────────────────
    property bool   playerPaused:   true
    property real   playerPosition: 0
    property real   playerDuration: 0
    property int    playerVolume:   100

    // ── Signals to parent ────────────────────────────────────────────────────
    signal playPauseRequested()
    signal seekRequested(real position)
    signal volumeChanged(int volume)
    signal openFileRequested()
    signal lyricsToggled()
    signal subtitlesRequested()

    // ── Visibility logic ──────────────────────────────────────────────────────
    opacity: 0

    Behavior on opacity {
        NumberAnimation { duration: 200; easing.type: Easing.InOutQuad }
    }

    function show() {
        opacity = 1
        hideTimer.restart()
    }

    function hide() {
        opacity = 0
    }

    Timer {
        id: hideTimer
        interval: 3000
        repeat: false
        onTriggered: hud.hide()
    }

    // Global mouse tracker — show HUD on any mouse movement over the player
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.NoButton
        propagateComposedEvents: true

        onPositionChanged: hud.show()
        onEntered: hud.show()
    }

    // ── Bottom toolbar ────────────────────────────────────────────────────────
    Rectangle {
        id: toolbar
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        height: 88
        color: "transparent"

        // Frosted gradient
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Vertical
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 1.0; color: "#CC000000" }
            }
        }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 8

            // ── Seek bar ──────────────────────────────────────────────────
            ElasticSlider {
                id: seekBar
                Layout.fillWidth: true
                from: 0
                to: Math.max(1, playerDuration)
                value: playerPosition
                live: false

                onMoved: hud.seekRequested(value)
            }

            // ── Control row ───────────────────────────────────────────────
            RowLayout {
                Layout.fillWidth: true
                spacing: 16

                // Open file
                ControlButton {
                    iconSource: "qrc:/icons/folder.svg"
                    onClicked: hud.openFileRequested()
                }

                // Seek -10s
                ControlButton {
                    iconSource: "qrc:/icons/seek_back.svg"
                    onClicked: hud.seekRequested(playerPosition - 10)
                }

                // Play / Pause (animated morphing icon)
                PlayPauseButton {
                    paused: playerPaused
                    onClicked: hud.playPauseRequested()
                }

                // Seek +10s
                ControlButton {
                    iconSource: "qrc:/icons/seek_forward.svg"
                    onClicked: hud.seekRequested(playerPosition + 10)
                }

                Item { Layout.fillWidth: true }

                // Time display
                Text {
                    text: formatTime(playerPosition) + " / " + formatTime(playerDuration)
                    color: "#CCFFFFFF"
                    font.family: "Inter"
                    font.pixelSize: 12
                    font.weight: Font.Light
                }

                // Volume
                ControlButton {
                    iconSource: "qrc:/icons/volume.svg"
                }
                ElasticSlider {
                    id: volumeBar
                    width: 80
                    from: 0
                    to: 150
                    value: playerVolume
                    onMoved: hud.volumeChanged(value)
                }

                // Lyrics toggle
                ControlButton {
                    iconSource: "qrc:/icons/lyrics.svg"
                    onClicked: hud.lyricsToggled()
                }

                // AI subtitles
                ControlButton {
                    iconSource: "qrc:/icons/ai_sub.svg"
                    onClicked: hud.subtitlesRequested()
                }

                // Fullscreen
                ControlButton {
                    iconSource: "qrc:/icons/fullscreen.svg"
                    onClicked: AppWindow.toggleMaximise()
                }
            }
        }
    }

    // ── Helper ────────────────────────────────────────────────────────────────
    function formatTime(seconds) {
        if (isNaN(seconds) || seconds < 0) return "0:00"
        var m = Math.floor(seconds / 60)
        var s = Math.floor(seconds % 60)
        return m + ":" + (s < 10 ? "0" + s : s)
    }
}
