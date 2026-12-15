#!/usr/bin/env python3
"""Mapeia controles (evdev/joydev) para teclas uinput enquanto o mpv estiver em execução."""

from __future__ import annotations

import glob
import os
import select
import struct
import sys
import time

LOG_PATH = "/userdata/system/logs/mpv_pad2key.log"

# Linux input keycodes (linux/input-event-codes.h)
KEY_Q = 16
KEY_O = 24
KEY_A = 30
KEY_J = 36
KEY_COMMA = 51
KEY_DOT = 52
KEY_SPACE = 57
KEY_UP = 103
KEY_LEFT = 105
KEY_RIGHT = 106
KEY_DOWN = 108
KEY_EQUAL = 13
KEY_MINUS = 12

ALL_KEYS = [
    KEY_Q, KEY_O, KEY_A, KEY_J, KEY_COMMA, KEY_DOT,
    KEY_SPACE, KEY_UP, KEY_LEFT, KEY_RIGHT, KEY_DOWN, KEY_EQUAL, KEY_MINUS,
]

# Códigos evdev (es_input.cfg: PS4/Xbox 304..318, Twin USB 288..299)
EVDEV_BTN_MAP = {
    305: KEY_SPACE,  # A / Cross (Play/Pause)
    304: KEY_Q,      # B / Circle (Quit & save)
    307: KEY_J,      # X / Triangle (Subtitles)
    308: KEY_A,      # Y / Square (Audio)
    310: KEY_COMMA,  # L1 (Prev)
    311: KEY_DOT,    # R1 (Next)
    314: KEY_Q,      # Select (Quit & save)
    315: KEY_SPACE,  # Start (Play/Pause)
    316: KEY_O,      # Guide/Hotkey (Progress OSD)
    # Twin USB Joystick
    289: KEY_SPACE,  # A
    290: KEY_Q,      # B
    288: KEY_J,      # X
    291: KEY_A,      # Y
    294: KEY_COMMA,  # L1
    295: KEY_DOT,    # R1
    292: KEY_MINUS,  # L2 (Vol -)
    293: KEY_EQUAL,  # R2 (Vol +)
    296: KEY_Q,      # Select
    297: KEY_SPACE,  # Start
}


def log(msg: str) -> None:
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


class UInputKeyboard:
    UI_SET_EVBIT = 0x40045564
    UI_SET_KEYBIT = 0x40045565
    UI_DEV_CREATE = 0x5501
    UI_DEV_DESTROY = 0x5502
    EV_SYN = 0x00
    EV_KEY = 0x01

    def __init__(self) -> None:
        import fcntl
        self.fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        fcntl.ioctl(self.fd, self.UI_SET_EVBIT, self.EV_KEY)
        for k in ALL_KEYS:
            fcntl.ioctl(self.fd, self.UI_SET_KEYBIT, k)
        dev = struct.pack(
            "80sHHHHI64i64i64i64i",
            b"mpv-pad2key", 0x03, 0x1234, 0x5678, 1, 0,
            *([0] * 256),
        )
        os.write(self.fd, dev)
        fcntl.ioctl(self.fd, self.UI_DEV_CREATE)
        time.sleep(0.2)

    def send_key(self, code: int, value: int) -> None:
        t = int(time.time())
        os.write(self.fd, struct.pack("llHHi", t, 0, self.EV_KEY, code, value))
        os.write(self.fd, struct.pack("llHHi", t, 0, self.EV_SYN, 0, 0))

    def tap(self, code: int) -> None:
        self.send_key(code, 1)
        self.send_key(code, 0)

    def close(self) -> None:
        import fcntl
        try:
            fcntl.ioctl(self.fd, self.UI_DEV_DESTROY)
        except Exception:
            pass
        try:
            os.close(self.fd)
        except Exception:
            pass


def run_with_evdev(kbd: UInputKeyboard) -> bool:
    try:
        import evdev
        from evdev import ecodes
    except ImportError:
        return False

    devices = []
    for path in sorted(glob.glob("/dev/input/event*")):
        try:
            dev = evdev.InputDevice(path)
            if dev.name == "mpv-pad2key":
                dev.close()
                continue
            caps = dev.capabilities()
            keys = set(caps.get(ecodes.EV_KEY, []))
            if any(k in keys for k in EVDEV_BTN_MAP):
                devices.append(dev)
                log(f"evdev attached: {path} ({dev.name})")
            else:
                dev.close()
        except Exception:
            pass

    if not devices:
        log("evdev: no matching gamepads found")
        return False

    fd_map = {d.fd: d for d in devices}
    hat_state = {ecodes.ABS_HAT0X: 0, ecodes.ABS_HAT0Y: 0}
    stick_state = {"x": 0, "y": 0}
    trig_state = {ecodes.ABS_Z: False, ecodes.ABS_RZ: False}

    try:
        while True:
            r, _, _ = select.select(list(fd_map.keys()), [], [], 1.0)
            for fd in r:
                dev = fd_map[fd]
                for ev in dev.read():
                    if ev.type == ecodes.EV_KEY and ev.code in EVDEV_BTN_MAP:
                        if ev.value in (0, 1):
                            kbd.send_key(EVDEV_BTN_MAP[ev.code], ev.value)
                    elif ev.type == ecodes.EV_ABS:
                        if ev.code == ecodes.ABS_HAT0X:
                            prev = hat_state[ecodes.ABS_HAT0X]
                            if ev.value != prev:
                                if prev == -1: kbd.send_key(KEY_LEFT, 0)
                                elif prev == 1: kbd.send_key(KEY_RIGHT, 0)
                                if ev.value == -1: kbd.send_key(KEY_LEFT, 1)
                                elif ev.value == 1: kbd.send_key(KEY_RIGHT, 1)
                                hat_state[ecodes.ABS_HAT0X] = ev.value
                        elif ev.code == ecodes.ABS_HAT0Y:
                            prev = hat_state[ecodes.ABS_HAT0Y]
                            if ev.value != prev:
                                if prev == -1: kbd.send_key(KEY_UP, 0)
                                elif prev == 1: kbd.send_key(KEY_DOWN, 0)
                                if ev.value == -1: kbd.send_key(KEY_UP, 1)
                                elif ev.value == 1: kbd.send_key(KEY_DOWN, 1)
                                hat_state[ecodes.ABS_HAT0Y] = ev.value
                        elif ev.code == ecodes.ABS_Z:
                            pressed = ev.value > 180
                            if pressed and not trig_state[ecodes.ABS_Z]:
                                kbd.tap(KEY_MINUS)
                            trig_state[ecodes.ABS_Z] = pressed
                        elif ev.code == ecodes.ABS_RZ:
                            pressed = ev.value > 180
                            if pressed and not trig_state[ecodes.ABS_RZ]:
                                kbd.tap(KEY_EQUAL)
                            trig_state[ecodes.ABS_RZ] = pressed
    finally:
        for d in devices:
            try:
                d.close()
            except Exception:
                pass
    return True


def run_with_joydev(kbd: UInputKeyboard) -> None:
    fds = {}
    for path in sorted(glob.glob("/dev/input/js*")):
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            fds[fd] = path
            log(f"joydev attached: {path}")
        except Exception as e:
            log(f"joydev open failed {path}: {e}")

    if not fds:
        log("joydev: no /dev/input/js* devices")
        return

    btn_map = {
        0: KEY_Q,
        1: KEY_SPACE,
        2: KEY_J,
        3: KEY_A,
        4: KEY_COMMA,
        5: KEY_DOT,
        8: KEY_Q,
        9: KEY_SPACE,
        10: KEY_O,
    }
    try:
        while True:
            r, _, _ = select.select(list(fds.keys()), [], [], 1.0)
            for fd in r:
                while True:
                    try:
                        data = os.read(fd, 8)
                    except BlockingIOError:
                        break
                    if len(data) < 8:
                        break
                    _, val, ev_type, num = struct.unpack("IhBB", data)
                    ev_base = ev_type & ~0x80
                    if ev_type & 0x80:
                        continue  # ignore init events
                    if ev_base == 1 and num in btn_map:
                        kbd.send_key(btn_map[num], 1 if val else 0)
                    elif ev_base == 2 and num in (6, 7):
                        if num == 6:
                            if val < -16000: kbd.tap(KEY_LEFT)
                            elif val > 16000: kbd.tap(KEY_RIGHT)
                        elif num == 7:
                            if val < -16000: kbd.tap(KEY_UP)
                            elif val > 16000: kbd.tap(KEY_DOWN)
    finally:
        for fd in fds:
            try:
                os.close(fd)
            except Exception:
                pass


def main() -> int:
    try:
        os.remove(LOG_PATH)
    except FileNotFoundError:
        pass
    log("Starting mpv_pad2key")
    try:
        kbd = UInputKeyboard()
    except Exception as e:
        log(f"Failed to create uinput keyboard: {e}")
        return 1
    try:
        if not run_with_evdev(kbd):
            run_with_joydev(kbd)
    except KeyboardInterrupt:
        pass
    finally:
        kbd.close()
        log("Stopped mpv_pad2key")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
