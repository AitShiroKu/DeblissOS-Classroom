import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    Slide {
        Image {
            source: "welcome.png"
            anchors.fill: parent
            anchors.margins: 12
            fillMode: Image.PreserveAspectFit
            smooth: true
        }
    }
}
