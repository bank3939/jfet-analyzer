"""Flask Web UI for Lab 06 — FET Bias & Q-Point Analyzer.

Run: python app.py  (then open http://127.0.0.1:5000)
"""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request

from src.fet_engine import ALLOWED_BIAS, BIAS_METHODS, DEVICES, PRESETS, graph_data, solve
from src.schematic import build_schematic

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True


@app.route("/")
def index():
    return render_template(
        "index.html",
        devices=DEVICES,
        bias_methods=BIAS_METHODS,
        allowed_bias=ALLOWED_BIAS,
        presets=PRESETS,
    )


@app.route("/api/analyze", methods=["POST"])
def analyze():
    payload = request.get_json(force=True) or {}
    device = payload.get("device", "jfet")
    bias = payload.get("bias", "self")
    params = payload.get("params") or {}
    result = solve(device, bias, params)
    body = result.as_dict()
    try:
        body["graph"] = graph_data(device, bias, params, result)
        body["schematic"] = build_schematic(device, bias, params)
    except (ValueError, ZeroDivisionError) as exc:
        body["status"] = "invalid_input"
        body["valid"] = False
        body["warning"] = str(exc)
        body["graph"] = None
        body["schematic"] = None
    return jsonify(body)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
