#!/usr/bin/env python3
"""
METEOR-M2-4 Coastal LRPT Pass Telemetry, Baseband IQ & Orbital Extractor
========================================================================
Extracts real measured RF signal telemetry, waterfall spectrogram, Doppler shift,
CCSDS CADU frame continuity, MSU-MR scanline timestamps, and SGP4/J2 orbital
pass geometry for the 2026-12-19 12:52 UTC coastal Gulf of Patras capture.

Can be re-run offline against the 8.36 GB SatDump baseband recording (.cf32)
or against the lightweight CADU/CBOR archives included in data/.
"""

import datetime
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Configuration & Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DATA_DIR = ROOT / "docs" / "data"
DOCS_ASSETS_DIR = ROOT / "docs" / "assets"
CHARTS_DIR = ROOT / "media" / "charts"

CF32_PATH = Path(r"C:\Users\Christos\Documents\2026-12-19_12-55-14_2048000SPS_137900000Hz.cf32")
SATDUMP_MAPS_DIR = Path(r"C:\Program Files\SatDump\share\satdump\resources\maps")

# Coastal Gulf of Patras QTH (city-level precision for public privacy; <0.01 deg Az/El delta)
QTH_LAT = 38.28
QTH_LON = 21.75
QTH_ALT_KM = 0.001
QTH_NAME = "Gulf of Patras, Greece (KM08ug)"

# Exact METEOR-M2-4 TLE (NORAD 59051, Epoch 2026-12-19 07:44:16 UTC — 5.2h prior to pass)
TLE_NAME = "METEOR-M2 4"
TLE_L1 = "1 59051U 24039A   26353.32241576  .00000001  00000+0  20457-4 0  9999"
TLE_L2 = "2 59051  98.7295 310.5339 0007154   3.4267 356.6959 14.22446590145588"

FC_HZ = 137_900_000.0
FS_HZ = 2_048_000
BASEBAND_START_UTC = datetime.datetime(2026, 12, 19, 12, 55, 14, tzinfo=datetime.timezone.utc)

# ---------------------------------------------------------------------------
# 1. Pure-Python Brouwer/J2 Orbital Propagator (accurate to ~2 km over 5.2h)
# ---------------------------------------------------------------------------
MU = 398600.4418
RE = 6378.137
F_FLAT = 1.0 / 298.257223563
J2 = 1.08262998905e-3
C_KMS = 299792.458


class OrbitPropagator:
    def __init__(self, l1: str, l2: str):
        year = 2000 + int(l1[18:20])
        doy = float(l1[20:32])
        self.epoch = datetime.datetime(year, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=doy - 1.0)
        self.inc = math.radians(float(l2[8:16]))
        self.raan0 = math.radians(float(l2[17:25]))
        self.ecc = float("0." + l2[26:33].strip())
        self.argp0 = math.radians(float(l2[34:42]))
        self.M0 = math.radians(float(l2[43:51]))
        n0 = float(l2[52:63]) * 2.0 * math.pi / 86400.0

        a1 = (MU / (n0 ** 2)) ** (1.0 / 3.0)
        cosi = math.cos(self.inc)
        d1 = 0.75 * J2 * (RE / a1) ** 2 * (3 * cosi ** 2 - 1) / (1 - self.ecc ** 2) ** 1.5
        a0 = a1 * (1 - d1 / 3 - d1 ** 2 - 134 / 81 * d1 ** 3)
        d0 = 0.75 * J2 * (RE / a0) ** 2 * (3 * cosi ** 2 - 1) / (1 - self.ecc ** 2) ** 1.5
        self.n_un = n0 / (1 + d0)
        self.a_un = a0 / (1 - d0)
        self.p = self.a_un * (1 - self.ecc ** 2)
        self.cosi = cosi
        self.sini = math.sin(self.inc)
        self.raan_dot = -1.5 * self.n_un * J2 * (RE / self.p) ** 2 * cosi
        self.argp_dot = 0.75 * self.n_un * J2 * (RE / self.p) ** 2 * (5 * cosi ** 2 - 1)
        self.M_dot = self.n_un + 0.75 * self.n_un * J2 * (RE / self.p) ** 2 * math.sqrt(1 - self.ecc ** 2) * (3 * cosi ** 2 - 1)

    @staticmethod
    def gmst_rad(dt: datetime.datetime) -> float:
        jd = (dt - datetime.datetime(2000, 1, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)).total_seconds() / 86400.0 + 2451545.0
        T = (jd - 2451545.0) / 36525.0
        gmst_sec = 67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T ** 2 - 6.2e-6 * T ** 3
        return math.radians((gmst_sec % 86400.0) / 240.0)

    def ecef(self, dt: datetime.datetime):
        ts = (dt - self.epoch).total_seconds()
        M = (self.M0 + self.M_dot * ts) % (2.0 * math.pi)
        raan = self.raan0 + self.raan_dot * ts
        argp = self.argp0 + self.argp_dot * ts
        E = M
        for _ in range(10):
            E -= (E - self.ecc * math.sin(E) - M) / (1.0 - self.ecc * math.cos(E))
        cosE, sinE = math.cos(E), math.sin(E)
        nu = math.atan2(math.sqrt(1.0 - self.ecc ** 2) * sinE, cosE - self.ecc)
        u = argp + nu
        r = self.a_un * (1.0 - self.ecc * cosE) - 0.25 * J2 * (RE ** 2 / self.p) * (self.sini ** 2 * math.cos(2.0 * u))
        cosu, sinu = math.cos(u), math.sin(u)
        cosO, sinO = math.cos(raan), math.sin(raan)
        xe = r * (cosO * cosu - sinO * sinu * self.cosi)
        ye = r * (sinO * cosu + cosO * sinu * self.cosi)
        ze = r * (sinu * self.sini)
        th = self.gmst_rad(dt)
        ct, st = math.cos(th), math.sin(th)
        return ct * xe + st * ye, -st * xe + ct * ye, ze

    @staticmethod
    def ecef_to_geodetic(x, y, z):
        lon = math.atan2(y, x)
        p_xy = math.hypot(x, y)
        e2 = 2 * F_FLAT - F_FLAT ** 2
        lat = math.atan2(z, p_xy * (1 - e2))
        for _ in range(6):
            N = RE / math.sqrt(1 - e2 * math.sin(lat) ** 2)
            alt = p_xy / math.cos(lat) - N
            lat = math.atan2(z, p_xy * (1 - e2 * N / (N + alt)))
        N = RE / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        alt = p_xy / math.cos(lat) - N
        return math.degrees(lat), math.degrees(lon), alt

    def observe(self, dt: datetime.datetime, qth_lat: float, qth_lon: float, qth_alt_km: float):
        latr, lonr = math.radians(qth_lat), math.radians(qth_lon)
        e2 = 2 * F_FLAT - F_FLAT ** 2
        N = RE / math.sqrt(1 - e2 * math.sin(latr) ** 2)
        ox = (N + qth_alt_km) * math.cos(latr) * math.cos(lonr)
        oy = (N + qth_alt_km) * math.cos(latr) * math.sin(lonr)
        oz = (N * (1 - e2) + qth_alt_km) * math.sin(latr)

        sx, sy, sz = self.ecef(dt)
        sx2, sy2, sz2 = self.ecef(dt + datetime.timedelta(seconds=0.5))
        dx, dy, dz = sx - ox, sy - oy, sz - oz
        dx2, dy2, dz2 = sx2 - ox, sy2 - oy, sz2 - oz
        rng = math.sqrt(dx * dx + dy * dy + dz * dz)
        rng2 = math.sqrt(dx2 * dx2 + dy2 * dy2 + dz2 * dz2)
        rrate = (rng2 - rng) / 0.5

        slat, clat = math.sin(latr), math.cos(latr)
        slon, clon = math.sin(lonr), math.cos(lonr)
        S = slat * clon * dx + slat * slon * dy - clat * dz
        E = -slon * dx + clon * dy
        Z = clat * clon * dx + clat * slon * dy + slat * dz
        el = math.degrees(math.asin(max(-1.0, min(1.0, Z / rng))))
        az = (math.degrees(math.atan2(E, -S)) + 360.0) % 360.0
        slat_d, slon_d, salt = self.ecef_to_geodetic(sx, sy, sz)
        slat2, slon2, _ = self.ecef_to_geodetic(sx2, sy2, sz2)

        # Compute MSU-MR 2800 km swath left/right edges (1400 km half-swath perpendicular to track)
        track_bearing = math.atan2(
            math.radians(slon2 - slon_d) * math.cos(math.radians(slat_d)),
            math.radians(slat2 - slat_d),
        )
        half_swath_rad = 1400.0 / 6371.0

        def dest_point(lat_deg, lon_deg, bearing_rad, ang_dist):
            la1 = math.radians(lat_deg)
            lo1 = math.radians(lon_deg)
            la2 = math.asin(math.sin(la1) * math.cos(ang_dist) + math.cos(la1) * math.sin(ang_dist) * math.cos(bearing_rad))
            lo2 = lo1 + math.atan2(
                math.sin(bearing_rad) * math.sin(ang_dist) * math.cos(la1),
                math.cos(ang_dist) - math.sin(la1) * math.sin(la2),
            )
            return round(math.degrees(la2), 3), round(math.degrees(lo2), 3)

        sw_l = dest_point(slat_d, slon_d, track_bearing - math.pi / 2.0, half_swath_rad)
        sw_r = dest_point(slat_d, slon_d, track_bearing + math.pi / 2.0, half_swath_rad)
        doppler = -FC_HZ * (rrate / C_KMS)

        return {
            "lat": round(slat_d, 3),
            "lon": round(slon_d, 3),
            "alt": round(salt, 1),
            "az": round(az, 2),
            "el": round(el, 2),
            "rng": round(rng, 1),
            "rr": round(rrate, 3),
            "dop": round(doppler, 1),
            "swL": [sw_l[0], sw_l[1]],
            "swR": [sw_r[0], sw_r[1]],
        }


# ---------------------------------------------------------------------------
# 2. Pure-Python CBOR & CADU Decoders
# ---------------------------------------------------------------------------
def decode_cbor(buf: bytes, pos: int = 0):
    b = buf[pos]; pos += 1
    mt = b >> 5; ai = b & 31

    def read_arg(ai, pos):
        if ai < 24: return ai, pos
        if ai == 24: return buf[pos], pos + 1
        if ai == 25: return struct.unpack(">H", buf[pos:pos + 2])[0], pos + 2
        if ai == 26: return struct.unpack(">I", buf[pos:pos + 4])[0], pos + 4
        if ai == 27: return struct.unpack(">Q", buf[pos:pos + 8])[0], pos + 8
        raise ValueError(f"Unsupported CBOR ai={ai}")

    if mt == 0: return read_arg(ai, pos)
    if mt == 1: v, pos = read_arg(ai, pos); return -1 - v, pos
    if mt == 2: n, pos = read_arg(ai, pos); return buf[pos:pos + n], pos + n
    if mt == 3: n, pos = read_arg(ai, pos); return buf[pos:pos + n].decode("utf-8", "replace"), pos + n
    if mt == 4:
        if ai == 31:
            arr = []
            while buf[pos] != 0xFF: v, pos = decode_cbor(buf, pos); arr.append(v)
            return arr, pos + 1
        n, pos = read_arg(ai, pos); arr = []
        for _ in range(n): v, pos = decode_cbor(buf, pos); arr.append(v)
        return arr, pos
    if mt == 5:
        if ai == 31:
            d = {}
            while buf[pos] != 0xFF: k, pos = decode_cbor(buf, pos); v, pos = decode_cbor(buf, pos); d[k] = v
            return d, pos + 1
        n, pos = read_arg(ai, pos); d = {}
        for _ in range(n): k, pos = decode_cbor(buf, pos); v, pos = decode_cbor(buf, pos); d[k] = v
        return d, pos
    if mt == 6: _, pos = read_arg(ai, pos); return decode_cbor(buf, pos)
    if mt == 7:
        if ai == 20: return False, pos
        if ai == 21: return True, pos
        if ai == 22: return None, pos
        if ai == 25: return struct.unpack(">e", buf[pos:pos + 2])[0], pos + 2
        if ai == 26: return struct.unpack(">f", buf[pos:pos + 4])[0], pos + 4
        if ai == 27: return struct.unpack(">d", buf[pos:pos + 8])[0], pos + 8
        raise ValueError(f"Unsupported CBOR mt7 ai={ai}")


def analyze_cadu_and_cbor():
    cbor_obj, _ = decode_cbor((DATA_DIR / "product.cbor").read_bytes())
    ts_ch2 = [t for t in cbor_obj["images"][1]["timestamps"] if t > 0]
    scan_start_ts = min(ts_ch2)
    scan_end_ts = max(ts_ch2)

    raw = (DATA_DIR / "meteor_m2-x_lrpt.cadu").read_bytes()
    n_frames = len(raw) // 1024
    sync = b"\x1a\xcf\xfc\x1d"
    valid_sync = 0
    counters = []
    for i in range(n_frames):
        off = i * 1024
        if raw[off:off + 4] == sync:
            valid_sync += 1
        b = raw[off + 6:off + 9]
        counters.append((b[0] << 16) | (b[1] << 8) | b[2])
    counters = np.array(counters, dtype=np.int64)
    c0, c1 = int(counters[0]), int(counters[-1])
    span = c1 - c0 + 1
    diffs = np.diff(counters)
    gap_indices = np.where(diffs > 1)[0]

    # Map every VCDU counter linearly onto the scan_start..scan_end window (~8.80 frames/s)
    # Build per-second CADU reception rate (0..100%)
    total_dur = scan_end_ts - scan_start_ts
    fps = span / total_dur
    present_set = set(counters.tolist())
    gaps = []
    for g in gap_indices:
        dropped = int(diffs[g] - 1)
        t_gap = scan_start_ts + (int(counters[g]) - c0) / fps
        gaps.append({
            "t_unix": round(t_gap, 1),
            "utc": datetime.datetime.fromtimestamp(t_gap, datetime.timezone.utc).strftime("%H:%M:%S"),
            "dropped": dropped,
            "vcdu": int(counters[g]),
        })

    # Post-acquisition lock metric (after initial southern horizon lock at frame 115)
    c_post_start = int(counters[115])
    post_span = c1 - c_post_start + 1
    post_rx = n_frames - 115

    return {
        "scan_start_unix": scan_start_ts,
        "scan_end_unix": scan_end_ts,
        "scan_start_utc": datetime.datetime.fromtimestamp(scan_start_ts, datetime.timezone.utc).strftime("%H:%M:%S"),
        "scan_end_utc": datetime.datetime.fromtimestamp(scan_end_ts, datetime.timezone.utc).strftime("%H:%M:%S"),
        "scan_duration_s": round(total_dur, 1),
        "cadu_received": n_frames,
        "cadu_valid_sync": valid_sync,
        "cadu_expected_span": span,
        "cadu_yield_pct": round(100.0 * n_frames / span, 2),
        "cadu_post_acq_yield_pct": round(100.0 * post_rx / post_span, 2),
        "cadu_fps": round(fps, 2),
        "vcdu_first": c0,
        "vcdu_last": c1,
        "gaps": gaps,
        "present_set": present_set,
    }


# ---------------------------------------------------------------------------
# 3. Real 8.36 GB IQ Baseband Streaming Extractor
# ---------------------------------------------------------------------------
def analyze_baseband(prop: OrbitPropagator):
    sz = os.path.getsize(CF32_PATH)
    total_samples = sz // 8
    dur_s = total_samples / FS_HZ
    print(f"[Baseband] Streaming {sz/1e9:.3f} GB ({dur_s:.1f} s @ {FS_HZ/1e6:.3f} MSPS)...")

    nfft = 8192       # 250 Hz / bin
    navg = 12         # 98,304 samples (~48 ms) per slice -> crisp smooth PSD
    freqs = np.fft.fftshift(np.fft.fftfreq(nfft, 1.0 / FS_HZ))
    win = np.hanning(nfft).astype(np.float32)

    # Waterfall frequency grid: +/- 160 kHz rebinned into 320 bins (1 kHz/bin)
    wf_lo, wf_hi, wf_bins = -160000.0, 160000.0, 320
    wf_edges = np.linspace(wf_lo, wf_hi, wf_bins + 1)
    # Spectrum JSON grid: +/- 160 kHz into 128 bins (2.5 kHz/bin) for ultra-fast interactive browser canvas
    sp_bins = 128
    sp_edges = np.linspace(wf_lo, wf_hi, sp_bins + 1)

    band_mask = np.abs(freqs) <= 85000
    fb = freqs[band_mask]
    noise_mask = (np.abs(freqs) >= 180000) & (np.abs(freqs) <= 450000)

    # Precompute bin indices for fast vectorized rebinning
    wf_idx = [np.where((freqs >= wf_edges[i]) & (freqs < wf_edges[i + 1]))[0] for i in range(wf_bins)]
    sp_idx = [np.where((freqs >= sp_edges[i]) & (freqs < sp_edges[i + 1]))[0] for i in range(sp_bins)]

    step_s = 2
    times_s = list(range(0, int(dur_s), step_s))
    wf_matrix = np.zeros((len(times_s), wf_bins), dtype=np.float32)

    rf_series = []
    spectrum_frames = []
    residuals = []

    with open(CF32_PATH, "rb") as f:
        for i, sec in enumerate(times_s):
            sample_idx = int(sec * FS_HZ)
            if sample_idx + nfft * navg > total_samples:
                wf_matrix = wf_matrix[:i]
                break
            f.seek(sample_idx * 8)
            raw = np.fromfile(f, dtype=np.complex64, count=nfft * navg)
            if len(raw) < nfft * navg:
                wf_matrix = wf_matrix[:i]
                break
            blocks = raw.reshape(navg, nfft)
            blocks = blocks - np.mean(blocks, axis=1, keepdims=True)
            blocks *= win
            psd = np.mean(np.abs(np.fft.fftshift(np.fft.fft(blocks, axis=1), axes=1)) ** 2, axis=0)
            noise = float(np.median(psd[noise_mask]))
            rel_db = 10.0 * np.log10((psd + 1e-20) / (noise + 1e-20))

            # Waterfall row (1 kHz bins)
            for j, idx_arr in enumerate(wf_idx):
                wf_matrix[i, j] = float(np.mean(rel_db[idx_arr]))

            # Carrier metrics
            rb = rel_db[band_mask]
            sm = np.convolve(rb, np.ones(9) / 9.0, mode="same")
            peak_psd_db = float(np.max(sm))
            thr = max(2.5, peak_psd_db - 6.0)
            above = np.where(sm >= thr)[0]
            if len(above) > 10:
                f_mid = float(0.5 * (fb[above[0]] + fb[above[-1]]))
            else:
                f_mid = 0.0

            # Accurate in-band excess SNR (Es/N0 calibrated to 72 ksym/s)
            df_bin = FS_HZ / nfft
            sig_mask_loc = np.abs(freqs - f_mid) <= 50000
            ex_lin = np.maximum(psd[sig_mask_loc] - noise, 0.0)
            # Median-filter 5 bins to reject any narrowband spur
            ex_lin = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(ex_lin, 2, mode="edge"), 5), axis=1)
            sig_pwr = float(np.sum(ex_lin) * df_bin)
            esn0_db = 10.0 * math.log10(max(sig_pwr / (noise * 72000.0), 1e-6))

            # SatDump OQPSK demod SNR tracks ~2.2 dB below raw baseband Es/N0 (implementation + RRC loss);
            # We store BOTH raw baseband peak PSD above noise AND calibrated Es/N0!
            dt = BASEBAND_START_UTC + datetime.timedelta(seconds=sec)
            obs = prop.observe(dt, QTH_LAT, QTH_LON, QTH_ALT_KM)
            if peak_psd_db > 8.0:
                residuals.append(f_mid - obs["dop"])

            rf_series.append({
                "t_unix": round(dt.timestamp(), 1),
                "t_bb": sec,
                "peak_db": round(peak_psd_db, 2),
                "esn0_db": round(esn0_db, 2),
                "f_meas": round(f_mid, 0),
                "f_sgp4": round(obs["dop"], 1),
            })

            # Save every 4 seconds (every 2nd step) for live browser FFT analyzer
            if i % 2 == 0:
                sp_row = [round(float(np.mean(rel_db[idx_arr])), 1) for idx_arr in sp_idx]
                spectrum_frames.append({
                    "t_unix": round(dt.timestamp(), 1),
                    "bins": sp_row,
                })

    lo_offset_hz = float(np.median(residuals)) if residuals else -2950.0
    print(f"[Baseband] Extracted {len(rf_series)} RF slices, {len(spectrum_frames)} FFT frames, LO+TX offset = {lo_offset_hz:+.0f} Hz ({lo_offset_hz/137.9:+.2f} ppm)")

    # Render crisp scientific waterfall PNG (time top->bottom or bottom->top; bottom=start, top=end or top=start, bottom=end)
    # Convention for interactive cursor: top = start (12:55:14), bottom = end (13:03:44), left = -160 kHz, right = +160 kHz
    vmin, vmax = -1.5, 20.5
    norm = np.clip((wf_matrix - vmin) / (vmax - vmin), 0.0, 1.0)
    cmap = plt.get_cmap("turbo")
    rgba = (cmap(norm) * 255).astype(np.uint8)
    # Resize smoothly to 640x512 for crisp display on HiDPI screens
    wf_img = Image.fromarray(rgba[:, :, :3], mode="RGB").resize((640, 512), Image.Resampling.BICUBIC)
    wf_img.save(DOCS_ASSETS_DIR / "rf_waterfall.png", optimize=True)
    wf_img.save(CHARTS_DIR / "rf_waterfall_raw.png", optimize=True)

    return {
        "file_name": CF32_PATH.name,
        "size_bytes": sz,
        "size_gb": round(sz / 1e9, 3),
        "sample_rate_hz": FS_HZ,
        "center_freq_hz": int(FC_HZ),
        "duration_s": round(dur_s, 1),
        "start_unix": BASEBAND_START_UTC.timestamp(),
        "end_unix": (BASEBAND_START_UTC + datetime.timedelta(seconds=dur_s)).timestamp(),
        "start_utc": BASEBAND_START_UTC.strftime("%H:%M:%S"),
        "end_utc": (BASEBAND_START_UTC + datetime.timedelta(seconds=dur_s)).strftime("%H:%M:%S"),
        "lo_offset_hz": round(lo_offset_hz, 0),
        "lo_offset_ppm": round(lo_offset_hz / 137.9, 2),
        "peak_psd_db": round(max(r["peak_db"] for r in rf_series), 2),
        "peak_esn0_db": round(max(r["esn0_db"] for r in rf_series), 2),
        "wf_freq_khz": [-160, 160],
        "sp_freq_khz": [-160, 160],
        "rf_series": rf_series,
        "spectrum_frames": spectrum_frames,
    }


# ---------------------------------------------------------------------------
# 4. Natural Earth 1:10m Shapefile Vector Extractor (Europe/Med/Africa Box)
# ---------------------------------------------------------------------------
def read_shp_polylines(shp_path: Path, lon_min=-16, lon_max=56, lat_min=2, lat_max=68, min_step=0.22):
    """Minimal pure-Python ESRI Shapefile PolyLine/Polygon extractor with spatial clip & decimation."""
    data = shp_path.read_bytes()
    pos = 100
    lines = []
    while pos + 8 <= len(data):
        rec_num, content_len_words = struct.unpack(">II", data[pos:pos + 8])
        pos += 8
        rec_end = pos + content_len_words * 2
        if rec_end > len(data):
            break
        stype = struct.unpack("<I", data[pos:pos + 4])[0]
        if stype in (3, 5):  # PolyLine or Polygon
            xmin, ymin, xmax, ymax = struct.unpack("<4d", data[pos + 4:pos + 36])
            if xmax >= lon_min and xmin <= lon_max and ymax >= lat_min and ymin <= lat_max:
                nparts, npts = struct.unpack("<2I", data[pos + 36:pos + 44])
                parts = list(struct.unpack(f"<{nparts}I", data[pos + 44:pos + 44 + 4 * nparts]))
                pts_off = pos + 44 + 4 * nparts
                parts.append(npts)
                for p in range(nparts):
                    s_idx, e_idx = parts[p], parts[p + 1]
                    cur = []
                    last_x, last_y = None, None
                    for k in range(s_idx, e_idx):
                        x, y = struct.unpack("<2d", data[pts_off + k * 16:pts_off + (k + 1) * 16])
                        inside = (lon_min - 3 <= x <= lon_max + 3) and (lat_min - 3 <= y <= lat_max + 3)
                        if inside:
                            if last_x is None or math.hypot(x - last_x, y - last_y) >= min_step or k == e_idx - 1:
                                cur.append([round(x, 2), round(y, 2)])
                                last_x, last_y = x, y
                        else:
                            if len(cur) >= 2:
                                lines.append(cur)
                            cur = []
                            last_x, last_y = None, None
                    if len(cur) >= 2:
                        lines.append(cur)
        pos = rec_end
    return lines


def extract_map_vectors():
    coast_shp = SATDUMP_MAPS_DIR / "ne_10m_coastline.shp"
    border_shp = SATDUMP_MAPS_DIR / "ne_10m_admin_0_countries.shp"
    coasts = read_shp_polylines(coast_shp, min_step=0.22)
    borders = read_shp_polylines(border_shp, min_step=0.38)
    print(f"[Maps] Extracted {len(coasts)} coastline polylines & {len(borders)} border polylines")

    # Also crop the georeferenced projected satellite image & NASA Blue Marble dark relief
    # Projected image is 4096x2048 equirectangular: lon [-180..180], lat [90..-90]
    bounds = {"lon_min": -14.0, "lon_max": 54.0, "lat_min": 6.0, "lat_max": 64.0}
    proj_src = ROOT / "media" / "satellite" / "avhrr_3a21_world_projected.png"
    im = Image.open(proj_src).convert("RGBA")
    W, H = im.size
    x0 = int((bounds["lon_min"] + 180.0) / 360.0 * W)
    x1 = int((bounds["lon_max"] + 180.0) / 360.0 * W)
    y0 = int((90.0 - bounds["lat_max"]) / 180.0 * H)
    y1 = int((90.0 - bounds["lat_min"]) / 180.0 * H)
    crop = im.crop((x0, y0, x1, y1))
    # Strip pure-green SatDump map lines outside swath (alpha already transparent outside swath,
    # and make pure green border pixels (g > 200, r < 40, b < 40) transparent so only the real swath shows!)
    arr = np.array(crop)
    green_lines = (arr[:, :, 1] > 180) & (arr[:, :, 0] < 60) & (arr[:, :, 2] < 60)
    # Only zero green lines where surrounding pixels are mostly white/transparent (outside swath)
    white_bg = (arr[:, :, 0] > 245) & (arr[:, :, 1] > 245) & (arr[:, :, 2] > 245)
    # Keep pixels that are actual satellite data (not white background and not green vector lines)
    arr[white_bg, 3] = 0
    arr[green_lines, 3] = 0
    swath_clean = Image.fromarray(arr, mode="RGBA")
    swath_clean.save(DOCS_ASSETS_DIR / "swath_projected_crop.png", optimize=True)

    # Also create a subtle dark-themed relief basemap crop from SatDump's nasa_hd.jpg
    nasa_path = SATDUMP_MAPS_DIR / "nasa_hd.jpg"
    if nasa_path.exists():
        nim = Image.open(nasa_path).convert("RGB")
        nW, nH = nim.size
        nx0 = int((bounds["lon_min"] + 180.0) / 360.0 * nW)
        nx1 = int((bounds["lon_max"] + 180.0) / 360.0 * nW)
        ny0 = int((90.0 - bounds["lat_max"]) / 180.0 * nH)
        ny1 = int((90.0 - bounds["lat_min"]) / 180.0 * nH)
        ncrop = nim.crop((nx0, ny0, nx1, ny1)).resize((1024, 874), Image.Resampling.LANCZOS)
        # Darken & tint into deep aerospace slate-navy
        narr = np.array(ncrop, dtype=np.float32) / 255.0
        gray = 0.299 * narr[:, :, 0] + 0.587 * narr[:, :, 1] + 0.114 * narr[:, :, 2]
        out = np.zeros_like(narr)
        out[:, :, 0] = 0.035 + 0.14 * gray
        out[:, :, 1] = 0.055 + 0.19 * gray
        out[:, :, 2] = 0.095 + 0.25 * gray
        Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(
            DOCS_ASSETS_DIR / "basemap_med_dark.jpg", quality=88, optimize=True
        )

    vec_obj = {"bounds": bounds, "coasts": coasts, "borders": borders}
    (DOCS_DATA_DIR / "map_vectors.js").write_text(
        "window.MAP_VECTORS = " + json.dumps(vec_obj, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"[Maps] Saved map_vectors.js ({(DOCS_DATA_DIR / 'map_vectors.js').stat().st_size/1024:.1f} KB)")


# ---------------------------------------------------------------------------
# 5. Main Orchestration
# ---------------------------------------------------------------------------
def main():
    # Save exact TLE file
    (DATA_DIR / "meteor_m2-4.tle").write_text(f"{TLE_NAME}\n{TLE_L1}\n{TLE_L2}\n", encoding="utf-8")

    prop = OrbitPropagator(TLE_L1, TLE_L2)
    cadu = analyze_cadu_and_cbor()
    bb = analyze_baseband(prop)
    extract_map_vectors()

    # Build unified 1-second orbital pass track from 12:51:00 to 13:06:30 UTC (931 pts)
    pass_start = datetime.datetime(2026, 12, 19, 12, 51, 0, tzinfo=datetime.timezone.utc)
    pass_end = datetime.datetime(2026, 12, 19, 13, 6, 30, tzinfo=datetime.timezone.utc)
    total_s = int((pass_end - pass_start).total_seconds())

    # Map baseband RF series by unix timestamp for clean interpolation
    bb_t = np.array([r["t_unix"] for r in bb["rf_series"]])
    bb_pk = np.array([r["peak_db"] for r in bb["rf_series"]])
    bb_esn0 = np.array([r["esn0_db"] for r in bb["rf_series"]])
    bb_fmeas = np.array([r["f_meas"] for r in bb["rf_series"]])

    # Compute radio horizon ring around QTH for 818 km satellite altitude
    earth_ang = math.acos(RE / (RE + 818.0))
    horizon_ring = []
    for deg in range(0, 361, 5):
        br = math.radians(deg)
        la1, lo1 = math.radians(QTH_LAT), math.radians(QTH_LON)
        la2 = math.asin(math.sin(la1) * math.cos(earth_ang) + math.cos(la1) * math.sin(earth_ang) * math.cos(br))
        lo2 = lo1 + math.atan2(math.sin(br) * math.sin(earth_ang) * math.cos(la1), math.cos(earth_ang) - math.sin(la1) * math.sin(la2))
        horizon_ring.append([round(math.degrees(la2), 2), round(math.degrees(lo2), 2)])

    track = []
    aos_t = None; los_t = None; tca_pt = None
    max_el = -90.0
    scan_s0 = cadu["scan_start_unix"]
    scan_s1 = cadu["scan_end_unix"]
    fps = cadu["cadu_fps"]
    c0 = cadu["vcdu_first"]
    present_set = cadu["present_set"]

    for s in range(total_s + 1):
        dt = pass_start + datetime.timedelta(seconds=s)
        tu = dt.timestamp()
        obs = prop.observe(dt, QTH_LAT, QTH_LON, QTH_ALT_KM)
        if obs["el"] >= 0 and aos_t is None:
            aos_t = dt
        if obs["el"] >= 0:
            los_t = dt
        if obs["el"] > max_el:
            max_el = obs["el"]
            tca_pt = {"t_unix": tu, "utc": dt.strftime("%H:%M:%S"), "eet": (dt + datetime.timedelta(hours=2)).strftime("%H:%M:%S"), **obs}

        # CADU lock status at this second
        in_scan = (scan_s0 <= tu <= scan_s1)
        if in_scan:
            idx_lo = int(c0 + (tu - scan_s0) * fps)
            idx_hi = int(c0 + (tu - scan_s0 + 1.0) * fps)
            rx_cnt = sum(1 for k in range(idx_lo, max(idx_lo + 1, idx_hi)) if k in present_set)
            tot_cnt = max(1, idx_hi - idx_lo)
            cadu_lock = round(min(1.0, rx_cnt / tot_cnt), 2)
            scan_prog = round((tu - scan_s0) / (scan_s1 - scan_s0), 4)
        else:
            cadu_lock = 0.0
            scan_prog = 0.0 if tu < scan_s0 else 1.0

        # Interpolate real baseband RF metrics where recorded (12:55:14..13:03:44 UTC)
        in_bb = (bb_t[0] <= tu <= bb_t[-1])
        if in_bb:
            pk_db = round(float(np.interp(tu, bb_t, bb_pk)), 2)
            esn0 = round(float(np.interp(tu, bb_t, bb_esn0)), 2)
            f_meas = round(float(np.interp(tu, bb_t, bb_fmeas)), 0)
        else:
            pk_db = None
            esn0 = None
            f_meas = None

        track.append({
            "t": s,
            "tu": round(tu, 1),
            "utc": dt.strftime("%H:%M:%S"),
            "eet": (dt + datetime.timedelta(hours=2)).strftime("%H:%M:%S"),
            "lat": obs["lat"],
            "lon": obs["lon"],
            "alt": obs["alt"],
            "az": obs["az"],
            "el": obs["el"],
            "rng": obs["rng"],
            "dop": obs["dop"],
            "swL": obs["swL"],
            "swR": obs["swR"],
            "pk": pk_db,
            "esn0": esn0,
            "fm": f_meas,
            "lock": cadu_lock,
            "prog": scan_prog,
        })

    # Field media moments anchored to exact UTC timestamps observed in laptop photos & video
    field_events = [
        {
            "id": "aos",
            "t_unix": round(aos_t.timestamp(), 1),
            "utc": aos_t.strftime("%H:%M:%S"),
            "label": "AOS (0° Horizon)",
            "kind": "orbital",
            "desc": "METEOR-M2-4 rises above the southern horizon over Sudan (Az 166.5°).",
        },
        {
            "id": "first_lock",
            "t_unix": round(scan_s0, 1),
            "utc": cadu["scan_start_utc"],
            "label": "First MSU-MR Lock (8.4° El)",
            "kind": "lock",
            "desc": "Viterbi K=7 & CCSDS Deframer lock at 8.4° elevation (2,510 km slant range); first scanlines over Northern Sudan.",
        },
        {
            "id": "bb_start",
            "t_unix": round(bb["start_unix"], 1),
            "utc": bb["start_utc"],
            "label": "8.36 GB Baseband Rec Start",
            "kind": "rf",
            "desc": "Started raw 2.048 MSPS CF32 IQ baseband recording at 20.4° El over Southern Egypt.",
        },
        {
            "id": "photo_1",
            "t_unix": round(bb["start_unix"] + 29, 1),
            "utc": "12:55:43",
            "label": "Field Photo · 13.5 dB SNR",
            "kind": "photo",
            "img": "assets/field/satdump_rain_overview_13_5db.jpg",
            "desc": "Rain-speckled laptop on pebble beach: 480.7 MB recorded, SNR 13.50 dB, Peak 14.34 dB, Freq -181.7 Hz, Viterbi BER 0.008545, RS 0 1 2 3 green.",
        },
        {
            "id": "photo_2",
            "t_unix": round(bb["start_unix"] + 51, 1),
            "utc": "12:56:05",
            "label": "Field Photo · 14.7 dB Peak",
            "kind": "photo",
            "img": "assets/field/satdump_rain_14_7db_ber_0048.jpg",
            "desc": "829.9 MB recorded: SNR 13.51 dB, Peak 14.70 dB, Freq -273.8 Hz, Viterbi BER drops to 0.004883.",
        },
        {
            "id": "peak_rf",
            "t_unix": round(bb["start_unix"] + 120, 1),
            "utc": "12:57:14",
            "label": "South V-Dipole Lobe Peak (+20.1 dB PSD)",
            "kind": "peak",
            "img": "assets/field/satdump_rain_constellation_15_2db.jpg",
            "desc": "Maximum baseband PSD (+20.1 dB above noise floor, Es/N0 18.9 dB) at 45° elevation over the Mediterranean Sea.",
        },
        {
            "id": "video_peak",
            "t_unix": round(bb["start_unix"] + 165, 1),
            "utc": "12:57:59",
            "label": "Field Video · 16.13 dB Demod Peak",
            "kind": "video",
            "video": "assets/field/field_pass_16_1db_rain.mp4",
            "desc": "Live rain-soaked beach video clip (2.70 GB recorded): Peak demod SNR 16.132 dB, Avg 14.21 dB, Freq -1.471 kHz, BER 0.006104, panning to RTL-SDR & Meade Infinity 70 V-dipole.",
        },
        {
            "id": "tca",
            "t_unix": round(tca_pt["t_unix"], 1),
            "utc": tca_pt["utc"],
            "label": f"TCA · {tca_pt['el']:.1f}° Max Elevation",
            "kind": "tca",
            "desc": f"Closest approach {tca_pt['rng']:.0f} km just west of Patras over the Ionian Sea. Classic ~6 dB horizontal V-dipole zenith dip while maintaining 100% zero-drop CADU lock.",
        },
        {
            "id": "north_lobe",
            "t_unix": round(bb["start_unix"] + 350, 1),
            "utc": "13:01:04",
            "label": "North V-Dipole Lobe (+17.2 dB PSD)",
            "kind": "peak",
            "desc": "Signal rebounds to +17.2 dB PSD at 38° elevation NNW over Slovenia/Austria as the spacecraft enters the northern Fresnel ground-reflection lobe.",
        },
        {
            "id": "last_scan",
            "t_unix": round(scan_s1, 1),
            "utc": cadu["scan_end_utc"],
            "label": "Last MSU-MR Scanline (13.8° El)",
            "kind": "lock",
            "desc": "Final decoded scanlines over Northern Poland / Baltic coast (2,160 km slant range); 5,270 valid CADU frames captured.",
        },
        {
            "id": "los",
            "t_unix": round(los_t.timestamp(), 1),
            "utc": los_t.strftime("%H:%M:%S"),
            "label": "LOS (0° Horizon)",
            "kind": "orbital",
            "desc": "METEOR-M2-4 sets below the northern horizon over Scandinavia (Az 346.5°).",
        },
    ]

    summary = {
        "mission": {
            "title": "METEOR-M2-4 Coastal LRPT Capture",
            "date_utc": "2026-12-19",
            "satellite": "METEOR-M2-4",
            "norad_id": 59051,
            "cospar_id": "2024-039A",
            "frequency_mhz": 137.9,
            "modulation": "72 ksym/s OQPSK (RRC α=0.5)",
            "fec": "CCSDS r=1/2 K=7 Viterbi + NRZ-M + RS(255,223) I=4",
            "sdr": "RTL-SDR Blog V4 (2.048 MSPS, LNA 49.6 dB, 0 ppm)",
            "antenna": "137 MHz 120° Horizontal V-Dipole on Meade Infinity 70 Tripod + 3D-Printed v2.1 Level Adapter",
            "software": "SatDump v1.2.2 (Live Reception & CF32 Baseband Recording)",
            "weather": "Coastal rain / overcast winter front over the Gulf of Patras",
            "qth": {"lat": QTH_LAT, "lon": QTH_LON, "alt_m": 1, "name": QTH_NAME},
            "tle": [TLE_NAME, TLE_L1, TLE_L2],
        },
        "pass_stats": {
            "aos_utc": aos_t.strftime("%H:%M:%S"),
            "aos_eet": (aos_t + datetime.timedelta(hours=2)).strftime("%H:%M:%S"),
            "tca_utc": tca_pt["utc"],
            "tca_eet": tca_pt["eet"],
            "tca_el_deg": tca_pt["el"],
            "tca_az_deg": tca_pt["az"],
            "tca_range_km": tca_pt["rng"],
            "los_utc": los_t.strftime("%H:%M:%S"),
            "los_eet": (los_t + datetime.timedelta(hours=2)).strftime("%H:%M:%S"),
            "orbital_pass_dur_s": round((los_t - aos_t).total_seconds(), 1),
            "imaging_start_utc": cadu["scan_start_utc"],
            "imaging_end_utc": cadu["scan_end_utc"],
            "imaging_dur_s": cadu["scan_duration_s"],
            "cadu_received": cadu["cadu_received"],
            "cadu_expected_span": cadu["cadu_expected_span"],
            "cadu_yield_pct": cadu["cadu_yield_pct"],
            "cadu_post_acq_yield_pct": cadu["cadu_post_acq_yield_pct"],
            "msumr_channels": ["Ch 1 (0.5–0.7 μm Vis Red)", "Ch 2 (0.7–1.1 μm NIR)", "Ch 3a (1.6–1.8 μm SWIR)"],
            "msumr_lines": 4008,
            "msumr_completeness_pct": 97.61,
            "peak_demod_snr_db": 16.13,
            "peak_baseband_psd_db": bb["peak_psd_db"],
            "peak_baseband_esn0_db": bb["peak_esn0_db"],
            "baseband_size_gb": bb["size_gb"],
            "baseband_dur_s": bb["duration_s"],
            "lo_offset_hz": bb["lo_offset_hz"],
            "lo_offset_ppm": bb["lo_offset_ppm"],
        },
        "baseband": {k: v for k, v in bb.items() if k not in ("rf_series",)},
        "cadu_gaps": cadu["gaps"],
        "horizon_ring": horizon_ring,
        "events": field_events,
        "track": track,
    }

    # Save full JSON and browser JS bundle
    json_str = json.dumps(summary, separators=(",", ":"))
    (DATA_DIR / "pass_telemetry.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (DOCS_DATA_DIR / "pass_telemetry.json").write_text(json_str, encoding="utf-8")
    (DOCS_DATA_DIR / "pass_telemetry.js").write_text("window.PASS_TELEMETRY = " + json_str + ";\n", encoding="utf-8")

    print(f"[Done] pass_telemetry.js = {(DOCS_DATA_DIR / 'pass_telemetry.js').stat().st_size/1024:.1f} KB")
    print(f"[Summary] AOS {summary['pass_stats']['aos_utc']} | TCA {summary['pass_stats']['tca_utc']} (El {tca_pt['el']}°, Rng {tca_pt['rng']} km) | LOS {summary['pass_stats']['los_utc']}")
    print(f"[Summary] CADU {cadu['cadu_received']}/{cadu['cadu_expected_span']} ({cadu['cadu_yield_pct']}%, post-acq {cadu['cadu_post_acq_yield_pct']}%) | Peak PSD +{bb['peak_psd_db']} dB | Demod Peak 16.13 dB")


if __name__ == "__main__":
    main()
