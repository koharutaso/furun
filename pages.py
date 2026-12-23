"""data.json から、トップページと街ごとのページ（57枚）、sitemap を作る。"""
import datetime as dt, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent
PUB = ROOT / "public"
CONF = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
SITE = CONF["url"].rstrip("/")   # 例 https://example.com
INDEX = CONF["index"]            # false の間は検索結果に出さない
GA4, GSC = CONF["ga4"], CONF["gsc"]   # GA4 の測定ID（G-…）と、Search Console の確認用の文字列。空なら何も入れない
if (GA4 and not re.fullmatch(r"G-[A-Z0-9]+", GA4)) or re.search(r'[<>"\s]', GSC):
    raise SystemExit("site.json の ga4 か gsc の形がおかしい")
GA_JS = f'''<script async src="https://www.googletagmanager.com/gtag/js?id={GA4}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA4}',{{allow_google_signals:false,allow_ad_personalization_signals:false}});
document.getElementById('share').addEventListener('click',()=>gtag('event','share',{{method:'X',content_type:'town',item_id:document.getElementById('place').value}}))</script>
''' if GA4 else ""
GA_NOTE = '''<p>どれくらい見られているかを知るために、Google アナリティクスを使っています。Cookieを使って閲覧の情報（見たページ、おおよその地域、端末の種類など）がGoogleに送られますが、名前などはわかりません。<a href="https://policies.google.com/technologies/partner-sites?hl=ja">Googleでの使われ方</a>を見たり、<a href="https://tools.google.com/dlpage/gaoptout?hl=ja">計測を止めたり</a>できます。</p>
''' if GA4 else ""
OG_VER = 2     # 画像を描き直したら増やす（Xなどが古い画像を使い回すため）
OG_MAX = 160   # public/og/ に用意してある日数の上限
# 地点番号: (URL, 表示名, 都道府県)
C = {k: v.split() for k, v in (l.split(":") for l in """47412:sapporo 札幌 北海道
47575:aomori 青森 青森
47584:morioka 盛岡 岩手
47590:sendai 仙台 宮城
47582:akita 秋田 秋田
47588:yamagata 山形 山形
47595:fukushima 福島 福島
47629:mito 水戸 茨城
47615:utsunomiya 宇都宮 栃木
47624:maebashi 前橋 群馬
47626:kumagaya 熊谷 埼玉
47682:chiba 千葉 千葉
47662:tokyo 東京 東京
47670:yokohama 横浜 神奈川
47604:niigata 新潟 新潟
47607:toyama 富山 富山
47605:kanazawa 金沢 石川
47616:fukui 福井 福井
47638:kofu 甲府 山梨
47610:nagano 長野 長野
47632:gifu 岐阜 岐阜
47656:shizuoka 静岡 静岡
47636:nagoya 名古屋 愛知
47651:tsu 津 三重
47761:hikone 彦根 滋賀
47759:kyoto 京都 京都
47772:osaka 大阪 大阪
47770:kobe 神戸 兵庫
47780:nara 奈良 奈良
47777:wakayama 和歌山 和歌山
47746:tottori 鳥取 鳥取
47741:matsue 松江 島根
47768:okayama 岡山 岡山
47765:hiroshima 広島 広島
47784:yamaguchi 山口 山口
47895:tokushima 徳島 徳島
47891:takamatsu 高松 香川
47887:matsuyama 松山 愛媛
47893:kochi 高知 高知
47807:fukuoka 福岡 福岡
47813:saga 佐賀 佐賀
47817:nagasaki 長崎 長崎
47819:kumamoto 熊本 熊本
47815:oita 大分 大分
47830:miyazaki 宮崎 宮崎
47827:kagoshima 鹿児島 鹿児島
47936:naha 那覇 沖縄
47407:asahikawa 旭川 北海道
47418:kushiro 釧路 北海道
47430:hakodate 函館 北海道
47520:shinjo 新庄 山形
47612:joetsu-takada 上越高田 新潟
47663:owase 尾鷲 三重
47678:hachijojima 八丈島 東京
47836:yakushima 屋久島 鹿児島
47909:amami-naze 奄美名瀬 鹿児島
47918:ishigakijima 石垣島 沖縄""".splitlines())}
D = dt.date.fromisoformat
ymd = lambda s: "{0.year}/{0.month}/{0.day}".format(D(s))
md = lambda s: "{0.month}/{0.day}".format(D(s))
span = lambda a, b: f"{ymd(a)}〜{md(b) if a[:4] == b[:4] else ymd(b)}"


def full(k):
    _, name, pref = C[k]
    return name if name == pref else f"{name}（{pref}）"


def calc(s, today):
    """app.js の prep() と同じ計算"""
    r, rain = s["run"], not s.get("pend") and s["now"] is not None and s["now"] > 0
    n = (r[0] if r else 0) + rain
    rank = 1 + sum(c for k, c in s["h"].items() if int(k) > n)
    return dict(n=n, rain=rain, rank=f"{rank:,}位" + ("タイ" if s["h"].get(str(n)) else ""),
                left=s["top"][0][0] - n, dry=(D(today) - D(s["wet"])).days, start=r[1] if r else today,
                mm=(r[2] if r else 0) + (s["now"] if rain else 0))


def image(slug, n):
    """街の名前入り → 名前なし → トップ用 の順に、ある画像を使う"""
    return next(p for p in (f"{slug}/{n}", str(n), "top") if (PUB / "og" / f"{p}.png").exists())


def decorate(data):
    for s in data["st"]:
        s["slug"], s["full"] = C[s["id"]][0], full(s["id"])
        t = s["top"]
        s["about"] = (f"{s['full']}の連続降水記録は、{max(int(s['first'][:4]), 1886)}年からの観測で{t[0][0]}日（{span(t[0][1], t[0][2])}）が最長。"
                      f"2番目は{t[1][0]}日（{span(t[1][1], t[1][2])}）、3番目は{t[2][0]}日（{span(t[2][1], t[2][2])}）だよ。")


def fill(tpl, v):
    raw = {"CANON", "TOP", "TOWNS", "GA_JS", "GA_NOTE"}
    out = re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]] if m[1] in raw else html.escape(str(v[m[1]])), tpl)
    return out


def view(s, data, root):
    c = calc(s, data["today"])
    n, top = c["n"], s["top"]
    m = top[0]
    if n:
        sub = (f"きのうの分は集計待ち。{md(c['start'])}から続いてる" if s.get("pend") else
               f"{md(c['start'])}から、あわせて{c['mm']:.1f}mm" if c["rain"] else f"今日はまだ記録なし。降れば{n + 1}日連続！")
        rk = "歴代1位、更新中！！" if c["left"] < 0 else "歴代1位に並んだ！！" if c["left"] == 0 else f"歴代 {c['rank']}"
        rk2 = f"1位は{m[0]}日連続（{ymd(m[1])}から）。あと{c['left']}日で並ぶ" if c["left"] > 0 else f"これまでの1位は{m[0]}日連続（{ymd(m[1])}から）"
        og = f"{s['full']}、" + (f"{n}日連続で降ってる！" if n > 1 else "雨が降って1日目。") + ("歴代1位！！" if c["left"] <= 0 else f"歴代{c['rank']}")
    else:
        sub = f"雨なし{c['dry']}日目。最後に降ったのは{md(s['wet'])}"
        rk, rk2 = f"歴代1位は {m[0]}日連続", f"{ymd(m[1])}〜{ymd(m[2])}（{s['first'][:4]}年からの記録）"
        og = f"{s['full']}の雨はおやすみ中。歴代1位は{m[0]}日連続"
    rows = "".join(f'<li><span class="pop">{1 + sum(u[0] > t[0] for u in top) + (n > t[0])}</span><div class="b" style="--w:{max(3, t[0] / max(m[0], n) * 100):.1f}%"><span><b>{t[0]}日</b>{span(t[1], t[2])}</span></div></li>' for t in top)
    towns = "".join(f'<a href="{root}{C[k][0]}/" data-id="{k}">{C[k][1]}</a>' for k in C)
    return c, og, dict(NUM=n, UNIT="日" if n else "日。", SAY="連続で降ってる！" if n else "雨はおやすみ中", SUB=sub, RK=rk, RK2=rk2,
                       TH=f"{C[s['id']][2] if s['id'] in list(C)[:47] else C[s['id']][1]}の歴代トップ10", TOP=rows, ABOUT=s["about"], TOWNS=towns,
                       CLOCK=f"{md(data['today'])} {data['clock']}までの観測", ROOT=root, GA_JS=GA_JS if root else "", GA_NOTE=GA_NOTE if root else "")


def write(data, preview=None):
    """リンクや部品の場所は必ず / から書く。街を選ぶとURLが変わるので、相対で書くと迷子になる。
    preview は、別の場所で見本を開くためのトップページだけを書き出す先"""
    root = "" if preview else "/"
    tpl = (ROOT / "template.html").read_text(encoding="utf-8")
    st = {s["id"]: s for s in data["st"]}
    if set(st) != set(C):
        raise RuntimeError("地点の一覧が合わない")
    canon = lambda path: f'<link rel="canonical" href="{SITE}{path}"><meta property="og:url" content="{SITE}{path}">\n' if INDEX else '<meta name="robots" content="noindex">\n'
    files = {}
    _, _, v = view(st["47662"], data, root)
    title = "いつまで降るん｜今日で何日連続の雨？歴代何位？"
    v.update(TITLE=title, OGT=title, H1="今日で何日連続雨？ それ、歴代何位？", PLACE="", HOME=root or "./", CANON=canon("/"), IMG=f"{SITE}/og/top.png?v={OG_VER}",
             DESC="連続降水記録が見やすいサイト。東京、大阪など全国57の街の連続降水日数と、1886年からの歴代ランキングがひと目でわかる。雨も雪も、毎日自動で更新。")
    files["index.html"] = fill(tpl, v)
    if GSC:
        files["index.html"] = files["index.html"].replace("<meta name=\"viewport\"", f'<meta name="google-site-verification" content="{GSC}">\n<meta name="viewport"', 1)
    if preview:
        Path(preview).write_text(files["index.html"], encoding="utf-8")
        return
    files["404.html"] = '''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>ページが見つからない｜いつまで降るん</title><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="/icon.svg" type="image/svg+xml">
<link href="https://fonts.googleapis.com/css2?family=Mochiy+Pop+One&display=swap" rel="stylesheet"><link rel="stylesheet" href="/style.css"></head>
<body><div class="in" style="min-height:100vh;display:grid;place-content:center;justify-items:center;text-align:center;gap:18px">
<img src="/icon.svg" alt="" width="170" height="170"><h1 style="font-size:30px">ここには何も降ってないみたい</h1>
<a class="pop" href="/" style="background:var(--ink);color:#fff;text-decoration:none;border-radius:99px;padding:15px 28px">トップへもどる</a></div></body></html>
'''
    for k, s in st.items():
        slug, name, _ = C[k]
        c, og, v = view(s, data, "/")
        m = s["top"][0]
        v.update(TITLE=f"{full(k)}の連続雨は今日で何日？歴代何位？｜いつまで降るん", OGT=og, H1=f"{full(k)}の連続雨は今日で何日？",
                 PLACE=k, HOME="/", CANON=canon(f"/{slug}/"), IMG=f"{SITE}/og/{image(slug, c['n'])}.png?v={OG_VER}",
                 DESC=f"{full(k)}の連続降水日数を毎日自動で更新。いまの連続が歴代何位かひと目でわかる。連続降水記録の1位は{m[0]}日（{span(m[1], m[2])}）。歴代トップ10と最近30日の雨も。")
        files[f"{slug}/index.html"] = re.sub(r'<meta name="claude:search".*\n', "", fill(tpl, v))
    if INDEX:
        u = "".join(f"<url><loc>{SITE}/{p}</loc><lastmod>{data['today']}</lastmod></url>\n" for p in [""] + [f"{C[k][0]}/" for k in C])
        files["sitemap.xml"] = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{u}</urlset>\n'
        files["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n"
    if not all((PUB / "og" / f"{i}.png").exists() for i in [*range(OG_MAX + 1), "top"]):
        raise RuntimeError("public/og/ の画像が足りない")
    for name, text in files.items():
        f = PUB / name
        f.parent.mkdir(exist_ok=True)
        f.write_text(text, encoding="utf-8")


if __name__ == "__main__" and len(sys.argv) > 1:      # python3 pages.py 見本.html
    write(json.loads((PUB / "data.json").read_text(encoding="utf-8")), preview=sys.argv[1])
elif __name__ == "__main__":     # 見た目だけ変えたとき用（データはそのまま）
    p = PUB / "data.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    decorate(data)
    p.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace('},{', '},\n{'), encoding="utf-8")
    write(data)
