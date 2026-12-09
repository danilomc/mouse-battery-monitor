"""
Standalone HID & Battery Diagnostic Tool for Mouse Battery Monitor.
Collects Windows HID interfaces (including mouse, vendor, and battery collections)
and tests live driver detection, saving results to mouse_diagnostico.txt.
"""

from datetime import datetime
import os
import platform
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hid_win import enumerate_hid_devices
from manager import DeviceManager


def get_output_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.getcwd()


def collect_report():
    lines = []
    lines.append("=== Mouse Battery Monitor - Diagnostico HID ===")
    lines.append(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Sistema:   {platform.platform()}")
    lines.append("")

    devices = enumerate_hid_devices()
    relevant = [
        d for d in devices
        if d["usage_page"] >= 0x000A
        or d["out_len"] > 0
        or d["feat_len"] > 0
        or (d["usage_page"] == 0x0001 and d["usage"] == 0x0002)
    ]

    lines.append(f"--- Interfaces HID detectadas ({len(relevant)}) ---")
    for d in relevant:
        lines.append(
            f"VID={d['vid']:04X} PID={d['pid']:04X} "
            f"UP={d['usage_page']:04X} U={d['usage']:04X} "
            f"In={d['in_len']} Out={d['out_len']} Feat={d['feat_len']} "
            f"M={d['manufacturer']!r} P={d['product']!r}"
        )
        lines.append(f"  PATH={d['path']}")

    lines.append("")
    lines.append("--- Teste de leitura dos drivers atuais ---")
    driver_logs = []
    mgr = DeviceManager(on_log=lambda m: driver_logs.append(m))
    mgr.start()
    try:
        for _ in range(25):
            st = mgr.get_status()
            if st["connected"]:
                break
            time.sleep(0.2)
        st = mgr.get_status()
    finally:
        mgr.stop()

    lines.append(f"Driver ativo: {st.get('driver_name')}")
    lines.append(f"Conectado:    {st.get('connected')}")
    lines.append(f"Modelo:       {st.get('model_name')}")
    lines.append(f"Bateria:      {st.get('battery')}%")
    lines.append(f"Carregando:   {st.get('charging')}")
    lines.append(f"Modo:         {st.get('connection_mode')}")
    lines.append(f"Raw HEX:      {st.get('raw_hex')}")
    if driver_logs:
        lines.append("")
        lines.append("--- Logs do driver ---")
        lines.extend(driver_logs)

    return "\n".join(lines)


def main():
    no_pause = "--no-pause" in sys.argv
    report = collect_report()
    print(report)

    out_path = os.path.join(get_output_dir(), "mouse_diagnostico.txt")
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report + "\n")
        print(f"\nRelatorio salvo em: {out_path}")
        print("Envie esse arquivo mouse_diagnostico.txt para analise.")
    except Exception as e:
        print(f"\nErro ao salvar relatorio: {e}")

    if not no_pause:
        try:
            input("\nPressione ENTER para fechar...")
        except EOFError:
            pass


if __name__ == "__main__":
    main()
