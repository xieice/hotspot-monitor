# nano app.py


from flask import Flask
import subprocess

app = Flask(__name__)

@app.route("/")
def home():
    return subprocess.check_output(
        ["termux-battery-status"]
    ).decode()

app.run(host="0.0.0.0", port=5000)