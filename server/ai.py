import os, json, httpx

KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

async def find_selector(html: str, goal: str) -> str | None:
    if not KEY:
        return None
    prompt = (
        "You repair broken Playwright selectors on an account/login page. "
        f"Goal: {goal}. Return ONLY JSON: {{\"selector\":\"css selector\"}}. "
        "Prefer stable attributes: name, id, type, aria-label. HTML:\n" + html[:3000]
    )
    try:
        async with httpx.AsyncClient(timeout=25) as c:
            r = await c.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {KEY}"},
                json={"model": MODEL, "temperature": 0,
                      "response_format": {"type": "json_object"},
                      "messages": [{"role": "user", "content": prompt}]},
            )
        return json.loads(r.json()["choices"][0]["message"]["content"]).get("selector")
    except Exception:
        return None

async def summarize(html: str) -> str:
    if not KEY:
        return ""
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {KEY}"},
                json={"model": MODEL, "max_tokens": 60,
                      "messages": [{"role": "user", "content":
                        "در یک جمله فارسی بگو این صفحه چه وضعیتی دارد: " + html[:2500]}]},
            )
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return ""
