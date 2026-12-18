WORKSPACE = {
    "rack1":      [(300, -50, 13), (300,  0, 13), (300, 50, 13)],
    "rack2":      [(289,   0, 0), (300, 100, 60), (289, 60, 60)],
    "centrifuge": [(510, 0, 40)],
}

def get_names():
    names = []
    for name, positions in WORKSPACE.items():
        if len(positions) == 1:
            names.append(name)                     
        else:
            for slot in range(1, len(positions) + 1):
                names.append(name + "slot" + str(slot))
    return names


def get_position(ai_name):
    for name, positions in WORKSPACE.items():
        if len(positions) == 1 and ai_name in (name, name + "slot1"):
            return positions[0]
        for slot in range(1, len(positions) + 1):
            if ai_name == name + "slot" + str(slot):
                return positions[slot - 1]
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
