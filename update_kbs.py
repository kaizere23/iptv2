import asyncio
import re
import sys
from playwright.async_api import async_playwright

TARGET_KBS = "https://www.bosstv.top/kor/kbs-world"
TARGET_TV2 = "https://www.mana2.my/channel/tv2"
TARGET_ALHIJRAH = "https://www.mana2.my/channel/tv-alhijrah"
MASTER_M3U = "myplaylist latest.m3u"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    )
}

# ---------------------------------------------------------
# 1. SNIFFER KBS WORLD
# ---------------------------------------------------------
async def sniff_kbs():
    captured_urls = []
    print(f"Mencari pautan stream KBS World di {TARGET_KBS}...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(user_agent=HEADERS["User-Agent"], viewport={"width": 1920, "height": 1080})
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = await context.new_page()

        async def handle_response(response):
            url = response.url
            if ".m3u8" in url and "blob:" not in url:
                print(f"[Dikesan KBS]: {url}")
                captured_urls.append(url)

        page.on("response", handle_response)

        try:
            await page.goto(TARGET_KBS, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(5000)

            for frame in page.frames:
                try:
                    await frame.click("video, .play-button, #player", timeout=2000)
                except Exception:
                    pass

            await page.wait_for_timeout(8000)
        except Exception as e:
            print(f"Amaran KBS World: {e}")

        await browser.close()

    valid_urls = [u for u in captured_urls if "kbs" in u.lower() or "world" in u.lower() or "m3u8" in u.lower()]
    return valid_urls[-1] if valid_urls else (captured_urls[-1] if captured_urls else None)


# ---------------------------------------------------------
# 2. SNIFFER MANA2.MY (TV2 & TV ALHIJRAH - 1080P)
# ---------------------------------------------------------
async def sniff_mana2(target_url, channel_name, keywords):
    captured_urls = []
    print(f"Mencari pautan stream {channel_name} (1080p) di {target_url}...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(user_agent=HEADERS["User-Agent"], viewport={"width": 1920, "height": 1080})
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = await context.new_page()

        async def handle_response(response):
            url = response.url
            if ".m3u8" in url and "blob:" not in url:
                print(f"[Dikesan {channel_name}]: {url}")
                captured_urls.append(url)

        page.on("response", handle_response)

        try:
            await page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(5000)

            for frame in page.frames:
                try:
                    await frame.click("video, .vjs-big-play-button, #player", timeout=2000)
                except Exception:
                    pass

            await page.wait_for_timeout(8000)
        except Exception as e:
            print(f"Amaran {channel_name}: {e}")

        await browser.close()

    valid_urls = [u for u in captured_urls if any(k in u.lower() for k in keywords)]
    if not valid_urls:
        return None

    raw_url = valid_urls[-1]

    # Force tukar kepada resolusi 1080p
    url_1080p = (
        raw_url.replace("_720p", "_1080p")
               .replace("_480p", "_1080p")
               .replace("_360p", "_1080p")
    )
    return url_1080p


# ---------------------------------------------------------
# 3. KEMAS KINI M3U
# ---------------------------------------------------------
async def main():
    new_kbs_url = await sniff_kbs()
    new_tv2_url = await sniff_mana2(TARGET_TV2, "TV2", ["tv2", "tenbyte", "rtm", "chunk"])
    new_alhijrah_url = await sniff_mana2(TARGET_ALHIJRAH, "TV Alhijrah", ["alhijrah", "hijrah", "tenbyte", "chunk"])

    try:
        with open(MASTER_M3U, "r", encoding="utf-8") as f:
            content = f.read()

        updated = False

        # --- UPDATE TV2.MY ---
        if new_tv2_url:
            tv2_pattern = r'#EXTINF:-1[^\n]*tvg-id="TV2\.my"[^\n]*\n(?:#EXTVLCOPT:[^\n]*\n)*(?:https?://[^\s]+)?'
            new_tv2_block = (
                '#EXTINF:-1 group-title="Malaysia" tvg-id="TV2.my" tvg-name="TV2" tvg-logo="https://i.imgur.com/LGEdeyJ.png",102. TV2 (1080p)\n'
                '#EXTVLCOPT:http-referrer=https://www.mana2.my/\n'
                '#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n'
                f'{new_tv2_url}'
            )

            if re.search(r'tvg-id="TV2\.my"', content, flags=re.IGNORECASE):
                content = re.sub(tv2_pattern, new_tv2_block, content, count=1, flags=re.IGNORECASE)
                print(f"[SUKSES] TV2.my BERJAYA dikemas kini ke 1080p -> {new_tv2_url}")
                updated = True
            else:
                print('[AMARAN] Tag tvg-id="TV2.my" tidak dijumpai dalam M3U.')
        else:
            print("[AMARAN] TV2 URL baharu tidak ditangkap dari mana2.my.")

        # --- UPDATE TVALHIJRAH.MY ---
        if new_alhijrah_url:
            alhijrah_pattern = r'#EXTINF:-1[^\n]*tvg-id="TVAlhijrah\.my"[^\n]*\n(?:#EXTVLCOPT:[^\n]*\n)*(?:https?://[^\s]+)?'
            new_alhijrah_block = (
                '#EXTINF:-1 group-title="Malaysia" tvg-id="TVAlhijrah.my" tvg-name="TV Alhijrah" tvg-logo="https://github.com/MIFNtechnology/siaranMy/raw/main/logo/TvAlhijrah.png",114. TV Alhijrah (1080p)\n'
                '#EXTVLCOPT:http-referrer=https://www.mana2.my/\n'
                '#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n'
                f'{new_alhijrah_url}'
            )

            if re.search(r'tvg-id="TVAlhijrah\.my"', content, flags=re.IGNORECASE):
                content = re.sub(alhijrah_pattern, new_alhijrah_block, content, count=1, flags=re.IGNORECASE)
                print(f"[SUKSES] TVAlhijrah.my BERJAYA dikemas kini ke 1080p -> {new_alhijrah_url}")
                updated = True
            else:
                print('[AMARAN] Tag tvg-id="TVAlhijrah.my" tidak dijumpai dalam M3U.')
        else:
            print("[AMARAN] TV Alhijrah URL baharu tidak ditangkap dari mana2.my.")

        # --- UPDATE KBSWORLD.KR ---
        if new_kbs_url:
            kbs_pattern = r'#EXTINF:-1[^\n]*tvg-id="KBSWorld\.kr"[^\n]*\n(?:#EXTVLCOPT:[^\n]*\n)*(?:https?://[^\s]+)?'
            new_kbs_block = (
                '#EXTINF:-1 group-title="Korea" tvg-id="KBSWorld.kr" tvg-name="KBS World" tvg-logo="https://i.imgur.com/kk2MdNC.png",392. KBS World\n'
                '#EXTVLCOPT:http-referrer=https://www.bosstv.top/\n'
                f'{new_kbs_url}'
            )

            if re.search(r'tvg-id="KBSWorld\.kr"', content, flags=re.IGNORECASE):
                content = re.sub(kbs_pattern, new_kbs_block, content, count=1, flags=re.IGNORECASE)
                print(f"[SUKSES] KBSWorld.kr BERJAYA dikemas kini -> {new_kbs_url}")
                updated = True
            else:
                print('[AMARAN] Tag tvg-id="KBSWorld.kr" tidak dijumpai dalam M3U.')
        else:
            print("[AMARAN] KBS World URL baharu tidak ditangkap.")

        # --- SIMPAN FAIL ---
        if updated:
            with open(MASTER_M3U, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"\nFail {MASTER_M3U} BERJAYA dikemas kini!")
        else:
            print("\nTiada perubahan dilakukan pada fail M3U.")

    except Exception as e:
        print(f"Ralat menulis fail M3U: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
