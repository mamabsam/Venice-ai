import asyncio, imaplib, re, os
from playwright.async_api import async_playwright
import ai, proxy, captcha

IMAP_HOST = os.getenv("IMAP_HOST", "imap.gmail.com")
COD = "https://profile.callofduty.com"
TRIES = 3
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

EMAIL_SEL = ["input[name='email']", "input[type='email']", "#email"]
PASS_SEL = ["input[name='password']", "input[type='password']", "#password"]
CODE_SEL = ["input[name='code']", "input[name='otp']", "input[autocomplete='one-time-code']"]
SUB_SEL = ["button[type='submit']", "input[type='submit']", "#loginBtn", "button.btn-primary"]

async def _fill(pg, goal, value, sels) -> bool:
    for sel in sels:
        try:
            await pg.fill(sel, value, timeout=6000)
            return True
        except Exception:
            continue
    sel = await ai.find_selector(await pg.content(), goal)
    if not sel:
        return False
    try:
        await pg.fill(sel, value, timeout=6000)
        return True
    except Exception:
        return False

async def _click(pg, goal, sels) -> bool:
    for sel in sels:
        try:
            await pg.click(sel, timeout=5000)
            return True
        except Exception:
            continue
    sel = await ai.find_selector(await pg.content(), goal)
    if not sel:
        return False
    try:
        await pg.click(sel, timeout=5000)
        return True
    except Exception:
        return False

async def _solve_captcha(pg) -> bool:
    found = await captcha.detect(pg)
    if not found:
        return False
    kind, sitekey = found
    token = await captcha.solve(kind, sitekey, pg.url)
    if not token:
        return False
    await captcha.inject(pg, token)
    await pg.wait_for_timeout(1200)
    return True

async def _mail_wait(user: str, pwd: str, pattern: str, tries: int = 25) -> str | None:
    for _ in range(tries):
        m = None
        try:
            m = imaplib.IMAP4_SSL(IMAP_HOST, timeout=20)
            m.login(user, pwd)
            m.select("INBOX")
            _, data = m.search(None, "ALL")
            for i in reversed(data[0].split()[-5:]):
                _, raw = m.fetch(i, "(RFC822)")
                hit = re.search(pattern, raw[0][1].decode("utf-8", "ignore"))
                if hit:
                    return hit.group(1)
        except Exception:
            pass
        finally:
            try:
                if m: m.logout()
            except Exception:
                pass
        await asyncio.sleep(2)
    return None

async def _manual(need_code, get_code, tries: int = 120) -> str | None:
    need_code()
    for _ in range(tries):
        c = get_code()
        if c:
            return c
        await asyncio.sleep(1)
    return None

async def _submit(pg) -> None:
    await _click(pg, "submit button", SUB_SEL)
    await pg.wait_for_timeout(5000)
    if "login" in pg.url.lower():
        if await _solve_captcha(pg):
            await _click(pg, "submit button", SUB_SEL)
            await pg.wait_for_timeout(6000)

async def _once(old, new, pw, mode, step, need_code, get_code):
    async with async_playwright() as p:
        b = await p.chromium.launch(
            proxy=proxy.pick(),
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--disable-blink-features=AutomationControlled"])
        try:
            ctx = await b.new_context(locale="en-US", user_agent=UA,
                                      viewport={"width": 412, "height": 915})
            await ctx.add_init_script(
                "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")
            pg = await ctx.new_page()

            step(0)
            await pg.goto(COD + "/login", wait_until="domcontentloaded", timeout=60000)

            step(1)
            logged = False
            if await _fill(pg, "email input", old, EMAIL_SEL):
                await _fill(pg, "password input", pw, PASS_SEL)
                await _submit(pg)
                logged = "login" not in pg.url.lower()

            if not logged:
                step(1, "ریست رمز از طریق ایمیل")
                await pg.goto(COD + "/login/forgot-password", wait_until="domcontentloaded")
                await _fill(pg, "email input", old, EMAIL_SEL)
                await _submit(pg)
                link = await _mail_wait(new, pw, r"(https://profile\.callofduty\.com[^\s\"']*reset[^\s\"']*)")
                if link:
                    await pg.goto(link, wait_until="domcontentloaded")
                    await _fill(pg, "new password input", pw, PASS_SEL)
                    await _submit(pg)
                    logged = "login" not in pg.url.lower()
                if not logged:
                    code = await _manual(need_code, get_code)
                    if not code:
                        return False, "کد تأیید نرسید"
                    await _fill(pg, "verification code input", code, CODE_SEL)
                    await _submit(pg)
                    logged = "login" not in pg.url.lower()
                if not logged:
                    return False, "ورود برقرار نشد — " + await ai.summarize(await pg.content())

            if mode == "email":
                step(2)
                await pg.goto(COD + "/profile/account", wait_until="domcontentloaded")
                await pg.wait_for_timeout(2000)
                step(3)
                if not await _fill(pg, "new email input", new, EMAIL_SEL):
                    return False, "فیلد ایمیل پیدا نشد"
                await _submit(pg)

                step(4)
                code = await _mail_wait(new, pw, r"\b(\d{6})\b")
                if not code:
                    code = await _manual(need_code, get_code)
                if not code:
                    return False, "کد ایمیل جدید خوانده نشد"

                step(5)
                await _fill(pg, "verification code input", code, CODE_SEL)
                await _submit(pg)
            else:
                step(2)
                await pg.goto(COD + "/profile/security", wait_until="domcontentloaded")
                await pg.wait_for_timeout(1800)
                step(3)
                await _fill(pg, "new password input", pw, PASS_SEL)
                await _submit(pg)

            step(6 if mode == "email" else 4)
            await pg.goto(COD + "/profile/account", wait_until="domcontentloaded")
            await pg.wait_for_timeout(2500)
            html = (await pg.content()).lower()
            if mode == "password":
                return True, "رمز اکانت به رمز جدید تغییر کرد"
            return (True, f"اکانت روی {new} ست شد") if new.lower() in html else (False, "تغییر تأیید نشد")
        finally:
            try:
                await b.close()
            except Exception:
                pass

async def run(old, new, pw, mode, step, need_code, get_code):
    last = "ناموفق"
    for _ in range(TRIES):
        try:
            return await _once(old, new, pw, mode, step, need_code, get_code)
        except Exception as e:
            last = str(e)[:140]
            await asyncio.sleep(3)
    return False, f"پس از {TRIES} تلاش: {last}"
