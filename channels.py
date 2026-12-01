USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

CHANNELS = [
    {
        "name": "TV2",
        "tvg_id": "TV2.my",
        "url": "https://www.mana2.my/channel/tv2",
        "referrer": "https://www.mana2.my/",
        "extinf": '#EXTINF:-1 group-title="Malaysia" tvg-id="TV2.my" tvg-name="TV2" tvg-logo="https://i.imgur.com/LGEdeyJ.png",102. TV2 (1080p)',
        "keywords": ["tv2", "tenbyte", "rtm", "chunk"],
        "prefer_chunk": True,
        "force_1080p": True,
        "use_pipe": True,
        "locale": "en-US",
        "timezone": "Asia/Kuala_Lumpur",
    },
    {
        "name": "TV Alhijrah",
        "tvg_id": "TVAlhijrah.my",
        "url": "https://www.mana2.my/channel/tv-alhijrah",
        "referrer": "https://www.mana2.my/",
        "extinf": '#EXTINF:-1 group-title="Malaysia" tvg-id="TVAlhijrah.my" tvg-name="TV Alhijrah" tvg-logo="https://github.com/MIFNtechnology/siaranMy/raw/main/logo/TvAlhijrah.png",114. TV Alhijrah (1080p)',
        "keywords": [],
        "prefer_chunk": True,
        "force_1080p": True,
        "use_pipe": True,
        "locale": "en-US",
        "timezone": "Asia/Kuala_Lumpur",
    },
    {
        "name": "KBS World",
        "tvg_id": "KBSWorld.kr",
        "url": "https://www.bosstv.top/kor/kbs-world",
        "referrer": "https://www.bosstv.top/",
        "extinf": '#EXTINF:-1 group-title="Korea" tvg-id="KBSWorld.kr" tvg-name="KBS World" tvg-logo="https://i.imgur.com/kk2MdNC.png",392. KBS World',
        "keywords": ["kbs", "world", "m3u8"],
        "prefer_chunk": False,
        "force_1080p": False,
        "use_pipe": False,
        "locale": "en-US",
        "timezone": "Asia/Kuala_Lumpur",
    },
    {
        "name": "RCTI",
        "tvg_id": "RCTI.id",
        "url": "https://www.rctiplus.com/tv/rcti",
        "referrer": "https://www.rctiplus.com/",
        "extinf": '#EXTINF:-1 group-title="Indonesia" tvg-id="RCTI.id" tvg-name="RCTI" tvg-logo="https://upload.wikimedia.org/wikipedia/commons/thumb/b/b3/RCTI_2015_logo.svg/512px-RCTI_2015_logo.svg.png",605. RCTI',
        "keywords": ["rcti", "hdnts="],
        "prefer_chunk": False,
        "force_1080p": False,
        "use_pipe": True,
        "locale": "id-ID",
        "timezone": "Asia/Jakarta",
    },

]
