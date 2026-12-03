WORKSPACE = {
             "rack1"     : [(270, -90, 100), (260, -120, 100), (250, -150, 100)],
             "rack2"     : [(300, -30, 100), (300, 0, 100), (300, 30, 100)],
             "centrifuge": [(250, 150, 150)]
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