#!/usr/bin/env python3
"""気象庁のデータを読み、public/data.json を作り直す。

state.json … 確定した過去の集計（連続日数ごとの回数、歴代トップ10）と、直近の取得結果
public/data.json … サイトが読むファイル（確定分に、直近数日と今日を重ねたもの）

「降った日」= 0mmより多いか、0.0mmでも「現象あり」（ぱらっと降った日）。
- きのうまで：「過去の気象データ・ダウンロード」。ぱらっと降った日がわかるのはこちらだけ。
  全地点を1回の要求にまとめ、その日の分がそろったら翌日まで取りに行かない（過度なアクセスを避ける）
- 今日：「最新の気象データ」CSV。0.5mm以上だけがわかる
直近の値は訂正されることがあるため、FINAL_DAYS 日たってから確定させる。
"""
import copy, csv, datetime as dt, io, json, sys, time, urllib.parse, urllib.request
from pathlib import Path

import pages

CSV_URL = "https://www.data.jma.go.jp/stats/data/mdrr/pre_rct/alltable/predaily00_rct.csv"
PAST_URL = "https://www.data.jma.go.jp/risk/obsdl/show/table"
ROOT = Path(__file__).parent
FINAL_DAYS = 3
KEEP_DAYS = 45
DAY = dt.timedelta(1)
D = dt.date.fromisoformat


class NotReady(RuntimeError):
    pass


def fetch(url, form=None):
    body = urllib.parse.urlencode(form).encode() if form else None
    for i in range(3):
        try:
            req = urllib.request.Request(url, body, {"User-Agent": "itsumade-furun/1.0 (GitHub Actions)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("cp932", "replace")
        except Exception as e:
            err = e
            time.sleep(15 * (i + 1))
    raise RuntimeError(f"{url} を取得できない: {err}")


def get_now():
    return fetch(CSV_URL)


def get_past(ids, a, b):
    return fetch(PAST_URL, {
        "stationNumList": json.dumps(["s" + k for k in ids]), "aggrgPeriod": "1",
        "elementNumList": '[["101",""]]', "interAnnualType": "1",
        "ymdList": json.dumps([str(x) for x in (a.year, b.year, a.month, b.month, a.day, b.day)]),
        "option": '{"list":["obs"],"nyear":0}', "downloadFlag": "true", "rmkFlag": "1",
        "disconnectFlag": "1", "youbiFlag": "0", "fukenFlag": "0", "kijiFlag": "0",
        "csvFlag": "1", "jikantaiFlag": "0", "jikantaiList": "[]", "ymdLiteral": "1"})


def parse_now(text, ids):
    """地点番号 -> (日付, 時刻, 雨量 or None)"""
    rows = csv.reader(io.StringIO(text))
    head = next(rows)
    if len(head) < 11 or head[3] != "国際地点番号" or "の値(mm)" not in head[9]:
        raise RuntimeError("今日のCSVの列の並びが変わった: " + ",".join(head[:11])[:200])
    out = {}
    for c in rows:
        if len(c) > 10 and c[3] in ids:
            q = int(c[10]) if c[10].strip() else 0
            out[c[3]] = (dt.date(int(c[4]), int(c[5]), int(c[6])), f"{int(c[7]):02d}:{int(c[8]):02d}",
                         float(c[9]) if c[9].strip() and q >= 2 else None)
    if len(out) < len(ids) * 0.9:
        raise RuntimeError(f"今日のCSVの地点が足りない: {len(out)}/{len(ids)}")
    return out


def parse_past(text, st):
    """地点番号 -> {日付: [雨量, 降ったか]}。まだ出ていない日・欠測は入れない"""
    rows = list(csv.reader(io.StringIO(text)))
    ids = list(st)
    if len(rows) < 6 or not rows[0][0].startswith("ダウンロードした時刻"):
        raise NotReady("過去データの応答がCSVではない: " + text[:80].replace("\n", " "))
    names, kinds = rows[2][1:], rows[4][1:]
    if names != [st[k]["name"] for k in ids for _ in range(4)] or kinds != ["", "現象なし情報", "品質情報", "均質番号"] * len(ids):
        raise RuntimeError("過去データの列の並びが変わった")
    out = {k: {} for k in ids}
    for c in rows[5:]:
        if len(c) != 1 + 4 * len(ids):
            continue
        day = dt.date(*map(int, c[0].split("/"))).isoformat()
        for i, k in enumerate(ids):
            v, none, q = c[1 + 4 * i:4 + 4 * i]
            if v != "" and q and int(q) >= 2:
                out[k][day] = [float(v), int(float(v) > 0 or none == "0")]
    return out


def add_day(s, day, got):
    """1地点に1日分を足す。欠測は連続を切る。"""
    iso, (mm, wet) = day.isoformat(), got or [None, 0]
    if wet:
        r = s["run"]
        s["run"] = [r[0] + 1, r[1], round(r[2] + mm, 1)] if r else [1, iso, mm]
        s["wet"] = iso
    elif s["run"]:
        n, start, _ = s["run"]
        s["h"][str(n)] = s["h"].get(str(n), 0) + 1
        s["top"] = sorted(s["top"] + [[n, start, (day - DAY).isoformat()]], key=lambda t: (-t[0], t[1]))[:10]
        s["run"] = None
    s["days"] = (s["days"] + [[iso, mm, wet]])[-KEEP_DAYS:]


def build(state, now_text, past):
    st = state["st"]
    now = parse_now(now_text, set(st))
    today = max(v[0] for v in now.values())
    clock = max(v[1] for v in now.values() if v[0] == today)
    yest, through = today - DAY, D(state["through"])
    if through >= today:
        raise RuntimeError(f"今日({today})が確定済みの日付({through})より後になっていない")
    if through < yest:
        rec = state.get("recent")
        full = rec and rec["for"] == today.isoformat() and sum(yest.isoformat() in v for v in rec["rows"].values()) >= len(st) * .9
        if not full:
            try:
                got = parse_past(past(list(st), through + DAY, yest), st)
            except NotReady:                            # 日付が変わった直後は、きのうまでの指定が断られる
                got = {k: {} for k in st} if through + DAY == yest else parse_past(past(list(st), through + DAY, yest - DAY), st)
            rec = {"for": today.isoformat(), "rows": got}
            state["recent"] = rec
        rows = rec["rows"]
        # きのうより前の日が大半の地点で空なら、取得側の異常とみなして確定させない
        d = through + DAY
        while d < yest:
            if sum(d.isoformat() in v for v in rows.values()) < len(st) * .8:
                raise RuntimeError(f"{d} のデータがほとんどの地点で空")
            d += DAY
    view, d = None, through + DAY
    pend = set()
    while d < today:
        if view is None and (today - d).days < FINAL_DAYS:
            view = copy.deepcopy(st)                    # ここから先は仮の値
        for k, s in (st if view is None else view).items():
            got = rows[k].get(d.isoformat())
            if d == yest and got is None:
                pend.add(k)                             # きのうの分はまだ集計待ち
            else:
                add_day(s, d, got)
        if view is None:
            state["through"] = d.isoformat()
        d += DAY
    view = view or copy.deepcopy(st)
    out = []
    for k, s in view.items():
        s.update(id=k, days=s["days"][-29:], now=now[k][2] if k in now and now[k][0] == today else None)
        if k in pend:
            s["pend"] = 1
        out.append(s)
    return {"today": today.isoformat(), "clock": clock, "st": out}


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace('},{', '},\n{'), encoding="utf-8")


def fresh(data, now=None):
    """前の更新から3時間近くたつまでは True（何も取りに行かない）"""
    last = dt.datetime.combine(D(data["today"]), dt.time()) + dt.timedelta(hours=int(data["clock"][:2]), minutes=int(data["clock"][3:]))
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).replace(tzinfo=None)
    return now - last < dt.timedelta(minutes=170)


if __name__ == "__main__":
    if "--if-old" in sys.argv and fresh(json.loads((ROOT / "public/data.json").read_text(encoding="utf-8"))):
        sys.exit(print("まだ新しいので何もしない"))
    state = json.loads((ROOT / "state.json").read_text(encoding="utf-8"))
    try:
        data = build(state, get_now(), get_past)
        pages.decorate(data)
        pages.write(data)
    except Exception as e:
        sys.exit(f"更新中止（サイトは前回のまま）: {type(e).__name__}: {e}")
    dump(ROOT / "state.json", state)
    dump(ROOT / "public/data.json", data)
    print("OK", data["today"], data["clock"])
