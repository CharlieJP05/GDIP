"""Run the GDIP side-view simulator with Python, or open in IDLE and press F5."""

from contextlib import redirect_stdout
from io import StringIO
import math
import sys


def animate():
    """Play the GDIP demo in a Python window using the simulated IK and FK."""
    import tkinter as tk
    from tkinter import ttk

    sys.dont_write_bytecode = True
    from pathlib import Path

    source_dir = str(Path(__file__).resolve().parent / "source")
    if source_dir not in sys.path:
        sys.path.insert(0, source_dir)
    from Robot import control

    ik = control.Ik()

    targets = (
        ("Home", (309, 0, 210, 0)),
        ("X +10 mm", (319, 0, 210, 0)),
        ("Z +10 mm", (309, 0, 220, 0)),
        ("Pitch +5°", (309, 0, 210, 5)),
        ("Demo target 1", (10, 10, 10, 0)),
        ("Demo target 2", (110, 90, 100, 0)),
    )
    window = tk.Tk()
    window.title("GDIP · SIM=True · 2D Side View")
    window.resizable(False, False)
    canvas = tk.Canvas(window, width=600, height=390, background="#f4f6f8",
                       highlightthickness=0)
    canvas.pack()
    buttons = ttk.Frame(window, padding=(12, 8))
    buttons.pack(fill="x")
    coordinates = ttk.Frame(window, padding=(12, 0, 12, 8))
    coordinates.pack(fill="x")
    fields = []
    for label in ("X (mm)", "Y (mm)", "Z (mm)", "Pitch (°)"):
        ttk.Label(coordinates, text=label).pack(side="left", padx=(0, 3))
        entry = ttk.Entry(coordinates, width=7)
        entry.pack(side="left", padx=(0, 8))
        fields.append(entry)
    status = tk.StringVar(window)
    ttk.Label(window, textvariable=status, wraplength=570, padding=(12, 0, 12, 12)).pack(anchor="w")

    upper_length, forearm_length = (control.dh[key] for key in ("L1", "L2"))
    base_height = control.dh["base_height"]
    index, pose = 0, ik.servo_home
    target = targets[index][1]
    target_reachable = True
    drag_heading = None
    playing = False
    frame_job = None
    step_job = None

    def screen(r, z):
        return 55 + r * 1.25, 342 - z * 1.25

    def draw():
        canvas.delete("all")
        for tick in range(0, 401, 50):
            x, ground = screen(tick, 0)
            canvas.create_line(x, ground, x, 27, fill="#dce2e8")
            if tick % 100 == 0:
                canvas.create_text(x, ground + 13, text=str(tick))
        for tick in range(0, 251, 50):
            left, y = screen(0, tick)
            canvas.create_line(left, y, 555, y, fill="#dce2e8")
            canvas.create_text(left - 8, y, text=str(tick), anchor="e")
        canvas.create_text(55, 15, text="Height (mm)", anchor="w")
        canvas.create_text(555, 375, text="Horizontal radial distance (mm)", anchor="e")

        x, y, z, _ = ik.forward(*pose)
        joint_base, shoulder, elbow = (
            math.radians(home + (servo - servo_home) / direction)
            for servo, home, servo_home, direction in
            zip(pose[:3], ik.home_angles, ik.servo_home, ik.directions)
        )
        elbow_r = upper_length * math.cos(shoulder)
        elbow_z = base_height + upper_length * math.sin(shoulder)
        wrist_r = elbow_r + forearm_length * math.cos(shoulder + elbow)
        wrist_z = elbow_z + forearm_length * math.sin(shoulder + elbow)
        tip_r = x * math.cos(joint_base) + y * math.sin(joint_base)
        points = [
            screen(0, 0), screen(0, base_height), screen(elbow_r, elbow_z),
            screen(wrist_r, wrist_z), screen(tip_r, z),
        ]
        canvas.create_line(*(value for point in points for value in point),
                           width=7, fill="#245db1", joinstyle="round")
        for px, py in points[1:]:
            canvas.create_oval(px - 5, py - 5, px + 5, py + 5, fill="#15345e", outline="")
        tx, ty, tz, _ = target
        px, py = screen(math.hypot(tx, ty), tz)
        if canvas.winfo_reqwidth() - 10 >= px >= 10 and 10 <= py <= 380:
            color = "#167648" if target_reachable else "#b42318"
            canvas.create_oval(px - 9, py - 9, px + 9, py + 9, outline=color, width=2)
            canvas.create_text(min(px + 13, 550), py - 13, text="Target", fill=color, anchor="w")

    def cancel_frame():
        nonlocal frame_job
        if frame_job is not None:
            window.after_cancel(frame_job)
            frame_job = None

    def update_fields():
        for entry, value in zip(fields, target):
            entry.delete(0, tk.END)
            entry.insert(0, f"{value:g}")

    def show_target(name, coordinates):
        nonlocal target, target_reachable, frame_job, pose
        cancel_frame()
        target = coordinates
        update_fields()
        position = ", ".join(f"{value:g}" for value in target[:3])
        label = f"{name} · ({position}) mm · pitch {target[3]:g}°"
        try:
            angles = ik.solve(*target)
        except ValueError as error:
            target_reachable = False
            status.set(f"{label}\n{error}")
            draw()
            return
        target_reachable = True
        start = pose
        status.set(f"{label}\nServo angles  " + "  /  ".join(f"{angle:.1f}°" for angle in angles))

        def frame(step):
            nonlocal pose, frame_job
            t = step / 24
            blend = t * t * (3 - 2 * t)
            pose = tuple(a + (b - a) * blend for a, b in zip(start, angles))
            draw()
            frame_job = window.after(22, frame, step + 1) if step < 24 else None

        frame(0)

    def show(selected):
        nonlocal index
        index = selected
        previous.state(["disabled"] if index == 0 else ["!disabled"])
        following.state(["disabled"] if index == len(targets) - 1 else ["!disabled"])
        show_target(*targets[index])

    def submit(event=None):
        stop()
        try:
            values = tuple(float(entry.get()) for entry in fields)
        except ValueError:
            status.set("Enter a number for X, Y, Z, and pitch.")
            return
        if not all(map(math.isfinite, values)):
            status.set("Coordinates and pitch must be finite.")
            return
        show_target("Custom target", values)

    def start_drag(event):
        nonlocal drag_heading
        x, y, z, _ = target
        px, py = screen(math.hypot(x, y), z)
        if math.hypot(event.x - px, event.y - py) <= 13:
            stop()
            cancel_frame()
            drag_heading = math.atan2(y, x)

    def drag(event):
        nonlocal target, target_reachable
        if drag_heading is None:
            return
        origin_x, origin_y = screen(0, 0)
        radius = min(400, max(0, (event.x - origin_x) / 1.25))
        z = min(250, max(0, (origin_y - event.y) / 1.25))
        target = (round(radius * math.cos(drag_heading), 2),
                  round(radius * math.sin(drag_heading), 2), round(z, 2), target[3])
        try:
            with redirect_stdout(StringIO()):
                ik.solve(*target)
        except ValueError:
            target_reachable = False
        else:
            target_reachable = True
        update_fields()
        draw()

    def finish_drag(event):
        nonlocal drag_heading
        if drag_heading is not None:
            drag(event)
            drag_heading = None
            show_target("Custom target", target)

    def stop():
        nonlocal step_job, playing
        if step_job is not None:
            window.after_cancel(step_job)
            step_job = None
        playing = False
        play.configure(text="Play")

    def advance():
        nonlocal step_job
        step_job = None
        if index == len(targets) - 1:
            stop()
        else:
            show(index + 1)
            step_job = window.after(1500, advance)

    def toggle():
        nonlocal playing, step_job
        if playing:
            stop()
            return
        if index == len(targets) - 1:
            show(0)
        playing = True
        play.configure(text="Pause")
        step_job = window.after(800, advance)

    def step(delta):
        stop()
        show(index + delta)

    previous = ttk.Button(buttons, text="Previous", command=lambda: step(-1))
    play = ttk.Button(buttons, text="Play", command=toggle)
    following = ttk.Button(buttons, text="Next", command=lambda: step(1))
    for button in (previous, play, following):
        button.pack(side="left", padx=(0, 8))
    ttk.Button(coordinates, text="Go", command=submit).pack(side="left")
    for entry in fields:
        entry.bind("<Return>", submit)
    canvas.bind("<Button-1>", start_drag)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", finish_drag)
    show(0)
    window.mainloop()


if __name__ == "__main__":
    animate()
