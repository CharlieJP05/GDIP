def init(
    dh_config=None,
    home_angles=(0, 90, -90, 0),
    servo_home=(60, 60, 60, 60),
    directions=(1, 1, 1, 1),
):
    global dh, _home_angles, _servo_home, _directions, _angles
    if dh_config is not None:
        dh = dict(dh_config)
    _home_angles = tuple(home_angles)
    _servo_home = tuple(servo_home)
    _directions = tuple(directions)
    _angles = np.array([*_servo_home, 60.0, 60.0], dtype=float)
    viewer_init()
    _render_arm()
animation = None

VERBOSE = False

class Servo:
    def __init__(self,channel,actuation_range=120):
        self.channel = channel
        self._angle = 60.0
    @property
    def angle(self):
        return self._angle

    @angle.setter
    def angle(self,angle):
        self._angle = angle
        self._callback()

    def _callback(self):
        if VERBOSE:
            print(f"SIM // SERVO {self.channel} ANGLE: {self._angle}")
        update_angle(self.channel-1, self._angle)





class PCA9685:
    def __init__(self,i2c):
        self.channels = list(range(1, 17))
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

# [base, shoulder, elbow, pitch, roll, grip]
_home_angles = (0, 90, -90, 0)
_servo_home = (60, 60, 60, 60)
_directions = (1, 1, 1, 1)
_angles = np.array([60.0, 60.0, 60.0, 60.0, 60.0, 60.0], dtype=float)
_batch_depth = 0
_dirty = False
fig = None
ax = None
arm = None


def begin_batch():
    global _batch_depth
    _batch_depth += 1


def end_batch():
    global _batch_depth, _dirty
    if _batch_depth > 0:
        _batch_depth -= 1
    if _batch_depth == 0 and _dirty:
        _dirty = False
        _render_arm()


def viewer_init():
    global fig, ax, arm

    plt.ion()

    fig = plt.figure("Robot Viewer")
    ax = fig.add_subplot(111, projection="3d")

    limit = dh["L1"] + dh["L2"] + dh["L3"]

    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(0, limit + dh["base_height"])
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")
    ax.set_box_aspect([1, 1, 1])

    arm, = ax.plot([], [], [], "o-", linewidth=5)

    plt.show(block=False)
    plt.pause(0.1)


def compute_points():
    joint_deg = [
        joint_home + (servo - servo_home) / direction
        for servo, joint_home, servo_home, direction in zip(
            _angles[:4], _home_angles, _servo_home, _directions
        )
    ]
    base, shoulder, elbow, pitch = np.radians(joint_deg)

    R = np.array([
        [np.cos(base), -np.sin(base), 0],
        [np.sin(base), np.cos(base), 0],
        [0, 0, 1]
    ])

    p = np.array([0., 0., dh["base_height"]])
    points = [np.zeros(3), p.copy()]

    for a, length in zip(
        [shoulder, elbow, pitch],
        [dh["L1"], dh["L2"], dh["L3"]]
    ):
        c, s = np.cos(a), np.sin(a)

        # Positive elevation pitches +X upward toward +Z (rotation by -a about +Y)
        Ry = np.array([
            [c, 0, -s],
            [0, 1, 0],
            [s, 0, c]
        ])

        R = R @ Ry
        p = p + R @ np.array([length, 0, 0])
        points.append(p.copy())

    return np.array(points)


def _render_arm():
    if arm is None or fig is None:
        return
    points = compute_points()

    arm.set_data_3d(points[:, 0], points[:, 1], points[:, 2])

    fig.canvas.draw()
    fig.canvas.flush_events()


def update_angle(joint, angle):
    global _angles, _dirty

    if 0 <= joint < len(_angles):
        changed = _angles[joint] != angle
        _angles[joint] = angle
        if joint < 4 and changed:
            if _batch_depth > 0:
                _dirty = True
            else:
                _render_arm()