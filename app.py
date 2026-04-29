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