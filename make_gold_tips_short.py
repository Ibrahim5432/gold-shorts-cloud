#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مولّد فيديوهات القيمة المضافة لليوتيوب شورتس (الليرات الذهبية والفضة + نصائح ومعلومات ذهبية دائمة البحث)
بدون تعليق صوتي حالياً — يعتمد على خلفيات متحركة وتصميم بطاقات زجاجية وتدرّج قصصي لرفع نسبة المشاهدة والاحتفاظ بالجمهور.
"""

import sys
import logging
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup
from PIL import Image, ImageDraw
import requests

from make_gold_short import (
    SCRIPT_DIR,
    CUSTOM_AUDIO_DIR,
    TIKTOK_BG_DIR,
    TEMP_DIR,
    OUTPUT_DIR,
    load_config,
    ar,
    AudioManager,
    GoldPriceFetcher,
    PerfectFrameGenerator,
    VideoAssembler,
    render_glass_cards_overlay,
)
from youtube_uploader import YouTubeUploader

logger = logging.getLogger("GoldBonusShorts")


GOLD_TIPS = [
    {
        "id": "internet_vs_market",
        "category": "حقيقة مهمة في السوق",
        "hook": "ليش سعر الذهب في المحلات أعلى من السعر على الإنترنت؟",
        "yt_title": "❓ ليش سعر الذهب في المحلات أعلى من الإنترنت؟ السبب الحقيقي #shorts #ذهب",
        "points": [
            "السعر على مواقع التداول يعكس البورصة العالمية فقط بدون تكاليف محلية.",
            "في السوق الفعلي تضاف تكاليف الاستيراد والضرائب وطلب الشراء المباشر.",
            "قارن دائماً سعر المبيع الحقيقي في السوق قبل الشراء حتى لا تتفاجأ بالفرق.",
        ],
        "takeaway": "الخلاصة: اسأل عن سعر المبيع الفعلي في السوق قبل اتخاذ قرار الشراء!",
        "cta": "هل واجهت هذا الفرق عند الصائغ؟ اكتب رأيك في التعليقات",
        "tags": ["سعر الذهب", "تركيا", "نصائح شراء الذهب", "بورصة الذهب", "shorts", "gold"],
    },
    {
        "id": "karat_stamps",
        "category": "دليل فحص العيار",
        "hook": "ماذا تعني أرقام الدمغة على الذهب؟ (999 - 916 - 875 - 750)",
        "yt_title": "🔍 كيف تعرف عيار الذهب الأصلي من رقم الدمغة؟ (999 - 875 - 750) #shorts #ذهب",
        "points": [
            "الرقم 999 يعني ذهب صافي عيار 24، والرقم 916 يعني عيار 22.",
            "الرقم 875 يعني عيار 21 المشهور في الخواتم والأطقم العربية.",
            "الرقم 750 يعني عيار 18 الأكثر متانة وانتشاراً في المجوهرات الحديثة.",
        ],
        "takeaway": "الخلاصة: افحص رقم الدمغة داخل القطعة قبل الدفع لتضمن العيار الصحيح!",
        "cta": "ما العيار المفضل لديك عند الشراء؟ شاركنا في التعليقات",
        "tags": ["دمغة الذهب", "عيار 21", "عيار 24", "فحص الذهب", "shorts", "gold"],
    },
    {
        "id": "best_for_saving",
        "category": "استراتيجية الادخار",
        "hook": "للادخار: هل تشتري سبائك عيار 24 أم ليرات أم عيار 21؟",
        "yt_title": "🪙 للادخار: عيار 24 أم عيار 21 أم الليرة الذهبية؟ أيهما أوفر؟ #shorts #ذهب",
        "points": [
            "السبائك عيار 24 والليرات الذهبية أقل مصنعية وأسهل في البيع السريع.",
            "عيار 21 و18 تناسب الزينة، لكن مصنعيتها أعلى عند إعادة البيع.",
            "كلما قلّت المصنعية وقت الشراء كان ربحك أسرع عند ارتفاع الذهب.",
        ],
        "takeaway": "الخلاصة: للادخار اختر السبائك أو الليرات ذات المصنعية الأقل!",
        "cta": "ماذا تفضل للادخار: السبيكة أم الليرة الذهبية؟ اكتب بالتعليقات",
        "tags": ["ادخار الذهب", "سبائك الذهب", "الليرة الذهبية", "عيار 24", "shorts", "gold"],
    },
    {
        "id": "avoid_making_loss",
        "category": "حساب المصنعية",
        "hook": "3 قواعد تحميك من الخسارة في المصنعية عند شراء الذهب",
        "yt_title": "⚠️ لا تشتري ذهباً قبل معرفة قواعد المصنعية الـ 3! #shorts #ذهب",
        "points": [
            "اسأل دائماً عن سعر الغرام صافي ثم قيمة المصنعية منفصلة للقطعة.",
            "قارن السعر الإجمالي عند أكثر من صائغ قبل إتمام عملية الشراء.",
            "احتفظ بالفاتورة الرسمية دائماً لأنها تضمن حقك في الوزن والعيار.",
        ],
        "takeaway": "الخلاصة: الفصل بين سعر الغرام والمصنعية يحفظ مالك عند الشراء والبيع!",
        "cta": "احفظ الفيديو للرجوع إليه قبل زيارة الصائغ القادم",
        "tags": ["مصنعية الذهب", "شراء الذهب", "نصائح مالية", "عيار 21", "shorts", "gold"],
    },
    {
        "id": "turkish_coins_guide",
        "category": "الليرات الذهبية في تركيا",
        "hook": "الفرق بين ربع الليرة ونصف الليرة والليرة الكاملة في تركيا",
        "yt_title": "🇹🇷 الفرق بين ربع ونصف والليرة الذهبية الكاملة في تركيا #shorts #ذهب",
        "points": [
            "جميع الليرات التركية المتداولة تأتي بعيار 22 نقي (916).",
            "ربع الليرة يزن نحو 1.75 غرام، والنصف 3.50 غرام، والكاملة 7.00 غرام.",
            "ليرة أتا (الجمهورية) أثقل قليلاً وتزن نحو 7.21 غرام عيار 22.",
        ],
        "takeaway": "الخلاصة: تأكد من نوع الليرة وهل هي إصدار جديد أم قديم عند التسعير!",
        "cta": "هل تفضل شراء الليرات التركية أم غرام 24؟ شاركنا رأيك",
        "tags": ["الليرة الذهبية التركية", "ربع ليرة ذهب", "تركيا", "عيار 22", "shorts", "gold"],
    },
    {
        "id": "ounce_and_dollar",
        "category": "تحريك الأسعار",
        "hook": "لماذا يرتفع سعر الذهب محلياً حتى لو لم ترتفع الأونصة عالمياً؟",
        "yt_title": "📈 لماذا يرتفع الذهب محلياً رغم ثبات الأونصة؟ تعرف على السر #shorts #ذهب",
        "points": [
            "السعر المحلي يعتمد على عاملين معاً: الأونصة بالدولار + سعر الصرف.",
            "إذا ارتفع الدولار أمام العملة المحلية يرتفع غرام الذهب فوراً.",
            "تتضاعف القفزة عندما ترتفع الأونصة العالمية والدولار في نفس الوقت.",
        ],
        "takeaway": "الخلاصة: راقب حركة الأونصة وسعر الصرف معاً لتفهم اتجاه السوق!",
        "cta": "هل تتوقع صعود الذهب هذا الأسبوع؟ اكتب توقعك بالتعليقات",
        "tags": ["اونصة الذهب", "سعر الصرف", "تحليل الذهب", "اقتصاد", "shorts", "gold"],
    },
    {
        "id": "gold_vs_silver",
        "category": "الذهب أم الفضة",
        "hook": "الفضة أم الذهب للادخار بمبالغ صغيرة؟ مقارنة سريعة",
        "yt_title": "⚖️ الذهب أم الفضة للميزانيات الصغيرة؟ مقارنة سريعة #shorts #ذهب",
        "points": [
            "الفضة تتيح الادخار بمبالغ بسيطة لكنها تحتاج مساحة تخزين أكبر.",
            "الذهب يحفظ قيمة أكبر في وزن صغير ويسهل بيعه في أي مكان.",
            "فارق البيع والشراء في الذهب غالباً أقل نسبةً مقارنة بالفضة.",
        ],
        "takeaway": "الخلاصة: الذهب أفضل للاستقرار السهل، والفضة خيار إضافي للمبالغ الصغيرة!",
        "cta": "لو معك مبلغ صغير للادخار: تختار الذهب أم الفضة؟",
        "tags": ["الذهب ام الفضة", "سعر الفضة", "الادخار", "اسعار الذهب", "shorts", "gold"],
    },
    {
        "id": "dca_buying",
        "category": "توقيت الشراء",
        "hook": "ما هي أذكى طريقة لشراء الذهب وقت تقلب الأسعار؟",
        "yt_title": "💡 أذكى طريقة لشراء الذهب وقت تقلب الأسعار! #shorts #ذهب",
        "points": [
            "تجنب شراء كل ميزانيتك دفعة واحدة عند القمم السعرية المفاجئة.",
            "قسّم المبلغ على 3 أو 4 دفعات عند التراجعات للحصول على متوسط جيد.",
            "الذهب استثمار متوسط وطويل الأجل وليس للمضاربة اليومية السريعة.",
        ],
        "takeaway": "الخلاصة: الشراء على دفعات يقلل المخاطرة ويريحك من القلق اليومي!",
        "cta": "شارك الفيديو مع شخص يخطط لشراء الذهب قريباً",
        "tags": ["شراء الذهب", "استثمار الذهب", "توقعات الذهب", "اسعار الذهب", "shorts", "gold"],
    },
]


class TurkishCoinsPriceFetcher:
    """جلب أسعار الليرات الذهبية والفضة الحية في تركيا (سعر المبيع الفعلي)"""

    URL = "https://canlidoviz.com/altin-fiyatlari/kapali-carsi"

    def fetch_coins(self) -> dict | None:
        try:
            resp = requests.get(
                self.URL,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0.0.0 Safari/537.36",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                },
                timeout=20,
            )
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")
        except Exception as e:
            logger.warning(f"تعذر جلب أسعار الليرات الذهبية: {e}")
            return None

        exact_targets = {
            "tam altın": "tam",
            "yarım altın": "yarim",
            "çeyrek altın": "ceyrek",
            "ata altın": "ata",
            "gümüş gram": "silver",
        }
        found = {}
        for tr in soup.find_all("tr"):
            cols = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
            if len(cols) < 3:
                continue
            name_low = cols[0].strip().lower()
            if "eski" in name_low:
                continue
            key = exact_targets.get(name_low)
            if key and key not in found:
                # العمود الثالث هو سعر المبيع (Satış)
                val = GoldPriceFetcher._parse_tr_price(cols[2])
                if val and val > 10:
                    found[key] = round(val, 2)

        if len(found) < 4:
            logger.warning(f"بيانات الليرات غير مكتملة ({len(found)}): {found}")
            return None

        found["date"] = date.today().strftime("%Y/%m/%d")
        return found


class CoinsFrameAdapter:
    """محول صفوف الليرات الذهبية ليعمل بسلاسة مع قوالب البطاقات الزجاجية المعتمدة"""

    def __init__(self, frame_gen: PerfectFrameGenerator):
        self._frame_gen = frame_gen

    def get_font(self, size: int):
        return self._frame_gen.get_font(size)

    def get_rows_data(self, coins: dict) -> list:
        rows = []
        mapping = [
            ("tam", "الليرة الذهبية الكاملة", (255, 215, 0)),
            ("yarim", "نصف الليرة الذهبية", (245, 185, 20)),
            ("ceyrek", "ربع الليرة الذهبية", (250, 195, 25)),
            ("ata", "ليرة أتا (الجمهورية)", (235, 160, 20)),
            ("silver", "غرام الفضة", (200, 220, 235)),
        ]
        for key, label, color in mapping:
            if key in coins:
                rows.append((label, f"{coins[key]:,.2f} ₺", color))
        return rows[:5]

    @property
    def tiktok_title(self) -> str:
        return "أسعار الليرات الذهبية في تركيا"


def wrap_arabic_lines(text: str, font, max_width: float, draw: ImageDraw.ImageDraw) -> list[str]:
    """تقسيم النص العربي المنطقي إلى أسطر مناسبة للعرض قبل التشكيل والعكس البصري (RTL)"""
    words = text.split()
    if not words:
        return []
    lines = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(ar(candidate), font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def draw_centered_rtl_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: int,
    cy: int,
    font,
    max_width: float,
    fill: tuple,
    line_gap: int = 12,
):
    """رسم فقرة عربية متعددة الأسطر متمركزة بدقة داخل البطاقات"""
    lines = wrap_arabic_lines(text, font, max_width, draw)
    if not lines:
        return
    bbox = font.getbbox("أبج")
    line_h = (bbox[3] - bbox[1]) + line_gap
    total_h = line_h * len(lines) - line_gap
    y = cy - total_h // 2 + line_h // 2
    for line in lines:
        draw.text((cx, y), ar(line), fill=fill, font=font, anchor="mm")
        y += line_h


def draw_right_rtl_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    rx: int,
    cy: int,
    font,
    max_width: float,
    fill: tuple,
    line_gap: int = 10,
):
    """رسم فقرة عربية محاذية لليمين متعددة الأسطر داخل بطاقات النقاط"""
    lines = wrap_arabic_lines(text, font, max_width, draw)
    if not lines:
        return
    bbox = font.getbbox("أبج")
    line_h = (bbox[3] - bbox[1]) + line_gap
    total_h = line_h * len(lines) - line_gap
    y = cy - total_h // 2 + line_h // 2
    for line in lines:
        draw.text((rx, y), ar(line), fill=fill, font=font, anchor="rm")
        y += line_h


def render_tip_slide_overlay(
    tip: dict,
    stage: int,
    get_font_fn,
    width: int = 1080,
    height: int = 1920,
) -> Image.Image:
    """
    تصميم شرائح القصة التعليمية (3 مراحل في 15 ثانية):
    - stage 0: بطاقة العنوان التشويقي في المنتصف
    - stage 1..3: ظهور النقاط المرقمة تدريجياً (1، 2، 3)
    - stage 4: ظهور بطاقة الخلاصة الذهبية في الأسفل
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = width // 2

    # 1. بطاقة الترويسة العلوية الثابتة
    draw.rounded_rectangle([80, 185, width - 80, 335], radius=28, fill=(8, 12, 22, 198), outline=(212, 175, 55, 180), width=2)
    draw.line([(80, 45), (width - 80, 45)], fill=(212, 175, 55, 180), width=2)
    draw.text((cx, 236), ar("معلومة ذهبية تهمك"), fill=(255, 215, 0, 255), font=get_font_fn(52), anchor="mm")
    draw.text((cx, 298), ar(tip["category"]), fill=(210, 225, 240, 255), font=get_font_fn(32), anchor="mm")

    if stage == 0:
        # شريحة البداية: سؤال تشويقي كبير وواضح في المنتصف يجذب الانتباه خلال أول 3 ثوانٍ
        draw.rounded_rectangle([80, 460, width - 80, 1020], radius=34, fill=(10, 15, 28, 218), outline=(255, 215, 0, 235), width=3)
        draw_centered_rtl_block(
            draw,
            tip["hook"],
            cx=cx,
            cy=690,
            font=get_font_fn(50),
            max_width=820,
            fill=(255, 230, 130, 255),
            line_gap=18,
        )
        draw.rounded_rectangle([210, 880, width - 210, 950], radius=20, fill=(28, 36, 56, 220), outline=(0, 235, 145, 200), width=2)
        draw.text((cx, 915), ar("اعرف الإجابة في 3 خطوات سريعة"), fill=(0, 255, 157, 255), font=get_font_fn(30), anchor="mm")
    else:
        # عرض النقاط المرقمة من 1 إلى 3 تدريجياً
        card_tops = [365, 625, 885]
        card_h = 230
        revealed_points = min(3, stage)
        for idx in range(revealed_points):
            y1 = card_tops[idx]
            y2 = y1 + card_h
            cy_card = (y1 + y2) // 2
            draw.rounded_rectangle([80, y1, width - 80, y2], radius=26, fill=(10, 14, 24, 208), outline=(212, 175, 55, 185), width=2)
            # دائرة الرقم على اليمين
            bx, by, br = width - 145, cy_card, 34
            draw.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 215, 0, 240))
            draw.text((bx, by), str(idx + 1), fill=(12, 16, 28, 255), font=get_font_fn(40), anchor="mm")
            draw_right_rtl_block(
                draw,
                tip["points"][idx],
                rx=bx - 56,
                cy=cy_card,
                font=get_font_fn(35),
                max_width=700,
                fill=(255, 255, 255, 255),
                line_gap=12,
            )

        if stage >= 4:
            # بطاقة الخلاصة الذهبية في المرحلة الأخيرة
            ty1, ty2 = 1145, 1380
            draw.rounded_rectangle([80, ty1, width - 80, ty2], radius=26, fill=(36, 28, 8, 228), outline=(255, 215, 0, 245), width=3)
            draw_centered_rtl_block(
                draw,
                tip["takeaway"],
                cx=cx,
                cy=(ty1 + ty2) // 2,
                font=get_font_fn(36),
                max_width=840,
                fill=(255, 232, 140, 255),
                line_gap=14,
            )

    # 3. شارة السؤال التفاعلي السفلية (داخل المنطقة الآمنة)
    draw.rounded_rectangle([95, 1412, width - 95, 1492], radius=24, fill=(14, 18, 30, 218), outline=(255, 215, 0, 200), width=2)
    cta_font = get_font_fn(27) if len(tip["cta"]) > 45 else get_font_fn(30)
    draw.text((cx, 1452), ar(tip["cta"]), fill=(255, 230, 128, 255), font=cta_font, anchor="mm")

    return img


class GoldBonusShortsEngine:
    """محرك الفيديو الإضافي اليومي لليوتيوب شورتس (الليرات الذهبية / معلومات الذهب)"""

    def __init__(self):
        self.config = load_config()
        self.duration = float(self.config.get("video", {}).get("duration", 15))
        self.fps = int(self.config.get("video", {}).get("fps", 30))
        self.audio_mgr = AudioManager(CUSTOM_AUDIO_DIR, self.config)
        self.frame_gen = PerfectFrameGenerator(self.config)
        self.assembler = VideoAssembler(fps=self.fps)
        self.yt_uploader = YouTubeUploader(SCRIPT_DIR)

    def choose_mode(self, force_mode: str = None) -> str:
        if force_mode in ("coins_turkey", "gold_tip"):
            return force_mode
        cfg_mode = ((self.config.get("bonus_shorts") or {}).get("mode") or "gold_tip_only").strip().lower()
        if cfg_mode == "gold_tip_only":
            return "gold_tip"
        return "coins_turkey" if (date.today().toordinal() % 2 == 0) else "gold_tip"

    def _get_bg_path(self, offset: int) -> Path | None:
        bgs = sorted(TIKTOK_BG_DIR.glob("*.mp4")) if TIKTOK_BG_DIR.exists() else []
        if not bgs:
            return None
        return bgs[(date.today().toordinal() + offset) % len(bgs)]

    def build_coins_video(self, coins: dict, output_path: Path) -> tuple[Path, dict]:
        adapter = CoinsFrameAdapter(self.frame_gen)
        rows_data = adapter.get_rows_data(coins)
        audio_path = self.audio_mgr.get_audio_path(self.duration, TEMP_DIR)
        bg_path = self._get_bg_path(offset=5)
        if not bg_path:
            raise RuntimeError("لا توجد خلفيات فيديو في مجلد tiktok_backgrounds")

        # تدرّج الظهور عبر 15 ثانية مع إبراز التفاعل
        step_holds = [1.15, 1.15, 1.45, 1.15, max(1.0, self.duration - 4.90)]
        overlay_steps = []
        for idx in range(min(5, len(rows_data))):
            ov = render_glass_cards_overlay(
                title_ar=adapter.tiktok_title,
                prices={"date": coins["date"]},
                rows_data=rows_data,
                get_font_fn=self.frame_gen.get_font,
                revealed_count=idx + 1,
                country_code="turkey",
                prev_prices=None,
            )
            overlay_steps.append((ov, step_holds[idx]))

        self.assembler.assemble_overlay_sequence_with_bg(
            overlay_steps=overlay_steps,
            audio_path=audio_path,
            output_path=output_path,
            bg_video_path=bg_path,
            duration=self.duration,
            seed_offset=7,
            glow_y=1512,
        )

        today_str = coins["date"]
        ordinal = date.today().toordinal()
        titles = [
            f"🪙 كم سعر الليرة الذهبية وربع الليرة اليوم في تركيا؟ ({today_str}) #shorts",
            f"✨ أسعار الليرات الذهبية والفضة اليوم في تركيا ({today_str}) #shorts #ذهب",
        ]
        meta = {
            "title": titles[ordinal % len(titles)][:100],
            "description": (
                f"أسعار الليرات الذهبية في تركيا اليوم ({today_str}): الليرة الكاملة، النصف، الربع، ليرة أتا، وسعر غرام الفضة بالليرة التركية.\n\n"
                "💬 أيهما تفضل للادخار: الليرة الذهبية أم الغرام؟ اكتب رأيك بالتعليقات 👇\n"
                "📢 تيليغرام: https://t.me/as3aral\n\n"
                "#ذهب #أسعار_الذهب #تركيا #الليرة_الذهبية #ربع_ليرة #اسطنبول #shorts #gold"
            ),
            "tags": [
                "الليرة الذهبية في تركيا", "سعر ربع ليرة ذهب في تركيا", "سعر الذهب اليوم في تركيا",
                "نصف ليرة ذهب", "غرام الفضة", "تركيا", "shorts", "gold",
            ],
        }
        return output_path, meta

    def build_tip_video(self, tip: dict, output_path: Path) -> tuple[Path, dict]:
        from voiceover_manager import build_tip_script, build_youtube_audio_with_voice

        base_music = self.audio_mgr.get_audio_path(self.duration, TEMP_DIR)
        vo_script = build_tip_script(tip)
        audio_path = build_youtube_audio_with_voice(
            config=self.config,
            ffmpeg_bin=self.assembler.find_ffmpeg(),
            music_path=base_music,
            script_text=vo_script,
            duration=self.duration,
            out_tag=f"tip_{tip['id']}_{date.today().strftime('%Y%m%d')}",
            temp_dir=TEMP_DIR,
        )
        bg_path = self._get_bg_path(offset=9)
        if not bg_path:
            raise RuntimeError("لا توجد خلفيات فيديو في مجلد tiktok_backgrounds")

        # 5 مراحل قصة متتابعة تملأ 15 ثانية بوضوح كامل للقراءة
        holds = [2.40, 2.50, 2.50, 2.60, max(1.5, self.duration - 10.00)]
        overlay_steps = []
        for stage_idx, hold_sec in enumerate(holds):
            ov = render_tip_slide_overlay(tip=tip, stage=stage_idx, get_font_fn=self.frame_gen.get_font)
            overlay_steps.append((ov, hold_sec))

        self.assembler.assemble_overlay_sequence_with_bg(
            overlay_steps=overlay_steps,
            audio_path=audio_path,
            output_path=output_path,
            bg_video_path=bg_path,
            duration=self.duration,
            seed_offset=11,
            glow_y=1512,
        )

        meta = {
            "title": tip["yt_title"][:100],
            "description": (
                f"{tip['hook']}\n\n"
                + "\n".join(f"• {pt}" for pt in tip["points"])
                + f"\n\n✅ {tip['takeaway']}\n"
                + f"💬 {tip['cta']}\n"
                + "📢 تيليغرام: https://t.me/as3aral\n\n#ذهب #نصائح_الذهب #أسعار_الذهب #shorts #gold"
            ),
            "tags": tip["tags"],
        }
        return output_path, meta

    def run(self, force_mode: str = None, skip_publish: bool = False) -> dict:
        mode = self.choose_mode(force_mode)
        today_code = date.today().strftime("%Y%m%d")
        coins_data = None
        if mode == "coins_turkey":
            coins_data = TurkishCoinsPriceFetcher().fetch_coins()
            if not coins_data:
                logger.warning("⚠️ تعذر جلب أسعار الليرات — التحويل تلقائياً إلى فيديو نصيحة ذهبية.")
                mode = "gold_tip"

        if mode == "coins_turkey":
            out_file = OUTPUT_DIR / f"turkey_coins_{today_code}.mp4"
            logger.info("🪙 بدء إنتاج شورتس الليرات الذهبية والفضة في تركيا...")
            video_path, meta = self.build_coins_video(coins_data, out_file)
            bonus_type = "coins_turkey"
        else:
            week_num = date.today().toordinal() // 7
            slot = 0 if date.today().weekday() < 2 else 1
            tip_idx = (week_num * 2 + slot) % len(GOLD_TIPS)
            tip = GOLD_TIPS[tip_idx]
            out_file = OUTPUT_DIR / f"gold_tip_{tip['id']}_{today_code}.mp4"
            logger.info(f"💡 بدء إنتاج شورتس المعلومة الذهبية ({tip['id']})...")
            video_path, meta = self.build_tip_video(tip, out_file)
            bonus_type = f"gold_tip:{tip['id']}"

        results = {"youtube": False, "youtube_url": None, "bonus_type": bonus_type, "title": meta["title"]}
        if not skip_publish:
            yt_cfg = self.config.get("youtube", {})
            bonus_cfg = self.config.get("bonus_shorts", {})
            if bonus_cfg.get("youtube", True) and yt_cfg.get("auto_upload", False):
                try:
                    privacy = yt_cfg.get("privacy_status", "public")
                    uploaded = self.yt_uploader.upload_video(
                        video_path,
                        title=meta["title"],
                        description=meta["description"],
                        tags=meta["tags"],
                        privacy_status=privacy,
                    )
                    if uploaded:
                        logger.info(f"✅ تم نشر الشورتس الإضافي على YouTube: {uploaded}")
                        results["youtube"] = True
                        results["youtube_url"] = uploaded
                except Exception as e:
                    logger.error(f"❌ فشل رفع الشورتس الإضافي على يوتيوب: {e}")

        return {"video": str(video_path), "results": results, "meta": meta}


if __name__ == "__main__":
    mode_arg = None
    if "--mode" in sys.argv:
        idx = sys.argv.index("--mode")
        if idx + 1 < len(sys.argv):
            mode_arg = sys.argv[idx + 1].strip()
    engine = GoldBonusShortsEngine()
    engine.run(force_mode=mode_arg, skip_publish=("--no-publish" in sys.argv))
