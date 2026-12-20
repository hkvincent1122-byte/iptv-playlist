#!/usr/bin/env python3
"""Complete playlist: HK/Macau/Taiwan (curated) + CCTV + provincial
satellite + provincial local channels. Probe, fastest alive line first,
keep backup lines, never drop a channel on a failed probe."""
import concurrent.futures as cf
import collections, datetime, json, pathlib, re, time, urllib.request

BASE = pathlib.Path(__file__).parent
import os
OUT = BASE / os.environ.get("PLAYLIST_OUT", "playlist.m3u")
SOURCES={"candidates/guovin.m3u":"https://raw.githubusercontent.com/Guovin/iptv-api/gd/output/result.m3u","candidates/guovin_ipv4.m3u":"https://raw.githubusercontent.com/Guovin/iptv-api/gd/output/ipv4/result.m3u","candidates/suxuang.m3u":"https://raw.githubusercontent.com/suxuang/myIPTV/refs/heads/main/ipv4.m3u"}
(BASE/"candidates").mkdir(exist_ok=True)
for _f,_u in SOURCES.items():
    _req=urllib.request.Request(_u,headers={"User-Agent":"Mozilla/5.0"})
    (BASE/_f).write_bytes(urllib.request.urlopen(_req,timeout=60).read())
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/144.0 Safari/537.36"}

SATELLITE = ["湖南卫视","浙江卫视","江苏卫视","北京卫视","东方卫视","广东卫视","深圳卫视",
 "安徽卫视","山东卫视","四川卫视","河南卫视","湖北卫视","江西卫视","辽宁卫视","黑龙江卫视",
 "天津卫视","重庆卫视","广西卫视","贵州卫视","云南卫视","陕西卫视","河北卫视","山西卫视",
 "吉林卫视","甘肃卫视","青海卫视","宁夏卫视","内蒙古卫视","新疆卫视","西藏卫视","海南卫视",
 "东南卫视","厦门卫视","延边卫视","康巴卫视","兵团卫视","大湾区卫视","海峡卫视","福建海峡卫视"]
PROV_ORDER = ["北京","天津","上海","重庆","河北","山西","辽宁","吉林","黑龙江","江苏","浙江",
 "安徽","福建","江西","山东","河南","湖北","湖南","广东","广西","海南","四川","贵州","云南",
 "陕西","甘肃","青海","宁夏","新疆","内蒙古","西藏","其他"]
EXCLUDE_NAME = ["4K","8K","春晚","付费","CHC","更新时间","咪咕","NewTV","埋堆堆","虎牙","斗鱼","IHOT","APTV专享","CCTV-风云","CCTV-第一剧场","CCTV-怀旧剧场","CCTV-世界地理","CCTV-兵器科技","CCTV-女性时尚","CCTV-文化精品","CCTV-电视指南","CCTV-央视","CCTV-卫生健康","CCTV+","熊猫直播","直播中国","中国交通"]
EXCLUDE_GROUP = ["体育频道","电影频道","动画频道","音乐频道","游戏频道","经典剧场","央视付费","港·澳·台",
 "数字频道","电视剧频道","国际频道","备用频道","春晚","点播","4K频道","移动IPTV","咪咕","NewTV",
 "埋堆堆","虎牙","斗鱼","IHOT","APTV","央视高清","港澳"]

def parse(path):
    entries, cur = [], None
    for raw in (BASE / path).read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', line)
            cur = {"extinf": line, "group": m.group(1) if m else "",
                   "name": line.rsplit(",", 1)[-1].strip(), "opts": []}
        elif cur is not None and line.startswith("#EXTVLCOPT"):
            cur["opts"].append(line)
        elif cur is not None and line and not line.startswith("#"):
            cur["url"] = line; entries.append(cur); cur = None
    return entries

def norm(name):
    n = name.strip().replace(" ", "")
    n = re.sub(r"(高清|HD|标清|SD)$", "", n)
    n = re.sub(r"^CCTV-?(\d+)(综合|财经|综艺|中文国际|体育|电影|国防军事|电视剧|纪录|科教|戏曲|社会与法|新闻|少儿|音乐|奥林匹克|农业农村)?$",
               r"CCTV-\1", n)
    n = n.replace("CCTV5+", "CCTV-5+").replace("CCTV-5+体育赛事", "CCTV-5+")
    return n

def classify(e, source):
    name, g = norm(e["name"]), e["group"]
    if any(x in e["name"] for x in EXCLUDE_NAME):
        return None
    if source == "curated":
        if g in ("香港频道", "澳门频道", "台湾频道"):
            return e["name"], g
        if g == "中国大陆·央视":
            return name, "中国大陆·央视"
        if name in SATELLITE:
            return name, "中国大陆·卫视"
        return None  # English-name locals superseded by Guovin local groups
    if any(x in g for x in EXCLUDE_GROUP):
        return None
    if name.startswith(("CCTV", "CGTN")) or name.startswith(("中国教育", "中国气象")):
        return name, "中国大陆·央视"
    if name in SATELLITE:
        return name, "中国大陆·卫视"
    m = re.search(r"☘️(.+?)频道", g)
    if m:
        return name, f"地方·{m.group(1)}"
    if g == "地方频道":
        return name, "地方·其他"
    if "卫视" in g:
        return name, "中国大陆·卫视"
    if "央视" in g:
        return name, "中国大陆·央视"
    return None

pool, seen, per = [], set(), collections.Counter()
for path, source in [("candidates.m3u8", "curated"),
                     ("candidates/guovin.m3u", "guovin"),
                     ("candidates/guovin_ipv4.m3u", "guovin"),
                     ("candidates/suxuang.m3u", "suxuang")]:
    for e in parse(path):
        url = e["url"]
        if not url.startswith(("http://", "https://")) or "[" in url.split("/")[2]:
            continue
        if "youtube.com" in url or "127.0.0.1" in url or "seb.sason.top" in url or "wanfudaluye" in url or url in seen:
            continue
        c = classify(e, source)
        if not c:
            continue
        name, group = c
        if per[(group, name)] >= 4:
            continue
        seen.add(url); per[(group, name)] += 1
        e.update(display=name, out_group=group)
        pool.append(e)
print("candidate lines:", len(pool),
      "channels:", len({(e['out_group'], e['display']) for e in pool}))

def probe(e, retry=True):
    """Return (alive, seconds, hard_dead). Hard-dead = 404/410, DNS failure,
    connection refused, or 200 but not a stream playlist. Timeouts and
    403-style blocks are uncertain (often geo-restriction), kept as fallback."""
    import socket, urllib.error
    t0 = time.time()
    try:
        req = urllib.request.Request(e["url"], headers=UA)
        with urllib.request.urlopen(req, timeout=8) as r:
            head = r.read(1024)
            if b"#EXTM3U" in head or head[:1] == b"\x47" or head[:3] == b"FLV":
                return True, round(time.time() - t0, 2), False
            return False, round(time.time() - t0, 2), True
    except urllib.error.HTTPError as ex:
        if ex.code in (404, 410):
            return False, round(time.time() - t0, 2), True
        if retry and not e["out_group"].startswith("地方"):
            return probe(e, retry=False)
        return False, round(time.time() - t0, 2), False
    except (socket.gaierror, ConnectionRefusedError):
        return False, round(time.time() - t0, 2), True
    except Exception:
        if retry and not e["out_group"].startswith("地方"):
            return probe(e, retry=False)
        return False, round(time.time() - t0, 2), False

if os.environ.get("SKIP_PROBE"):
    for e in pool: e["ok"], e["dt"], e["dead"] = False, 9.99, False
else:
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        for e, (ok, dt, dead) in zip(pool, ex.map(probe, pool)):
            e["ok"], e["dt"], e["dead"] = ok, dt, dead

by_chan = collections.defaultdict(list)
for e in pool:
    by_chan[(e["out_group"], e["display"])].append(e)
kept = []
for (group, name), cands in by_chan.items():
    cands = [e for e in cands if not e.get("dead")]
    cands.sort(key=lambda e: (not e["ok"], e["dt"]))
    cap = 3 if name.startswith("TVB Plus") else 2
    kept += cands[:cap]

def group_label(g):
    head={"香港频道":"01·香港频道","澳门频道":"02·澳门频道","台湾频道":"03·台湾频道",
          "中国大陆·央视":"04·央视","中国大陆·卫视":"05·各省卫视"}
    if g in head: return head[g]
    if g.startswith("地方·"):
        prov=g[3:]; idx=PROV_ORDER.index(prov) if prov in PROV_ORDER else 99
        return f"{6+idx:02d}·地方·{prov}"
    return g
def group_key(g):
    head = ["香港频道", "澳门频道", "台湾频道", "中国大陆·央视", "中国大陆·卫视"]
    if g in head:
        return (head.index(g), "")
    prov = g.replace("地方·", "")
    return (5, PROV_ORDER.index(prov) if prov in PROV_ORDER else 99)
def chan_key(e):
    g, n = e["out_group"], e["display"]
    if g == "中国大陆·央视":
        m = re.match(r"CCTV-(\d+)(\+)?", n)
        return (int(m.group(1)), 1 if m.group(2) else 0, n) if m else (99, 0, n)
    if g == "中国大陆·卫视":
        return (SATELLITE.index(n) if n in SATELLITE else 99, n)
    if g == "香港频道" and n.startswith("TVB Plus"):
        return (-1, n)
    return (0, n)
kept.sort(key=lambda e: (group_key(e["out_group"]), chan_key(e), not e["ok"], e["dt"]))

now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
counts = collections.Counter(e["out_group"] for e in kept)
chans = collections.Counter()
for g, n in {(e["out_group"], e["display"]) for e in kept}:
    chans[g] += 1
lines = ['#EXTM3U x-tvg-url="https://laobaiepg.laobaitv.net/guide.xml.gz"',
         f"# 大陆+港澳台完整版（{now} 整理测活）：央视+各省卫视+各省地方台+香港/澳门/台湾",
         "# 香港六合彩开奖直播：无綫 TVB Plus（82台），逢周二/四/六 21:30，位于香港组首位",
         "# 来源（GitHub 公开仓库）：ANOKO1122/iptv-zb-zy、sammy0101/hk-iptv-auto、Titancar98/hk-iptv、Guovin/iptv-api、suxuang/myIPTV",
         "# 同一频道多条为备用线路（能连通的排前面）；静态文件会随源站变化失效，长期请用订阅链接自动更新",
         ""]
for e in kept:
    ext = re.sub(r'group-title="[^"]*"', f'group-title="{group_label(e["out_group"])}"', e["extinf"])
    if "group-title=" not in ext:
        ext = ext.rsplit(",", 1)[0] + f' group-title="{e["out_group"]}",' + e["display"]
    else:
        ext = ext.rsplit(",", 1)[0] + "," + e["display"]
    ext = re.sub(r'tvg-name="[^"]*"', f'tvg-name="{e["display"]}"', ext)
    lines.append(ext); lines += e["opts"]; lines.append(e["url"])
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
# Fast-zapping variant: only confirmed-alive lines, fastest per channel,
# low network cache. Uncertain (geo-blocked from prober) lines excluded.
fast_by = {}
for e in kept:
    if not e["ok"]:
        continue
    k = (e["out_group"], e["display"])
    if k not in fast_by or e["dt"] < fast_by[k]["dt"]:
        fast_by[k] = e
fast_lines = ['#EXTM3U x-tvg-url="https://laobaiepg.laobaitv.net/guide.xml.gz"',
              "# 快速换台版：只保留实测能播且响应最快的线路，每台1条，带低缓存设置", ""]
for e in sorted(fast_by.values(),
                key=lambda e: (group_key(e["out_group"]), chan_key(e))):
    ext = re.sub(r'group-title="[^"]*"',
                 f'group-title="{group_label(e["out_group"])}"', e["extinf"])
    ext = ext.rsplit(",", 1)[0] + "," + e["display"]
    fast_lines += [ext, "#EXTVLCOPT:network-caching=500", e["url"]]
(BASE / "playlist_fast.m3u").write_text(
    "\n".join(fast_lines) + "\n", encoding="utf-8")
print("fast channels:", len(fast_by))
report = {"time": now, "lines": len(kept),
          "channels": sum(chans.values()),
          "alive_lines": sum(e["ok"] for e in kept),
          "groups": {g: {"channels": chans[g], "lines": counts[g]}
                     for g in sorted(counts, key=group_key)},
          "satellite_missing": [s for s in SATELLITE[:33]
                                if ("中国大陆·卫视", s) not in by_chan],
          "tvb_plus": [(e["url"], e["ok"], e["dt"]) for e in kept
                       if e["display"].startswith("TVB Plus")]}
(BASE / "complete_report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1))
