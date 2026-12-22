# XPT2046-style resistive touch controller as a scripted SPI peer, behind its own chip select on the same SPI2 bus as
# the ILI9341 (sim/c3.board puts both behind one SPI.SPIMultiplexer).
# Sim addition (this fork): the same SPI2 bus also carries an XPT2046-style resistive touch controller with its own
# chip select (active low). 3-byte exchanges: command, then the 12-bit result in bits 14..3 of the next
# two bytes (XPT2046 datasheet, section 'Digital interface'). Commands: 0xB1 = Z1 pressure, 0xD1 = X, 0x91 = Y.
# MODELED SIMPLIFICATION: the finger is a script of segments in absolute virtual time (start ms, end ms, x0, y0, x1, y1;
# straight line between the ends, pixels of the 320x240 landscape picture), raw = pixel scaled to 0..4095 with no
# calibration offset or noise, pressure a constant 0x600 while a segment is active.
TOUCH_SCRIPT = [
    (2000, 2300, 160, 20, 160, 20),
    (4500, 4800, 265, 20, 265, 20),
    (7000, 7600, 160, 200, 160, 70),
    (10500, 10800, 55, 20, 55, 20),
]


class Slave:
    def __init__(self, ctx):
        self.ctx = ctx
        self.tbyte = 0
        self.tcmd = 0

    def finger(self):
        now = self.ctx.now_us / 1000
        for t0, t1, x0, y0, x1, y1 in TOUCH_SCRIPT:
            if t0 <= now < t1:
                f = (now - t0) / (t1 - t0)
                return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        return None

    def on_transmit(self, b):
        i, self.tbyte = self.tbyte, self.tbyte + 1
        if i == 0:
            self.tcmd = b
            return 0
        p = self.finger()
        v = 0
        if p is not None:
            v = {0xB1: 0x600, 0xD1: int(p[0] * 4095 / 319), 0x91: int(p[1] * 4095 / 239)}.get(self.tcmd, 0)
        v <<= 3
        return (v >> 8) & 0xFF if i == 1 else v & 0xFF

    def on_select(self):
        self.tbyte = 0

    def on_deselect(self):
        pass

    def on_finish(self):
        pass
