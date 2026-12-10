def init():
    viewer_init()
animation = None

class Servo:
    def __init__(self,channel,actuation_range=2):
        self.channel = channel
        self._angle = 60.1
    @property
    def angle(self):
        return self._angle

    @angle.setter
    def angle(self,angle):
        self._angle = angle
        self._callback()

    def _callback(self):
        print(f"SIM // SERVO {self.channel} ANGLE: {self._angle}")
        update_angle(self.channel-1, self._angle)





class PCA9685:
    def __init__(self,i2c):
        self.channels = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15]
        self.frequency = None




# pico led
def off():
    print("SIM // LED: OFF")
def on():
    print("SIM // LED: ON")

# wifi
def country(co):
    print(f"SIM // Country set as: {co}")
STA_IF = None

class WLAN:
    def __init__(self,sta):
        pass
    def active(self,status):
        pass
    def config(self, pm=None):
        pass
    def connect(self, ssid, password=None):
        pass
    def isconnected(self):
        return True
    def ifconfig(self):
        return ["SIM // Fake IP Addr"]



# SIM CODE

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# Robot dimensions
dh = {
    "L1": 140,
    "L2": 190,
    "L3": 119,
    "base_height": 70
}

# [base, shoulder, elbow, wrist, wrist_pitch, roll]
_angles = np.zeros(6)


def viewer_init():
    global fig, ax, arm

    plt.ion()

    fig = plt.figure("Robot Viewer")
    ax = fig.add_subplot(111, projection="3d")

    limit = dh["L1"] + dh["L2"] + dh["L3"]

    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(0, limit + dh["base_height"])
    ax.set_box_aspect([1, 1, 1])

    arm, = ax.plot([], [], [], "o-", linewidth=5)

    plt.show(block=False)
    plt.pause(0.1)


def update_angle(joint, angle):
    global _angles

    _angles[joint] = angle

    base, shoulder, elbow, wrist, wrist_pitch, roll = np.radians(_angles)

    R = np.array([
        [np.cos(base), -np.sin(base), 0],
        [np.sin(base), np.cos(base), 0],
        [0, 0, 1]
    ])

    p = np.array([0., 0., dh["base_height"]])
    points = [np.zeros(3), p.copy()]

    for a, length in zip(
        [shoulder, elbow, wrist, wrist_pitch],
        [dh["L1"], dh["L2"], dh["L3"], 0]
    ):
        c, s = np.cos(a), np.sin(a)

        Ry = np.array([
            [c, 0, s],
            [0, 1, 0],
            [-s, 0, c]
        ])

        R = R @ Ry
        p = p + R @ np.array([length, 0, 0])
        points.append(p.copy())

    points = np.array(points)

    arm.set_data(points[:, 0], points[:, 1])
    arm.set_3d_properties(points[:, 2])

    fig.canvas.draw_idle()
    fig.canvas.flush_events()
    plt.pause(0.001)