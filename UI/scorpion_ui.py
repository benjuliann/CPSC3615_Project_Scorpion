"""
scorpion_ui.py - simple Tkinter control panel for the scorpion MIPS arm.

Launches your controller (MARS running scorpion.asm, or the C reference) as a
subprocess, sends it the same keys you would type (q/a w/s e/d r/f t/g y/h),
and shows the current pulse for each joint from the "J<id>:<pulse_us>" lines it prints.

"""

import queue
import re
import shlex
import subprocess
import threading
import tkinter as tk
from tkinter import ttk

JOINTS = ["Base", "Shoulder", "Elbow", "Wrist pitch", "Wrist roll", "Gripper"]
START_US = [1500, 2100, 900, 1500, 1500, 700]
UP_KEYS = "qwerty"
DOWN_KEYS = "asdfgh"
GREEN, GREEN_DARK = "#2e9e4f", "#237a3c"   # + buttons
RED, RED_DARK = "#d64545", "#a93434"       # - buttons

def pulse_to_angle(pulse):
    return (pulse - 500) * 180 / 2000 

class ArmUi(tk.Tk):
     def __init__(self):
        super().__init__()
        self.title("Scorpion Arm Controller UI")
        self.resizable(False, False)
        self.proc = None
        self.out_q = queue.Queue()






if __name__ == "__main__":
    ArmUI().mainloop()