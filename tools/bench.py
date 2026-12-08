"""Apples-to-apples CPU bench: same headless Chrome, same flags, same viewport, DPR 1.
(a) renderer main-thread busy time: CDP Performance.getMetrics TaskDuration
(b) JS time: ScriptDuration
(c) total CPU of every Chrome process (browser+renderer+GPU/SwiftShader), from /proc
(d) rAF rate and saver update rate."""
import sys, json, asyncio, time, os
from playwright.async_api import async_playwright
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
INIT = """
window.__ticks = 0;
const _st = window.setTimeout;
window.setTimeout = function (f, d, ...a) { if (d === 62) window.__ticks++; return _st.call(window, f, d, ...a); };
window.__raf = 0; (function r(){ window.__raf++; requestAnimationFrame(r); })();
"""
TCK = os.sysconf('SC_CLK_TCK')
def _stat(pid):
    with open(f'/proc/{pid}/stat') as f: d = f.read()
    name = d[d.index('(')+1:d.rindex(')')]; rest = d[d.rindex(')')+2:].split()
    return name, int(rest[1]), (int(rest[11]) + int(rest[12])) / TCK
def chrome_procs():
    tab = {}
    for e in os.listdir('/proc'):
        if e.isdigit():
            try: tab[int(e)] = _stat(e)
            except Exception: pass
    kids, frontier = set(), {os.getpid()}
    while frontier:
        nxt = {p for p, v in tab.items() if v[1] in frontier and p not in kids}
        kids |= nxt; frontier = nxt
    return [p for p in kids if 'chrom' in tab[p][0].lower()]
def ptype(pid):
    try:
        cmd = open(f'/proc/{pid}/cmdline').read().replace(chr(0), ' ').split()
        for c in cmd:
            if c.startswith('--type='): return c[7:]
        return 'browser'
    except Exception: return '?'
def cpu_total(procs):
    s = {}
    for p in procs:
        try: k = ptype(p); s[k] = s.get(k, 0.0) + _stat(p)[2]
        except Exception: pass
    s['ALL'] = sum(v for k, v in s.items())
    return s
async def run(url, w, h, warm, dur):
    async with async_playwright() as pw:
        b = await pw.chromium.launch(channel='chrome', headless=True, args=ARGS)
        ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
        await ctx.add_init_script(INIT)
        pg = await ctx.new_page()
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send('Performance.enable')
        await pg.goto(url); await pg.wait_for_timeout(warm * 1000)
        async def snap():
            m = {x['name']: x['value'] for x in (await cdp.send('Performance.getMetrics'))['metrics']}
            js = await pg.evaluate('[window.__ticks, window.__raf, (window.__ss||{}).frames||0]')
            return m, js, cpu_total(chrome_procs()), time.time()
        m0, j0, c0, t0 = await snap()
        await pg.wait_for_timeout(dur * 1000)
        m1, j1, c1, t1 = await snap()
        el = t1 - t0
        out = {
          'url': url.split('8765')[-1], 'viewport': f'{w}x{h}@1x', 'seconds': round(el, 2),
          'main_thread_busy_ms_per_s': round((m1['TaskDuration'] - m0['TaskDuration']) * 1000 / el, 1),
          'script_ms_per_s': round((m1['ScriptDuration'] - m0['ScriptDuration']) * 1000 / el, 1),
          'cpu_pct_of_1_core_by_process': {k: round((c1.get(k,0) - c0.get(k,0)) * 100 / el, 1) for k in c1},
          'raf_fps': round((j1[1] - j0[1]) / el, 1),
          'saver_updates_per_s': round(((j1[2] - j0[2]) or (j1[0] - j0[0])) / el, 1),
        }
        await b.close()
        return out
if __name__ == '__main__':
    url, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    print(json.dumps(asyncio.run(run(url, w, h, 4, int(sys.argv[4]) if len(sys.argv)>4 else 15))))
