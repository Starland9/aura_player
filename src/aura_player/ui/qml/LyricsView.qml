// LyricsView.qml — Apple Music-style synchronized lyrics display.
// Active line is large and fully opaque.
// Inactive lines are smaller and blurred/faded.

import QtQuick
import QtQuick.Controls
import Qt5Compat.GraphicalEffects

Item {
    id: root

    property real currentPosition: 0   // bound to mpv.position (seconds)
    property var  lyricsModel: null     // LyricsModel (QAbstractListModel from Python)

    // Update current index whenever playback position changes
    onCurrentPositionChanged: {
        if (lyricsModel)
            listView.currentIndex = lyricsModel.currentIndex(currentPosition)
    }

    // Subtle background scrim so lyrics are always readable
    Rectangle {
        anchors.fill: parent
        color: "#99000000"
    }

    ListView {
        id: listView
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 680)
        height: parent.height
        clip: true
        model: root.lyricsModel

        // Smooth scroll to current index
        highlightMoveDuration: 400
        highlightMoveVelocity: -1
        preferredHighlightBegin: height / 2 - 36
        preferredHighlightEnd:   height / 2 + 36
        highlightRangeMode: ListView.StrictlyEnforceRange

        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOff }

        delegate: Item {
            id: delegate
            width: listView.width
            height: textItem.implicitHeight + 28
            required property string text
            required property int index

            property bool isActive: listView.currentIndex === index

            // Animated scale + opacity
            Behavior on opacity { NumberAnimation { duration: 200 } }

            Text {
                id: textItem
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: delegate.text
                font.family: "Inter"
                font.pixelSize: delegate.isActive ? 28 : 18
                font.weight: delegate.isActive ? Font.Bold : Font.Light
                color: "#FFFFFF"
                opacity: delegate.isActive ? 1.0 : 0.30

                Behavior on font.pixelSize { NumberAnimation { duration: 250; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: 250 } }

                // Blur inactive lines (layer effect on non-active delegates)
                layer.enabled: !delegate.isActive
                layer.effect: FastBlur { radius: delegate.isActive ? 0 : 3 }
            }
        }
    }
}
