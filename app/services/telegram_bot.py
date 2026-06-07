import hashlib
import json
import os
import re
import shutil
import threading
import time
from uuid import uuid4

import requests
from loguru import logger

from app.config import config
from app.models import const
from app.models.schema import VideoParams
from app.services import llm
from app.services import playwright_uploader
from app.services import r2_telegram
from app.services import state as sm
from app.services import task as tm
from app.utils import utils


class TelegramTopicBot:
    def __init__(self):
        self._thread = None
        self._stop_event = threading.Event()
        self._offset = None
        self._running = False
        self._field_options: dict[str, str] = {}
        self._topic_options: dict[str, str] = {}

    def _config_value(self, *keys, default=""):
        for key in keys:
            value = os.environ.get(key)
            if value not in (None, ""):
                return value

        for key in keys:
            value = config.app.get(key)
            if value not in (None, ""):
                return value
        return default

    def _config_bool(self, *keys, default=False) -> bool:
        value = self._config_value(*keys, default=default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    def enabled(self) -> bool:
        return self._config_bool("telegram_topic_bot_enabled", "TELEGRAM_TOPIC_BOT_ENABLED")

    def configured(self) -> bool:
        return bool(self.enabled() and self.bot_token())

    def bot_token(self) -> str:
        return str(self._config_value("telegram_topic_bot_token", "TELEGRAM_TOPIC_BOT_TOKEN", "telegram_bot_token", "TELEGRAM_BOT_TOKEN") or "").strip()

    def allowed_chat_id(self) -> str:
        return str(self._config_value("telegram_topic_bot_chat_id", "TELEGRAM_TOPIC_BOT_CHAT_ID", "telegram_chat_id", "TELEGRAM_CHAT_ID") or "").strip()

    def api_base(self) -> str:
        return f"https://api.telegram.org/bot{self.bot_token()}"

    def start(self):
        if not self.configured():
            logger.info("Telegram topic bot is disabled or missing bot token")
            return
        if self._running:
            return

        logger.info(
            "starting Telegram topic bot: "
            f"allowed_chat_id={self.allowed_chat_id() or 'any'}, "
            f"token_configured={bool(self.bot_token())}"
        )
        self._delete_webhook()
        self._skip_existing_updates()
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, name="telegram-topic-bot", daemon=True)
        self._thread.start()
        logger.success("Telegram topic bot started. Send /topic <subject> to generate a video.")

    def stop(self):
        self._stop_event.set()
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def _request(self, method: str, payload: dict | None = None, files: dict | None = None, timeout: int = 30):
        url = f"{self.api_base()}/{method}"
        response = requests.post(url, data=payload or {}, files=files, timeout=timeout)
        try:
            data = response.json()
        except Exception:
            data = {"ok": False, "description": response.text}

        if not response.ok or not data.get("ok"):
            description = data.get("description") or response.text or "unknown error"
            error_code = data.get("error_code", response.status_code)
            raise RuntimeError(
                f"Telegram {method} failed, status={response.status_code}, "
                f"error_code={error_code}, description={description}"
            )
        return data

    def _delete_webhook(self):
        try:
            self._request(
                "deleteWebhook",
                payload={"drop_pending_updates": "true"},
                timeout=10,
            )
            logger.info("Telegram webhook deleted before long polling")
        except Exception as exc:
            logger.warning(f"failed to delete Telegram webhook: {str(exc)}")

    def _skip_existing_updates(self):
        try:
            data = self._request("getUpdates", payload={"timeout": 0}, timeout=10)
            updates = data.get("result", [])
            if not updates:
                return
            self._offset = max(update.get("update_id", 0) for update in updates) + 1
            self._request(
                "getUpdates",
                payload={"offset": self._offset, "timeout": 0},
                timeout=10,
            )
            logger.info(f"skipped {len(updates)} existing Telegram updates")
        except Exception as exc:
            logger.warning(f"failed to skip existing Telegram updates: {str(exc)}")

    def _send_message(self, chat_id: str | int, text: str, reply_markup: dict | None = None):
        try:
            payload = {
                "chat_id": chat_id,
                "text": text[:4096],
                "disable_web_page_preview": "false",
            }
            if reply_markup:
                payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)

            logger.info(
                "Telegram sendMessage: "
                f"chat_id={chat_id}, has_keyboard={bool(reply_markup)}, text={text[:120]!r}"
            )
            data = self._request("sendMessage", payload)
            result = data.get("result", {})
            logger.info(f"Telegram sendMessage ok: message_id={result.get('message_id')}")
            return result
        except Exception as exc:
            logger.error(f"failed to send Telegram message: {str(exc)}")
            return None

    def _send_photo(self, chat_id: str | int, photo_path: str, caption: str = ""):
        if not photo_path or not os.path.exists(photo_path):
            logger.warning(f"skip Telegram sendPhoto: file not found: {photo_path}")
            return None
        try:
            payload = {"chat_id": chat_id, "caption": caption[:1024]}
            with open(photo_path, "rb") as photo_file:
                data = self._request(
                    "sendPhoto",
                    payload=payload,
                    files={"photo": photo_file},
                    timeout=60,
                )
            result = data.get("result", {})
            logger.info(f"Telegram sendPhoto ok: message_id={result.get('message_id')}")
            return result
        except Exception as exc:
            logger.error(f"failed to send Telegram photo: {str(exc)}")
            return None

    def _edit_message(self, chat_id: str | int, message_id: int | None, text: str, reply_markup: dict | None = None):
        if not message_id:
            logger.warning("skip Telegram editMessageText: missing message_id")
            return None
        try:
            payload = {
                "chat_id": chat_id,
                "message_id": message_id,
                "text": text[:4096],
                "disable_web_page_preview": "false",
            }
            if reply_markup:
                payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)

            logger.info(
                "Telegram editMessageText: "
                f"chat_id={chat_id}, message_id={message_id}, "
                f"has_keyboard={bool(reply_markup)}, text={text[:120]!r}"
            )
            data = self._request("editMessageText", payload)
            result = data.get("result", {})
            logger.info(f"Telegram editMessageText ok: message_id={result.get('message_id')}")
            return result
        except Exception as exc:
            error_text = str(exc)
            lower_error = error_text.lower()
            harmless_errors = (
                "message is not modified",
                "message to edit not found",
                "message can't be edited",
                "message identifier is not specified",
            )
            if any(item in lower_error for item in harmless_errors):
                logger.info(f"skip Telegram editMessageText: {error_text}")
            else:
                logger.warning(f"failed to edit Telegram message: {error_text}")
            return None

    def _answer_callback_query(self, callback_query_id: str, text: str = ""):
        try:
            payload = {"callback_query_id": callback_query_id}
            if text:
                payload["text"] = text[:200]
            self._request("answerCallbackQuery", payload, timeout=10)
        except Exception as exc:
            logger.warning(f"failed to answer Telegram callback query: {str(exc)}")

    def _progress_message_text(self, subject: str, progress: int, status: str = "Đang tạo video") -> str:
        safe_progress = max(0, min(100, int(progress or 0)))
        filled = safe_progress // 10
        bar = "█" * filled + "░" * (10 - filled)
        return f"{status}: \"{subject}\"\n[{bar}] {safe_progress}%"

    def _field_option_id(self, field: str) -> str:
        digest = hashlib.sha1(field.strip().encode("utf-8")).hexdigest()[:12]
        self._field_options[digest] = field
        return digest

    def _field_choice_keyboard(self, option_id: str) -> dict:
        return {
            "inline_keyboard": [
                [
                    {"text": "Tự nhập chủ đề", "callback_data": f"manual:{option_id}"},
                    {"text": "Gợi ý chủ đề", "callback_data": f"suggest:{option_id}"},
                ]
            ]
        }

    def _topic_choice_keyboard(self, topics: list[str]) -> dict:
        keyboard = []
        for index, topic in enumerate(topics, start=1):
            option_id = uuid4().hex[:12]
            self._topic_options[option_id] = topic
            keyboard.append([{"text": f"Tạo video #{index}", "callback_data": f"topic:{option_id}"}])
        return {"inline_keyboard": keyboard}

    def _topic_suggestions_text(self, field: str, topics: list[str]) -> str:
        lines = [f"Chọn một chủ đề về \"{field}\" để tạo video:", ""]
        for index, topic in enumerate(topics, start=1):
            lines.append(f"{index}. {topic}")
        lines.append("")
        lines.append("Bấm nút tương ứng bên dưới để tạo video.")
        return "\n".join(lines)

    def _extract_field_from_choice_message(self, message: dict) -> str:
        text = str(message.get("text") or "")
        marker = 'lĩnh vực: "'
        if marker not in text:
            return ""
        field = text.split(marker, 1)[1]
        return field.split('"', 1)[0].strip()

    def _generate_topic_suggestions(self, field: str) -> list[str]:
        prompt = f"""
Bạn là chuyên gia nghĩ ý tưởng video ngắn viral cho TikTok/Reels.
Hãy tạo đúng 5 chủ đề video thật hấp dẫn về lĩnh vực: {field}

Yêu cầu:
- Viết bằng tiếng Việt tự nhiên.
- Mỗi chủ đề là một câu ngắn, rõ ý, có hook tò mò.
- Phù hợp để làm video voiceover 30-60 giây.
- Không dùng markdown, không hashtag.
- Trả về một JSON array hợp lệ gồm đúng 5 chuỗi.
- Không thêm chữ giải thích ngoài JSON.

Ví dụ format:
["Chủ đề 1", "Chủ đề 2", "Chủ đề 3", "Chủ đề 4", "Chủ đề 5"]
""".strip()
        logger.info(f"generating Telegram topic suggestions with LLM: field={field!r}")
        response = llm._generate_response(prompt=prompt)
        logger.info(f"Telegram topic suggestions raw LLM response: {response[:1000]!r}")
        topics = []
        try:
            parsed = json.loads(response)
            if isinstance(parsed, list):
                topics = [str(item).strip() for item in parsed if str(item).strip()]
        except Exception:
            match = re.search(r"\[.*\]", response or "", re.DOTALL)
            if match:
                try:
                    parsed = json.loads(match.group())
                    if isinstance(parsed, list):
                        topics = [str(item).strip() for item in parsed if str(item).strip()]
                except Exception:
                    topics = []

        if not topics:
            for line in response.splitlines():
                topic = line.strip(" -•0123456789.、\t")
                if topic and not topic.lower().startswith("error:"):
                    topics.append(topic)

        deduped = []
        seen = set()
        for topic in topics:
            topic = topic[:220]
            key = topic.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(topic)
            if len(deduped) >= 5:
                break
        return deduped

    def _delete_message(self, chat_id: str | int, message_id: int | None):
        if not message_id:
            return
        try:
            self._request(
                "deleteMessage",
                {
                    "chat_id": chat_id,
                    "message_id": message_id,
                },
            )
        except Exception as exc:
            logger.warning(f"failed to delete Telegram message: {str(exc)}")

    def _send_video(self, chat_id: str | int, video_path: str, caption: str):
        if not os.path.exists(video_path):
            self._send_message(chat_id, caption)
            return

        try:
            with open(video_path, "rb") as fp:
                self._request(
                    "sendVideo",
                    {"chat_id": chat_id, "caption": caption[:1024]},
                    files={"video": fp},
                    timeout=300,
                )
        except Exception as exc:
            logger.warning(f"failed to send Telegram video, fallback to text: {str(exc)}")
            self._send_message(chat_id, caption)

    def _cleanup_storage(self):
        storage_dir = utils.storage_dir(create=False)
        if not os.path.isdir(storage_dir):
            return
        try:
            shutil.rmtree(storage_dir)
            logger.info(f"cleaned storage directory: {storage_dir}")
        except Exception as exc:
            logger.warning(f"failed to clean storage directory: {str(exc)}")

    def _poll_loop(self):
        logger.info("Telegram topic bot polling loop started")
        while not self._stop_event.is_set():
            try:
                payload = {
                    "timeout": 30,
                    "allowed_updates": json.dumps(["message", "callback_query"], ensure_ascii=False),
                }
                if self._offset is not None:
                    payload["offset"] = self._offset
                data = self._request("getUpdates", payload=payload, timeout=40)
                updates = data.get("result", [])
                if updates:
                    logger.info(f"Telegram received updates: count={len(updates)}, current_offset={self._offset}")
                for update in updates:
                    self._offset = update.get("update_id", 0) + 1
                    logger.info(f"Telegram handling update_id={update.get('update_id')}, next_offset={self._offset}")
                    self._handle_update(update)
            except Exception as exc:
                logger.exception(f"Telegram topic bot polling failed: {str(exc)}")
                time.sleep(5)

    def _handle_update(self, update: dict):
        callback_query = update.get("callback_query")
        if callback_query:
            self._handle_callback_query(callback_query)
            return

        message = update.get("message") or update.get("channel_post") or {}
        text = str(message.get("text") or "").strip()
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        logger.info(
            "Telegram message received: "
            f"chat_id={chat_id}, message_id={message.get('message_id')}, text={text[:200]!r}"
        )
        if not chat_id:
            logger.warning("ignore Telegram update without chat_id")
            return
        if not text:
            logger.info(f"Telegram invalid non-text message: chat_id={chat_id}")
            self._send_message(chat_id, "Tin nhắn không hợp lệ. Gửi một lĩnh vực bất kỳ, hoặc /topic <chủ đề> để tạo video ngay.")
            return

        allowed_chat_id = self.allowed_chat_id()
        if allowed_chat_id and str(chat_id) != allowed_chat_id:
            logger.warning(f"ignore Telegram message from unauthorized chat_id: {chat_id}")
            self._send_message(chat_id, "Chat này chưa được phép dùng bot.")
            return

        command, _, rest = text.partition(" ")
        command = command.split("@", 1)[0].lower()
        if command == "/start":
            self._send_message(chat_id, "Gửi một lĩnh vực để bot gợi ý chủ đề, hoặc gửi /topic <chủ đề> để tạo video ngay.")
            return
        if command == "/topic":
            subject = rest.strip()
            if not subject:
                self._send_message(chat_id, "Vui lòng nhập chủ đề. Ví dụ: /topic 5 mẹo tiết kiệm tiền")
                return
            self._start_video_worker(str(chat_id), subject)
            return
        if command.startswith("/"):
            self._send_message(chat_id, "Lệnh không hợp lệ. Gửi một lĩnh vực để bot gợi ý chủ đề, hoặc /topic <chủ đề> để tạo video ngay.")
            return

        option_id = self._field_option_id(text)
        logger.info(
            "Telegram field option created: "
            f"chat_id={chat_id}, option_id={option_id}, field={text!r}, "
            f"total_field_options={len(self._field_options)}"
        )
        self._send_message(
            chat_id,
            f"Bạn muốn làm gì với lĩnh vực: \"{text}\"?",
            reply_markup=self._field_choice_keyboard(option_id),
        )

    def _handle_callback_query(self, callback_query: dict):
        callback_query_id = str(callback_query.get("id") or "")
        data = str(callback_query.get("data") or "")
        message = callback_query.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        message_id = message.get("message_id")
        logger.info(
            "Telegram callback received: "
            f"chat_id={chat_id}, message_id={message_id}, data={data!r}, "
            f"callback_query_id={callback_query_id}"
        )
        if not chat_id:
            logger.warning("ignore Telegram callback without chat_id")
            if callback_query_id:
                self._answer_callback_query(callback_query_id, "Không xác định được chat.")
            return

        allowed_chat_id = self.allowed_chat_id()
        if allowed_chat_id and str(chat_id) != allowed_chat_id:
            self._answer_callback_query(callback_query_id, "Chat này chưa được phép dùng bot.")
            return

        action, _, option_id = data.partition(":")
        field_from_message = self._extract_field_from_choice_message(message)
        field = self._field_options.get(option_id, "") or field_from_message
        if field and option_id and option_id not in self._field_options:
            self._field_options[option_id] = field
        logger.info(
            "Telegram callback parsed: "
            f"action={action!r}, option_id={option_id!r}, "
            f"known_field={option_id in self._field_options}, known_topic={option_id in self._topic_options}, "
            f"field_from_message={field_from_message!r}"
        )
        if action == "manual":
            logger.info(f"Telegram manual topic selected: chat_id={chat_id}, field={field!r}")
            self._answer_callback_query(callback_query_id, "Đã chọn tự nhập")
            self._edit_message(
                chat_id,
                message_id,
                f"Hãy gửi chủ đề cụ thể bằng lệnh:\n/topic <chủ đề>\n\nVí dụ:\n/topic 5 điều thú vị về {field or 'lĩnh vực này'}",
            )
            return

        if action == "suggest":
            logger.info(f"Telegram suggest topics selected: chat_id={chat_id}, field={field!r}")
            if not field:
                self._answer_callback_query(callback_query_id, "Nút này đã hết hạn")
                self._edit_message(chat_id, message_id, "Lựa chọn này đã hết hạn. Vui lòng gửi lại lĩnh vực để tạo gợi ý mới.")
                return
            self._answer_callback_query(callback_query_id, "Đang tạo gợi ý...")
            worker = threading.Thread(
                target=self._send_topic_suggestions,
                args=(str(chat_id), message_id, field),
                name="telegram-topic-suggestions",
                daemon=True,
            )
            worker.start()
            return

        if action == "topic":
            subject = self._topic_options.get(option_id, "")
            logger.info(f"Telegram topic button selected: chat_id={chat_id}, subject={subject!r}")
            self._answer_callback_query(callback_query_id)
            if not subject:
                self._edit_message(chat_id, message_id, "Chủ đề này đã hết hạn. Vui lòng gửi lại lĩnh vực để tạo gợi ý mới.")
                return
            self._edit_message(chat_id, message_id, f"Đã chọn chủ đề:\n{subject}")
            self._start_video_worker(str(chat_id), subject)
            return

        logger.warning(f"Telegram unknown callback action: data={data!r}")
        self._answer_callback_query(callback_query_id, "Lựa chọn không hợp lệ.")

    def _send_topic_suggestions(self, chat_id: str, message_id: int | None, field: str):
        logger.info(
            "Telegram topic suggestions requested: "
            f"chat_id={chat_id}, message_id={message_id}, field={field!r}"
        )
        if not field:
            logger.warning(f"Telegram topic suggestions missing field: chat_id={chat_id}, message_id={message_id}")
            self._edit_message(chat_id, message_id, "Không tìm thấy lĩnh vực. Vui lòng gửi lại lĩnh vực muốn làm video.")
            return

        self._edit_message(chat_id, message_id, f"Đang gợi ý chủ đề về: \"{field}\"...")
        try:
            topics = self._generate_topic_suggestions(field)
            logger.info(f"Telegram topic suggestions generated: field={field!r}, count={len(topics)}, topics={topics}")
        except Exception as exc:
            logger.exception(f"failed to generate Telegram topic suggestions: {str(exc)}")
            topics = []

        if not topics:
            logger.warning(f"Telegram topic suggestions empty: field={field!r}")
            self._edit_message(chat_id, message_id, "Không tạo được gợi ý. Bạn có thể gửi trực tiếp: /topic <chủ đề>")
            return

        self._edit_message(
            chat_id,
            message_id,
            self._topic_suggestions_text(field, topics),
            reply_markup=self._topic_choice_keyboard(topics),
        )

    def _start_video_worker(self, chat_id: str, subject: str):
        logger.info(f"Telegram starting video worker: chat_id={chat_id}, subject={subject!r}")
        worker = threading.Thread(
            target=self._generate_video_for_topic,
            args=(str(chat_id), subject),
            name="telegram-topic-task",
            daemon=True,
        )
        worker.start()

    def _build_params(self, subject: str) -> VideoParams:
        task_defaults = config.task_defaults
        app = config.app
        return VideoParams(
            video_subject=subject,
            video_language=task_defaults.get("video_language", ""),
            video_source=app.get("video_source", "pexels"),
            video_aspect=task_defaults.get("video_aspect", "9:16"),
            video_concat_mode=task_defaults.get("video_concat_mode", "random"),
            video_transition_mode=task_defaults.get("video_transition_mode", None),
            video_clip_duration=int(task_defaults.get("video_clip_duration", 5)),
            video_count=int(task_defaults.get("video_count", 1)),
            voice_name=task_defaults.get("voice_name", ""),
            voice_rate=float(task_defaults.get("voice_rate", 1.0)),
            voice_volume=float(task_defaults.get("voice_volume", 1.0)),
            bgm_type=task_defaults.get("bgm_type", "random"),
            bgm_file=task_defaults.get("bgm_file", ""),
            bgm_volume=float(task_defaults.get("bgm_volume", 0.2)),
            subtitle_enabled=bool(task_defaults.get("subtitle_enabled", True)),
            subtitle_position=task_defaults.get("subtitle_position", "bottom"),
            custom_position=float(task_defaults.get("custom_position", 70.0)),
            font_name=task_defaults.get("font_name", "STHeitiMedium.ttc"),
            font_size=int(task_defaults.get("font_size", 60)),
            text_fore_color=task_defaults.get("text_fore_color", "#FFFFFF"),
            text_background_color=task_defaults.get("subtitle_background_color", "#000000")
            if task_defaults.get("subtitle_background_enabled", False)
            else False,
            rounded_subtitle_background=bool(
                task_defaults.get("rounded_subtitle_background", False)
            ),
            subtitle_shadow_enabled=bool(
                task_defaults.get("subtitle_shadow_enabled", False)
            ),
            subtitle_shadow_color=task_defaults.get("subtitle_shadow_color", "#000000"),
            subtitle_shadow_opacity=float(
                task_defaults.get("subtitle_shadow_opacity", 0.75)
            ),
            subtitle_shadow_blur=int(task_defaults.get("subtitle_shadow_blur", 12)),
            subtitle_shadow_offset_x=int(
                task_defaults.get("subtitle_shadow_offset_x", 4)
            ),
            subtitle_shadow_offset_y=int(
                task_defaults.get("subtitle_shadow_offset_y", 6)
            ),
            subtitle_pop_animation=bool(
                task_defaults.get("subtitle_pop_animation", False)
            ),
            subtitle_max_width_ratio=float(
                task_defaults.get("subtitle_max_width_ratio", 0.75)
            ),
            subtitle_max_words_per_screen=int(
                task_defaults.get("subtitle_max_words_per_screen", 8)
            ),
            stroke_color=task_defaults.get("stroke_color", "#000000"),
            stroke_width=float(task_defaults.get("stroke_width", 1.5)),
            n_threads=int(task_defaults.get("n_threads", 2)),
            paragraph_number=int(task_defaults.get("paragraph_number", 1)),
        )

    def _generate_video_for_topic(self, chat_id: str, subject: str):
        task_id = str(uuid4())
        should_cleanup_storage = False
        progress_message = self._send_message(
            chat_id,
            self._progress_message_text(subject=subject, progress=0),
        )
        progress_message_id = progress_message.get("message_id") if progress_message else None

        try:
            params = self._build_params(subject)
            task_result = {"result": None, "error": None}

            def run_task():
                try:
                    task_result["result"] = tm.start(task_id=task_id, params=params, stop_at="video")
                except Exception as exc:
                    task_result["error"] = exc

            task_thread = threading.Thread(
                target=run_task,
                name="telegram-video-generator",
                daemon=True,
            )
            task_thread.start()

            last_progress = -1
            while task_thread.is_alive():
                task_state = sm.state.get_task(task_id) or {}
                progress = int(task_state.get("progress", 0) or 0)
                if progress != last_progress:
                    self._edit_message(
                        chat_id,
                        progress_message_id,
                        self._progress_message_text(subject=subject, progress=progress),
                    )
                    last_progress = progress
                time.sleep(3)

            task_thread.join()
            if task_result["error"]:
                raise task_result["error"]

            result = task_result["result"]
            task_state = sm.state.get_task(task_id) or {}
            if not result or task_state.get("state") == const.TASK_STATE_FAILED:
                self._delete_message(chat_id, progress_message_id)
                self._send_message(chat_id, f"Tạo video thất bại. Task ID: {task_id}")
                return

            self._edit_message(
                chat_id,
                progress_message_id,
                self._progress_message_text(subject=subject, progress=100, status="Đang upload R2"),
            )

            videos = result.get("videos") or []
            if not videos:
                self._delete_message(chat_id, progress_message_id)
                self._send_message(chat_id, f"Tạo video xong nhưng không tìm thấy file output. Task ID: {task_id}")
                return

            r2_urls = []
            for video_path in videos:
                upload_result = r2_telegram.r2_telegram_service.upload_video(
                    video_path=video_path,
                    task_id=task_id,
                )
                if upload_result.get("success") and upload_result.get("url"):
                    r2_urls.append(upload_result["url"])
                else:
                    logger.warning(
                        "failed to upload Telegram topic video to R2: "
                        f"{upload_result.get('error', 'unknown error')}"
                    )

            playwright_results = []
            if playwright_uploader.playwright_uploader.auto_upload_enabled():
                self._edit_message(
                    chat_id,
                    progress_message_id,
                    self._progress_message_text(subject=subject, progress=100, status="Đang đăng TikTok"),
                )
                for video_path in videos:
                    upload_result = playwright_uploader.playwright_uploader.upload_video(
                        video_path=video_path,
                        title=subject,
                        description="",
                        script=str(result.get("script") or ""),
                        language=str(params.video_language or "vi-VN"),
                    )
                    playwright_results.append(upload_result)
                    if upload_result.get("success"):
                        logger.info(f"TikTok Playwright upload succeeded: {video_path}")
                    else:
                        error_text = str(upload_result.get("error") or "unknown error")
                        caption_text = str(upload_result.get("caption") or "").strip()
                        caption_block = f"\nDesc TikTok:\n{caption_text[:1200]}\n" if caption_text else ""
                        logger.warning(f"TikTok Playwright upload failed: {error_text}")
                        links_text = "\n".join(r2_urls) if r2_urls else "Chưa có link R2."
                        self._delete_message(chat_id, progress_message_id)
                        if upload_result.get("needs_login") and upload_result.get("qr_screenshot"):
                            self._send_photo(
                                chat_id,
                                str(upload_result.get("qr_screenshot") or ""),
                                "TikTok chưa đăng nhập. Quét QR này trong 60s để đăng nhập.",
                            )
                        self._send_message(
                            chat_id,
                            "Video đã tạo xong nhưng đăng TikTok thất bại.\n"
                            f"Lỗi: {error_text[:1500]}\n"
                            f"Task ID: {task_id}\n"
                            f"R2:\n{links_text}\n"
                            f"{caption_block}"
                            "Storage chưa clear để debug/upload lại.",
                        )
                        return

            r2_done = len(r2_urls) == len(videos)
            tiktok_enabled = playwright_uploader.playwright_uploader.auto_upload_enabled()
            tiktok_done = (not tiktok_enabled) or (
                len(playwright_results) == len(videos)
                and all(item.get("success") for item in playwright_results)
            )
            should_cleanup_storage = r2_done and tiktok_done

            self._delete_message(chat_id, progress_message_id)
            if r2_urls:
                links = "\n".join(r2_urls)
                tiktok_status = ""
                caption_block = ""
                if playwright_results:
                    posted_count = sum(1 for item in playwright_results if item.get("success"))
                    tiktok_status = f"\nTikTok: đã đăng {posted_count}/{len(playwright_results)} clip."
                    first_caption = next((str(item.get("caption") or "").strip() for item in playwright_results if item.get("caption")), "")
                    if first_caption:
                        caption_block = f"\n\nDesc TikTok:\n{first_caption[:1200]}"
                    if posted_count < len(playwright_results):
                        tiktok_status += " Storage chưa clear để giữ file debug/upload lại."
                self._send_message(
                    chat_id,
                    f"Video chủ đề \"{subject}\" đã tạo xong:\n{links}{tiktok_status}{caption_block}",
                )
                return

            self._send_message(
                chat_id,
                f"Video đã tạo xong nhưng upload R2 thất bại. Task ID: {task_id}. Storage chưa clear để upload lại.",
            )
        except Exception as exc:
            logger.exception(f"Telegram topic video generation failed: {str(exc)}")
            self._delete_message(chat_id, progress_message_id)
            self._send_message(chat_id, f"Có lỗi khi tạo video: {str(exc)}\nTask ID: {task_id}")
        finally:
            if should_cleanup_storage:
                self._cleanup_storage()
            else:
                logger.info(f"storage cleanup skipped for task {task_id}: publish flow not fully completed")


telegram_topic_bot = TelegramTopicBot()
