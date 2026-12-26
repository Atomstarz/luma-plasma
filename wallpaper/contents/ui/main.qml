import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: wall
    clip: true
    Rectangle { anchors.fill: parent; color: "#29254c" }
    Image {
        anchors.fill: parent
        source: wall.configuration.Image.startsWith("file:///") ? wall.configuration.Image : ""
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        smooth: true
        SequentialAnimation on scale {
            running: wall.visible
            loops: Animation.Infinite
            NumberAnimation { from: 1; to: 1.09; duration: 30000; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.09; to: 1; duration: 30000; easing.type: Easing.InOutSine }
        }
    }
}
