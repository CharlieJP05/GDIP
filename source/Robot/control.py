"""Arm control and kinematics.

Coordinates (mm): origin is the centre of the bottom of the base.
    x = forwards, y = left, z = up
Home pose: L1 vertical, L2 horizontal forwards, L3 horizontal.
Pitch is the angle of L3 from horizontal (positive = pointing up).
"""
from math import sqrt, sin, cos, atan2, acos, radians, degrees

pca = None
pca9685 = None
dh = None

ACTUATION_RANGE = 240
MIDDLE = 120
TOL = 1e-6


def init(SIM=False):
    global pca, pca9685, dh
    if SIM:
        import Robot.simulated as pca9685
        i2c = None
        pca9685.init()  # init the visualiser
    else:
        import machine
        import micropython_pca9685 as pca9685
        i2c = machine.I2C(0, scl=machine.Pin(17), sda=machine.Pin(16))

    pca = pca9685.PCA9685(i2c)
    pca.frequency = 50
    dh = {
        "L0": 70,   # base, vertical
        "L1": 145,  # shoulder to elbow 
        "L2": 265,  # elbow to wrist
        "L3": 165,  # wrist to tool tip
    }


class Servo:
    def __init__(self, offset, servo_id):
        self.servo = pca9685.Servo(pca.channels[servo_id],
                                   actuation_range=ACTUATION_RANGE)
        self._angle = MIDDLE
        self._offset = offset

    def is_valid(self, angle):
        # the angle plus offset must fit on the servo
        return 0 <= angle + self._offset <= ACTUATION_RANGE

    def  set_angle(self, angle):
        if not self.is_valid(angle):
            return False
        self.servo.angle = angle + self._offset
        self._angle = angle  # only remember moves that happened
        return True

    def get_angle(self):
        return self._angle

    def get_point(self):  # 0 to 1: position within its travel
        return self._angle / ACTUATION_RANGE

    def home(self):
        self.set_angle(MIDDLE)


class Ik:
    # Mathematical joint angles at the home pose (degrees).
    # Base: 0 = forwards. Shoulder: from horizontal.
    # Elbow and wrist: relative to the previous link.
    home_angles = (0, 90, -90, 0)
    servo_home = (MIDDLE, MIDDLE, MIDDLE, MIDDLE)
    # Change a 1 to -1 if that joint moves the wrong way on the real arm
    directions = (-1, 1, -1, 1)

    def __init__(self, servos):
        self.servos = servos  # base, shoulder, elbow, wrist

    def forward(self, s0, s1, s2, s3):
        """Servo angles -> (x, y, z, pitch)."""
        base, shoulder, elbow, wrist = (
            radians(home + (s - s_home) * d)
            for s, home, s_home, d in zip(
                (s0, s1, s2, s3), self.home_angles,
                self.servo_home, self.directions)
        )
        forearm = shoulder + elbow
        pitch = forearm + wrist

        r = (dh["L1"] * cos(shoulder)
             + dh["L2"] * cos(forearm)
             + dh["L3"] * cos(pitch))
        z = (dh["L0"]
             + dh["L1"] * sin(shoulder)
             + dh["L2"] * sin(forearm)
             + dh["L3"] * sin(pitch))

        return r * cos(base), r * sin(base), z, degrees(pitch)

    def solve(self, x, y, z, pitch=0):
        """(x, y, z, pitch) -> servo angles. Raises ValueError if impossible."""
        L1, L2, L3 = dh["L1"], dh["L2"], dh["L3"]
        p = radians(pitch)

        # 1. Base turns to face the target
        q0 = atan2(y, x)

        # 2. Step back along L3 to find the wrist, measured from the shoulder
        rw = sqrt(x * x + y * y) - L3 * cos(p)
        zw = z - dh["L0"] - L3 * sin(p)

        # 3. L1, L2 and shoulder-to-wrist form a triangle
        distance = sqrt(rw * rw + zw * zw)
        # if not abs(L1 - L2) - TOL <= distance <= L1 + L2 + TOL:
        #     raise ValueError(
        #         "Unreachable: wrist distance {:.1f} mm, allowed {} to {} mm"
        #         .format(distance, abs(L1 - L2), L1 + L2))

        D = (distance * distance - L1 * L1 - L2 * L2) / (2 * L1 * L2)
        q2 = -acos(max(-1.0, min(1.0, D)))  # negative = elbow up

        # 4. Shoulder: aim at the wrist, then correct for the bent elbow
        q1 = atan2(zw, rw) - atan2(L2 * sin(q2), L1 + L2 * cos(q2))

        # 5. Wrist makes up the rest of the pitch
        q3 = p - q1 - q2

        # 6. Mathematical angles -> servo angles
        names = ("base", "shoulder", "elbow", "wrist")
        result = []
        for name, q, home, s_home, d, servo in zip(
                names, (q0, q1, q2, q3), self.home_angles,
                self.servo_home, self.directions, self.servos):
            diff = (degrees(q) - home + 180) % 360 - 180  # wrap to +/-180
            angle = s_home + d * diff
            if abs(angle - round(angle)) < TOL:
                angle = round(angle)  # remove rounding noise
            if not servo.is_valid(angle):
                raise ValueError(
                    "{} servo angle {:.1f} is out of range"
                    .format(name, angle))
            result.append(angle)

        return tuple(result)


class Robot:
    def __init__(self):
        # offset, id
        self.base = Servo(17, 0)
        self.shoulder = Servo(6, 1)
        self.elbow = Servo(5, 2)
        self.pitch = Servo(-5, 5)
        self.roll = Servo(10, 4)
        self.grip = Servo(0, 3)
        self.joints = (self.base, self.shoulder, self.elbow, self.pitch)
        self.ik = Ik(self.joints)

    def home(self):
        self.set_angles(MIDDLE, MIDDLE, MIDDLE, MIDDLE)
        self.set_roll(MIDDLE)
        self.set_grip(MIDDLE)

    def set_angles(self, s0, s1, s2, s3):
        angles = (s0, s1, s2, s3)
        # Check every joint first so the arm never half-moves
        if not all(j.is_valid(a) for j, a in zip(self.joints, angles)):
            return False
        for joint, angle in zip(self.joints, angles):
            joint.set_angle(angle)
        return True

    def go_to(self, x, y, z):
        return self.set_angles(*self.ik.solve(x, y, z))

    def set_roll(self, r):
        return self.roll.set_angle(r)

    def set_grip(self, g):
        return self.grip.set_angle(g)