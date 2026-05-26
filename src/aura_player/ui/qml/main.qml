// main.qml — Aura Player root window
// Frameless, transparent, GPU-accelerated via Qt Quick.

import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Dialogs
import AuraPlayer.Core 1.0
import "components"

Window {
    id: root
    width: 1280
    height: 720
    minimumWidth: 640
    minimumHeight: 360
    visible: true
    title: "Aura Player"
    color: "transparent"
    flags: Qt.FramelessWindowHint | Qt.Window

    // ── Ambilight background glow (rendered below everything) ────────────────
    AmbilightGlow {
        id: ambilightGlow
        anchors.fill: parent
        z: 0
    }

    // ── Dark base layer (fallback / blends with Ambilight) ──────────────────
    Rectangle {
        anchors.fill: parent
        color: "#0d0d14"
        opacity: 0.85
        z: 1
        radius: 12
    }

    // ── MPV video surface ────────────────────────────────────────────────────
    MpvObject {
        id: mpv
        anchors.fill: parent
        z: 2

        onEndOfFile: {
            // TODO: advance to next track in playlist
        }

        onFrameReady: (img) => {
            // Forward frame to Ambilight engine (handled by C++ bridge)
            ambilightGlow.updateFromFrame(img)
        }
    }

    // ── Lyrics overlay (audio mode) ─────────────────────────────────────────
    LyricsView {
        id: lyricsView
        anchors.fill: parent
        z: 3
        visible: false
        currentPosition: mpv ? mpv.position : 0
    }

    // ── Controls HUD (auto-hiding) ───────────────────────────────────────────
    ControlsHUD {
        id: hud
        anchors.fill: parent
        z: 4

        playerPaused: mpv ? mpv.paused : true
        playerPosition: mpv ? mpv.position : 0
        playerDuration: mpv ? mpv.duration : 0
        playerVolume: mpv ? mpv.volume : 100

        onPlayPauseRequested: mpv.togglePlayPause()
        onSeekRequested: (pos) => mpv.seek(pos)
        onVolumeChanged: (vol) => { mpv.volume = vol }
        onOpenFileRequested: fileDialog.open()
        onLyricsToggled: lyricsView.visible = !lyricsView.visible
        onSubtitlesRequested: { /* TODO: whisperBridge.transcribe(mpv.currentFile) */ }
    }

    // ── Drag to move window ──────────────────────────────────────────────────
    MouseArea {
        id: dragArea
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 40   // Only the top bar is draggable
        z: 5
        acceptedButtons: Qt.LeftButton
        cursorShape: Qt.SizeAllCursor

        property point pressPos

        onPressed: (mouse) => {
            pressPos = Qt.point(mouse.x, mouse.y)
            AppWindow.startDrag(mouse.x, mouse.y)
        }
        onPositionChanged: (mouse) => {
            AppWindow.drag(
                root.x + mouse.x - pressPos.x,
                root.y + mouse.y - pressPos.y
            )
        }
        onDoubleClicked: AppWindow.toggleMaximise()
    }

    // ── Window controls (close / minimise / maximise) ────────────────────────
    Row {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 12
        spacing: 8
        z: 6

        WindowControlButton {
            icon: "qrc:/icons/minimise.svg"
            onClicked: AppWindow.minimise()
        }
        WindowControlButton {
            icon: "qrc:/icons/maximise.svg"
            onClicked: AppWindow.toggleMaximise()
        }
        WindowControlButton {
            icon: "qrc:/icons/close.svg"
            hoverColor: "#c0392b"
            onClicked: AppWindow.close()
        }
    }

    // ── File open dialog ─────────────────────────────────────────────────────
    FileDialog {
        id: fileDialog
        title: "Open media file"
        nameFilters: [
            "Video files (*.mkv *.mp4 *.avi *.mov *.ts *.m2ts *.webm)",
            "Audio files (*.flac *.mp3 *.aac *.ogg *.wav *.opus *.m4a)",
            "All files (*.*)"
        ]
        onAccepted: {
            mpv.load(selectedFile.toString().replace("file://", ""))
        }
    }
}
