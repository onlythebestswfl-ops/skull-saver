# Skull Saver: old vs new CPU benchmark

**Result: Rule 2 PASSES on CPU-side work.** The new saver uses ~2.6–3.8× less main-thread time, ~5–6.5× less JavaScript time and ~2.5–6× less renderer-process CPU than Jack's original, while drawing up to 1.5× more frames. One caveat matters on this box only: it has no GPU, so GPU work is emulated on the CPU. Details are at the bottom.

## Method (same for both)

- Box: 8 vCPU Linux, **no GPU**. Google Chrome (stable) headless, driven by Playwright 1.65, flags `--use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist`. Both pages are served by the same local `http.server`.
- Viewports: **1170×2532 @1x** (iPhone-sized pixel count) and **1366×768 @1x** (the Toshiba). DPR 1 for both.
- Original: Jack's earlier Canvas2D "Skull Saver" build (not included in this repo). It's measured over **36 s**, which covers its whole 34 s skull pulse cycle. New: `app/index.html`, measured over 20 s at each frame cap.
- 4 s warm-up, then before/after deltas of:
  - **main_thread_busy**: CDP `Performance.getMetrics` `TaskDuration` (renderer main thread), in ms per second of wall time;
  - **script**: CDP `ScriptDuration`, in ms/s;
  - **CPU by process**: utime+stime from `/proc/<pid>/stat` for every Chrome process, grouped by `--type=`, as % of one core;
  - **updates/s**: for the original, its `setTimeout(…, 62)` ticks (counted by wrapping `setTimeout`); for the new one, frames actually drawn.
- The harness injects a rAF counter into both pages. A blank page costs 5.5 ms/s of main thread and 0.9 ms/s of script with it, which is the floor for both.
- Script: `tools/bench.py`, e.g. `python3 tools/bench.py http://127.0.0.1:8765/app/index.html?fps=60 1170 2532 20` (URL, width, height, seconds).

## Results

| viewport | build | main thread ms/s | JS ms/s | renderer proc CPU | GPU proc CPU* | updates/s |
|---|---|---:|---:|---:|---:|---:|
| 1170×2532 | **original** | 21.4 | 15.0 | 4.4 % | 342.7 % | 15.7 |
| 1170×2532 | new, 60 cap | **5.6** | **2.3** | **0.7 %** | 589.1 % | 9.3 (GPU-bound under emulation) |
| 1170×2532 | new, 30 cap | **6.3** | **2.7** | **1.0 %** | 547.6 % | 8.2 |
| 1366×768 | **original** | 26.5 | 19.9 | 5.3 % | 272.4 % | 15.7 |
| 1366×768 | new, 60 cap | **10.3** | **4.3** | **1.4 %** | 580.9 % | 24.1 |
| 1366×768 | new, 30 cap | **9.5** | **3.9** | **1.8 %** | 566.3 % | 21.7 |
| 1366×768 | new, 15 cap (same rate as original) | **10.1** | **3.7** | **2.2 %** | 406.9 % | 14.9 |
| 1366×768 | control: WebGL canvas, trivial 1-sample shader, no skull/drips, 15 cap | 9.4 | 2.9 | 2.2 % | 349.8 % | 15.0 |
| 1366×768 | control: blank page | 5.5 | 0.9 | 1.5 % | 0.7 % | – |

\* *GPU process = SwiftShader, Chrome's software GPU, i.e. GPU work emulated on the CPU.*

Per update, the original needs ~1.3 ms of main thread per tick. The new one needs ~0.2–0.3 ms per frame (1366×768, after subtracting the 5.5 ms/s harness floor: 21.0/15.7 vs 4.8/24.1).

## Why the new one is cheaper on the CPU

- **Zero per-glyph JS.** No `fillText`, no `hsla()` strings, no `shadowBlur`, no `Math.random()` per glyph, and no runner objects. Each frame JS only sets ~40 uniforms and issues 6 draw calls: skull SDF (at 20 Hz), drop physics, wet splat, cell pass A, cell pass B, composite.
- Every rain cell's state is computed **in a shader from time + an integer hash**: head position, trail, glyph and flicker.
  - The **skull is raymarched** from a signed distance field at 96–160 px and only 20 times a second.
  - **Drip physics runs on the GPU** in a float texture (96 particles).
  - Glyph state is evaluated **once per cell, not per pixel** (two tiny cell textures). The full-screen pass is just 2 cell fetches, 2 exact-size atlas `texelFetch`es and a few multiply-adds.
- It uses `requestAnimationFrame` with a 30/60 cap, **pauses on `visibilitychange`/`pagehide`**, caps DPR at 2 (1/1.5 on low/med), and drops to 30 fps and medium quality on low battery where the Battery API exists.

## The caveat (honest)

On this GPU-less box, the **GPU process column** is software emulation. Even a WebGL canvas with a trivial shader costs ~350 % there (see the control row), mostly SwiftShader's worker threads. The new saver is a full-screen shader doing far more (3D skull, refraction, physics). So under emulation it costs **more** total CPU than the original's Canvas2D: 407 % vs 272 % at an equal ~15 fps at 1366×768, and at 1170×2532 it can only reach ~9 fps.

That column doesn't carry over to real hardware. On the iPhone 17 Pro (A19 Pro GPU) and on the Toshiba's integrated GPU, that work runs on the GPU, and the CPU cost is the main-thread and renderer numbers above. Those are the numbers the PASS is based on.

**Not measured:**
- On-device iPhone numbers. There's no device or browser access from the box.
- The original inside its real desktop shell. That machine was read-only and the saver was not launched on its display.
