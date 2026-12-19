# METEOR-M2-4 · 137.9 MHz Coastal LRPT Capture & Live Mission Replay

[![Interactive Pass Replay](https://img.shields.io/badge/Interactive%20Replay-Live%20GitHub%20Pages-38bdf8?style=for-the-badge&logo=githubpages&logoColor=white)](https://chrishack13.github.io/meteor-m2-4-coastal-lrpt-capture/)
[![Peak Demod SNR](https://img.shields.io/badge/Peak%20SNR-16.13%20dB%20OQPSK-22c55e?style=for-the-badge)](media/charts/telemetry_dashboard.png)
[![CADU Lock](https://img.shields.io/badge/Post--Acq%20CADU%20Lock-99.79%25-f59e0b?style=for-the-badge)](data/meteor_m2-x_lrpt.cadu)
[![Tripod Mount](https://img.shields.io/badge/Hardware-Meade%20Infinity%2070%20Mount-f97316?style=for-the-badge)](https://github.com/Chrishack13/meade-infinity70-modular-mount)
[![MeteorTrack](https://img.shields.io/badge/Software-MeteorTrack%20Ground%20Station-6366f1?style=for-the-badge)](https://github.com/Chrishack13/MeteorTrack)
[![License: MIT](https://img.shields.io/badge/License-MIT-94a3b8?style=for-the-badge)](LICENSE)

![METEOR-M2-4 Coastal LRPT Capture Hero Banner](media/charts/hero_banner.png)

> **Launch the interactive live pass dashboard:** **[chrishack13.github.io/meteor-m2-4-coastal-lrpt-capture](https://chrishack13.github.io/meteor-m2-4-coastal-lrpt-capture/)** — scrub through the entire `84.6°` overhead pass in real time, inspect the live `8.36 GB` baseband FFT spectrum & waterfall, watch the `2,800 km` MSU-MR swath unroll scanline-by-scanline over Europe & Africa, drag the composite comparison slider, and view the rain-soaked beach deployment video.

---

## Live Orbital Pass & Real Baseband Replay

Below is a synchronized loop rendered directly from the **actual METEOR-M2-4 orbital elements (`NORAD 59051`)**, the **real `8.36 GB` `2.048 MSPS` CF32 IQ baseband recording**, and the **georeferenced MSU-MR swath**. Click the graphic or button above to open the full interactive web version with scrubbing, zoomable radar, live OQPSK constellation, and interactive spectrum waterfall.

[![METEOR-M2-4 Live Pass Replay](media/pass_live_replay.gif)](https://chrishack13.github.io/meteor-m2-4-coastal-lrpt-capture/)

---

## Mission Overview

On **Saturday, December 19, 2026** (midday local time, `14:51–15:06 EET` / `12:51–13:06 UTC`), I deployed a portable VHF weather satellite ground station on a pebble beach overlooking the **Gulf of Patras, Greece (`38.28°N, 21.75°E`, Maidenhead `KM08ug`)** to capture a nearly zenith (`84.62°` max elevation) northbound pass of the Russian polar-orbiting weather satellite **METEOR-M2-4** on **137.900 MHz LRPT (72k OQPSK)**.

Despite **coastal rain** speckling the laptop screen throughout the pass, the completely unobstructed maritime horizon and quiet coastal RF noise floor delivered an exceptionally clean capture:

- **16.13 dB Peak Demodulator SNR** (and **+20.42 dB Peak Baseband PSD** above noise floor) with a razor-sharp four-quadrant OQPSK constellation and Viterbi BER dropping to `0.00488`.
- **5,270 / 5,440 valid CCSDS CADU frames (`96.88%` total yield; `99.79%` continuous lock post-acquisition)** — nearly **5,000 consecutive zero-drop frames** spanning Egypt, the Mediterranean, Greece, Italy, the Balkans, and Central Europe.
- **~4,300+ km continuous Earth-observation swath** (`4,008` MSU-MR scanlines across Visible Red, NIR, and SWIR bands; `97.61%` raw line completeness) stretching from **Sudan & the Red Sea** right up to **Poland & the Baltic coast**.
- **Full `8.36 GB` raw `2.048 MSPS` CF32 IQ baseband recording** (`510.3 seconds`, `1.045 billion` complex samples) preserved for RF spectrogram extraction, Doppler analysis, and offline replay in both SatDump and [`MeteorTrack`](https://github.com/Chrishack13/MeteorTrack).
- **Real-world field validation** of my custom 3D-printed zero-play tripod level adapter ([`meade-infinity70-modular-mount`](https://github.com/Chrishack13/meade-infinity70-modular-mount)) holding a horizontal `120°` V-dipole rock-steady on the beach.

---

## Pass & RF Telemetry Summary

| Parameter | Measured / Recorded Value |
| :--- | :--- |
| **Satellite** | **METEOR-M2-4** (`NORAD 59051`, COSPAR `2024-039A`, ~818 km SSO, `98.73°` inc.) |
| **Date & Pass Window** | `2026-12-19` · AOS `12:51:20 UTC` (`14:51:20 EET`) → LOS `13:06:30 UTC` (`15:06:30 EET`) |
| **TCA (Closest Approach)** | `12:58:56 UTC` (`14:58:56 EET`) · **Max El `84.62°` W** (`Az 277°`, Slant Range **`821.0 km`**) |
| **Imaging Lock Window** | `12:53:19` → `13:03:37 UTC` (**`10 min 18 s`**, `8.4°` SSE → `84.6°` → `13.8°` NNW) |
| **Ground Station QTH** | Pebble Beach, Gulf of Patras, Greece (`38.28°N, 21.75°E`, ~1 m ASL, `KM08ug`) |
| **Downlink & Modulation** | `137.900 MHz` VHF LRPT · `72 ksym/s` OQPSK (`RRC α = 0.5`), CCSDS `r=1/2 K=7` + `RS(255,223) I=4` |
| **SDR Hardware & Settings** | **RTL-SDR Blog V4** (`2.048 MSPS`, LNA Gain `49.6 dB`, AGC Off, Bias-Tee Off, `0 ppm`) |
| **Antenna & Mechanical Mount** | `137 MHz` Horizontal `120°` V-Dipole + **Meade Infinity 70 Tripod & 3D v2.1 Adapter** |
| **Live Capture Software** | **SatDump v1.2.2** (Live OQPSK Demodulator + `CF32` Baseband Recorder) |
| **Peak Signal Quality** | **`16.13 dB`** Demod Peak SNR · **`+20.42 dB`** Baseband PSD · Viterbi BER `0.00488–0.00977` |
| **Frame & Image Yield** | **`5,270`** valid CADU frames (`96.88%` total / **`99.79%`** post-acq) · **`4,008`** lines (`97.61%` raw) |
| **Active MSU-MR Channels** | Ch 1 (`0.5–0.7 μm` Vis Red), Ch 2 (`0.7–1.1 μm` NIR), Ch 3a (`1.6–1.8 μm` SWIR) |
| **Baseband Archive** | `2026-12-19_12-55-14_2048000SPS_137900000Hz.cf32` (`8.361 GB`, `510.3 s` / `1,045,105,664` IQ samples) |

---

## Decoded MSU-MR Earth Imagery

All composites below were reconstructed directly from the live CCSDS CADU stream, Earth-curvature corrected (`2,800 km` swath), and processed in SatDump.

### Multi-Spectral Composite Comparison
![METEOR-M2-4 MSU-MR Composites Triptych](media/satellite/composites_triptych.jpg)

| Close-Up: Greece, Peloponnese, Crete, Cyprus & Italy (MSA) | Global WGS-84 Equirectangular Swath Projection |
| :---: | :---: |
| ![Greece & Mediterranean MSA Close-Up](media/satellite/closeup_greece_mediterranean.jpg) | ![WGS-84 Equirectangular Projection](media/satellite/avhrr_3a21_world_projected.png) |

### Individual Spectral Channels (`1,568 × 4,008 px` Native Radiometry)

| Channel 1 · Visible Red (`0.5–0.7 μm`) | Channel 2 · Near-IR (`0.7–1.1 μm`) | Channel 3a · Shortwave IR (`1.6–1.8 μm`) |
| :---: | :---: | :---: |
| ![MSU-MR Ch1 Visible Red](media/satellite/channel_1_vis_red.jpg) | ![MSU-MR Ch2 Near-IR](media/satellite/channel_2_nir.jpg) | ![MSU-MR Ch3a SWIR](media/satellite/channel_3a_swir.jpg) |

- **MSA True-Color + Borders:** Clear dark Mediterranean waters contrast sharply with winter frontal clouds draping over Italy, the Balkans, and Greece right over the coastal ground station.
- **AVHRR 3a21 (SWIR / NIR / Red):** Channel 3a (`1.7 μm`) cleanly separates high-altitude ice-crystal cirrus clouds (**cyan**) from lower liquid-water clouds (**white**), while highlighting the bright green **Nile River & Delta** slicing through the Sahara desert.

---

## Real RF Baseband, Doppler & V-Dipole Analysis

Streaming through all **`8.36 GB`** (`1.045 billion` complex float32 samples) of the recorded `2.048 MSPS` baseband with [`scripts/analyze_pass.py`](scripts/analyze_pass.py) reveals textbook VHF propagation and antenna physics:

![Real Baseband RF, Doppler, Waterfall & Polar Skyplot Telemetry](media/charts/telemetry_dashboard.png)

### Key Engineering Findings from the Baseband Recording
1. **Twin Fresnel Ground-Reflection Lobes & Overhead V-Dipole Dip (Panel 1 & Panel 2):**
   - As METEOR-M2-4 climbs from SSE, baseband power peaks at **`+20.42 dB PSD`** (`El ~45°`, `12:57:14 UTC`).
   - Passing nearly straight overhead at **TCA (`12:58:56 UTC`, `84.62°` elevation)**, the horizontal `120°` V-dipole exhibits a textbook **`~6 dB` zenith radiation/polarization dip** down to `~13.5 dB` — yet maintains **100% zero-drop CCSDS CADU frame lock** thanks to the low coastal noise floor.
   - As the satellite departs NNW over the Adriatic and Alps, the signal rebounds cleanly to **`+17.2 dB PSD`** (`El ~38°`, `13:01:04 UTC`) inside the northern Fresnel lobe above the wet coastal beach.
2. **SGP4 Doppler Sweep vs. Measured RTL-SDR Carrier Offset (Panel 3):**
   - Theoretical orbital Doppler sweeps from **`+3.07 kHz`** at AOS through **`0 Hz`** at TCA (`12:58:56 UTC`) to **`-3.06 kHz`** at LOS.
   - Because SatDump ran with `0 ppm` oscillator correction, both the streamed baseband spectral center (green dots) and the live SatDump PLL readings photographed on the beach (red diamonds: `-182 Hz`, `-274 Hz`, `-1,471 Hz`) track the SGP4 S-curve cleanly with a **`-3.22 kHz` (`-23.3 ppm`)** constant LO+TX frequency offset.
3. **Horizon-to-Horizon Frame Continuity (Panel 4):**
   - All 11 minor frame gaps occurred within the first 25 seconds of low-elevation horizon acquisition (`8.4°–11° El`) or right before final loss of lock (`13.8° El`), achieving **`99.79%` uninterrupted CADU reception** across the main pass.

---

## Coastal Rain Field Deployment

Setting up directly on the Gulf of Patras shoreline traded indoor comfort (raindrops constantly hitting the laptop display!) for an unbeatable 180°–360° sea horizon and near-thermal-limit VHF quietness.

| Meade Infinity 70 Tripod & 120° V-Dipole | Portable Beach Ground Station Chain |
| :---: | :---: |
| ![Meade Infinity 70 Tripod on Gulf of Patras Beach](media/field/beach_tripod_vdipole_gulf_of_patras.jpg) | ![Full Coastal Station Setup](media/field/beach_station_full_deployment.jpg) |

| Rain-Speckled 15.2 dB OQPSK Constellation | Clean 137.9 MHz OQPSK Spectrum Lobe |
| :---: | :---: |
| ![15.2 dB OQPSK Constellation in Rain](media/field/satdump_rain_constellation_15_2db.jpg) | ![137.9 MHz OQPSK Spectrum in Rain](media/field/satdump_rain_spectrum_137_9mhz.jpg) |

| Live SatDump Recorder (Viterbi BER `0.00488`) | RF Settings Reference (`2.048 MSPS`, `49.6 dB` LNA) |
| :---: | :---: |
| ![SatDump BER 0.00488 in Rain](media/field/satdump_rain_14_7db_ber_0048.jpg) | ![SatDump RF Configuration](media/field/satdump_night_pass_rf_settings.jpg) |

> **Live Field Video Clip:** Watch [`media/field/field_pass_16_1db_rain.mp4`](media/field/field_pass_16_1db_rain.mp4) (also embedded in the **[Interactive Web Showcase](https://chrishack13.github.io/meteor-m2-4-coastal-lrpt-capture/#field)**) capturing **`16.132 dB` Peak SNR**, Viterbi `BER 0.006104`, and panning across the rain-wet beach from the laptop to the RTL-SDR Blog V4 and Meade tripod.

---

## Connected Ground Station Ecosystem

This mission ties together hardware and software from my other open-source aerospace & RF projects:

```mermaid
flowchart LR
    SAT["METEOR-M2-4 (NORAD 59051)<br/>137.9 MHz · 72k OQPSK LRPT<br/>MSU-MR 2,800 km Swath"]
    ANT["137 MHz 120° Horizontal V-Dipole<br/>Zero-Play Level Mount (0.0°)<br/>meade-infinity70-modular-mount"]
    SDR["RTL-SDR Blog V4<br/>2.048 MSPS · LNA 49.6 dB<br/>0 ppm · Coastal QTH"]
    LIVE["SatDump v1.2.2 (Live Field)<br/>OQPSK Demod + Viterbi + RS(255,223)<br/>5,270 CADU Frames + 8.36 GB CF32"]
    MT["MeteorTrack (Offline & Next-Gen Live)<br/>SatDump Core + Gpredict SGP4/Doppler<br/>Lock-Safe NCO & Comm Pipeline Viz"]
    SHOW["Interactive Pass Replay<br/>GitHub Pages Telemetry Dashboard<br/>Live Map · FFT · Waterfall · MSU-MR"]

    SAT -->|"821 km TCA · +20.4 dB PSD"| ANT
    ANT -->|"Coax Feed"| SDR
    SDR -->|"Raw IQ Stream"| LIVE
    LIVE -->|"8.36 GB .cf32 Baseband"| MT
    LIVE -->|"CADU + CBOR + Baseband Stats"| SHOW
    MT -.->|"Doppler & DSP Pipeline"| SHOW
```

### Related Repositories
- **Mechanical Antenna Foundation → [`Chrishack13/meade-infinity70-modular-mount`](https://github.com/Chrishack13/meade-infinity70-modular-mount)** ([Launch Interactive 3D Viewer](https://chrishack13.github.io/meade-infinity70-modular-mount/))
  Parametric OpenSCAD zero-play `v2.1` level adapter printed on an Ender 3 V2 that locks into the Meade Infinity 70 tripod's `45.6°` flared cast Y-fork and holds the `137 MHz` V-dipole dead-level (`0.0°`). Field-proven right here on the beach!
- **Unified Native Ground Station → [`Chrishack13/MeteorTrack`](https://github.com/Chrishack13/MeteorTrack)**
  Custom C++20/OpenGL desktop ground station merging SatDump's real compiled C++ DSP/FEC/MSU-MR core with Gpredict's `sgpsdp` SGP4 orbital engine, Lock-Safe Baseband NCO Doppler compensation, and a 6-stage Communications Pipeline Visualizer (`I/Q → Eye → Constellation → Viterbi → RS → MSU-MR`). The `8.36 GB` `.cf32` baseband recorded during this pass serves directly as a real-world offline replay dataset for MeteorTrack.

---

## Repository Structure & Reproducible Data

```text
meteor-m2-4-coastal-lrpt-capture/
├── data/
│   ├── meteor_m2-x_lrpt.cadu          # 5,270 raw 1024-byte CCSDS CADU frames (5.40 MB)
│   ├── product.cbor                   # SatDump MSU-MR scanline timestamps & projection metadata
│   ├── dataset.json                   # SatDump pass descriptor
│   ├── telemetry.json                 # Decoded spacecraft MSU-MR ID telemetry
│   ├── meteor_m2-4.tle                # Exact epoch TLE (26353.3224, 5.2h prior to pass)
│   └── pass_telemetry.json            # Full 1-Hz orbital, CADU, RF SNR & FFT dataset
├── scripts/
│   ├── analyze_pass.py                # Reproducible streaming CF32 baseband + CADU + orbit extractor
│   └── build_media.py                 # Hero banner, 4-panel telemetry chart, composites & live GIF builder
├── media/
│   ├── pass_live_replay.gif           # Animated live orbital + baseband FFT pass replay
│   ├── charts/                        # Hero banner, 4-panel scientific telemetry dashboard & raw waterfall
│   ├── satellite/                     # Full-res MSA, AVHRR 3a21/221, Ch1/2/3a, Greece crop & WGS-84 projection
│   └── field/                         # Curated coastal beach photos & 16.13 dB live rain video clip
└── docs/                              # GitHub Pages Interactive Mission Control Dashboard
    ├── index.html
    ├── data/                          # Self-contained telemetry & Natural Earth coastline vector bundles
    └── assets/                        # Web-optimized satellite composites, waterfall & field media
```

### Reproducing the Analysis Offline
The `5.4 MB` raw CCSDS CADU stream (`data/meteor_m2-x_lrpt.cadu`) can be re-processed anytime in SatDump (`Offline Processing → METEOR-M2-x LRPT (72k) → Input Level: cadu`) to regenerate every MSU-MR composite. Because the full raw IQ baseband recording (`2026-12-19_12-55-14_2048000SPS_137900000Hz.cf32`) is `8.36 GB` (exceeding GitHub's `100 MB` file limit), all extracted RF telemetry, 128 live FFT spectrum snapshots, and the full 510-second waterfall are archived directly in `data/pass_telemetry.json` and `docs/assets/rf_waterfall.png`, alongside the exact streaming script:

```bash
python scripts/analyze_pass.py   # Extracts orbit, CADU continuity, waterfall & FFT telemetry
python scripts/build_media.py    # Generates hero banner, 4-panel plot, composites & animated GIF
```

---

## License

MIT License — see [`LICENSE`](LICENSE) for details. Satellite Earth imagery originates from ROSHYDROMET / Roscosmos METEOR-M2-4 open LRPT downlink received directly over the air.
