import hashlib
import hmac
import mimetypes
import os
from datetime import datetime, timezone
from urllib.parse import quote, urlparse, urlunparse

import requests
from loguru import logger

from app.config import config


_AWS_ALGORITHM = "AWS4-HMAC-SHA256"
_AWS_REGION = "auto"
_AWS_SERVICE = "s3"


def _config_value(*keys, default=""):
    for key in keys:
        value = os.environ.get(key)
        if value not in (None, ""):
            return value

    for key in keys:
        value = config.app.get(key)
        if value not in (None, ""):
            return value
    return default


def _config_bool(*keys, default=False) -> bool:
    value = _config_value(*keys, default=default)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def _quote_path(path: str) -> str:
    return "/".join(quote(part, safe="-_.~") for part in path.split("/"))


def _file_sha256(file_path: str) -> str:
    digest = hashlib.sha256()
    with open(file_path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sign(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).digest()


def _signature_key(secret_key: str, date_stamp: str) -> bytes:
    date_key = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    region_key = _sign(date_key, _AWS_REGION)
    service_key = _sign(region_key, _AWS_SERVICE)
    return _sign(service_key, "aws4_request")


class R2TelegramService:
    """
    Upload generated videos to Cloudflare R2 and notify a Telegram channel.

    R2 uses an S3-compatible API. This implementation signs a minimal PUT object
    request with AWS Signature V4 so the app does not need an extra boto3 dependency.
    """

    def _r2_settings(self) -> dict:
        return {
            "enabled": _config_bool("r2_enabled", "R2_ENABLED"),
            "auto_upload": _config_bool("r2_auto_upload", "R2_AUTO_UPLOAD"),
            "access_key_id": _config_value("r2_access_key_id", "R2_ACCESS_KEY_ID"),
            "secret_access_key": _config_value(
                "r2_secret_access_key", "R2_SECRET_ACCESS_KEY"
            ),
            "token": _config_value("r2_token", "R2_TOKEN"),
            "bucket": _config_value("r2_bucket", "R2_BUCKET"),
            "endpoint": _config_value("r2_endpoint", "R2_ENDPOINT"),
            "image_base_url": _config_value("r2_image_base_url", "R2_IMAGE_BASE_URL"),
            "upload_prefix": _config_value(
                "r2_upload_prefix", "R2_UPLOAD_PREFIX", default="moneyprinterturbo/videos"
            ),
        }

    def _telegram_settings(self) -> dict:
        return {
            "enabled": _config_bool("telegram_enabled", "TELEGRAM_ENABLED"),
            "bot_token": _config_value("telegram_bot_token", "TELEGRAM_BOT_TOKEN"),
            "chat_id": _config_value("telegram_chat_id", "TELEGRAM_CHAT_ID"),
            "send_video": _config_bool(
                "telegram_send_video", "TELEGRAM_SEND_VIDEO", default=True
            ),
        }

    def is_r2_configured(self) -> bool:
        settings = self._r2_settings()
        return bool(
            settings["enabled"]
            and settings["access_key_id"]
            and settings["secret_access_key"]
            and settings["bucket"]
            and settings["endpoint"]
            and settings["image_base_url"]
        )

    def auto_upload_enabled(self) -> bool:
        settings = self._r2_settings()
        return bool(settings["enabled"] and settings["auto_upload"])

    def is_telegram_configured(self) -> bool:
        settings = self._telegram_settings()
        return bool(settings["enabled"] and settings["bot_token"] and settings["chat_id"])

    def _object_key(self, video_path: str, task_id: str) -> str:
        settings = self._r2_settings()
        prefix = str(settings["upload_prefix"] or "").strip().strip("/")
        safe_task_id = str(task_id or "task").strip().strip("/").replace("\\", "-")
        filename = os.path.basename(video_path)
        parts = [part for part in [prefix, safe_task_id, filename] if part]
        return "/".join(parts)

    def _signed_put_headers(
        self,
        *,
        endpoint: str,
        bucket: str,
        object_key: str,
        access_key_id: str,
        secret_access_key: str,
        payload_hash: str,
        content_type: str,
        now: datetime,
    ) -> tuple[str, dict]:
        parsed_endpoint = urlparse(endpoint.rstrip("/"))
        if not parsed_endpoint.scheme or not parsed_endpoint.netloc:
            raise ValueError("R2_ENDPOINT must be a full URL, for example https://<account>.r2.cloudflarestorage.com")

        base_path = parsed_endpoint.path.strip("/")
        object_path = "/".join(part for part in [base_path, bucket, object_key] if part)
        canonical_uri = "/" + _quote_path(object_path)
        upload_url = urlunparse(
            (
                parsed_endpoint.scheme,
                parsed_endpoint.netloc,
                canonical_uri,
                "",
                "",
                "",
            )
        )

        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        credential_scope = f"{date_stamp}/{_AWS_REGION}/{_AWS_SERVICE}/aws4_request"

        canonical_headers = (
            f"content-type:{content_type}\n"
            f"host:{parsed_endpoint.netloc}\n"
            f"x-amz-content-sha256:{payload_hash}\n"
            f"x-amz-date:{amz_date}\n"
        )
        signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
        canonical_request = "\n".join(
            [
                "PUT",
                canonical_uri,
                "",
                canonical_headers,
                signed_headers,
                payload_hash,
            ]
        )
        string_to_sign = "\n".join(
            [
                _AWS_ALGORITHM,
                amz_date,
                credential_scope,
                hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            ]
        )
        signature = hmac.new(
            _signature_key(secret_access_key, date_stamp),
            string_to_sign.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        authorization = (
            f"{_AWS_ALGORITHM} Credential={access_key_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        return upload_url, {
            "Authorization": authorization,
            "Content-Type": content_type,
            "Host": parsed_endpoint.netloc,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }

    def upload_video(self, video_path: str, task_id: str) -> dict:
        settings = self._r2_settings()
        if not self.is_r2_configured():
            logger.warning("R2 is not configured. Skipping R2 upload.")
            return {"success": False, "error": "R2 not configured"}
        if not os.path.exists(video_path):
            logger.error(f"Video file not found for R2 upload: {video_path}")
            return {"success": False, "error": f"video file not found: {video_path}"}

        object_key = self._object_key(video_path, task_id)
        public_url = (
            settings["image_base_url"].rstrip("/")
            + "/"
            + _quote_path(object_key)
        )
        content_type = mimetypes.guess_type(video_path)[0] or "video/mp4"
        payload_hash = _file_sha256(video_path)

        try:
            upload_url, headers = self._signed_put_headers(
                endpoint=settings["endpoint"],
                bucket=settings["bucket"],
                object_key=object_key,
                access_key_id=settings["access_key_id"],
                secret_access_key=settings["secret_access_key"],
                payload_hash=payload_hash,
                content_type=content_type,
                now=datetime.now(timezone.utc),
            )
            logger.info(f"uploading generated video to R2: {object_key}")
            with open(video_path, "rb") as fp:
                response = requests.put(upload_url, headers=headers, data=fp, timeout=300)
            response.raise_for_status()
            logger.success(f"R2 upload completed: {public_url}")
            return {
                "success": True,
                "file": video_path,
                "key": object_key,
                "url": public_url,
            }
        except Exception as exc:
            logger.error(f"failed to upload video to R2: {str(exc)}")
            return {"success": False, "file": video_path, "error": str(exc)}

    def send_telegram_message(
        self, video_url: str, title: str, video_path: str | None = None
    ) -> dict:
        settings = self._telegram_settings()
        if not self.is_telegram_configured():
            logger.warning("Telegram is not configured. Skipping Telegram notification.")
            return {"success": False, "error": "Telegram not configured"}

        api_base = f"https://api.telegram.org/bot{settings['bot_token']}"
        title = (title or "Generated video").strip()
        message_text = f"{title}\n{video_url}"
        video_caption = message_text[:1024]

        try:
            if settings["send_video"]:
                response = requests.post(
                    f"{api_base}/sendVideo",
                    data={
                        "chat_id": settings["chat_id"],
                        "video": video_url,
                        "caption": video_caption,
                    },
                    timeout=60,
                )
                if response.ok:
                    logger.success("Telegram video notification sent")
                    return {"success": True, "method": "sendVideo"}
                logger.warning(
                    "Telegram sendVideo by URL failed: "
                    f"{response.status_code} {response.text}"
                )

                if video_path and os.path.exists(video_path):
                    with open(video_path, "rb") as fp:
                        response = requests.post(
                            f"{api_base}/sendVideo",
                            data={
                                "chat_id": settings["chat_id"],
                                "caption": video_caption,
                            },
                            files={"video": fp},
                            timeout=300,
                        )
                    if response.ok:
                        logger.success("Telegram video file notification sent")
                        return {"success": True, "method": "sendVideoFile"}
                    logger.warning(
                        "Telegram sendVideo by file failed, falling back to sendMessage: "
                        f"{response.status_code} {response.text}"
                    )

            response = requests.post(
                f"{api_base}/sendMessage",
                data={
                    "chat_id": settings["chat_id"],
                    "text": message_text[:4096],
                    "disable_web_page_preview": False,
                },
                timeout=30,
            )
            response.raise_for_status()
            logger.success("Telegram message notification sent")
            return {"success": True, "method": "sendMessage"}
        except Exception as exc:
            logger.error(f"failed to send Telegram notification: {str(exc)}")
            return {"success": False, "error": str(exc)}

    def publish_generated_videos(
        self, video_paths: list[str], title: str, task_id: str
    ) -> list[dict]:
        if not self.auto_upload_enabled():
            return []

        results = []
        for video_path in video_paths:
            upload_result = self.upload_video(video_path=video_path, task_id=task_id)
            telegram_result = None
            if upload_result.get("success") and upload_result.get("url"):
                telegram_result = self.send_telegram_message(
                    video_url=upload_result["url"],
                    title=title,
                    video_path=video_path,
                )
            results.append(
                {
                    "video": video_path,
                    "r2": upload_result,
                    "telegram": telegram_result,
                }
            )
        return results


r2_telegram_service = R2TelegramService()
