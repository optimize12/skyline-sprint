#!/usr/bin/env python3
"""Skyline Sprint mobile-viewport verification: own headless Chrome at 390x844, CDP-driven."""
import json, time, base64, urllib.request, sys
import websocket

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9223
W, H = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (390, 844)
OUT = sys.argv[4] if len(sys.argv) > 4 else "/opt/data/skyline-sprint/verify"
URL = "https://optimize12.github.io/skyline-sprint/"
RES = {"viewport": [W, H]}
ok = lambda c: "PASS" if c else "FAIL"

info = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=10))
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
    p = f"{OUT}/{name}.png"; open(p, "wb").write(base64.b64decode(d["data"])); RES[name] = p; return p
def tap(x, y):
    cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
def swipe(x0, y0, x1, y1, steps=6):
    cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x0, "y": y0}])
    for i in range(1, steps + 1):
        cmd("Input.dispatchTouchEvent", type="touchMove",
            touchPoints=[{"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}])
    cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])

cmd("Page.enable"); cmd("Runtime.enable")
cmd("Page.navigate", url=URL)
for _ in range(40):
    try:
        if evs("window.__sprint && __sprint.state"): break
    except Exception: pass
    time.sleep(0.3)
time.sleep(2.6)

geo = J("({vw:innerWidth,vh:innerHeight,portrait:innerHeight>innerWidth,sw:document.documentElement.scrollWidth,state:__sprint.state,errors:__sprint.errors})")
RES["geo"] = geo
print("GEO:", geo, ok(geo["vw"] == W and geo["portrait"] and geo["sw"] <= W and geo["state"] == "menu" and not geo["errors"]))
shot("menu_mobile")

rect = J("(()=>{const r=document.getElementById('startBtn').getBoundingClientRect();return [r.x,r.y,r.width,r.height];})()")
tap(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2); time.sleep(1.0)
s1 = J("({state:__sprint.state,audio:__sprint.audio})")
RES["start"] = s1; print("TAP START:", s1, ok(s1["state"] == "playing"))

sw1 = J("__sprint.lane")
swipe(320, 520, 120, 520); time.sleep(1.0)
sw = J("({lane:__sprint.lane,x:__sprint.x})")
RES["swipe_left"] = {"fromLane": sw1, **sw}; print("SWIPE LEFT:", RES["swipe_left"], ok(sw["lane"] == 0 and sw["x"] < -1.9))

tap(320, 620); time.sleep(0.9)
tR = J("({lane:__sprint.lane,x:__sprint.x})")
RES["tap_right"] = tR; print("TAP RIGHT->1:", tR, ok(tR["lane"] == 1 and abs(tR["x"]) < 0.3))
tap(90, 620); time.sleep(0.9)
tL = J("({lane:__sprint.lane,x:__sprint.x})")
RES["tap_left"] = tL; print("TAP LEFT->0:", tL, ok(tL["lane"] == 0 and tL["x"] < -1.9))
tap(320, 620); time.sleep(0.9)
tR2 = J("({lane:__sprint.lane})")
RES["tap_right2"] = tR2; print("TAP RIGHT->1 again:", tR2, ok(tR2["lane"] == 1))

e0 = J("__sprint.energy")
evs(f"__sprint.qa.ring(1,-6)"); time.sleep(1.6)
e1 = J("__sprint.energy")
RES["ring"] = [e0, e1]; print("RING PICKUP:", e0, "->", e1, ok(e1 == e0 + 1))
shot("playing_mobile")

evs("__sprint.qa.barrier(1,-12)"); time.sleep(3.2)
ov = J("({state:__sprint.state,vis:getComputedStyle(document.getElementById('gameOverScreen')).visibility,hidden:document.getElementById('gameOverScreen').classList.contains('hidden')})")
RES["over"] = ov; print("CRASH->OVER+OVERLAY:", ov, ok(ov["state"] == "over" and ov["vis"] == "visible" and not ov["hidden"]))
fit = J("(()=>{const r=document.querySelector('#gameOverScreen .card').getBoundingClientRect();return {x:Math.round(r.x),w:Math.round(r.width),bottom:Math.round(r.bottom),within:r.x>=0&&r.x+r.width<=innerWidth&&r.bottom<=innerHeight};})()")
print("CARD FITS:", fit, ok(fit["within"])); RES["card_fit"] = fit
shot("over_mobile")

time.sleep(0.9)
tap(195, 700); time.sleep(1.0)
rs = J("({state:__sprint.state,dist:__sprint.dist})")
RES["tap_restart"] = rs; print("TAP RESTART:", rs, ok(rs["state"] == "playing" and rs["dist"] < 3.5))

# pause via HUD button, resume via overlay button (touch coordinates)
pb = J("(()=>{const r=document.getElementById('pauseBtn').getBoundingClientRect();return [r.x,r.y,r.width,r.height];})()")
tap(pb[0] + pb[2] / 2, pb[1] + pb[3] / 2); time.sleep(0.7)
pz = J("({state:__sprint.state,vis:getComputedStyle(document.getElementById('pauseScreen')).visibility})")
RES["pause_btn"] = pz; print("PAUSE BUTTON:", pz, ok(pz["state"] == "paused" and pz["vis"] == "visible"))
rb = J("(()=>{const r=document.getElementById('resumeBtn').getBoundingClientRect();return [r.x,r.y,r.width,r.height];})()")
tap(rb[0] + rb[2] / 2, rb[1] + rb[3] / 2); time.sleep(0.7)
rz = J("__sprint.state")
RES["resume"] = rz; print("RESUME:", rz, ok(rz == "playing"))

hud = J("({sw:document.documentElement.scrollWidth,hudR:Math.round(document.getElementById('hud').getBoundingClientRect().right),speedTop:Math.round(document.getElementById('speedWrap').getBoundingClientRect().top)})")
RES["hud"] = hud; print("HUD BOUNDS:", hud, ok(hud["sw"] <= W and hud["hudR"] <= W and hud["speedTop"] < H))

d0 = jsd = J("__sprint.dist"); time.sleep(1.6)
d1 = J("__sprint.dist")
RES["raf"] = [d0, d1]; print("RAF PROGRESS:", d0, "->", d1, ok(d1 > d0))

errs = J("__sprint.errors")
RES["errors"] = errs; print("ERRORS:", errs, ok(not errs))

json.dump(RES, open(f"{OUT}/results_{W}x{H}.json", "w"), indent=1)
print("RESULTS SAVED", f"{OUT}/results_{W}x{H}.json")
