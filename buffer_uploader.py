#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
أداة النشر التلقائي إلى تيك توك عبر Buffer Official GraphQL API
(شريك رسمي معتمد لدى تيك توك - بدون متصفح وبدون بروكسي هاتف)
"""

import os
import json
import time
import logging
from pathlib import Path
import requests

logger = logging.getLogger("BufferUploader")

BUFFER_API_URL = "https://api.buffer.com"


class BufferTikTokUploader:
    def __init__(self, api_key: str = None, channel_id: str = None):
        self.api_key = (api_key or os.environ.get("BUFFER_API_KEY", "")).strip()
        self.channel_id = (channel_id or os.environ.get("BUFFER_TIKTOK_CHANNEL_ID", "")).strip()

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _gql(self, query: str, variables: dict = None, timeout: int = 60) -> dict:
        payload = {"query": query}
        if variables is not None:
            payload["variables"] = variables
        r = requests.post(BUFFER_API_URL, headers=self._headers(), json=payload, timeout=timeout)
        r.raise_for_status()
        return r.json()

    def resolve_tiktok_channel_id(self) -> str | None:
        """التحقق من قناة تيك توك المربوطة في Buffer وجلب معرّفها تلقائياً عند الحاجة"""
        if self.channel_id:
            return self.channel_id
        if not self.api_key:
            return None
        try:
            r_org = self._gql("query { account { organizations { id } } }", timeout=20)
            orgs = r_org.get("data", {}).get("account", {}).get("organizations", [])
            for org in orgs:
                oid = org.get("id")
                if not oid:
                    continue
                r_ch = self._gql(
                    f'query {{ channels(input: {{ organizationId: "{oid}" }}) {{ id name service }} }}',
                    timeout=20,
                )
                for ch in r_ch.get("data", {}).get("channels", []):
                    if (ch.get("service") or "").lower() == "tiktok":
                        self.channel_id = ch["id"]
                        logger.info(f"🔗 تم اكتشاف قناة تيك توك في Buffer: {ch.get('name')} ({self.channel_id})")
                        return self.channel_id
        except Exception as e:
            logger.error(f"❌ تعذر جلب قناة تيك توك من Buffer: {e}")
        return None

    def _upload_via_github_release(self, video_path: Path) -> str | None:
        """رفع الفيديو مؤقتاً إلى GitHub Releases (سريع وموثوق 100% من GitHub Actions بدون حظر)"""
        tok = (os.environ.get("GITHUB_TOKEN") or "").strip()
        repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
        if not tok or not repo:
            cfg_path = Path(__file__).parent / "cloud_config.json"
            if cfg_path.exists():
                try:
                    cc = json.loads(cfg_path.read_text(encoding="utf-8"))
                    tok = tok or (cc.get("token") or "").strip()
                    if not repo and cc.get("owner") and cc.get("repo"):
                        repo = f"{cc['owner']}/{cc['repo']}"
                except Exception:
                    pass
        if not tok:
            return None
        repo = repo or "Ibrahim5432/gold-shorts-cloud"
        hdrs = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}

        r_rel = requests.get(f"https://api.github.com/repos/{repo}/releases/tags/temp-media", headers=hdrs, timeout=15)
        if r_rel.status_code == 404:
            r_rel = requests.post(
                f"https://api.github.com/repos/{repo}/releases",
                headers=hdrs,
                json={"tag_name": "temp-media", "name": "Temporary Media Cache", "draft": False, "prerelease": True},
                timeout=15,
            )
            r_rel.raise_for_status()
        elif r_rel.status_code != 200:
            raise RuntimeError(f"release lookup status={r_rel.status_code}")

        rel = r_rel.json()
        upload_base = rel["upload_url"].split("{")[0]
        assets = rel.get("assets", [])
        for asset in assets:
            if asset.get("name") == video_path.name:
                requests.delete(f"https://api.github.com/repos/{repo}/releases/assets/{asset['id']}", headers=hdrs, timeout=15)
        # تنظيف الملفات القديمة إذا تجاوزت 4 ملفات لإبقاء الإصدار خفيفاً
        if len(assets) > 4:
            for old_asset in sorted(assets, key=lambda a: a.get("updated_at", ""))[:-3]:
                if old_asset.get("name") != video_path.name:
                    requests.delete(f"https://api.github.com/repos/{repo}/releases/assets/{old_asset['id']}", headers=hdrs, timeout=15)

        with open(video_path, "rb") as f:
            ru = requests.post(
                f"{upload_base}?name={video_path.name}",
                headers={**hdrs, "Content-Type": "video/mp4"},
                data=f,
                timeout=90,
            )
        ru.raise_for_status()
        dl_url = ru.json()["browser_download_url"]
        rh = requests.head(dl_url, allow_redirects=True, timeout=15)
        if rh.status_code == 200:
            logger.info(f"☁️ تم رفع الفيديو عبر GitHub Release لـ Buffer: {dl_url}")
            return dl_url
        raise RuntimeError(f"github release HEAD status={rh.status_code}")

    def _upload_temp_public_mp4(self, video_path: Path) -> str:
        """رفع ملف الفيديو مؤقتاً للحصول على رابط MP4 مباشر يسحبه Buffer"""
        errors = []

        # 0. GitHub Releases (المصدر الأساسي الأكثر موثوقية وسرعة)
        try:
            gh_url = self._upload_via_github_release(video_path)
            if gh_url:
                return gh_url
        except Exception as e:
            errors.append(f"gh_release err={e}")

        # 1. uguu.se (احتياطي)
        try:
            with open(video_path, "rb") as f:
                r = requests.post(
                    "https://uguu.se/upload",
                    files={"files[]": (video_path.name, f, "video/mp4")},
                    timeout=120,
                )
            if r.status_code == 200:
                files_list = r.json().get("files", [])
                if files_list and files_list[0].get("url"):
                    url = files_list[0]["url"]
                    rh = requests.head(url, timeout=15)
                    if rh.status_code == 200:
                        logger.info(f"☁️ تم رفع الفيديو مؤقتاً إلى uguu.se لـ Buffer: {url}")
                        return url
            errors.append(f"uguu status={r.status_code}")
        except Exception as e:
            errors.append(f"uguu err={e}")

        # 2. litterbox.catbox.moe (احتياطي مباشر لمدة ساعة واحدة)
        try:
            with open(video_path, "rb") as f:
                r = requests.post(
                    "https://litterbox.catbox.moe/resources/internals/api.php",
                    data={"reqtype": "fileupload", "time": "1h"},
                    files={"fileToUpload": (video_path.name, f, "video/mp4")},
                    timeout=120,
                )
            txt = r.text.strip()
            if r.status_code == 200 and txt.startswith("https://"):
                rh = requests.head(txt, timeout=15)
                if rh.status_code == 200:
                    logger.info(f"☁️ تم رفع الفيديو مؤقتاً إلى litterbox لـ Buffer: {txt}")
                    return txt
            errors.append(f"litterbox status={r.status_code}")
        except Exception as e:
            errors.append(f"litterbox err={e}")

        # 3. 0x0.st (احتياطي ثالث)
        try:
            with open(video_path, "rb") as f:
                r = requests.post(
                    "https://0x0.st",
                    files={"file": (video_path.name, f, "video/mp4")},
                    headers={"User-Agent": "gold-shorts-publisher/1.0"},
                    timeout=120,
                )
            txt = r.text.strip()
            if r.status_code == 200 and txt.startswith("https://"):
                logger.info(f"☁️ تم رفع الفيديو مؤقتاً إلى 0x0.st لـ Buffer: {txt}")
                return txt
            errors.append(f"0x0 status={r.status_code}")
        except Exception as e:
            errors.append(f"0x0 err={e}")

        raise RuntimeError(f"فشل رفع الفيديو المؤقت لـ Buffer عبر جميع المضيفين: {'; '.join(errors)}")

    def upload_video(
        self,
        video_path: Path,
        description: str,
        thumbnail_offset_ms: int = 4500,
    ) -> str | None:
        """إرسال الفيديو للنشر الفوري على تيك توك عبر Buffer Official GraphQL API"""
        if not video_path.exists():
            raise FileNotFoundError(f"ملف الفيديو غير موجود: {video_path}")
        if not self.is_configured():
            logger.error("❌ لم يتم ضبط BUFFER_API_KEY.")
            return None

        ch_id = self.resolve_tiktok_channel_id()
        if not ch_id:
            logger.error("❌ لم يتم العثور على قناة تيك توك مربوطة في Buffer.")
            return None

        public_url = self._upload_temp_public_mp4(video_path)

        mut = """
        mutation CreateTikTokPost($input: CreatePostInput!) {
          createPost(input: $input) {
            __typename
            ... on PostActionSuccess {
              post {
                id
                status
                externalLink
              }
            }
            ... on InvalidInputError { message }
            ... on UnauthorizedError { message }
            ... on LimitReachedError { message }
            ... on RestProxyError { message }
            ... on UnexpectedError { message }
          }
        }
        """
        variables = {
            "input": {
                "channelId": ch_id,
                "text": description,
                "schedulingType": "automatic",
                "mode": "shareNow",
                "needsApproval": False,
                "assets": [
                    {
                        "video": {
                            "url": public_url,
                            "metadata": {
                                "thumbnailOffset": int(thumbnail_offset_ms),
                            },
                        }
                    }
                ],
            }
        }

        resp = self._gql(mut, variables=variables, timeout=90)
        res = resp.get("data", {}).get("createPost", {})
        if res.get("__typename") != "PostActionSuccess":
            logger.error(f"❌ رفض Buffer طلب النشر: {res or resp}")
            return None

        post = res.get("post") or {}
        pid = post.get("id")
        logger.info(f"🚀 تم إرسال الفيديو إلى Buffer الرسمي (post_id={pid}) — جاري انتظار تأكيد النشر من تيك توك...")

        q_poll = """
        query CheckPost($input: PostInput!) {
          post(input: $input) {
            id
            status
            sentAt
            externalLink
            error { __typename }
          }
        }
        """
        for _ in range(30):
            time.sleep(6)
            try:
                rp = self._gql(q_poll, variables={"input": {"id": pid}}, timeout=20)
                pinfo = rp.get("data", {}).get("post") or {}
                st = (pinfo.get("status") or "").lower()
                ext = pinfo.get("externalLink")
                if st == "sent":
                    final_url = ext or "https://www.tiktok.com/@as3aral"
                    logger.info(f"🎉 اكتمل النشر عبر Buffer Official API بنجاح: {final_url}")
                    return final_url
                if st == "error" or pinfo.get("error"):
                    logger.error(f"❌ فشل النشر في Buffer بعد الإرسال: {pinfo}")
                    return None
            except Exception as e:
                logger.warning(f"تنبيه أثناء متابعة حالة منشور Buffer: {e}")

        logger.info("⏳ ما يزال المنشور قيد الإرسال في Buffer (تم قبوله ولن نعيد إرساله منعاً للتكرار).")
        return "https://www.tiktok.com/@as3aral"
