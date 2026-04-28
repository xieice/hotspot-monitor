# -*- coding: utf-8 -*-
# Android 热点监控中心 Ultra 完整版  后台扫描 + 实时图表 + 自动重连
#
# 安装依赖：
# pip install PyQt6 requests pyqtgraph

import sys
import socket
import requests
from collections import deque

from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QGridLayout, QFrame
)

import pyqtgraph as pg


# =========================
# 配置
# =========================
PORT = 5000
TIMEOUT = 0.25
MAX_POINTS = 40


# =========================
# 后台扫描线程
# =========================
class ScanThread(QThread):
    found = pyqtSignal(str)
    info = pyqtSignal(str)
    def run(self):
        common_ips = [
            "192.168.122.1", 
            "10.3.78.30",
            "192.168.122.24",
            "10.80.162.140",
            "192.168.43.1",
            "192.168.3.1",
            "192.168.1.1",
            "192.168.137.1"
        ]

        self.info.emit("🔍 正在扫描热点设备...")

        for ip in common_ips:
            self.info.emit(f"🔎 尝试连接 {ip}")

            try:
                url = f"http://{ip}:{PORT}"
                r = requests.get(url, timeout=0.6)

                if r.status_code == 200:
                    self.found.emit(url)
                    return

            except:
                pass

        self.info.emit("❌ 未找到手机设备，请检查手机端服务")

        # -----------------------------
        # 保留原全网段扫描（默认注释禁用）
        # -----------------------------
        """
        try:
            local_ip = socket.gethostbyname(socket.gethostname())
            base = ".".join(local_ip.split(".")[:3])

            for i in range(1, 255):
                ip = f"{base}.{i}"
                url = f"http://{ip}:{PORT}"

                try:
                    r = requests.get(url, timeout=TIMEOUT)
                    if r.status_code == 200:
                        self.found.emit(url)
                        return
                except:
                    pass
        except:
            pass
        """


# =========================
# 圆环电量组件
# =========================
class CircleBattery(QWidget):
    def __init__(self):
        super().__init__()
        self.value = 0
        self.setMinimumSize(180, 180)

    def setValue(self, val):
        self.value = val
        self.update()

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(15, 15, -15, -15)

        # 背景圆
        pen = QPen(QColor("#333"), 12)
        painter.setPen(pen)
        painter.drawEllipse(rect)

        # 电量颜色
        if self.value <= 15:
            color = "#ff4444"
        elif self.value <= 50:
            color = "#ffaa00"
        else:
            color = "#00ff88"

        # 前景圆
        pen = QPen(QColor(color), 12)
        painter.setPen(pen)

        angle = int(360 * self.value / 100)

        painter.drawArc(
            rect,
            90 * 16,
            -angle * 16
        )

        # 文本
        painter.setPen(QColor("white"))
        painter.setFont(QFont("微软雅黑", 22, 700))
        painter.drawText(
            self.rect(),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.value}%"
        )


# =========================
# 卡片组件
# =========================
class Card(QFrame):
    def __init__(self, title):
        super().__init__()

        self.setStyleSheet("""
        QFrame{
            background:qlineargradient(
                x1:0,y1:0,x2:1,y2:1,
                stop:0 #1d1d1d,
                stop:1 #242424
            );
            border-radius:20px;
            border:1px solid #333;
        }
        """)

        layout = QVBoxLayout(self)

        self.title = QLabel(title)
        self.title.setStyleSheet("""
            color:#888;
            font-size:14px;
        """)

        self.value = QLabel("--")
        self.value.setStyleSheet("""
            color:white;
            font-size:28px;
            font-weight:bold;
        """)

        layout.addWidget(self.title)
        layout.addStretch()
        layout.addWidget(self.value)

    def setValue(self, text, color="white"):
        self.value.setText(text)
        self.value.setStyleSheet(f"""
            color:{color};
            font-size:28px;
            font-weight:bold;
        """)


# =========================
# 主界面
# =========================
class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.api = None
        self.battery_history = deque(maxlen=MAX_POINTS)
        self.temp_history = deque(maxlen=MAX_POINTS)

        self.setWindowTitle("📱 HotPot监控中心 Ultra")
        self.resize(1280, 820)

        self.setStyleSheet("""
        QWidget{
            background:#111;
            color:white;
            font-family:微软雅黑;
        }
        """)

        self.init_ui()

        # 先打开程序，再后台扫描
        QTimer.singleShot(300, self.scan_server)

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(3000)

    # 状态提醒
    def show_info(self, text):
        self.status.setText(text)

    # ---------------------
    # UI
    # ---------------------
    def init_ui(self):
        main = QVBoxLayout(self)

        title = QLabel("📡 热点监控中心 Ultra")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            font-size:32px;
            font-weight:800;
            padding:18px;
            color:#ffffff;
        """)
        main.addWidget(title)

        body = QHBoxLayout()

        left = QVBoxLayout()

        self.batteryCircle = CircleBattery()
        left.addWidget(self.batteryCircle)

        self.status = QLabel("正在连接设备...")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet("""
            font-size:18px;
            color:#00ffaa;
            padding:10px;
        """)
        left.addWidget(self.status)

        body.addLayout(left, 1)

        right = QGridLayout()
        right.setSpacing(15)

        self.c1 = Card("连接状态")
        self.c2 = Card("手机温度")
        self.c3 = Card("充电状态")
        self.c4 = Card("风险等级")
        self.c5 = Card("服务器地址")
        self.c6 = Card("更新时间")

        right.addWidget(self.c1, 0, 0)
        right.addWidget(self.c2, 0, 1)
        right.addWidget(self.c3, 1, 0)
        right.addWidget(self.c4, 1, 1)
        right.addWidget(self.c5, 2, 0)
        right.addWidget(self.c6, 2, 1)

        body.addLayout(right, 2)

        main.addLayout(body)

        self.graph = pg.PlotWidget()
        self.graph.setBackground("#111")
        self.graph.showGrid(x=True, y=True)
        self.graph.addLegend()

        self.line1 = self.graph.plot(
            pen=pg.mkPen("#00ff88", width=3),
            name="电量%"
        )

        self.line2 = self.graph.plot(
            pen=pg.mkPen("#ffaa00", width=3),
            name="温度℃"
        )

        main.addWidget(self.graph)

    # ---------------------
    # 扫描服务器
    # ---------------------
    def scan_server(self):
        self.scan = ScanThread()
        self.scan.found.connect(self.server_found)
        self.scan.info.connect(self.show_info)
        self.scan.start()

    def server_found(self, url):
        self.api = url
        self.status.setText("🟢 已连接手机设备")
        self.c5.setValue(url.replace("http://", ""), "#00ff88")

    # ---------------------
    # 更新数据
    # ---------------------
    def update_data(self):
        from datetime import datetime

        if not self.api:
            return

        try:
            r = requests.get(self.api, timeout=2)
            data = r.json()

            battery = data.get("percentage", 0)
            temp = data.get("temperature", 0)
            charge = data.get("status", "")

            self.batteryCircle.setValue(battery)
            self.c1.setValue("在线", "#00ff88")

            if temp >= 45:
                risk = "危险高温"
                tcolor = "#ff4444"
            elif temp >= 40:
                risk = "偏热"
                tcolor = "#ffaa00"
            else:
                risk = "正常"
                tcolor = "#00ff88"

            self.c2.setValue(f"{temp} ℃", tcolor)
            self.c4.setValue(risk, tcolor)

            if data.get("plugged") != "UNPLUGGED":
                self.c3.setValue("充电中", "#00ff88")
            else:
                self.c3.setValue("未充电", "#ccc")

            now = datetime.now().strftime("%H:%M:%S")
            self.c6.setValue(now, "#66ccff")

            self.battery_history.append(battery)
            self.temp_history.append(temp)

            self.line1.setData(list(self.battery_history))
            self.line2.setData(list(self.temp_history))

        except:
            self.c1.setValue("离线", "#ff4444")
            self.status.setText("🔴 连接断开，自动重连中...")
            self.api = None
            self.scan_server()


# =========================
# 启动
# =========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = Window()
    win.show()
    sys.exit(app.exec())