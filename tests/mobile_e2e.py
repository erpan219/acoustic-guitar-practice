"""Run with Python Playwright. Default is an isolated local server, --url targets Pages."""
from contextlib import contextmanager
import argparse
import os
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEVICES = {"iphone": "iPhone 13", "ipad": "iPad Pro 11"}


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


def run(pw, browser, profile, url, full):
    device = DEVICES[profile]
    page = browser.new_page(**pw.devices[device])
    portrait = page.viewport_size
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

    def check_demo():
        # Validate each exercise without forcing offscreen canvases to render.
        issues = page.evaluate("""() => {
            const el = id => document.getElementById(id);
            const visible = id => el(id)?.offsetWidth > 0 && el(id).offsetHeight > 0;
            const text = id => el(id).textContent.trim();
            const issues = [];
            for (const id of ['hands','handScene','pickScene','handPlay','handOpacity']) {
                if (!visible(id)) issues.push(id + ' hidden');
            }
            if (el('hands').getBoundingClientRect().top < el('sequence').getBoundingClientRect().bottom - 1)
                issues.push('demo overlaps the lesson');
            if (text('handPitch') !== text('pitch') || text('handCount') !== text('count'))
                issues.push('step out of sync');
            if (!text('handCue') || !text('handAction')) issues.push('missing instructions');
            const sweetDreams = location.hash.startsWith('#sweet-dreams');
            for (const id of ['handRiff','handChords']) {
                if (visible(id) !== sweetDreams) issues.push(id + ' visibility');
            }
            return issues;
        }""")
        assert not issues, (page.url, issues)

    def fits():
        check_demo()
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

    cells = "#neck polygon[data-cell]"

    def check_grid():
        # Measure the actual hit areas in viewport pixels, including SVG transforms.
        boxes = find(cells).evaluate_all("""els=>els.map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect();
            return [el.dataset.cell,x,y,width,height];
        })""")
        grid = {key: box for key, *box in boxes}
        frets = sorted(int(key[1:]) for key in grid if key.startswith("1"))
        assert len(frets) >= 5 and frets == list(range(len(frets))), frets
        assert len(boxes) == len(grid) == 6 * len(frets), boxes
        row_gap = grid["20"][1] - grid["10"][1]
        assert row_gap > 0
        for string in range(1, 7):
            for fret in frets:
                key = f"{string}{fret}"
                x, y, width, height = grid[key]
                assert width > 0 and height > 0, key
                assert abs(x - grid[f"1{fret}"][0]) < .25, (key, x)
                assert abs(y - grid["10"][1] - (string - 1) * row_gap) < .25, (key, y)
                assert abs(height - grid["10"][3]) < .25, (key, height)

    def active_cells(*expected):
        actual = find(cells + '[aria-pressed="true"]').evaluate_all("els=>els.map(el=>el.dataset.cell)")
        assert sorted(actual) == sorted(expected), (actual, expected)

    def press(key, expected_focus):
        page.keyboard.press(key)
        assert page.evaluate("document.activeElement?.dataset.cell") == expected_focus, key
        assert find(cells + '[tabindex="0"]').evaluate("el=>el.dataset.cell") == expected_focus, key

    def check_hands():
        assert page.evaluate("window.scrollY === 0")
        check_grid()
        active_cells("53")
        check_demo()
        opacity = find("#handOpacity")
        assert opacity.input_value() == "100"
        assert find("#handPercent").inner_text() == "100%"
        find("#hands").scroll_into_view_if_needed()
        # Compare the actual pixels of each paused hand before and after the tap.
        # A blank canvas or a slider changing only its label fails this check.
        assertion("""() => {
            const views = ['handScene','pickScene'].map(id => document.getElementById(id));
            if (!views.every(c => c.clientWidth && c.clientHeight)) return false;
            window.handSamples = () => views.map(c => {
                const pixels = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                let total = 0;
                for (let i=0; i<pixels.length; i+=124) total += pixels[i];
                return total;
            });
            window.solid = handSamples();
            return solid.every(value => value > 0);
        }""")
        box = opacity.bounding_box()
        opacity.tap(position={"x": box["width"] / 2, "y": box["height"] / 2})
        value = opacity.input_value()
        assert 20 < int(value) < 100
        assertion("handSamples().every((value,i) => value !== solid[i])")
        page.reload()
        assert opacity.input_value() == value
        opacity.tap(position={"x": box["width"] - 3, "y": box["height"] / 2})
        assert opacity.input_value() == "100"
        tap("#handPlay")
        assertion("document.querySelector('#handCount').textContent==='2 / 16'")
        tap("#handPlay")
        assert find("#play").get_attribute("aria-label") == "Play"
        # A second beat can pass while WebKit dispatches the pause tap.
        assert find("#handCount").inner_text()==find("#count").inner_text()
        tap('#sequence [data-index="1"]')
        tap("#handNext")
        active_cells("30")
        assert find("#handPitch").text_content() == "G3"
        tap("#next")
        assert find("#handCount").text_content() == "4 / 16"
        tap("#handChords")
        active_cells("53", "45")
        assert find("#handPitch").text_content() == "C5"
        assert find("#handCount").text_content() == "1 / 8"
        fits()
        tap("#zh")
        assert "手" in find("#opacityLabel").inner_text()
        tap("#handRiff")
        active_cells("53")
        tap("#en")
        print("Passed dual hand rendering, saved opacity, riff and chord sync", flush=True)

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
        check_grid()
        active_cells("60")
        assert not find("#view").count()
        find(cells + '[data-cell="10"]').focus()
        press("ArrowRight", "11")
        press("ArrowDown", "21")
        press("Enter", "21")
        active_cells("21")
        assert find("#pitch").text_content() == "C4"
        press("ArrowLeft", "20")
        press("ArrowUp", "10")
        press("Space", "10")
        active_cells("10")
        assert find("#pitch").text_content() == "E4"
        tap(cells + '[data-cell="43"]')
        active_cells("43")
        assert find("#pitch").text_content() == "F3"
        tap("#next")
        active_cells("50")
        tap("#prev")
        active_cells("60")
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

        goto("#open-chords")
        assertion("document.querySelector('#title').textContent==='Open chords'")
        check_grid()
        active_cells("60", "52", "42", "30", "20", "10")  # Em
        check_demo()
        tap("#handNext")
        active_cells("50", "42", "32", "21", "10")  # Am skips string 6
        check_demo()
        print('Passed 2D fretboard geometry, keyboard focus and chord selection', flush=True)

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
                check_demo()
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
        check_hands()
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
        check_demo()
        page.reload()
        assert find("#title").inner_text()=="茉莉花"
        assert find("#menu").inner_text()=="章节"
        assert not find("#view").count()
        print("Passed paired chords, line tracking, Chinese and saved state",flush=True)

        sizes = [(320,568),(375,667),(430,932),(844,390)] if profile=="iphone" else [(768,1024),(1194,834)]
        for width,height in sizes:
            page.set_viewport_size(dict(width=width,height=height))
            for lang in ('en','zh'):
                tap('#'+lang)
                fits()
                check_grid()
                tap('[data-songs]:visible')
                assert find('#panel').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
                tap('#close')
        page.set_viewport_size(portrait)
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
        page.screenshot(path=f'/tmp/{profile}-failure.png')
        raise
    finally:
        page.close()


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--device',choices=[*DEVICES,'both'],default='both')
    parser.add_argument('--url')
    parser.add_argument('--full',action='store_true')
    args=parser.parse_args()
    with serve(args.url) as base, sync_playwright() as pw:
        browser = pw.webkit.launch(executable_path=os.getenv("WEBKIT_EXECUTABLE"))
        try:
            for profile in (DEVICES if args.device == 'both' else [args.device]):
                run(pw, browser, profile, base, args.full)
        finally:
            browser.close()
