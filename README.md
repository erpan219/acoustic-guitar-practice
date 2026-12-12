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

Choose **Play along** under the fretboard or **Watch hands** in the 3D view. Both controls play the same exercise. Use either pair of arrows to step through it. String names stay visible on the left. **0** means play the string open and **×** means skip it.

Use **−5** and **+5** beside the slider to set the tempo from 30 to 120 BPM. Changes take effect on the next note or chord. Turn on the metronome for one click per quarter note. On mobile, longer sequences follow the current line. Use the line arrows to jump to a section or choose **Show all lines**. The browser saves the exercise, language and line view on this device.

从六根空弦开始，在音名、六线谱和五线谱之间切换。点击指板下方的「跟弹练习」或双手示范中的「观看手型」。两处播放进度同步，都可以用左右箭头逐步练习。指板左侧始终显示弦名，**0** 表示空弦，**×** 表示不弹。

用滑块两侧的 **−5** 和 **+5** 调整速度，范围为每分钟 30 到 120 拍。新速度从下一个音或和弦开始生效。可打开节拍器和循环播放。手机上默认跟随当前行，可用箭头换行，或选择「显示全部」。语言、课程和跟行设置保存在本机浏览器中。

## Both hands · 双手示范

Each of the 33 lessons and 17 song arrangements has a 3D demonstration below the original 2D fretboard and practice line. [Try Sweet Dreams](https://erpan219.github.io/acoustic-guitar-practice/#hands) or [practice a fingerpicking roll](https://erpan219.github.io/acoustic-guitar-practice/#four-finger-roll).

- Watch the guitarist from the front. Fret 1 is on the right, and string 6 is the thickest string. Follow the picking arrow.
- Orange marks the note or strings to play. Green shows a finger to keep down. An open string needs no fretting finger.
- Tap **½ speed** (½×) to slow both views. Drag either hand view or tap the rotation button to change the angle.
- Hands start fully opaque. Move **Hand opacity** to 75% to see the strings through them. The browser remembers the setting.
- Tap a note on the practice line to return to the guided demonstration after exploring the fretboard.

全部 33 课和 17 个歌曲练习版本都在原有的二维指板和练习谱下方提供双手示范。画面朝向吉他手，第 1 品在右侧，最粗的是第 6 弦。橙色表示正在弹奏，绿色表示手指继续按住。根据箭头方向拨弦或扫弦，点击「半速」放慢播放，拖动画面或点击旋转按钮切换视角。双手默认完全不透明。将「手部不透明度」调到 75% 即可透过手看到琴弦，浏览器会记住设置。自由试音后，点按练习谱中的音符即可回到示范。

## Songbook · 曲库

The 16 songs have 17 practice arrangements. These are short learning exercises with simplified rhythms, chord voicings or keys where indicated. Sweet Dreams has both a riff and a two-string power chord version.

- **Riffs** — Sweet Dreams, Seven Nation Army, Smoke on the Water, Come As You Are, Sunshine of Your Love
- **Strumming** — Sweet Dreams, Stand by Me, Knockin’ on Heaven’s Door, Let It Be, Zombie, A Horse with No Name
- **Melodies** — Ode to Joy, Happy Birthday, Jasmine Flower, Twinkle, Twinkle, Little Star, Amazing Grace, Jingle Bells

曲库收录 16 首歌曲，共 17 个练习版本，分为摇滚乐句、扫弦伴奏和单音旋律。部分练习简化了节奏、调性或和弦指型。

## Teaching references

This is an independent companion to [Guitar Center Lessons, Acoustic Guitar Curriculum Book 1](https://www.guitarcenter.com/Guitar-Center/Guitar-Center-Lessons-Acoustic-Guitar-Curriculum-Book-1-Book-Online-Audio-1500000033876.gc). The public description identifies introductory skills. The chapters, lesson numbering and additional ear training are original to this page. No book pages or publisher audio are included.

The Sweet Dreams exercises use the Marilyn Manson arrangement of the song by Annie Lennox and David A. Stewart. [Guitar reference](https://www.guitartabsexplorer.com/manson-marilyn/sweet-dreams-tab).

Ideas for browser-local practice came from [Guitar Trainer](https://github.com/ivnvxd/guitar-trainer) and [FretBoard Trainer](https://github.com/David-Yang258/FretBoard-Trainer).

The hand geometry is adapted from [WebXR Input Profiles assets](https://github.com/immersive-web/webxr-input-profiles) 1.0.20. The MIT license is included with the model data in `index.html`. The poses illustrate beginner fingering and picking choices for these practice arrangements.

## Testing

With Python 3.10+ and Playwright installed, run the mobile tests from the repository root. The default run starts an isolated test server. The URL option checks that the published file matches the local build. Use the full run to open every exercise through the menus.

```sh
python -m playwright install webkit
python tests/mobile_e2e.py --full
python tests/mobile_e2e.py --url https://erpan219.github.io/acoustic-guitar-practice/
```

Tests run in WebKit with iPhone 13 and iPad Pro 11 profiles. Select a single profile with `--device iphone` or `--device ipad`. Set `WEBKIT_EXECUTABLE` to use an existing WebKit installation. Checks cover touch input, non-silent Web Audio buffers, timing, the 2D fretboard, the two hand views, saved opacity, notation, filters, languages, chord labels, tempo controls, landscape layout and songbook navigation. A physical device is needed to check the speaker output.
