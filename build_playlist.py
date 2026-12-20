#!/usr/bin/env python3
"""Merge public GitHub IPTV playlists into one curated M3U8:
mainland China + Hong Kong + Macau + Taiwan, TVB Plus (Mark Six) first."""
import re, collections, pathlib, os, urllib.request
SOURCES={"sammy_hk.m3u":"https://raw.githubusercontent.com/sammy0101/hk-iptv-auto/refs/heads/main/hk_live.m3u","anoko.m3u":"https://raw.githubusercontent.com/ANOKO1122/iptv-zb-zy/master/output/ipv4/result.m3u","titancar_full.m3u":"https://raw.githubusercontent.com/Titancar98/hk-iptv/main/playlist_full.m3u"}
for _f,_u in SOURCES.items():
    _req=urllib.request.Request(_u,headers={"User-Agent":"Mozilla/5.0"})
    (pathlib.Path(__file__).parent/_f).write_bytes(urllib.request.urlopen(_req,timeout=60).read())

BASE = pathlib.Path(__file__).parent
OUT = pathlib.Path(os.environ.get("PLAYLIST_OUT", pathlib.Path.home() / "workspace/your_files/大陆港澳台电视频道.m3u8"))
CAP = int(os.environ.get("PLAYLIST_CAP", "2"))

def parse(path, source):
    entries, cur = [], None
    for raw in (BASE / path).read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]*)"', line)
            name = line.rsplit(",", 1)[-1].strip()
            cur = {"extinf": line, "group": m.group(1) if m else "",
                   "name": name, "opts": [], "source": source}
        elif cur is not None and line.startswith("#EXTVLCOPT"):
            cur["opts"].append(line)
        elif cur is not None and line and not line.startswith("#"):
            cur["url"] = line
            entries.append(cur); cur = None
    return entries

all_entries = (parse("sammy_hk.m3u", "sammy0101/hk-iptv-auto")
               + parse("anoko.m3u", "ANOKO1122/iptv-zb-zy")
               + parse("titancar_full.m3u", "Titancar98/hk-iptv"))

# ---- rename / classify -------------------------------------------------
RENAME = {  # display name -> (new name, group or None to keep classified group)
 # Hong Kong (Titancar English names)
 "RTHK TV 31 (香港电台31)": ("港台电视31", "香港频道"),
 "RTHK TV 32": ("港台电视32", "香港频道"), "RTHK TV 33": ("港台电视33", "香港频道"),
 "RTHK TV 34": ("港台电视34", "香港频道"), "RTHK TV 35": ("港台电视35", "香港频道"),
 "Jade": ("翡翠台", "香港频道"), "TVB News Channel": ("无线新闻台", "香港频道"),
 "HOY Infotainment": ("HOY资讯台", "香港频道"),
 "Hong Kong International Business Channel": ("HOY国际财经台", "香港频道"),
 "Phoenix Chinese Channel": ("凤凰中文", "香港频道"),
 "Phoenix InfoNews Channel": ("凤凰资讯", "香港频道"),
 "TVB翡翠台": ("翡翠台", "香港频道"), "TVB明珠台": ("明珠台", "香港频道"),
 "TVB无线新闻": ("无线新闻台", "香港频道"), "无线新闻": ("无线新闻台", "香港频道"),
 "港台电视31": ("港台电视31", "香港频道"), "港台电视32": ("港台电视32", "香港频道"),
 "RTHK31": ("港台电视31", "香港频道"), "RTHK32": ("港台电视32", "香港频道"),
 "VIUTV": ("ViuTV", "香港频道"), "VIUTV1": ("ViuTV", "香港频道"),
 "凤凰中文高清": ("凤凰中文", "香港频道"), "凤凰资讯高清": ("凤凰资讯", "香港频道"),
 "凤凰香港高清": ("凤凰香港", "香港频道"), "凤凰卫视台": ("凤凰中文", "香港频道"),
 "凤凰资讯台": ("凤凰资讯", "香港频道"), "凤凰香港台": ("凤凰香港", "香港频道"),
 "J2": ("TVB Plus 82台（六合彩开奖直播）", "香港频道"),
 "TVB Plus": ("TVB Plus 82台（六合彩开奖直播）", "香港频道"),
 # Macau
 "Canal Macau": ("澳视葡文台", "澳门频道"), "Lotus TV": ("澳门莲花卫视", "澳门频道"),
 "TDM Entertainment": ("澳视综艺台", "澳门频道"), "TDM Information": ("澳视资讯台", "澳门频道"),
 "TDM Ou Mun": ("澳视澳门", "澳门频道"), "TDM Sports": ("澳视体育台", "澳门频道"),
 "TDM-Macau Satellite": ("澳视卫星", "澳门频道"),
 # Taiwan
 "CTS": ("华视", "台湾频道"), "CTS News": ("华视新闻", "台湾频道"),
 "CTi Variety": ("中天综合台", "台湾频道"), "DaAi 1": ("大爱一台", "台湾频道"),
 "DaAi 2": ("大爱二台", "台湾频道"), "Dali TV": ("大立电视台", "台湾频道"),
 "EBC News": ("东森新闻台", "台湾频道"), "EBC Financial News": ("东森财经新闻台", "台湾频道"),
 "FTV (Taiwan)": ("民视", "台湾频道"), "FTV One": ("民视第一台", "台湾频道"),
 "FTV Taiwan (民視台灣台)": ("民视台湾台", "台湾频道"),
 "Good TV (Taiwan)": ("好消息电视台", "台湾频道"), "Good 2": ("好消息2台", "台湾频道"),
 "Hakka TV": ("客家电视台", "台湾频道"), "Indigenous TV": ("原住民族电视台", "台湾频道"),
 "Taiwan Indigenous TV": ("原住民族电视台", "台湾频道"),
 "PTS 3": ("公视3台", "台湾频道"), "SET News": ("三立新闻台", "台湾频道"),
 "TTV (Taiwan)": ("台视", "台湾频道"), "TTV News": ("台视新闻台", "台湾频道"),
 "TVBS News": ("TVBS新闻台", "台湾频道"), "TVBS-Asia": ("TVBS亚洲台", "台湾频道"),
 "Beautiful Life TV": ("美丽人生电视台", "台湾频道"),
 # Mainland satellite / notable
 "Anhui TV": ("安徽卫视", None), "Beijing Satellite TV": ("北京卫视", None),
 "Beijing Satellite TV HD": ("北京卫视", None), "Bingtuan Satellite TV": ("兵团卫视", None),
 "Dragon TV International": ("东方卫视国际版", None),
 "Guangdong Satellite TV": ("广东卫视", None), "Guizhou TV": ("贵州卫视", None),
 "Hebei TV": ("河北卫视", None), "Heilongjiang TV": ("黑龙江卫视", None),
 "Hunan TV": ("湖南卫视", None), "Jiangsu Satellite TV": ("江苏卫视", None),
 "Jiangxi TV": ("江西卫视", None), "Liaoning TV": ("辽宁卫视", None),
 "Nei Monggol TV": ("内蒙古卫视", None), "Ningxia Satellite Channel": ("宁夏卫视", None),
 "Qinghai TV": ("青海卫视", None), "Shandong Satellite TV": ("山东卫视", None),
 "Shandong TV": ("山东卫视", None), "Shenzhen Satellite TV": ("深圳卫视", None),
 "Sichuan Satellite TV": ("四川卫视", None), "Tianjin TV": ("天津卫视", None),
 "Xinjiang TV 1": ("新疆卫视", None), "Yunnan Satellite TV": ("云南卫视", None),
 "Zhejiang Satellite TV": ("浙江卫视", None), "Yanbian Satellite TV": ("延边卫视", None),
 "Xizang TV Chinese": ("西藏卫视", None), "Xizang TV Tibetan": ("西藏藏语卫视", None),
 "Fujian Straits TV": ("福建海峡卫视", None), "Guangzhou TV": ("广州综合频道", None),
 "CETV-1": ("中国教育电视台1", None), "CETV-2": ("中国教育电视台2", None),
 "CETV-3": ("中国教育电视台3", None), "China Weather Channel": ("中国气象频道", None),
 "CCTV-4 中文国际（亚）": ("CCTV-4 中文国际（亚洲版）", "中国大陆·央视"),
 "CCTV-4 中文国际（欧）": ("CCTV-4 中文国际（欧洲版）", "中国大陆·央视"),
 "CCTV-4 中文国际（美）": ("CGTN America", "中国大陆·央视"),
 "HOY 資訊台": ("HOY资讯台", "香港频道"), "Now新聞台": ("Now新闻台", "香港频道"),
 "有線新聞台": ("有线新闻台", "香港频道"), "港台電視31": ("港台电视31", "香港频道"),
 "港台電視32": ("港台电视32", "香港频道"), "無綫新聞台": ("无线新闻台", "香港频道"),
 "翡翠台": ("翡翠台", "香港频道"), "明珠台": ("明珠台", "香港频道"),
 "台视新闻": ("台视新闻台", "台湾频道"), "广州综合": ("广州综合频道", "中国大陆·卫视及地方"),
 "Golden Eagle Cartoon": ("金鹰卡通", None), "You Man Cartoon Channel": ("优漫卡通", None),
 "Zhejiang International Channel": ("浙江国际频道", None),
 "CCTV-9 纪录": ("CCTV-9", "中国大陆·央视"),
}
EXCLUDE = ["HBO", "Cinemax", "AXN", "Discovery", "Celestial", "Mei Ah", "Golden Jade",
           "Asian Drama", "Pet Club", "BSTV", "星河", "华丽翡翠", "千禧经典", "TVB生活台",
           "TVB娱乐新闻", "凤凰电影", "美亚", "星空卫视", "环球电视", "亚洲武侠", "咪咕",
           "龙华", "ABN", "Angel TV", "VoA", "TV BRICS", "Ando TV", "Bread TV",
           "High Channel", "HomePlus", "Fengshang", "CHC ", "CCTV-Billiards",
           "CCTV-Culture", "CCTV-Golf", "CCTV-Health", "CCTV-Nostalgia", "CCTV-Storm",
           "CCTV-The First", "CCTV-Weapon", "CCTV-Women", "CCTV-World Geography",
           "CGNTV", "Supreme Master", "NTD TV", "WXTV", "SJTV", "Xiamen Star",
           "EBC Foreign Movie", "TVB Finance", "翡翠台北美版", "backup", "备用",
           "翡翠台4K", "翡翠台 1080P", "CND Film", "CCTV-4K", "CCTV-8K"]
# ANOKO "其他频道" manual classification
OTHER_MAP = {"香港卫视": "香港频道", "耀才财经": "香港频道", "VIUTV": "香港频道",
             "VIUTV1": "香港频道", "HOY TV": "香港频道", "ViuTV": "香港频道",
             "J2": "香港频道", "广东珠江": "中国大陆·卫视及地方",
             "广东体育": "中国大陆·卫视及地方", "广州综合": "中国大陆·卫视及地方",
             "南国都市": "中国大陆·卫视及地方", "海峡卫视": "中国大陆·卫视及地方",
             "纬来精采": "台湾频道", "人间卫视": "台湾频道", "八大戏剧台": "台湾频道"}

def clean_name(n):
    n = re.sub(r"\s*\((1080p|1080i|720p|576p|576i|540p|600p|480p|400p|406p|180p|404p|960p|2160p)\)", "", n)
    n = re.sub(r"\s*\[(Geo-blocked|Not 24/7)\]", "", n)
    return n.replace(" Ⓖ", "").replace(" Ⓨ", "").replace(" Ⓢ", "").strip()

def classify(e):
    g, name = e["group"], clean_name(e["name"])
    if name in RENAME:
        new, grp = RENAME[name]
        return new, grp or "中国大陆·卫视及地方"
    if "央视" in g: return name, "中国大陆·央视"
    if "凤凰" in g: return name, "香港频道"
    if "香港" in g or g == "Hong Kong": return name, "香港频道"
    if "澳门" in g: return name, "澳门频道"
    if "台湾" in g: return name, "台湾频道"
    if "其他" in g:
        return name, OTHER_MAP.get(e["name"]) or OTHER_MAP.get(name)
    if "内地" in g:
        return name, ("中国大陆·央视" if name.startswith(("CCTV", "CGTN"))
                      else "中国大陆·卫视及地方")
    return name, None

kept, seen_url, per_name = [], set(), collections.Counter()
for e in all_entries:
    url = e["url"]
    if not url.startswith(("http://", "https://")) or "youtube.com" in url: continue
    if "127.0.0.1" in url: continue
    if any(x.lower() in e["name"].lower() for x in EXCLUDE): continue
    name, group = classify(e)
    if not group: continue
    cap = max(CAP, 3) if name.startswith("TVB Plus") else CAP
    if url in seen_url or per_name[(group, name)] >= cap: continue
    # mainland local channels: one line each is enough
    if group == "中国大陆·卫视及地方" and per_name[(group, name)] >= max(1, CAP-1): continue
    seen_url.add(url); per_name[(group, name)] += 1
    e.update(display=name, out_group=group)
    kept.append(e)

# ---- ordering ----------------------------------------------------------
HK_ORDER = ["TVB Plus", "翡翠台", "明珠台", "无线新闻台", "港台电视31", "港台电视32",
            "港台电视33", "港台电视34", "港台电视35", "ViuTV", "HOY TV", "HOY资讯台",
            "HOY国际财经台", "凤凰中文", "凤凰资讯", "凤凰香港", "Now新闻台",
            "有线新闻台", "香港卫视", "耀才财经"]
MO_ORDER = ["澳视澳门", "澳视卫星", "澳门卫视", "澳门莲花卫视", "澳视葡文台",
            "澳视综艺台", "澳视资讯台", "澳视体育台"]
TW_ORDER = ["台视", "台视新闻台", "民视", "民视新闻台", "华视", "华视新闻", "中天综合台",
            "三立新闻台", "三立戏剧", "TVBS新闻台", "TVBS亚洲台", "东森新闻台",
            "东森财经新闻台", "公视3台", "客家电视台", "原住民族电视台", "大爱一台",
            "大爱二台", "人间卫视", "好消息电视台", "好消息2台", "八大戏剧台",
            "纬来精采", "大立电视台", "民视第一台", "民视台湾台", "美丽人生电视台"]
SAT_ORDER = ["湖南卫视", "浙江卫视", "江苏卫视", "北京卫视", "东方卫视国际版", "广东卫视",
             "深圳卫视", "安徽卫视", "山东卫视", "四川卫视", "天津卫视", "河北卫视",
             "河南卫视", "湖北卫视", "江西卫视", "辽宁卫视", "黑龙江卫视", "贵州卫视",
             "云南卫视", "陕西卫视", "重庆卫视", "广西卫视", "福建海峡卫视", "海峡卫视",
             "内蒙古卫视", "宁夏卫视", "青海卫视", "新疆卫视", "西藏卫视", "西藏藏语卫视",
             "兵团卫视", "延边卫视", "中国教育电视台1", "中国教育电视台2",
             "中国教育电视台3", "中国气象频道"]
def order_key(order):
    return lambda n: next((i for i, p in enumerate(order) if n.startswith(p)), 999)
def cctv_key(n):
    m = re.match(r"CCTV-(\d+)(\+)?", n)
    return (int(m.group(1)), 1 if m.group(2) else 0, n) if m else (99, 0, n)

GROUP_ORDER = ["香港频道", "中国大陆·央视", "中国大陆·卫视及地方", "澳门频道", "台湾频道"]
SORT = {"香港频道": order_key(HK_ORDER), "澳门频道": order_key(MO_ORDER),
        "台湾频道": order_key(TW_ORDER), "中国大陆·卫视及地方": order_key(SAT_ORDER),
        "中国大陆·央视": cctv_key}
kept.sort(key=lambda e: (GROUP_ORDER.index(e["out_group"]),
                         SORT[e["out_group"]](e["display"]), e["display"]))

# ---- write -------------------------------------------------------------
lines = ['#EXTM3U x-tvg-url="https://laobaiepg.laobaitv.net/guide.xml.gz"',
         "# 大陆 + 港澳台电视频道（自动整理）",
         "# 香港六合彩开奖直播：无綫 TVB Plus（82台），逢周二/四/六 21:30，已置于香港组首位",
         "# 来源（GitHub 公开仓库）：ANOKO1122/iptv-zb-zy、sammy0101/hk-iptv-auto、Titancar98/hk-iptv（聚合 iptv-org / Free-TV 公开源）",
         "# 说明：同一频道多条为备用线路；部分频道有地区限制或会随源站变化失效，失效时换备用线或更新订阅源",
         ""]
counts = collections.Counter()
for e in kept:
    counts[e["out_group"]] += 1
    ext = e["extinf"]
    ext = re.sub(r'group-title="[^"]*"', f'group-title="{e["out_group"]}"', ext)
    if 'group-title=' not in ext:
        ext = ext.rsplit(",", 1)[0] + f' group-title="{e["out_group"]}",' + e["display"]
    else:
        ext = ext.rsplit(",", 1)[0] + "," + e["display"]
    ext = re.sub(r'tvg-name="[^"]*"', f'tvg-name="{e["display"]}"', ext)
    lines.append(ext)
    lines += e["opts"]
    lines.append(e["url"])
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("total entries:", len(kept))
for g in GROUP_ORDER: print(g, counts[g])
names = collections.Counter(e["display"] for e in kept)
print("unique channels:", len(names))
print("TVB Plus lines:", [e["url"] for e in kept if e["display"].startswith("TVB Plus")])
