import json
SIM = False
if SIM:
    import Robot.simulated as pico_led
else:
    from picozero import pico_led
import sys
import time
#
from LLM import prompt, groq
from Robot import workstation, control, motion
from Network import wifi, network

control.init(SIM)
network.init(SIM)
wifi.init(SIM)

rob = control.Robot()
rob.home()
time.sleep(1)

#sys.exit() ## remove
ip = wifi.connect()

connection = network.open_socket(ip)
# network.serve(connection)

while True:
    #request = network.serve(connection)
    #request = input("\nLab task: ")
    request = "1.1 to 2.2"
    #plan = json.loads(groq.call(prompt.formatter(request)))
    plan = {'Reason': None, 'Mode': 'DO', 'Action': [{'do': 'pick', 'at': 'rack1slot1'}, {'do': 'place', 'at': 'rack2slot2'}, {'do': 'home'}]}
    #plan = {'Reason': None, 'Mode': 'DO', 'Action': [{'do': 'pick', 'at': 'rack1slot2'}, {'do': 'place', 'at': 'centrifuge'}, {'do': 'home'}]}
    #plan = {'Reason': None, 'Mode': 'DO', 'Action': [{'do': 'pick', 'at': 'centrifuge'}, {'do': 'place', 'at': 'rack1slot2'}, {'do': 'home'}]}
    print(plan)
    if plan["Mode"] == "CREATE":
        workstation.save_action(plan["Name"], plan["Action"])
        print("Action saved:", plan["Name"])
        continue

    elif plan["Mode"] == "DO":
        try:
            actions = []

            for action in plan["Action"]:
                if action["do"] == "run":
                    saved = workstation.get_action(action["name"])
                    if saved is None:
                        raise ValueError("Unknown action")
                    actions += saved
                else:
                    actions.append(action)

            for action in actions:
                print("Doing:", action)
                if action["do"] == "pick" or action["do"] == "place":
                    point = workstation.get_position(action["at"])
                    if point is None:
                        raise ValueError("Unknown place: " + action["at"])
                    x, y, z = point
                    if action["do"] == "pick":
                        motion.move(rob, x + 20, y, z + motion.LIFT)   # above the tube
                        motion.grip(rob, motion.GRIP_OPEN)             # open before going down
                        time.sleep(1.5)
                        motion.move(rob, x, y, z)                      # down to the tube
                        time.sleep(0.5)
                        motion.grip(rob, motion.GRIP_CLOSED)
                        time.sleep(1.5)
                        motion.move(rob, x + 20, y, z + motion.LIFT)   # lift out
                    else:
                        motion.move(rob, x + 20, y, z + motion.LIFT)   # above the slot
                        time.sleep(1.5)
                        motion.move(rob, x, y, z)                      # down into the slot
                        time.sleep(1.5)
                        motion.grip(rob, motion.GRIP_OPEN)
                        time.sleep(1.5)
                        motion.move(rob, x + 20, y, z + motion.LIFT)   # back up
                elif action["do"] == "wait":
                    time.sleep(action["seconds"])
                elif action["do"] == "home":
                    motion.go_home(rob)
        except ValueError as error:
            print("Stopped: ", error)
    elif plan["Mode"] == "Error":
        print("Error:", plan["Reason"])
    else:
        print(f"Unknown Error: {plan}")
    # Done action set
    motion.go_home(rob)
    time.sleep(1)

# Shutdown Code

pico_led.off()