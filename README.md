# 📱 Android 热点监控中心

> 一个基于 **Python + PyQt6** 打造的桌面监控面板，可在 **Windows 11** 上实时查看作为热点共享网络的安卓手机状态。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-GUI-green)
![Windows](https://img.shields.io/badge/Windows-11-blue)
![Android](https://img.shields.io/badge/Android-Termux-success)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

# ✨ 功能特性

✅ 实时检测手机热点在线 / 离线状态  
✅ 实时显示安卓手机电量  
✅ 实时显示手机温度  
✅ 检测是否正在充电  
✅ 高温风险提醒  
✅ PyQt6 豪华仪表盘界面  
✅ 自动刷新状态数据  
✅ 局域网本地通信，无需云端  

---

# 🖥 界面预览

```text
📡 Android 热点监控中心

连接状态     ：在线
手机电量     ：79%
手机温度     ：36.8℃
充电状态     ：否
风险等级     ：正常
更新时间     ：09:48:20

Android-Hotspot-Monitor/
│── main.py              # Windows 桌面端程序
│── app.py               # 安卓手机端接口服务
│── requirements.txt
│── README.md

📲 安卓端部署（手机）

一、安装应用
建议使用 F-Droid 安装：
Termux
Termux:API

二、打开 Termux 执行
pkg update -y

pkg upgrade -y

pkg install python termux-api -y

pip install flask

三、验证接口是否正常
termux-battery-status

正常会返回：

{
  "percentage": 79,
  "temperature": 36.8,
  "status": "DISCHARGING"
}

说明已成功获取：
电量
温度
充电状态

四、创建 app.py 
mkdir ~/hotspot-monitor
cd ~/hotspot-monitor
nano app.py

写入一下内容：

from flask import Flask
import subprocess

app = Flask(__name__)

@app.route("/")
def home():
    return subprocess.check_output(
        ["termux-battery-status"]
    ).decode()

app.run(host="0.0.0.0", port=5000)


五、启动接口服务
python app.py

看到：

Running on http://0.0.0.0:5000

即代表运行成功。



💻 Windows 端部署（电脑）
一、安装依赖
pip install PyQt6 requests

二、修改桌面端源码
编辑 main.py：

def scan_server(self):
        common_ips = [
            "192.168.43.1",
            "192.168.3.1",
            "192.168.1.1",
            "192.168.137.1"
        ]

改成你的手机热点网关 IP。否则自动扫描非常耗费时间。

三、启动桌面监控程序
python main.py
🌡 温度风险判定
温度区间	状态
< 40℃	正常
40℃ ~ 44℃	偏热
≥ 45℃	危险高温
🚀 后续可扩展功能
📶 WiFi 信号强度显示
📊 实时网速图表
🔔 低电量提醒
🌙 深色 / 浅色主题切换
📈 温度历史曲线
📱 多设备监控
📦 打包 EXE 发布版
🛠 技术栈
Python
PyQt6
Flask
Termux API
Requests