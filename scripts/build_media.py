#!/usr/bin/env python3
"""
Build Publication-Grade Media, Satellite Composites, Telemetry Charts & Live Animated Replay GIF
================================================================================================
Prepares all web-optimized satellite imagery, curated field photos/video,
4-panel scientific RF/orbital telemetry plots, hero banner, Greece close-up,
and the animated looping pass-replay GIF for GitHub README.md.
"""

import json
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parent.parent
SAT_SRC = Path(r"C:\Users\Christos\Documents\live_output\2026-12-19_12-52_meteor_m2-x_lrpt_137.9 MHz")
YLIKO_SRC = Path(r"C:\Users\Christos\Desktop\yliko")

MEDIA_SAT = ROOT / "media" / "satellite"
MEDIA_FIELD = ROOT / "media" / "field"
MEDIA_CHARTS = ROOT / "media" / "charts"
DOCS_SAT = ROOT / "docs" / "assets" / "satellite"
DOCS_FIELD = ROOT / "docs" / "assets" / "field"
DOCS_ASSETS = ROOT / "docs" / "assets"

TELEM = json.loads((ROOT / "data" / "pass_telemetry.json").read_text(encoding="utf-8"))
MAP_VEC_RAW = (ROOT / "docs" / "data" / "map_vectors.js").read_text(encoding="utf-8")
MAP_VEC = json.loads(MAP_VEC_RAW.split("window.MAP_VECTORS = ", 1)[1].rstrip(";\n"))


def prepare_field_media():
    """Copy & cleanly rename curated field photos & video from Desktop/yliko."""
    mapping = {
        "0-02-05-00f28fa871039c2cf7895cf23c1b858eeb409973e83db16bcb33c5157fdf0acb_560242bd2fbf30b1.jpg": "beach_tripod_vdipole_gulf_of_patras.jpg",
        "0-02-05-186076811434bd41c3d35aa1a74b90599fa0a859ac7347ca10c65a0275187549_ad945f41f2c104fb.jpg": "beach_station_full_deployment.jpg",
        "0-02-05-7c87125e48f4e6310903131e744cbc44584e31bca90e1e001469cbc27b93f6ce_849ac96b9f9adf3.jpg": "satdump_rain_overview_13_5db.jpg",
        "0-02-05-f49fb61431be97bf678c4d43607d52e55116ec8a9a8e679b663d83fd903506e4_91f663ca1dea4649.jpg": "satdump_rain_overview_14_5db.jpg",
        "0-02-05-7e157027b801fd5c318cbd01cd0a1ffc70c32fd63185c36bed32a519ee20d185_939d71fff7cd3b0.jpg": "satdump_rain_14_7db_ber_0048.jpg",
        "0-02-05-ba7de87a2d82c6073a4db41f4ca9d157fb00da77916797570676b85a557bb83f_a9f0497f88a79655.jpg": "satdump_rain_spectrum_137_9mhz.jpg",
        "0-02-05-bdb808d16cd9faada4f3a2e20063835746392dad0c032235a9ba8b461ebbaac8_cd68c1950e1d7cb8.jpg": "satdump_rain_constellation_15_2db.jpg",
        "0-02-05-c7705f469b250cbbc3dea9bd7a765d70d52d8c87aa5fdc9e5e184398cbd92984_ae23cbe113ab30a5.jpg": "satdump_night_pass_rf_settings.jpg",
        "0-02-05-58ebb501c13391e2764fdbab9e7c14bf494908c635c6fc34084c7734301008ba_56a0eb129d2c3f0e.mp4": "field_pass_16_1db_rain.mp4",
    }
    for src_name, dst_name in mapping.items():
        sp = YLIKO_SRC / src_name
        if not sp.exists():
            print(f"[Warn] Missing {sp}")
            continue
        shutil.copy2(sp, MEDIA_FIELD / dst_name)
        shutil.copy2(sp, DOCS_FIELD / dst_name)
    print(f"[Field] Copied {len(mapping)} curated field photos & video")


def prepare_satellite_imagery():
    """Export full-res (2800x4008) & fast web-res composites plus Greece/Med close-up & clean projected swath."""
    filled = SAT_SRC / "MSU-MR (Filled)"
    raw_dir = SAT_SRC / "MSU-MR"

    exports = [
        (filled / "msu_mr_rgb_MSA_corrected_map.png", "msa_corrected_map.jpg", 2800, 92, 1100),
        (filled / "msu_mr_rgb_MSA_corrected.png", "msa_corrected.jpg", 2800, 92, 1100),
        (filled / "msu_mr_rgb_AVHRR_3a21_False_Color_corrected.png", "avhrr_3a21_false_color_corrected.jpg", 2800, 92, 1100),
        (filled / "msu_mr_rgb_AVHRR_221_False_Color_corrected.png", "avhrr_221_false_color_corrected.jpg", 2800, 92, 1100),
        (raw_dir / "msu_mr_rgb_MSA_corrected_map.png", "msa_raw_unfilled_map.jpg", 2000, 88, 1100),
        (filled / "MSU-MR-1.png", "channel_1_vis_red.jpg", 1568, 88, 900),
        (filled / "MSU-MR-2.png", "channel_2_nir.jpg", 1568, 88, 900),
        (filled / "MSU-MR-3.png", "channel_3a_swir.jpg", 1568, 88, 900),
    ]

    for src_p, out_name, full_w, q, web_w in exports:
        im = Image.open(src_p)
        if im.mode != "RGB":
            im = im.convert("RGB")
        # SatDump already outputs MSU-MR-1..3 North-Up! No rotation needed.
        if im.width > full_w:
            h = int(im.height * full_w / im.width)
            im_full = im.resize((full_w, h), Image.Resampling.LANCZOS)
        else:
            im_full = im
        im_full.save(MEDIA_SAT / out_name, quality=q, optimize=True)

        # Web-optimized version for instant GitHub Pages loading
        wh = int(im.height * web_w / im.width)
        im_web = im.resize((web_w, wh), Image.Resampling.LANCZOS)
        im_web.save(DOCS_SAT / out_name, quality=86, optimize=True)

    # Create crisp Greece, Peloponnese, Crete, Cyprus & Italy close-up from full-res MSA Map
    msa_full = Image.open(filled / "msu_mr_rgb_MSA_corrected_map.png").convert("RGB")
    W, H = msa_full.size  # 2800 x 4008
    # Mediterranean + Greece + Italy + Aegean + Crete + Cyprus region
    crop_box = (int(W * 0.22), int(H * 0.24), int(W * 0.96), int(H * 0.72))
    greece_crop = msa_full.crop(crop_box)
    # Add subtle QTH crosshairs/annotation on an annotated version
    greece_crop.save(MEDIA_SAT / "closeup_greece_mediterranean.jpg", quality=93, optimize=True)
    greece_crop.resize((1200, int(1200 * greece_crop.height / greece_crop.width)), Image.Resampling.LANCZOS).save(
        DOCS_SAT / "closeup_greece_mediterranean.jpg", quality=88, optimize=True
    )

    # Heal 1px border cracks inside swath_projected_crop.png so map overlay is seamless
    sw_p = DOCS_ASSETS / "swath_projected_crop.png"
    sw_im = Image.open(sw_p).convert("RGBA")
    arr = np.array(sw_im)
    alpha = arr[:, :, 3]
    # Find isolated transparent pixels (former green border lines) surrounded by opaque swath pixels
    from PIL import ImageFilter as IF
    dil = np.array(Image.fromarray(alpha).filter(IF.MaxFilter(5)))
    ero = np.array(Image.fromarray(dil).filter(IF.MinFilter(5)))
    crack = (alpha == 0) & (ero > 200)
    # Fill crack pixels using blurred RGB from valid neighbors
    rgb_blur = np.array(sw_im.convert("RGB").filter(IF.BoxBlur(2)))
    arr[crack, :3] = rgb_blur[crack]
    arr[crack, 3] = 255
    Image.fromarray(arr, mode="RGBA").save(sw_p, optimize=True)

    # Build side-by-side Composites Triptych for README
    c1 = Image.open(DOCS_SAT / "msa_corrected_map.jpg")
    c2 = Image.open(DOCS_SAT / "avhrr_3a21_false_color_corrected.jpg")
    c3 = Image.open(DOCS_SAT / "avhrr_221_false_color_corrected.jpg")
    tw, th = 620, 886
    c1 = c1.resize((tw, th), Image.Resampling.LANCZOS)
    c2 = c2.resize((tw, th), Image.Resampling.LANCZOS)
    c3 = c3.resize((tw, th), Image.Resampling.LANCZOS)

    pad = 22
    hdr = 64
    ftr = 44
    canvas = Image.new("RGB", (tw * 3 + pad * 4, th + hdr + ftr), (11, 15, 23))
    draw = ImageDraw.Draw(canvas)
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)
        font_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw.text((pad, 16), "METEOR-M2-4 MSU-MR Composites · 2026-12-19 12:53–13:03 UTC (Earth-Curvature Corrected, 2,800 km Swath)", fill=(226, 232, 240), font=font_title)
    panels = [
        (c1, "MSA True-Color + Borders Map", (56, 189, 248)),
        (c2, "AVHRR 3a21 False Color (SWIR / NIR / Red)", (34, 197, 94)),
        (c3, "AVHRR 221 False Color (NIR / NIR / Red)", (245, 158, 11)),
    ]
    for idx, (im_p, label, col) in enumerate(panels):
        x = pad + idx * (tw + pad)
        canvas.paste(im_p, (x, hdr))
        draw.rectangle([x, hdr, x + tw - 1, hdr + th - 1], outline=(51, 65, 85), width=2)
        draw.rectangle([x, hdr + th + 8, x + 10, hdr + th + 28], fill=col)
        draw.text((x + 18, hdr + th + 7), label, fill=(226, 232, 240), font=font_sub)
    canvas.save(MEDIA_SAT / "composites_triptych.jpg", quality=91, optimize=True)
    print("[Satellite] Exported composites, spectral channels, Greece close-up & triptych")


def build_hero_banner():
    """Compose a sleek widescreen showcase hero banner for the top of README.md."""
    W, H = 1600, 680
    bg = Image.new("RGB", (W, H), (9, 13, 22))
    draw = ImageDraw.Draw(bg)

    # Subtle radial-ish dark gradient background
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - 1050) / 800.0) ** 2 + ((yy - 340) / 480.0) ** 2)
    glow = np.clip(1.0 - dist, 0, 1) ** 1.8
    arr = np.array(bg, dtype=np.float32)
    arr[:, :, 0] += 10 * glow
    arr[:, :, 1] += 26 * glow
    arr[:, :, 2] += 48 * glow
    bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(bg)

    # Right showcase: high-impact Mediterranean/Greece MSA satellite image frame
    sat = Image.open(MEDIA_SAT / "closeup_greece_mediterranean.jpg").convert("RGB")
    sat_w, sat_h = 620, 610
    # Center crop to aspect ratio
    target_ar = sat_w / sat_h
    src_ar = sat.width / sat.height
    if src_ar > target_ar:
        nw = int(sat.height * target_ar)
        x0 = (sat.width - nw) // 2
        sat = sat.crop((x0, 0, x0 + nw, sat.height))
    else:
        nh = int(sat.width / target_ar)
        y0 = (sat.height - nh) // 2
        sat = sat.crop((0, y0, sat.width, y0 + nh))
    sat = sat.resize((sat_w, sat_h), Image.Resampling.LANCZOS)

    # Bottom-left inset: beach tripod setup
    beach = Image.open(MEDIA_FIELD / "beach_station_full_deployment.jpg").convert("RGB")
    bw, bh = 410, 232
    beach = beach.resize((bw, bh), Image.Resampling.LANCZOS)

    # Middle-bottom inset: rain-soaked constellation 15.2 dB
    const = Image.open(MEDIA_FIELD / "satdump_rain_constellation_15_2db.jpg").convert("RGB")
    cw, ch = 410, 232
    const = const.resize((cw, ch), Image.Resampling.LANCZOS)

    # Paste framed images
    sx, sy = 945, 35
    bg.paste(sat, (sx, sy))
    draw.rectangle([sx - 2, sy - 2, sx + sat_w + 2, sy + sat_h + 2], outline=(56, 189, 248), width=2)

    bx, by = 45, 412
    bg.paste(beach, (bx, by))
    draw.rectangle([bx - 2, by - 2, bx + bw + 2, by + bh + 2], outline=(71, 85, 105), width=2)

    cx, cy = 485, 412
    bg.paste(const, (cx, cy))
    draw.rectangle([cx - 2, cy - 2, cx + cw + 2, cy + ch + 2], outline=(34, 197, 94), width=2)

    try:
        f_tag = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
        f_h1 = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 44)
        f_h2 = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 21)
        f_kpi = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 28)
        f_lbl = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
        f_cap = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
    except Exception:
        f_tag = f_h1 = f_h2 = f_kpi = f_lbl = f_cap = ImageFont.load_default()

    # Tag pill
    draw.rounded_rectangle([45, 38, 425, 72], radius=16, fill=(14, 42, 68), outline=(56, 189, 248), width=1)
    draw.ellipse([59, 49, 71, 61], fill=(34, 197, 94))
    draw.text((81, 44), "COASTAL FIELD CAPTURE · 2026-12-19", fill=(125, 211, 252), font=f_tag)

    draw.text((45, 92), "METEOR-M2-4", fill=(248, 250, 252), font=f_h1)
    draw.text((370, 92), "137.9 MHz LRPT", fill=(56, 189, 248), font=f_h1)
    draw.text((45, 152), "72k OQPSK Coastal Reception in the Rain · Gulf of Patras, Greece", fill=(148, 163, 184), font=f_h2)
    draw.text((45, 184), "RTL-SDR Blog V4 · Meade Infinity 70 Tripod (3D v2.1 Adapter) · 120° V-Dipole · SatDump", fill=(100, 116, 139), font=f_lbl)

    # 4 KPI cards
    kpis = [
        ("16.13 dB", "PEAK DEMOD SNR", (34, 197, 94)),
        ("84.6° El", "MAX ELEVATION (TCA)", (56, 189, 248)),
        ("99.79%", "POST-ACQ CADU LOCK", (245, 158, 11)),
        ("8.36 GB", "2.048 MSPS CF32 IQ", (168, 85, 247)),
    ]
    for i, (val, lbl, col) in enumerate(kpis):
        kx = 45 + i * 218
        ky = 240
        draw.rounded_rectangle([kx, ky, kx + 204, ky + 110], radius=12, fill=(17, 25, 40), outline=(41, 55, 78), width=1)
        draw.rectangle([kx + 14, ky + 16, kx + 18, ky + 94], fill=col)
        draw.text((kx + 30, ky + 22), val, fill=(248, 250, 252), font=f_kpi)
        draw.text((kx + 30, ky + 66), lbl, fill=(148, 163, 184), font=f_lbl)

    # Captions on image insets
    draw.rectangle([bx, by + bh - 30, bx + bw, by + bh], fill=(9, 13, 22))
    draw.text((bx + 10, by + bh - 24), "Beach Setup · Meade Infinity 70 Tripod + 120° V-Dipole", fill=(203, 213, 225), font=f_cap)

    draw.rectangle([cx, cy + ch - 30, cx + cw, cy + ch], fill=(9, 13, 22))
    draw.text((cx + 10, cy + ch - 24), "Live OQPSK Constellation in Rain · Peak 15.2 → 16.1 dB SNR", fill=(134, 239, 172), font=f_cap)

    draw.rectangle([sx, sy + sat_h - 34, sx + sat_w, sy + sat_h], fill=(9, 13, 22))
    draw.text((sx + 12, sy + sat_h - 26), "Decoded MSU-MR MSA Composite · Greece, Crete, Italy, Cyprus & Med", fill=(125, 211, 252), font=f_cap)

    bg.save(MEDIA_CHARTS / "hero_banner.png", optimize=True)
    print("[Banner] Saved media/charts/hero_banner.png")


def build_telemetry_dashboard_plot():
    """Generate a high-resolution 4-panel scientific engineering telemetry chart for README.md."""
    plt.rcParams.update({
        "figure.facecolor": "#0b0f17",
        "axes.facecolor": "#111827",
        "axes.edgecolor": "#334155",
        "axes.labelcolor": "#cbd5e1",
        "xtick.color": "#94a3b8",
        "ytick.color": "#94a3b8",
        "text.color": "#e2e8f0",
        "grid.color": "#1e293b",
        "grid.linestyle": "--",
        "grid.alpha": 0.8,
        "font.family": "DejaVu Sans",
    })

    track = TELEM["track"]
    t_min = np.array([p["t"] / 60.0 for p in track])  # minutes from 12:51:00 UTC
    el = np.array([p["el"] for p in track])
    az = np.array([p["az"] for p in track])
    dop = np.array([p["dop"] for p in track]) / 1000.0  # kHz
    lock = np.array([p["lock"] for p in track])

    bb_idx = [i for i, p in enumerate(track) if p["pk"] is not None]
    t_bb = np.array([track[i]["t"] / 60.0 for i in bb_idx])
    pk_bb = np.array([track[i]["pk"] for i in bb_idx])
    esn0_bb = np.array([track[i]["esn0"] for i in bb_idx])
    fm_bb = np.array([track[i]["fm"] for i in bb_idx]) / 1000.0
    lo_off = TELEM["pass_stats"]["lo_offset_hz"] / 1000.0

    fig = plt.figure(figsize=(16.0, 10.4), dpi=160)
    gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.34, wspace=0.30, left=0.06, right=0.96, top=0.90, bottom=0.07)

    fig.suptitle(
        "METEOR-M2-4 (137.9 MHz LRPT) · Real RF Baseband, Doppler & Orbital Pass Telemetry  |  2026-12-19 (Gulf of Patras, Greece)",
        fontsize=14, fontweight="bold", color="#f8fafc", y=0.96
    )

    # Panel 1: Real Baseband SNR & Elevation vs Time (Twin V-Dipole Lobes!)
    ax1 = fig.add_subplot(gs[0, 0])
    ax1b = ax1.twinx()
    ax1.set_title("1. Real Baseband Signal Profile vs. Satellite Elevation (Twin V-Dipole Lobes)", fontsize=11, fontweight="bold", pad=10, color="#38bdf8")

    # Shade imaging lock window
    lock_mask = lock > 0.5
    ax1.fill_between(t_min, 0, 24, where=lock_mask, color="#22c55e", alpha=0.07, label="CCSDS CADU Lock (5,270 frames)")
    l1, = ax1.plot(t_bb, pk_bb, color="#38bdf8", lw=2.2, label="Baseband Peak PSD Above Noise (dB)")
    l2, = ax1.plot(t_bb, esn0_bb, color="#22c55e", lw=1.7, alpha=0.9, label="Baseband In-Band Es/N0 (dB)")
    l3, = ax1b.plot(t_min, np.maximum(el, 0), color="#f59e0b", lw=1.8, ls="--", label="Elevation Angle (°)")

    # Key annotations
    ax1.axvline(7.93, color="#f43f5e", ls=":", lw=1.3, alpha=0.85)
    ax1.annotate("TCA (84.6° El)\n~6 dB V-Dipole\nZenith Dip", xy=(7.93, 13.5), xytext=(8.5, 6.0),
                 arrowprops=dict(arrowstyle="->", color="#f43f5e", lw=1.2), fontsize=8.5, color="#fda4af",
                 bbox=dict(boxstyle="round,pad=0.3", fc="#1f121b", ec="#f43f5e", lw=0.8))
    ax1.annotate("South Lobe Peak\n+20.4 dB PSD (El 45°)", xy=(6.2, 20.3), xytext=(1.0, 20.6),
                 arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.2), fontsize=8.5, color="#7dd3fc",
                 bbox=dict(boxstyle="round,pad=0.3", fc="#0c1c2c", ec="#38bdf8", lw=0.8))
    ax1.annotate("North Lobe\n+17.2 dB PSD (El 38°)", xy=(10.1, 17.2), xytext=(10.8, 20.0),
                 arrowprops=dict(arrowstyle="->", color="#22c55e", lw=1.2), fontsize=8.5, color="#86efac",
                 bbox=dict(boxstyle="round,pad=0.3", fc="#0d2219", ec="#22c55e", lw=0.8))

    ax1.set_xlim(0, 15.5)
    ax1.set_ylim(0, 24.5)
    ax1b.set_ylim(0, 95)
    ax1.set_xlabel("UTC Time (HH:MM)")
    ax1.set_ylabel("Measured RF Power / SNR (dB)")
    ax1b.set_ylabel("Elevation (°)", color="#f59e0b")
    ax1b.tick_params(axis="y", colors="#f59e0b")
    ticks = [0, 2, 4, 6, 8, 10, 12, 14]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([f"12:{51+t:02d}" if 51+t < 60 else f"13:{51+t-60:02d}" for t in ticks])
    ax1.grid(True)
    ax1.legend([l1, l2, l3], [l1.get_label(), l2.get_label(), l3.get_label()], loc="lower left", fontsize=8, framealpha=0.85, facecolor="#0f172a", edgecolor="#334155")

    # Panel 2: Real 8.36 GB Baseband Waterfall Spectrogram
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_title("2. Real 8.36 GB Baseband Spectrogram (137.900 MHz ± 160 kHz · 510 s)", fontsize=11, fontweight="bold", pad=10, color="#38bdf8")
    wf_im = np.array(Image.open(MEDIA_CHARTS / "rf_waterfall_raw.png"))
    # Flip vertically so time progresses bottom -> top (or keep top->bottom with matching y-axis)
    ax2.imshow(wf_im, aspect="auto", extent=[-160, 160, 12.73, 4.23])  # 4.23 min (12:55:14) at top, 12.73 min (13:03:44) at bottom
    # Overlay theoretical SGP4 Doppler + LO offset curve
    ax2.plot(dop[bb_idx] + lo_off, t_bb, color="#ffffff", lw=1.4, ls="--", alpha=0.85, label=f"SGP4 Doppler + LO ({lo_off:.2f} kHz)")
    ax2.axhline(7.93, color="#f43f5e", ls=":", lw=1.2, alpha=0.9)
    ax2.text(92, 7.75, "TCA 12:58:56", color="#fda4af", fontsize=8.5, fontweight="bold")
    ax2.set_xlabel("Baseband Frequency Offset from 137.900 MHz (kHz)")
    ax2.set_ylabel("UTC Time (MM:SS)")
    yt = [4.23, 6, 8, 10, 12, 12.73]
    ax2.set_yticks(yt)
    ax2.set_yticklabels(["12:55:14", "12:57:00", "12:59:00", "13:01:00", "13:03:00", "13:03:44"])
    ax2.legend(loc="lower right", fontsize=8, framealpha=0.85, facecolor="#0f172a", edgecolor="#334155")

    # Panel 3: Theoretical SGP4 Doppler vs Measured Carrier Drift
    ax3 = fig.add_subplot(gs[1, 0])
    ax3.set_title("3. SGP4 Orbital Doppler Sweep vs. Measured Baseband Carrier Offset", fontsize=11, fontweight="bold", pad=10, color="#38bdf8")
    ax3.plot(t_min, dop, color="#38bdf8", lw=2.0, label="Theoretical SGP4 Doppler (+3.07 → -3.06 kHz)")
    ax3.plot(t_min, dop + lo_off, color="#f59e0b", lw=1.8, ls="--", label=f"SGP4 + RTL-SDR Uncalibrated LO ({lo_off:.2f} kHz / {TELEM['pass_stats']['lo_offset_ppm']:.1f} ppm)")
    # Plot measured baseband every 10s so clean
    ax3.scatter(t_bb[::5], fm_bb[::5], s=18, color="#22c55e", alpha=0.85, zorder=4, label="Measured Baseband Spectral Center")
    # Plot exact SatDump field photo & video PLL frequencies!
    photo_pts = [(4.72, -0.182), (5.08, -0.274), (6.98, -1.471)]
    ax3.scatter([p[0] for p in photo_pts], [p[1] for p in photo_pts], s=55, marker="D", color="#f43f5e", edgecolor="#ffffff", lw=0.8, zorder=5, label="SatDump Live Field Readings (Photos/Video)")
    ax3.axhline(0, color="#475569", lw=0.8)
    ax3.axvline(7.93, color="#f43f5e", ls=":", lw=1.2)
    ax3.set_xlim(0, 15.5)
    ax3.set_ylim(-8.5, 4.5)
    ax3.set_xticks(ticks)
    ax3.set_xticklabels([f"12:{51+t:02d}" if 51+t < 60 else f"13:{51+t-60:02d}" for t in ticks])
    ax3.set_xlabel("UTC Time (HH:MM)")
    ax3.set_ylabel("Frequency Offset (kHz)")
    ax3.grid(True)
    ax3.legend(loc="lower left", fontsize=8, framealpha=0.85, facecolor="#0f172a", edgecolor="#334155")

    # Panel 4: Polar Azimuth / Elevation Skyplot
    ax4 = fig.add_subplot(gs[1, 1], projection="polar")
    ax4.set_facecolor("#0f172a")
    ax4.set_theta_zero_location("N")
    ax4.set_theta_direction(-1)
    ax4.set_rlim(0, 90)
    ax4.set_yticks([0, 30, 60, 90])
    ax4.set_yticklabels(["90°", "60°", "30°", "0°"], fontsize=8, color="#64748b")
    ax4.set_rlabel_position(52)
    ax4.set_title("4. Polar Skyplot · Gulf of Patras QTH (Max El 84.6° W)", fontsize=11, fontweight="bold", pad=16, color="#38bdf8")

    vis = el >= 0
    th_vis = np.radians(az[vis])
    r_vis = 90.0 - el[vis]
    ax4.plot(th_vis, r_vis, color="#475569", lw=2.0, ls="--", label="Full Orbital Pass (AOS→LOS)")

    # Color-code baseband SNR along pass arc!
    th_bb = np.radians([track[i]["az"] for i in bb_idx])
    r_bb = 90.0 - np.array([track[i]["el"] for i in bb_idx])
    sc = ax4.scatter(th_bb, r_bb, c=pk_bb, cmap="turbo", vmin=4, vmax=21, s=26, zorder=4, label="Measured Baseband PSD (dB)")
    cbar = fig.colorbar(sc, ax=ax4, pad=0.09, fraction=0.046)
    cbar.set_label("PSD Above Noise (dB)", fontsize=8.5, color="#cbd5e1")
    cbar.ax.tick_params(labelsize=8, colors="#94a3b8")

    # Mark AOS, TCA, LOS
    ax4.scatter([np.radians(166.5)], [90], s=55, color="#38bdf8", edgecolor="#fff", zorder=6)
    ax4.text(np.radians(154), 84, "AOS\n12:51", fontsize=8, color="#7dd3fc", ha="center")
    tca_th = np.radians(TELEM["pass_stats"]["tca_az_deg"])
    tca_r = 90 - TELEM["pass_stats"]["tca_el_deg"]
    ax4.scatter([tca_th], [tca_r], s=95, marker="*", color="#f43f5e", edgecolor="#fff", zorder=7)
    ax4.annotate("TCA 84.6°\n12:58:56", xy=(tca_th, tca_r), xytext=(np.radians(240), 42),
                 arrowprops=dict(arrowstyle="->", color="#f43f5e", lw=1.1),
                 fontsize=8, color="#fda4af", ha="center", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#1f121b", ec="#f43f5e", lw=0.7))
    ax4.scatter([np.radians(346.5)], [90], s=55, color="#94a3b8", edgecolor="#fff", zorder=6)
    ax4.text(np.radians(330), 82, "LOS\n13:06", fontsize=8, color="#cbd5e1", ha="center")

    fig.savefig(MEDIA_CHARTS / "telemetry_dashboard.png", dpi=160)
    plt.close(fig)
    print("[Charts] Saved media/charts/telemetry_dashboard.png")


def build_animated_pass_gif():
    """
    Generate a smooth, live-looking looping animated GIF (media/pass_live_replay.gif)
    embedded right in GitHub README.md:
      Left:  Europe/Mediterranean map with real coastlines, georeferenced swath revealing live,
             moving METEOR-M2-4 satellite + 2800km scan beam + glowing Patras RF radio link!
      Right: Live moving SNR/Elevation telemetry trace + real live FFT baseband spectrum + live HUD!
    """
    print("[GIF] Rendering animated live pass replay GIF for GitHub README...")
    W, H = 960, 500
    bounds = MAP_VEC["bounds"]  # lon -14..54, lat 6..64
    basemap = Image.open(DOCS_ASSETS / "basemap_med_dark.jpg").convert("RGBA")
    swath = Image.open(DOCS_ASSETS / "swath_projected_crop.png").convert("RGBA")

    # Map viewport on left side of GIF
    MX, MY, MW, MH = 14, 48, 466, 438
    basemap_r = basemap.resize((MW, MH), Image.Resampling.LANCZOS)
    swath_r = swath.resize((MW, MH), Image.Resampling.LANCZOS)
    swath_arr = np.array(swath_r)

    def ll_to_map(lon, lat):
        x = (lon - bounds["lon_min"]) / (bounds["lon_max"] - bounds["lon_min"]) * MW
        y = (bounds["lat_max"] - lat) / (bounds["lat_max"] - bounds["lat_min"]) * MH
        return x, y

    # Pre-render static clipped map sub-canvas (MW x MH) so nothing EVER bleeds outside the map box!
    map_static = basemap_r.copy()
    mdraw = ImageDraw.Draw(map_static)
    for lon in range(-10, 55, 10):
        x, _ = ll_to_map(lon, 30)
        mdraw.line([(x, 0), (x, MH)], fill=(56, 189, 248, 30), width=1)
    for lat in range(10, 65, 10):
        _, y = ll_to_map(20, lat)
        mdraw.line([(0, y), (MW, y)], fill=(56, 189, 248, 30), width=1)
    for poly in MAP_VEC["borders"]:
        pts = [ll_to_map(p[0], p[1]) for p in poly]
        mdraw.line(pts, fill=(100, 116, 139, 75), width=1)
    for poly in MAP_VEC["coasts"]:
        pts = [ll_to_map(p[0], p[1]) for p in poly]
        mdraw.line(pts, fill=(125, 211, 252, 135), width=1)
    hr_pts = [ll_to_map(p[1], p[0]) for p in TELEM["horizon_ring"]]
    mdraw.line(hr_pts, fill=(56, 189, 248, 105), width=1)
    track = TELEM["track"]
    gt_pts = [ll_to_map(p["lon"], p["lat"]) for p in track[::4]]
    mdraw.line(gt_pts, fill=(56, 189, 248, 95), width=2)

    static_base = Image.new("RGBA", (W, H), (10, 14, 23, 255))
    sdraw = ImageDraw.Draw(static_base)

    try:
        f_hdr = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 17)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12)
        f_mono = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 13)
        f_sm = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 11)
    except Exception:
        f_hdr = f_sub = f_mono = f_sm = ImageFont.load_default()

    # Header bar text
    sdraw.rectangle([0, 0, W, 38], fill=(15, 23, 38, 255))
    sdraw.line([(0, 38), (W, 38)], fill=(51, 65, 85, 255), width=1)
    sdraw.ellipse([14, 13, 24, 23], fill=(34, 197, 94, 255))
    sdraw.text((32, 9), "METEOR-M2-4 LIVE PASS REPLAY · 137.9 MHz OQPSK · GULF OF PATRAS, GREECE", fill=(241, 245, 249, 255), font=f_hdr)

    # Right panels static boxes
    # Panel A (top-right): Live SNR & Elevation Graph
    GX, GY, GW, GH = 496, 48, 450, 175
    # Panel B (mid-right): Live Real-Baseband FFT Spectrum
    FX, FY, FW, FH = 496, 236, 450, 152
    # Panel C (bottom-right): Telemetry HUD Strip
    HX, HY, HW, HH = 496, 400, 450, 86

    for (rx, ry, rw, rh) in [(MX, MY, MW, MH), (GX, GY, GW, GH), (FX, FY, FW, FH), (HX, HY, HW, HH)]:
        if rx != MX:
            sdraw.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=8, fill=(15, 23, 38, 255), outline=(45, 60, 84, 255), width=1)
        else:
            sdraw.rectangle([rx, ry, rx + rw, ry + rh], outline=(45, 60, 84, 255), width=1)

    sdraw.text((GX + 10, GY + 7), "REAL BASEBAND SIGNAL (dB) & ELEVATION (°)", fill=(125, 211, 252, 255), font=f_sm)
    sdraw.text((FX + 10, FY + 7), "LIVE 8.36 GB BASEBAND FFT SPECTRUM (137.9 MHz ±160 kHz)", fill=(134, 239, 172, 255), font=f_sm)

    # Pre-draw SNR & Elevation static grid + faint full curves on Panel A
    g_pad_l, g_pad_r, g_pad_t, g_pad_b = 34, 14, 28, 22
    pw, ph = GW - g_pad_l - g_pad_r, GH - g_pad_t - g_pad_b
    for db in [0, 5, 10, 15, 20]:
        yy = GY + g_pad_t + ph - (db / 22.0) * ph
        sdraw.line([(GX + g_pad_l, yy), (GX + GW - g_pad_r, yy)], fill=(30, 41, 59, 255), width=1)
        sdraw.text((GX + 6, yy - 6), f"{db:2d}", fill=(100, 116, 139, 255), font=f_sm)

    # Full elevation curve (faint amber)
    el_pts = []
    for p in track[::4]:
        px = GX + g_pad_l + (p["t"] / 930.0) * pw
        py = GY + g_pad_t + ph - (max(0.0, p["el"]) / 90.0) * ph
        el_pts.append((px, py))
    sdraw.line(el_pts, fill=(245, 158, 11, 115), width=2)

    # Full baseband peak PSD curve (faint cyan)
    bb_pts_all = []
    for p in track[::2]:
        if p["pk"] is not None:
            px = GX + g_pad_l + (p["t"] / 930.0) * pw
            py = GY + g_pad_t + ph - (max(0.0, p["pk"]) / 22.0) * ph
            bb_pts_all.append((px, py))
    sdraw.line(bb_pts_all, fill=(56, 189, 248, 85), width=2)

    # Spectrum static grid on Panel B
    f_pad_l, f_pad_r, f_pad_t, f_pad_b = 34, 14, 26, 20
    fpw, fph = FW - f_pad_l - f_pad_r, FH - f_pad_t - f_pad_b
    for db in [0, 10, 20]:
        yy = FY + f_pad_t + fph - ((db + 3) / 26.0) * fph
        sdraw.line([(FX + f_pad_l, yy), (FX + FW - f_pad_r, yy)], fill=(30, 41, 59, 255), width=1)
        sdraw.text((FX + 6, yy - 6), f"{db:2d}", fill=(100, 116, 139, 255), font=f_sm)
    for khz, lbl in [(-150, "-150k"), (-75, "-75k"), (0, "137.9M"), (75, "+75k"), (150, "+150k")]:
        xx = FX + f_pad_l + ((khz + 160) / 320.0) * fpw
        sdraw.line([(xx, FY + f_pad_t), (xx, FY + f_pad_t + fph)], fill=(30, 41, 59, 180), width=1)
        sdraw.text((xx - 16, FY + f_pad_t + fph + 4), lbl, fill=(100, 116, 139, 255), font=f_sm)

    qth_x, qth_y = ll_to_map(TELEM["mission"]["qth"]["lon"], TELEM["mission"]["qth"]["lat"])
    sp_frames = TELEM["baseband"]["spectrum_frames"]
    sp_times = np.array([sf["t_unix"] for sf in sp_frames])

    # Render 76 frames across the full pass (12:51:20 -> 13:06:10 UTC, ~11.5s per frame -> crisp 7.5s smooth loop!)
    frame_indices = np.linspace(20, 910, 76).astype(int)
    frames = []

    for fi, idx in enumerate(frame_indices):
        pt = track[idx]
        frame = static_base.copy()

        # Render map onto clipped (MW x MH) canvas so ZERO lines bleed outside map frame!
        mframe = map_static.copy()
        if pt["prog"] > 0.0:
            cur_lat = pt["lat"]
            y_cut = int((bounds["lat_max"] - cur_lat) / (bounds["lat_max"] - bounds["lat_min"]) * MH)
            y_cut = max(0, min(MH, y_cut))
            sub_arr = swath_arr.copy()
            sub_arr[:y_cut, :, 3] = 0
            sub_arr[:, :, 3] = (sub_arr[:, :, 3].astype(np.float32) * 0.84).astype(np.uint8)
            mframe.alpha_composite(Image.fromarray(sub_arr, mode="RGBA"), (0, 0))

        md = ImageDraw.Draw(mframe)
        for poly in MAP_VEC["coasts"]:
            pts = [ll_to_map(p[0], p[1]) for p in poly]
            md.line(pts, fill=(186, 230, 253, 125), width=1)

        tr_pts = [ll_to_map(track[k]["lon"], track[k]["lat"]) for k in range(20, idx + 1, 3)]
        if len(tr_pts) >= 2:
            md.line(tr_pts, fill=(56, 189, 248, 230), width=2)

        sat_x, sat_y = ll_to_map(pt["lon"], pt["lat"])
        swl_x, swl_y = ll_to_map(pt["swL"][1], pt["swL"][0])
        swr_x, swr_y = ll_to_map(pt["swR"][1], pt["swR"][0])
        md.line([(swl_x, swl_y), (swr_x, swr_y)], fill=(34, 197, 94, 220), width=2)

        snr_now = pt["pk"] if pt["pk"] is not None else (max(0.0, pt["el"] * 0.45) if pt["lock"] > 0 else 0.0)
        if pt["el"] > 0:
            link_col = (34, 197, 94, 235) if snr_now >= 12 else ((56, 189, 248, 215) if pt["lock"] > 0 else (148, 163, 184, 125))
            md.line([(qth_x, qth_y), (sat_x, sat_y)], fill=link_col, width=2 if pt["lock"] > 0 else 1)
            frac = (fi % 5) / 5.0
            px_p = sat_x + (qth_x - sat_x) * frac
            py_p = sat_y + (qth_y - sat_y) * frac
            md.ellipse([px_p - 3, py_p - 3, px_p + 3, py_p + 3], fill=(250, 204, 21, 255))

        # QTH Patras Station marker with clean dark pill label
        md.ellipse([qth_x - 6, qth_y - 6, qth_x + 6, qth_y + 6], outline=(244, 63, 94, 255), width=2)
        md.ellipse([qth_x - 3, qth_y - 3, qth_x + 3, qth_y + 3], fill=(244, 63, 94, 255))
        md.rounded_rectangle([qth_x + 8, qth_y - 9, qth_x + 78, qth_y + 6], radius=3, fill=(10, 14, 23, 210), outline=(244, 63, 94, 180))
        md.text((qth_x + 12, qth_y - 7), "PATRAS QTH", fill=(253, 164, 175, 255), font=f_sm)

        # METEOR-M2-4 Satellite Icon + pill label
        md.rectangle([sat_x - 11, sat_y - 2, sat_x - 4, sat_y + 2], fill=(56, 189, 248, 255))
        md.rectangle([sat_x + 4, sat_y - 2, sat_x + 11, sat_y + 2], fill=(56, 189, 248, 255))
        md.ellipse([sat_x - 4, sat_y - 4, sat_x + 4, sat_y + 4], fill=(248, 250, 252, 255), outline=(34, 197, 94, 255), width=1)
        lbl_x = sat_x + 14 if sat_x < MW - 95 else sat_x - 88
        md.rounded_rectangle([lbl_x - 3, sat_y - 9, lbl_x + 73, sat_y + 6], radius=3, fill=(10, 14, 23, 215), outline=(56, 189, 248, 180))
        md.text((lbl_x, sat_y - 7), "METEOR-M2-4", fill=(248, 250, 252, 255), font=f_sm)

        # Paste clipped map cleanly into frame and stroke border
        frame.paste(mframe, (MX, MY))
        draw = ImageDraw.Draw(frame)
        draw.rectangle([MX, MY, MX + MW, MY + MH], outline=(56, 189, 248, 140), width=1)

        # Panel A: Active SNR trace up to current time + playhead
        cur_gx = GX + g_pad_l + (pt["t"] / 930.0) * pw
        active_bb = []
        for k in range(0, idx + 1, 2):
            if track[k]["pk"] is not None:
                ax = GX + g_pad_l + (track[k]["t"] / 930.0) * pw
                ay = GY + g_pad_t + ph - (max(0.0, track[k]["pk"]) / 22.0) * ph
                active_bb.append((ax, ay))
        if len(active_bb) >= 2:
            draw.line(active_bb, fill=(56, 189, 248, 255), width=2)
            lx, ly = active_bb[-1]
            draw.ellipse([lx - 4, ly - 4, lx + 4, ly + 4], fill=(34, 197, 94, 255), outline=(255, 255, 255, 255))
        draw.line([(cur_gx, GY + g_pad_t), (cur_gx, GY + g_pad_t + ph)], fill=(244, 63, 94, 220), width=1)
        draw.text((GX + GW - 178, GY + 7), f"UTC {pt['utc']} (EET {pt['eet']})", fill=(248, 250, 252, 255), font=f_sm)

        # Panel B: Live Real-Baseband FFT Spectrum!
        tu = pt["tu"]
        if sp_times[0] <= tu <= sp_times[-1]:
            si = int(np.argmin(np.abs(sp_times - tu)))
            bins = sp_frames[si]["bins"]
            spec_pts = []
            for bi, val in enumerate(bins):
                sx_f = FX + f_pad_l + (bi / (len(bins) - 1)) * fpw
                sy_f = FY + f_pad_t + fph - (max(-3.0, min(23.0, val)) + 3.0) / 26.0 * fph
                spec_pts.append((sx_f, sy_f))
            # Area fill + bright trace
            poly_f = [(spec_pts[0][0], FY + f_pad_t + fph)] + spec_pts + [(spec_pts[-1][0], FY + f_pad_t + fph)]
            draw.polygon(poly_f, fill=(34, 197, 94, 48))
            draw.line(spec_pts, fill=(56, 189, 248, 255), width=2)
            # Doppler marker
            dop_khz = (pt["dop"] + TELEM["pass_stats"]["lo_offset_hz"]) / 1000.0
            dx_f = FX + f_pad_l + ((dop_khz + 160.0) / 320.0) * fpw
            draw.line([(dx_f, FY + f_pad_t), (dx_f, FY + f_pad_t + fph)], fill=(245, 158, 11, 200), width=1)
        else:
            # Noise floor / pre-baseband acquisition status
            y_nf = FY + f_pad_t + fph - (3.0 / 26.0) * fph
            draw.line([(FX + f_pad_l, y_nf), (FX + FW - f_pad_r, y_nf)], fill=(71, 85, 105, 180), width=1)
            msg = "AWAITING 12:55:14 CF32 IQ RECORDING (CADU LOCKED)" if pt["lock"] > 0 else "BELOW HORIZON / ACQUISITION"
            draw.text((FX + 64, FY + 76), msg, fill=(148, 163, 184, 255), font=f_sm)

        # Panel C: Live Telemetry HUD
        snr_str = f"+{pt['pk']:.1f} dB" if pt["pk"] is not None else ("LOCKED" if pt["lock"] > 0 else "--")
        lock_str = "SYNCED · RS 0123" if pt["lock"] > 0.5 else "STANDBY"
        lock_c = (34, 197, 94, 255) if pt["lock"] > 0.5 else (148, 163, 184, 255)
        draw.text((HX + 14, HY + 12), f"EL: {pt['el']:5.1f}°   AZ: {pt['az']:5.1f}°   RNG: {pt['rng']:6.0f} km", fill=(248, 250, 252, 255), font=f_mono)
        draw.text((HX + 14, HY + 36), f"PSD: {snr_str:8s}  DOPPLER: {pt['dop']:+6.0f} Hz", fill=(125, 211, 252, 255), font=f_mono)
        draw.text((HX + 14, HY + 60), f"CADU: {lock_str:18s} SWATH: {int(pt['prog']*100):3d}%", fill=lock_c, font=f_mono)

        frames.append(frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=200))

    gif_path = ROOT / "media" / "pass_live_replay.gif"
    frames[0].save(
        gif_path,
        save_all=True,
        append_images=frames[1:],
        duration=110,
        loop=0,
        optimize=True,
    )
    print(f"[GIF] Saved {gif_path} ({gif_path.stat().st_size/1e6:.2f} MB, {len(frames)} frames)")


def main():
    prepare_field_media()
    prepare_satellite_imagery()
    build_hero_banner()
    build_telemetry_dashboard_plot()
    build_animated_pass_gif()


if __name__ == "__main__":
    main()
