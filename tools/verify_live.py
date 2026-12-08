import asyncio, json
from playwright.async_api import async_playwright
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
U = 'https://fidget-skull-saver.pages.dev/?source=homescreen'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome', headless=True, args=ARGS)
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(U); await pg.wait_for_timeout(3000)
        reg = await pg.evaluate('navigator.serviceWorker.ready.then(r => ({scope: r.scope, state: r.active && r.active.state}))')
        await pg.reload(); await pg.wait_for_timeout(2000)
        ctl = await pg.evaluate('!!navigator.serviceWorker.controller')
        cache = await pg.evaluate("caches.keys().then(async ks => { const c = await caches.open(ks[0]); return {keys: ks, n: (await c.keys()).length}; })")
        man = await pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(3000)
        off = await pg.evaluate('({frames: window.__ss && window.__ss.frames, title: document.title})')
        await pg.screenshot(path='shots/live-offline-check.png')
        print(json.dumps({'sw': reg, 'controlled_after_reload': ctl, 'cache': cache, 'manifest_display': man['display'], 'offline_reload': off, 'errors': errs}, indent=1))
        await b.close()
asyncio.run(main())
