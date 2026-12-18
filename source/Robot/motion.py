import time
from Network import network
from math import sqrt


GRIP_OPEN = 55
GRIP_CLOSED = 240
PITCH = 0      
GAP = 50        
LIFT = 200   
STEPS = 40
DELAY = 0.04

LIFT_TIMES = 2      # extra lift = this x the (above - down) move. 2 = about 10 cm


def lift_pose(above, down):
    """Keep going the way the tube came out of the rack, LIFT_TIMES further."""
    return tuple(a + (a - d) * LIFT_TIMES for a, d in zip(above, down))

def move_angles(rob, end):
    start = [rob.base.get_angle(), rob.shoulder.get_angle(),
             rob.elbow.get_angle(), rob.pitch.get_angle()]

    for n in range(1, STEPS + 1):
        if network.STOP:
            raise ValueError("Stop button pressed")
        angles = []
        for i in range(4):
            gap = end[i] - start[i]
            angles.append(start[i] + gap * n / STEPS)
        rob.set_angles(angles[0], angles[1], angles[2], angles[3])
        time.sleep(DELAY)


SAG = 0.1    # extra degrees of upward pitch per mm of reach past 400 mm


def move(rob, x, y, z):
    reach = sqrt(x * x + y * y)
    pitch = PITCH + SAG * max(0, reach - 400)    # 510 mm -> 11 degrees up
    print(f"Moving to {x:.1f}, {y:.1f}, {z:.1f}  pitch {pitch:.1f}")
    end = rob.ik.solve(x, y, z, pitch)
    move_angles(rob, end)

def move_pose(rob, end, seconds=2.0):
    """Move all 4 joints smoothly to a taught pose, all arriving together."""
    start = [j.get_angle() for j in rob.joints]
    steps = max(1, int(seconds / 0.02))
    for n in range(1, steps + 1):
        if network.STOP:
            raise ValueError("Stop button pressed")
        t = n / steps
        t = t * t * (3 - 2 * t)           # slow start, slow stop
        rob.set_angles(*[s + (e - s) * t for s, e in zip(start, end)])
        time.sleep(0.02)


def go_home(rob):
    move(rob, 309, 0 , 210)
    #move_angles(rob, [60, 60, 60, 60])
    #rob.home()


def in_front(x, y):
    distance = sqrt(x * x + y * y)
    return x - GAP * x / distance, y - GAP * y / distance


def grip(rob, angle):
    rob.set_grip(angle)                       


def pick(rob, x, y, z):
    fx, fy = in_front(x, y)
    grip(rob, GRIP_OPEN)
    move(rob, fx, fy, z)                   
    move(rob, x, y, z)                     
    grip(rob, GRIP_CLOSED)                 
    move(rob, x, y, z + LIFT)              
    move(rob, fx, fy, z + LIFT)            


def place(rob, x, y, z):
    fx, fy = in_front(x, y)
    move(rob, fx, fy, z + LIFT)            
    move(rob, x, y, z + LIFT)              
    move(rob, x, y, z)                     
    grip(rob, GRIP_OPEN)                   
    move(rob, fx, fy, z)                   