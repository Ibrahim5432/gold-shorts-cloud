#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
وحدة التعليق الصوتي العربي التلقائي ليوتيوب شورتس (ar-SY-LaithNeural عبر edge-tts)
تدمج صوتاً عربياً واضحاً ومألوفاً مع خلفية صوتية هادئة ومنخفضة، مع تراجع تلقائي للموسيقى فقط عند أي تعذّر مؤقت.
"""

import asyncio
import logging
import subprocess
from datetime import date
from pathlib import Path

logger = logging.getLogger("VoiceoverManager")

DEFAULT_VOICE = "ar-SY-LaithNeural"
DEFAULT_RATE = "+14%"


def _round_int(val) -> int:
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return 0


def build_daily_price_script(country_code: str, prices: dict, direction: str | None = None) -> str:
    """كتابة نص عربي قصير وسريع يناسب 11–13 ثانية بدون انقطاع داخل فيديو 15 ثانية"""
    ordinal = date.today().toordinal()
    p24 = _round_int(prices.get("24k"))
    p21 = _round_int(prices.get("21k"))

    if country_code == "syria":
        if direction == "up":
            openers = ["ارتفاع الذهب في سوريا اليوم.", "صعود جديد للذهب في سوريا."]
        elif direction == "down":
            openers = ["تراجع الذهب في سوريا اليوم.", "انخفاض جديد للذهب في سوريا."]
        else:
            openers = ["أسعار الذهب في سوريا اليوم.", "تحديث الذهب في دمشق وحلب."]
        ctas = ["ما توقعك غداً؟", "مناسب للشراء اليوم؟"]
        return (
            f"{openers[ordinal % len(openers)]} "
            f"عيار 21 سجل {p21} ليرة، وعيار 24 وصل {p24} ليرة. "
            f"{ctas[ordinal % len(ctas)]}"
        )

    if direction == "up":
        openers = ["ارتفاع الذهب في تركيا اليوم.", "صعود جديد للذهب في تركيا."]
    elif direction == "down":
        openers = ["تراجع الذهب في تركيا اليوم.", "انخفاض جديد للذهب في تركيا."]
    else:
        openers = ["أسعار الذهب في تركيا اليوم.", "تحديث الذهب في تركيا."]
    ctas = ["ما توقعك غداً؟", "مناسب للشراء اليوم؟"]
    return (
        f"{openers[ordinal % len(openers)]} "
        f"عيار 24 وصل {p24} ليرة، وعيار 21 سجل {p21} ليرة. "
        f"{ctas[ordinal % len(ctas)]}"
    )


def build_tip_script(tip: dict) -> str:
    """كتابة نص مختصر وسلس لشورتس المعلومة الذهبية (مع حذف الأرقام الطويلة بين الأقواس لضمان البقاء ضمن 15 ثانية)"""
    import re

    hook = re.sub(r"\([^)]*\)", "", (tip.get("hook") or "")).strip().rstrip("؟?!،, ") + "؟"
    takeaway = (tip.get("takeaway") or "").replace("الخلاصة:", "").strip()
    cta = (tip.get("cta") or "").strip()
    return f"{hook} {takeaway} {cta}."


async def _synthesize_edge_tts(text: str, voice: str, rate: str, out_mp3: Path):
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_mp3))


def mix_voice_and_music(
    ffmpeg_bin: str,
    voice_mp3: Path,
    music_path: Path,
    output_audio: Path,
    duration: float = 15.0,
    music_vol: float = 0.14,
    voice_vol: float = 1.18,
) -> Path:
    """دمج التعليق الصوتي فوق خلفية موسيقية هادئة مع منع التشويش (clipping)"""
    fade_start = max(0.5, duration - 1.2)
    filter_complex = (
        f"[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
        f"volume={music_vol:.2f},afade=t=out:st={fade_start:.2f}:d=1.20[bg];"
        f"[1:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
        f"adelay=150|150,volume={voice_vol:.2f},apad[vo];"
        f"[bg][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]"
    )
    cmd = [
        ffmpeg_bin, "-y", "-nostdin", "-loglevel", "error",
        "-stream_loop", "-1", "-i", str(music_path),
        "-i", str(voice_mp3),
        "-filter_complex", filter_complex,
        "-map", "[aout]",
        "-t", f"{duration:.2f}",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_audio),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return output_audio


def build_youtube_audio_with_voice(
    config: dict,
    ffmpeg_bin: str,
    music_path: Path,
    script_text: str,
    duration: float,
    out_tag: str,
    temp_dir: Path,
) -> Path:
    """توليد مسار صوتي جاهز ليوتيوب (تعليق عربي مألوف + خلفية هادئة) مع fallback آمن"""
    vo_cfg = (config.get("youtube") or {}).get("voiceover") or {}
    if not vo_cfg.get("enabled", False) or not script_text:
        return music_path

    voice = (vo_cfg.get("voice") or DEFAULT_VOICE).strip()
    rate = (vo_cfg.get("rate") or DEFAULT_RATE).strip()
    music_vol = float(vo_cfg.get("music_volume", 0.14))
    voice_vol = float(vo_cfg.get("voice_volume", 1.18))

    temp_dir.mkdir(parents=True, exist_ok=True)
    voice_mp3 = temp_dir / f"vo_{out_tag}.mp3"
    mixed_m4a = temp_dir / f"mixed_{out_tag}.m4a"

    try:
        logger.info(f"🎙️ توليد التعليق الصوتي ({voice} | {rate})...")
        asyncio.run(_synthesize_edge_tts(script_text, voice, rate, voice_mp3))
        if not voice_mp3.exists() or voice_mp3.stat().st_size < 1024:
            raise RuntimeError("ملف الصوت المولّد فارغ أو صغير جداً")
        mix_voice_and_music(
            ffmpeg_bin=ffmpeg_bin,
            voice_mp3=voice_mp3,
            music_path=music_path,
            output_audio=mixed_m4a,
            duration=duration,
            music_vol=music_vol,
            voice_vol=voice_vol,
        )
        logger.info(f"✅ تم دمج التعليق الصوتي مع الخلفية الهادئة: {mixed_m4a.name}")
        return mixed_m4a
    except Exception as e:
        logger.warning(f"⚠️ تعذر توليد التعليق الصوتي (العودة للخلفية الموسيقية فقط): {e}")
        return music_path
