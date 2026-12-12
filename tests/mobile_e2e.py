"""Run with Python Playwright. Default is an isolated local server, --url targets Pages."""
from contextlib import contextmanager
import argparse
import os
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Files(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, *args):
        pass


@contextmanager
def serve(url):
    if url:
        yield url
        return
    with ThreadingHTTPServer(("127.0.0.1", 0), Files) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def run(pw, engine, url, full):
    options = {}
    if path := os.getenv(engine.upper() + "_EXECUTABLE"):
        options["executable_path"] = path
    browser = getattr(pw, engine).launch(**options)
    device = "iPhone 13" if engine == "webkit" else "Pixel 7"
    page = browser.new_page(**pw.devices[device])
    page.set_default_timeout(7500)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    # Observe the actual Web Audio buffer sources, leaving sound generation intact.
    page.add_init_script("""{
      window.played = 0;
      window.touched = false;
      document.addEventListener("touchstart",()=>window.touched=true,{once:true,passive:true});
      const original = AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start = function(...args) {
        const out = original.apply(this, args);
        if(this.buffer && this.buffer.getChannelData(0).some(sample=>Math.abs(sample)>.02))
          window.played++;
        return out;
      };
    }""")
    tap = page.tap
    find = page.locator
    assertion = page.wait_for_function

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"), page.title()
        assert not find("#warning").is_visible()
        assert find("#sequence [aria-current=true]").count() == 1, page.title()
        bad = page.evaluate("""()=>Array.from(document.querySelectorAll('main button, .seqrow small, .seqrow b')).filter(
            n=>n.offsetWidth>0 && n.scrollWidth>n.clientWidth+2).map(n=>n.textContent)""")
        assert not bad, (page.title(),bad)

    def goto(place=""):
        res = page.goto(url + place, wait_until='domcontentloaded')
        if res:
            assert res.status == 200
            assert res.body() == (ROOT / "index.html").read_bytes(), "Published file differs from local build"
        find("#play svg").wait_for()

    try:
        goto()
        print(device, browser.version, page.viewport_size, flush=True)
        assert find("#title").inner_text() == "Open strings"
        fits()
        tap("#guide")
        assert page.evaluate("window.touched")
        assert find("#content h3").count() >= 6
        tap("#close")
        tap("#chart")
        assert find("#grid button").count() == 78
        tap('[data-s="1"][data-f="12"]')
        assert "E5" in find("#hear").inner_text()
        tap("#close")
        tap("#view")
        assert find("#view").get_attribute("aria-pressed") == "false"
        tap('[data-cell="43"]')
        assert find("#pitch").text_content() == "F3"
        tap("#next")
        tap("#prev")
        assert find("#pitch").text_content() == "E2"
        assert page.evaluate('window.played') >= 4
        tap("#tick")
        tap("#loop")
        slider = find("#speed").bounding_box()
        assert slider["height"] >= 36
        page.touchscreen.tap(slider['x']+slider['width']-4,slider['y']+slider['height']/2)
        assert int(find("#speed").input_value()) >= 110
        tap("#play")
        assertion("document.querySelector('#count').textContent==='6 / 6'")
        assertion("document.querySelector('#count').textContent==='1 / 6'")
        tap("#play")
        tap("#loop")
        tap("#tick")
        assert page.evaluate('window.played') >= 11
        print('Passed tuning, fret selection, sound, tempo, loop and pause', flush=True)

        tap("#menu")
        assert find("#content .chapter").count()==6
        assert find("#content [data-lesson]").count()==33
        chapter_ids = find("#content .chapter").evaluate_all("""els=>els.map(el=>Array.from(el.querySelectorAll('[data-lesson]'),b=>b.dataset.lesson))""")
        tap("#close")
        for number,ids in enumerate(chapter_ids):
            for j in (range(len(ids)) if full else [len(ids)-1]):
                tap("#menu")
                chapter = find("#content .chapter").nth(number)
                if chapter.get_attribute("open") is None:
                    chapter.locator("summary").tap()
                button=chapter.locator("[data-lesson]").nth(j)
                title=button.evaluate("el=>el.lastChild.textContent")
                button.tap()
                assert find("#title").inner_text()==title, (title,page.title())
                fits()
                tap("#next")
                tap("#prev")
                if full:
                    tap("#tab")
                    assert find(".score").count()>=1
                    if find("#staff").is_visible():
                        tap("#staff")
                        assert find(".score svg g").count()>0
                    tap("#names")
        print('Passed chapter selection and practice', flush=True)
        tap("#browse")
        assert find("#content .track").count()==17
        assert find("#content .tracktext strong").all_inner_texts().count("Sweet Dreams")==1
        tap("#close")
        for group,total in [('riff',5),('strum',6),('melody',6)]:
            for j in (range(total) if full else [1]):
                tap("#browse")
                tap('[data-filter="'+group+'"]')
                assert find("#content .track").count()==total
                track=find("#content .track").nth(j)
                title=track.locator("strong").inner_text()
                track.tap()
                assert find("#title").inner_text()==title
                fits()
                tap("#next")
                fits()
                tap("#tab")
                assert find(".score").count() >= 1
                if group!='strum':
                    tap("#staff")
                    assert find(".score svg g").count()>0
                tap("#names")
        print('Passed songbook filters and songs', flush=True)
        goto("#sweet-dreams")
        assertion("document.getElementById('title').textContent==='Sweet Dreams'")
        tap("#paired")
        assert find("#pitch").inner_text()=="C5"
        tap("#paired")
        tap("#tab")
        tap("#afterLine")
        assert find("#beforeLine").is_enabled()
        tap("#beforeLine")
        tap("#showAll")
        assert find("#sequence button").count()==16
        tap("#showAll")
        assert find(".score").count()==1
        tap("#play")
        assertion("document.querySelector('#beforeLine').disabled===false")
        assert find("#sequence [aria-current=true]").evaluate('n=>n.getBoundingClientRect().top<innerHeight')
        tap("#play")
        tap("#zh")
        assert page.locator("html").get_attribute("lang")=="zh-CN"
        tap("#browse")
        tap('[data-filter="melody"]')
        find('#content .track').filter(has_text='茉莉花').tap()
        page.reload()
        assert find("#title").inner_text()=="茉莉花"
        assert find("#view").get_attribute('aria-pressed')=='false'
        assert find("#menu").inner_text()=="章节"
        print("Passed paired chords, line tracking, Chinese and saved state",flush=True)

        for width,height in [(320,568),(375,667),(430,932),(844,390)]:
            page.set_viewport_size(dict(width=width,height=height))
            for lang in ('en','zh'):
                tap('#'+lang)
                fits()
                tap('#browse')
                assert find('#panel').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
                tap('#close')
        page.set_viewport_size(dict(width=390,height=760))
        tap("#menu")
        tap("#content [data-quiz]")
        for _ in range(5):
            for answer in "CDEFGAB":
                tap('[data-answer="'+answer+'"]')
                if find('#continue').is_enabled():
                    break
            tap("#continue")
        assert "首次答对" in find("#question").inner_text()
        tap('#close')
        tap('#en')
        goto('#seven-nation-army')
        assertion("document.querySelector('#title').textContent==='Seven Nation Army'")
        assert not errors, errors
        print('PASS',device,'portrait, landscape, quiz, deep links and JS errors',flush=True)
    except Exception:
        print('FAILED',page.url,page.title(),errors,flush=True)
        page.screenshot(path=f'/tmp/{engine}-failure.png')
        raise
    finally:
        browser.close()


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine',choices=['chromium','webkit','both'],default='both')
    parser.add_argument('--url')
    parser.add_argument('--full',action='store_true')
    args=parser.parse_args()
    with serve(args.url) as base, sync_playwright() as pw:
        for eng in (['chromium','webkit'] if args.engine=='both' else [args.engine]):
            run(pw,eng,base,args.full)
