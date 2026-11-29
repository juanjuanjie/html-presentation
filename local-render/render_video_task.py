#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Standalone video render task for workbench.
Usage: python render_video_task.py <html> <audio> <srt> <output_mp4> [--skip-cover] [--show-subtitles] [--show-html-subtitles] [--silent]
"""
import re
import json
import argparse
import subprocess
import html as html_lib
import shutil
from difflib import SequenceMatcher
from pathlib import Path

FPS = 30
WIDTH, HEIGHT = 1920, 1080
def resolve_browser_executable() -> str | None:
    env_browser = shutil.which("chrome") or shutil.which("chrome.exe")
    candidates = [
        env_browser,
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return str(candidate)
    return None


def parse_srt(path: Path) -> list[dict]:
    text = read_text_auto(path)
    pattern = re.compile(r"(\d+)\s+([\d:,]+)\s+-->\s+([\d:,]+)\s+(.+?)(?=\n\s*\n|\Z)", re.S)
    segs = []
    for m in pattern.finditer(text):
        segs.append({
            "index": int(m.group(1)),
            "start": srt_to_seconds(m.group(2)),
            "end": srt_to_seconds(m.group(3)),
            "text": m.group(4).replace("\n", " ").strip(),
        })
    return segs


def read_text_auto(path: Path) -> str:
    data = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gbk", "utf-16"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def srt_to_seconds(t: str) -> float:
    h, m, s, ms = re.match(r"(\d+):(\d+):(\d+),(\d+)", t).groups()
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def get_audio_duration(path: Path) -> float:
    from imageio_ffmpeg import get_ffmpeg_exe
    info = subprocess.run([get_ffmpeg_exe(), "-hide_banner", "-i", str(path)],
                          capture_output=True, encoding="utf-8", errors="replace")
    duration = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info.stderr)
    if not duration:
        raise ValueError("无法读取音频时长，请使用 WAV、MP3 或 M4A。")
    hours, minutes, seconds = map(float, duration.groups())
    return 3600 * hours + 60 * minutes + seconds

def normalize_text(text: str) -> str:
    text = html_lib.unescape(text)
    text = re.sub(r"\s+", "", text).lower()
    text = re.sub(r"[，。！？、；：,.!?;:~·`'\"“”‘’（）()\[\]【】《》<>—\-_+=/\\|#*@￥$%^&]", "", text)
    return text


def strip_html_text(html: str) -> str:
    html = re.sub(r"<script\b[^>]*>.*?</script>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<style\b[^>]*>.*?</style>", " ", html, flags=re.I | re.S)
    html = re.sub(r"<[^>]+>", " ", html)
    return html_lib.unescape(re.sub(r"\s+", " ", html)).strip()


def extract_slide_subtitle(block: str) -> str:
    """Read the narration node without removing it from the slide DOM."""
    patterns = [
        r"<([a-z][\w:-]*)\b[^>]*class=(['\"])[^'\"]*\b(?:slide-subtitle|voice-caption|narration-caption)\b[^'\"]*\2[^>]*>(.*?)</\1\s*>",
        r"<([a-z][\w:-]*)\b[^>]*data-role=(['\"])(?:subtitle|narration|voiceover)\2[^>]*>(.*?)</\1\s*>",
    ]
    for pattern in patterns:
        match = re.search(pattern, block, re.I | re.S)
        if match:
            return strip_html_text(match.group(3))
    return ""


def extract_slide_blocks(original_html: str) -> list[dict]:
    # Match any HTML element carrying "slide" as a real class token. Director
    # templates may mix <div>, <section>, or <article>; restricting this to div
    # silently drops pages and shifts every later timing.
    element_with_class = re.compile(
        r"<([a-z][\w:-]*)\b[^>]*class=(['\"])(.*?)\2[^>]*>",
        re.I | re.S,
    )
    matches = [
        m for m in element_with_class.finditer(original_html)
        if "slide" in re.split(r"\s+", m.group(3).strip())
    ]
    slides = []
    for idx, match in enumerate(matches):
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(original_html)
        block = original_html[match.start():end]
        tag = match.group(0)
        slides.append({
            "index": idx,
            "tag": tag,
            "html": block,
            "text": strip_html_text(block),
            "subtitle": extract_slide_subtitle(block),
            "data_start": parse_number_attr(tag, "data-start"),
            "data_end": parse_number_attr(tag, "data-end"),
        })
    return slides


def parse_number_attr(tag: str, name: str) -> float | None:
    m = re.search(rf"\b{name}\s*=\s*(['\"])(.*?)\1", tag, re.I)
    if not m:
        return None
    try:
        return float(m.group(2))
    except ValueError:
        return None


def shingles(text: str, size: int = 4) -> set[str]:
    if len(text) <= size:
        return {text} if text else set()
    return {text[i:i + size] for i in range(0, len(text) - size + 1)}


def window_score(slide_norm: str, window_norm: str) -> float:
    if not slide_norm or not window_norm:
        return 0.0
    slide_sample = slide_norm[:900]
    window_sample = window_norm[:1200]
    slide_shingles = shingles(slide_sample)
    window_shingles = shingles(window_sample)
    overlap = len(slide_shingles & window_shingles) / max(1, len(slide_shingles))
    ratio = SequenceMatcher(None, slide_sample, window_sample).ratio()
    return overlap * 0.72 + ratio * 0.28


def find_anchor_segment(slide_norm: str, srt_norm: list[str], prev_start_idx: int) -> int | None:
    anchors = [
        (("第01步", "step01", "01step01", "写文案"), ("第一步", "写文案")),
        (("第02步", "step02", "02step02", "生成音频"), ("第二步", "生成音频")),
        (("第03步", "step03", "03step03", "导出srt"), ("第三步", "导出srt")),
        (("第04步", "step04", "04step04", "生成html"), ("第四步", "生成html")),
        (("第05步", "step05", "05step05", "渲染mp4"), ("第五步", "渲染")),
        (("核心价值", "可复制性"), ("核心价值", "可复制性")),
        (("行动", "现在跑起来"), ("hyperframes", "开源免费")),
        (("感谢观看",), ("本期视频", "下期再见")),
    ]
    for slide_terms, srt_terms in anchors:
        if not all(term in slide_norm for term in slide_terms):
            continue
        for i in range(prev_start_idx, len(srt_norm)):
            window = "".join(srt_norm[i:i + 3])
            if all(term in window for term in srt_terms):
                for j in range(i, min(len(srt_norm), i + 3)):
                    if srt_terms[0] in srt_norm[j]:
                        return j
                return i
    return None


def find_anchor_segment(slide_norm: str, srt_norm: list[str], prev_start_idx: int) -> int | None:
    def has_any(text: str, terms: tuple[str, ...]) -> bool:
        return any(term in text for term in terms)

    def has_all(text: str, terms: tuple[str, ...]) -> bool:
        return all(term in text for term in terms)

    anchors = [
        {
            "slide_any": ("vibecoding", "\u73b0\u573a\u8bf4\u660e"),
            "srt_any": ("\u4f60\u73b0\u5728\u770b\u5230\u7684\u8fd9\u4e2a\u89c6\u9891", "vibecoding"),
        },
        {
            "slide_all": ("\u975e\u4ea4\u4e92\u5f0fcli",),
            "srt_any": ("\u66f4\u5173\u952e\u7684\u662f", "\u5929\u7136\u9002\u914dai"),
        },
        {
            "slide_all": ("remotion",),
            "slide_any": ("\u5bf9\u6bd4vs", "\u533a\u522b"),
            "srt_all": ("remotion",),
        },
        {
            "slide_any": ("\u516d\u6b65\u5de5\u4f5c\u6d41", "\u4ece\u6587\u6848\u5230\u6210\u7247"),
            "srt_any": ("\u90a3\u5177\u4f53\u600e\u4e48\u7528", "\u516d\u6b65"),
        },
        {
            "slide_any": ("stepone", "step01", "\u7b2c01\u6b65", "1stepone"),
            "slide_all": ("\u6587\u6848",),
            "srt_any": ("\u7b2c\u4e00\u6b65",),
        },
        {
            "slide_any": ("steptwo", "step02", "\u7b2c02\u6b65", "2steptwo"),
            "slide_all": ("\u53e3\u64ad\u7a3f",),
            "srt_any": ("\u7b2c\u4e8c\u6b65",),
        },
        {
            "slide_any": ("stepthree", "step03", "\u7b2c03\u6b65", "3stepthree"),
            "slide_any_extra": ("\u97f3\u9891",),
            "srt_any": ("\u7b2c\u4e09\u6b65",),
        },
        {
            "slide_any": ("stepfour", "step04", "\u7b2c04\u6b65", "4stepfour"),
            "slide_any_extra": ("\u5b57\u5e55", "srt"),
            "srt_any": ("\u7b2c\u56db\u6b65",),
        },
        {
            "slide_any": ("stepfive", "step05", "\u7b2c05\u6b65", "5stepfive"),
            "slide_any_extra": ("html",),
            "srt_any": ("\u7b2c\u4e94\u6b65",),
        },
        {
            "slide_any": ("stepsix", "step06", "\u7b2c06\u6b65", "6stepsix"),
            "slide_any_extra": ("\u6e32\u67d3", "mp4"),
            "srt_any": ("\u7b2c\u516d\u6b65",),
        },
        {
            "slide_all": ("\u6838\u5fc3\u4ef7\u503c", "\u53ef\u590d\u5236"),
            "srt_any": ("\u6838\u5fc3\u4ef7\u503c", "\u53ef\u590d\u5236"),
        },
        {
            "slide_any": ("diy", "\u5f00\u6e90"),
            "slide_any_extra": ("\u5de5\u4f5c\u6d41", "\u526a\u8f91\u6d41\u7a0b"),
            "srt_any": ("\u6700\u540e\u8bf4\u660e\u4e00\u4e0b", "\u4e0d\u662f\u60f3\u5206\u4eab\u6211\u7684\u5de5\u4f5c\u53f0", "\u81ea\u5df1\u53bbdiy"),
        },
        {
            "slide_all": ("\u611f\u8c22\u89c2\u770b",),
            "srt_any": ("\u672c\u671f\u89c6\u9891", "\u4e0b\u671f\u518d\u89c1"),
        },
    ]
    for anchor in anchors:
        if "slide_all" in anchor and not has_all(slide_norm, anchor["slide_all"]):
            continue
        if "slide_any" in anchor and not has_any(slide_norm, anchor["slide_any"]):
            continue
        if "slide_any_extra" in anchor and not has_any(slide_norm, anchor["slide_any_extra"]):
            continue
        for i in range(prev_start_idx, len(srt_norm)):
            window = "".join(srt_norm[i:i + 3])
            if "srt_all" in anchor and not has_all(window, anchor["srt_all"]):
                continue
            if "srt_any" in anchor and not has_any(window, anchor["srt_any"]):
                continue
            for j in range(i, min(len(srt_norm), i + 3)):
                if ("srt_any" in anchor and has_any(srt_norm[j], anchor["srt_any"])) or (
                    "srt_all" in anchor and has_all(srt_norm[j], anchor["srt_all"])
                ):
                    return j
            return i
    return None


def build_slide_timings(original_html: str, srt_segments: list[dict], audio_duration: float, skip_cover: bool, start_page: int = 1, page_ranges: str = "") -> list[dict]:
    slides = extract_slide_blocks(original_html)
    if not slides:
        return []

    from page_ranges import select_pages
    rendered = [slides[i] for i in select_pages(len(slides), page_ranges, start_page, skip_cover)]
    srt_norm = [normalize_text(seg["text"]) for seg in srt_segments]
    timings = []
    prev_start_idx = 0
    last_start_time = 0.0

    for rendered_idx, slide in enumerate(rendered):
        if slide["data_start"] is not None:
            start_time = max(0.0, min(audio_duration, slide["data_start"]))
            score = 1.0
            source = "data-start"
            matched = [None, None]
        else:
            # A director HTML already contains the exact narration for each page.
            # Prefer it over all visible page copy, which contains headings and
            # decorative labels that never appear in the SRT.
            has_subtitle = bool(slide.get("subtitle"))
            slide_norm = normalize_text(slide["subtitle"] if has_subtitle else slide["text"])
            anchor_idx = find_anchor_segment(slide_norm, srt_norm, prev_start_idx)
            if anchor_idx is not None and srt_segments:
                start_time = srt_segments[anchor_idx]["start"]
                prev_start_idx = anchor_idx + 1
                score = 1.0
                source = "anchor"
                matched = [anchor_idx + 1, anchor_idx + 1]
            else:
                best = {"score": -1.0, "start": prev_start_idx, "end": prev_start_idx}
                remaining_slides = max(1, len(rendered) - rendered_idx)
                max_end_by_reserve = max(prev_start_idx + 1, len(srt_segments) - (remaining_slides - 1))
                search_stop = max(prev_start_idx + 1, max_end_by_reserve)
                for start in range(prev_start_idx, min(len(srt_segments), search_stop)):
                    window_text = ""
                    for end in range(start, min(len(srt_segments), start + 28)):
                        window_text += srt_norm[end]
                        if srt_segments[end]["end"] - srt_segments[start]["start"] > 46:
                            break
                        score = window_score(slide_norm, window_text)
                        # Prefer compact, forward-moving matches when scores are close.
                        score -= max(0, start - prev_start_idx) * 0.002
                        if score > best["score"]:
                            best = {"score": score, "start": start, "end": end}
                if best["score"] >= 0.10 and srt_segments:
                    start_time = srt_segments[best["start"]]["start"]
                    # Slides often summarize content that is expanded by following
                    # slides. Advancing to the window end would make an overview slide
                    # consume the detailed steps and force later pages into fallback.
                    prev_start_idx = best["end"] + 1 if has_subtitle else best["start"] + 1
                    score = best["score"]
                    source = "subtitle-match" if has_subtitle else "text-match"
                    matched = [best["start"] + 1, best["end"] + 1]
                else:
                    # Last-resort fallback, kept monotonic. This should be rare and is
                    # reported in render.log so bad HTML/SRT pairs are visible.
                    usable = max(1, len(rendered))
                    start_time = audio_duration * rendered_idx / usable
                    score = 0.0
                    source = "fallback-even"
                    matched = [None, None]

        if timings and start_time <= last_start_time:
            start_time = min(audio_duration, last_start_time + 0.05)
        last_start_time = start_time
        timings.append({
            "slide": slide["index"],
            "start": round(start_time, 3),
            "source": source,
            "score": round(float(score), 3),
            "matched": matched,
        })

    if timings:
        timings[0]["start"] = 0.0
    return timings


def build_video_html(original_html: str, srt_segments: list[dict], audio_path: Path | None, audio_duration: float, skip_cover: bool, show_subtitles: bool, show_html_subtitles: bool = False, start_page: int = 1, page_ranges: str = "") -> str:
    srt_json = json.dumps(srt_segments, ensure_ascii=False)
    slide_count = len(extract_slide_blocks(original_html))
    slide_timings = build_slide_timings(original_html, srt_segments, audio_duration, skip_cover, start_page, page_ranges)
    if not slide_timings:
        start_slide = max(start_page - 1, 1 if skip_cover else 0)
        usable = max(1, slide_count - start_slide)
        slide_timings = [
            {"slide": start_slide + i, "start": round(audio_duration * i / usable, 3), "source": "fallback-even", "score": 0.0, "matched": [None, None]}
            for i in range(usable)
        ]
    timings_json = json.dumps(slide_timings, ensure_ascii=False)
    print("SLIDE_TIMINGS:" + json.dumps(slide_timings, ensure_ascii=False))

    video_js = f"""
<script>
(function() {{
  const srt = {srt_json};
  const slideTimings = {timings_json};
  const slideCount = {slide_count};
  const audioDuration = {audio_duration};
  const audioPath = {json.dumps(audio_path.as_posix() if audio_path else '')};
  const showSubtitles = {str(bool(show_subtitles)).lower()};
  const showHtmlSubtitles = {str(bool(show_html_subtitles)).lower()};
  const slides = document.querySelectorAll('.slide');
  const nav = document.querySelector('.nav-controls');
  const counter = document.querySelector('.slide-counter');
  const hint = document.querySelector('.keyboard-hint');
  const progress = document.getElementById('progress');
  [nav, counter, hint, progress].forEach(el => {{
    if (el) el.style.setProperty('display', 'none', 'important');
  }});
  document.querySelectorAll(
    '.ctrl-bar, #subtitle-toggle, #theme-toggle, ' +
    '[data-role="subtitle-toggle"], [data-role="theme-toggle"]'
  ).forEach(el => el.style.setProperty('display', 'none', 'important'));
  document.documentElement.classList.toggle('video-show-html-subtitles', showHtmlSubtitles);
  document.documentElement.classList.toggle('video-hide-html-subtitles', !showHtmlSubtitles);

  if (audioPath) {{
    const audio = document.createElement('audio');
    audio.src = 'file:///' + audioPath;
    audio.style.display = 'none';
    document.body.appendChild(audio);
  }}

  let subtitleBar = null;
  if (showSubtitles) {{
    subtitleBar = document.createElement('div');
    subtitleBar.className = 'subtitle-bar';
    subtitleBar.id = 'subtitle';
    document.body.appendChild(subtitleBar);
  }}

  let lastSlideIdx = -1;

  function formatChars(text) {{
    return text.split('').map((ch, i) => '<span class="word" data-idx="' + i + '">' + (ch === ' ' ? '&nbsp;' : ch) + '</span>').join('');
  }}

  function findActiveSrt(t) {{
    for (let seg of srt) {{
      if (t >= seg.start && t < seg.end) return seg;
    }}
    return null;
  }}

  function triggerAnimations(slide) {{
    // Reuse the director HTML's own animation runner whenever the template
    // exposes it. This preserves counters, typewriter sequences and replay
    // effects instead of guessing template-specific class names here.
    if (typeof window.runSlide === 'function') {{
      try {{
        window.runSlide(slide);
        return;
      }} catch (error) {{
        console.warn('Director animation runner failed; using generic fallback.', error);
      }}
    }}
    slide.querySelectorAll('.anim, .anim-pop, .anim-left, .anim-right, .anim-scale').forEach(el => {{
      el.classList.remove('animated');
      void el.offsetWidth;
      el.classList.add('animated');
    }});
    slide.querySelectorAll('.replay').forEach(el => {{
      el.classList.remove('on');
      void el.offsetWidth;
      el.classList.add('on');
    }});
    const detailBody = slide.querySelector('.step-detail-body');
    if (detailBody) {{
      detailBody.classList.remove('animated');
      detailBody.offsetHeight;
      detailBody.classList.add('animated');
    }}
    const keySteps = slide.querySelectorAll('.key-step');
    if (keySteps.length) {{
      keySteps.forEach(s => s.classList.remove('animated'));
      keySteps.forEach((s, i) => {{
        s.style.animationDelay = (i * 0.12) + 's';
        s.offsetHeight;
        s.classList.add('animated');
      }});
    }}
    if (slide.classList.contains('layout-hero')) {{
      slide.classList.remove('animated');
      slide.offsetHeight;
      slide.classList.add('animated');
    }}
    const staggerTitle = slide.querySelector('.stagger-title');
    if (staggerTitle && !staggerTitle.dataset.staggered) {{
      staggerTitle.dataset.staggered = '1';
      const text = staggerTitle.textContent.trim();
      staggerTitle.innerHTML = text.split('').map((ch, i) => '<span class="stagger-char" style="animation-delay:' + (i * 0.08) + 's">' + (ch === ' ' ? '&nbsp;' : ch) + '</span>').join('');
      staggerTitle.querySelectorAll('.stagger-char').forEach(c => requestAnimationFrame(() => c.classList.add('animated')));
    }}
  }}

  function seek(t) {{
    let activeTiming = slideTimings[0] || {{ slide: 0, start: 0 }};
    for (let i = 0; i < slideTimings.length; i++) {{
      if (t >= slideTimings[i].start) activeTiming = slideTimings[i];
      else break;
    }}
    let idx = Math.min(Math.max(activeTiming.slide, 0), slideCount - 1);
    if (idx !== lastSlideIdx) {{
      slides.forEach((s, i) => {{
        s.classList.remove('active', 'prev');
        if (i === idx) s.classList.add('active');
        else if (i < idx) s.classList.add('prev');
      }});
      triggerAnimations(slides[idx]);
      lastSlideIdx = idx;
    }}

    if (!showSubtitles || !subtitleBar) return;

    const seg = findActiveSrt(t);
    if (!seg) {{
      subtitleBar.innerHTML = '';
      return;
    }}
    if (subtitleBar.dataset.text !== seg.text) {{
      subtitleBar.innerHTML = formatChars(seg.text);
      subtitleBar.dataset.text = seg.text;
    }}
    const ratio = Math.min(1, Math.max(0, (t - seg.start) / (seg.end - seg.start)));
    const chars = subtitleBar.querySelectorAll('.word');
    const activeCount = Math.floor(ratio * chars.length);
    chars.forEach((c, i) => {{
      c.classList.remove('active', 'done');
      if (i < activeCount) c.classList.add('done');
      else if (i === activeCount) c.classList.add('active');
    }});
  }}

  window.seek = seek;
}})();
</script>
<style>
  /* Presentation controls are useful in the browser, but must never be
     captured as part of a rendered video frame. */
  .nav-controls,
  .slide-counter,
  .keyboard-hint,
  #progress,
  .ctrl-bar,
  #subtitle-toggle,
  #theme-toggle,
  [data-role="subtitle-toggle"],
  [data-role="theme-toggle"] {{
    display: none !important;
    visibility: hidden !important;
    pointer-events: none !important;
  }}

  /* Keep director subtitles in the DOM for Hyperframes matching, but do not
     paint them into the video unless the user explicitly enables them. */
  .video-hide-html-subtitles .slide-subtitle,
  .video-hide-html-subtitles .voice-caption,
  .video-hide-html-subtitles .narration-caption,
  .video-hide-html-subtitles [data-role="subtitle"],
  .video-hide-html-subtitles [data-role="narration"],
  .video-hide-html-subtitles [data-role="voiceover"] {{
    visibility: hidden !important;
    opacity: 0 !important;
  }}
  .subtitle-bar {{
    position: fixed;
    bottom: 0;
    left: 0;
    width: 100%;
    padding: 24px 80px 36px;
    text-align: center;
    z-index: 200;
    background: linear-gradient(to top, rgba(8,9,13,0.92) 0%, rgba(8,9,13,0.6) 60%, transparent 100%);
    font-family: 'Noto Sans SC', 'Inter', sans-serif;
    font-size: clamp(1.6rem, 2.2vw, 2.1rem);
    font-weight: 500;
    line-height: 1.6;
    color: rgba(246,242,232,0.95);
    pointer-events: none;
  }}
  .subtitle-bar .word {{
    display: inline-block;
    margin: 0 1px;
    transition: color 0.08s ease, text-shadow 0.08s ease;
    color: rgba(246,242,232,0.55);
  }}
  .subtitle-bar .word.active {{
    color: #ffc402;
    text-shadow: 0 0 12px rgba(255,196,2,0.45);
  }}
  .subtitle-bar .word.done {{
    color: rgba(246,242,232,0.95);
  }}
</style>
"""
    return original_html.replace("</body>", video_js + "\n</body>")


def render_video(html_path: Path, audio_path: Path | None, output_path: Path, duration: float, silent: bool = False) -> None:
    from playwright.sync_api import sync_playwright

    from imageio_ffmpeg import get_ffmpeg_exe
    ffmpeg = get_ffmpeg_exe()
    if not ffmpeg:
        raise FileNotFoundError(
            "找不到 ffmpeg，无法合成 MP4。请安装 FFmpeg，或保留项目内 .ffmpeg-tools 文件夹。"
        )

    total_frames = int(duration * FPS)
    with open(output_path, 'wb') as f:
        pass  # placeholder

    cmd = [
        ffmpeg, "-y",
        "-f", "image2pipe",
        "-framerate", str(FPS),
        "-i", "-",
    ]
    if not silent and audio_path:
        cmd.extend(["-i", str(audio_path)])
    cmd.extend([
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "medium",
    ])
    if silent or not audio_path:
        cmd.extend(["-an", "-t", f"{duration:.3f}"])
    else:
        cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
    cmd.append(str(output_path))
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    try:
        with sync_playwright() as p:
            browser_path = resolve_browser_executable()
            launch_options = {"headless": True}
            if browser_path:
                launch_options["executable_path"] = browser_path
                print(f"BROWSER:{browser_path}")
            else:
                print("BROWSER:playwright-managed")
            browser = p.chromium.launch(**launch_options)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            failed_images = []

            def record_failed_request(req):
                if req.resource_type == 'image':
                    failed_images.append(req.url)

            page.on('requestfailed', record_failed_request)
            page.goto(f"file:///{html_path.as_posix()}", wait_until='load', timeout=120000)
            try:
                page.wait_for_load_state('networkidle', timeout=30000)
            except Exception as exc:
                print(f"WARN: page did not reach network-idle before the timeout: {exc}")

            readiness = page.evaluate("""
                async () => {
                    const timeout = (ms) => new Promise(resolve => setTimeout(resolve, ms));
                    if (document.fonts && document.fonts.ready) {
                        await Promise.race([document.fonts.ready, timeout(20000)]);
                    }
                    const images = Array.from(document.images);
                    await Promise.all(images.map(async image => {
                        if (!image.complete) {
                            await Promise.race([
                                new Promise(resolve => {
                                    image.addEventListener('load', resolve, {once: true});
                                    image.addEventListener('error', resolve, {once: true});
                                }),
                                timeout(30000),
                            ]);
                        }
                        if (image.complete && image.naturalWidth > 0 && image.decode) {
                            try { await image.decode(); } catch (_) {}
                        }
                    }));
                    return {
                        imageCount: images.length,
                        brokenImages: images
                            .filter(image => !image.complete || image.naturalWidth <= 0)
                            .map(image => image.currentSrc || image.src || image.getAttribute('src') || '(empty)'),
                    };
                }
            """)
            broken_images = sorted(set((readiness or {}).get('brokenImages') or []) | set(failed_images))
            if broken_images:
                preview = '\n'.join(f" - {url}" for url in broken_images[:20])
                raise RuntimeError(f"HTML image resources failed to load:\n{preview}")
            print(f"ASSETS_READY: images={int((readiness or {}).get('imageCount') or 0)}")
            page.evaluate("window.seek(0)")
            page.wait_for_timeout(300)

            for i in range(total_frames):
                t = i / FPS
                page.evaluate(f"window.seek({t:.4f})")
                page.evaluate("document.body.offsetHeight")
                png_bytes = page.screenshot(full_page=False, type="png")
                process.stdin.write(png_bytes)
            browser.close()
    except Exception:
        if process.stdin:
            try:
                process.stdin.close()
            except Exception:
                pass
        process.terminate()
        process.wait(timeout=5)
        raise

    process.stdin.close()
    process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"FFmpeg 退出码 {process.returncode}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('html', type=Path)
    parser.add_argument('audio', type=Path)
    parser.add_argument('srt', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--skip-cover', action='store_true')
    parser.add_argument('--start-page', type=int, default=1)
    parser.add_argument('--page-ranges', default='')
    parser.add_argument('--show-subtitles', action='store_true')
    parser.add_argument('--show-html-subtitles', action='store_true')
    parser.add_argument('--silent', action='store_true', help='Render video without an audio track')
    args = parser.parse_args()

    html = read_text_auto(args.html)
    srt_segments = parse_srt(args.srt)
    audio_path = args.audio if str(args.audio) != "-" and args.audio.is_file() else None
    if audio_path:
        audio_duration = get_audio_duration(audio_path)
    elif srt_segments:
        audio_duration = max(seg["end"] for seg in srt_segments)
        print(f"INFO:未提供音频，使用 SRT 最后一条时间生成静音视频：{audio_duration:.3f}s")
    else:
        raise ValueError("未提供音频时，SRT 必须至少包含一条有效字幕以确定视频时长")

    work_dir = args.output.parent
    work_dir.mkdir(parents=True, exist_ok=True)
    video_html_path = work_dir / 'video.html'
    video_html = build_video_html(html, srt_segments, audio_path, audio_duration, args.skip_cover, args.show_subtitles, args.show_html_subtitles, args.start_page, args.page_ranges)
    video_html_path.write_text(video_html, encoding='utf-8')

    render_video(video_html_path, audio_path, args.output, audio_duration, args.silent or not audio_path)
    print(f"DONE:{args.output}")


if __name__ == "__main__":
    main()
