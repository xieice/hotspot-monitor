# -*- coding: utf-8 -*-
# HotPot Monitor Ultra X Stable PRO (UI Flagship Edition)
# 核心逻辑：保持原版极度稳定
# UI升级：亚克力毛玻璃拟态、圆角线帽、平滑阴影、图表区域填充
# pip install PyQt6 requests pyqtgraph

import sys
import re
import subprocess
import requests
from collections import deque

from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QGridLayout, QFrame, QPushButton,
    QMessageBox, QGraphicsDropShadowEffect
)

import pyqtgraph as pg


# =========================
# 配置 (保持不变)
# =========================
PORT = 5000
TIMEOUT = 1
MAX_POINTS = 60


# =========================
# 后台请求线程 (保持不变)
# =========================
class FetchThread(QThread):
    success = pyqtSignal(dict)
    fail = pyqtSignal()

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        try:
            r = requests.get(self.url, timeout=TIMEOUT)
            self.success.emit(r.json())
        except:
            self.fail.emit()


# =========================
# 电量圆环（旗舰拟态版）
# =========================
class CircleBattery(QWidget):
    def __init__(self):
        super().__init__()
        self.value = 0
        self.setMinimumSize(280, 280)

        # 为圆环本身添加柔和阴影增强立体感
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 15))
        self.setGraphicsEffect(shadow)

    def setValue(self, val):
        self.value = val
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(30, 30, -30, -30)

        # 背景环 (稍微半透明)
        pen = QPen(QColor(233, 233, 238, 150), 18)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap) # 高级感来源：圆角线帽
        p.setPen(pen)
        p.drawEllipse(rect)

        # 进度颜色
        if self.value <= 20:
            color = QColor("#ff3b30")
        elif self.value <= 50:
            color = QColor("#ff9500")
        else:
            color = QColor("#34c759")

        pen = QPen(color, 18)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap) # 高级感来源：圆角线帽
        p.setPen(pen)

        angle = int(360 * self.value / 100)
        p.drawArc(rect, 90 * 16, -angle * 16)

        # 居中大数字
        p.setPen(QColor("#1c1c1e"))
        p.setFont(QFont("Segoe UI", 38, QFont.Weight.Bold))
        p.drawText(self.rect().adjusted(0, -10, 0, 0), Qt.AlignmentFlag.AlignCenter, f"{self.value}%")

        # 底部小字
        p.setPen(QColor("#8e8e93"))
        p.setFont(QFont("Segoe UI", 11, QFont.Weight.Medium))
        p.drawText(self.rect().adjusted(0, 70, 0, 0), Qt.AlignmentFlag.AlignCenter, "Current Battery")


# =========================
# 毛玻璃卡片组件 (Glassmorphism)
# =========================
class Card(QFrame):
    def __init__(self, title):
        super().__init__()

        self.setMinimumHeight(130)
        
        # 核心：半透明背景 + 纯白高光边框模拟毛玻璃
        self.setStyleSheet("""
        QFrame {
            background-color: rgba(255, 255, 255, 0.55); 
            border-radius: 24px;
            border: 1px solid rgba(255, 255, 255, 0.9);
        }
        """)

        # 弥散阴影
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 12))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)

        self.title = QLabel(title)
        self.title.setStyleSheet("""
            color: #6e6e73;
            font-family: 'Segoe UI', 'Microsoft YaHei';
            font-size: 15px;
            font-weight: 600;
            background: transparent;
            border: none;
        """)

        self.value = QLabel("--")
        self.value.setStyleSheet("""
            color: #1d1d1f;
            font-family: 'Segoe UI', 'Microsoft YaHei';
            font-size: 34px;
            font-weight: 800;
            background: transparent;
            border: none;
        """)

        layout.addWidget(self.title)
        layout.addStretch()
        layout.addWidget(self.value)

    def setValue(self, text, color="#1d1d1f"):
        self.value.setText(str(text))
        self.value.setStyleSheet(f"""
            color: {color};
            font-family: 'Segoe UI', 'Microsoft YaHei';
            font-size: 34px;
            font-weight: 800;
            background: transparent;
            border: none;
        """)


# =========================
# 主窗口 (全局重构)
# =========================
class Window(QWidget):
    def __init__(self):
        super().__init__()

        self.api = None
        self.fetching = False
        self.last_low_battery = False
        self.last_hot = False

        self.battery_history = deque(maxlen=MAX_POINTS)
        self.temp_history = deque(maxlen=MAX_POINTS)

        self.setWindowTitle("HotPot Monitor Ultra X Stable PRO")
        self.resize(1500, 920)
        
        # 设定 ObjectName，确保全局渐变背景只作用于主窗口，不污染子控件
        self.setObjectName("MainWindow")
        
        # 高级光影渐变背景 (macOS 风格)
        self.setStyleSheet("""
        QWidget#MainWindow {
            background: qlineargradient(
                x1: 0, y1: 0, x2: 1, y2: 1,
                stop: 0 #e0eafc, 
                stop: 1 #cfdef3
            );
        }
        """)

        self.init_ui()

        # 秒开后连接
        QTimer.singleShot(300, self.auto_connect)

        # 每3分钟自动刷新
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(180000)

    # ---------------------
    # UI 排版
    # ---------------------
    def init_ui(self):
        main = QVBoxLayout(self)
        main.setContentsMargins(40, 40, 40, 40)
        main.setSpacing(20)

        # 顶部标题栏区域
        header_layout = QVBoxLayout()
        
        title = QLabel("HotPot Monitor Ultra X")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        title.setStyleSheet("""
            font-family: 'Segoe UI', 'Microsoft YaHei';
            font-size: 46px;
            font-weight: 900;
            color: #1d1d1f;
            letter-spacing: -1px;
        """)
        
        self.status = QLabel("准备连接设备...")
        self.status.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.status.setStyleSheet("""
            font-family: 'Segoe UI', 'Microsoft YaHei';
            font-size: 18px;
            color: #0066cc;
            font-weight: 600;
            margin-top: 5px;
        """)
        
        header_layout.addWidget(title)
        header_layout.addWidget(self.status)
        main.addLayout(header_layout)
        main.addSpacing(20)

        body = QHBoxLayout()
        body.setSpacing(30)

        # 左侧控制面板 (圆环 + 按钮)
        left_panel = QFrame()
        left_panel.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.4); 
                border-radius: 30px;
                border: 1px solid rgba(255, 255, 255, 0.8);
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(30, 40, 30, 40)
        left_layout.setSpacing(20)

        self.circle = CircleBattery()
        left_layout.addWidget(self.circle, alignment=Qt.AlignmentFlag.AlignCenter)
        left_layout.addStretch()

        self.btn_refresh = QPushButton("立即刷新")
        self.btn_scan = QPushButton("重新连接")

        self.btn_refresh.clicked.connect(self.update_data)
        self.btn_scan.clicked.connect(self.auto_connect)

        # 高级质感按钮
        btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #007aff, stop:1 #0056b3);
                color: white;
                border: none;
                border-radius: 20px;
                font-family: 'Segoe UI', 'Microsoft YaHei';
                font-size: 18px;
                font-weight: 700;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1a8cff, stop:1 #0066cc);
            }
            QPushButton:pressed {
                background: #004080;
            }
        """
        for btn in [self.btn_refresh, self.btn_scan]:
            btn.setFixedHeight(60)
            btn.setStyleSheet(btn_style)
            # 给按钮也加上阴影
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(15)
            shadow.setOffset(0, 5)
            shadow.setColor(QColor(0, 122, 255, 80))
            btn.setGraphicsEffect(shadow)
            left_layout.addWidget(btn)

        body.addWidget(left_panel, 1)

        # 右侧数据区 (卡片 + 图表)
        right = QVBoxLayout()
        right.setSpacing(20)

        grid = QGridLayout()
        grid.setSpacing(20)

        self.c1 = Card("连接状态")
        self.c2 = Card("核心温度")
        self.c3 = Card("处理器负载")
        self.c4 = Card("运行内存")
        self.c5 = Card("网络吞吐")
        self.c6 = Card("同步时间")

        cards = [self.c1, self.c2, self.c3, self.c4, self.c5, self.c6]
        pos = [(0,0),(0,1),(0,2),(1,0),(1,1),(1,2)]

        for card, p in zip(cards, pos):
            grid.addWidget(card, p[0], p[1])

        right.addLayout(grid)

        # 图表区域毛玻璃化包装
        graph_container = QFrame()
        graph_container.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 0.4); 
                border-radius: 24px;
                border: 1px solid rgba(255, 255, 255, 0.8);
            }
        """)
        graph_layout = QVBoxLayout(graph_container)
        graph_layout.setContentsMargins(15, 15, 15, 15)

        self.graph = pg.PlotWidget()
        self.graph.setBackground(QColor(0, 0, 0, 0)) # 背景全透明
        self.graph.showGrid(x=True, y=True, alpha=0.1) # 极淡的网格线
        
        # 隐藏外围边框
        self.graph.getPlotItem().hideAxis('top')
        self.graph.getPlotItem().hideAxis('right')
        self.graph.getPlotItem().hideButtons()
        self.graph.getPlotItem().setMenuEnabled(False)

        # 核心：带透明渐变填充的线图 (Dashboard 仪表盘风格)
        self.line1 = self.graph.plot(
            pen=pg.mkPen("#34c759", width=4),
            fillLevel=0, 
            fillBrush=pg.mkBrush(52, 199, 89, 40) # 绿色区域填充
        )
        self.line2 = self.graph.plot(
            pen=pg.mkPen("#007aff", width=4), # 温度改用科技蓝
            fillLevel=0, 
            fillBrush=pg.mkBrush(0, 122, 255, 40) # 蓝色区域填充
        )

        graph_layout.addWidget(self.graph)
        right.addWidget(graph_container)
        
        # 右侧面板占比更大
        body.addLayout(right, 3) 
        main.addLayout(body)

    # ---------------------
    # 获取 WLAN 网关 (逻辑保持不变)
    # ---------------------
    def get_gateway(self):
        try:
            text = subprocess.check_output(
                "ipconfig",
                shell=True,
                encoding="gbk",
                errors="ignore"
            )

            section = text.split("无线局域网适配器 WLAN")[-1]
            ips = re.findall(r"\d+\.\d+\.\d+\.\d+", section)

            for ip in ips:
                if ip.startswith("192.") or ip.startswith("10."):
                    if ip.endswith(".1") or ip.endswith(".24"):
                        return ip

            for ip in ips:
                if ip.startswith("192.") or ip.startswith("10."):
                    return ip
        except:
            pass

        return None

    # ---------------------
    # 自动连接 (逻辑保持不变)
    # ---------------------
    def auto_connect(self):
        ip = self.get_gateway()

        if not ip:
            self.status.setText("❌ 未找到热点网关，请检查连接")
            self.status.setStyleSheet("color: #ff3b30; font-weight: 600; font-size: 18px;")
            return

        self.api = f"http://{ip}:{PORT}"
        self.status.setText(f"🔎 正在连接极速节点 {ip} ...")
        self.status.setStyleSheet("color: #007aff; font-weight: 600; font-size: 18px;")

        self.update_data()

    # ---------------------
    # 后台刷新 (逻辑保持不变)
    # ---------------------
    def update_data(self):
        if not self.api:
            return

        if self.fetching:
            return

        self.fetching = True

        self.thread = FetchThread(self.api)
        self.thread.success.connect(self.on_success)
        self.thread.fail.connect(self.on_fail)
        self.thread.start()

    # ---------------------
    # 成功 (逻辑保持不变)
    # ---------------------
    def on_success(self, data):
        self.fetching = False

        battery = int(data.get("percentage", 0))
        temp = float(data.get("temperature", 0))

        self.circle.setValue(battery)

        self.c1.setValue("在线连通", "#34c759")
        self.c2.setValue(f"{temp} ℃")
        self.c3.setValue(f'{data.get("cpu",0)} %')
        self.c4.setValue(f'{data.get("ram",0)} %')
        self.c5.setValue(f'{data.get("traffic",0)} MB')
        self.c6.setValue(data.get("time","--"))

        self.status.setText("🟢 设备已安全接入")
        self.status.setStyleSheet("color: #34c759; font-weight: 600; font-size: 18px;")

        # 电量预警
        if battery <= 20:
            if not self.last_low_battery:
                QMessageBox.warning(self, "低电量提醒", "手机电量低于20%")
                self.last_low_battery = True
        else:
            self.last_low_battery = False

        # 温度预警
        if temp >= 45:
            if not self.last_hot:
                QMessageBox.warning(self, "高温提醒", "手机温度过高")
                self.last_hot = True
        else:
            self.last_hot = False

        self.battery_history.append(battery)
        self.temp_history.append(temp)

        self.line1.setData(list(self.battery_history))
        self.line2.setData(list(self.temp_history))

    # ---------------------
    # 失败 (逻辑保持不变)
    # ---------------------
    def on_fail(self):
        self.fetching = False
        self.c1.setValue("脱机离线", "#ff3b30")
        self.status.setText("🔴 连接中断，系统将在10秒后重试")
        self.status.setStyleSheet("color: #ff3b30; font-weight: 600; font-size: 18px;")

        QTimer.singleShot(10000, self.auto_connect)


# =========================
# 启动
# =========================
if __name__ == "__main__":
    # 开启高分屏支持
    if hasattr(Qt.ApplicationAttribute, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt.ApplicationAttribute, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    win = Window()
    win.show()
    sys.exit(app.exec())