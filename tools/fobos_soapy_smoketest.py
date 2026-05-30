#!/usr/bin/env python3
"""Small RigExpert Fobos SDR / SoapySDR smoke test for Radioconda.

It opens the device, configures sample rate/frequency/LNA/VGA, reads several
blocks, and prints simple RMS statistics. It is intentionally independent from
GNU Radio Companion so it can separate hardware/Soapy problems from GRC issues.

v1.4.5 note: Radioconda's SoapySDR Python binding may reject a plain Python
``dict`` in SoapySDR.Device(...). Therefore this script enumerates devices first
and opens the first returned SoapySDRKwargs object, which was verified on the
user's Windows/Radioconda installation.
"""
import argparse
import math
import sys
import time

try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_RX, SOAPY_SDR_CF32
except Exception as exc:
    print("ERROR: failed to import SoapySDR Python module:", exc)
    print("Run this from an activated Radioconda environment.")
    sys.exit(2)

try:
    import numpy as np
except Exception as exc:
    print("ERROR: failed to import numpy:", exc)
    sys.exit(2)


def parse_args():
    p = argparse.ArgumentParser(description="Fobos SDR SoapySDR smoke test")
    p.add_argument("--backend", default="auto", choices=["auto", "regular", "agile"], help="Fobos backend")
    p.add_argument("--serial", default="", help="Optional Fobos serial number")
    p.add_argument("--freq", type=float, default=100e6, help="Center frequency in Hz")
    p.add_argument("--rate", type=float, default=8e6, help="Sample rate in samples/s")
    p.add_argument("--lna", type=float, default=0.0, help="LNA gain, reported Soapy range is normally about 0..33")
    p.add_argument("--vga", type=float, default=10.0, help="VGA gain, reported Soapy range is normally about 0..30/31")
    p.add_argument("--reads", type=int, default=50, help="Number of readStream calls")
    p.add_argument("--block", type=int, default=8192, help="Complex samples per read")
    p.add_argument("--buf-count", type=int, default=16, help="Fobos async buffers queued inside the Soapy module")
    return p.parse_args()


def build_query(args):
    parts = ["driver=fobos"]
    if args.backend != "auto":
        parts.append("backend=" + args.backend)
    if args.serial:
        parts.append("serial=" + args.serial)
    return ",".join(parts)


def kwargs_to_dict(obj):
    try:
        return {str(k): str(v) for k, v in obj.items()}
    except Exception:
        try:
            return dict(obj)
        except Exception:
            return {"raw": str(obj)}


def open_fobos_device(args):
    query = build_query(args)
    print("Enumerating:", query)
    devs = SoapySDR.Device.enumerate(query)
    print("Devices found:", len(devs))
    for i, dev in enumerate(devs):
        print(f"  [{i}]", kwargs_to_dict(dev))
    if not devs:
        print("ERROR: no RigExpert Fobos SDR devices found for query:", query)
        print("Check USB connection, firmware, backend auto/regular/agile selection, and driver installation.")
        sys.exit(1)
    print("Opening first device from enumerate() result...")
    sdr = SoapySDR.Device(devs[0])
    return sdr


def main():
    a = parse_args()
    sdr = open_fobos_device(a)
    print("OPEN OK")
    print("Driver:", sdr.getDriverKey())
    print("Hardware:", sdr.getHardwareKey())
    print("Hardware info:", kwargs_to_dict(sdr.getHardwareInfo()))

    sdr.setSampleRate(SOAPY_SDR_RX, 0, a.rate)
    sdr.setFrequency(SOAPY_SDR_RX, 0, a.freq)
    try:
        sdr.setGainMode(SOAPY_SDR_RX, 0, False)
    except Exception:
        pass
    sdr.setGain(SOAPY_SDR_RX, 0, "LNA", float(a.lna))
    sdr.setGain(SOAPY_SDR_RX, 0, "VGA", float(a.vga))

    print(f"Configured: freq={a.freq/1e6:.6f} MHz, rate={a.rate/1e6:.3f} MS/s, LNA={a.lna}, VGA={a.vga}, buf_count={a.buf_count}")
    stream = sdr.setupStream(SOAPY_SDR_RX, SOAPY_SDR_CF32, [0], {"buf_count": str(a.buf_count)})
    buff = np.empty(a.block, np.complex64)
    sdr.activateStream(stream)

    total = 0
    bad = 0
    rms_acc = 0.0
    peak = 0.0
    t0 = time.time()
    try:
        for _ in range(a.reads):
            sr = sdr.readStream(stream, [buff], len(buff), timeoutUs=1000000)
            if sr.ret > 0:
                x = buff[:sr.ret]
                mag2 = (x.real * x.real + x.imag * x.imag)
                rms_acc += float(np.mean(mag2)) * sr.ret
                peak = max(peak, float(np.max(np.sqrt(mag2))))
                total += sr.ret
            else:
                bad += 1
                print("readStream returned", sr.ret)
    finally:
        try:
            sdr.deactivateStream(stream)
        finally:
            sdr.closeStream(stream)

    dt = max(time.time() - t0, 1e-9)
    rms = math.sqrt(rms_acc / total) if total else 0.0
    print(f"Done: samples={total}, bad_reads={bad}, elapsed={dt:.3f}s, effective_rate={total/dt/1e6:.3f} MS/s")
    print(f"Signal stats: rms={rms:.6g}, peak={peak:.6g}")
    return 0 if total > 0 and bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
