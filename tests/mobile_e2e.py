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
    errors = set()
    page.on("pageerror", lambda e: errors.add(str(e)))
    page.on("console", lambda m: errors.add(m.text) if m.type == "error" else None)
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

    def chord_labels(badges):
        def labels(attribute):
            return find(f"#neck [data-string-{attribute}]").evaluate_all("""(nodes, attr) =>
                nodes.filter(n => n.getBoundingClientRect().width > 0)
                  .map(n => [n.getAttribute(attr), n.textContent.trim()]).sort()
            """, "data-string-" + attribute)
        names = [[str(i), name] for i, name in enumerate("EBGDAE", 1)]
        assert labels("name") == names, labels("name")
        assert labels("badge") == badges, labels("badge")

    def player_labels(playing=False, chinese=False):
        captions, steps = page.evaluate("""() => {
            const el = id => document.getElementById(id);
            return [
                ['play','handPlay'].map(id => el(id).innerText.trim()),
                ['prev','next','handPrev','handNext'].map(id => el(id).getAttribute('aria-label'))
            ];
        }""")
        if chinese:
            assert captions == ["跟弹练习", "观看手型"], captions
            assert all(any('\u4e00' <= ch <= '\u9fff' for ch in s) for s in captions + steps)
        else:
            expected = ["Pause", "Pause"] if playing else ["Play along", "Watch hands"]
            assert captions == expected, captions
        assert all(steps) and len(set(steps)) == 4, steps

    def check_tempo():
        slider = find("#speed")
        def tempo(expected):
            assert int(slider.input_value()) == expected
            assert find("#bpm").inner_text().strip() == f"{expected} BPM"

        tempo(60)
        tap("#slower")
        tempo(55)
        tap("#faster")
        tempo(60)
        box = slider.bounding_box()
        assert box["height"] >= 36
        for x, limit, control in [(2, 30, "#slower"), (box["width"]-2, 120, "#faster")]:
            slider.tap(position={"x": x, "y": box["height"] / 2})
            tempo(limit)
            if find(control).is_enabled():
                tap(control)
                tempo(limit)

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
        # Both canvases must actually animate during playback.
        page.evaluate("window.resting = handSamples()")
        tap("#handPlay")
        assertion("handSamples().every((value,i) => value !== resting[i])")
        tap("#handPlay")
        page.reload()
        assert opacity.input_value() == value
        opacity.tap(position={"x": box["width"] - 3, "y": box["height"] / 2})
        assert opacity.input_value() == "100"
        tap("#handPlay")
        player_labels(playing=True)
        assertion("document.querySelector('#handCount').textContent==='2 / 16'")
        tap("#handPlay")
        player_labels()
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
        player_labels(chinese=True)
        assert "手" in find("#opacityLabel").inner_text()
        tap("#handRiff")
        active_cells("53")
        tap("#en")
        print("Passed dual hand rendering, saved opacity, riff and chord sync", flush=True)

    try:
        goto()
        print(device, browser.version, page.viewport_size, flush=True)
        assert find("#title").inner_text() == "Open strings"
        player_labels()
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
        check_tempo()
        tap("#play")
        player_labels(playing=True)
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
        chord_labels([["1", "0"], ["2", "0"], ["3", "0"], ["6", "0"]])
        check_demo()
        tap("#handNext")
        active_cells("50", "42", "32", "21", "10")  # Am skips string 6
        chord_labels([["1", "0"], ["5", "0"], ["6", "×"]])
        check_demo()
        print('Passed 2D fretboard geometry, keyboard focus and chord selection', flush=True)

        tap("#menu")
        assert find("[data-quiz]").count() == 0
        assert find("#content .chapter").count()==6
        assert find("#content [data-lesson]").count()==33
        chapter_sizes = find("#content .chapter").evaluate_all("""chapters =>
            chapters.map(c => c.querySelectorAll('[data-lesson]').length)""")
        tap("#close")
        # Use real touch in every chapter and song group. For the remaining
        # --full entries, invoke the same UI handlers without WebKit's tap delay.
        def activate(target, touch):
            button = find(target) if isinstance(target, str) else target
            if touch:
                button.tap()
            else:
                button.evaluate("el => el.click()")

        def exercise(button, title, touch):
            activate(button, touch)
            assert find("#title").inner_text() == title, (title, page.title())
            fits()
            activate("#next", touch)
            check_demo()
            activate("#prev", touch)
            activate("#tab", touch)
            assert find(".score").count() >= 1
            if find("#staff").is_visible():
                activate("#staff", touch)
                assert find(".score svg g").count() > 0
            activate("#names", touch)

        for number, size in enumerate(chapter_sizes):
            for j in (range(size) if full else [size - 1]):
                touch = j == size - 1
                activate("#menu", touch)
                chapter = find("#content .chapter").nth(number)
                if chapter.get_attribute("open") is None:
                    activate(chapter.locator("summary"), touch)
                button = chapter.locator("[data-lesson]").nth(j)
                exercise(button, button.evaluate("el => el.lastChild.textContent"), touch)
        print('Passed chapter selection and practice', flush=True)
        tap("#browse")
        assert find("#content .track").count() == 17
        assert find("#content .tracktext strong").all_inner_texts().count("Sweet Dreams") == 1
        tap("#close")
        for group, total in [('riff', 5), ('strum', 6), ('melody', 6)]:
            for j in (range(total) if full else [1]):
                touch = j == 1
                activate("#browse", touch)
                activate(f'[data-filter="{group}"]', touch)
                assert find("#content .track").count() == total
                track = find("#content .track").nth(j)
                exercise(track, track.locator("strong").inner_text(), touch)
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
        tap('#en')
        goto('#jingle-bells')
        assertion("document.querySelector('#title').textContent==='Jingle Bells'")
        tap("#advance")
        assert find("#panel").is_visible() and find("#content .track").count() == 17
        tap("#close")
        goto('#seven-nation-army')
        assertion("document.querySelector('#title').textContent==='Seven Nation Army'")
        assert not errors, errors
        print('PASS',device,'portrait, landscape, songbook navigation and deep links',flush=True)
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
