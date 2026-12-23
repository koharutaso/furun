"""共有用の画像 public/og/*.png とアイコンを描く（見た目を変えたときだけ手で動かす）。
使い方: python3 tools/og.py MochiyPopOne-Regular.ttf   （Playwright と Chrome が必要）"""
import base64, io, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
PUB = Path(__file__).parent.parent / "public"
font = base64.b64encode(Path(sys.argv[1]).read_bytes()).decode()
js = (PUB / "app.js").read_text(encoding="utf-8")
i = js.index("boot().catch")
js = js[:i] + "window.X={tank,face};\n}"
page = """<meta charset="utf-8"><style>@font-face{font-family:M;src:url(data:font/ttf;base64,%s)}
:root{--pop:M}*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#a5e1ff;color:#302a5e;font-family:M;position:relative;overflow:hidden}
#tank{position:absolute;right:-20px;top:22px;height:590px}#tank text,#tank path[d$="h22"]{display:none}
.logo{position:absolute;left:58px;top:46px;font-size:40px}
.l{position:absolute;left:52px;top:118px}.n{display:flex;align-items:baseline;gap:18px}
#n{font-size:300px;line-height:1;color:#fff;-webkit-text-stroke:22px #302a5e;paint-order:stroke fill;padding-left:12px}
.three #n{font-size:240px}.zero #n{color:#ffdb45}#u{font-size:92px}#s{font-size:70px;margin-top:6px}
.top #t{font-size:92px;line-height:1.3;white-space:pre}.top .q{display:inline-block;background:#ffe778;border-radius:32px;padding:18px 34px;font-size:43px;line-height:1.45;margin-top:26px;transform:rotate(-1.5deg);box-shadow:0 8px 0 #e9b92b;white-space:pre}
.w{position:absolute;left:0;right:0;bottom:0;height:22px;background:radial-gradient(circle at 24px 28px,#fff 27px,#0000 28px) 0 0/48px 22px repeat-x}
</style><body data-root="" data-place=""><div id=logo class=logo>いつまで降るん</div><div class=l id=l></div><svg id="tank" viewBox="0 -26 480 566"></svg><div class=w></div><script>%s</script>""" % (font, js)
DRAW = """n=>{const R=n>45?Math.max(60,n+6):45,top=n==='top';document.body.className=top?'top':n>99?'three':n?'':'zero';logo.hidden=top;
l.innerHTML=top?'<div id=t>いつまで\\n　降るん</div><div class=q>今日で何日連続の雨？\\nそれ、歴代何位？</div>':`<div class=n><span id=n>${n}</span><span id=u>${n?'日':'日。'}</span></div><div id=s>${n?'連続で降ってる！':'雨はおやすみ中'}</div>`;
X.tank({n:top?20:n,rain:top||n>0,max:[R],top:[[R]]})}"""


def save(b, path, colors=96):
    Image.open(io.BytesIO(b)).convert("RGB").quantize(colors, dither=0).save(path)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    g = b.new_page(viewport=dict(width=1200, height=630))
    g.set_content(page); g.evaluate("document.fonts.load('20px M')"); g.wait_for_timeout(400)
    for n in ["top", *range(161)]:
        g.evaluate(DRAW, n)
        save(g.screenshot(animations="disabled"), PUB / "og" / f"{n}.png")
    face = g.evaluate("X.face(0,'#302a5e')")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="#a5e1ff"/><path d="M34 60Q24 82 20 92q7 6 12 0q6 6 12 0q6 6 12 0q6 6 12 0q6 6 12 0Q76 82 66 60z" fill="#fff" stroke="#302a5e" stroke-width="5" stroke-linejoin="round"/><circle cx="50" cy="38" r="29" fill="#fff" stroke="#302a5e" stroke-width="5"/><g transform="translate(28 28) scale(.73)">{face}</g><path d="M34 66q16 7 32 0" stroke="#ff5c93" stroke-width="7" fill="none" stroke-linecap="round"/></svg>'''
    (PUB / "icon.svg").write_text(svg, encoding="utf-8")
    g.set_viewport_size(dict(width=180, height=180))
    g.set_content(f'<style>body{{margin:0;background:#a5e1ff}}svg{{width:180px;display:block}}</style>{svg}')
    save(g.screenshot(), PUB / "icon.png")
    b.close()
