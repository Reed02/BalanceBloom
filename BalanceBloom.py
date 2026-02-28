# Importing Libraries that we wanna use
# Import pygame and tkinter
# numpy as np
# matplotlib.pyplot as plt
# import math
import serial
import time
import threading
import tkinter as tk

norm = 0

def read_serial():
    global norm
    ser = serial.Serial('/dev/cu.usbmodem101', 115200, timeout=1)
    labels = None

    while True:
        try:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            if not line or line.startswith('#'):
                continue

            parts = line.split(',')

            if labels is None:
                try:
                    [float(p) for p in parts]
                    # no header came — assume baseline,norm
                    labels = ['baseline', 'norm']
                except ValueError:
                    labels = [p.strip() for p in parts]
                    continue

            try:
                data = {label: float(val) for label, val in zip(labels, parts)}
                norm = min(max(data.get('norm', 0), 0), 1)
            except ValueError:
                pass

        except (OSError, serial.SerialException) as e:
            print(f"[Serial error] {e}")
            break

threading.Thread(target=read_serial, daemon=True).start()








root = tk.Tk()
canvas = tk.Canvas(root, width=400, height=400, bg='black')
canvas.pack()
ball = canvas.create_oval(180, 180, 220, 220, fill='white')


def game_loop():
    y = 200 - int(norm * 150)
    canvas.coords(ball, 180, y, 220, y + 40)
    root.after(16, game_loop)

game_loop()
root.mainloop()



# Create a Blank GUI screen (Gabo, Forrest, Olivia)






# Creating backgrounds, colors, shapes, etc. (Rose, Cooper)
