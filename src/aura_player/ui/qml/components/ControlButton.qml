// ControlButton.qml — Generic icon button with hover/press animations.

import QtQuick

Item {
    id: root
    width: 32
    height: 32

    property string iconSource: ""
    property color hoverColor: "#FFFFFF"
    signal clicked()

    property real _scale: 1.0

    Behavior on _scale {
        NumberAnimation { duration: 100; easing.type: Easing.OutBack }
    }

    Image {
        anchors.centerIn: parent
        width: 20
        height: 20
        source: root.iconSource
        fillMode: Image.PreserveAspectFit
        opacity: mouseArea.containsMouse ? 1.0 : 0.65
        scale: root._scale

        Behavior on opacity { NumberAnimation { duration: 150 } }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onClicked: root.clicked()
        onPressed: root._scale = 0.85
        onReleased: root._scale = 1.0
        onCanceled: root._scale = 1.0
    }
}
