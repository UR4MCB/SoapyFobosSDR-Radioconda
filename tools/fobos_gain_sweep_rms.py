#!/usr/bin/env python3
"""Simple RMS gain sweep for RigExpert Fobos SDR through SoapySDR.

This is a coarse sanity check: it does not measure calibrated RF power. It just
shows whether changing VGA/LNA settings changes the received sample amplitude.
"""
import argparse
import os
import subprocess
import sys


def parse_args():
    p = argparse.ArgumentParser(description="Fobos SDR SoapySDR gain sweep")
    p.add_argument("--backend", default="auto", choices=["auto", "regular", "agile"])
    p.add_argument("--serial", default="")
    p.add_argument("--freq", type=float, default=100e6)
    p.add_argument("--rate", type=float, default=8e6)
    p.add_argument("--lna", type=float, default=0.0, help="LNA value to keep during VGA sweep")
    p.add_argument("--vga-list", default="0,10,20,30", help="Comma-separated VGA values")
    p.add_argument("--reads", type=int, default=20, help="readStream calls per VGA value")
    return p.parse_args()


def main():
    a = parse_args()
    vals = [v.strip() for v in a.vga_list.split(',') if v.strip()]
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fobos_soapy_smoketest.py')
    for vga in vals:
        print("\n=== VGA", vga, "===")
        cmd = [
            sys.executable, script,
            '--backend', a.backend,
            '--freq', str(a.freq),
            '--rate', str(a.rate),
            '--lna', str(a.lna),
            '--vga', vga,
            '--reads', str(a.reads),
        ]
        if a.serial:
            cmd.extend(['--serial', a.serial])
        rc = subprocess.call(cmd)
        if rc != 0:
            print("Subtest failed with code", rc)
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
