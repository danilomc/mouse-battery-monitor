"""
HID Discovery Tool for Mouse Battery Monitor.
Lists vendor-defined and battery-related HID interfaces to help add new mice.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hid_win import enumerate_hid_devices


def main():
    devices = enumerate_hid_devices()
    interesting = [
        d for d in devices
        if d["usage_page"] >= 0x000A or d["out_len"] > 0 or d["feat_len"] > 0
    ]
    if not interesting:
        print("Nenhuma interface HID relevante encontrada.")
        return

    print(f"Encontradas {len(interesting)} interfaces HID relevantes:\n")
    for d in interesting:
        print(
            f"VID={d['vid']:04X} PID={d['pid']:04X} "
            f"UP={d['usage_page']:04X} U={d['usage']:04X} "
            f"In={d['in_len']} Out={d['out_len']} Feat={d['feat_len']} "
            f"M={d['manufacturer']!r} P={d['product']!r}"
        )
        print(f"  PATH={d['path']}")


if __name__ == "__main__":
    main()
