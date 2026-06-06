import os
import re
import time
from pathlib import Path
from typing import Any

from loguru import logger

from app.config import config
from app.services import llm


class PlaywrightUploader:
    """
    Browser-based uploader for TikTok Studio using a persistent Playwright profile.

    First run should be non-headless so the owner can log in manually. The saved
    browser session will be reused on following runs.
    """

    def _config_value(self, *keys: str, default: Any = "") -> Any:
        for key in keys:
            value = os.environ.get(key)
            if value not in (None, ""):
                return value

        for key in keys:
            value = config.app.get(key)
            if value not in (None, ""):
                return value
        return default

    def _config_bool(self, *keys: str, default: bool = False) -> bool:
        value = self._config_value(*keys, default=default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def enabled(self) -> bool:
        return self._config_bool("playwright_upload_enabled", "PLAYWRIGHT_UPLOAD_ENABLED")

    def auto_upload_enabled(self) -> bool:
        return self.enabled() and self._config_bool(
            "playwright_upload_auto_upload",
            "PLAYWRIGHT_UPLOAD_AUTO_UPLOAD",
            default=False,
        )

    def platform(self) -> str:
        return str(self._config_value("playwright_upload_platform", "PLAYWRIGHT_UPLOAD_PLATFORM", default="tiktok") or "tiktok").strip().lower()

    def profile_dir(self) -> str:
        configured = str(self._config_value("playwright_upload_profile_dir", "PLAYWRIGHT_UPLOAD_PROFILE_DIR", default="") or "").strip()
        if configured:
            return configured
        return str(Path.cwd() / ".playwright" / "tiktok-profile")

    def headless(self) -> bool:
        return self._config_bool("playwright_upload_headless", "PLAYWRIGHT_UPLOAD_HEADLESS", default=False)

    def publish(self) -> bool:
        return self._config_bool("playwright_upload_publish", "PLAYWRIGHT_UPLOAD_PUBLISH", default=False)

    def viewport(self) -> dict:
        width = int(self._config_value("playwright_upload_viewport_width", "PLAYWRIGHT_UPLOAD_VIEWPORT_WIDTH", default=1440) or 1440)
        height = int(self._config_value("playwright_upload_viewport_height", "PLAYWRIGHT_UPLOAD_VIEWPORT_HEIGHT", default=1000) or 1000)
        return {"width": width, "height": height}

    def upload_video(self, video_path: str, title: str = "", description: str = "", script: str = "", language: str = "vi-VN") -> dict:
        if not self.enabled():
            return {"success": False, "skipped": True, "error": "Playwright upload disabled"}

        if self.platform() != "tiktok":
            return {"success": False, "error": f"Unsupported Playwright upload platform: {self.platform()}"}

        if not os.path.exists(video_path):
            return {"success": False, "error": f"Video file not found: {video_path}"}

        return self._upload_tiktok(video_path=video_path, title=title, description=description, script=script, language=language)

    def _upload_tiktok(self, video_path: str, title: str, description: str, script: str, language: str) -> dict:
        try:
            from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            logger.error(f"Playwright is not installed: {str(exc)}")
            return {
                "success": False,
                "error": "Missing dependency. Install with: pip install playwright && python -m playwright install chromium",
            }

        profile_dir = self.profile_dir()
        os.makedirs(profile_dir, exist_ok=True)
        caption = self._caption(title=title, description=description, script=script, language=language)
        viewport = self.viewport()
        logger.info(
            "starting TikTok Playwright upload: "
            f"video={video_path}, profile_dir={profile_dir}, headless={self.headless()}, "
            f"publish={self.publish()}, viewport={viewport}"
        )

        with sync_playwright() as p:
            browser = p.chromium.launch_persistent_context(
                user_data_dir=profile_dir,
                headless=self.headless(),
                viewport=viewport,
                args=["--disable-blink-features=AutomationControlled"],
            )
            page = self._single_page(browser)
            page.set_viewport_size(viewport)
            try:
                page.goto("https://www.tiktok.com/tiktokstudio/upload", wait_until="domcontentloaded", timeout=90_000)
                self._dismiss_guidance_if_visible(page)

                if self._looks_logged_out(page):
                    login_result = self._prepare_tiktok_qr_login(page)
                    if login_result.get("logged_in"):
                        page.goto("https://www.tiktok.com/tiktokstudio/upload", wait_until="domcontentloaded", timeout=90_000)
                        self._dismiss_guidance_if_visible(page)
                    else:
                        message = "TikTok chưa đăng nhập. Đã gửi QR login, hết 60s vẫn chưa đăng nhập."
                        logger.warning(message)
                        return {
                            "success": False,
                            "needs_login": True,
                            "qr_screenshot": login_result.get("qr_screenshot", ""),
                            "caption": caption,
                            "error": message,
                        }

                file_input = page.locator('input[type="file"]').first
                file_input.wait_for(state="attached", timeout=120_000)
                self._dismiss_guidance_if_visible(page)
                file_input.set_input_files(video_path)
                logger.info("TikTok video file selected, waiting for upload UI")

                self._dismiss_guidance_if_visible(page)
                self._fill_caption(page, caption)
                self._wait_until_upload_ready(page)
                self._dismiss_guidance_if_visible(page)

                if not self.publish():
                    message = "Đã upload clip lên TikTok Studio nhưng chưa bấm Post vì playwright_upload_publish=false."
                    logger.info(message)
                    return {"success": True, "draft": True, "published": False, "caption": caption, "message": message}

                if not self._click_post(page):
                    return {"success": False, "caption": caption, "error": "Không tìm thấy nút Post/Publish trên TikTok Studio"}

                self._dismiss_guidance_if_visible(page)
                self._click_post_now_if_visible(page)
                self._dismiss_guidance_if_visible(page)
                self._wait_for_publish_result(page)
                return {"success": True, "draft": False, "published": True, "caption": caption}
            except PlaywrightTimeoutError as exc:
                logger.exception(f"TikTok Playwright upload timed out: {str(exc)}")
                return {"success": False, "caption": caption, "error": f"TikTok upload timeout: {str(exc)}"}
            except Exception as exc:
                logger.exception(f"TikTok Playwright upload failed: {str(exc)}")
                return {"success": False, "caption": caption, "error": str(exc)}
            finally:
                if self._config_bool("playwright_upload_keep_browser_open", "PLAYWRIGHT_UPLOAD_KEEP_BROWSER_OPEN", default=False):
                    logger.info("keeping Playwright browser open for manual inspection")
                    while True:
                        time.sleep(3600)
                browser.close()

    def _single_page(self, browser):
        pages = browser.pages
        page = pages[0] if pages else browser.new_page()
        for extra_page in pages[1:]:
            try:
                extra_page.close()
            except Exception:
                pass
        return page

    def _caption(self, title: str, description: str, script: str = "", language: str = "vi-VN") -> str:
        max_len = int(self._config_value("playwright_upload_caption_max_length", "PLAYWRIGHT_UPLOAD_CAPTION_MAX_LENGTH", default=1800) or 1800)
        if self._config_bool("playwright_upload_ai_caption_enabled", "PLAYWRIGHT_UPLOAD_AI_CAPTION_ENABLED", default=True):
            try:
                metadata = llm.generate_social_metadata(
                    video_subject=title,
                    video_script=script or description,
                    language=language or "vi-VN",
                    platform="tiktok",
                )
                caption = self._metadata_to_caption(metadata)
                if caption:
                    logger.info(f"AI TikTok caption generated: {caption[:500]!r}")
                    return caption[:max_len]
            except Exception as exc:
                logger.warning(f"failed to generate AI TikTok caption, fallback to provided text: {str(exc)}")

        caption = description.strip() or title.strip() or "#shorts #viral"
        return caption[:max_len]

    def _metadata_to_caption(self, metadata: dict) -> str:
        title = str(metadata.get("title") or "").strip()
        caption = str(metadata.get("caption") or "").strip()
        hashtags = metadata.get("hashtags") or []
        hashtag_text = " ".join(str(tag).strip() for tag in hashtags if str(tag).strip())
        parts = [part for part in [title, caption, hashtag_text] if part]
        return "\n\n".join(parts).strip()

    def _looks_logged_out(self, page) -> bool:
        text = ""
        try:
            text = page.locator("body").inner_text(timeout=10_000).lower()
        except Exception:
            pass
        return any(token in text for token in ["log in", "login", "sign up", "sign in", "đăng nhập"])

    def _prepare_tiktok_qr_login(self, page) -> dict:
        screenshot_path = str(Path(self.profile_dir()).parent / "tiktok-login-qr.png")
        try:
            page.goto("https://www.tiktok.com/login", wait_until="domcontentloaded", timeout=90_000)
            qr_button = page.locator("div", has_text=re.compile(r"^Use QR code$", re.IGNORECASE)).first
            qr_button.wait_for(state="visible", timeout=30_000)
            qr_button.click(timeout=10_000)
            page.wait_for_timeout(3_000)
            page.screenshot(path=screenshot_path, full_page=True)
            logger.info(f"TikTok QR login screenshot saved: {screenshot_path}")

            deadline = time.time() + 60
            while time.time() < deadline:
                if not self._looks_logged_out(page):
                    logger.info("TikTok QR login completed")
                    return {"logged_in": True, "qr_screenshot": screenshot_path}
                try:
                    if "tiktokstudio" in page.url or "/upload" in page.url:
                        logger.info("TikTok QR login completed and redirected")
                        return {"logged_in": True, "qr_screenshot": screenshot_path}
                except Exception:
                    pass
                page.wait_for_timeout(2_000)
        except Exception as exc:
            logger.warning(f"failed to prepare TikTok QR login: {str(exc)}")
            try:
                page.screenshot(path=screenshot_path, full_page=True)
            except Exception:
                pass

        return {"logged_in": False, "qr_screenshot": screenshot_path if os.path.exists(screenshot_path) else ""}

    def _fill_caption(self, page, caption: str):
        if not caption:
            return

        selectors = [
            '[contenteditable="true"]',
            'div[role="textbox"]',
            'textarea',
        ]
        for selector in selectors:
            locator = page.locator(selector).first
            try:
                locator.wait_for(state="visible", timeout=45_000)
                locator.click(timeout=10_000)
                page.keyboard.press("Meta+A")
                page.keyboard.press("Control+A")
                page.keyboard.type(caption, delay=5)
                logger.info("TikTok caption filled")
                return
            except Exception:
                continue
        logger.warning("TikTok caption input not found; continuing without caption")

    def _wait_until_upload_ready(self, page):
        logger.info("waiting for TikTok upload processing to finish")
        deadline = time.time() + int(self._config_value("playwright_upload_ready_timeout", "PLAYWRIGHT_UPLOAD_READY_TIMEOUT", default=600) or 600)
        processing_pattern = re.compile(r"uploading|processing|đang tải|đang xử lý", re.IGNORECASE)
        while time.time() < deadline:
            try:
                body_text = page.locator("body").inner_text(timeout=5_000)
                has_processing_text = bool(processing_pattern.search(body_text))
                post_button_enabled = self._post_button_enabled(page)
                if post_button_enabled and not has_processing_text:
                    logger.info("TikTok upload appears ready")
                    return
            except Exception:
                pass
            time.sleep(5)
        logger.warning("TikTok upload ready wait timed out; continuing")

    def _post_button_enabled(self, page) -> bool:
        self._dismiss_guidance_if_visible(page)
        for name in ["Post now", "Post", "Publish", "Đăng", "Đăng bài"]:
            try:
                button = page.get_by_role("button", name=re.compile(f"^{re.escape(name)}$", re.IGNORECASE)).last
                if button.count() > 0 and button.is_enabled(timeout=1_000):
                    return True
            except Exception:
                continue
        return False

    def _dismiss_guidance_if_visible(self, page) -> bool:
        """Dismiss occasional TikTok upload guidance modal."""
        for name in ["Got it", "OK", "Okay", "Đã hiểu"]:
            try:
                button = page.get_by_role("button", name=re.compile(f"^{re.escape(name)}$", re.IGNORECASE)).last
                if button.count() > 0 and button.is_visible(timeout=1_000) and button.is_enabled(timeout=1_000):
                    button.click(timeout=5_000)
                    logger.info(f"dismissed TikTok guidance modal: {name}")
                    return True
            except Exception:
                continue
        return False

    def _click_post(self, page) -> bool:
        for name in ["Post", "Publish", "Đăng", "Đăng bài", "Post now"]:
            try:
                button = page.get_by_role("button", name=re.compile(f"^{re.escape(name)}$", re.IGNORECASE)).last
                if button.count() > 0 and button.is_enabled(timeout=3_000):
                    button.click(timeout=15_000)
                    logger.info(f"clicked TikTok publish button: {name}")
                    return True
            except Exception:
                continue
        return False

    def _click_post_now_if_visible(self, page) -> bool:
        """TikTok sometimes shows a second confirmation button labeled 'Post now'."""
        try:
            button = page.get_by_role("button", name=re.compile(r"^Post now$", re.IGNORECASE)).last
            button.wait_for(state="visible", timeout=30_000)
            if button.count() > 0 and button.is_enabled(timeout=3_000):
                button.click(timeout=15_000)
                logger.info("clicked TikTok confirmation button: Post now")
                return True
        except Exception:
            logger.info("TikTok Post now confirmation button not visible; continuing")
        return False

    def _wait_for_publish_result(self, page):
        try:
            page.wait_for_timeout(10_000)
            page.wait_for_load_state("networkidle", timeout=60_000)
        except Exception:
            pass


playwright_uploader = PlaywrightUploader()
