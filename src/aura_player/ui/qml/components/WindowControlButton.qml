// WindowControlButton.qml — Minimise / Maximise / Close button.

import QtQuick

Rectangle {
    id: root
    width: 14
    height: 14
    radius: 7
    color: mouseArea.containsMouse ? hoverColor : "#40FFFFFF"

    property string icon: ""
    property color hoverColor: "#FFFFFF"
    signal clicked()

    Behavior on color { ColorAnimation { duration: 120 } }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
