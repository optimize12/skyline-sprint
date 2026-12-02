#!/usr/bin/env python3
"""Skyline Sprint mobile verification v2: true 390x844 CSS viewport + eventual-consistency asserts."""
import json, time, base64, urllib.request, sys
import websocket

URL = "https://optimize12.github.io/skyline-sprint/"
OUT = "/opt/data/skyline-sprint/verify"
RES = {}; ok = lambda c: "PASS" if c else "FAIL"
FAILS = 0
def check(name, cond, detail=""):
    global FAILS
    if not cond: FAILS += 1
    print(name + ":", detail if detail else ("PASS" if cond else "FAIL"), ok(cond))
    RES[name] = {"pass": bool(cond), "detail": detail}

info = json.load(urllib.request.urlopen("http://127.0.0.1:9223/json", timeout=10))
page = [t for t in info if t.get("type") == "page"][0]
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=25, suppress_origin=True)
_n = [0]
def cmd(method, **p):
    _n[0] += 1; mid = _n[0]
    ws.send(json.dumps({"id": mid, "method": method, "params": p}))
    while True:
        m = json.loads(ws.recv())
        if m.get("id") == mid:
            if "error" in m: raise RuntimeError(f"{method}: {m['error']}")
            return m.get("result")
def evs(expr):
    r = cmd("Runtime.evaluate", expression=expr, returnByValue=True)
    return r.get("result", {}).get("value")
def J(expr):
    v = evs("JSON.stringify(" + expr + ")")
    return v if v is None else json.loads(v)
def shot(name):
    d = cmd("Page.captureScreenshot", format="png")
    p = f"{OUT}/{name}.png"; open(p, "wb").write(base64.b64decode(d["data"])); RES.setdefault("shots", {})[name] = p
def tapped(x, y):
    cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
def swiped(x0, y0, x1, y1, steps=6):
    cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x0, "y": y0}])
    for i in range(1, steps + 1):
        cmd("Input.dispatchTouchEvent", type="touchMove",
            touchPoints=[{"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}])
    cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
def eventually(desc, expr, pred, timeout=8.0, interval=0.35):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = J(expr)
            if pred(last): return last
        except Exception as e:
            last = {"exc": str(e)[:120]}
        time.sleep(interval)
    return last

cmd("Page.enable"); cmd("Runtime.enable")
cmd("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=2, mobile=True,
    screenWidth=390, screenHeight=844, positionX=0, positionY=0, dontSetVisibleSize=False,
    screenOrientation={"angle": 0, "type": "portraitPrimary"})
cmd("Page.navigate", url=URL)
t0 = time.time()
while time.time() - t0 < 15:
    try:
        if evs("window.__sprint && __sprint.state === 'menu'"): break
    except Exception: pass
    time.sleep(0.3)
time.sleep(2.5)

geo = eventually("geo", "({vw:innerWidth,vh:innerHeight,portrait:innerHeight>innerWidth,ar:+(innerHeight/innerWidth).toFixed(2),sw:document.documentElement.scrollWidth,state:__sprint.state,errors:__sprint.errors})",
                 lambda g: g.get("vw") == 390 and g.get("portrait"))
check("VIEWPORT 390x844 PORTRAIT", geo and geo.get("vw") == 390 and geo.get("portrait"), str(geo))
check("NO PAGE OVERFLOW", geo and geo.get("sw", 999) <= 390, str(geo and geo.get("sw")))
check("TALL-PHONE BRANCH (ar>1.95)", geo and geo.get("ar", 0) > 1.95, str(geo and geo.get("ar")))
check("BOOT ERRORS EMPTY", not geo.get("errors"), str(geo.get("errors")))
shot("menu_mobile")

rect = J("(()=>{const r=document.getElementById('startBtn').getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];})()")
check("START BTN IN VIEWPORT", rect and rect[0] >= 0 and rect[0] + rect[2] <= 390 and rect[1] + rect[3] <= 844, str(rect))
tapped(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2)
st = eventually("start", "({state:__sprint.state,audio:__sprint.audio})", lambda s: s.get("state") == "playing")
check("TAP START (trusted touch)", st and st.get("state") == "playing", str(st))
check("AUDIO UNLOCKED BY TOUCH", st and st.get("audio") == "running", str(st and st.get("audio")))

# swipe left -> lane 0, settle, then check X eventually reaches lane center
swiped(320, 560, 120, 560)
lng = eventually("swipe", "({lane:__sprint.lane,x:__sprint.x})", lambda s: s.get("lane") == 0 and abs(s.get("x") + 2.35) < 0.15)
check("SWIPE LEFT -> LANE 0", lng and lng.get("lane") == 0 and abs(lng.get("x", 9) + 2.35) < 0.15, str(lng))

tapped(320, 620)
lng = eventually("tapright", "({lane:__sprint.lane,x:__sprint.x})", lambda s: s.get("lane") == 1 and abs(s.get("x")) < 0.15)
check("TAP RIGHT -> LANE 1", lng and lng.get("lane") == 1 and abs(lng.get("x", 9)) < 0.15, str(lng))
tapped(90, 620)
lng = eventually("tapleft", "({lane:__sprint.lane,x:__sprint.x})", lambda s: s.get("lane") == 0 and abs(s.get("x") + 2.35) < 0.15)
check("TAP LEFT -> LANE 0", lng and lng.get("lane") == 0 and abs(lng.get("x", 9) + 2.35) < 0.15, str(lng))
tapped(320, 620)
lng = eventually("tapright2", "({lane:__sprint.lane})", lambda s: s.get("lane") == 1)
check("TAP RIGHT -> LANE 1 (again)", lng and lng.get("lane") == 1, str(lng))
time.sleep(1.0)

# deterministic ring pickup with player confirmed settled in lane 1
e0 = eventually("energy0", "__sprint.energy", lambda v: v is not None, 4)
evs("__sprint.qa.ring(1,-6)")
e1 = eventually("energy1", "__sprint.energy", lambda v: v == e0 + 1, 8)
check("RING PICKUP +1", e1 == e0 + 1, "%s -> %s" % (e0, e1))
time.sleep(0.6)
shot("playing_mobile")

# collision -> game over -> overlay; then tap restart
evs("__sprint.qa.barrier(1,-12)")
ov = eventually("over", "({state:__sprint.state,vis:getComputedStyle(document.getElementById('gameOverScreen')).visibility})", lambda s: s.get("state") == "over" and s.get("vis") == "visible", 10)
check("COLLISION -> GAME OVER + OVERLAY", ov and ov.get("state") == "over" and ov.get("vis") == "visible", str(ov))
best0 = eventually("best", "__sprint.best", lambda v: v is not None, 4)
check("BEST SAVED >0", best0 and best0 > 0, str(best0))
fit = eventually("fit", "(()=>{const r=document.querySelector('#gameOverScreen .card').getBoundingClientRect();return {x:Math.round(r.x),w:Math.round(r.width),bottom:Math.round(r.bottom),within:r.x>=0&&r.x+r.width<=390&&r.bottom<=844};})()", lambda f: f.get("within"), 5)
check("GAME-OVER CARD FITS 390x844", fit and fit.get("within"), str(fit))
shot("over_mobile")
time.sleep(1.0)
tapped(195, 700)
rs = eventually("restart", "({state:__sprint.state,dist:__sprint.dist})", lambda s: s.get("state") == "playing" and s.get("dist") < 8, 8)
check("TAP-ANYWHERE RESTART", rs and rs.get("state") == "playing" and rs.get("dist", 99) < 8, str(rs))

# pause via HUD button (touch), resume via card button
pb = J("(()=>{const r=document.getElementById('pauseBtn').getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];})()")
tapped(pb[0] + pb[2] / 2, pb[1] + pb[3] / 2)
pz = eventually("pause", "({state:__sprint.state,vis:getComputedStyle(document.getElementById('pauseScreen')).visibility})", lambda s: s.get("state") == "paused" and s.get("vis") == "visible", 8)
check("PAUSE BUTTON (touch)", pz and pz.get("state") == "paused" and pz.get("vis") == "visible", str(pz))
rb = J("(()=>{const r=document.getElementById('resumeBtn').getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];})()")
tapped(rb[0] + rb[2] / 2, rb[1] + rb[3] / 2)
rz = eventually("resume", "__sprint.state", lambda s: s == "playing", 8)
check("RESUME (touch)", rz == "playing", str(rz))

hud = eventually("hud", "({sw:document.documentElement.scrollWidth,hudR:Math.round(document.getElementById('hud').getBoundingClientRect().right),speedTop:Math.round(document.getElementById('speedWrap').getBoundingClientRect().top)})",
                 lambda h: h.get("sw") <= 390 and h.get("hudR") <= 390 and h.get("speedTop", 9999) < 844, 6)
check("HUD IN BOUNDS (playing)", hud and hud.get("sw") <= 390 and hud.get("hudR") <= 390, str(hud))

d0 = J("__sprint.dist")
d1 = eventually("raf", "__sprint.dist", lambda v: v is not None and v > d0 + 1, 8)
check("WORLD PROGRESSES (rAF)", d1 is not None and d1 > d0, "%s -> %s" % (d0, d1))

time.sleep(1.2)
errs = J("__sprint.errors")
check("FINAL ERRORS EMPTY", not errs, str(errs))
RES["fails"] = FAILS
json.dump(RES, open(f"{OUT}/results_mobile.json", "w"), indent=1)
print("=== %d FAILURES ===" % FAILS)
sys.exit(1 if FAILS else 0)
