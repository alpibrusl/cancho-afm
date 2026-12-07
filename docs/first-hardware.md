# First contact with the real board

> 2026-11-02. A Sipeed Tang Nano 20K attached to a Raspberry Pi (Linux, aarch64), loaded with the controller built by `gen/build_fpga.sh` from the SystemVerilog this
> project generates. **The only hardware this project has run on.** Nothing was wired to the board's header pins.

## What was done

1. The OSS CAD Suite 2026-11-01 (Yosys 0.70, nextpnr-himbaechel 0.11.1, Apycula, openFPGALoader 1.2.0) was already installed on the Pi (`~/tools/oss-cad-suite`).
2. `gen/build_fpga.sh` built `afm.fs` there (7.3 MB): 6,000 of 20,736 LUT4 (28%), 3,469 of 15,552 flip-flops (22%), one block RAM, 71.9 MHz estimated against the 27 MHz clock.
3. The board was checked first: `openFPGALoader --detect` saw a Gowin GW2A(R)-18(C) (idcode 0x81b), and no process held its serial ports. The owner had said the robot project
   was not using the board. `openFPGALoader -b tangnano20k afm.fs` loaded it into **SRAM**: a power cycle restores the board to whatever it held.
4. `bench/bringup_serial.py` talked to the board's second USB serial port (`/dev/ttyUSB1`, 115200 baud). It reads the identifier before writing anything and stops if it is not afm_top's.

## Result: 19 of 19 checks passed

The identifier (0xAF500001); CTRL, ZMAX and MOTOR_MAX all 0 at power-on; the SAMPLE_DIV, TUNING and MOTOR_RATE defaults; a write and its read-back; a signed 32-bit word read back
whole; writes to the read-only STATUS and ID refused; a read of an unmapped register refused; with the motor enabled and MOTOR_MAX = 0 a command refused and the position unchanged; the motor disabled
again; STATUS idle and no ADC samples while ADC run is off; and 50 identifier reads in a row with the framing in step.

**What this confirms:** the clock pin (4), the serial pins (69 and 70) and the baud-rate divider (27 MHz / 234) are right; the generated bridge, register file and motor driver's registers behave on
silicon as in simulation; the design fails closed at power-on.

**What it does not:** every pin below (the ADC, the four DACs, the motor driver, the LED mapping) has no wire on it, so none has been checked; the Pmods have not been bought; no analog signal exists.
The loop, the detector and the raster were not run (they need an ADC); the LEDs were not looked at.

## Second run, 2026-11-02: the same checks in cancho, and a bug the hardware found

`host/bringup.cho` repeats the checks as a cancho program over the Tty capability (edition 8, compiled and run on the Pi with the newer compiler): **17 of 17 passed, exit code 0**.
Its declared authority is `heap`, `io_write`, `poll`, `tty_open("/dev")`, `tty_read` and `tty_write`: no files, no network. So the project's own host path, in cancho, works against the board.

**The first run refused the board, correctly and usefully.** The program reads the identifier before writing anything and stops if it is wrong. It stopped, because it compared against
2,941,716,481, which is a wrong decimal copy of 0xAF500001 (the right one is 2,941,255,681). The twin returned the same wrong number, so every test in the repository had passed. The session's
identity check and the serial runner's safety check would have refused the real board. It is now written as the hex literal `0xAF500001` in all of them, and `test_all.sh` checks that the Verilog,
the twin and the host all say the same thing. This is the kind of mistake only a second, independent implementation (the real board) catches.

## Third run: the host code now uses the register table

After the register table (`host/regs.cho`) replaced the bare numbers in the host code, the same `host/bringup.cho` was run on the board again: **17 of 17, exit code 0**.

## Next on the bench

Order the Pmods (`buy-now.md`), wire the AD1 and one DA3 per `gen/afm_top.cst`, and run the tutorial's Part 5 check (a ramp on the DA3 read back by the AD1) with the host program.

After the PID gains moved to Q16 and the sinusoidal fast axis was added (registers 48 and 49, CTRL bit 6), the bitstream was rebuilt on the Pi (timing met at 65.9 MHz estimated, against 27 MHz) and loaded into the FPGA's SRAM. `host/bringup.cho` was run again: **17 of 17, exit code 0**. The new registers and the sine scan have only been exercised in simulation, not on the board.

## 2026-12-07: the board on a Mac, and the first two analog outputs

The same Tang Nano 20K, now on a Mac (macOS, arm64) instead of the Pi. The bitstream was still built on the Pi (the Mac has Yosys but no nextpnr or gowin_pack) from the SystemVerilog generated on the Mac:
6,757 of 20,736 LUT4 (32%), 3,698 flip-flops (23%), 63.5 MHz estimated against 27 MHz. It was loaded into SRAM from the Mac with openFPGALoader 1.2.0 (Homebrew), idcode 0x81b as before.

* **The link, nothing wired:** `bench/bringup_serial.py` 19 of 19 and `host/bringup.cho` 17 of 17 on `/dev/cu.usbserial-<serial>1`, with cancho 0.1.1. The port is now an argument (`host/ttyport.cho`);
  `/dev/ttyUSB1` is still the default. A compiler build of 9 November read a wrong identifier on macOS and the program stopped, writing nothing, as it should; 0.1.1 is right.
* **`host/bench.cho` on a real board for the first time.** `adc 50` with no AD1 attached read 4095 on both channels with zero spread: the pull-ups on the unwired data pins, not a measurement.
* **Z DAC:** a Pmod DA3 on pins 29 (~CS), 30 (DIN), 31 (SCLK), ~LDAC low, GND and 3V3. `bench dac z 32768 bare`: the owner's meter (an Aneng AN8008, DC volts, centre pin of the SMA against its shell) read **1.25 V**; the program expects 1250 mV.
* **X DAC:** a second DA3 on pins 73, 74 and 75. `bench dac x 16384 bare` while Z still held 32768: the meter read **about 0.625 V** on the second module (expected 625 mV), so each module answers to its own channel.
* **Y DAC:** a third DA3 on pins 42 (~CS), 41 (DIN) and 48 (SCLK). `bench dac y 49152 bare` with Z and X still held: the meter read **about 1.875 V** (expected 1875 mV).
* **Drive DAC, and all four at once:** a fourth DA3 on pins 72 (~CS), 71 (DIN) and 76 (SCLK). With Z, X, Y and D held at 32768, 16384, 49152 and 8192 after a power cycle and a reload, the meter read **1251, 624.9, 1875 and 312.7 mV** (expected 1250, 625, 1875 and 312.5).
* **The DA3's J3 header is power, not the output:** its two pins read 0 V and 3.3 V. A loop-back from J3 to the AD1's A0 was tried on a wrong guess that J3 carried the output; `bench ramp` read 0 at every step. The output is only on the SMA (J2). The AD1's J2 is labelled A0, GND, A1, GND, GND, VCC on the board, and its VCC pin read 3.3 V.
* **The AD1, attached but with nothing on its inputs:** `adc 200` read exactly 0 on both channels with zero spread (it read 4095 before the module was attached). The module drives its data lines; that is all this shows.

* **The AD1 does not convert: unresolved.** With the Z DA3's SMA centre joined to A0, then to A1 (1.25 V measured on the pin), both channels read exactly 0 at every DAC code and at HALF 2, 4, 10 and 50. With conversions running, the meter's DC average on the AD1's own pins was CS 1.25 V and CLK 2.3 V (as computed for HALF 2 and SAMPLE_DIV 103) and D0 40 mV; VCC was 3.3 V. With conversions stopped and CS at 3.3 V, D0 and D1 still read 0 V; with those two wires pulled off the AD1, the board read 4095 on both channels again. So pins 27 (CS), 26 (SCK), 28 and 25 (data) and the board's read path are right, and the module holds its data pins low whatever CS does. An independent reader was tried: `bench/ad1_read_pi.py` drives the module from a Raspberry Pi 5's header (GPIO 8 to 11, no gateware of this project in the path), with A0 jumpered to the module's own VCC. It read all ones with the Pi's pull-ups and all zeros with its pull-downs, the same as with nothing attached: the module did not drive its data pins there, not even the leading zeros. The wiring on the Pi was not checked with the meter, so this is weak evidence. Back on the board, with A0 on the Z DA3's output at 1.25 V, both channels read 0 again. Unpowered, D0 and D1 to GND read open circuit on the meter. Not known: whether this AD1 ever worked (its first reading, before any loop, was also 0), and whether the J3 mistake above damaged it: for a time its inputs or its ground were on a power pin.

**What this confirms:** header pins 29, 30, 31, 73, 74, 75, 42, 41, 48, 72, 71 and 76 are where `gen/afm_top.cst` says; the generated DA3 master, the refresh block and MANUAL mode drive a real AD5541A; the DA3's range is 0 to 2.5 V at the four codes tried.

**What it does not:** the readings are one meter at four codes, to the digits the owner reported, with no stated accuracy: not a linearity or noise figure. Which wire holds ~LDAC low (pin 86 or a ground pin) was not recorded, so pin 86 is unchecked.
The motor pins and the parallel ADC pins have not been checked. During the first Z hold the bring-up program was run on the same port by mistake; it passed, and the reading was taken on a later hold.

**Next:** a second AD1 (or an independent reader of this one) to tell a dead module from a fault of the generated SPI master against the real AD7476A, which has only ever met a model of the chip; then the ramp (`bench ramp z 16 bare`), the tutorial's Part 5 check.
