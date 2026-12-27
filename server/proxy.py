import os, random

POOL = [p.strip() for p in os.getenv("PROXIES", "").split(",") if p.strip()]

def pick() -> dict | None:
    if not POOL:
        return None
    p = random.choice(POOL)
    if p.startswith("socks"):
        return {"server": p}
    host, _, port = p.partition(":")
    if not port:
        return {"server": p}
    return {"server": f"http://{host}:{port}"}
