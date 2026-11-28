"""Check the advertising of the adv_blinky application with the nRF Sniffer (Windows).

Capture and check:
  python -I check_adv_blinky.py --addr <board address> --port <sniffer COM port> --seconds 20 --keep adv.pcap
Check a saved capture:
  python -I check_adv_blinky.py --addr <board address> --pcap adv.pcap

The expected values come from the application source: non-connectable, non-scannable advertising
(BT_LE_ADV_NCONN_IDENTITY, no scan response data) with the flags and the complete local name.
advInterval is 100..150 ms, plus advDelay 0..10 ms (Core Spec v6.0 Vol 6, Part B, 4.4.2.2.1).
The blinking of the LED is not visible on the air: check it on the board and in the serial log.

A capture file contains the addresses of every nearby advertiser. Do not publish it.
"""
import argparse
import collections
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

TSHARK = shutil.which("tshark") or r"C:\Program Files\Wireshark\tshark.exe"

EXPECTED_NAME = "Adv Blinky"
EXPECTED_AD_TYPES = "0x01,0x09"  # Flags, Complete Local Name


def capture(port, seconds, pcap):
    """Run `nrfutil ble-sniffer sniff` for the given time.

    The sniff process does not end by itself, so it is killed together with its child processes.
    """
    p = subprocess.Popen(["nrfutil", "ble-sniffer", "sniff", "--port", port, "--output-pcap-file", pcap],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(seconds)
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    # this also stops any other nrfutil sniffer that is running on this PC
    subprocess.run(["taskkill", "/F", "/T", "/IM", "nrfutil-ble-sniffer.exe"], capture_output=True)
    time.sleep(1)


def tshark(pcap, flt, fields):
    cmd = [TSHARK, "-r", pcap, "-Y", flt, "-T", "fields", "-E", "separator=|", "-E", "occurrence=a"]
    for f in fields:
        cmd += ["-e", f]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return [(line.split("|") + [""] * len(fields))[:len(fields)] for line in out.splitlines() if line.strip()]


def live_start(pcap):
    """Return the first frame number of the data received during this capture.

    The sniffer can deliver packets left over from earlier use at the start of a file; their
    timestamps jump. Only the frames after the last jump of more than 1 s are analysed.
    """
    t = [float(r[0]) for r in tshark(pcap, "frame", ["frame.time_epoch"])]
    start = 1
    for i in range(1, len(t)):
        if abs(t[i] - t[i - 1]) > 1:
            start = i + 1
    return start


def main():
    ap = argparse.ArgumentParser(description="Check the advertising of the adv_blinky application.")
    ap.add_argument("--addr", required=True, help="advertising address of the board")
    ap.add_argument("--port", help="serial port of the nRF Sniffer, e.g. COM5 (needed to capture)")
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--keep", default="", help="save the capture to this .pcap path")
    ap.add_argument("--pcap", default="", help="analyse this saved capture instead of capturing")
    a = ap.parse_args()
    if not a.pcap and not a.port:
        ap.error("--port is required to capture (or give a saved capture with --pcap)")

    pcap = a.pcap or a.keep or os.path.join(tempfile.mkdtemp(prefix="advcap_"), "cap.pcap")
    if not a.pcap:
        capture(a.port, a.seconds, pcap)
    if not os.path.exists(pcap) or os.path.getsize(pcap) == 0:
        print("capture failed: no pcap")
        return 2

    start = live_start(pcap)
    if start > 1:
        live = os.path.splitext(pcap)[0] + "_live.pcap"
        subprocess.run([TSHARK, "-r", pcap, "-Y", f"frame.number >= {start}", "-w", live], check=True,
                       capture_output=True)
        print(f"      dropped {start - 1} left-over frames before the last time jump; saved {live}")
        pcap = live

    mine = f"btle.advertising_address == {a.addr.lower()}"
    rows = tshark(pcap, mine, ["frame.time_epoch", "nordic_ble.channel", "nordic_ble.rssi",
                               "btle.advertising_header.pdu_type", "btcommon.eir_ad.entry.type",
                               "btcommon.eir_ad.entry.device_name",
                               "btcommon.eir_ad.entry.flags.bredr_not_supported",
                               "btcommon.eir_ad.entry.flags.le_general_discoverable_mode", "nordic_ble.crcok"])
    # a packet with a CRC error was received damaged: its payload says nothing about what the board sent
    crc_bad = sum(r[8] not in ("True", "1") for r in rows)
    rows = [r for r in rows if r[8] in ("True", "1")]
    print(f"      packets excluded because of a CRC error: {crc_bad}")
    ok = True

    def chk(cond, msg):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS  " if cond else "FAIL  ") + msg)

    chk(rows, f"packets with address {a.addr.lower()}: {len(rows)}  (pcap: {pcap})")
    if not rows:
        return 1

    pdus = collections.Counter(r[3] for r in rows)
    adv = [r for r in rows if r[3] == "0x02"]
    chk(adv and set(pdus) == {"0x02"}, f"PDU types: {dict(pdus)}  (0x02 = ADV_NONCONN_IND)")
    chans = collections.Counter(r[1] for r in adv)
    chk({"37", "38", "39"} <= set(chans), f"channels seen: {dict(chans)}")
    rssi = [int(r[2]) for r in adv if r[2].lstrip("-").isdigit()]
    if rssi:
        print(f"      RSSI dBm: min {min(rssi)} / median {int(statistics.median(rssi))} / max {max(rssi)}")

    gaps = []
    for ch in ("37", "38", "39"):
        t = [float(r[0]) for r in adv if r[1] == ch]
        gaps += [(y - x) * 1000 for x, y in zip(t, t[1:]) if 0 < y - x < 0.198]  # below 2 x the minimum interval
    if gaps:
        med = statistics.median(gaps)
        chk(99 <= med <= 161,
            f"interval between events on one channel: median {med:.1f} ms, min {min(gaps):.1f}, max {max(gaps):.1f}, "
            f"n={len(gaps)} (expect 100..160)")
    else:
        chk(False, "not enough packets to measure the interval")

    # BR/EDR Not Supported = 1 and LE General Discoverable Mode = 0 (tshark prints 0x01/0x00 or True/False)
    good = [r for r in adv if r[4] == EXPECTED_AD_TYPES and r[5] == EXPECTED_NAME
            and r[6] in ("0x01", "1", "True") and r[7] in ("0x00", "0", "False")]
    chk(adv and len(good) >= 0.98 * len(adv),
        f"advertising data (flags, name '{EXPECTED_NAME}'): {len(good)}/{len(adv)} packets")
    print("RESULT:", "ALL PASS" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
