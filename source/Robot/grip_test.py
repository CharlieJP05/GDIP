import time
from Robot import control

control.init(False)          # True if testing in the simulator
rob = control.Robot()

while True:
    a = input("Grip angle (0-240), or q: ")
    if a == "q":
        break
    ok = rob.set_grip(int(a))
    print("sent" if ok else "REFUSED - out of range")
    time.sleep(0.5)
