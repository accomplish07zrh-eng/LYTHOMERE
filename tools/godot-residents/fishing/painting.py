"""Retarget a painted view onto shoulder, elbow and palm controls with planted feet."""

from io import BytesIO
import json
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image

from performance import plane, rod_curve
from tackle import draw_rod


def from_zip(archive, path):
    with archive.open(path) as stream:
        return Image.open(BytesIO(stream.read())).convert("RGBA")


def read_paint(master, godot, actor, view):
    with ZipFile(master) as archive:
        closed = None
        if actor == "whale-maid":
            src = godot / "assets/characters/whale-maid"
            config = json.loads((src / "manifest.json").read_bytes())
            alias = {
                "front-right": "fr",
                "right": "pr",
                "back-right": "br",
                "back-left": "bl",
                "left": "side",
                "front-left": "fl",
            }.get(view, view)
            direction = next(d for d in config["directions"] if d["view"] == alias)
            path = src / direction["file"]
            image = Image.open(path).convert("RGBA")
            import hashlib

            if hashlib.sha256(path.read_bytes()).hexdigest() != direction["sha256"]:
                raise ValueError(f"Whale plate differs from registered {view} master")
            return (
                image,
                None,
                direction["anchor"],
                config["projection"]["pixels_per_metre"],
                direction["angle_degrees"],
            )
        if actor == "wenxin-wheelchair":
            parent = "variants/wenxin-wheelchair"
            rig = json.loads(archive.read(f"{parent}/rig.json"))[view]
            src = f"{parent}/turns/{view}"
            image = from_zip(archive, f"{src}/registered.png")
            closed = (
                from_zip(archive, f"{src}/closed.png")
                if f"{src}/closed.png" in archive.namelist()
                else None
            )
            # The standing paint and this seated plate have different registration.
            anchor = rig["ground"]
            yaw = rig["yaw"]
        else:
            src = f"delivery/{actor}/{view}/editable"
            rig = json.loads(archive.read(f"{src}/rig.json"))
            image = from_zip(archive, f"{src}/rest.png")
            anchor = rig["pivot"]
            yaw = rig["yaw"]
            if "eyelids" in rig:
                lid = rig["eyelids"]
                closed = image.copy()
                closed.paste(
                    from_zip(archive, f"{src}/{lid['file']}"), tuple(lid["box"][:2])
                )
    ref_dir = godot / f"resident-runtime/clips/{actor}/idle/{view}"
    clip = json.loads((ref_dir / "clip.json").read_bytes())
    ppm = 2 * clip["pixels_per_metre"]
    if actor == "wenxin-wheelchair":
        # Recover the seated scale from the first rendered idle frame. The pivot
        # stays at the wheel contact specified by the chair rig in each view.
        frame = clip["frames"][0]
        x, y, w, h = frame["rect"]
        page = clip["atlases"][frame["page"]]["file"]
        with Image.open(ref_dir / page) as sheet:
            box = sheet.crop((x, y, x + w, y + h)).getchannel("A").getbbox()
        src_box = image.getchannel("A").getbbox()
        ppm = clip["pixels_per_metre"] * (src_box[3] - src_box[1]) / (box[3] - box[1])
    return image, closed, anchor, ppm, yaw


def smooth(v):
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3.0 - 2.0 * v)


# Arm silhouettes traced on the registered source paintings. These particular
# views share pixels with a skirt, tail, basket or wheel. A separate arm keeps
# the neighbouring outline planted during the strongest reach of the action.
WORK_ARMS = {
    ("grok", "front-left"): ((241,267),(242,279),(238,295),(233,308),(226,322),(224,330),(221,336),(218,338),(215,336),(213,336),(213,332),(214,327),(216,323),(215,317),(221,310),(225,300),(230,292),(233,280)),
    ("glm", "back"): ((337,311),(347,317),(351,322),(358,326),(362,330),(367,334),(370,340),(368,344),(366,344),(364,348),(361,348),(359,351),(355,353),(352,350),(349,346),(347,342),(353,337),(355,330),(348,326),(341,323)),
    ("mistral", "back"): ((208,322),(214,324),(219,326),(222,328),(223,332),(220,334),(218,337),(215,338),(212,336),(209,337),(207,334),(206,330)),
    ("wenxin-wheelchair", "right"): ((153,171),(161,169),(167,175),(168,184),(165,194),(159,204),(160,211),(163,220),(161,227),(163,235),(165,239),(171,245),(174,251),(173,255),(170,254),(166,250),(165,257),(163,263),(161,264),(159,261),(157,262),(155,260),(153,260),(152,256),(151,260),(149,257),(150,248),(150,241),(148,236),(147,232),(140,229),(135,225),(133,218),(134,209),(137,199),(143,188),(147,178)),
}


class PaintedView:
    def __init__(self, master, godot, actor, view, joints):
        self.actor = actor
        image, lids, anchor, ppm, self.yaw = read_paint(master, godot, actor, view)
        x0, y0, x1, y1 = image.getchannel("A").getbbox()
        h = y1 - y0
        # Keep the shorter resident shorter in world units. Render only the full
        # production canvas here; the game tier is independently downsampled.
        scale = min(1.0, 352 / h)
        self.height = h * scale
        self.ppm = ppm * scale
        self.elevation = 33.18
        pad = round(h * 0.18)
        crop = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
        w, h_src = crop[2] - crop[0], crop[3] - crop[1]
        size = (round(w * scale), round(h_src * scale))
        self.size = size
        ratios = np.array(size) / [w, h_src]

        def prep(im):
            return np.asarray(
                im.crop(crop).resize(size, Image.Resampling.LANCZOS).convert("RGBa")
            )

        self.paint = prep(image)
        self.lids = None if lids is None else prep(lids)

        def point(p):
            return (np.array(p, dtype=float) - crop[:2]) * ratios

        self.foot = point(anchor)
        self.joints = np.array(
            [point(joints[k]) for k in ("shoulder", "elbow", "grip")]
        )
        self.view = view
        self.work_action = None
        self.full_x, self.full_y = np.meshgrid(
            np.arange(size[0], dtype=np.float32), np.arange(size[1], dtype=np.float32)
        )
        outline = WORK_ARMS.get((actor, view))
        if outline:
            mask = np.zeros(self.paint.shape[:2], np.uint8)
            polygon = np.rint([point(p) * 16 for p in outline]).astype(np.int32)
            cv2.fillPoly(mask, [polygon], 255, lineType=cv2.LINE_AA, shift=4)
            if actor == "wenxin-wheelchair":
                # Reconstruct the short arc hidden by the resting fingers from
                # the opposite side of this painting's same wheel (not the rider).
                self.wheel_hub = point((137, 304))
                self.wheel_radii = ratios * [69.5, 70.0]
            self.work_layers = self.separate_arm(self.paint, mask)
            self.work_lids = self.separate_arm(self.lids, mask) if self.lids is not None else None
        self.hidden = joints.get("occluded", False)
        self.sign = 1 if self.joints[2, 0] > self.foot[0] else -1
        self.lateral, self.depth = plane(self.yaw, self.sign)
        H = self.height
        self.canvas = (int(np.ceil(H * 2.90 / 2)) * 2, int(np.ceil(H * 2.30 / 2)) * 2)
        # Integer placement preserves the subpixel position of the registered foot.
        self.origin = np.rint(
            [
                self.canvas[0] * 0.5 - self.foot[0],
                self.canvas[1] - H * 0.55 - self.foot[1],
            ]
        ).astype(int)
        self.pivot = self.origin + self.foot
        # The inverse deformation field is smooth. Sample it on a 3px lattice,
        # then remap the original RGBA painting once at its output resolution.
        self.gx, self.gy = np.meshgrid(
            np.arange(0, size[0] + 3, 3, dtype=np.float32),
            np.arange(0, size[1] + 3, 3, dtype=np.float32),
        )
        self.seated = actor.endswith("-wheelchair")
        self.lift_arm = actor == "doubao" and view in ("left", "right")
        if self.lift_arm:
            self.arm_parts = self.prepare_toy_arm(self.paint)
            self.arm_lids = (
                self.prepare_toy_arm(self.lids) if self.lids is not None else None
            )

    def separate_arm(self, paint, mask):
        inside = (mask > 0).astype(np.uint8)
        # Repair the premultiplied colour and silhouette together. Transparent
        # gaps around a narrow wrist must remain transparent when it moves.
        base = np.empty_like(paint)
        base[..., :3] = cv2.inpaint(np.ascontiguousarray(paint[..., :3]), inside, 3, cv2.INPAINT_TELEA)
        base[..., 3] = cv2.inpaint(np.ascontiguousarray(paint[..., 3]), inside, 3, cv2.INPAINT_TELEA)
        base[..., :3] = np.minimum(base[..., :3], base[..., 3:4])
        if hasattr(self, "wheel_hub"):
            x, y = self.wheel_hub
            rx, ry = self.wheel_radii
            radius = np.hypot((self.full_x - x) / rx, (self.full_y - y) / ry)
            arc = (inside > 0) & (self.full_y < y) & (radius > .78) & (radius < 1.03)
            mirrored = cv2.remap(paint, (2 * x - self.full_x).astype(np.float32), self.full_y, cv2.INTER_LINEAR)
            base[arc] = mirrored[arc]
        arm = ((paint.astype(np.uint16) * mask[..., None] + 127) // 255).astype(np.uint8)
        return base, arm

    def prepare_toy_arm(self, paint):
        # In profile the toy arm is painted entirely over the golden body. Lift it
        # as a separate cutout and restore the belly underneath, so a pull cannot
        # leave a second hand or stretch a bump out of the torso's back edge.
        h = self.height
        shoulder, elbow, grip = self.joints
        mask = np.zeros(paint.shape[:2], np.uint8)
        for start, end, r0, r1 in (
            (shoulder, elbow, 0.037, 0.047),
            (elbow, grip, 0.047, 0.045),
        ):
            for t in np.linspace(0, 1, 32):
                pos = np.rint(start * (1 - t) + end * t).astype(int)
                cv2.circle(
                    mask,
                    tuple(pos),
                    max(1, round(h * (r0 * (1 - t) + r1 * t))),
                    255,
                    -1,
                    cv2.LINE_AA,
                )
        # This width encloses the thumb and the dark mitten in both side paintings.
        cv2.ellipse(
            mask,
            tuple(np.rint(grip).astype(int)),
            (round(0.050 * h), round(0.039 * h)),
            0,
            0,
            360,
            255,
            -1,
            cv2.LINE_AA,
        )
        hidden = cv2.dilate(mask, np.ones((3, 3), np.uint8))
        hidden[paint[..., 3] < 200] = 0
        backing = paint.copy()
        backing[..., :3] = cv2.inpaint(
            np.ascontiguousarray(paint[..., :3]), hidden, 4, cv2.INPAINT_TELEA
        )
        arm = np.rint(
            paint.astype(np.float32) * (mask[..., None].astype(np.float32) / 255)
        ).astype(np.uint8)
        return backing, arm

    def torso(self, x, y, lean, breath):
        h = self.height
        base_y = self.foot[1] - (0.44 if self.seated else 0.16) * h
        k = smooth((base_y - y) / (h * (0.40 if self.seated else 0.62)))
        dx = lean * h * (self.lateral * 0.9 + self.sign * 0.08) * k
        dy = (lean * 0.30 * self.depth - breath) * h * k + lean * 0.15 * (
            x - self.foot[0]
        ) * k
        return dx, dy

    def body_pose(self, channels, breath, blink):
        angle, bend, reach, lift, lean = channels
        h = self.height
        S, E, G = self.joints.copy()
        # The elbow leads the extension. The palm supplies the release and the
        # recovery; sleeve overlaps stay continuous with the original painting.
        dx = reach * h * (0.83 * self.lateral + 0.15 * self.sign)
        dy = (-lift + reach * self.depth * 0.21) * h
        s = S + [dx * 0.035, dy * 0.055]
        e = E + [dx * 0.52 + self.sign * h * lift * 0.13, dy * 0.50]
        g = G + [dx, dy]
        gx, gy = self.gx, self.gy
        tx, ty = self.torso(gx, gy, lean, breath)
        px, py = gx - tx, gy - ty

        def bone(a, b, c, d, r):
            # Inverse the target bone basis, retaining the cross-section of the
            # painted limb. Tight weight at the palm keeps the cork under the hand.
            v = b - a
            v2 = d - c
            l2 = max(float(v2 @ v2), 1.0)
            raw = ((px - c[0]) * v2[0] + (py - c[1]) * v2[1]) / l2
            t = np.clip(raw, 0, 1)
            dist2 = (px - c[0] - t * v2[0]) ** 2 + (py - c[1] - t * v2[1]) ** 2
            nu = ((px - c[0]) * (-v2[1]) + (py - c[1]) * v2[0]) / np.sqrt(l2)
            length = max(np.linalg.norm(v), 1.0)
            u = np.clip(raw, -0.14, 1.14)
            fallx, fally = v[0] * u + a[0], v[1] * u + a[1]
            ov = (raw - u) * np.sqrt(l2) / length
            origx = fallx - nu * v[1] / length + ov * v[0]
            origy = fally + nu * v[0] / length + ov * v[1]
            direct = np.clip(
                ((px - a[0]) * v[0] + (py - a[1]) * v[1]) / max(float(v @ v), 1.0),
                0.0,
                1.0,
            )
            srcdist = (px - a[0] - direct * v[0]) ** 2 + (
                py - a[1] - direct * v[1]
            ) ** 2
            local = np.minimum(dist2, srcdist + 0.30 * (r * r))
            weight = 1 - smooth((np.sqrt(local) - 0.42 * r) / (1.58 * r))
            return origx - px, origy - py, weight, dist2

        fore_radius = h * (0.057 if self.actor == "doubao" else 0.048)
        ux, uy, wu, dsu = bone(S, E, s, e, fore_radius * 1.06)
        fx, fy, wf, dsf = bone(E, G, e, g, fore_radius)
        fore = smooth(0.5 + (dsu - dsf) / (fore_radius * fore_radius * 1.35))
        wx = ux * wu * (1 - fore) + fx * wf * fore
        wy = uy * wu * (1 - fore) + fy * wf * fore
        w, hp = self.size

        def expand(field):
            # Interpolate displacements, not absolute coordinates (no scale drift).
            return cv2.remap(
                field.astype(np.float32),
                self.full_x / 3,
                self.full_y / 3,
                cv2.INTER_LINEAR,
            )

        mx = self.full_x + expand(-tx + wx)
        my = self.full_y + expand(-ty + wy)
        tex = self.paint
        if self.lids is not None and blink > 0:
            tex = cv2.addWeighted(tex, 1 - blink, self.lids, blink, 0)
        warped = cv2.remap(
            tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT
        )
        body = Image.frombytes("RGBa", (w, hp), warped.tobytes()).convert("RGBA")
        isolated = hasattr(self, "work_layers") and self.work_action in {
            "grok": ("farm-harvest",), "glm": ("fishing-cast", "fishing-wait", "fishing-reel"),
            "mistral": ("farm-harvest", "fishing-cast", "fishing-wait", "fishing-reel"),
            "wenxin-wheelchair": ("farm-harvest", "farm-water"),
        }.get(self.actor, ())
        if self.lift_arm or isolated:
            backing, arm = self.work_layers if isolated else self.arm_parts
            lids = self.work_lids if isolated else self.arm_lids
            if lids is not None and blink > 0:
                backing = cv2.addWeighted(backing, 1 - blink, lids[0], blink, 0)
            base = cv2.remap(
                backing,
                self.full_x + expand(-tx),
                self.full_y + expand(-ty),
                cv2.INTER_LINEAR,
            )
            nx = ux * (1 - fore) + fx * fore
            ny = uy * (1 - fore) + fy * fore
            parts = cv2.remap(
                arm,
                self.full_x + expand(-tx + nx),
                self.full_y + expand(-ty + ny),
                cv2.INTER_LINEAR,
            )
            body = Image.frombytes("RGBa", (w, hp), base.tobytes()).convert("RGBA")
            body.alpha_composite(
                Image.frombytes("RGBa", (w, hp), parts.tobytes()).convert("RGBA")
            )
        gx1, gy1 = self.torso(g[0], g[1], lean, breath)
        grip = g + [gx1, gy1]
        return body, grip, s

    def finish(self, body, grip, prop, offset, behind_head=False):
        composite = Image.new("RGBA", self.canvas)
        offset = np.asarray(offset, dtype=int)
        if self.hidden:
            composite.alpha_composite(prop, tuple(offset))
            composite.alpha_composite(body, tuple(self.origin))
        else:
            rad = self.height * (0.024 if self.actor == "doubao" else 0.015)
            dst = ((self.full_x - grip[0]) / (rad * 1.02)) ** 2 + (
                (self.full_y - grip[1]) / (rad * 0.88)
            ) ** 2
            occ = 1 - smooth((dst - 0.48) / 0.58)
            if behind_head:
                occ = np.maximum(
                    occ,
                    smooth((self.joints[0, 1] - self.full_y) / (0.052 * self.height)),
                )
            # Mask the prop by the painted fingers, never stamping a second copy
            # of a translucent silhouette edge on top of the original painting.
            mask = Image.new("L", self.canvas)
            mask.paste(
                Image.fromarray(
                    np.rint(occ * np.asarray(body.getchannel("A"))).astype("uint8")
                ),
                tuple(self.origin),
            )
            box = (*offset, *(offset + prop.size))
            trans = 255 - np.asarray(mask.crop(box)).astype(np.uint16)
            prop.putalpha(
                Image.fromarray(
                    (
                        (
                            np.asarray(prop.getchannel("A")).astype(np.uint16) * trans
                            + 127
                        )
                        // 255
                    ).astype("uint8")
                )
            )
            composite.alpha_composite(body, tuple(self.origin))
            composite.alpha_composite(prop, tuple(offset))
        margin = composite.getchannel("A").getbbox()
        if (
            not margin
            or min(
                margin[0],
                margin[1],
                self.canvas[0] - margin[2],
                self.canvas[1] - margin[3],
            )
            < 2
        ):
            raise ValueError(
                f"Artwork exceeds its registered canvas ({self.actor}, yaw {self.yaw}, {margin})"
            )
        return composite

    def pose(self, channels, breath, blink):
        body, grip, _ = self.body_pose(channels, breath, blink)
        global_grip = grip + self.origin
        length = 0.93 if self.seated else (0.86 if self.actor == "doubao" else 0.96)
        curve = rod_curve(
            global_grip,
            self.height,
            channels,
            self.lateral,
            self.depth,
            self.sign,
            self.elevation,
            length,
        )
        pole, offset = draw_rod(curve, self.height, self.lateral)
        composite = self.finish(
            body, grip, pole, offset, behind_head=self.depth < -0.28 or channels[0] > 86
        )
        relative_tip = (curve[-1] - self.pivot) / self.ppm
        relative_tip[1] *= -1
        return composite, [round(float(n), 5) for n in relative_tip]
