import os, uuid, json, asyncio
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import changer

KEY = os.getenv("DEVICE_KEY", "change-me")
DB = Path("/data/state.json") if Path("/data").exists() else Path("state.json")

app = FastAPI(title="SAM Shadow Switch")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_headers=["*"], allow_methods=["*"])

def load() -> dict:
    try:
        return json.loads(DB.read_text())
    except Exception:
        return {"count": 0, "device": ""}

def save(s: dict) -> None:
    DB.parent.mkdir(parents=True, exist_ok=True)
    DB.write_text(json.dumps(s))

class Req(BaseModel):
    emailNow: str
    emailNew: str
    passNew: str

class Code(BaseModel):
    code: str

JOBS: dict = {}

@app.get("/health")
def health(): return {"ok": True}

@app.get("/count")
def count(): return str(load().get("count", 0))

@app.post("/bind")
def bind(x_device: str = Header(default="")):
    if not x_device: raise HTTPException(400, "no device")
    s = load()
    if not s.get("device"):
        s["device"] = x_device; save(s); return {"ok": True}
    if s["device"] != x_device: raise HTTPException(403, "locked")
    return {"ok": True}

@app.post("/reset-device")
def reset(k: str = ""):
    if k != KEY: raise HTTPException(403, "bad key")
    s = load(); s["device"] = ""; save(s); return {"ok": True}

@app.post("/switch")
def switch(r: Req, x_device: str = Header(default="")):
    s = load()
    if s.get("device") and s["device"] != x_device: raise HTTPException(403, "locked")
    mode = "password" if r.emailNow.strip().lower() == r.emailNew.strip().lower() else "email"
    jid = uuid.uuid4().hex
    JOBS[jid] = {"step": 0, "status": "run", "msg": "", "needCode": False,
                 "code": None, "mode": mode}
    asyncio.create_task(run_job(jid, r, mode))
    return {"id": jid, "mode": mode}

@app.get("/job/{jid}")
def job(jid: str):
    j = JOBS.get(jid)
    if not j: raise HTTPException(404, "no job")
    return j

@app.post("/code/{jid}")
async def code(jid: str, c: Code):
    if jid in JOBS: JOBS[jid]["code"] = c.code.strip()
    return {"ok": True}

async def run_job(jid: str, r: Req, mode: str):
    j = JOBS[jid]
    def step(n: int, msg: str = ""):
        j["step"] = n
        if msg: j["msg"] = msg
    def need_code():
        j["needCode"] = True
        j["status"] = "wait"
    try:
        ok, msg = await changer.run(r.emailNow.strip(), r.emailNew.strip(), r.passNew, mode,
                                    step, need_code, lambda: JOBS[jid].get("code"))
        j["status"] = "ok" if ok else "fail"
        j["msg"] = msg
        if ok:
            s = load(); s["count"] = s.get("count", 0) + 1; save(s)
    except Exception as e:
        j["status"] = "fail"; j["msg"] = str(e)[:180]
