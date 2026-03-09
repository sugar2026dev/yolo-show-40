import QtQuick 2.15
import QtQuick.Controls 2.15
import QtQuick.Layouts 1.15
import QtQuick.Window 2.15

ApplicationWindow {
    id: mainWindow
    title: "YOLO SHOW - YOLO GRAPHICAL USER INTERFACE BASED ON PYSIDE6"
    width: 1400
    height: 900
    visible: true
    color: "#f5f5f5"

    // detectionBackend 由Python后端设置，不需要在这里定义
    property string currentModel: ""
    property real confidence: 0.45
    property real iouThreshold: 0.27
    property bool isDetecting: false
    property string detectionMode: "image"
    // availableModels 由Python后端设置，不需要在这里定义
    
    // 视频检测相关属性
    property string currentVideoPath: ""
    property bool isVideoPlaying: false
    property bool isVideoPaused: false
    property int videoProgress: 0
    
    // 保存结果相关属性
    property bool autoSaveResults: false
    property bool saveMode: false
    
    // 设置面板控制属性
    property bool settingsPanelVisible: false
    
    // 批量处理相关属性
    property bool batchMode: false
    property var batchFiles: []
    property int currentBatchIndex: 0
    property int totalBatchFiles: 0
    
    
    // 批量处理导航属性
    property bool isBatchMode: false
    
    // 检测结果相关属性
    property var detectedClasses: []
    property int detectedTargets: 0
    property real currentFps: 0.0
    



    // 主布局
    RowLayout {
        anchors.fill: parent
        anchors.margins: 0
        spacing: 0
        
        // 键盘事件处理
        focus: true
        Keys.onLeftPressed: {
            if (isBatchMode && detectionBackend) {
                // 重置进度条为0
                videoProgress = 0
                detectionBackend.previousBatchFile()
            }
        }
        Keys.onRightPressed: {
            if (isBatchMode && detectionBackend) {
                // 重置进度条为0
                videoProgress = 0
                detectionBackend.nextBatchFile()
            }
        }

        // 左侧导航栏
        Rectangle {
            id: leftSidebar
            Layout.preferredWidth: 80
            Layout.fillHeight: true
            color: "#ffffff"
            border.color: "#e0e0e0"
            border.width: 1

            ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
                spacing: 20

                // Logo
                Column {
                    spacing: 5
                    
                    Rectangle {
                        width: 60
                        height: 60
                        color: "#2196f3"
                        radius: 8
                        
                        Image {
                            source: "logo.jpg"
                            anchors.fill: parent
                            fillMode: Image.PreserveAspectCrop
                            smooth: true
                            mipmap: true
                        }
                    }
                    
                    Text {
                        text: "kk"
                        font.pixelSize: 10
                        color: "black"
                        font.bold: true
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }

                // 功能图标
                ColumnLayout {
                    Layout.fillWidth: true
        spacing: 15

                    // 图片上传
        Rectangle {
                        Layout.preferredWidth: 50
                        Layout.preferredHeight: 50
                        color: detectionMode === "image" ? "#e3f2fd" : "transparent"
                        radius: 8
                        border.color: detectionMode === "image" ? "#2196f3" : "#e0e0e0"
                        border.width: 1

                        Text {
                            text: "📷"
                            font.pixelSize: 20
                            anchors.centerIn: parent
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                detectionMode = "image"
                                // 重置批量处理状态
                                isBatchMode = false
                                batchMode = false
                                if (detectionBackend) {
                                    detectionBackend.selectInputFile()
                                }
                            }
                        }
                    }

                    // 摄像头
                    Rectangle {
                        Layout.preferredWidth: 50
                        Layout.preferredHeight: 50
                        color: detectionMode === "camera" ? "#e3f2fd" : "transparent"
                        radius: 8
                        border.color: detectionMode === "camera" ? "#2196f3" : "#e0e0e0"
                        border.width: 1

                        Text {
                            text: "📹"
                            font.pixelSize: 20
                            anchors.centerIn: parent
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                detectionMode = "camera"
                                // 重置批量处理状态
                                isBatchMode = false
                                batchMode = false
                            }
                        }
                    }

                    // 视频检测
                    Rectangle {
                        Layout.preferredWidth: 50
                        Layout.preferredHeight: 50
                        color: detectionMode === "video" ? "#e3f2fd" : "transparent"
                        radius: 8
                        border.color: detectionMode === "video" ? "#2196f3" : "#e0e0e0"
                        border.width: 1

                        Text {
                            text: "🎬"
                            font.pixelSize: 20
                            anchors.centerIn: parent
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                detectionMode = "video"
                                // 重置批量处理状态
                                isBatchMode = false
                                batchMode = false
                                if (detectionBackend) {
                                    detectionBackend.selectVideoFile()
                                }
                            }
                        }
                    }

                    // 批量处理
                    Rectangle {
                        Layout.preferredWidth: 50
                        Layout.preferredHeight: 50
                        color: batchMode ? "#fff3e0" : "transparent"
                        radius: 8
                        border.color: batchMode ? "#ff9800" : "#e0e0e0"
                        border.width: 1

                        Text {
                            text: "📁"
                            font.pixelSize: 20
                            anchors.centerIn: parent
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                if (detectionBackend) {
                                    detectionBackend.selectBatchFiles()
                                }
                            }
                        }
                    }

                }

                // 底部设置按钮
                Item {
                    Layout.fillWidth: true
            Layout.fillHeight: true
                }
                
                // 设置按钮
                Rectangle {
                    Layout.preferredWidth: 60
                    Layout.preferredHeight: 60
                    color: settingsPanelVisible ? "#2196f3" : "#f5f5f5"
                    radius: 8
                    border.color: settingsPanelVisible ? "#1976d2" : "#e0e0e0"
                    border.width: 1
                    
                    Column {
                        anchors.centerIn: parent
                        spacing: 2
                        
                        Text {
                            text: "⚙️"
                            font.pixelSize: 20
                            color: settingsPanelVisible ? "white" : "#666666"
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                        
                        Text {
                            text: settingsPanelVisible ? "设置" : "设置"
                            font.pixelSize: 8
                            color: settingsPanelVisible ? "white" : "#666666"
                            font.bold: true
                            anchors.horizontalCenter: parent.horizontalCenter
                        }
                    }
                    
                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            settingsPanelVisible = !settingsPanelVisible
                        }
                        
                        hoverEnabled: true
                        onEntered: {
                            parent.color = settingsPanelVisible ? "#1976d2" : "#e3f2fd"
                        }
                        onExited: {
                            parent.color = settingsPanelVisible ? "#2196f3" : "#f5f5f5"
                        }
                    }
                }
            }
        }

        // 中央内容区域
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: "#f5f5f5"

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 20

                // 统计卡片区域
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 15

                    // Classes卡片
                    Rectangle {
                        Layout.fillWidth: true
                        height: 80
            color: "#ffffff"
            radius: 12
            border.color: "#e0e0e0"
            border.width: 1

                        RowLayout {
                anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "📋"
                                font.pixelSize: 24
                            }

                ColumnLayout {
                                spacing: 5

                    Text {
                                    text: "Classes"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Text {
                                    text: {
                                        if (detectedClasses.length > 0) {
                                            return detectedClasses.join(", ")
                                        } else {
                                            return "--"
                                        }
                                    }
                                    font.pixelSize: 14
                        font.bold: true
                        color: "#333333"
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 2
                                }
                            }
                        }
                    }

                    // Targets卡片
                    Rectangle {
                        Layout.fillWidth: true
                        height: 80
                        color: "#ffffff"
                        radius: 12
                        border.color: "#e0e0e0"
                        border.width: 1

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "🎯"
                                font.pixelSize: 24
                            }

                            ColumnLayout {
                                spacing: 5

                                Text {
                                    text: "Targets"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Text {
                                    id: detectionCount
                                    text: detectedTargets.toString()
                                    font.pixelSize: 18
                                font.bold: true
                                    color: "#333333"
                                }
                            }
                        }
                            }

                    // FPS卡片
                    Rectangle {
                                Layout.fillWidth: true
                        height: 80
                        color: "#ffffff"
                        radius: 12
                        border.color: "#e0e0e0"
                        border.width: 1

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "⏱️"
                                font.pixelSize: 24
                            }

                            ColumnLayout {
                                spacing: 5

                                Text {
                                    text: "Fps"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Text {
                                    id: fpsCounter
                                    text: currentFps > 0 ? currentFps.toFixed(1) : "--"
                                    font.pixelSize: 18
                                    font.bold: true
                                    color: "#333333"
                                }
                            }
                        }
                    }

                    // Model卡片
                    Rectangle {
                                Layout.fillWidth: true
                        height: 80
                        color: "#ffffff"
                        radius: 12
                        border.color: "#e0e0e0"
                        border.width: 1

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                                spacing: 10

                            Text {
                                text: "🧠"
                                font.pixelSize: 24
                            }

                            ColumnLayout {
                                spacing: 5

                                Text {
                                    text: "Model"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Text {
                                    text: currentModel || "yolov8n"
                                        font.pixelSize: 14
                                    font.bold: true
                                    color: "#333333"
                                    elide: Text.ElideRight
                                    }
                            }
                                        }
                                    }
                                }

                // 主显示区域
                Rectangle {
                                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    color: "#ffffff"
                    radius: 12
                    border.color: "#e0e0e0"
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 20
                        spacing: 20

                        // 输入图像区域
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: "#fafafa"
                            radius: 8
                            border.color: "#e0e0e0"
                            border.width: 1

                            ColumnLayout {
                                anchors.fill: parent
                                anchors.margins: 15
                                spacing: 10

                                Text {
                                    text: "📷 输入图像"
                                        font.pixelSize: 14
                                    font.bold: true
                                    color: "#333333"
                                    Layout.alignment: Qt.AlignHCenter
                                }

                                Rectangle {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    color: "transparent"

                                    Image {
                                        id: inputImage
                                        anchors.fill: parent
                                        fillMode: Image.PreserveAspectFit
                                        smooth: true
                                        cache: false
                                        asynchronous: false

                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 200
                                            height: 100
                                            color: "transparent"
                                            visible: !inputImage.source

                                            Column {
                                                anchors.centerIn: parent
                                                spacing: 10

                                                Text {
                                                    text: "📷"
                                                    font.pixelSize: 40
                                                    color: "#cccccc"
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                }

                                                Text {
                                                    text: "选择图像开始检测"
                                                    font.pixelSize: 12
                                                    color: "#999999"
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                }
                                        }
                                    }
                                }
                            }
                        }
                    }

                        // 检测结果区域
                    Rectangle {
                        Layout.fillWidth: true
                            Layout.fillHeight: true
                            color: "#fafafa"
                        radius: 8
                            border.color: "#e0e0e0"
                        border.width: 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                    text: "🎯 检测结果"
                                    font.pixelSize: 14
                                font.bold: true
                                    color: "#333333"
                                    Layout.alignment: Qt.AlignHCenter
                            }

                                Rectangle {
                                Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    color: "transparent"

                                    Image {
                                        id: resultImage
                                        anchors.fill: parent
                                        fillMode: Image.PreserveAspectFit
                                        smooth: true
                                        cache: false
                                        asynchronous: false

                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 200
                                            height: 100
                                            color: "transparent"
                                            visible: !resultImage.source

                                            Column {
                                                anchors.centerIn: parent
                                                spacing: 10

                                                Text {
                                                    text: "🎯"
                                                    font.pixelSize: 40
                                                    color: "#cccccc"
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                }

                                                Text {
                                                    text: "等待检测结果..."
                                                    font.pixelSize: 12
                                                    color: "#999999"
                                                    anchors.horizontalCenter: parent.horizontalCenter
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // 底部状态栏
                Rectangle {
                                        Layout.fillWidth: true
                    height: 40
                    color: "#ffffff"
                    radius: 8
                    border.color: "#e0e0e0"
                    border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 8
                        spacing: 8


                        // 播放按钮
                        Rectangle {
                            width: 30
                            height: 30
                            color: isDetecting ? "#f44336" : "#2196f3"
                            radius: 15
                            border.color: isDetecting ? "#d32f2f" : "#1976d2"
                                            border.width: 1

                            // 按钮阴影效果
                            Rectangle {
                                anchors.fill: parent
                                anchors.topMargin: 1
                                color: "black"
                                opacity: 0.1
                                radius: parent.radius
                                z: -1
                            }

                            Text {
                                text: {
                                    if (detectionMode === "video") {
                                        if (isVideoPaused) return "▶"
                                        if (isVideoPlaying) return "⏸"
                                        return "▶"
                                    } else {
                                        return isDetecting ? "⏹" : "▶"
                                    }
                                }
                                            font.pixelSize: 12
                                font.bold: true
                                color: "white"
                                anchors.centerIn: parent
                                        }
                                        
                            MouseArea {
                                anchors.fill: parent
                                        onClicked: {
                                    if (detectionMode === "video") {
                                        handleVideoControl()
                                    } else {
                                        handleImageDetection()
                                        }
                                    }
                                
                                hoverEnabled: true
                                onEntered: {
                                    parent.color = isDetecting ? "#e53935" : "#1976d2"
                                }
                                onExited: {
                                    parent.color = isDetecting ? "#f44336" : "#2196f3"
                            }
                        }
                    }


                        // 进度条容器
                    Rectangle {
                        Layout.fillWidth: true
                            height: 6
                            color: "#f5f5f5"
                            radius: 3
                            border.color: "#e0e0e0"
                        border.width: 1

                            // 进度条背景
                            Rectangle {
                            anchors.fill: parent
                                anchors.margins: 1
                                color: "#f0f0f0"
                                radius: 2
                            }

                            // 进度条填充
                            Rectangle {
                                width: parent.width * Math.max(0, Math.min(1, videoProgress / 100))
                                height: parent.height - 2
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.left: parent.left
                                anchors.leftMargin: 1
                                
                                // 渐变效果
                                gradient: Gradient {
                                    GradientStop { position: 0.0; color: "#64b5f6" }
                                    GradientStop { position: 0.5; color: "#42a5f5" }
                                    GradientStop { position: 1.0; color: "#2196f3" }
                                }
                                radius: 2
                                
                                // 进度条动画
                                Behavior on width {
                                    NumberAnimation {
                                        duration: 150
                                        easing.type: Easing.OutQuad
                                    }
                                }
                                
                                // 进度条光泽效果
                                Rectangle {
                                    anchors.top: parent.top
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    height: parent.height / 2
                                    color: "white"
                                    opacity: 0.4
                                    radius: parent.radius
                                }
                            }

                            // 进度百分比文本
                            Text {
                                anchors.centerIn: parent
                                text: {
                                    if (videoProgress >= 100) return "✓"
                                    else return Math.round(videoProgress) + "%"
                                }
                                font.pixelSize: videoProgress >= 100 ? 10 : 9
                                font.bold: true
                                color: {
                                    if (videoProgress >= 100) return "#4caf50"
                                    else return videoProgress > 50 ? "white" : "#666666"
                                }
                                visible: videoProgress > 0
                            }

                            // 进度条点击交互
                            MouseArea {
                                anchors.fill: parent
                                enabled: detectionMode === "video" && isVideoPlaying
                                onClicked: {
                                    console.log("进度条点击:", videoProgress + "%")
                                }
                            }
                        }

                        // 批量处理切换按钮（进度条下方）
                                RowLayout {
                                    Layout.fillWidth: true
                            spacing: 10
                            visible: isBatchMode
                            
                            Component.onCompleted: {
                                console.log("切换按钮组件加载完成，isBatchMode:", isBatchMode)
                            }
                            
                            onVisibleChanged: {
                                console.log("切换按钮可见性变化:", visible, "isBatchMode:", isBatchMode)
                            }

                            // 左切换按钮
                            Rectangle {
                                width: 30
                                height: 20
                                color: "#ff9800"
                                radius: 10
                                border.color: "#f57c00"
                                border.width: 1

                                    Text {
                                    text: "◀"
                                    font.pixelSize: 10
                                        font.bold: true
                                    color: "white"
                                    anchors.centerIn: parent
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: {
                                        if (detectionBackend) {
                                            // 重置进度条为0
                                            videoProgress = 0
                                            detectionBackend.previousBatchFile()
                                        }
                                    }
                                }
                            }

                            // 当前文件信息
                            Text {
                                text: `${currentBatchIndex + 1}/${totalBatchFiles}`
                                font.pixelSize: 10
                                color: "#666666"
                                    Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                            }

                            // 右切换按钮
                            Rectangle {
                                width: 30
                                height: 20
                                color: "#ff9800"
                                radius: 10
                                border.color: "#f57c00"
                                border.width: 1

                                Text {
                                    text: "▶"
                                    font.pixelSize: 10
                                    font.bold: true
                                    color: "white"
                                    anchors.centerIn: parent
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: {
                                        if (detectionBackend) {
                                            // 重置进度条为0
                                            videoProgress = 0
                                            detectionBackend.nextBatchFile()
                                        }
                                    }
                                }
                            }
                        }

                        // 状态文本
                        Text {
                            text: {
                                if (isBatchMode) {
                                    return `📁 批量 ${currentBatchIndex + 1}/${totalBatchFiles}`
                                } else if (detectionMode === "video") {
                                    if (isVideoPlaying) {
                                        return isVideoPaused ? "⏸️ 暂停" : "▶️ 播放中"
                                    } else {
                                        return currentVideoPath ? "📹 就绪" : "📁 选择视频"
                                    }
                                } else {
                                    return isDetecting ? "🔍 检测中" : "✅ 就绪"
                                }
                            }
                            font.pixelSize: 11
                            font.bold: true
                            Layout.maximumWidth: 100
                            elide: Text.ElideRight
                            color: {
                                if (isBatchMode) {
                                    return "#ff9800"
                                } else if (detectionMode === "video") {
                                    if (isVideoPlaying) {
                                        return isVideoPaused ? "#ff9800" : "#4caf50"
                                    } else {
                                        return currentVideoPath ? "#2196f3" : "#9e9e9e"
                                    }
                                } else {
                                    return isDetecting ? "#ff9800" : "#4caf50"
                                }
                            }
                        }

                        // 设置图标按钮
                                        Rectangle {
                            width: 28
                            height: 28
                            color: settingsPanelVisible ? "#e3f2fd" : "transparent"
                            radius: 14
                            border.color: settingsPanelVisible ? "#2196f3" : "#e0e0e0"
                            border.width: 1
                            
                            // 按钮阴影效果
                            Rectangle {
                                anchors.fill: parent
                                anchors.topMargin: 1
                                color: "black"
                                opacity: settingsPanelVisible ? 0.05 : 0
                                radius: parent.radius
                                z: -1
                            }
                            
                            Text {
                                text: "⚙"
                                font.pixelSize: 12
                                font.bold: true
                                color: settingsPanelVisible ? "#1976d2" : "#666666"
                                anchors.centerIn: parent
                            }
                            
                            MouseArea {
                                anchors.fill: parent
                                onClicked: {
                                    settingsPanelVisible = !settingsPanelVisible
                                }
                                
                                hoverEnabled: true
                                onEntered: {
                                    parent.color = settingsPanelVisible ? "#bbdefb" : "#f5f5f5"
                                    parent.border.color = settingsPanelVisible ? "#1976d2" : "#bdbdbd"
                                }
                                onExited: {
                                    parent.color = settingsPanelVisible ? "#e3f2fd" : "transparent"
                                    parent.border.color = settingsPanelVisible ? "#2196f3" : "#e0e0e0"
                                }
                            }
                        }
                    }
                }
            }
        }

        // 右侧设置面板
        Rectangle {
            Layout.preferredWidth: settingsPanelVisible ? 300 : 0
            Layout.fillHeight: true
            color: "transparent"
            visible: settingsPanelVisible
            
            Behavior on Layout.preferredWidth {
                NumberAnimation {
                    duration: 300
                    easing.type: Easing.OutCubic
                }
            }

            // 渐变背景
            Rectangle {
                anchors.fill: parent
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#e3f2fd" }
                    GradientStop { position: 1.0; color: "#f3e5f5" }
                }
                radius: 12
                border.color: "#e0e0e0"
                border.width: 1
            }

            ScrollView {
                anchors.fill: parent
                anchors.margins: 20
                clip: true

                            ColumnLayout {
                    width: 260
                    spacing: 20

                    Text {
                        text: "Settings"
                        font.pixelSize: 18
                        font.bold: true
                        color: "#333333"
                        Layout.alignment: Qt.AlignHCenter
                    }

                    // 模型选择
                    Rectangle {
                                Layout.fillWidth: true
                        height: 60
                        color: "#ffffff"
                        radius: 8
                        border.color: "#e0e0e0"
                        border.width: 1

                                RowLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "🧠"
                                font.pixelSize: 16
                            }

                            Text {
                                text: "Model"
                                font.pixelSize: 12
                                color: "#666666"
                            }

                            Item { Layout.fillWidth: true }

                            ComboBox {
                                id: modelCombo
                                Layout.preferredWidth: 120
                                model: availableModels
                                
                                background: Rectangle {
                                    color: "#ffffff"
                                    border.color: modelCombo.activeFocus ? "#2196f3" : "#e0e0e0"
                                    border.width: 1
                                    radius: 4
                                }

                                onCurrentTextChanged: {
                                    currentModel = currentText
                                    if (detectionBackend) {
                                        detectionBackend.loadModel(currentText)
                                    }
                                }
                            }
                        }
                    }

                    // IOU阈值
                    Rectangle {
                                    Layout.fillWidth: true
                        height: 80
                        color: "#ffffff"
                        radius: 8
                        border.color: "#e0e0e0"
                        border.width: 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 8

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10

                                    Text {
                                    text: "🔗"
                                    font.pixelSize: 16
                                }

                                Text {
                                    text: "IOU"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Item { Layout.fillWidth: true }

                                    Text {
                                        text: iouThreshold.toFixed(2)
                                    font.pixelSize: 12
                                        font.bold: true
                                    color: "#333333"
                                    }
                                }

                                Slider {
                                    id: iouSlider
                                    Layout.fillWidth: true
                                    from: 0.1
                                    to: 1.0
                                    value: iouThreshold
                                    stepSize: 0.01
                                    
                                    onValueChanged: {
                                        iouThreshold = value
                                    }

                                    background: Rectangle {
                                        x: iouSlider.leftPadding
                                        y: iouSlider.topPadding + iouSlider.availableHeight / 2 - height / 2
                                        implicitWidth: 200
                                        implicitHeight: 4
                                        width: iouSlider.availableWidth
                                        height: implicitHeight
                                        radius: 2
                                    color: "#e0e0e0"

                                        Rectangle {
                                            width: iouSlider.visualPosition * parent.width
                                            height: parent.height
                                        color: "#2196f3"
                                            radius: 2
                                        }
                                    }

                                    handle: Rectangle {
                                        x: iouSlider.leftPadding + iouSlider.visualPosition * (iouSlider.availableWidth - width)
                                        y: iouSlider.topPadding + iouSlider.availableHeight / 2 - height / 2
                                    implicitWidth: 16
                                    implicitHeight: 16
                                    radius: 8
                                    color: iouSlider.pressed ? "#1976d2" : "#2196f3"
                                        border.color: "#ffffff"
                                        border.width: 2
                                }
                            }
                        }
                    }

                    // 置信度
                    Rectangle {
                        Layout.fillWidth: true
                        height: 80
                        color: "#ffffff"
                        radius: 8
                        border.color: "#e0e0e0"
                        border.width: 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 8

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10

                                Text {
                                    text: "✓"
                                    font.pixelSize: 16
                                }

                                Text {
                                    text: "Confidence"
                                    font.pixelSize: 12
                                    color: "#666666"
                                }

                                Item { Layout.fillWidth: true }

                                Text {
                                    text: confidence.toFixed(2)
                                    font.pixelSize: 12
                                    font.bold: true
                                    color: "#333333"
                                }
                            }

                            Slider {
                                id: confidenceSlider
                                Layout.fillWidth: true
                                from: 0.1
                                to: 1.0
                                value: confidence
                                stepSize: 0.01
                                
                                onValueChanged: {
                                    confidence = value
                                }

                                background: Rectangle {
                                    x: confidenceSlider.leftPadding
                                    y: confidenceSlider.topPadding + confidenceSlider.availableHeight / 2 - height / 2
                                    implicitWidth: 200
                                    implicitHeight: 4
                                    width: confidenceSlider.availableWidth
                                    height: implicitHeight
                                    radius: 2
                                    color: "#e0e0e0"

                                    Rectangle {
                                        width: confidenceSlider.visualPosition * parent.width
                                        height: parent.height
                                        color: "#4caf50"
                                        radius: 2
                                    }
                                }

                                handle: Rectangle {
                                    x: confidenceSlider.leftPadding + confidenceSlider.visualPosition * (confidenceSlider.availableWidth - width)
                                    y: confidenceSlider.topPadding + confidenceSlider.availableHeight / 2 - height / 2
                                    implicitWidth: 16
                                    implicitHeight: 16
                                    radius: 8
                                    color: confidenceSlider.pressed ? "#388e3c" : "#4caf50"
                                    border.color: "#ffffff"
                                    border.width: 2
                                }
                            }
                        }
                    }

                    // 导入模型按钮
                    Rectangle {
                        Layout.fillWidth: true
                        height: 50
                        color: "#2196f3"
                        radius: 8

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "📤"
                                font.pixelSize: 16
                                color: "white"
                            }

                                Text {
                                text: "Import Model"
                                    font.pixelSize: 12
                                color: "white"
                                    font.bold: true
                                }

                            Item { Layout.fillWidth: true }
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                if (detectionBackend) {
                                    detectionBackend.selectModelFile()
                                }
                            }
                        }
                    }

                    // 保存模式开关
        Rectangle {
            Layout.fillWidth: true
                        height: 50
            color: "#ffffff"
                        radius: 8
            border.color: "#e0e0e0"
            border.width: 1

                        RowLayout {
                anchors.fill: parent
                            anchors.margins: 15
                            spacing: 10

                            Text {
                                text: "💾"
                                font.pixelSize: 16
                            }

                    Text {
                                text: "Save Mode"
                                font.pixelSize: 12
                                color: "#666666"
                    }

                    Item { Layout.fillWidth: true }

                    Rectangle {
                                width: 40
                                height: 20
                                color: "#e0e0e0"
                                radius: 10

                                Rectangle {
                                    width: 16
                                    height: 16
                                    color: "white"
                                    radius: 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: 2
                                }
                            }
                        }
                    }

                    // 自动保存控制
                Rectangle {
                    Layout.fillWidth: true
                        height: 50
                        color: autoSaveResults ? "#4caf50" : "#e0e0e0"
                    radius: 8
                        border.color: autoSaveResults ? "#388e3c" : "#bdbdbd"
                    border.width: 1

                        RowLayout {
                        anchors.fill: parent
                            anchors.margins: 15
                                    spacing: 10

                                    Text {
                                text: "💾"
                                font.pixelSize: 16
                                color: autoSaveResults ? "white" : "#666666"
                                    }

                                    Text {
                                text: autoSaveResults ? "Auto Save ON" : "Auto Save OFF"
                                font.pixelSize: 12
                                color: autoSaveResults ? "white" : "#666666"
                                font.bold: true
                            }

                            Item { Layout.fillWidth: true }

                            // 开关按钮
                            Rectangle {
                                width: 40
                                height: 20
                                radius: 10
                                color: autoSaveResults ? "#4caf50" : "#cccccc"
                                border.color: autoSaveResults ? "#388e3c" : "#999999"
                                border.width: 1

                                Rectangle {
                                    width: 16
                                    height: 16
                                    radius: 8
                                    color: "white"
                                    anchors.verticalCenter: parent.verticalCenter
                                    x: autoSaveResults ? parent.width - width - 2 : 2
                                    
                                    Behavior on x {
                                        NumberAnimation { duration: 200 }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: {
                                        autoSaveResults = !autoSaveResults
                                        console.log("自动保存结果:", autoSaveResults)
                                }
                            }
                        }
                    }
                }

                    // 手动保存结果按钮
                Rectangle {
                    Layout.fillWidth: true
                        height: 50
                        color: "#2196f3"
                    radius: 8
                        border.color: "#1976d2"
                    border.width: 1

                        RowLayout {
                        anchors.fill: parent
                        anchors.margins: 15
                        spacing: 10

                        Text {
                                text: "💾"
                            font.pixelSize: 16
                                color: "white"
                                    }

                                    Text {
                                text: "Save Result"
                                        font.pixelSize: 12
                                color: "white"
                                        font.bold: true
                                    }

                            Item { Layout.fillWidth: true }
                        }

                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                if (detectionBackend) {
                                    var savedPath = detectionBackend.saveCurrentResultManually()
                                    if (savedPath) {
                                        console.log("手动保存结果:", savedPath)
                                    }
                                }
                            }
                        }
                    }


                }
            }
        }
    }

    // 连接后端信号
    function connectBackendSignals() {
        if (!detectionBackend) {
            console.log("检测后端为空，无法连接信号")
            return
        }
        
        console.log("连接后端信号...")
        
            detectionBackend.detectionFinished.connect(function(detections, inferenceTime) {
            console.log("检测完成:", detections.length, "个目标")
            
            // 更新目标数量
            detectedTargets = detections.length
            
            // 提取检测到的类别
            var classes = []
                for (var i = 0; i < detections.length; i++) {
                var className = detections[i].className || detections[i].class_name
                if (className && classes.indexOf(className) === -1) {
                    classes.push(className)
                }
            }
            detectedClasses = classes
            
            // 计算FPS
            if (inferenceTime > 0) {
                currentFps = 1000 / inferenceTime
            }
            
            console.log("检测到的类别:", classes)
            })
            
            detectionBackend.imageUpdated.connect(function(imagePath) {
            console.log("图像更新:", imagePath)
            
            if (imagePath.includes("detection_result")) {
                // 检测结果图像 - 只显示在结果区域
                var fileUrl = "file:///" + imagePath.replace(/\\/g, "/")
                resultImage.source = fileUrl
                console.log("显示检测结果图像到结果区域:", fileUrl)
            } else if (imagePath.includes("video_result")) {
                // 视频检测结果 - 只显示在结果区域
                var fileUrl = "file:///" + imagePath.replace(/\\/g, "/")
                resultImage.source = fileUrl
                console.log("显示视频检测结果到结果区域")
            } else if (imagePath.includes("video_frame")) {
                // 原始视频帧 - 只显示在输入区域
                var fileUrl = "file:///" + imagePath.replace(/\\/g, "/")
                inputImage.source = fileUrl
                console.log("显示原始视频帧到输入区域")
            } else {
                // 输入图像 - 只显示在输入区域
                var fileUrl = "file:///" + imagePath.replace(/\\/g, "/")
                inputImage.source = fileUrl
                console.log("显示输入图像到输入区域:", fileUrl)
            }
        })
        
        // 连接视频帧处理信号
        detectionBackend.videoFrameProcessed.connect(function(annotatedFrame, detections, inferenceTime) {
            console.log("视频帧处理完成:", detections.length, "个检测结果")
            // 这里可以处理视频帧的实时显示
            // 由于QML无法直接处理numpy数组，我们依赖imageUpdated信号
            })
            
            detectionBackend.detectionStopped.connect(function() {
            console.log("检测已停止")
                isDetecting = false
            // 延迟重置进度条，让用户看到100%完成状态
            Qt.callLater(function() {
                videoProgress = 0
            })
        })

        detectionBackend.modelsUpdated.connect(function(models) {
            console.log("模型列表更新:", models)
            availableModels = models
            modelCombo.model = models
        })
        
        // 连接视频检测信号
        detectionBackend.videoFrameProcessed.connect(function(frame, detections, inferenceTime) {
            console.log("视频帧处理完成:", detections.length, "个目标")
            detectionCount.text = detections.length
            
            // 计算FPS
            if (inferenceTime > 0) {
                var fps = 1000 / inferenceTime
                fpsCounter.text = fps.toFixed(1)
            }
        })
        
        detectionBackend.videoFinished.connect(function() {
            console.log("视频检测完成")
            isVideoPlaying = false
            isVideoPaused = false
            isDetecting = false
        })
        
        detectionBackend.videoProgressUpdated.connect(function(progress) {
            videoProgress = progress
        })
        
        detectionBackend.videoStopped.connect(function() {
            console.log("视频检测停止")
            isVideoPlaying = false
            isVideoPaused = false
            isDetecting = false
            // 延迟重置进度条，让用户看到100%完成状态
            Qt.callLater(function() {
                videoProgress = 0
            })
        })
        
        detectionBackend.videoFileSelected.connect(function(filePath) {
            console.log("视频文件已选择:", filePath)
            // 重置进度条为0
            videoProgress = 0
            currentVideoPath = filePath
        })
        
        detectionBackend.imageFileSelected.connect(function(filePath) {
            console.log("图像文件已选择:", filePath)
            // 重置进度条为0
            videoProgress = 0
            // 强制更新图像显示
            if (detectionMode === "image") {
                console.log("更新输入图像显示:", filePath)
                // 直接设置输入图像
                var fileUrl = "file:///" + filePath.replace(/\\/g, "/")
                inputImage.source = fileUrl
                console.log("显示输入图像到输入区域:", fileUrl)
            }
        })
        
        // 批量处理信号连接
        detectionBackend.batchFilesSelected.connect(function(files) {
            console.log("批量文件已选择:", files.length, "个文件")
            batchFiles = files
            totalBatchFiles = files.length
            currentBatchIndex = 0
            batchMode = true
            isBatchMode = true
            // 设置为图像检测模式
            detectionMode = "image"
            
            console.log("设置isBatchMode为true，当前值:", isBatchMode)
            
            // 显示第一个文件
            if (files.length > 0) {
                var firstFile = files[0]
                var fileUrl = "file:///" + firstFile.replace(/\\/g, "/")
                inputImage.source = fileUrl
                console.log("显示第一个批量文件:", fileUrl)
                
                // 自动开始第一个文件的检测
                if (detectionBackend) {
                    console.log("自动开始批量检测")
                    detectionBackend.processBatchFiles(files)
                }
            }
        })
        
        detectionBackend.batchProcessingFinished.connect(function() {
            console.log("批量处理完成")
            // 不自动停止批量处理，保持切换功能
            // stopBatchProcessing()
        })
        
        detectionBackend.batchProgressUpdated.connect(function(current, total) {
            currentBatchIndex = current
            totalBatchFiles = total
            console.log("批量进度更新:", current + 1, "/", total)
        })
        
        
        
        console.log("✅ 后端信号连接完成")
    }
    
    // 视频控制函数
    function handleVideoControl() {
        if (!detectionBackend) {
            console.log("检测后端为空")
            return
        }
        
        if (!currentVideoPath) {
            console.log("请先选择视频文件")
            return
        }
        
        if (isVideoPlaying) {
            if (isVideoPaused) {
                // 恢复视频
                detectionBackend.resumeVideoDetection()
                isVideoPaused = false
                console.log("恢复视频检测")
            } else {
                // 暂停视频
                detectionBackend.pauseVideoDetection()
                isVideoPaused = true
                console.log("暂停视频检测")
            }
        } else {
            // 开始视频检测
            videoProgress = 0  // 重置进度条为0
            // 重置检测结果
            detectedClasses = []
            detectedTargets = 0
            currentFps = 0.0
            detectionBackend.startVideoDetection(currentVideoPath, confidence, iouThreshold)
            isVideoPlaying = true
            isVideoPaused = false
            isDetecting = true
            console.log("开始视频检测")
        }
    }
    
    // 图像检测控制函数
    function handleImageDetection() {
        if (isDetecting) {
            if (detectionBackend) {
                detectionBackend.stopDetection()
            }
            isDetecting = false
        } else {
            // 重置进度条为0
            videoProgress = 0
            // 重置检测结果
            detectedClasses = []
            detectedTargets = 0
            currentFps = 0.0
            if (detectionBackend) {
                detectionBackend.startDetection(detectionMode, confidence, iouThreshold)
            }
            isDetecting = true
        }
    }
    
    // 批量处理功能
    function startBatchSelection() {
        console.log("开始批量文件选择")
        if (detectionBackend) {
            detectionBackend.selectBatchFiles()
        }
    }
    
    function stopBatchProcessing() {
        console.log("停止批量处理")
        batchFiles = []
        currentBatchIndex = 0
        totalBatchFiles = 0
        batchMode = false
        isBatchMode = false
    }
    
    function startBatchProcessing() {
        if (batchFiles.length > 0) {
            console.log("开始批量处理", batchFiles.length, "个文件")
            if (detectionBackend) {
                detectionBackend.processBatchFiles(batchFiles)
            }
        }
    }
    
    function processNextBatchFile() {
        if (currentBatchIndex < batchFiles.length) {
            var filePath = batchFiles[currentBatchIndex]
            console.log(`处理批量文件 ${currentBatchIndex + 1}/${batchFiles.length}: ${filePath}`)
            
            // 设置当前文件
            if (detectionMode === "image") {
                // 直接显示输入图像
                var fileUrl = "file:///" + filePath.replace(/\\/g, "/")
                inputImage.source = fileUrl
                console.log("显示批量输入图像:", fileUrl)
            } else {
                currentVideoPath = filePath
            }
            
            // 开始检测
            if (detectionBackend) {
                detectionBackend.startDetection(detectionMode, confidence, iouThreshold)
            }
        } else {
            console.log("批量处理完成")
            stopBatchProcessing()
        }
    }
    
    
    
    Component.onCompleted: {
        console.log("QML组件初始化完成")
        console.log("检测后端:", detectionBackend)
        console.log("可用模型:", availableModels)
        
        // 初始化进度条为0
        videoProgress = 0
        
        if (detectionBackend) {
            connectBackendSignals()
        }
        
        if (availableModels && availableModels.length > 0) {
            console.log("设置初始模型列表:", availableModels)
            modelCombo.model = availableModels
        }
    }
    
    // 监听自动保存设置变化
    onAutoSaveResultsChanged: {
        if (detectionBackend) {
            detectionBackend.setAutoSaveResults(autoSaveResults)
        }
    }
}
