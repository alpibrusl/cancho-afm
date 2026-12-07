# Reads a Digilent Pmod AD1 (two AD7476A) from a Raspberry Pi by driving the pins directly: an independent check of the module.
# Wiring (Pi header pin -> AD1 J1): 24 GPIO8 -> CS, 21 GPIO9 <- D0, 19 GPIO10 <- D1, 23 GPIO11 -> CLK, 25 GND -> GND, 17 3V3 -> VCC.
import lgpio, time, sys
CS, D0, D1, CLK = 8, 9, 10, 11
h = None
for chip in (0, 4):
    try:
        hh = lgpio.gpiochip_open(chip)
        if "rp1" in lgpio.gpio_get_chip_info(hh)[3].lower(): h = hh; break
        lgpio.gpiochip_close(hh)
    except Exception: pass
assert h is not None, "no rp1 gpiochip"
lgpio.gpio_claim_output(h, CS, 1); lgpio.gpio_claim_output(h, CLK, 1)
def frame():
    a = b = 0
    lgpio.gpio_write(h, CS, 0)
    for _ in range(16):
        a = (a << 1) | lgpio.gpio_read(h, D0); b = (b << 1) | lgpio.gpio_read(h, D1)
        lgpio.gpio_write(h, CLK, 0); lgpio.gpio_write(h, CLK, 1)
    lgpio.gpio_write(h, CS, 1)
    return a, b
for name, pull in (("pull-up", lgpio.SET_PULL_UP), ("pull-down", lgpio.SET_PULL_DOWN)):
    lgpio.gpio_claim_input(h, D0, pull); lgpio.gpio_claim_input(h, D1, pull); time.sleep(0.05)
    idle = (lgpio.gpio_read(h, D0), lgpio.gpio_read(h, D1))
    frame(); frame()
    t = time.time(); fr = [frame() for _ in range(8)]; dt = (time.time() - t) / 8
    print(name, "| data pins with CS high:", idle, "| 16-bit frames D0:", [format(a, "016b") for a, _ in fr[:3]], "D1:", [format(b, "016b") for _, b in fr[:3]])
    print("   counts D0", [a & 0xFFF for a, _ in fr], "D1", [b & 0xFFF for _, b in fr], "| %.0f us per frame" % (dt * 1e6))
    lgpio.gpio_free(h, D0); lgpio.gpio_free(h, D1)
lgpio.gpio_free(h, CS); lgpio.gpio_free(h, CLK); lgpio.gpiochip_close(h)
