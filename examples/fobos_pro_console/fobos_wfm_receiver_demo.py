#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RigExpert Fobos SDR WFM Receiver Demo for GNU Radio / Radioconda.

v1.4.5 Fobos Pro Console tune-bar alignment and raw plot-cursor cleanup:
  * keeps click-to-tune disabled
  * adds internal low-IF offset tuning to keep the desired FM station away from zero-IF/DC
  * user frequency remains the station frequency; hardware LO is shifted by IF offset
  * fixes distortion heard when the station is exactly at the SDR center frequency
  * keeps LNA UI mapping: hardware step 0..2 -> Soapy LNA dB values 0/16/33
  * keeps fixed-width frequency step buttons and aligned RF spectrum/waterfall
  * restores readable waterfall axis labels using a custom operator axis, not scientific notation
  * keeps bottom control cards at a stable fixed height so Station Info text never resizes the graph area
  * formats all operator-visible MHz values with one decimal place
  * replaces built-in spectrum/waterfall axis readouts with simple custom operator axes
  * hides native spinbox arrow buttons for a cleaner premium frequency field
  * aligns tune row controls on a common baseline
  * suppresses clipped raw GNU Radio/Qwt cursor overlay; custom premium readout can be added later

Features:
  * Fobos SDR Soapy source (Regular/Agile/Auto backend)
  * Wide FM demodulator with audio output
  * RF spectrum + waterfall
  * manual station frequency entry and step tuning buttons
  * internal low-IF offset to avoid the DC spike / zero-IF distortion at exact station center
  * click-to-tune intentionally disabled for stability
  * channel bandwidth selector for crowded FM band
  * LNA/VGA/volume controls
  * signal strength indicator
  * RDS 57 kHz subcarrier energy indicator
  * experimental built-in RDS PI/PS/RadioText decoder (no gr-rds dependency)
  * v1.4.5 moves RDS group search off the GNU Radio scheduler path to reduce stutter
"""

import argparse
import math
import signal
import sys
import threading
import time

import numpy as np

from PyQt5 import Qt
try:
    import sip
except ImportError:  # Some PyQt builds expose sip as PyQt5.sip
    from PyQt5 import sip

from gnuradio import gr
from gnuradio import blocks
from gnuradio import analog
from gnuradio import audio
from gnuradio import qtgui
from gnuradio import soapy
from gnuradio import filter as gr_filter
from gnuradio.fft import window
from gnuradio.filter import firdes


class RdsSoftDecoderBlock(gr.sync_block):
    """Experimental low-impact RDS soft decoder.

    Input: complex baseband RDS signal at 19 kS/s, approximately 16 samples/bit.

    v1.4.5 performance fix:
      * GNU Radio work() path is now intentionally lightweight.
      * CRC/group search runs in a daemon background thread, not in the scheduler
        thread that also feeds audio/spectrum/waterfall.
      * Decoder processing is throttled; RDS text may update a little slower, but
        WFM audio and GUI must remain smooth.
    """

    POLY = 0x5B9
    OFFSETS = {
        0x0FC: "A",
        0x198: "B",
        0x168: "C",
        0x350: "Cp",
        0x1B4: "D",
    }

    def __init__(self, sample_rate=19000.0, max_seconds=1.25, decode_interval=1.75):
        gr.sync_block.__init__(
            self,
            name="rds_soft_decoder_light",
            in_sig=[np.complex64],
            out_sig=None,
        )
        self.sample_rate = float(sample_rate)
        self.samples_per_bit = 16
        self.max_samples = int(self.sample_rate * float(max_seconds))
        self.decode_interval = float(decode_interval)
        self.buf = np.empty(0, dtype=np.complex64)
        self.buf_lock = threading.Lock()
        self.pending_lock = threading.Lock()
        self.pending_buf = None
        self.processing = False
        self.decode_event = threading.Event()
        self.last_schedule = 0.0
        self.lock = threading.Lock()
        self.state = {
            "sync": False,
            "groups": 0,
            "pi": "----",
            "pty": "--",
            "ps": "--------",
            "rt": "",
            "last_group": "--",
            "quality": "searching",
        }
        self.ps_segments = [None, None, None, None]
        self.rt_segments = {}
        self.rt_ab_flag = None
        self._last_bits_key = None
        self.worker = threading.Thread(target=self._decoder_loop, daemon=True)
        self.worker.start()

    @staticmethod
    def _bits_to_int(bits):
        v = 0
        for b in bits:
            v = (v << 1) | (1 if b else 0)
        return v

    @classmethod
    def _syndrome_from_bits(cls, bits26):
        reg = cls._bits_to_int(bits26) & ((1 << 26) - 1)
        for pos in range(25, 9, -1):
            if reg & (1 << pos):
                reg ^= cls.POLY << (pos - 10)
        return reg & 0x3FF

    @classmethod
    def _block_data_from_bits(cls, bits26):
        return cls._bits_to_int(bits26[:16]) & 0xFFFF

    @staticmethod
    def _chr(v):
        v &= 0xFF
        if 32 <= v <= 126:
            return chr(v)
        return " "

    def _decode_group(self, datas, names):
        if len(datas) != 4 or names[0] != "A" or names[1] != "B" or names[3] != "D":
            return
        pi = datas[0] & 0xFFFF
        b = datas[1] & 0xFFFF
        group_type = (b >> 12) & 0x0F
        version_b = (b >> 11) & 0x01
        pty = (b >> 5) & 0x1F
        group_name = f"{group_type}{'B' if version_b else 'A'}"

        with self.lock:
            self.state["sync"] = True
            # Count accepted groups conservatively. The previous alpha could count
            # many duplicate groups and waste CPU; this is only an operator status.
            self.state["groups"] = int(self.state.get("groups", 0)) + 1
            self.state["pi"] = f"{pi:04X}"
            self.state["pty"] = str(pty)
            self.state["last_group"] = group_name
            self.state["quality"] = "locked/light"

        if group_type == 0:
            seg = b & 0x03
            d = datas[3]
            chars = self._chr(d >> 8) + self._chr(d)
            self.ps_segments[seg] = chars
            ps = "".join(seg if seg is not None else "--" for seg in self.ps_segments)
            with self.lock:
                self.state["ps"] = ps

        if group_type == 2:
            ab = (b >> 4) & 0x01
            seg = b & 0x0F
            if self.rt_ab_flag is None or self.rt_ab_flag != ab:
                self.rt_segments = {}
                self.rt_ab_flag = ab
            if version_b == 0 and names[2] == "C":
                c = datas[2]
                d = datas[3]
                chars = self._chr(c >> 8) + self._chr(c) + self._chr(d >> 8) + self._chr(d)
                self.rt_segments[seg] = chars
                max_seg = max(self.rt_segments.keys()) if self.rt_segments else -1
                text = "".join(self.rt_segments.get(i, "    ") for i in range(max_seg + 1)).rstrip()
            else:
                d = datas[3]
                chars = self._chr(d >> 8) + self._chr(d)
                self.rt_segments[seg] = chars
                max_seg = max(self.rt_segments.keys()) if self.rt_segments else -1
                text = "".join(self.rt_segments.get(i, "  ") for i in range(max_seg + 1)).rstrip()
            with self.lock:
                self.state["rt"] = text

    def _try_decode_bits(self, bits):
        n = len(bits)
        if n < 104:
            return 0
        valid = 0
        # Cheap duplicate guard for repeated overlapping windows.
        key = (n, int(np.packbits(bits[:min(n, 160)]).sum()) if n else 0)
        if key == self._last_bits_key:
            return 0
        self._last_bits_key = key

        # Scan the hard-bit stream for RDS groups. One or two newly accepted groups
        # per background pass is enough for UI text; do not monopolize the CPU.
        for i in range(0, n - 104):
            chunks = [bits[i + 26 * k:i + 26 * (k + 1)] for k in range(4)]
            syns = [self._syndrome_from_bits(c) for c in chunks]
            names = [self.OFFSETS.get(s, None) for s in syns]
            if names[0] == "A" and names[1] == "B" and names[3] == "D" and names[2] in ("C", "Cp"):
                datas = [self._block_data_from_bits(c) for c in chunks]
                self._decode_group(datas, names)
                valid += 1
                if valid >= 3:
                    break
        return valid

    def _process_samples(self, x):
        if x.size < int(self.sample_rate * 0.45):
            return
        x = x[-min(x.size, self.max_samples):]
        x = x - np.mean(x)
        best_valid = 0
        # Try all 16 timing phases and both differential polarities. This remains
        # intentionally simple, but v1.4.5 runs it off the real-time signal path.
        for phase in range(self.samples_per_bit):
            sym = x[phase::self.samples_per_bit]
            if sym.size < 130:
                continue
            d = np.real(sym[1:] * np.conj(sym[:-1]))
            bits0 = (d < 0).astype(np.uint8)
            best_valid = max(best_valid, self._try_decode_bits(bits0))
            best_valid = max(best_valid, self._try_decode_bits(1 - bits0))
        if best_valid == 0:
            with self.lock:
                if int(self.state.get("groups", 0)) == 0:
                    self.state["quality"] = "searching/light"
                    self.state["sync"] = False

    def _decoder_loop(self):
        while True:
            self.decode_event.wait()
            self.decode_event.clear()
            with self.pending_lock:
                x = self.pending_buf
                self.pending_buf = None
            if x is None:
                self.processing = False
                continue
            try:
                self._process_samples(x)
            except Exception:
                with self.lock:
                    self.state["quality"] = "decoder error"
            finally:
                self.processing = False

    def reset(self):
        """Clear RDS state after retuning so stale station text is not shown."""
        with self.lock:
            self.state = {
                "sync": False,
                "groups": 0,
                "pi": "----",
                "pty": "--",
                "ps": "--------",
                "rt": "",
                "last_group": "--",
                "quality": "searching/light",
            }
        self.ps_segments = [None, None, None, None]
        self.rt_segments = {}
        self.rt_ab_flag = None
        self._last_bits_key = None

    def get_state(self):
        with self.lock:
            return dict(self.state)

    def work(self, input_items, output_items):
        data = input_items[0]
        if data.size:
            arr = np.asarray(data, dtype=np.complex64).copy()
            with self.buf_lock:
                if self.buf.size:
                    self.buf = np.concatenate((self.buf, arr))
                else:
                    self.buf = arr
                if self.buf.size > self.max_samples:
                    self.buf = self.buf[-self.max_samples:]

        now = time.monotonic()
        if (not self.processing) and (now - self.last_schedule >= self.decode_interval):
            with self.buf_lock:
                snap = self.buf.copy()
            if snap.size >= int(self.sample_rate * 0.45):
                self.last_schedule = now
                self.processing = True
                with self.pending_lock:
                    self.pending_buf = snap
                self.decode_event.set()
        return len(data)


class FobosWfmReceiver(gr.top_block, Qt.QWidget):
    def __init__(self, backend="auto", freq_hz=100e6, samp_rate=8e6,
                 lna_gain=0.0, vga_gain=10.0, volume=0.25, serial="",
                 channel_bw_hz=100e3, if_offset_hz=250e3, enable_rds_decode=True):
        gr.top_block.__init__(self, "RigExpert Fobos SDR WFM Receiver")
        Qt.QWidget.__init__(self)

        self.backend = backend
        self.serial = serial
        self.samp_rate = float(samp_rate)
        self.if_decim = 20
        self.if_rate = self.samp_rate / self.if_decim  # 400 kS/s at 8 MS/s
        self.wfm_audio_decim = 10
        self.wfm_audio_rate = self.if_rate / self.wfm_audio_decim  # 40 kS/s at 8 MS/s
        # Resample 40 kS/s to 48 kS/s for standard Windows audio devices.
        self.audio_interp = 6
        self.audio_decim = 5
        self.audio_rate = self.wfm_audio_rate * self.audio_interp / self.audio_decim

        # User-visible station frequency. The actual Fobos LO is intentionally
        # shifted by self.if_offset_hz so the FM station is not located exactly at
        # zero IF. This avoids the common zero-IF/DC spur problem: when a strong FM
        # carrier is exactly at the SDR center, audio can become distorted, while
        # a small manual detune sounds better. Low-IF makes this correction internal.
        self.current_freq_hz = float(freq_hz)
        self.if_offset_hz = float(if_offset_hz)
        if abs(self.if_offset_hz) < 1.0:
            self.if_offset_hz = 0.0
        self.channel_bw_hz = max(70e3, min(180e3, float(channel_bw_hz)))
        self.enable_rds_decode = bool(enable_rds_decode)
        self.channel_transition_hz = 25e3
        self.lna_step = int(max(0, min(2, round(float(lna_gain)))))
        # SoapyFobosSDR currently exposes LNA as a dB-like value. Its backend maps
        # roughly 0/16/33 dB to the three real Fobos LNA steps. The UI keeps the
        # hardware-native operator view: LNA step 0..2.
        self.lna_gain_db = self._lna_step_to_soapy_db(self.lna_step)
        self.vga_gain = max(0.0, min(31.0, float(vga_gain)))
        self.volume = max(0.0, min(1.0, float(volume)))
        self.tune_hint_text = "Enter a station frequency or use the step buttons. Low-IF anti-DC tuning is active."

        self._build_blocks()
        self._build_gui()
        self._connect_blocks()
        self._apply_initial_settings()

    def eventFilter(self, obj, event):
        # The embedded GNU Radio/Qwt widgets show a raw red cursor readout when
        # the mouse moves over the spectrum/waterfall. On Windows this text can
        # be clipped at the top edge and looks like a debug artifact. For the
        # Fobos Pro Console preview we suppress this raw overlay. A custom
        # product-style cursor readout can be implemented later if needed.
        try:
            if obj in getattr(self, '_plot_event_filter_widgets', set()):
                etype = event.type()
                if etype in (Qt.QEvent.MouseMove, Qt.QEvent.ToolTip):
                    return True
        except Exception:
            pass
        return Qt.QWidget.eventFilter(self, obj, event)

    def _device_string(self):
        dev = "driver=fobos"
        if self.backend and self.backend != "auto":
            dev += ",backend=" + self.backend
        if self.serial:
            dev += ",serial=" + self.serial
        return dev

    @staticmethod
    def _lna_step_to_soapy_db(step):
        # Fobos hardware has three LNA states. The current SoapyFobosSDR gain API
        # exposes the LNA element with a 0..33 dB range and converts it internally
        # to hardware indices using round(value / 16) + 1.
        mapping = [0.0, 16.0, 33.0]
        return mapping[int(max(0, min(2, step)))]

    def _hardware_center_hz(self):
        return self.current_freq_hz + self.if_offset_hz

    def _station_offset_in_raw_iq(self):
        # Desired station position in the raw IQ spectrum after LO offset.
        # If hardware LO = station + 250 kHz, the station appears at -250 kHz.
        return -self.if_offset_hz

    def _make_channel_taps(self):
        return firdes.low_pass(
            1.0,
            self.samp_rate,
            self.channel_bw_hz,
            self.channel_transition_hz,
            window.WIN_HAMMING,
            6.76,
        )

    def _build_blocks(self):
        dev = self._device_string()
        stream_args = "buf_count=16"

        self.src = soapy.source(dev, "fc32", 1, "", stream_args, [""], [""])

        # Channel selection before WFM demodulation.
        # v1.4.5 uses a frequency-translating FIR filter, not a plain low-pass.
        # The desired station is received at -IF offset relative to the shifted LO
        # and translated back to baseband before WFM demodulation.
        # This avoids putting the FM carrier directly on the SDR DC spike.
        self.channel_lpf = gr_filter.freq_xlating_fir_filter_ccf(
            self.if_decim,
            self._make_channel_taps(),
            self._station_offset_in_raw_iq(),
            self.samp_rate,
        )

        # Standard broadcast FM audio path.
        self.wfm = analog.wfm_rcv(
            quad_rate=self.if_rate,
            audio_decimation=self.wfm_audio_decim,
        )
        self.audio_resamp = gr_filter.rational_resampler_fff(
            interpolation=self.audio_interp,
            decimation=self.audio_decim,
            taps=[],
            fractional_bw=0,
        )
        self.volume_block = blocks.multiply_const_ff(self.volume)
        self.audio_sink = audio.sink(int(self.audio_rate), "", True)

        # RF signal strength branch, reported as relative dBFS.
        self.sig_mag2 = blocks.complex_to_mag_squared(1)
        self.sig_avg_len = max(1, int(self.if_rate * 0.05))
        self.sig_avg = blocks.moving_average_ff(
            self.sig_avg_len, 1.0 / self.sig_avg_len, 4000
        )
        self.sig_log = blocks.nlog10_ff(10, 1, 0)
        self.sig_probe = blocks.probe_signal_f()

        # RDS presence indicator only. Full RDS text decoding normally requires gr-rds.
        # We FM-demodulate the composite baseband, band-pass around the 57 kHz RDS
        # subcarrier, square it, average it, and show its relative level.
        self.composite_demod = analog.quadrature_demod_cf(
            self.if_rate / (2.0 * math.pi * 75e3)
        )
        self.rds_bpf = gr_filter.fir_filter_fff(
            1,
            firdes.band_pass(
                1.0,
                self.if_rate,
                54e3,
                60e3,
                2e3,
                window.WIN_HAMMING,
                6.76,
            ),
        )
        self.rds_square = blocks.multiply_ff(1)
        self.rds_avg_len = max(1, int(self.if_rate * 0.10))
        self.rds_avg = blocks.moving_average_ff(
            self.rds_avg_len, 1.0 / self.rds_avg_len, 4000
        )
        self.rds_log = blocks.nlog10_ff(10, 1, 0)
        self.rds_probe = blocks.probe_signal_f()

        # Experimental RDS text decoder branch. It intentionally does not depend on
        # external gr-rds packages. If it cannot lock, audio and normal receiver UI
        # are unaffected.
        if self.enable_rds_decode:
            self.rds_zero = analog.sig_source_f(self.if_rate, analog.GR_CONST_WAVE, 0.0, 0.0, 0.0)
            self.rds_float_to_complex = blocks.float_to_complex(1)
            self.rds_nco = analog.sig_source_c(self.if_rate, analog.GR_COS_WAVE, -57e3, 1.0, 0.0)
            self.rds_mixer = blocks.multiply_cc(1)
            self.rds_decode_lpf = gr_filter.fir_filter_ccf(
                1,
                firdes.low_pass(
                    1.0,
                    self.if_rate,
                    4.2e3,
                    2.0e3,
                    window.WIN_HAMMING,
                    6.76,
                ),
            )
            self.rds_resamp_19k = gr_filter.rational_resampler_ccc(
                interpolation=19,
                decimation=int(round(self.if_rate / 1000.0)),
                taps=[],
                fractional_bw=0.35,
            )
            self.rds_decoder = RdsSoftDecoderBlock(sample_rate=19000.0)
        else:
            self.rds_decoder = None

        # Visualization.
        self.freq_sink = qtgui.freq_sink_c(
            32768,
            window.WIN_BLACKMAN_hARRIS,
            self._hardware_center_hz(),
            self.samp_rate,
            "",
            1,
        )
        self.freq_sink.set_update_time(0.10)
        self.freq_sink.set_y_axis(-140, -40)
        self.freq_sink.set_y_label("Power", "dB")
        self.freq_sink.enable_grid(True)
        # The built-in QtGUI axis formatter uses values like 98.000 MHz.
        # Fobos Pro Console uses custom operator axes below/left with one decimal.
        try:
            self.freq_sink.enable_axis_labels(False)
        except Exception:
            pass
        self.freq_sink.enable_control_panel(False)
        self.freq_sink.set_line_label(0, "Fobos SDR")
        self.freq_sink.set_line_width(0, 1)
        # Remove the right-side legend so the RF spectrum and waterfall use similar width.
        try:
            self.freq_sink.disable_legend()
        except Exception:
            pass

        self.waterfall = qtgui.waterfall_sink_c(
            2048,
            window.WIN_BLACKMAN_hARRIS,
            self._hardware_center_hz(),
            self.samp_rate,
            "Waterfall",
            1,
        )
        self.waterfall.set_update_time(0.10)
        self.waterfall.set_intensity_range(-130, -45)
        try:
            self.waterfall.disable_legend()
        except Exception:
            pass

    def _build_gui(self):
        self.setWindowTitle("RigExpert Fobos Pro Console — WFM Receiver")
        self.setObjectName("RootWindow")
        self.resize(1280, 920)
        self.setMinimumSize(1120, 780)
        self.setStyleSheet(self._app_stylesheet())

        root = Qt.QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # ------------------------------------------------------------------
        # Premium brand header
        # ------------------------------------------------------------------
        header = Qt.QFrame()
        header.setObjectName("Header")
        header_layout = Qt.QHBoxLayout(header)
        header_layout.setContentsMargins(18, 14, 18, 14)
        header_layout.setSpacing(16)

        brand_box = Qt.QVBoxLayout()
        brand_title = Qt.QLabel("RigExpert Fobos SDR")
        brand_title.setObjectName("BrandTitle")
        brand_subtitle = Qt.QLabel("Fobos Pro Console · Professional Wideband Receiver")
        brand_subtitle.setObjectName("BrandSubtitle")
        brand_box.addWidget(brand_title)
        brand_box.addWidget(brand_subtitle)
        header_layout.addLayout(brand_box, 1)

        self.device_badge = Qt.QLabel("● Connected")
        self.device_badge.setObjectName("ConnectedBadge")
        self.backend_badge = Qt.QLabel(f"Backend: {self.backend}")
        self.backend_badge.setObjectName("HeaderBadge")
        self.rate_badge = Qt.QLabel(f"{self.samp_rate / 1e6:.1f} MS/s")
        self.rate_badge.setObjectName("HeaderBadge")
        header_layout.addWidget(self.device_badge)
        header_layout.addWidget(self.backend_badge)
        header_layout.addWidget(self.rate_badge)
        root.addWidget(header)

        # ------------------------------------------------------------------
        # Frequency / station control card
        # ------------------------------------------------------------------
        tune_card = Qt.QFrame()
        tune_card.setObjectName("Card")
        tune_layout = Qt.QGridLayout(tune_card)
        tune_layout.setContentsMargins(18, 14, 18, 14)
        tune_layout.setHorizontalSpacing(10)
        tune_layout.setVerticalSpacing(8)
        tune_layout.setColumnStretch(0, 0)
        tune_layout.setColumnStretch(1, 1)

        freq_caption = Qt.QLabel("STATION FREQUENCY")
        freq_caption.setObjectName("SectionCaption")
        tune_layout.addWidget(freq_caption, 0, 0, 1, 2)

        self.freq_spin = Qt.QDoubleSpinBox()
        self.freq_spin.setObjectName("FrequencySpin")
        # Native up/down arrows looked dated and visually asymmetric in the
        # premium tune panel. Frequency changes are handled by direct entry and
        # the dedicated step buttons instead.
        self.freq_spin.setButtonSymbols(Qt.QAbstractSpinBox.NoButtons)
        self.freq_spin.setFixedHeight(66)
        self.freq_spin.setRange(50.0, 6000.0)
        # Normal operator display: one decimal place in MHz = 100 kHz resolution.
        # This keeps the UI clean and matches the requested step buttons.
        self.freq_spin.setDecimals(1)
        self.freq_spin.setSingleStep(0.1)
        self.freq_spin.setKeyboardTracking(False)
        self.freq_spin.setValue(self.current_freq_hz / 1e6)
        self.freq_spin.setSuffix(" MHz")
        self.freq_spin.valueChanged.connect(self._on_freq_spin_changed)
        tune_layout.addWidget(self.freq_spin, 1, 0, 1, 2, Qt.Qt.AlignVCenter)

        step_box = Qt.QWidget()
        step_box.setObjectName("TransparentPanel")
        step_layout = Qt.QHBoxLayout(step_box)
        step_layout.setContentsMargins(0, 0, 0, 0)
        step_layout.setSpacing(8)
        step_buttons = [
            ("−1 MHz", -1e6),
            ("−100 kHz", -100e3),
            ("+100 kHz", 100e3),
            ("+1 MHz", 1e6),
        ]
        for label, delta_hz in step_buttons:
            btn = Qt.QPushButton(label)
            btn.setObjectName("StepButton")
            btn.setFixedWidth(112)
            btn.setMinimumHeight(34)
            btn.clicked.connect(lambda checked=False, d=delta_hz: self._step_frequency(d))
            step_layout.addWidget(btn)
        step_layout.addStretch(1)
        tune_layout.addWidget(step_box, 1, 2, 1, 8, Qt.Qt.AlignVCenter)

        self.tune_hint_label = Qt.QLabel("")
        self.tune_hint_label.setVisible(False)

        self.signal_label = Qt.QLabel("Signal\n--- dBFS")
        self.signal_label.setObjectName("MetricCard")
        self.signal_label.setFixedSize(150, 64)
        self.signal_label.setAlignment(Qt.Qt.AlignLeft | Qt.Qt.AlignVCenter)
        self.rds_label = Qt.QLabel("RDS Experimental\nsearching")
        self.rds_label.setObjectName("MetricCard")
        self.rds_label.setFixedSize(340, 64)
        self.rds_label.setAlignment(Qt.Qt.AlignLeft | Qt.Qt.AlignVCenter)
        tune_layout.addWidget(self.signal_label, 1, 10, 1, 1, Qt.Qt.AlignVCenter)
        tune_layout.addWidget(self.rds_label, 1, 11, 1, 1, Qt.Qt.AlignVCenter)
        root.addWidget(tune_card)

        # ------------------------------------------------------------------
        # Main visualization area
        # ------------------------------------------------------------------
        views_card = Qt.QFrame()
        views_card.setObjectName("Card")
        views_layout = Qt.QVBoxLayout(views_card)
        views_layout.setContentsMargins(14, 12, 14, 14)
        views_layout.setSpacing(8)

        graph_header = Qt.QHBoxLayout()
        graph_title = Qt.QLabel("RF SPECTRUM & WATERFALL")
        graph_title.setObjectName("SectionCaption")
        self.low_if_label = Qt.QLabel(self._low_if_status_text())
        self.low_if_label.setObjectName("GraphStatus")
        graph_header.addWidget(graph_title)
        graph_header.addStretch(1)
        graph_header.addWidget(self.low_if_label)
        views_layout.addLayout(graph_header)

        views = Qt.QSplitter(Qt.Qt.Vertical)
        self.freq_win = sip.wrapinstance(self.freq_sink.qwidget(), Qt.QWidget)
        self.waterfall_win = sip.wrapinstance(self.waterfall.qwidget(), Qt.QWidget)

        # Product UI axis strategy for the RF spectrum:
        # GNU Radio/Qwt displays MHz ticks with three decimals by default.
        # The Pro Console uses a custom axis so every operator-visible MHz value
        # stays compact: 100.0 MHz instead of 100.000 MHz.
        self.freq_container = Qt.QWidget()
        self.freq_container.setObjectName("TransparentPanel")
        spectrum_outer = Qt.QVBoxLayout(self.freq_container)
        spectrum_outer.setContentsMargins(0, 0, 0, 0)
        spectrum_outer.setSpacing(2)

        self.spectrum_title = Qt.QLabel("RF Spectrum")
        self.spectrum_title.setObjectName("PlotTitle")
        self.spectrum_title.setAlignment(Qt.Qt.AlignCenter)
        spectrum_outer.addWidget(self.spectrum_title, 0)

        spectrum_row = Qt.QHBoxLayout()
        spectrum_row.setContentsMargins(0, 0, 0, 0)
        spectrum_row.setSpacing(0)

        self.spectrum_y_axis = Qt.QFrame()
        self.spectrum_y_axis.setObjectName("WaterfallAxis")
        self.spectrum_y_axis.setFixedWidth(86)
        spectrum_y_layout = Qt.QVBoxLayout(self.spectrum_y_axis)
        spectrum_y_layout.setContentsMargins(0, 0, 8, 0)
        spectrum_y_layout.setSpacing(0)
        for text in ["-40", "-60", "-80", "-100", "-120", "-140"]:
            lbl = Qt.QLabel(text)
            lbl.setObjectName("AxisTickLabel")
            lbl.setAlignment(Qt.Qt.AlignRight | Qt.Qt.AlignVCenter)
            spectrum_y_layout.addWidget(lbl)
            if text != "-140":
                spectrum_y_layout.addStretch(1)
        spectrum_row.addWidget(self.spectrum_y_axis, 0)
        spectrum_row.addWidget(self.freq_win, 1)
        spectrum_outer.addLayout(spectrum_row, 1)

        spectrum_x_row = Qt.QHBoxLayout()
        spectrum_x_row.setContentsMargins(0, 0, 0, 0)
        spectrum_x_row.setSpacing(0)
        spectrum_x_row.addSpacing(86)
        self.spectrum_x_left = Qt.QLabel("")
        self.spectrum_x_center = Qt.QLabel("")
        self.spectrum_x_right = Qt.QLabel("")
        for lbl, align in [
            (self.spectrum_x_left, Qt.Qt.AlignLeft),
            (self.spectrum_x_center, Qt.Qt.AlignCenter),
            (self.spectrum_x_right, Qt.Qt.AlignRight),
        ]:
            lbl.setObjectName("AxisTickLabel")
            lbl.setAlignment(align | Qt.Qt.AlignVCenter)
            spectrum_x_row.addWidget(lbl, 1)
        spectrum_outer.addLayout(spectrum_x_row, 0)

        self.spectrum_x_title = Qt.QLabel("Frequency (MHz)")
        self.spectrum_x_title.setObjectName("AxisTitle")
        self.spectrum_x_title.setAlignment(Qt.Qt.AlignCenter)
        spectrum_outer.addWidget(self.spectrum_x_title, 0)

        # Product UI axis strategy for the waterfall:
        # GNU Radio/Qwt may show the waterfall time axis as scientific notation
        # (5.00e+00), which looks unfinished. In v1.4.1 we disabled all waterfall
        # axis labels, but that removed too much information. v1.4.5 keeps the
        # raw waterfall widget clean and adds our own human-readable operator axis.
        try:
            self.waterfall.enable_axis_labels(False)
        except Exception:
            pass

        self.waterfall_container = Qt.QWidget()
        self.waterfall_container.setObjectName("TransparentPanel")
        waterfall_outer = Qt.QVBoxLayout(self.waterfall_container)
        waterfall_outer.setContentsMargins(0, 0, 0, 0)
        waterfall_outer.setSpacing(2)

        waterfall_row = Qt.QHBoxLayout()
        waterfall_row.setContentsMargins(0, 0, 0, 0)
        waterfall_row.setSpacing(0)

        self.waterfall_time_axis = Qt.QFrame()
        self.waterfall_time_axis.setObjectName("WaterfallAxis")
        self.waterfall_time_axis.setFixedWidth(86)
        time_axis_layout = Qt.QVBoxLayout(self.waterfall_time_axis)
        time_axis_layout.setContentsMargins(0, 0, 8, 0)
        time_axis_layout.setSpacing(0)
        self.waterfall_time_labels = []
        for text in ["20 s", "15 s", "10 s", "5 s", "0 s"]:
            lbl = Qt.QLabel(text)
            lbl.setObjectName("AxisTickLabel")
            lbl.setAlignment(Qt.Qt.AlignRight | Qt.Qt.AlignVCenter)
            self.waterfall_time_labels.append(lbl)
            time_axis_layout.addWidget(lbl)
            if text != "0 s":
                time_axis_layout.addStretch(1)
        waterfall_row.addWidget(self.waterfall_time_axis, 0)
        waterfall_row.addWidget(self.waterfall_win, 1)
        waterfall_outer.addLayout(waterfall_row, 1)

        waterfall_x_row = Qt.QHBoxLayout()
        waterfall_x_row.setContentsMargins(0, 0, 0, 0)
        waterfall_x_row.setSpacing(0)
        waterfall_x_row.addSpacing(86)
        self.waterfall_x_left = Qt.QLabel("")
        self.waterfall_x_center = Qt.QLabel("")
        self.waterfall_x_right = Qt.QLabel("")
        for lbl, align in [
            (self.waterfall_x_left, Qt.Qt.AlignLeft),
            (self.waterfall_x_center, Qt.Qt.AlignCenter),
            (self.waterfall_x_right, Qt.Qt.AlignRight),
        ]:
            lbl.setObjectName("AxisTickLabel")
            lbl.setAlignment(align | Qt.Qt.AlignVCenter)
            waterfall_x_row.addWidget(lbl, 1)
        waterfall_outer.addLayout(waterfall_x_row, 0)

        self.waterfall_x_title = Qt.QLabel("Frequency (MHz)")
        self.waterfall_x_title.setObjectName("AxisTitle")
        self.waterfall_x_title.setAlignment(Qt.Qt.AlignCenter)
        waterfall_outer.addWidget(self.waterfall_x_title, 0)
        self._update_waterfall_axis_labels()
        self._suppress_raw_plot_cursor_overlay()

        views.addWidget(self.freq_container)
        views.addWidget(self.waterfall_container)
        views.setStretchFactor(0, 1)
        views.setStretchFactor(1, 1)
        views.setSizes([335, 345])
        views_layout.addWidget(views, 1)
        root.addWidget(views_card, 1)

        # ------------------------------------------------------------------
        # Bottom operator deck
        # ------------------------------------------------------------------
        self.deck_widget = Qt.QWidget()
        self.deck_widget.setObjectName("TransparentPanel")
        self.deck_widget.setFixedHeight(188)
        deck = Qt.QHBoxLayout(self.deck_widget)
        deck.setContentsMargins(0, 0, 0, 0)
        deck.setSpacing(10)
        root.addWidget(self.deck_widget, 0)

        rf_card = Qt.QFrame()
        rf_card.setObjectName("ControlCard")
        rf_card.setFixedHeight(180)
        rf_card.setSizePolicy(Qt.QSizePolicy.Expanding, Qt.QSizePolicy.Fixed)
        rf_layout = Qt.QGridLayout(rf_card)
        rf_layout.setContentsMargins(16, 12, 16, 12)
        rf_layout.setHorizontalSpacing(10)
        rf_layout.setVerticalSpacing(8)
        rf_title = Qt.QLabel("RF GAIN")
        rf_title.setObjectName("SectionCaption")
        rf_layout.addWidget(rf_title, 0, 0, 1, 3)

        self.lna_label = Qt.QLabel("LNA")
        self.lna_label.setObjectName("FieldLabel")
        self.lna_buttons = []
        lna_group = Qt.QButtonGroup(self)
        lna_group.setExclusive(True)
        lna_box = Qt.QWidget()
        lna_box.setObjectName("TransparentPanel")
        lna_layout = Qt.QHBoxLayout(lna_box)
        lna_layout.setContentsMargins(0, 0, 0, 0)
        lna_layout.setSpacing(4)
        for step in range(3):
            b = Qt.QPushButton(str(step))
            b.setCheckable(True)
            b.setObjectName("SegmentButton")
            b.setFixedSize(42, 30)
            lna_group.addButton(b, step)
            self.lna_buttons.append(b)
            lna_layout.addWidget(b)
        self.lna_buttons[self.lna_step].setChecked(True)
        lna_group.buttonClicked[int].connect(self._on_lna_button_clicked)
        rf_layout.addWidget(self.lna_label, 1, 0)
        rf_layout.addWidget(lna_box, 1, 1, 1, 2)

        self.vga_label = Qt.QLabel()
        self.vga_label.setObjectName("FieldLabel")
        self.vga_slider = Qt.QSlider(Qt.Qt.Horizontal)
        self.vga_slider.setRange(0, 31)
        self.vga_slider.setTickPosition(Qt.QSlider.TicksBelow)
        self.vga_slider.setTickInterval(1)
        self.vga_slider.setValue(int(round(self.vga_gain)))
        self.vga_slider.valueChanged.connect(self._on_vga_changed)
        rf_layout.addWidget(self.vga_label, 2, 0)
        rf_layout.addWidget(self.vga_slider, 2, 1, 1, 2)
        deck.addWidget(rf_card, 1)

        audio_card = Qt.QFrame()
        audio_card.setObjectName("ControlCard")
        audio_card.setFixedHeight(180)
        audio_card.setSizePolicy(Qt.QSizePolicy.Expanding, Qt.QSizePolicy.Fixed)
        audio_layout = Qt.QGridLayout(audio_card)
        audio_layout.setContentsMargins(16, 12, 16, 12)
        audio_layout.setHorizontalSpacing(10)
        audio_layout.setVerticalSpacing(8)
        audio_title = Qt.QLabel("AUDIO / CHANNEL")
        audio_title.setObjectName("SectionCaption")
        audio_layout.addWidget(audio_title, 0, 0, 1, 2)

        self.volume_label = Qt.QLabel(f"Volume: {int(self.volume * 100)}%")
        self.volume_label.setObjectName("FieldLabel")
        self.volume_slider = Qt.QSlider(Qt.Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(int(self.volume * 100))
        self.volume_slider.valueChanged.connect(self._on_volume_changed)
        audio_layout.addWidget(self.volume_label, 1, 0)
        audio_layout.addWidget(self.volume_slider, 1, 1)

        self.channel_bw_combo = Qt.QComboBox()
        channel_modes = [
            ("80 kHz · Extra narrow", 80e3),
            ("90 kHz · Crowded band", 90e3),
            ("100 kHz · Clean FM", 100e3),
            ("120 kHz · Wide FM / RDS", 120e3),
            ("150 kHz · Diagnostic", 150e3),
        ]
        selected_index = 1
        for idx, (label, bw_hz) in enumerate(channel_modes):
            self.channel_bw_combo.addItem(label, float(bw_hz))
            if abs(float(bw_hz) - self.channel_bw_hz) < 1.0:
                selected_index = idx
        self.channel_bw_combo.setCurrentIndex(selected_index)
        self.channel_bw_combo.currentIndexChanged.connect(self._on_channel_bw_changed)
        self.channel_bw_note = Qt.QLabel("Use 80/90 kHz if adjacent stations are audible.")
        self.channel_bw_note.setObjectName("HintLabel")
        audio_layout.addWidget(Qt.QLabel("Channel BW"), 2, 0)
        audio_layout.addWidget(self.channel_bw_combo, 2, 1)
        audio_layout.addWidget(self.channel_bw_note, 3, 0, 1, 2)
        deck.addWidget(audio_card, 1)

        station_card = Qt.QFrame()
        station_card.setObjectName("ControlCard")
        station_card.setFixedHeight(180)
        station_card.setSizePolicy(Qt.QSizePolicy.Expanding, Qt.QSizePolicy.Fixed)
        station_layout = Qt.QVBoxLayout(station_card)
        station_layout.setContentsMargins(16, 12, 16, 12)
        station_layout.setSpacing(6)
        station_title = Qt.QLabel("STATION INFO")
        station_title.setObjectName("SectionCaption")
        station_layout.addWidget(station_title)
        self.rds_text_label = Qt.QLabel("RDS Experimental · no valid text yet")
        self.rds_text_label.setObjectName("RdsText")
        self.rds_text_label.setWordWrap(False)
        self.rds_text_label.setFixedHeight(54)
        self.rds_text_label.setSizePolicy(Qt.QSizePolicy.Ignored, Qt.QSizePolicy.Fixed)
        station_layout.addWidget(self.rds_text_label)
        self.status_label = Qt.QLabel(self._status_text())
        self.status_label.setObjectName("StatusLine")
        self.status_label.setWordWrap(False)
        self.status_label.setFixedHeight(44)
        self.status_label.setSizePolicy(Qt.QSizePolicy.Ignored, Qt.QSizePolicy.Fixed)
        station_layout.addWidget(self.status_label)
        station_layout.addStretch(1)
        deck.addWidget(station_card, 1)

        self._update_gain_labels()
        self._set_fixed_label_text(self.status_label, self._status_text())

        self.timer = Qt.QTimer(self)
        self.timer.timeout.connect(self._update_indicators)
        self.timer.start(250)

    def _suppress_raw_plot_cursor_overlay(self):
        self._plot_event_filter_widgets = set()
        def install(w):
            try:
                self._plot_event_filter_widgets.add(w)
                w.setMouseTracking(False)
                w.installEventFilter(self)
                for child in w.findChildren(Qt.QWidget):
                    self._plot_event_filter_widgets.add(child)
                    child.setMouseTracking(False)
                    child.installEventFilter(self)
            except Exception:
                pass
        install(self.freq_win)
        install(self.waterfall_win)

    def _app_stylesheet(self):
        return """
        QWidget {
            color: #17202A;
            font-family: Segoe UI, Arial, sans-serif;
            font-size: 10pt;
        }
        QWidget#RootWindow {
            background: #F3F6FA;
        }
        QWidget#TransparentPanel {
            background: transparent;
        }
        QFrame#Header {
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #0B2D4D, stop:1 #006DCC);
            border-radius: 14px;
        }
        QLabel#BrandTitle {
            color: white;
            font-size: 20pt;
            font-weight: 700;
            background: transparent;
        }
        QLabel#BrandSubtitle {
            color: #D7E9FF;
            font-size: 10pt;
            background: transparent;
        }
        QLabel#ConnectedBadge {
            color: #CFFBE1;
            background: rgba(255,255,255,0.14);
            border: 1px solid rgba(255,255,255,0.24);
            border-radius: 12px;
            padding: 7px 12px;
            font-weight: 600;
        }
        QLabel#HeaderBadge {
            color: white;
            background: rgba(255,255,255,0.12);
            border: 1px solid rgba(255,255,255,0.20);
            border-radius: 12px;
            padding: 7px 12px;
        }
        QFrame#Card {
            background: #FFFFFF;
            border: 1px solid #D9E2EC;
            border-radius: 14px;
        }
        QFrame#ControlCard {
            background: #FFFFFF;
            border: 1px solid #C7D7EA;
            border-radius: 16px;
        }
        QLabel#SectionCaption {
            color: #0B2D4D;
            font-size: 9pt;
            font-weight: 800;
            letter-spacing: 1px;
            background: transparent;
        }
        QLabel#FieldLabel {
            color: #344054;
            font-weight: 600;
            background: transparent;
        }
        QLabel#HintLabel, QLabel#GraphStatus, QLabel#StatusLine {
            color: #5F6B7A;
            background: transparent;
        }
        QLabel#RdsText {
            color: #17202A;
            background: transparent;
            font-size: 10.5pt;
        }

        QFrame#WaterfallAxis {
            background: transparent;
        }
        QLabel#AxisTickLabel {
            color: #17202A;
            background: transparent;
            font-size: 9.5pt;
            font-weight: 500;
        }
        QLabel#AxisTitle {
            color: #17202A;
            background: transparent;
            font-size: 10.5pt;
            font-weight: 700;
        }
        QLabel#MetricCard {
            color: #0B2D4D;
            background: #EEF6FF;
            border: 1px solid #B9D9FF;
            border-radius: 12px;
            padding: 8px 12px;
            font-size: 11pt;
            font-weight: 700;
        }
        QDoubleSpinBox#FrequencySpin {
            background: #F8FBFF;
            border: 2px solid #9BC8FF;
            border-radius: 12px;
            padding: 8px 16px;
            font-size: 20pt;
            font-weight: 700;
            color: #0B2D4D;
            selection-background-color: #0077E6;
        }
        QDoubleSpinBox#FrequencySpin::up-button,
        QDoubleSpinBox#FrequencySpin::down-button {
            width: 0px;
            height: 0px;
            border: none;
        }
        QPushButton#StepButton {
            background: #F8FBFF;
            border: 1px solid #B9C7D6;
            border-radius: 9px;
            padding: 6px 12px;
            font-weight: 600;
        }
        QPushButton#StepButton:hover {
            background: #EAF4FF;
            border-color: #0077E6;
        }
        QPushButton#StepButton:pressed {
            background: #D7E9FF;
        }
        QPushButton#SegmentButton {
            background: #F8FBFF;
            border: 1px solid #B9C7D6;
            border-radius: 8px;
            font-weight: 700;
        }
        QPushButton#SegmentButton:checked {
            background: #0077E6;
            color: white;
            border-color: #006DCC;
        }
        QSlider::groove:horizontal {
            height: 7px;
            background: #DDE7F0;
            border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #0077E6;
            width: 16px;
            margin: -5px 0;
            border-radius: 8px;
        }
        QComboBox {
            background: #F8FBFF;
            border: 1px solid #B9C7D6;
            border-radius: 8px;
            padding: 6px 10px;
            min-height: 26px;
        }
        QComboBox:hover, QPushButton#SegmentButton:hover, QPushButton#StepButton:hover {
            border-color: #0077E6;
        }
        """
    def _connect_blocks(self):
        self.connect(self.src, self.freq_sink)
        self.connect(self.src, self.waterfall)
        self.connect(self.src, self.channel_lpf)

        self.connect(self.channel_lpf, self.wfm)
        self.connect(self.wfm, self.audio_resamp)
        self.connect(self.audio_resamp, self.volume_block)
        self.connect(self.volume_block, self.audio_sink)

        self.connect(self.channel_lpf, self.sig_mag2)
        self.connect(self.sig_mag2, self.sig_avg)
        self.connect(self.sig_avg, self.sig_log)
        self.connect(self.sig_log, self.sig_probe)

        self.connect(self.channel_lpf, self.composite_demod)
        self.connect(self.composite_demod, self.rds_bpf)
        self.connect(self.rds_bpf, (self.rds_square, 0))
        self.connect(self.rds_bpf, (self.rds_square, 1))
        self.connect(self.rds_square, self.rds_avg)
        self.connect(self.rds_avg, self.rds_log)
        self.connect(self.rds_log, self.rds_probe)

        if self.enable_rds_decode and self.rds_decoder is not None:
            self.connect(self.composite_demod, (self.rds_float_to_complex, 0))
            self.connect(self.rds_zero, (self.rds_float_to_complex, 1))
            self.connect(self.rds_float_to_complex, (self.rds_mixer, 0))
            self.connect(self.rds_nco, (self.rds_mixer, 1))
            self.connect(self.rds_mixer, self.rds_decode_lpf)
            self.connect(self.rds_decode_lpf, self.rds_resamp_19k)
            self.connect(self.rds_resamp_19k, self.rds_decoder)

    def _fmt_mhz(self, hz_or_mhz, hz=True):
        """Compact operator MHz formatting: exactly one digit after decimal."""
        value_mhz = float(hz_or_mhz) / 1e6 if hz else float(hz_or_mhz)
        return f"{value_mhz:.1f}"

    def _update_waterfall_axis_labels(self):
        """Update custom spectrum/waterfall axes with human-readable units.

        The built-in GNU Radio/Qwt widgets tend to show 98.000-style MHz labels
        or scientific notation on the waterfall time axis. The Pro Console uses
        custom operator axes with one decimal place everywhere MHz is displayed.
        """
        center_mhz = self._hardware_center_hz() / 1e6
        span_mhz = self.samp_rate / 1e6
        left = center_mhz - span_mhz / 2.0
        right = center_mhz + span_mhz / 2.0

        for prefix in ("spectrum", "waterfall"):
            left_label = getattr(self, f"{prefix}_x_left", None)
            center_label = getattr(self, f"{prefix}_x_center", None)
            right_label = getattr(self, f"{prefix}_x_right", None)
            if left_label is not None:
                left_label.setText(f"{left:.1f}")
            if center_label is not None:
                center_label.setText(f"{center_mhz:.1f}")
            if right_label is not None:
                right_label.setText(f"{right:.1f}")

    def _apply_initial_settings(self):
        self.src.set_sample_rate(0, self.samp_rate)
        self.src.set_bandwidth(0, 0)
        self.src.set_antenna(0, "RX")
        self.src.set_frequency(0, self._hardware_center_hz())
        self.channel_lpf.set_center_freq(self._station_offset_in_raw_iq())
        self.src.set_gain_mode(0, False)
        self.src.set_gain(0, "LNA", self.lna_gain_db)
        self.src.set_gain(0, "VGA", self.vga_gain)

    def _low_if_status_text(self):
        return (
            f"Station {self.current_freq_hz / 1e6:.1f} MHz  ·  "
            f"LO {self._hardware_center_hz() / 1e6:.1f} MHz  ·  "
            f"Low-IF {self._station_offset_in_raw_iq() / 1e3:+.0f} kHz"
        )

    def _status_text(self):
        return (
            f"{self.backend.title()} · "
            f"Station {self.current_freq_hz / 1e6:.1f} MHz · "
            f"LO {self._hardware_center_hz() / 1e6:.1f} MHz · "
            f"Low-IF {self._station_offset_in_raw_iq() / 1e3:+.0f} kHz · "
            f"{self.samp_rate / 1e6:.1f} MS/s · "
            f"BW {self.channel_bw_hz / 1e3:.0f} kHz · "
            f"RDS {'on' if self.enable_rds_decode else 'off'}"
        )

    def _set_fixed_label_text(self, label, text, fallback_width=520):
        """Set label text without allowing long telemetry to resize the UI.

        QLabel normally asks the layout for more space when text grows. The Pro
        Console uses fixed-size cards; long RDS/status strings are elided and
        kept as tooltips so live telemetry never changes the graph area height.
        """
        full = str(text)
        width = label.width() if label.width() and label.width() > 80 else int(fallback_width)
        lines = full.split("\n")
        metrics = label.fontMetrics()
        fitted = [metrics.elidedText(line, Qt.Qt.ElideRight, max(80, width - 8)) for line in lines[:2]]
        label.setText("\n".join(fitted))
        label.setToolTip(full)

    def _set_center_frequency(self, freq_hz, update_spin=True):
        freq_hz = max(50e6, min(6000e6, float(freq_hz)))
        self.current_freq_hz = freq_hz
        self.src.set_frequency(0, self._hardware_center_hz())
        self.channel_lpf.set_center_freq(self._station_offset_in_raw_iq())
        self.freq_sink.set_frequency_range(self._hardware_center_hz(), self.samp_rate)
        self.waterfall.set_frequency_range(self._hardware_center_hz(), self.samp_rate)
        self._update_waterfall_axis_labels()
        if self.rds_decoder is not None:
            self.rds_decoder.reset()
            self._set_fixed_label_text(self.rds_text_label, "RDS Experimental · searching after retune")
        if update_spin:
            self.freq_spin.blockSignals(True)
            self.freq_spin.setValue(self.current_freq_hz / 1e6)
            self.freq_spin.blockSignals(False)
        if hasattr(self, "low_if_label"):
            self.low_if_label.setText(self._low_if_status_text())
        self._set_fixed_label_text(self.status_label, self._status_text())

    def _on_freq_spin_changed(self, value_mhz):
        self._set_center_frequency(float(value_mhz) * 1e6, update_spin=False)

    def _step_frequency(self, delta_hz):
        self._set_center_frequency(self.current_freq_hz + float(delta_hz), update_spin=True)

    def _on_lna_button_clicked(self, value):
        self.lna_step = int(max(0, min(2, int(value))))
        self.lna_gain_db = self._lna_step_to_soapy_db(self.lna_step)
        self._update_gain_labels()
        self.src.set_gain(0, "LNA", self.lna_gain_db)

    def _on_lna_changed(self, value):
        # Compatibility handler kept for older layouts; the Pro Console uses segmented buttons.
        self._on_lna_button_clicked(value)

    def _on_vga_changed(self, value):
        self.vga_gain = float(value)
        self._update_gain_labels()
        self.src.set_gain(0, "VGA", self.vga_gain)

    def _update_gain_labels(self):
        self.lna_label.setText(f"LNA: {self.lna_step} / 2")
        if hasattr(self, "lna_buttons"):
            for idx, b in enumerate(self.lna_buttons):
                b.blockSignals(True)
                b.setChecked(idx == self.lna_step)
                b.blockSignals(False)
        self.vga_label.setText(f"VGA: {int(round(self.vga_gain))} / 31")

    def _on_channel_bw_changed(self, index):
        try:
            bw = float(self.channel_bw_combo.itemData(index))
        except Exception:
            return
        self.channel_bw_hz = max(70e3, min(180e3, bw))
        try:
            self.channel_lpf.set_taps(self._make_channel_taps())
        except Exception as exc:
            self.channel_bw_note.setText(f"Could not update channel filter: {exc}")
        else:
            if self.channel_bw_hz <= 90e3:
                self.channel_bw_note.setText("Narrow selectivity for crowded FM band.")
            elif self.channel_bw_hz <= 100e3:
                self.channel_bw_note.setText("Clean FM bandwidth for normal stations.")
            elif self.channel_bw_hz <= 120e3:
                self.channel_bw_note.setText("Wide FM / RDS mode. Adjacent stations may be audible.")
            else:
                self.channel_bw_note.setText("Diagnostic wide mode; adjacent stations may leak.")
        self._set_fixed_label_text(self.status_label, self._status_text())

    def _on_volume_changed(self, value):
        self.volume = float(value) / 100.0
        self.volume_label.setText(f"Volume: {value}%")
        self.volume_block.set_k(self.volume)

    def _update_indicators(self):
        try:
            sig = float(self.sig_probe.level())
            self.signal_label.setText(f"Signal\n{sig:6.1f} dBFS")
        except Exception:
            self.signal_label.setText("Signal\n--- dBFS")

        try:
            rds = float(self.rds_probe.level())
            if rds > -65:
                carrier_state = "carrier likely present"
            elif rds > -80:
                carrier_state = "weak/possible"
            else:
                carrier_state = "not detected"
        except Exception:
            rds = None
            carrier_state = "unknown"

        if self.rds_decoder is not None:
            st = self.rds_decoder.get_state()
            quality = st.get("quality", "searching")
            groups = int(st.get("groups", 0) or 0)
            pi = st.get("pi", "----")
            ps = st.get("ps", "--------")
            pty = st.get("pty", "--")
            rt = (st.get("rt", "") or "").strip()
            last_group = st.get("last_group", "--")
            rds_level_text = "--- dBFS" if rds is None else f"{rds:6.1f} dBFS"
            self.rds_label.setText(f"RDS Experimental\n{carrier_state} · {rds_level_text}")
            if groups > 0:
                rt_text = rt if rt else "no RadioText yet"
                self._set_fixed_label_text(
                    self.rds_text_label,
                    f"RDS Experimental · PI {pi} · PS {ps} · PTY {pty} · Groups {groups} · Last {last_group}\n"
                    f"RadioText: {rt_text}",
                )
            else:
                self._set_fixed_label_text(
                    self.rds_text_label,
                    "RDS Experimental · no valid text yet\n"
                    "Best-effort decoding may be incomplete depending on station quality.",
                )
        else:
            rds_level_text = "--- dBFS" if rds is None else f"{rds:6.1f} dBFS"
            self.rds_label.setText(f"RDS Experimental\nOff · {rds_level_text}")
            self._set_fixed_label_text(self.rds_text_label, "RDS Experimental · decoder disabled")



def parse_args():
    parser = argparse.ArgumentParser(description="RigExpert Fobos SDR WFM receiver demo")
    parser.add_argument("--backend", default="auto", choices=["auto", "regular", "agile"],
                        help="Fobos backend to use; auto is recommended for normal use")
    parser.add_argument("--freq", type=float, default=100e6,
                        help="Initial center frequency in Hz, e.g. 100e6")
    parser.add_argument("--rate", type=float, default=8e6,
                        help="Fobos sample rate in Hz; 8e6 is the safe default")
    parser.add_argument("--lna", type=float, default=0.0, help="Initial LNA hardware step, 0..2")
    parser.add_argument("--vga", type=float, default=10.0, help="Initial VGA gain step, 0..31")
    parser.add_argument("--volume", type=float, default=0.25, help="Initial audio volume 0..1")
    parser.add_argument("--channel-bw", type=float, default=100e3,
                        help="Initial WFM channel filter cutoff in Hz; default 100e3")
    parser.add_argument("--if-offset", type=float, default=250e3,
                        help="Internal low-IF offset in Hz. Default 250e3 keeps the station away from DC; use 0 to disable")
    parser.add_argument("--serial", default="", help="Optional Fobos serial number")
    parser.add_argument("--no-rds-decode", action="store_true", help="Disable experimental built-in RDS text decoder")
    return parser.parse_args()


def main():
    args = parse_args()

    qapp = Qt.QApplication(sys.argv)
    tb = FobosWfmReceiver(
        backend=args.backend,
        freq_hz=args.freq,
        samp_rate=args.rate,
        lna_gain=args.lna,
        vga_gain=args.vga,
        volume=args.volume,
        serial=args.serial,
        channel_bw_hz=args.channel_bw,
        if_offset_hz=args.if_offset,
        enable_rds_decode=not args.no_rds_decode,
    )
    tb.start()
    tb.show()

    def sig_handler(sig=None, frame=None):
        qapp.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()
    tb.stop()
    tb.wait()


if __name__ == "__main__":
    main()
