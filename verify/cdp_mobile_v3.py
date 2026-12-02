#!/usr/bin/env python3
"""Skyline Sprint mobile verification v3: page-side rAF-await predicates (no stale samples),
clean-runway waits for deterministic pickups/collisions, plus menu/over screenshots at 390x844."""
import json, time, base64, urllib.request, sys
import websocket

URL = "https://optimize12.github.io/skyline-sprint/"
OUT = "/opt/data/skyline-sprint/verify"
RES = {"name": "mobile-suite-v3"}; ok = lambda c: "PASS" if c else "FAIL"
NFAIL = [0]
def check(name, res, detail=""):
    cond = bool(res.get("met")) if isinstance(res, dict) else bool(res)
    if not cond: NFAIL[0] += 1
    print(name + ":", ((res.get("v") if isinstance(res, dict) else "") or ("PASS" if cond else "FAIL")), ok(cond))
    RES[name] = {"pass": cond, "detail": str(detail)}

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
def evs(expr, await_promise=False, timeout_ms=8000):
    r = cmd("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
    return r.get("result", {}).get("value")
def J(expr):
    v = evs("JSON.stringify(" + expr + ")")
    return v if v is None else json.loads(v)
def wait_page(pred, timeout=9000):
    """Wait on the page's own rAF cadence until pred(__sprint) is truthy; returns JSON 'met' + snapshot."""
    expr = ("(async()=>{const t0=performance.now();let v=null;"
            "while(performance.now()-t0<%d){try{v={state:__sprint.state,lane:__sprint.lane,x:+__sprint.x.toFixed(2),speed:__sprint.speed,dist:+__sprint.dist.toFixed(1),energy:__sprint.energy};"
            "if(%s){v.met=true;return JSON.stringify(v);}}catch(e){v={err:String(e).slice(0,80)}}"
            "await new Promise(r=>requestAnimationFrame(r));}"
            "v.met=false;return JSON.stringify(v);})()") % (timeout, pred)
    raw = evs(expr, await_promise=True, timeout_ms=timeout + 2000)
    return json.loads(raw) if isinstance(raw, str) else raw
def wait_clean_runway():
    cmd("Page.enable"); cmd("Runtime.enable")
    expr = ("(async()=>{const t0=performance.now();"
            "while(performance.now()-t0<12000){"
            "if(typeof __sprint.qa.hazards!=='function'){await new Promise(r=>requestAnimationFrame(r));continue;}"
            "if(__sprint.qa.hazards(-55).length===0){return JSON.stringify({met:true,z:-55});}"
            "await new Promise(r=>requestAnimationFrame(r));}"
            "return JSON.stringify({met:false,hazards:__sprint.qa.hazards(-55)});})()")
    raw = evs(expr, await_promise=True, timeout_ms=14000)
    return json.loads(raw) if isinstance(raw, str) else raw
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
def rect_of(sel):
    r = J(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)];}})()")
    return r

cmd("Page.enable"); cmd("Runtime.enable")
cmd("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True,
    screenWidth=390, screenHeight=844, positionX=0, positionY=0, dontSetVisibleSize=False,
    screenOrientation={"angle": 0, "type": "portraitPrimary"})
cmd("Page.navigate", url=URL)
g = wait_page("__sprint && __sprint.state==='menu'", 20000)
check("FRESH LOAD -> menu", g, g)
geo = J("({vw:innerWidth,vh:innerHeight,portrait:innerHeight>innerWidth,ar:+(innerHeight/innerWidth).toFixed(2),sw:document.documentElement.scrollWidth})")
check("VIEWPORT 390x844 PORTRAIT", geo.get("vw") == 390 and geo.get("portrait"), str(geo))
check("TALL-PHONE CAMERA BRANCH", geo.get("ar") > 1.95, "aspect " + str(geo.get("ar")))
check("NO OVERFLOW", geo.get("sw") <= 390, str(geo.get("sw")))
check("BOOT ERRORS EMPTY", not J("__sprint.errors"), str(J("__sprint.errors")))
shot("menu_mobile")

r = rect_of("#startBtn")
check("START BTN IN VIEWPORT", r[0] >= 0 and r[0] + r[2] <= 390 and r[1] + r[3] <= 844, str(r))
tapped(r[0] + r[2] / 2, r[1] + r[3] / 2)
s = wait_page("__sprint.state==='playing' && __sprint.audio==='running'")
check("TAP START (trusted touch; audio unlocked)", s, s)

# movement: swipe then taps — all settle checks run on page cadence
swiped(320, 560, 120, 560)
s = wait_page("__sprint.lane===0 && Math.abs(__sprint.x+2.35)<0.12")
check("SWIPE LEFT -> LANE 0 (settled)", s, s)
tapped(320, 620)
s = wait_page("__sprint.lane===1 && Math.abs(__sprint.x)<0.12")
check("TAP RIGHT -> LANE 1 (settled)", s, s)
tapped(90, 620)
s = wait_page("__sprint.lane===0 && Math.abs(__sprint.x+2.35)<0.12")
check("TAP LEFT -> LANE 0 (settled)", s, s)
tapped(320, 620)
s = wait_page("__sprint.lane===1")
check("TAP RIGHT -> LANE 1", s, s)

# deterministic ring pickup on a clean runway
cl = wait_clean_runway(); 
e0 = J("__sprint.energy")
evs("__sprint.qa.ring(1,-6)")
s = wait_page("__sprint.energy===%d" % (e0 + 1), 9000)
check("RING PICKUP +1 (deterministic)", s, f"clean={cl} e={e0}->wait")
time.sleep(0.5)

# deterministic crash on a clean runway, same lane as confirmed player position
cl = wait_clean_runway()
lp = J("__sprint.lane")
evs("__sprint.qa.barrier(%d,-12)" % int(lp))
s = wait_page("__sprint.state==='over'", 12000)
check("COLLISION -> GAME OVER (deterministic, lane %s)" % lp, s, f"clean={cl}")
s = wait_page("getComputedStyle(document.getElementById('gameOverScreen')).visibility==='visible'", 5000)
check("GAME-OVER OVERLAY VISIBLE", s, s)
b = J("__sprint.best"); ls = J("localStorage.getItem('skyline-sprint-best-v1')")
check("BEST >0 + PERSISTED", b and b > 0 and ls == str(b), "best=%s ls=%s" % (b, ls))
fit = J("(()=>{const r=document.querySelector('#gameOverScreen .card').getBoundingClientRect();return {x:Math.round(r.x),w:Math.round(r.width),bottom:Math.round(r.bottom),within:r.x>=0&&r.x+r.width<=390&&r.bottom<=844};})()")
check("GAME-OVER CARD FITS 390x844", fit.get("within"), str(fit))
shot("over_mobile")

time.sleep(1.1)
tapped(195, 700)
s = wait_page("__sprint.state==='playing' && __sprint.dist<6", 9000)
check("TAP-ANYWHERE RESTART (fixed)", s, s)

# pause via HUD button; resume via card button (touch)
pb = rect_of("#pauseBtn")
tapped(pb[0] + pb[2] / 2, pb[1] + pb[3] / 2)
s = wait_page("__sprint.state==='paused' && getComputedStyle(document.getElementById('pauseScreen')).visibility==='visible'")
check("PAUSE BUTTON (touch)", s, s)
rb = rect_of("#resumeBtn")
tapped(rb[0] + rb[2] / 2, rb[1] + rb[3] / 2)
s = wait_page("__sprint.state==='playing'")
check("RESUME (touch)", s, s)

hud = J("({sw:document.documentElement.scrollWidth,hudR:Math.round(document.getElementById('hud').getBoundingClientRect().right),speedTop:Math.round(document.getElementById('speedWrap').getBoundingClientRect().top)})")
check("HUD IN BOUNDS (playing)", hud.get("sw") <= 390 and hud.get("hudR") <= 390 and hud.get("speedTop") < 844, str(hud))
d0 = J("__sprint.dist")
s = wait_page("__sprint.dist>%f" % (d0 + 1), 9000)
check("WORLD PROGRESSES (rAF)", s, "%s -> %s" % (d0, (s or {}).get("dist")))
time.sleep(1.0)
errs = J("__sprint.errors")
check("FINAL ERRORS EMPTY", not errs, str(errs))

RES["fails"] = NFAIL[0]
json.dump(RES, open(f"{OUT}/results_mobile_v3.json", "w"), indent=1)
print("=== %d FAILURES ===" % NFAIL[0])
sys.exit(1 if NFAIL[0] else 0)
