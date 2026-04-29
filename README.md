# 📱 Android 热点监控中心：Ultra X 旗舰版

> **全系统数据透视的终极方案** —— 基于 **Python + Flask + psutil** 打造，配合 Windows 桌面端的毛玻璃拟态面板，实时掌握安卓热点机的每一项核心状态。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![PyQt6](https://img.shields.io/badge/PyQt6-Flagship_UI-orange)
![Windows](https://img.shields.io/badge/Windows-11_Style-blue)
![Android](https://img.shields.io/badge/Android-Termux-success)

---

# ✨ 旗舰版全量特性

✅ **底层硬件监控**：实时精确读取 CPU 负载与 RAM 内存占用 (`psutil` 驱动)  
✅ **网络吞吐统计**：精确计算本次运行的上传、下载及总消耗流量  
✅ **电池健康透视**：支持电量、核心温度、充电状态 (`DISCHARGING` / `CHARGING`) 联合检测  
✅ **存储空间感知**：实时读取安卓根目录磁盘使用率  
✅ **PyQt6 豪华仪表盘**：桌面端自动渲染数据并绘制动态趋势曲线  

---

# 📲 一、 安卓端部署（数据源采集）

为了完美适配旗舰版的各项数据源，手机端需要通过 `psutil` 和 `termux-api` 联合采集硬件信息。

### 1. 安装系统环境
打开手机端 **Termux**，依次执行以下命令：
```bash
# 更新软件源
pkg update -y && pkg upgrade -y

# 安装 Python 和 Termux 原生 API 桥接库
pkg install python termux-api -y

# 安装 Python 依赖（Flask 用于 Web 服务，psutil 用于读取系统底层数据）
pip install flask psutil
2. 编写旗舰版接口服务
在 Termux 中创建项目文件夹并写入代码：

Bash
mkdir ~/hotspot-monitor
cd ~/hotspot-monitor
nano app.py
将以下完整代码粘贴进去（按 Ctrl+O 回车保存，Ctrl+X 退出）：

Python
# app.py
# 安卓手机端旗舰版（Termux运行）

from flask import Flask, jsonify
import subprocess
import json
import psutil
import shutil
import time

app = Flask(__name__)


# -------------------------
# 获取电池信息
# -------------------------
def get_battery():
    try:
        result = subprocess.check_output(
            ["termux-battery-status"]
        ).decode("utf-8")

        data = json.loads(result)

        return {
            "percentage": data.get("percentage", 0),
            "temperature": data.get("temperature", 0),
            "status": data.get("status", ""),
            "plugged": data.get("plugged", "")
        }

    except:
        return {
            "percentage": 0,
            "temperature": 0,
            "status": "unknown",
            "plugged": "unknown"
        }


# -------------------------
# CPU
# -------------------------
def get_cpu():
    try:
        return psutil.cpu_percent(interval=0.5)
    except:
        return 0


# -------------------------
# 内存
# -------------------------
def get_ram():
    try:
        return psutil.virtual_memory().percent
    except:
        return 0


# -------------------------
# 存储空间
# -------------------------
def get_storage():
    try:
        total, used, free = shutil.disk_usage("/")
        return round(used / total * 100, 1)
    except:
        return 0


# -------------------------
# 网络流量
# -------------------------
net0 = psutil.net_io_counters()
start_sent = net0.bytes_sent
start_recv = net0.bytes_recv


def get_traffic():
    try:
        net = psutil.net_io_counters()

        up = (net.bytes_sent - start_sent) / 1024 / 1024
        down = (net.bytes_recv - start_recv) / 1024 / 1024

        return {
            "upload": round(up, 1),
            "download": round(down, 1),
            "total": round(up + down, 1)
        }

    except:
        return {
            "upload": 0,
            "download": 0,
            "total": 0
        }


# -------------------------
# API
# -------------------------
@app.route("/")
def home():
    battery = get_battery()
    traffic = get_traffic()

    return jsonify({
        "percentage": battery["percentage"],
        "temperature": battery["temperature"],
        "status": battery["status"],
        "plugged": battery["plugged"],

        "cpu": get_cpu(),
        "ram": get_ram(),
        "storage": get_storage(),

        "upload": traffic["upload"],
        "download": traffic["download"],
        "traffic": traffic["total"],

        "time": time.strftime("%H:%M:%S")
    })


# -------------------------
# 启动
# -------------------------
app.run(
    host="0.0.0.0",
    port=5000
)
3. 启动后台监控服务
在 Termux 中执行：

Bash
python app.py
看到 Running on http://0.0.0.0:5000 字样即代表手机端接口启动成功，静待桌面端拉取数据。

💻 二、 Windows 端部署（UI 面板）
1. 安装旗舰版 UI 依赖
在你的 Windows 电脑上打开 CMD 或 PowerShell 执行：

Bash
pip install PyQt6 requests pyqtgraph
2. 运行监控中心
将配套的桌面端代码保存为 main.py，然后运行：

Bash
python main.py
程序会自动扫描局域网网关（你的手机热点 IP）并建立连接。

📡 附录：API 数据结构响应示例
如果你想基于此开发其他端的面板，可以直接请求 http://手机IP:5000/，将返回如下 JSON 标准格式：

JSON
{
  "cpu": 12.5,
  "download": 45.2,
  "percentage": 82,
  "plugged": "UNPLUGGED",
  "ram": 64.3,
  "status": "DISCHARGING",
  "storage": 88.1,
  "temperature": 38.5,
  "time": "14:23:05",
  "traffic": 56.4,
  "upload": 11.2
}