# Six Strings · 木吉他练习

[Start practicing](https://erpan219.github.io/acoustic-guitar-practice/) · [Chapters / 章节](https://erpan219.github.io/acoustic-guitar-practice/#chapters) · [Songbook / 曲库](https://erpan219.github.io/acoustic-guitar-practice/#songs)

An English and Simplified Chinese practice page for standard-tuned acoustic guitar. Open `index.html` in a modern browser. The lessons, notation, illustrations and synthesized audio are self-contained. No account, microphone, build or installation is required.

本页适用于标准调弦的六弦木吉他。用浏览器打开 `index.html`，点击右上角的「中文」即可切换语言。音频和图示由浏览器生成，无需安装软件、注册或使用麦克风。

## Course · 课程

| Chapter | Topic | 主题 | Lessons |
| --- | --- | --- | ---: |
| 1 | First notes | 基础音符 | 6 |
| 2 | Reading rhythm | 节奏与识谱 | 5 |
| 3 | Chord changes | 和弦转换 | 6 |
| 4 | Strumming | 扫弦技巧 | 5 |
| 5 | Fingerpicking | 指弹入门 | 6 |
| 6 | Scales and ear training | 音阶与听力 | 5 |

Start on the open strings and play one note at a time. Tap a fret or a note to hear it, or use the arrow keys on the neck and press Enter. Switch between note names, tablature and staff notation. Chord exercises show chord names and tab.

Set 30–120 BPM, turn on the metronome and loop a short exercise. Each click marks a quarter note. On mobile, longer sequences follow the current line. Use the line arrows to jump to a section or choose **Show all lines**.

Try the five-question quiz. It prioritizes missed positions in the next round. The browser saves your last exercise, language, perspective, line view and missed positions locally. You can also bookmark the link to a specific exercise.

从六根空弦开始，在音名、六线谱和五线谱之间切换。调慢速度，打开节拍器和循环播放。手机上默认跟随当前行，可用箭头换行，或选择「显示全部」。认音小测每轮五题，下一轮优先复习答错的位置。语言、课程、视图及错题保存在本机浏览器中。

## Songbook · 曲库

The 16 songs have 17 practice arrangements. These are short learning exercises with simplified rhythms, chord voicings or keys where indicated. Sweet Dreams has both a riff and a two-string power chord version.

- **Riffs** — Sweet Dreams, Seven Nation Army, Smoke on the Water, Come As You Are, Sunshine of Your Love
- **Strumming** — Sweet Dreams, Stand by Me, Knockin’ on Heaven’s Door, Let It Be, Zombie, A Horse with No Name
- **Melodies** — Ode to Joy, Happy Birthday, Jasmine Flower, Twinkle, Twinkle, Little Star, Amazing Grace, Jingle Bells

曲库收录 16 首歌曲，共 17 个练习版本，分为摇滚乐句、扫弦伴奏和单音旋律。部分练习简化了节奏、调性或和弦指型。

## Teaching references

This is an independent companion to [Guitar Center Lessons, Acoustic Guitar Curriculum Book 1](https://www.guitarcenter.com/Guitar-Center/Guitar-Center-Lessons-Acoustic-Guitar-Curriculum-Book-1-Book-Online-Audio-1500000033876.gc). The public description identifies introductory skills. The chapters, lesson numbering and additional ear training are original to this page. No book pages or publisher audio are included.

The Sweet Dreams exercises use the Marilyn Manson arrangement of the song by Annie Lennox and David A. Stewart. [Guitar reference](https://www.guitartabsexplorer.com/manson-marilyn/sweet-dreams-tab).

Ideas for browser-local practice and targeted review came from [Guitar Trainer](https://github.com/ivnvxd/guitar-trainer) and [FretBoard Trainer](https://github.com/David-Yang258/FretBoard-Trainer).

## Testing

With Python 3.10+ and Playwright installed, run the mobile tests from the repository root. The default run starts an isolated test server. The URL option checks that the published file matches the local build. Use the full run to open every exercise through the menus.

```sh
python -m playwright install chromium webkit
python tests/mobile_e2e.py --full
python tests/mobile_e2e.py --url https://erpan219.github.io/acoustic-guitar-practice/
```

The tests use Chromium with a Pixel 7 profile and WebKit with an iPhone 13 profile. Pass `--engine chromium` or `--engine webkit` to select one. Set `CHROMIUM_EXECUTABLE` or `WEBKIT_EXECUTABLE` for an existing browser installation. The tests check touch events, non-silent Web Audio buffers, playback timing, notation, filtering, saved settings, language switching, landscape layout and the quiz. Physical device audio output still depends on the device.
