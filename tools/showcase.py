import asyncio
from playwright.async_api import async_playwright
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
B = 'http://127.0.0.1:8765/app/index.html'
async def shot(b, q, name, wait, tap=None, tapwait=0.5, w=390, h=844):
    pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(B + q); await pg.wait_for_timeout(int(wait * 1000))
    if tap:
        await pg.mouse.click(*tap); await pg.wait_for_timeout(int(tapwait * 1000))
    await pg.screenshot(path=f'shots/{name}.png'); print(name, errs); await pg.close()
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome', headless=True, args=ARGS)
        await shot(b, '?theme=matrix', 'v1-matrix-drips', 14)
        await shot(b, '?theme=frost&msgsoon', 'v1-frost-message', 6)
        await shot(b, '?theme=blood', 'v1-blood-shockwave', 8, tap=(195, 300), tapwait=0.35)
        await shot(b, '?theme=ice&msgsoon', 'v1-ice', 4.5)
        await shot(b, '?theme=phantom', 'v1-phantom-desktop', 9, w=1366, h=768)
        await b.close()
asyncio.run(main())
