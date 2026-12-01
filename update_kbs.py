import asyncio
import re
import sys
from playwright.async_api import async_playwright

TARGET_KBS = "https://www.bosstv.top/kor/kbs-world"
TARGET_TV2 = "https://www.mana2.my/channel/tv2"
TARGET_ALHIJRAH = "https://www.mana2.my/channel/tv-alhijrah"
TARGET_RCTI = "https://www.rctiplus.com/tv/rcti"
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
    print(f"[*] Mencari stream KBS World di {TARGET_KBS}...")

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
                print(f"    [Dikesan KBS]: {url}")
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
            print(f"    [Amaran KBS]: {e}")

        await browser.close()

    valid_urls = [u for u in captured_urls if "kbs" in u.lower() or "world" in u.lower() or "m3u8" in u.lower()]
    return valid_urls[-1] if valid_urls else (captured_urls[-1] if captured_urls else None)


# ---------------------------------------------------------
# 2. SNIFFER MANA2.MY (TV2 & TV ALHIJRAH - FORCE 1080P)
# ---------------------------------------------------------
async def sniff_mana2(target_url, channel_name):
    captured_urls = []
    print(f"[*] Mencari stream {channel_name} di {target_url}...")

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
            if ".m3u8" in url and "blob:" not in url and "ads" not in url.lower():
                print(f"    [Dikesan {channel_name}]: {url}")
                captured_urls.append(url)

        page.on("response", handle_response)

        try:
            await page.goto(target_url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(6000)

            for frame in page.frames:
                try:
                    await frame.click("video, .vjs-big-play-button, #player, button", timeout=2000)
                except Exception:
                    pass

            await page.wait_for_timeout(8000)
        except Exception as e:
            print(f"    [Amaran {channel_name}]: {e}")

        await browser.close()

    if not captured_urls:
        return None

    chunk_urls = [u for u in captured_urls if "chunk" in u.lower()]
    raw_url = chunk_urls[-1] if chunk_urls else captured_urls[-1]

    url_1080p = (
        raw_url.replace("_720p", "_1080p")
               .replace("_480p", "_1080p")
               .replace("_360p", "_1080p")
    )
    return url_1080p


# ---------------------------------------------------------
# 3. SNIFFER RCTI+ (INDONESIA)
# ---------------------------------------------------------
async def sniff_rcti():
    captured_urls = []
    print(f"[*] Mencari stream RCTI di {TARGET_RCTI}...")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent=HEADERS["User-Agent"],
            viewport={"width": 1920, "height": 1080},
            locale="id-ID",
            timezone_id="Asia/Jakarta"
        )
        await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = await context.new_page()

        async def handle_response(response):
            url = response.url
            if ".m3u8" in url and "blob:" not in url and "ads" not in url.lower():
                print(f"    [Dikesan RCTI]: {url}")
                captured_urls.append(url)

        page.on("response", handle_response)

        try:
            await page.goto(TARGET_RCTI, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(6000)

            for frame in page.frames:
                try:
                    await frame.click("video, .vjs-big-play-button, #player, .jw-icon-playback", timeout=2000)
                except Exception:
                    pass

            await page.wait_for_timeout(8000)
        except Exception as e:
            print(f"    [Amaran RCTI]: {e}")

        await browser.close()

    if not captured_urls:
        return None

    # Utamakan pautan rcti-linier / hdnts token jika ada
    rcti_urls = [u for u in captured_urls if "rcti" in u.lower() or "hdnts=" in u.lower()]
    return rcti_urls[-1] if rcti_urls else captured_urls[-1]


# ---------------------------------------------------------
# 4. ENGINE POTONG & GANTI BLOK M3U (KALIS RALAT)
# ---------------------------------------------------------
def replace_channel_block(m3u_text, tvg_id, new_block_text):
    pattern = rf'(#EXTINF:-1[^\n]*tvg-id="{re.escape(tvg_id)}"[^\n]*\n)'
    match = re.search(pattern, m3u_text, flags=re.IGNORECASE)
    
    if not match:
        return m3u_text, False

    start_pos = match.start()
    next_extinf = re.search(r'\n#EXTINF:-1', m3u_text[match.end():], flags=re.IGNORECASE)
    
    if next_extinf:
        end_pos = match.end() + next_extinf.start() + 1
    else:
        end_pos = len(m3u_text)

    updated_text = m3u_text[:start_pos] + new_block_text + m3u_text[end_pos:]
    return updated_text, True


# ---------------------------------------------------------
# 5. EKSEKUSI UTAMA
# ---------------------------------------------------------
async def main():
    new_kbs_url = await sniff_kbs()
    new_tv2_url = await sniff_mana2(TARGET_TV2, "TV2")
    new_alhijrah_url = await sniff_mana2(TARGET_ALHIJRAH, "TV Alhijrah")
    new_rcti_url = await sniff_rcti()

    try:
        with open(MASTER_M3U, "r", encoding="utf-8") as f:
            content = f.read()

        updated = False

        # --- UPDATE TV2.MY ---
        if new_tv2_url:
            new_tv2_block = (
                '#EXTINF:-1 group-title="Malaysia" tvg-id="TV2.my" tvg-name="TV2" tvg-logo="https://i.imgur.com/LGEdeyJ.png",102. TV2 (1080p)\n'
                '#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n'
                '#EXTVLCOPT:http-referrer=https://www.mana2.my/\n'
                f'{new_tv2_url}|User-Agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)&Referer=https://www.mana2.my/\n\n'
            )
            content, success = replace_channel_block(content, "TV2.my", new_tv2_block)
            if success:
                print(f"[SUKSES] TV2.my dikemas kini -> {new_tv2_url}")
                updated = True
        else:
            print("[AMARAN] TV2 URL baharu tidak ditangkap.")

        # --- UPDATE TVALHIJRAH.MY ---
        if new_alhijrah_url:
            new_alhijrah_block = (
                '#EXTINF:-1 group-title="Malaysia" tvg-id="TVAlhijrah.my" tvg-name="TV Alhijrah" tvg-logo="https://github.com/MIFNtechnology/siaranMy/raw/main/logo/TvAlhijrah.png",114. TV Alhijrah (1080p)\n'
                '#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n'
                '#EXTVLCOPT:http-referrer=https://www.mana2.my/\n'
                f'{new_alhijrah_url}|User-Agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)&Referer=https://www.mana2.my/\n\n'
            )
            content, success = replace_channel_block(content, "TVAlhijrah.my", new_alhijrah_block)
            if success:
                print(f"[SUKSES] TVAlhijrah.my dikemas kini -> {new_alhijrah_url}")
                updated = True
        else:
            print("[AMARAN] TV Alhijrah URL baharu tidak ditangkap.")

        # --- UPDATE KBSWORLD.KR ---
        if new_kbs_url:
            new_kbs_block = (
                '#EXTINF:-1 group-title="Korea" tvg-id="KBSWorld.kr" tvg-name="KBS World" tvg-logo="https://i.imgur.com/kk2MdNC.png",392. KBS World\n'
                '#EXTVLCOPT:http-referrer=https://www.bosstv.top/\n'
                f'{new_kbs_url}\n\n'
            )
            content, success = replace_channel_block(content, "KBSWorld.kr", new_kbs_block)
            if success:
                print(f"[SUKSES] KBSWorld.kr dikemas kini -> {new_kbs_url}")
                updated = True
        else:
            print("[AMARAN] KBS World URL baharu tidak ditangkap.")

        # --- UPDATE RCTI.ID ---
        if new_rcti_url:
            new_rcti_block = (
                '#EXTINF:-1 group-title="Indonesia" tvg-id="RCTI.id" tvg-name="RCTI" tvg-logo="https://upload.wikimedia.org/wikipedia/commons/thumb/b/b3/RCTI_2015_logo.svg/512px-RCTI_2015_logo.svg.png",605. RCTI\n'
                '#EXTVLCOPT:http-user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)\n'
                '#EXTVLCOPT:http-referrer=https://www.rctiplus.com/\n'
                f'{new_rcti_url}|User-Agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)&Referer=https://www.rctiplus.com/\n\n'
            )
            content, success = replace_channel_block(content, "RCTI.id", new_rcti_block)
            if success:
                print(f"[SUKSES] RCTI.id dikemas kini -> {new_rcti_url}")
                updated = True
        else:
            print("[AMARAN] RCTI URL baharu tidak ditangkap.")

        # --- SIMPAN FAIL ---
        if updated:
            with open(MASTER_M3U, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"\n[SELESAI] Fail {MASTER_M3U} berjaya dikemas kini!")
        else:
            print("\nTiada perubahan dilakukan pada fail M3U.")

    except Exception as e:
        print(f"Ralat menulis fail M3U: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
