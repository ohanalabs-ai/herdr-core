"""Build the static vector layers under the interactive record and station controls."""

from pathlib import Path
from random import Random


def start(bg):
    global out, rng
    rng = Random(41)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="560" viewBox="0 0 1000 560">']
    rect(0, 0, 1000, 560, bg)


def rect(x, y, w, h, c, r=0):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')


def dot(x, y, r, c):
    out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')


def path(d, c, s="none", w=0):
    out.append(
        f'<path d="{d}" fill="{c}" stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def group(x, y, a=0, k=1):
    out.append(f'<g transform="translate({x} {y}) rotate({a}) scale({k})">')


def end():
    out.append("</g>")


def save(name):
    (Path(__file__).parent / "web" / (name + ".svg")).write_text("".join(out) + "</svg>\n")


def tree(x, y, k=1):
    group(x, y, 0, k)
    dot(5, 8, 19, "#274c3f55")
    rect(-3, 0, 6, 27, "#835b38")
    for i, j, r, c in [
        (1, 0, 20, "#315846"),
        (-6, -4, 15, "#467454"),
        (6, -5, 13, "#548052"),
        (-2, -12, 10, "#729b59"),
        (-8, -13, 5, "#92ac60"),
    ]:
        dot(i, j, r, c)
    end()


def person(x, y, coat, a=0):
    group(x, y, a)
    dot(3, 6, 13, "#49301f38")
    rect(-12, -8, 24, 19, coat, 7)
    for dx in (-13, 13):
        dot(dx, 4, 4, coat)
        dot(dx, 9, 3, "#edb790")
    dot(0, 0, 9, "#f3bc92")
    dot(0, -4, 9, "#412f2a")
    dot(-3, -7, 4, "#68443a")
    end()


def cow(x, y, a, bull=False):
    group(x, y, a)
    c = "#754332" if bull else "#fff3da"
    dark = "#442f28" if bull else "#38352b"
    rect(-18, -7, 43, 23, "#40633759", 11)
    path("M-16 0 Q-26 2 -25 -8", "none", dark, 2)
    rect(-20, -12, 39, 24, c, 11)
    dot(-12, -4, 7, dark)
    dot(0, 6, 6, dark)
    dot(10, -6, 5, dark)
    for i in (-1, 1):
        dot(17, i * 9, 4, dark)
        if bull:
            path(f"M19 {i * 6} l6 {i * 7} -2 {-i * 8}", "#fdddaa")
    rect(15, -8, 16, 16, dark, 5)
    rect(27, -6, 6, 12, "#d5a180", 3)
    end()


def fence(x, y, w, h):
    for i in range(2):
        c = ["#96623d", "#ffdfac"][i]
        path(f"M{x} {y - i * 3} h{w} v{h} h-{w}Z", "none", c, 4)
    for j in range(0, w, 35):
        for b in (y, y + h):
            rect(x + j - 2, b - 8, 5, 12, "#825733")
            rect(x + j - 2, b - 8, 5, 4, "#fbd9a6")


def house(x, y, w, c, light):
    group(x, y)
    rect(7, 15, w, 85, "#45382436", 6)
    rect(3, 40, w - 6, 50, "#f6dfb0")
    rect(w / 2 - 9, 62, 18, 28, "#655340")
    for j in (14, w - 34):
        rect(j, 62, 20, 18, "#fff3d1")
        rect(j + 3, 65, 14, 12, "#497684")
    path(f"M-5 55 L8 0 H{w - 8} L{w + 5} 55Z", c)
    path(f"M-5 55 L8 0 H{w - 8} L{w} 25 H2Z", light)
    rect(0, 23, w, 4, "#ffcc8844")
    rect(20, -6, 12, 18, "#7d5845")
    end()


def farm():
    start("#92b768")
    rect(0, 0, 326, 560, "#cfca88")
    rect(344, 8, 600, 264, "#a7c874", 14)
    rect(344, 300, 620, 265, "#8fba6a", 14)
    for _ in range(440):
        x, y = rng.randrange(1000), rng.randrange(560)
        path(f"M{x} {y} l5 -1", "none", rng.choice(["#fff6b445", "#34623929"]), 2)
    for c, w in [("#cfbe7f", 54), ("#f1d399", 41), ("#f9dda6", 32)]:
        path("M-20 153 H308 Q334 153 334 177 V575 M320 287 H925 M925 150 V400 M334 477 H-10", "none", c, w)
    path("M1000 -30 Q901 70 972 240 T968 610", "none", "#cee2ac", 65)
    path("M1000 -30 Q901 70 972 240 T968 610", "none", "#61a9a7", 51)
    for x in range(8, 950, 33):
        for y in [0, 551]:
            tree(x, y + rng.randint(-9, 8), rng.choice([0.72, 1, 1.2]))
    for y in range(50, 560, 41):
        tree(2, y)
    for x, y in [
        (50, 65),
        (247, 110),
        (292, 56),
        (481, 83),
        (804, 206),
        (602, 409),
        (902, 475),
        (435, 500),
        (60, 435),
        (268, 408),
        (960, 306),
    ]:
        tree(x, y, 1.25)
        tree(x + 26, y + 17, 0.8)
    fence(373, 52, 518, 194)
    fence(373, 329, 514, 182)
    fence(39, 214, 245, 207)
    fence(55, 230, 92, 86)
    fence(176, 230, 87, 86)
    rect(57, 345, 192, 43, "#687675", 4)
    rect(62, 350, 182, 33, "#bcc3a8", 3)
    for x in range(76, 214, 14):
        rect(x, 350, 3, 34, "#8b9588")
    house(82, 40, 130, "#ad5740", "#da7952")
    house(72, 442, 115, "#335753", "#557875")
    for x, y in [(636, 54), (754, 348), (435, 413)]:
        rect(x, y, 58, 24, "#686849", 9)
        rect(x + 3, y + 3, 52, 18, "#66afb3", 7)
    person(142, 150, "#20665f")
    person(184, 150, "#b37636")
    person(274, 359, "#586fb3")
    for x, y, a, b in [
        (448, 148, 22, 0),
        (634, 137, -15, 0),
        (815, 118, 120, 1),
        (469, 400, -25, 1),
        (649, 426, 21, 0),
        (819, 412, 168, 0),
    ]:
        cow(x, y, a, b)
    for j in range(4):
        dot(224 + j * 19, 460, 12, "#ce9244")
        dot(224 + j * 19, 456, 10, "#f3ca66")
        dot(224 + j * 19, 456, 5, "#e5af47")
    save("farm")


def flower(x, y, k, ink):
    group(x, y, 23, k)
    path("M0 33 Q-7 4 0 0 M-3 23 Q-17 20 -18 13 Q-9 12 -3 23 M-4 18 Q8 3 15 9 Q11 17 -4 18", "none", ink, 2)
    for i in range(6):
        group(0, 0, 60 * i)
        path("M0 0 Q-14 -18 -1 -21 Q12 -14 0 0", ink)
        end()
    dot(0, 0, 5, "#e2b350")
    end()


def studio(solo=False, office=False):
    start("#d5b799")
    for j in range(24):
        for i in range(6):
            rect(
                i * 205 - (j % 3) * 68,
                j * 25,
                204,
                24,
                rng.choice(["#dec4a5", "#dfbf99", "#e4ccab", "#ebd2b2"]),
            )
    rect(0, 0, 1000, 119, "#b7ada5" if not office else "#97b8a5")
    rect(0, 119, 1000, 12, "#835b49")
    for j, x in enumerate([172, 389, 606, 823]):
        group(x, 58, rng.randint(-4, 4))
        rect(-56, -41, 116, 93, "#35241922", 2)
        rect(-60, -48, 116, 93, "#6a4840", 2)
        rect(-55, -43, 106, 83, "#fff6df")
        if not office:
            flower(-6, 0, 1.16, ["#224795", "#705485", "#338490", "#af5141"][j])
        else:
            for l in range(4):
                rect(-37 + l * 20, 22 - 10 * l, 13, 12 + 10 * l, "#3c756a")
        end()
    for i, x in enumerate([183, 500, 819]):
        rect(x - 133, 194, 266, 265, "#55362e38", 14)
        rect(x - 140, 185, 266, 265, ["#ab7862", "#8e9ba7", "#829c8b"][i], 10)
        rect(x - 130, 195, 246, 245, "none", 9)
        for dy in [202, 433]:
            rect(x - 121, dy, 227, 3, "#fee5bbac")
        rect(x - 112, 237, 224, 126, "#835943", 8)
        rect(x - 112, 230, 224, 126, "#f0d8b4", 8)
        rect(x - 107, 235, 214, 116, "#ffecca", 5)
        rect(x - 34, 358, 68, 63, "#755745", 14)
        rect(x - 31, 361, 62, 54, "#946949", 12)
        if not solo or i == 1:
            person(x, 377, ["#c67742", "#365370", "#356657"][i], 180)
        if office or i == 0:
            rect(x - 90, 255, 68, 68, "#fffef4")
            if office:
                for j in range(6):
                    rect(x - 84, 263 + j * 9, 50 - j * 4, 3, "#84a397")
            else:
                flower(x - 57, 282, 0.94, "#4365a1")
            rect(x + 8, 249, 73, 52, "#453e3a", 4)
            rect(x + 12, 254, 65, 41, "#aac4ae")
            rect(x + 14, 308, 58, 16, "#bcb1a5")
        else:
            for dx in [-60, 34]:
                for r, c in [
                    (41, "#e3cdaf"),
                    (39, "#fffdf2"),
                    (35, "#4367a6"),
                    (33, "#fdfaf3"),
                    (26, "#d9e0e8"),
                    (24, "#fffdf5"),
                ]:
                    dot(x + dx, 290, r, c)
                flower(x + dx, 286, 0.6, "#3156a2" if i == 1 else "#ba5e45")
            for j in range(4):
                dot(x + 95, 256 + j * 23, 8, ["#2b4686", "#bc6247", "#edac47", "#39777e"][j])
        for dx in [-112, 92]:
            rect(x + dx, 494, 52, 29, "#aa7b5e", 3)
            rect(x + dx, 495, 52, 5, "#ebcfaf")
    for j in range(4):
        for y in [167, 455]:
            tree(17 + j * 320, y, 0.94)
    save("office" if office else "solo" if solo else "art")


if __name__ == "__main__":
    farm()
    studio()
    studio(solo=True)
    studio(office=True)
