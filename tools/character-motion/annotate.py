"""A small local editor for explicit image-space anchor keys."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from PIL import Image, ImageTk

from motion_io import read_json, require, write_json


def annotate(source, path):
    path = Path(path)
    annotations = read_json(path) if path.exists() else {"version": 1, "points": {"ground": {"method": "linear", "keys": {}}}}
    require(annotations.get("sourceId", source.identity) == source.identity,
            "Anchor keys belong to a different source")
    annotations["sourceId"] = source.identity
    points = annotations["points"]
    window = tk.Tk()
    window.title("Character motion · anchor keys")
    window.geometry("1020x820")
    canvas = tk.Canvas(window, bg="#293541", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    controls = ttk.Frame(window, padding=8)
    controls.pack(fill="x")
    point_name = tk.StringVar(value=next(iter(points), "ground"))
    method = tk.StringVar()
    status = tk.StringVar()
    frame = 0
    display = None
    fit = (1, 1, 0, 0, 0, 0)
    cached = None
    changed = False

    def draw(_event=None):
        nonlocal display, fit, cached
        view_w, view_h = max(2, canvas.winfo_width()), max(2, canvas.winfo_height())
        scale = min(view_w / source.width, view_h / source.height, 2)
        size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
        left, top = (view_w - size[0]) / 2, (view_h - size[1]) / 2
        x_scale, y_scale = size[0] / source.width, size[1] / source.height
        fit = x_scale, y_scale, left, top, *size
        if cached != (frame, size):
            display = ImageTk.PhotoImage(source.image(frame).resize(size, Image.Resampling.LANCZOS))
            cached = (frame, size)
        canvas.delete("all")
        canvas.create_image(left, top, image=display, anchor="nw")
        for name, track in points.items():
            xy = track["keys"].get(str(frame))
            if xy is None:
                continue
            x, y = left + xy[0] * x_scale, top + xy[1] * y_scale
            color = "#f9bd68" if name == point_name.get() else "#82e1ee"
            canvas.create_oval(x - 5, y - 5, x + 5, y + 5, outline="#172130", width=3, fill=color)
            canvas.create_text(x + 8, y + 8, text=name, fill=color, anchor="nw")
        point = points.get(point_name.get(), {})
        method.set(point.get("method", "linear"))
        key = point.get("keys", {}).get(str(frame))
        status.set(f"Frame {frame + 1}/{len(source.files)}  ·  {source.times[frame] / 1000:.1f} ms  ·  "
                   f"{point_name.get()} {key if key is not None else '—'}{'  ·  unsaved' if changed else ''}")

    def jump(delta):
        nonlocal frame
        frame = min(len(source.files) - 1, max(0, frame + delta))
        draw()

    def click(event):
        nonlocal changed
        x_scale, y_scale, left, top, w, h = fit
        if not (left <= event.x <= left + w and top <= event.y <= top + h):
            return
        x = min(source.width, (event.x - left) / x_scale)
        y = min(source.height, (event.y - top) / y_scale)
        point = points.setdefault(point_name.get(), {"method": "linear", "keys": {}})
        point["keys"][str(frame)] = [round(x, 3), round(y, 3)]
        changed = True
        draw()

    def add_point():
        nonlocal changed
        name = simpledialog.askstring("Add anchor", "Anchor name", parent=window)
        if name and name.strip():
            name = name.strip()
            points.setdefault(name, {"method": "linear", "keys": {}})
            selector.configure(values=tuple(points))
            point_name.set(name)
            changed = True
            draw()

    def set_method(_event=None):
        nonlocal changed
        points.setdefault(point_name.get(), {"keys": {}})["method"] = method.get()
        changed = True
        draw()

    def delete_key(_event=None):
        nonlocal changed
        point = points.get(point_name.get(), {})
        if point.get("keys", {}).pop(str(frame), None) is not None:
            changed = True
            draw()

    def save(_event=None):
        nonlocal changed
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, annotations)
        changed = False
        draw()

    def close():
        if changed:
            decision = messagebox.askyesnocancel("Anchor keys", "Save edited anchor keys before closing?", parent=window)
            if decision is None:
                return
            if decision:
                save()
        window.destroy()

    ttk.Button(controls, text="◀", command=lambda: jump(-1)).pack(side="left")
    ttk.Button(controls, text="▶", command=lambda: jump(1)).pack(side="left")
    selector = ttk.Combobox(controls, state="readonly", textvariable=point_name, values=tuple(points), width=16)
    selector.pack(side="left", padx=6)
    selector.bind("<<ComboboxSelected>>", draw)
    mode = ttk.Combobox(controls, state="readonly", textvariable=method, values=("linear", "flow"), width=8)
    mode.pack(side="left")
    mode.bind("<<ComboboxSelected>>", set_method)
    ttk.Button(controls, text="New anchor", command=add_point).pack(side="left", padx=4)
    ttk.Button(controls, text="Remove key", command=delete_key).pack(side="left", padx=4)
    ttk.Button(controls, text="Save", command=save).pack(side="right")
    ttk.Label(window, textvariable=status, padding=(8, 2, 8, 8)).pack(fill="x")
    canvas.bind("<Configure>", draw)
    canvas.bind("<Button-1>", click)
    window.bind("<Left>", lambda _event: jump(-1))
    window.bind("<Right>", lambda _event: jump(1))
    window.bind("<Delete>", delete_key)
    window.bind("<Control-s>", save)
    window.protocol("WM_DELETE_WINDOW", close)
    window.mainloop()
