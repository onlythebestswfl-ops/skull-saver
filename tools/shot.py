import sys, asyncio
from playwright.async_api import async_playwright
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
async def main(url, out, w, h, wait):
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome', headless=True, args=ARGS)
        pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=float(sys.argv[6]) if len(sys.argv)>6 else 1)
        pg.on('console', lambda m: print('CONSOLE', m.type, m.text[:500]))
        pg.on('pageerror', lambda e: print('PAGEERROR', e))
        await pg.goto(url); await pg.wait_for_timeout(int(wait * 1000))
        await pg.screenshot(path=out)
        print('frames', await pg.evaluate('window.__ss && window.__ss.frames'))
        await b.close()
asyncio.run(main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])))
