"""Batch43 paper textures, drawn in Blender from text and flat shapes (no downloads, no image library): an orthographic
render of a 'Cards' scene per texture, emission-only materials, Standard view transform, so the PNG holds the exact
colours. Output: Art/Export/Batch43_L1_UpperFloor/T_L1_Upper_<Name>_BC.png.

The names and times on the rota and the checklist are invented (the JSON names no staff): the night guard's round is
the JSON's guard.night_route in plain words, his 3 s stops (guard.dwell_s), his level 2 belt card; the checklist
carries the JSON's alarm.checklist text (code 2481, the four doors) and the two lamps the fit-out leaves on. The safe
combination is invented: the JSON and GDD give no number (the game opens the safe by the note, not by digits)."""

import math
import os

import bpy

PAPER = "#ECE8DC"
INK = "#1E1F22"
BLUE = "#1F3F8C"
RED = "#A8302C"
GREY = "#8A877F"


class Canvas:
    def __init__(self, name, w, h, paper=PAPER):
        self.name, self.w, self.h = name, w, h
        self.scene = bpy.data.scenes.new("Card_" + name)
        sc = self.scene
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 16
        sc.cycles.use_denoising = False
        sc.cycles.device = "CPU"
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = 100
        sc.view_settings.view_transform = "Standard"
        sc.view_settings.look = "None"
        sc.view_settings.exposure = 0.0
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        w0 = bpy.data.worlds.new("CardWorld")
        sc.world = w0
        cam = bpy.data.objects.new("CardCam", bpy.data.cameras.new("CardCam"))
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = max(w, h) / 100.0
        cam.location = (w / 200.0, h / 200.0, 10.0)
        sc.collection.objects.link(cam)
        sc.camera = cam
        self.mats = {}
        self.z = 0.0
        self.rect(0, 0, w, h, paper)

    def mat(self, hexc):
        if hexc not in self.mats:
            h = hexc.lstrip("#")
            c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
            c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
            m = bpy.data.materials.new("card_" + hexc)
            m.use_nodes = True
            nt = m.node_tree
            for n in list(nt.nodes):
                nt.nodes.remove(n)
            e = nt.nodes.new("ShaderNodeEmission")
            e.inputs["Color"].default_value = (*c, 1.0)
            e.inputs["Strength"].default_value = 1.0
            o = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(e.outputs["Emission"], o.inputs["Surface"])
            self.mats[hexc] = m
        return self.mats[hexc]

    def _link(self, ob, hexc):
        ob.data.materials.append(self.mat(hexc))
        self.z += 0.001
        ob.location.z = self.z
        self.scene.collection.objects.link(ob)
        return ob

    def rect(self, x, y, w, h, hexc, rot=0.0):
        """Pixel rectangle, origin top-left of the canvas, y down."""
        me = bpy.data.meshes.new("r")
        x0, y0, x1, y1 = x / 100, (self.h - y - h) / 100, (x + w) / 100, (self.h - y) / 100
        me.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new("r", me)
        if rot:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            me.transform(__import__("mathutils").Matrix.Translation((-cx, -cy, 0)))
            ob.location = (cx, cy, 0)
            ob.rotation_euler.z = math.radians(rot)
        return self._link(ob, hexc)

    def circle(self, x, y, r, hexc, n=24, sy=1.0):
        me = bpy.data.meshes.new("c")
        cx, cy = x / 100, (self.h - y) / 100
        vs = [(cx + r / 100 * math.cos(2 * math.pi * i / n), cy + sy * r / 100 * math.sin(2 * math.pi * i / n), 0)
              for i in range(n)]
        me.from_pydata(vs, [], [tuple(range(n))])
        return self._link(bpy.data.objects.new("c", me), hexc)

    def text(self, x, y, s, size, hexc=INK, align="LEFT", rot=0.0):
        """Text with its baseline at pixel (x, y); size = cap height of about 0.7 x size px."""
        cu = bpy.data.curves.new("t", "FONT")
        cu.body = s
        cu.size = size / 100.0
        cu.align_x = align
        ob = bpy.data.objects.new("t", cu)
        ob.location = (x / 100, (self.h - y) / 100, 0)
        ob.rotation_euler.z = math.radians(rot)
        return self._link(ob, hexc)

    def hline(self, x, y, w, t=2, hexc=INK):
        return self.rect(x, y - t / 2, w, t, hexc)

    def save(self, path):
        sc = self.scene
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True, scene=sc.name)
        return path


def tick(c, x, y, hexc=BLUE):
    c.rect(x, y, 10, 3, hexc, rot=-45)
    c.rect(x + 6, y - 7, 20, 3, hexc, rot=55)


def rota(path):
    c = Canvas("Rota", 1024, 724)
    c.rect(0, 0, 1024, 70, "#2B3A55")
    c.text(40, 50, "NIGHT SECURITY ROTA", 40, "#ECE8DC")
    c.text(984, 50, "w/c Mon 30 Nov", 26, "#ECE8DC", align="RIGHT")
    c.text(40, 112, "DAY", 20)
    c.text(140, 112, "GUARD", 20)
    c.text(360, 112, "ON", 20)
    c.text(450, 112, "OFF", 20)
    c.hline(40, 122, 480, 3)
    rows = [("MON", "T. BRENNAN"), ("TUE", "T. BRENNAN"), ("WED", "T. BRENNAN"), ("THU", "T. BRENNAN"),
            ("FRI", "K. OSEI"), ("SAT", "K. OSEI"), ("SUN", "K. OSEI")]
    for i, (d, g) in enumerate(rows):
        y = 158 + i * 36
        c.text(40, y, d, 20)
        c.text(140, y, g, 20)
        c.text(360, y, "19:00", 20)
        c.text(450, y, "07:00", 20)
        c.hline(40, y + 10, 480, 1, GREY)
    c.text(560, 112, "THE ROUND (all night, about 1 min a lap)", 20)
    c.hline(560, 122, 424, 3)
    steps = ["1  Shop floor, by the sales counter", "2  Round the island", "3  Back hall", "4  Upstairs: upper hall",
             "5  Hall, by the workshop door", "6  Office: desk and windows", "7  Hall, then back down"]
    for i, s in enumerate(steps):
        c.text(560, 158 + i * 36, s, 20)
    c.text(560, 420, "Stop 3 s at every point. Never open", 18)
    c.text(560, 444, "an outside door on the round.", 18)
    c.rect(40, 440, 480, 150, "#E3DCC6")
    c.text(56, 472, "CARRY", 22, RED)
    c.text(56, 506, "Level 2 card on the belt clip, at the back", 19)
    c.text(56, 534, "(office and strong room doors).", 19)
    c.text(56, 562, "Pendant on at all times. Torch.", 19)
    c.text(560, 500, "Radio check 23:00 and 03:00", 19)
    c.text(560, 530, "Handover 07:00 to the day guard", 19)
    c.text(40, 650, "Manager: D. HARTLEY", 18, GREY)
    c.text(984, 650, "Changes in the diary, not on this sheet", 18, GREY, align="RIGHT")
    c.text(700, 610, "K. off Sat 5th - T. covers", 22, BLUE, rot=3)
    return c.save(path)


def checklist(path):
    c = Canvas("Checklist", 724, 1024)
    c.text(362, 80, "CLOSING CHECKLIST", 42, INK, align="CENTER")
    c.text(362, 118, "Last one out: tick every line, sign at the bottom", 18, GREY, align="CENTER")
    c.hline(50, 140, 624, 3)
    items = [("Front door locked, key out", True), ("Canal door locked, thumb turn checked", True),
             ("Side door locked", True), ("Fire exit shut, push bar latched", True),
             ("Safe locked, dial spun", True), ("Kettle and microwave off at the wall", False),
             ("LEAVE ON: office desk lamp,", True), ("workshop bench lamp (insurance)", None),
             ("All other lights off", False)]
    y = 200
    for s, t in items:
        if t is not None:
            c.rect(60, y - 26, 30, 30, INK)
            c.rect(63, y - 23, 24, 24, PAPER)
            if t:
                tick(c, 66, y - 8)
        c.text(110, y, s, 24)
        y += 56
    c.rect(50, y - 10, 624, 150, "#E3DCC6")
    c.text(70, y + 30, "ALARM", 26, RED)
    c.text(70, y + 72, "Keypad by the side door: 2481 then SET", 26)
    c.text(70, y + 110, "30 s to leave by the side door", 22, GREY)
    y += 200
    c.text(70, y, "Checked at closing: front door, canal door,", 20)
    c.text(70, y + 30, "side door, fire exit", 20)
    c.hline(70, y + 110, 300, 2)
    c.text(70, y + 140, "Signed", 18, GREY)
    c.text(110, y + 100, "S. Pike", 30, BLUE, rot=4)
    c.text(420, y + 100, "30/11", 28, BLUE, rot=-2)
    return c.save(path)


def safe_note(path):
    c = Canvas("SafeNote", 1024, 612, paper="#EFE3A6")
    for i in range(6):
        c.hline(0, 150 + i * 80, 1024, 2, "#9DB4D6")
    c.hline(0, 100, 1024, 3, "#D08A8A")
    c.text(80, 210, "SAFE", 70, BLUE, rot=2)
    c.text(110, 370, "R 34 - L 17 - R 82", 92, BLUE, rot=1)
    c.text(140, 480, "(4 turns right first)", 50, BLUE, rot=1)
    c.text(880, 560, "D.H.", 50, BLUE, rot=-3)
    return c.save(path)


def photos(path):
    c = Canvas("Photos", 1024, 1024, paper="#2A2622")
    # q0 top-left: a colour snapshot (a family at the seaside)
    c.rect(0, 0, 512, 512, "#7FA3C2")
    c.rect(0, 300, 512, 212, "#D8C79E")
    c.rect(0, 250, 512, 60, "#3F6E8C")
    for i, (x, col) in enumerate(((150, "#B4473A"), (230, "#2F4E7A"), (300, "#E0D08A"))):
        c.circle(x, 230 - i * 10, 22, "#D9A88A")
        c.rect(x - 30, 252 - i * 10, 60, 130, col)
    # q1 top-right: the founders outside the old shop, sepia
    c.rect(512, 0, 512, 512, "#B9A27E")
    c.rect(560, 60, 416, 300, "#6E5A42")
    c.rect(600, 120, 140, 200, "#C9B897")
    c.rect(800, 110, 140, 250, "#3E3226")
    c.rect(560, 40, 416, 40, "#4A3B2C")
    c.text(768, 72, "HARTLEY & SON  JEWELLERS", 20, "#D8C9A8", align="CENTER")
    for x in (680, 760, 850):
        c.circle(x, 300, 22, "#8C7458")
        c.rect(x - 32, 322, 64, 160, "#4E3F2F")
    c.rect(512, 480, 512, 32, "#9C8766")
    # q2 bottom-left: certificate
    c.rect(0, 512, 512, 512, "#E8DFC8")
    c.rect(20, 532, 472, 472, "#8C6A3C")
    c.rect(28, 540, 456, 456, "#E8DFC8")
    c.text(256, 610, "CERTIFICATE", 40, "#3A2E22", align="CENTER")
    c.text(256, 650, "of Apprenticeship", 24, "#3A2E22", align="CENTER")
    c.text(256, 700, "in the Craft of the Goldsmith", 20, "#3A2E22", align="CENTER")
    c.text(256, 760, "awarded to", 18, "#6E5A42", align="CENTER")
    c.text(256, 806, "DAVID HARTLEY", 32, "#3A2E22", align="CENTER")
    c.text(256, 850, "Canal Street Workshops, 1988", 18, "#6E5A42", align="CENTER")
    c.circle(400, 930, 36, "#9C2F2A")
    c.hline(80, 940, 180, 2, "#3A2E22")
    # q3 bottom-right: the canal bend in grey-green tones
    c.rect(512, 512, 512, 512, "#B8BDB2")
    c.rect(512, 760, 512, 264, "#5E6B62")
    c.rect(560, 600, 150, 170, "#7C7468")
    c.rect(720, 640, 120, 130, "#8E8678")
    c.rect(860, 580, 140, 190, "#6E665A")
    for x in (590, 640, 760, 900, 950):
        c.rect(x, 640, 22, 34, "#3E3B36")
    c.rect(512, 750, 512, 14, "#8C8A80")
    c.circle(768, 1000, 160, "#9CA394", sy=0.5)
    return c.save(path)


def make_all(folder, log=print):
    os.makedirs(folder, exist_ok=True)
    out = {}
    for name, fn in (("Rota", rota), ("Checklist", checklist), ("SafeNote", safe_note), ("Photos", photos)):
        p = os.path.join(folder, f"T_L1_Upper_{name}_BC.png")
        fn(p)
        out[name] = p
        log(f"texture {os.path.basename(p)}")
    for sc in [s for s in bpy.data.scenes if s.name.startswith("Card_")]:
        for ob in list(sc.collection.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.scenes.remove(sc)
    return out
