WORKSPACE = {
    "rack1":      [(400, -100, 20), (400,  0, 20), (400, 100, 20)],
    "rack2":      [(289,   0, 0), (300, 100, 60), (289, 60, 60)],
    "centrifuge": [(250, 150, 150)],
}

def get_names():
    names = []
    for name, positions in WORKSPACE.items():
        slot = 1
        for point in positions:
            names.append(name + "slot" + str(slot))
            slot += 1
    return names

def get_position(ai_name):
    for name, positions in WORKSPACE.items():
        slot = 1
        for point in positions:
            if ai_name == name + "slot" + str(slot):
                return point
            slot += 1
    return None

ACTIONS = {}

def save_action(name, action_set):
    ACTIONS[name] = action_set

def get_action(name):
    if name in ACTIONS:
        return ACTIONS[name]
    return None

def get_action_names():
    names = []
    for name in ACTIONS:
        names.append(name)
    return names
