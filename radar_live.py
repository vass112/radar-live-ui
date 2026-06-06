import serial
import threading
import queue
import math
from datetime import datetime
import tkinter as tk
from tkinter import ttk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ---------------- CONFIG ----------------
SERIAL_PORT = "COM12"
BAUD_RATE = 115200

MAX_RANGE_M = 8.0
FOV_DEG = 60
MAX_POINTS = 200

COLORS = ["red", "cyan", "yellow", "lime", "magenta"]
# ----------------------------------------

# ---------- SERIAL QUEUE ----------
data_queue = queue.Queue()

# ---------- SERIAL THREAD ----------
def serial_reader():
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    while True:
        line = ser.readline().decode(errors="ignore").strip()
        if not line:
            continue

        parts = line.split(",")
        if len(parts) != 4:
            continue

        try:
            tid = int(parts[0])
            dist = float(parts[1])
            vel  = float(parts[2])
            ang  = float(parts[3])
        except ValueError:
            continue

        data_queue.put((tid, dist, vel, ang, datetime.now()))

threading.Thread(target=serial_reader, daemon=True).start()

# ---------- UI ----------
root = tk.Tk()
root.title("RD03D Radar UI (Debug-Stable)")
root.geometry("1200x700")

# ---------- DATA STORE (MAIN THREAD ONLY) ----------
tracks = {}

# ---------- RADAR ----------
radar_fig = plt.Figure(figsize=(4.5, 4.5))
radar_ax = radar_fig.add_subplot(111, polar=True)

radar_ax.set_theta_zero_location("N")
radar_ax.set_theta_direction(-1)
radar_ax.set_thetamin(-FOV_DEG/2)
radar_ax.set_thetamax(FOV_DEG/2)
radar_ax.set_rmax(MAX_RANGE_M)
radar_ax.set_rticks([2,4,6,8])
radar_ax.grid(True)

radar_canvas = FigureCanvasTkAgg(radar_fig, master=root)
radar_canvas.get_tk_widget().pack(side="left", padx=10, pady=10)

# ---------- GRAPH ----------
fig_ts, ax_ts = plt.subplots(figsize=(6,4))
ax_ts.set_xlabel("Time")
ax_ts.set_ylabel("Distance (m)")
ax_ts.grid(True)

canvas_ts = FigureCanvasTkAgg(fig_ts, master=root)
canvas_ts.get_tk_widget().pack(side="right", fill="both", expand=True)

# ---------- UPDATE LOOP ----------
def update_ui():
    # Consume serial data safely
    while not data_queue.empty():
        tid, dist, vel, ang, ts = data_queue.get()

        if tid not in tracks:
            tracks[tid] = {
                "timestamps": [],
                "distance": [],
                "angle": [],
                "color": COLORS[(tid-1) % len(COLORS)]
            }

        t = tracks[tid]
        t["timestamps"].append(ts)
        t["distance"].append(dist)
        t["angle"].append(ang)

        if len(t["timestamps"]) > MAX_POINTS:
            t["timestamps"].pop(0)
            t["distance"].pop(0)
            t["angle"].pop(0)

    # ----- Radar -----
    radar_ax.clear()
    radar_ax.set_theta_zero_location("N")
    radar_ax.set_theta_direction(-1)
    radar_ax.set_thetamin(-FOV_DEG/2)
    radar_ax.set_thetamax(FOV_DEG/2)
    radar_ax.set_rmax(MAX_RANGE_M)
    radar_ax.set_rticks([2,4,6,8])
    radar_ax.grid(True)

    for tid, t in tracks.items():
        r = t["distance"][-1]
        theta = math.radians(90 - t["angle"][-1])  # correct mapping

        if 0 < r <= MAX_RANGE_M:
            radar_ax.scatter(theta, r, s=80, color=t["color"])
            radar_ax.text(theta, r, f"ID {tid}", fontsize=8)

    radar_canvas.draw_idle()

    # ----- Graph -----
    ax_ts.clear()
    ax_ts.grid(True)

    for tid, t in tracks.items():
        ax_ts.plot(t["timestamps"], t["distance"],
                   label=f"ID {tid}", color=t["color"])

    if tracks:
        ax_ts.legend()

    canvas_ts.draw_idle()

    root.after(200, update_ui)

update_ui()
root.mainloop()
