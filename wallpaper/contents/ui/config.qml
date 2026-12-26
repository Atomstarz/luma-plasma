import QtQuick
import QtQuick.Controls as QQC
import org.kde.kirigami as Kirigami
Kirigami.FormLayout {
    id: form
    property alias cfg_Image: path.text
    property alias formLayout: form
    QQC.TextField {
        id: path
        Kirigami.FormData.label: "Luma"
        placeholderText: "file:///…"
    }
}
