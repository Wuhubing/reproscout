"""Record genuine screen captures of the real ReproScout app for the final video.

Headless Chromium (Playwright) at a 1280x720 CSS viewport, launched with
--force-device-scale-factor=1.5, so
every captured frame is 1920x1080 and text is enlarged for reading in the video. Frames come
from the Chrome DevTools screencast (JPEG, quality 92) with their own timestamps; nothing is
mocked. The only additions drawn on the page are a cursor arrow, a click ripple and an outline
highlight (pointer-events: none overlays), so viewers can follow the actions.

Usage (servers must already be running; see docs/final-video-script.md, "Recordings"):

    uv run --with playwright python scripts/video/capture_demo.py OUT_DIR \
        --app http://127.0.0.1:8771 --study http://127.0.0.1:8772 \
        --report-completed COMPLETED/report.html --report-blocked BLOCKED/report.html

Writes OUT_DIR/<clip>/frames/*.jpg, OUT_DIR/<clip>/frames.json (timestamps) and
OUT_DIR/<clip>/beats.json (start and settled time of each action, seconds from clip start).
"""

import argparse
import asyncio
import base64
import json
import time
from pathlib import Path

from playwright.async_api import async_playwright

OVERLAY = r"""
(() => {
  if (window.__rsOverlay) return; window.__rsOverlay = true;
  const add = () => {
    const c = document.createElement('div');
    c.id = '__rs_cursor';
    c.style.cssText = 'position:fixed;left:-50px;top:-50px;width:26px;height:26px;z-index:2147483647;'
      + 'pointer-events:none;transition:none;';
    c.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 2 L3 21 L8.5 16 L12 24 L15.5 22.5 '
      + 'L12 14.8 L19.5 14.8 Z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    document.documentElement.appendChild(c);
    document.addEventListener('mousemove', e => { c.style.left = (e.clientX - 3) + 'px'; c.style.top = (e.clientY - 2) + 'px'; }, true);
    document.addEventListener('mousedown', e => {
      const r = document.createElement('div');
      r.style.cssText = `position:fixed;left:${e.clientX - 18}px;top:${e.clientY - 18}px;width:36px;height:36px;`
        + 'border-radius:50%;border:3px solid rgba(124,58,237,.9);background:rgba(124,58,237,.18);'
        + 'z-index:2147483646;pointer-events:none;transform:scale(.4);opacity:1;'
        + 'transition:transform .45s ease-out, opacity .6s ease-out;';
      document.documentElement.appendChild(r);
      requestAnimationFrame(() => { r.style.transform = 'scale(1.5)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 800);
    }, true);
  };
  if (document.documentElement) add(); else document.addEventListener('DOMContentLoaded', add);
  window.__rsHighlight = (el, pad = 6) => {
    document.querySelectorAll('.__rs_hl').forEach(x => x.remove());
    if (!el) return;
    const b = el.getBoundingClientRect();
    const h = document.createElement('div');
    h.className = '__rs_hl';
    h.style.cssText = `position:fixed;left:${b.left - pad}px;top:${b.top - pad}px;width:${b.width + 2 * pad}px;`
      + `height:${b.height + 2 * pad}px;border:3px solid #f59e0b;border-radius:10px;z-index:2147483645;`
      + 'pointer-events:none;box-shadow:0 0 0 4px rgba(245,158,11,.18);opacity:0;transition:opacity .35s;';
    document.documentElement.appendChild(h);
    requestAnimationFrame(() => { h.style.opacity = '1'; });
  };
  window.__rsClearHighlight = () => document.querySelectorAll('.__rs_hl').forEach(x => x.remove());
})();
"""


class Clip:
    def __init__(self, out: Path, name: str, page):
        self.dir = out / name
        (self.dir / "frames").mkdir(parents=True, exist_ok=True)
        self.page = page
        self.frames, self.beats = [], []
        self.t0 = None
        self.cdp = None
        self.mouse = (640, 360)

    async def start(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._frame)
        await self.cdp.send(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080},
        )
        self.t0 = time.time()
        await self.page.mouse.move(*self.mouse)
        await asyncio.sleep(0.6)

    async def restart(self):
        """Re-attach the screencast after a navigation (the renderer may change)."""
        try:
            await self.cdp.send("Page.stopScreencast")
        except Exception:
            pass
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._frame)
        await self.cdp.send(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080},
        )

    def _frame(self, params):
        ts = params["metadata"]["timestamp"]
        i = len(self.frames)
        path = self.dir / "frames" / f"{i:05d}.jpg"
        path.write_bytes(base64.b64decode(params["data"]))
        self.frames.append({"file": path.name, "t": ts - self.t0 if self.t0 else 0.0})
        asyncio.ensure_future(
            self.cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})
        )

    def now(self):
        return time.time() - self.t0

    async def beat(self, name, coro, settle=0.9):
        start = self.now()
        await coro
        await asyncio.sleep(settle)
        self.beats.append({"name": name, "start": round(start, 3), "settled": round(self.now(), 3)})
        await asyncio.sleep(0.8)  # static hold; assembly extends or trims holds

    async def move_to(self, locator, click=False, steps=28):
        box = await locator.bounding_box()
        x, y = box["x"] + min(box["width"] / 2, 160), box["y"] + box["height"] / 2
        await self.page.mouse.move(x, y, steps=steps)
        self.mouse = (x, y)
        await asyncio.sleep(0.25)
        if click:
            await self.page.mouse.down()
            await asyncio.sleep(0.08)
            await self.page.mouse.up()

    async def highlight(self, locator, pad=6):
        h = await locator.element_handle()
        await self.page.evaluate("([el, pad]) => window.__rsHighlight(el, pad)", [h, pad])

    async def clear(self):
        await self.page.evaluate("() => window.__rsClearHighlight && window.__rsClearHighlight()")

    async def smooth_scroll(self, y, el=None, wait=1.1):
        if el is None:
            await self.page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'smooth'}})")
        else:
            h = await el.element_handle()
            await self.page.evaluate("([e, y]) => e.scrollTo({top: y, behavior: 'smooth'})", [h, y])
        await asyncio.sleep(wait)

    async def finish(self):
        await asyncio.sleep(0.5)
        await self.cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.3)
        (self.dir / "frames.json").write_text(json.dumps(self.frames, indent=1))
        (self.dir / "beats.json").write_text(
            json.dumps(
                {"url": self.page.url, "beats": self.beats, "end": round(self.now(), 3)}, indent=2
            )
        )
        print(
            self.dir.name, len(self.frames), "frames", [b["name"] for b in self.beats], flush=True
        )


async def new_page(browser):
    ctx = await browser.new_context(viewport={"width": 1280, "height": 720})
    await ctx.add_init_script(OVERLAY)
    return await ctx.new_page()


async def clip_completed_app(browser, out, app):
    page = await new_page(browser)
    await page.goto(app + "/")
    await page.get_by_text("Diabetes regression — scikit-learn").first.click()
    await page.wait_for_timeout(1500)
    c = Clip(out, "completed-app", page)
    await c.start()
    c.beats.append({"name": "open", "start": 0.0, "settled": round(c.now(), 3)})
    await asyncio.sleep(1.0)
    q2 = page.get_by_text("What test mean squared error does the original example print?").first
    await c.beat("q2", c.move_to(q2, click=True), settle=1.0)
    line3 = page.get_by_text("Mean squared error: 2548.07").first
    await c.beat(
        "line3", _seq(c.move_to(line3), c.highlight(line3.locator("xpath=.."), pad=4)), settle=0.8
    )
    await c.clear()
    tab = page.get_by_role("tab", name="Source integrity")
    await c.beat("source-tab", c.move_to(tab, click=True), settle=0.8)
    box = page.get_by_text("Original inputs unchanged").first
    await c.beat("source-unchanged", c.highlight(box.locator("xpath=../.."), pad=4), settle=0.6)
    await c.finish()
    await page.context.close()


async def _seq(*coros):
    for co in coros:
        await co


async def clip_completed_offline(browser, out, report):
    page = await new_page(browser)
    await page.goto("file://" + report)
    await page.wait_for_timeout(800)
    c = Clip(out, "completed-offline", page)
    await c.start()
    c.beats.append({"name": "report-top", "start": 0.0, "settled": round(c.now(), 3)})
    await asyncio.sleep(1.0)
    link = page.locator('a[href="artifacts/step-003.stdout.txt.html#L3"]').first
    y = await page.evaluate(
        "(e) => e.getBoundingClientRect().top + window.scrollY - 260", await link.element_handle()
    )
    await c.beat("scroll-q2", c.smooth_scroll(y), settle=0.4)
    row = link.locator("xpath=ancestor::tr")
    await c.beat("q2-row", c.highlight(row, pad=2), settle=0.6)
    await c.move_to(link)
    await c.clear()
    start = c.now()
    await page.mouse.down()
    await asyncio.sleep(0.08)
    async with page.expect_navigation():
        await page.mouse.up()
    await page.wait_for_timeout(300)
    await c.restart()
    await page.mouse.move(*c.mouse)
    await asyncio.sleep(0.9)
    c.beats.append({"name": "stdout-line3", "start": round(start, 3), "settled": round(c.now(), 3)})
    # the report's own #L3 target highlight marks the cited line
    await asyncio.sleep(1.5)
    await c.finish()
    await page.context.close()


async def clip_blocked_app(browser, out, app):
    page = await new_page(browser)
    await page.goto(app + "/")
    await page.get_by_text("External-cohort validation — blocked fixture").first.click()
    await page.wait_for_timeout(1500)
    c = Clip(out, "blocked-app", page)
    await c.start()
    c.beats.append({"name": "open", "start": 0.0, "settled": round(c.now(), 3)})
    await asyncio.sleep(1.0)
    callout = page.locator("#study-blocker")
    await c.beat(
        "blocker",
        _seq(c.move_to(callout.locator("b").first), c.highlight(callout, pad=4)),
        settle=0.6,
    )
    await c.clear()
    inspector = page.get_by_text("Evidence inspector").first
    y = await page.evaluate(
        "(e) => e.getBoundingClientRect().top + window.scrollY - 80",
        await inspector.element_handle(),
    )
    await c.beat("scroll-inspector", c.smooth_scroll(y), settle=0.3)
    select = page.locator(".evidence-controls select").first
    await c.move_to(select, click=False)
    await page.mouse.down()
    await page.mouse.up()
    await page.keyboard.press("Escape")
    start = c.now()
    await select.select_option(label="step-003.stdout.txt")
    await asyncio.sleep(1.0)
    c.beats.append(
        {"name": "partial-stdout", "start": round(start, 3), "settled": round(c.now(), 3)}
    )
    code = page.get_by_text("not found; downloading").first
    await c.highlight(code.locator("xpath=.."), pad=3)
    await asyncio.sleep(1.2)
    await c.clear()
    start = c.now()
    # Q2's citation is the same stderr line; selecting the question reopens it in the inspector.
    q2 = page.get_by_text("What external validation mean squared error").first
    await c.move_to(q2, click=True)
    await asyncio.sleep(0.6)
    # stderr line 43, the line the blocker cites (line 22 is an earlier socket error)
    err = (
        page.locator(
            "xpath=//*[not(*) and starts-with(normalize-space(.), 'urllib.error.URLError')]"
        )
        .filter(has_not_text="During")
        .locator("visible=true")
        .last
    )
    scroller = await page.evaluate_handle(
        """(el) => { let p = el.parentElement; while (p && !(p.scrollHeight > p.clientHeight + 4 &&
             /(auto|scroll)/.test(getComputedStyle(p).overflowY))) p = p.parentElement; return p; }""",
        await err.element_handle(),
    )
    has_scroller = await page.evaluate("(p) => !!p", scroller)
    if has_scroller:
        target = await page.evaluate(
            "([p, el]) => el.getBoundingClientRect().top - p.getBoundingClientRect().top + p.scrollTop - 90",
            [scroller, await err.element_handle()],
        )
        await page.evaluate(
            "([p, y]) => p.scrollTo({top: y, behavior: 'smooth'})", [scroller, target]
        )
    else:
        await err.scroll_into_view_if_needed()
    await asyncio.sleep(1.2)
    # then scroll the page so the cited line sits in the lower half of the window
    y = await page.evaluate(
        "(e) => e.getBoundingClientRect().top + window.scrollY - 470", await err.element_handle()
    )
    await c.smooth_scroll(y, wait=1.0)
    await c.move_to(err)
    await c.highlight(err.locator("xpath=.."), pad=3)
    await asyncio.sleep(0.6)
    c.beats.append({"name": "error-line", "start": round(start, 3), "settled": round(c.now(), 3)})
    await asyncio.sleep(1.2)
    await c.clear()
    start = c.now()
    await c.smooth_scroll(0, wait=1.1)
    nxt = callout.locator("p").first
    await c.move_to(nxt)
    await c.highlight(nxt, pad=6)
    await asyncio.sleep(0.6)
    c.beats.append({"name": "next-action", "start": round(start, 3), "settled": round(c.now(), 3)})
    await asyncio.sleep(1.5)
    await c.finish()
    await page.context.close()


async def clip_blocked_offline(browser, out, report):
    """The blocked export opened offline: its stderr citation lands on line 43.

    (In the web app the evidence panel is sticky and taller than the 720 px window, so the
    cited line near the end of the traceback cannot be scrolled into view there.)
    """
    page = await new_page(browser)
    await page.goto("file://" + report)
    await page.wait_for_timeout(800)
    c = Clip(out, "blocked-offline", page)
    await c.start()
    c.beats.append({"name": "report-top", "start": 0.0, "settled": round(c.now(), 3)})
    await asyncio.sleep(0.6)
    link = page.locator('a[href="artifacts/step-003.stderr.txt.html#L43"]').first
    await c.move_to(link)
    start = c.now()
    await page.mouse.down()
    await asyncio.sleep(0.08)
    async with page.expect_navigation():
        await page.mouse.up()
    await page.wait_for_timeout(300)
    await c.restart()
    await page.mouse.move(900, 600)
    await asyncio.sleep(0.9)
    c.beats.append(
        {"name": "stderr-line43", "start": round(start, 3), "settled": round(c.now(), 3)}
    )
    await asyncio.sleep(1.5)
    await c.finish()
    await page.context.close()


async def clip_study(browser, out, study):
    page = await new_page(browser)
    await page.goto(study + "/")
    await page.wait_for_timeout(1200)
    c = Clip(out, "study", page)
    await c.start()
    c.beats.append({"name": "start-page", "start": 0.0, "settled": round(c.now(), 3)})
    await asyncio.sleep(0.8)
    checklist = page.get_by_text("Review checklist (the same for every case)").first
    y = await page.evaluate(
        "(e) => e.getBoundingClientRect().top + window.scrollY - 120",
        await checklist.element_handle(),
    )
    await c.beat("checklist", c.smooth_scroll(y), settle=0.5)
    inp = page.locator("input").first
    await inp.scroll_into_view_if_needed()
    await c.move_to(inp, click=True)
    await page.keyboard.type("demo-capture", delay=45)
    btn = page.get_by_text("I agree, start the review").first
    await c.move_to(btn, click=True)
    start = c.now()
    await page.wait_for_timeout(1500)
    await page.evaluate("window.scrollTo(0, 0)")
    await asyncio.sleep(0.6)
    c.beats.append({"name": "case-1", "start": round(start, 3), "settled": round(c.now(), 3)})
    strip = page.get_by_text("ORIGINAL EXECUTION", exact=False).first
    await c.beat("status-strip", c.highlight(strip.locator("xpath=../.."), pad=6), settle=0.5)
    await c.clear()
    cl = page.get_by_text("The same steps for every case").first
    await c.beat(
        "case-checklist",
        _seq(c.move_to(cl), c.highlight(cl.locator("xpath=../.."), pad=4)),
        settle=0.6,
    )
    await c.finish()
    await page.context.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--app", default="http://127.0.0.1:8771")
    ap.add_argument("--study", default="http://127.0.0.1:8772")
    ap.add_argument("--report-completed", required=True)
    ap.add_argument("--report-blocked", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = {
        "completed-app": lambda b: clip_completed_app(b, a.out, a.app),
        "completed-offline": lambda b: clip_completed_offline(b, a.out, a.report_completed),
        "blocked-app": lambda b: clip_blocked_app(b, a.out, a.app),
        "blocked-offline": lambda b: clip_blocked_offline(b, a.out, a.report_blocked),
        "study": lambda b: clip_study(b, a.out, a.study),
    }
    async with async_playwright() as p:
        # The screencast ignores emulated scale factors; a forced device scale factor renders
        # true 1920x1080 frames for the 1280x720 CSS viewport.
        browser = await p.chromium.launch(args=["--force-device-scale-factor=1.5"])
        for name, job in jobs.items():
            if not a.only or name in a.only:
                await job(browser)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
