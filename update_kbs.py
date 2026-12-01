import asyncio
import re
import sys
from playwright.async_api import async_playwright
from channels import CHANNELS, USER_AGENT

MASTER_M3U = "myplaylist latest.m3u"


async def sniff_stream(cfg):
    captured = []
    print(f"[*] Mencari stream {cfg['name']} di {cfg['url']}...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1920, "height": 1080},
            locale=cfg["locale"],
            timezone_id=cfg["timezone"],
        )
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = await context.new_page()

        def on_response(response):
            u = response.url
            if ".m3u8" in u and "blob:" not in u and "ads" not in u.lower():
                print(f"    [Dikesan {cfg['name']}]: {u}")
                captured.append(u)

        page.on("response", on_response)

        try:
            await page.goto(cfg["url"], wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(5000)
            for frame in page.frames:
                try:
                    await frame.click("video, .vjs-big-play-button, .play-button, #player, .jw-icon-playback, button", timeout=2000)
                except Exception:
                    pass
            await page.wait_for_timeout(8000)
        except Exception as e:
            print(f"    [Amaran {cfg['name']}]: {e}")

        await browser.close()

    if not captured:
        return None

    pool = [u for u in captured if any(k in u.lower() for k in cfg["keywords"])] if cfg["keywords"] else captured
    if not pool:
        pool = captured

    if cfg["prefer_chunk"]:
        chunks = [u for u in pool if "chunk" in u.lower()]
        url = chunks[-1] if chunks else pool[-1]
    else:
        url = pool[-1]

    if cfg["force_1080p"]:
        for q in ("_720p", "_480p", "_360p"):
            url = url.replace(q, "_1080p")

    return url


def build_block(cfg, stream_url):
    pipe = f"|User-Agent={USER_AGENT}&Referer={cfg['referrer']}" if cfg["use_pipe"] else ""
    return (
        f"{cfg['extinf']}\n"
        f"#EXTVLCOPT:http-user-agent={USER_AGENT}\n"
        f"#EXTVLCOPT:http-referrer={cfg['referrer']}\n"
        f"{stream_url}{pipe}\n\n"
    )


def replace_block(m3u_text, tvg_id, new_block):
    match = re.search(rf'(#EXTINF:-1[^\n]*tvg-id="{re.escape(tvg_id)}"[^\n]*\n)', m3u_text, flags=re.IGNORECASE)
    if not match:
        return m3u_text, False

    start = match.start()
    nxt = re.search(r"\n#EXTINF:-1", m3u_text[match.end():], flags=re.IGNORECASE)
    end = (match.end() + nxt.start() + 1) if nxt else len(m3u_text)
    return m3u_text[:start] + new_block + m3u_text[end:], True


async def main():
    try:
        with open(MASTER_M3U, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        print(f"Ralat membaca {MASTER_M3U}: {e}")
        sys.exit(1)

    updated = False

    for cfg in CHANNELS:
        stream_url = await sniff_stream(cfg)
        if not stream_url:
            print(f"[AMARAN] Tiada URL baharu untuk {cfg['name']}. Pautan lama dikekalkan.")
            continue

        block = build_block(cfg, stream_url)
        content, ok = replace_block(content, cfg["tvg_id"], block)
        if ok:
            print(f"[SUKSES] {cfg['tvg_id']} dikemas kini -> {stream_url}")
            updated = True
        else:
            print(f"[AMARAN] Tag tvg-id=\"{cfg['tvg_id']}\" tidak dijumpai.")

    if updated:
        with open(MASTER_M3U, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"\n[SELESAI] {MASTER_M3U} berjaya dikemas kini.")
    else:
        print("\nTiada perubahan dilakukan pada fail M3U.")


if __name__ == "__main__":
    asyncio.run(main())
