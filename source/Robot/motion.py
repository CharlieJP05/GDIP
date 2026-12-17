import time
from Network import network
from math import sqrt


GRIP_OPEN = 30
GRIP_CLOSED = 90
PITCH = 0      
GAP = 50        
LIFT = 50       
STEPS = 20
DELAY = 0.04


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


def move(rob, x, y, z):
    print(f"Moving to {x:.1f}, {y:.1f}, {z:.1f}")
    end = rob.ik.solve(x, y, z, PITCH)    
    move_angles(rob, end)


def go_home(rob):
    move(rob, 309, 0 , 210)
    #move_angles(rob, [60, 60, 60, 60])
    #rob.home()


def in_front(x, y):
    distance = sqrt(x * x + y * y)
    return x - GAP * x / distance, y - GAP * y / distance


def grip(rob, angle):
    rob.set_grip(angle)
    time.sleep(0.5)                        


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