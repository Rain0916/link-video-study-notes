import base64, json, sys, time, urllib.request
import websocket

audio_url = sys.argv[1]
out_path = sys.argv[2]
tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10))
pages = [t for t in tabs if t.get("type") == "page"]
tab = pages[0]
ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=180)
seq = [0]

def cmd(method, params=None):
    seq[0] += 1
    mid = seq[0]
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg

cmd("Page.enable")
cmd("Page.navigate", {"url": "https://www.douyin.com/"})
time.sleep(4)

js = """
fetch(%s).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.arrayBuffer()})
.then(buf=>{const u=new Uint8Array(buf);let s='';const N=16384;
for(let i=0;i<u.length;i+=N){s+=String.fromCharCode.apply(null,u.subarray(i,i+N));}
const b=btoa(s);window.__ab64=b;return b.length;})
.catch(e=>'ERR:'+e.message)
""" % json.dumps(audio_url)

r = cmd("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True})
res = r.get("result", {})
if "exceptionDetails" in res:
    print("EXC", res["exceptionDetails"].get("text"))
    raise SystemExit(1)
length = res.get("result", {}).get("value")
if not isinstance(length, int) or length < 1000:
    print("FETCH_FAIL", length)
    raise SystemExit(1)
print("BASE64_LEN", length, flush=True)

CHUNK = 100000
with open(out_path, "wb") as f:
    for start in range(0, length, CHUNK):
        end = min(start + CHUNK, length)
        rr = cmd("Runtime.evaluate", {
            "expression": "window.__ab64.substring(%d,%d)" % (start, end),
            "returnByValue": True,
        })
        piece = rr.get("result", {}).get("result", {}).get("value")
        if not piece:
            print("CHUNK_FAIL", start)
            raise SystemExit(1)
        f.write(base64.b64decode(piece))
        if (start // CHUNK) % 20 == 0:
            print("PROGRESS", end, "/", length, flush=True)
print("SAVED", out_path, flush=True)
ws.close()
