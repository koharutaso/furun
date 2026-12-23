"""共有用の画像 public/og/*.png とアイコンを描く（見た目を変えたときだけ手で動かす）。
使い方: python3 tools/og.py MochiyPopOne-Regular.ttf   （Playwright と Chrome が必要）"""
import base64, io, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import json
import pages
from PIL import Image
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public"
font = base64.b64encode(Path(sys.argv[1]).read_bytes()).decode()
js = (PUB / "app.js").read_text(encoding="utf-8")
i = js.index("boot().catch")
js = js[:i] + "window.X={tank,face};\n}"
page = """<meta charset="utf-8"><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}
:root{--pop:M}*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#a5e1ff;color:#302a5e;font-family:M;position:relative;overflow:hidden}
#tank{position:absolute;right:34px;top:14px;height:604px}#tank text,#tank path[d$="h22"]{display:none}
.hd{position:absolute;left:40px;top:22px;display:flex;align-items:center;gap:22px;white-space:nowrap}.logo{font-size:36px}
.hd b{font-weight:400;font-size:54px;line-height:1.1;background:#ffe778;border-radius:22px;padding:8px 24px 12px;transform:rotate(-1.5deg);box-shadow:0 6px 0 #e9b92b}.hd b:empty{display:none}
.l{position:absolute;left:46px;top:92px;width:700px;text-align:center}.n{display:flex;align-items:baseline;justify-content:center;gap:22px}
#n{font-size:350px;line-height:1;color:#fff;-webkit-text-stroke:24px #302a5e;paint-order:stroke fill}
.three #n{font-size:270px}.three .n{padding-top:46px}.zero #n{color:#ffdb45}#u{font-size:116px}#s{font-size:86px;line-height:1.1;margin-top:0;white-space:nowrap}
.top .l{top:58px}.top #t{font-size:126px;line-height:1.2;white-space:pre;text-align:left;padding-left:14px}.top .q{display:inline-block;background:#ffe778;border-radius:34px;padding:16px 36px;font-size:54px;line-height:1.35;margin-top:20px;transform:rotate(-1.5deg);box-shadow:0 8px 0 #e9b92b;white-space:pre}
#bg{position:absolute;inset:0}
.w{position:absolute;left:0;right:0;bottom:0;height:22px;background:radial-gradient(circle at 24px 28px,#fff 27px,#0000 28px) 0 0/48px 22px repeat-x}
</style><body data-root="" data-place=""><svg id=bg viewBox="0 0 1200 630"></svg><div class=hd id=hd><b id=pl></b><span class=logo>いつまで降るん</span></div><div class=l id=l></div><svg id="tank" viewBox="10 -26 362 566"></svg><div class=w></div><script>%s</script>""" % (font, js)
DRAW = """n=>{const R=n>45?Math.max(60,n+6):45,top=n==='top';document.body.className=top?'top':n>99?'three':n?'':'zero';hd.hidden=top;hd.style.display=top?'none':'';bg.innerHTML=n===0?'':[[26,160],[24,300],[28,470],[752,130],[748,270],[756,420],[1178,130],[1174,270],[1180,420]].map(([x,y])=>`<path d="M${x} ${y}q-13 22 0 30q13-8 0-30z" fill="#cdeeff"/>`).join('');
l.innerHTML=top?'<div id=t>いつまで\\n　降るん</div><div class=q>今日で何日連続の雨？\\nそれ、歴代何位？</div>':`<div class=n><span id=n>${n}</span><span id=u>${n?'日':'日。'}</span></div><div id=s>${n?'連続で降ってる！':'雨はおやすみ中'}</div>`;
X.tank({n:top?20:n,rain:top||n>0,max:[R],top:[[R]]})}"""


HEAD = (0, 0, 760, 116)      # 街の名前が入る範囲


def shot(g):
    return Image.open(io.BytesIO(g.screenshot(animations="disabled"))).convert("RGB")


def save(b, path, colors=64):
    b.quantize(colors, dither=0).save(path)


def place(k):
    _, name, pref = pages.C[k]
    return name if name == pref else f"{pref}・{name}"


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    g = b.new_page(viewport=dict(width=1200, height=630))
    g.set_content(page); g.evaluate("document.fonts.load('20px M')"); g.wait_for_timeout(400)
    g.evaluate(DRAW, "top"); save(shot(g), PUB / "og" / "top.png")
    # 街ごとに「歴代1位＋15日」まで。それを超えたら名前なしの画像を使う
    st = {s["id"]: s for s in json.loads((PUB / "data.json").read_text(encoding="utf-8"))["st"]}
    limit = {k: min(160, max(35, st[k]["top"][0][0] + 15)) for k in pages.C}
    g.evaluate(DRAW, 5)
    heads = {}
    for k in ["", *pages.C]:
        g.evaluate("t=>{pl.textContent=t;pl.style.fontSize=t.length>7?'45px':''}", place(k) if k else "")
        heads[k] = shot(g).crop(HEAD)
        w = g.evaluate("hd.getBoundingClientRect().right")
        assert w < 750, (place(k), w)
    g.evaluate("pl.textContent='東京'")
    count = 0
    for n in range(161):
        g.evaluate(DRAW, n)
        base = shot(g).quantize(64, dither=0)      # 色の一覧は全街で共通
        for k, h in heads.items():
            if k and n > limit[k]:
                continue
            im = base.copy(); im.paste(h.quantize(palette=base, dither=0), HEAD[:2])
            f = PUB / "og" / (pages.C[k][0] if k else "") / f"{n}.png"
            f.parent.mkdir(exist_ok=True); im.save(f, optimize=True); count += 1
    print(count, "枚")
    face = g.evaluate("X.face(0,'#302a5e')")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="#a5e1ff"/><path d="M34 60Q24 82 20 92q7 6 12 0q6 6 12 0q6 6 12 0q6 6 12 0q6 6 12 0Q76 82 66 60z" fill="#fff" stroke="#302a5e" stroke-width="5" stroke-linejoin="round"/><circle cx="50" cy="38" r="29" fill="#fff" stroke="#302a5e" stroke-width="5"/><g transform="translate(28 28) scale(.73)">{face}</g><path d="M34 66q16 7 32 0" stroke="#ff5c93" stroke-width="7" fill="none" stroke-linecap="round"/></svg>'''
    (PUB / "icon.svg").write_text(svg, encoding="utf-8")
    g.set_viewport_size(dict(width=180, height=180))
    g.set_content(f'<style>body{{margin:0;background:#a5e1ff}}svg{{width:180px;display:block}}</style>{svg}')
    save(shot(g), PUB / "icon.png")
    b.close()
