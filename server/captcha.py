import os, asyncio, re, httpx

KEY = os.getenv("CAPTCHA_KEY", "")
BASE = "https://2captcha.com"

async def detect(pg) -> tuple[str, str] | None:
    """اگر کپچا روی صفحه بود، (نوع، sitekey) را برمی‌گرداند."""
    html = await pg.content()
    for kind, host in (("recaptcha", "recaptcha"), ("hcaptcha", "hcaptcha")):
        if host in html:
            m = re.search(r'data-sitekey="([^"]+)"', html)
            if m:
                return kind, m.group(1)
    return None

async def solve(kind: str, sitekey: str, url: str) -> str | None:
    if not KEY:
        return None
    method = "userrecaptcha" if kind == "recaptcha" else "hcaptcha"
    try:
        async with httpx.AsyncClient(timeout=40) as c:
            r = await c.get(f"{BASE}/in.php", params={
                "key": KEY, "method": method, "googlekey": sitekey,
                "sitekey": sitekey, "pageurl": url, "json": 1})
            j = r.json()
            if j.get("status") != 1:
                return None
            tid = j["request"]
            for _ in range(25):
                await asyncio.sleep(4)
                r2 = await c.get(f"{BASE}/res.php", params={
                    "key": KEY, "action": "get", "id": tid, "json": 1})
                j2 = r2.json()
                if j2.get("status") == 1:
                    return j2["request"]
    except Exception:
        return None
    return None

async def inject(pg, token: str):
    await pg.evaluate("""t => {
        for (const id of ['g-recaptcha-response','h-captcha-response']) {
            let el = document.getElementById(id) || document.querySelector(`[name="${id}"]`);
            if (!el) { el = document.createElement('textarea'); el.id = id; el.name = id;
                       el.style.display = 'none'; document.body.appendChild(el); }
            el.value = t; el.innerHTML = t;
        }
    }""", token)
