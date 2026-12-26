#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
وحدة التعليق الصوتي العربي التلقائي ليوتيوب شورتس (ar-EG-ShakirNeural عبر edge-tts)
تنتج تعليقاً عربياً فصيحاً وواضحاً بسرعة طبيعية مع تشكيل خفيف لتحسين النطق،
وبصوت نقي بدون تداخل مع خلفية غنائية (مع تراجع تلقائي للموسيقى عند أي تعذّر مؤقت).
"""

import asyncio
import logging
import re
import subprocess
from datetime import date
from pathlib import Path

logger = logging.getLogger("VoiceoverManager")

DEFAULT_VOICE = "ar-SA-HamedNeural"
DEFAULT_RATE = "+8%"
FALLBACK_VOICES = ["ar-JO-TaimNeural", "ar-AE-HamdanNeural", "ar-EG-ShakirNeural"]


def _round_int(val) -> int:
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return 0


def build_daily_price_script(country_code: str, prices: dict, direction: str | None = None) -> str:
    """كتابة نص عربي إخباري قصير وواضح يناسب 11–13.5 ثانية بسرعة طبيعية بدون تسرّع أو انقطاع"""
    ordinal = date.today().toordinal()
    p24 = _round_int(prices.get("24k"))
    p21 = _round_int(prices.get("21k"))

    if country_code == "syria":
        if direction == "up":
            openers = ["ارتفعت أسعار الذهب في سوريا.", "الذهب في سوريا على ارتفاع."]
        elif direction == "down":
            openers = ["انخفضت أسعار الذهب في سوريا.", "الذهب في سوريا على تراجع."]
        else:
            openers = ["أسعار الذهب اليوم في سوريا.", "تحديث الذهب في سوريا."]
        ctas = ["ما توقعك غداً؟", "مناسب للشراء؟"]
        return (
            f"{openers[ordinal % len(openers)]} "
            f"عيار 21، {p21} ليرة، وعيار 24، {p24} ليرة. "
            f"{ctas[ordinal % len(ctas)]}"
        )

    if direction == "up":
        openers = ["ارتفعت أسعار الذهب في تركيا.", "الذهب في تركيا على ارتفاع."]
    elif direction == "down":
        openers = ["انخفضت أسعار الذهب في تركيا.", "الذهب في تركيا على تراجع."]
    else:
        openers = ["أسعار الذهب اليوم في تركيا.", "تحديث الذهب في تركيا."]
    ctas = ["ما توقعك غداً؟", "مناسب للشراء؟"]
    return (
        f"{openers[ordinal % len(openers)]} "
        f"عيار 24، {p24} ليرة، وعيار 21، {p21} ليرة. "
        f"{ctas[ordinal % len(ctas)]}"
    )


def build_tip_script(tip: dict) -> str:
    """كتابة نص مختصر وسلس لشورتس المعلومة الذهبية (مع حذف الأرقام الطويلة بين الأقواس لضمان البقاء ضمن 15 ثانية)"""
    hook = re.sub(r"\([^)]*\)", "", (tip.get("hook") or "")).strip().rstrip("؟?!،, ") + "؟"
    takeaway = (tip.get("takeaway") or "").replace("الخلاصة:", "").strip()
    cta = (tip.get("cta") or "").strip()
    return f"{hook} {takeaway} {cta}."


async def _synthesize_edge_tts(text: str, voice: str, rate: str, out_mp3: Path):
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_mp3))


def _probe_duration(ffmpeg_bin: str, media_path: Path) -> float:
    """قياس مدة الملف الصوتي بالثواني عبر FFmpeg"""
    try:
        res = subprocess.run([ffmpeg_bin, "-i", str(media_path)], capture_output=True, text=True)
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
        if m:
            h, mi, s = float(m.group(1)), float(m.group(2)), float(m.group(3))
            return h * 3600 + mi * 60 + s
    except Exception:
        pass
    return 0.0


def mix_voice_and_music(
    ffmpeg_bin: str,
    voice_mp3: Path,
    music_path: Path,
    output_audio: Path,
    duration: float = 15.0,
    music_vol: float = 0.0,
    voice_vol: float = 1.20,
) -> Path:
    """إخراج صوت نقي واحترافي بدون قص أي كلمة: ضبط السرعة تلقائياً إذا تجاوز الصوت 14.5 ثانية"""
    raw_dur = _probe_duration(ffmpeg_bin, voice_mp3)
    target_max = max(3.0, duration - 0.45)
    tempo_filter = ""
    if raw_dur > target_max:
        factor = min(1.30, (raw_dur / target_max) * 1.01)
        tempo_filter = f"atempo={factor:.3f},"

    vo_chain = (
        f"aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
        f"{tempo_filter}"
        f"adelay=120|120,volume={voice_vol:.2f},alimiter=limit=0.95,apad"
    )
    if music_vol <= 0.001:
        filter_complex = f"[0:a]{vo_chain}[aout]"
        cmd = [
            ffmpeg_bin, "-y", "-nostdin", "-loglevel", "error",
            "-i", str(voice_mp3),
            "-filter_complex", filter_complex,
            "-map", "[aout]",
            "-t", f"{duration:.2f}",
            "-c:a", "aac",
            "-b:a", "192k",
            str(output_audio),
        ]
    else:
        fade_start = max(0.5, duration - 1.2)
        filter_complex = (
            f"[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
            f"volume={music_vol:.2f},afade=t=out:st={fade_start:.2f}:d=1.20[bg];"
            f"[1:a]{vo_chain}[vo];"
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
    """توليد مسار صوتي جاهز ليوتيوب (تعليق عربي فصيح نقي) مع fallback آمن للخلفية الصوتية عند أي تعذّر"""
    vo_cfg = (config.get("youtube") or {}).get("voiceover") or {}
    if not vo_cfg.get("enabled", False) or not script_text:
        return music_path

    voice = (vo_cfg.get("voice") or DEFAULT_VOICE).strip()
    rate = (vo_cfg.get("rate") or DEFAULT_RATE).strip()
    music_vol = float(vo_cfg.get("music_volume", 0.0))
    voice_vol = float(vo_cfg.get("voice_volume", 1.20))

    temp_dir.mkdir(parents=True, exist_ok=True)
    voice_mp3 = temp_dir / f"vo_{out_tag}.mp3"
    mixed_m4a = temp_dir / f"mixed_{out_tag}.m4a"

    try:
        candidates = [voice] + [v for v in FALLBACK_VOICES if v != voice]
        last_err = None
        used_voice = None
        for cand_voice in candidates:
            try:
                logger.info(f"🎙️ توليد التعليق الصوتي ({cand_voice} | {rate})...")
                asyncio.run(_synthesize_edge_tts(script_text, cand_voice, rate, voice_mp3))
                if voice_mp3.exists() and voice_mp3.stat().st_size >= 1024:
                    used_voice = cand_voice
                    break
                raise RuntimeError("ملف الصوت المولّد فارغ أو صغير جداً")
            except Exception as exc:
                last_err = exc
                logger.warning(f"⚠️ تعذر الصوت {cand_voice}: {exc} — تجربة صوت بديل...")
        if not used_voice:
            raise last_err or RuntimeError("تعذرت جميع الأصوات الاحتياطية")
        mix_voice_and_music(
            ffmpeg_bin=ffmpeg_bin,
            voice_mp3=voice_mp3,
            music_path=music_path,
            output_audio=mixed_m4a,
            duration=duration,
            music_vol=music_vol,
            voice_vol=voice_vol,
        )
        mode_lbl = "صوت نقي بدون تداخل" if music_vol <= 0.001 else "مع خلفية هادئة"
        logger.info(f"✅ تم تجهيز التعليق الصوتي ({used_voice} | {mode_lbl}): {mixed_m4a.name}")
        return mixed_m4a
    except Exception as e:
        logger.warning(f"⚠️ تعذر توليد التعليق الصوتي (العودة للخلفية الموسيقية فقط): {e}")
        return music_path
