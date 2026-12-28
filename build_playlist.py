#!/usr/bin/env python3
"""
Sports IPTV playlist builder.
Fetches candidate streams, validates them, writes sports.m3u.
Runs in GitHub Actions on schedule.
"""

import re
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

OUTPUT_FILE = "sports.m3u"
TIMEOUT = 8
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# كل مجموعة: (اسم القناة, المجموعة, الرابط, نوع)
# نوع: "hls" = عادي, "drm" = ClearKey (لا يفحص بالـ HEAD)
CANDIDATES = [
    # ============ beIN SPORTS ============
    ("beIN Sports 1", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_1_fhd/index.m3u8", "hls"),
    ("beIN Sports 3", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_3_fhd/index.m3u8", "hls"),
    ("beIN Sports 4", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_4_fhd/index.m3u8", "hls"),
    ("beIN Sports 5", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_5_fhd/index.m3u8", "hls"),
    ("beIN Sports 6", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_6_fhd/index.m3u8", "hls"),
    ("beIN Sports 7", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_7_fhd/index.m3u8", "hls"),
    ("beIN Sports 8", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sport_8_fhd/index.m3u8", "hls"),
    ("beIN Sports News", "BEIN SPORTS", "http://edge01.cdn.omxx.net/live/ar/qa/bein/bein_sports_news/index.m3u8", "hls"),

    ("beIN Sports 1 (BDIX)", "BEIN SPORTS", "http://27.124.71.27/beIN_Sports_1/index.m3u8", "hls"),
    ("beIN Sports 2 (BDIX)", "BEIN SPORTS", "http://27.124.71.27/beIN_Sports_2/index.m3u8", "hls"),
    ("beIN Sports 3 (BDIX)", "BEIN SPORTS", "http://27.124.71.27/beIN_Sports_3/index.m3u8", "hls"),
    ("beIN Sports 4 (BDIX)", "BEIN SPORTS", "http://foxbleu-cdn.com/live/e8:aa:cb:c4:bf:92/aMzpeeG/78381.ts", "hls"),
    ("beIN Sports 5 (BDIX)", "BEIN SPORTS", "http://foxbleu-cdn.com/live/e8:aa:cb:c4:bf:92/aMzpeeG/78382.ts", "hls"),
    ("beIN Sports 6 (BDIX)", "BEIN SPORTS", "http://s.only4.tv/5593/index.m3u8", "hls"),

    ("beIN Sports 1 MENA", "BEIN SPORTS", "http://86.192.195.47:9034/stream/1/index.m3u8", "hls"),
    ("beIN Sports 1 Adab", "BEIN SPORTS", "https://cp11.adabmedia.com/hls2/bein1.m3u8", "hls"),

    # ============ beIN SPORTS -- ClearKey DRM ============
    ("beIN Sports 2 [DRM]", "BEIN SPORTS DRM", "https://dcqkiaqc3sngm.cloudfront.net/CH4/masterCH4.mpd", "drm",
     "clearkey", "https://ck-dash-mpd.astradamy.com/sooka/bein-2/"),

    ("beIN English 2 [DRM]", "BEIN SPORTS DRM",
     "https://dash-ott.bia-cf.live.pv-cdn.net/pdx-nitro/live/clients/dash/enc/8m8cd46i1t/out/v1/83985c68e4174e90a58a1f2c024be4c9/cenc.mpd",
     "drm", "clearkey",
     "0b42be2664d7e811d04f3e504e0924c5:ae24090123b8c72ac5404dc152847cb8"),

    ("beIN English 3 [DRM]", "BEIN SPORTS DRM",
     "https://dash-ott.bia-cf.live.pv-cdn.net/pdx-nitro/live/clients/dash/enc/q4u5nwaogz/out/v1/18de6d3e65934f3a8de4358e69eab86c/cenc.mpd",
     "drm", "clearkey",
     "7995c724a13748ed970840a8ab5bb9b3:67bdaf1e2175b9ff682fcdf0e2354b1e"),

    ("beIN Sports 1 FHD [DRM]", "BEIN SPORTS DRM",
     "http://tvking.xyz:8080/live/erny7/kng243/8414.m3u8",
     "drm", "clearkey",
     "323148d9bf4d481fbbc8067bc227960c:5f4c296e4c543b2c750ba48c2302cec4"),

    ("beIN Sports 2 FHD [DRM]", "BEIN SPORTS DRM",
     "http://tvking.xyz:8080/live/erny7/kng243/20773.m3u8",
     "drm", "clearkey",
     "9b9f474f9bd54708809e3a37306d4832:25bb473ed8915a04ee5e755b40c92508"),

    ("beIN Sports 3 FHD [DRM]", "BEIN SPORTS DRM",
     "http://tvking.xyz:8080/live/erny7/kng243/8413.m3u8",
     "drm", "clearkey",
     "124ee769c9914114863c46b9c452a56c:401d3f2fb9e6a5954683fa51d5479041"),

    # ============ SSC SPORTS ============
    ("SSC Sports 1", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6816", "hls"),
    ("SSC Sports 1 HD", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6818", "hls"),
    ("SSC Sports 2 HD", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6819", "hls"),
    ("SSC Sports 3 HD", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6820", "hls"),
    ("SSC Sports 4 HD", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6821", "hls"),
    ("SSC Sports 5 HD", "SSC SPORTS", "http://ktm42.xyz:2052/novavod/9P8hsaX5tT/6822", "hls"),

    ("SSC Sports 1 (StarShare)", "SSC SPORTS", "http://starshare.live:8080/live/4839858492/3729488393/36251.m3u8", "hls"),
    ("SSC Sports 2 (StarShare)", "SSC SPORTS", "http://starshare.live:8080/live/4839858492/3729488393/36252.m3u8", "hls"),
    ("SSC Sports 3 (StarShare)", "SSC SPORTS", "http://starshare.live:8080/live/4839858492/3729488393/36253.m3u8", "hls"),
    ("SSC Sports 4 (StarShare)", "SSC SPORTS", "http://starshare.live:8080/live/4839858492/3729488393/36254.m3u8", "hls"),
    ("SSC Sports 5 (StarShare)", "SSC SPORTS", "http://starshare.live:8080/live/4839858492/3729488393/36255.m3u8", "hls"),

    # ============ AL KASS ============
    ("Al Kass Sports 1", "AL KASS", "http://www.elahmad.com/tv/m3u8/alkass.m3u8?id=alkass1", "hls"),
    ("Al Kass Sports 2", "AL KASS", "http://www.elahmad.com/tv/m3u8/alkass.m3u8?id=alkass2", "hls"),
    ("Al Kass Sports 3", "AL KASS", "http://www.elahmad.com/tv/m3u8/alkass.m3u8?id=alkass3", "hls"),
    ("Al Kass Sports 4", "AL KASS", "http://www.elahmad.com/tv/m3u8/alkass.m3u8?id=alkass4", "hls"),
    ("Al Kass Sports 5", "AL KASS", "http://www.elahmad.com/tv/m3u8/alkass.m3u8?id=alkass5", "hls"),

    ("Al Kass Five 1080p", "AL KASS", "https://liveakgr.alkassdigital.net/hls/live/2097037/Alkass5nnha/master.m3u8", "hls"),
    ("Al Kass Six 1080p", "AL KASS", "https://liveakgr.alkassdigital.net/hls/live/2097037/Alkass6buzat/master.m3u8", "hls"),
    ("Al Kass SHOOF 1080p", "AL KASS", "https://liveakgr.alkassdigital.net/hls/live/2097037/Alkass6Shoof1/master.m3u8", "hls"),

    # ============ ALWAN ============
    ("Alwan Sport 2", "ALWAN SPORTS", "https://andam.uk/ytlive/alwansport/index.m3u8", "hls"),
    ("Alwan Sport TV", "ALWAN SPORTS", "http://72321912.vipma.site:80/live/Q23U45Y4/24558261/1275547.m3u8", "hls"),

    # ============ THMANYAH ============
    ("Thmanyah 1", "THMANYAH", "http://primetv.cc.cd/thmanyahfhd11/tracks-v1a1/mono.tbin.m3u8", "hls"),
]


def check_stream(url, timeout=TIMEOUT):
    """
    يفحص الرابط: لازم يرجع 200 وبداية المحتوى تدل على بث صالح.
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return False
            head = resp.read(512).decode("utf-8", errors="ignore")
            if "#EXTM3U" in head or "#EXT-X-" in head:
                return True
            # روابط .ts: مش لازم تبدأ بـ #EXTM3U، يكفي وجود بايتات
            if len(head) > 16:
                return True
            return False
    except Exception:
        return False


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "#EXTM3U",
        f"# التحديث التلقائي: {now}",
        "# مصدر: GitHub Actions -- sports-iptv",
        "",
    ]

    alive = 0
    dead = 0

    for item in CANDIDATES:
        name = item[0]
        group = item[1]
        url = item[2]
        kind = item[3]

        if kind == "drm":
            license_type = item[4]
            license_key = item[5]
            lines.append(f'#EXTINF:-1 group-title="{group}",{name}')
            lines.append(f'#KODIPROP:inputstream=inputstream.adaptive')
            lines.append(f'#KODIPROP:inputstream.adaptive.license_type={license_type}')
            lines.append(f'#KODIPROP:inputstream.adaptive.license_key={license_key}')
            lines.append(url)
            lines.append("")
            alive += 1
        else:
            ok = check_stream(url)
            if ok:
                lines.append(f'#EXTINF:-1 group-title="{group}",{name}')
                lines.append(url)
                lines.append("")
                alive += 1
            else:
                dead += 1

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[+] playlist written: {OUTPUT_FILE}")
    print(f"[+] alive channels: {alive}")
    print(f"[+] dead channels skipped: {dead}")

    if alive == 0:
        print("[!] no alive channels -- exiting nonzero")
        sys.exit(1)


if __name__ == "__main__":
    main()
