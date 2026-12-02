#!/usr/bin/env python3
"""Focused re-run: deterministic collision -> game over -> tap restart, with wall-clock window
scaled to headless rendering slowdown (clean runway guarantees no natural kill before ~30s)."""
import json, time, urllib.request, sys
import websocket

URL = "https://optimize12.github.io/skyline-sprint/"
RES = {"name": "collision-retry"}; NFAIL = [0]
ok = lambda c: "PASS" if c else "FAIL"
def check(name, res, detail=""):
    cond = bool(res.get("met")) if isinstance(res, dict) else bool(res)
    if not cond: NFAIL[0] += 1
    print(name + ":", ok(cond), detail)
    RES[name] = {"pass": cond, "detail": str(detail)}

info = json.load(urllib.request.urlopen("http://127.0.0.1:9223/json", timeout=10))
page = [t for t in info if t.get("type") == "page"][0]
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=30, suppress_origin=True)
_n = [0]
def cmd(method, **p):
    _n[0] += 1; mid = _n[0]
    ws.send(json.dumps({"id": mid, "method": method, "params": p}))
    while True:
        m = json.loads(ws.recv())
        if m.get("id") == mid:
            if "error" in m: raise RuntimeError(m["error"])
            return m.get("result")
def evs(expr, await_promise=False, timeout_ms=10000):
    r = cmd("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
    return r.get("result", {}).get("value")
def J(expr):
    v = evs("JSON.stringify(" + expr + ")")
    return v if v is None else json.loads(v)
def wait_page(pred, timeout=25000):
    expr = ("(async()=>{const t0=performance.now();let v=null;"
            "while(performance.now()-t0<%d){try{v={state:__sprint.state,lane:__sprint.lane,x:+__sprint.x.toFixed(2),dist:+__sprint.dist.toFixed(1)};"
            "if(%s){v.met=true;return JSON.stringify(v);}}catch(e){v={err:String(e).slice(0,80)}}"
            "await new Promise(r=>requestAnimationFrame(r));}v.met=false;return JSON.stringify(v);})()") % (timeout, pred)
    raw = evs(expr, await_promise=True, timeout_ms=timeout + 3000)
    return json.loads(raw) if isinstance(raw, str) else raw
def runway():
    expr = ("(async()=>{const t0=performance.now();"
            "while(performance.now()-t0<15000){"
            "if(__sprint.qa.hazards(-55).length===0){return JSON.stringify({met:true});}"
            "await new Promise(r=>requestAnimationFrame(r));}"
            "return JSON.stringify({met:false});})()")
    raw = evs(expr, await_promise=True, timeout_ms=17000)
    return json.loads(raw) if isinstance(raw, str) else raw
def tapped(x, y):
    cmd("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    cmd("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])

cmd("Page.enable"); cmd("Runtime.enable")
cmd("Page.navigate", url=URL)
g = wait_page("__sprint && __sprint.state==='menu'", 20000); check("LOAD menu", g)
r = J("(()=>{const b=document.getElementById('startBtn').getBoundingClientRect();return [Math.round(b.x+b.width/2),Math.round(b.y+b.height/2)];})()")
tapped(r[0], r[1])
s = wait_page("__sprint.state==='playing'"); check("START", s)
s = wait_page("__sprint.lane===1 && Math.abs(__sprint.x)<0.1"); check("SETTLE LANE 1", s)
s = runway(); check("CLEAN RUNWAY", s, str(s))
lp = J("__sprint.lane")
d0 = J("__sprint.dist")
snap = evs("__sprint.qa.barrier(%d,-12); JSON.stringify({spawned:__sprint.qa.hazards(-40)})" % int(lp), )
check("BARRIER SPAWNED IN PLAYER LANE %s" % lp, snap is not None and "-12" in str(snap), str(snap))
s = wait_page("__sprint.state==='over'", 40000)
check("COLLISION -> GAME OVER (deterministic)", s, f"lane={lp} startDist={d0}")
b1 = J("__sprint.best")
seen = wait_page("(()=>{const gc=document.getElementById('gameOverScreen');return getComputedStyle(gc).visibility==='visible';})()", 6000)
check("OVERLAY VISIBLE", seen)
time.sleep(1.2)
tapped(195, 700)
s = wait_page("__sprint.state==='playing' && __sprint.dist<6", 12000)
check("TAP RESTART", s, s)
time.sleep(1.0)
errs = J("__sprint.errors")
check("ERRORS EMPTY", not errs, str(errs))
json.dump(RES, open("/opt/data/skyline-sprint/verify/results_collision_retry.json", "w"), indent=1)
print("=== %d FAILURES ===" % NFAIL[0]); sys.exit(1 if NFAIL[0] else 0)
