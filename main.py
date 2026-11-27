"""The World Today: 27 November 2026 in one image.

A pure standard-library Python program that draws a newspaper front
page summarising the world news of Friday 27 November 2026 and
writes it as a deterministic PNG to /output/entry.png (or to the
directory named by MAKEFUN_OUTPUT_DIR when that variable is set).

Stories carried, each reported on 27 November by at least two outlets:
a drone strike in Kuwait kills two Italian technicians, Italy and
Kuwait blame Iran and Tehran denies any role; European leaders pick
Spain's Pablo Hernandez de Cos as the next president of the European
Central Bank, succeeding Christine Lagarde in February; New Zealand's
final election count leaves the ruling coalition one seat short of a
majority, with the centrist Opportunity Party holding the balance of
power; Congo's confirmed Ebola cases pass 12,000 as fighting disrupts
the response; Sanofi agrees a $41 billion cash takeover of US biotech
Insmed, its biggest deal in 20 years. The ticker adds the Thanksgiving
storm on the US East Coast, Israeli strikes in Gaza, Trump urging Putin
to end the aggression, US partners rejecting the new tariff case, and
North Korea reportedly halting arms aid to Russia.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (247, 243, 232)
INK = (26, 26, 26)
RED = (176, 42, 30)
BLUE = (29, 78, 121)
GREY = (96, 96, 96)
LIGHT = (226, 219, 198)
GREEN = (58, 128, 62)
GOLD = (198, 146, 32)
TEAL = (28, 110, 110)
SKY = (18, 52, 96)
ORANGE = (224, 122, 32)


# A 5x7 bitmap font. Each glyph is seven rows of five bits.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17), "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 10, 4, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14), "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31), "3": (14, 17, 1, 6, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14), "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14), "9": (14, 17, 17, 15, 1, 2, 12),
    ".": (0, 0, 0, 0, 0, 12, 12), ",": (0, 0, 0, 0, 12, 4, 8),
    "'": (4, 4, 8, 0, 0, 0, 0), '"': (10, 10, 10, 0, 0, 0, 0),
    "-": (0, 0, 0, 31, 0, 0, 0), ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8), "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 2, 4, 0, 4), "/": (1, 1, 2, 4, 8, 16, 16),
    "(": (2, 4, 8, 8, 8, 4, 2), ")": (8, 4, 2, 2, 2, 4, 8),
    "$": (4, 15, 20, 14, 5, 30, 4), "%": (24, 25, 2, 4, 8, 19, 3),
    "+": (0, 4, 4, 31, 4, 4, 0), "&": (12, 18, 20, 8, 21, 18, 13),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


class Canvas:
    """A tiny RGB framebuffer with just enough drawing for a page."""

    def __init__(self, width, height, colour):
        self.width = width
        self.height = height
        self.pixels = bytearray(colour * (width * height))

    def set(self, x, y, colour):
        if 0 <= x < self.width and 0 <= y < self.height:
            off = (y * self.width + x) * 3
            self.pixels[off:off + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, colour)

    def frame(self, x, y, w, h, colour, thick=3):
        self.rect(x, y, w, thick, colour)
        self.rect(x, y + h - thick, w, thick, colour)
        self.rect(x, y, thick, h, colour)
        self.rect(x + w - thick, y, thick, h, colour)

    def line(self, x0, y0, x1, y1, colour, thick=2):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i // steps
            y = y0 + (y1 - y0) * i // steps
            self.rect(x - thick // 2, y - thick // 2, thick, thick, colour)

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, colour)

    def text(self, x, y, s, scale, colour):
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, colour)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return max(len(s) - 1, 0) * 6 * scale + 5 * scale if s else 0

    def centred(self, y, s, scale, colour):
        x = (self.width - self.text_width(s, scale)) // 2
        self.text(x, y, s, scale, colour)

    def wrapped(self, x, y, s, scale, colour, max_width, leading=None):
        if leading is None:
            leading = 9 * scale
        words = s.split()
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if self.text_width(trial, scale) <= max_width:
                line = trial
            else:
                self.text(x, y, line, scale, colour)
                y += leading
                line = word
        if line:
            self.text(x, y, line, scale, colour)
            y += leading
        return y


def draw_lead(cv, x, y, w, h):
    """Lead picture: drones over a Kuwait air-defence station at night."""
    cv.rect(x, y, w, h, SKY)
    for sx, sy in [(x + 40, y + 30), (x + 120, y + 60), (x + 820, y + 40),
                   (x + 900, y + 90), (x + 60, y + 150), (x + 880, y + 170)]:
        cv.disc(sx, sy, 4, PAPER)
    # Radar dish on the left.
    cv.line(x + 120, y + 150, x + 120, y + 90, PAPER, 4)
    cv.line(x + 90, y + 90, x + 150, y + 90, PAPER, 4)
    cv.line(x + 90, y + 90, x + 110, y + 60, PAPER, 4)
    cv.line(x + 150, y + 90, x + 130, y + 60, PAPER, 4)
    cv.rect(x + 100, y + 150, 40, 8, PAPER)
    # Two drones in the sky.
    for dx, dy in [(x + 420, y + 50), (x + 620, y + 90)]:
        cv.rect(dx, dy, 60, 10, INK)
        cv.rect(dx + 24, dy + 10, 12, 8, INK)
        cv.rect(dx - 14, dy - 4, 28, 4, LIGHT)
        cv.rect(dx + 46, dy - 4, 28, 4, LIGHT)
    # Blast over the station on the right.
    cv.disc(x + 800, y + 150, 34, ORANGE)
    cv.disc(x + 800, y + 150, 22, GOLD)
    cv.disc(x + 800, y + 150, 10, PAPER)
    cv.rect(x + 760, y + 178, 80, 8, LIGHT)
    cv.rect(x + 700, y + 186, 200, 6, GREY)
    cv.text(x + 18, y + h - 30, "DRONES HIT AN AIR DEFENCE STATION", 2, PAPER)


def draw_columns(cv, x, y):
    cv.rect(x + 6, y + 34, 50, 6, INK)
    cv.rect(x + 10, y + 40, 42, 4, INK)
    for i in range(4):
        cv.rect(x + 12 + i * 11, y + 20, 5, 14, INK)
    cv.disc(x + 31, y + 14, 10, INK)
    cv.rect(x + 29, y + 0, 4, 6, INK)


def draw_ballot(cv, x, y):
    cv.rect(x + 6, y + 20, 50, 40, INK)
    cv.rect(x + 10, y + 14, 42, 6, RED)
    cv.line(x + 16, y + 40, x + 26, y + 50, PAPER, 3)
    cv.line(x + 26, y + 50, x + 46, y + 28, PAPER, 3)


def draw_toll_chart(cv, x, y):
    bars = [14, 22, 30, 38, 46]
    for i, bh in enumerate(bars):
        cv.rect(x + i * 12, y + 56 - bh, 8, bh, RED)
    cv.rect(x, y + 56, 60, 3, INK)


def draw_pill(cv, x, y):
    cv.rect(x + 6, y + 24, 50, 16, RED)
    cv.rect(x + 6, y + 24, 25, 16, PAPER)
    cv.frame(x + 6, y + 24, 50, 16, INK, 2)
    cv.line(x + 31, y + 24, x + 31, y + 40, INK, 2)


def story(cv, x, y, w, icon, kicker, headline, body):
    cv.text(x, y, kicker, 2, RED)
    y += 22
    y = cv.wrapped(x, y, headline, 2, INK, w, leading=18)
    y += 4
    icon(cv, x, y)
    y = cv.wrapped(x + 72, y, body, 2, INK, w - 72, leading=18)
    return y


def write_png(path, cv):
    raw = b""
    for yy in range(cv.height):
        raw += b"\x00"
        raw += bytes(cv.pixels[yy * cv.width * 3:(yy + 1) * cv.width * 3])
    data = zlib.compress(raw, 9)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        out += struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.width, cv.height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    cv.frame(8, 8, WIDTH - 16, HEIGHT - 16, INK, 4)
    cv.centred(28, "THE WORLD TODAY", 5, INK)
    cv.centred(78, "FRIDAY 27 NOVEMBER 2026", 2, GREY)
    cv.rect(32, 104, WIDTH - 64, 3, INK)
    y = cv.wrapped(32, 120, "KUWAIT DRONE STRIKE KILLS TWO ITALIANS", 3, INK, WIDTH - 64, leading=28)
    draw_lead(cv, 32, y + 8, WIDTH - 64, 200)
    y = y + 216
    y = cv.wrapped(32, y, "TWO ITALIAN TECHNICIANS WORKING FOR RHEINMETALL ITALIA WERE KILLED ON THURSDAY WHEN DRONES HIT AN AIR DEFENCE STATION IN KUWAIT. ITALY AND KUWAIT BLAMED IRAN. TEHRAN DENIED ANY ROLE AND CALLED THE ATTACK SUSPICIOUS.", 2, INK, WIDTH - 64, leading=18)
    cv.rect(32, y + 6, WIDTH - 64, 3, INK)
    top = y + 18
    end1 = story(cv, 32, top, 464, draw_columns, "EUROPE",
                 "DE COS CHOSEN AS NEXT ECB CHIEF",
                 "EUROPEAN LEADERS PICKED SPAIN'S PABLO HERNANDEZ DE COS TO LEAD THE EUROPEAN CENTRAL BANK FROM FEBRUARY, SUCCEEDING CHRISTINE LAGARDE. LAURENCE BOONE AND MARKUS BRUNNERMEIER JOIN THE BOARD.")
    end2 = story(cv, 528, top, 464, draw_ballot, "NEW ZEALAND",
                 "COALITION ONE SEAT SHORT",
                 "THE FINAL COUNT LEFT THE RULING COALITION WITH 65 OF 130 SEATS, ONE SHORT OF A MAJORITY. PM LUXON NOW NEEDS THE CENTRIST OPPORTUNITY PARTY, NEW TO PARLIAMENT WITH 7 SEATS.")
    mid = max(end1, end2)
    cv.rect(32, mid + 8, WIDTH - 64, 3, INK)
    top2 = mid + 20
    end3 = story(cv, 32, top2, 464, draw_toll_chart, "AFRICA",
                 "CONGO EBOLA CASES PASS 12,000",
                 "CONFIRMED CASES REACHED 12,021, WITH 5,904 DEAD, AS FIGHTING DISRUPTS THE RESPONSE TO THE FASTEST GROWING EBOLA OUTBREAK ON RECORD.")
    end4 = story(cv, 528, top2, 464, draw_pill, "BUSINESS",
                 "SANOFI SEALS $41BN INSMED DEAL",
                 "SANOFI AGREED TO BUY US BIOTECH INSMED FOR $41 BILLION IN CASH, ITS BIGGEST DEAL IN 20 YEARS, AT $175 A SHARE. THE DEAL IS DUE TO CLOSE IN 2027.")
    bottom = max(end3, end4)
    cv.rect(32, bottom + 8, WIDTH - 64, 3, INK)
    cv.wrapped(32, bottom + 18, "THANKSGIVING STORM FLOODS US EAST COAST + ISRAELI STRIKES IN GAZA KILL 8 + TRUMP URGES PUTIN TO END AGGRESSION + US PARTNERS REJECT NEW TARIFF CASE + N KOREA REPORTEDLY HALTS ARMS AID TO RUSSIA", 2, GREY, WIDTH - 64, leading=18)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), cv)


if __name__ == "__main__":
    main()
