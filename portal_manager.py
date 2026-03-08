"""
Zenith Absolute v12.0 - Unified Portal Manager
EmailPortal: Real IMAP/SMTP with fallback to Mock Mode
SlackPortal / WhatsAppPortal: Mock (extend with real APIs)
"""
import abc
import imaplib
import smtplib
import email as email_lib
from email.mime.text import MIMEText
from email.header import decode_header
import time
import uuid
import re
import json
import os
from typing import List, Dict, Any, Optional

CONFIG_FILE = "email_config.json"

def load_email_config() -> Optional[Dict]:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return None

class Portal(abc.ABC):
    @abc.abstractmethod
    def fetch_messages(self) -> List[Dict[str, Any]]:
        pass

    @abc.abstractmethod
    def send_reply(self, recipient: str, text: str, context: Dict = None) -> bool:
        pass

class EmailPortal(Portal):
    def __init__(self):
        self.config = load_email_config()
        self._mail = None
        self._last_config_check = 0

    def _refresh_config(self):
        """Hot-reload config if file has changed."""
        if time.time() - self._last_config_check > 10:
            self.config = load_email_config()
            self._last_config_check = time.time()

    def fetch_messages(self) -> List[Dict]:
        self._refresh_config()
        if not self.config:
            # Fallback: Mock Mode
            if int(time.time()) % 20 < 5:
                return [{
                    "id": f"email_mock_{str(uuid.uuid4())[:8]}",
                    "sender": "customer@example.com",
                    "subject": "Mock: Broken Item #90210",
                    "body": "Hi, my order arrived broken. I need a refund immediately!",
                    "timestamp": time.ctime(),
                    "_mock": True
                }]
            return []

        # Real IMAP Fetch
        try:
            if not self._mail:
                self._mail = imaplib.IMAP4_SSL(self.config["imap_server"])
                self._mail.login(self.config["email"], self.config["password"])

            self._mail.select("inbox")
            status, uids = self._mail.uid("search", None, "UNSEEN")
            if status != "OK" or not uids[0].split():
                return []

            messages = []
            for uid in uids[0].split()[-5:]:  # Max 5 at once
                status, data = self._mail.uid("fetch", uid, "(RFC822)")
                if status != "OK":
                    continue
                msg = email_lib.message_from_bytes(data[0][1])
                body = self._get_body(msg)
                messages.append({
                    "id": f"imap_{uid.decode()}",
                    "sender": self._decode_hdr(msg.get("From", "")),
                    "subject": self._decode_hdr(msg.get("Subject", "(No Subject)")),
                    "body": self._clean(body),
                    "timestamp": msg.get("Date", time.ctime()),
                    "_mock": False
                })
            return messages

        except Exception as e:
            print(f"[EMAIL] IMAP error: {e}")
            self._mail = None  # Reset so it reconnects next cycle
            return []

    def send_reply(self, recipient, text, context=None) -> bool:
        self._refresh_config()
        if not self.config:
            print(f"[EMAIL] MOCK SMTP: Would send to {recipient}")
            return True
        try:
            msg = MIMEText(text)
            subject = context.get("subject", "Re: Your Message") if context else "Re: Your Message"
            msg["Subject"] = f"Re: {subject}" if not subject.lower().startswith("re:") else subject
            msg["From"] = self.config["email"]
            msg["To"] = recipient
            with smtplib.SMTP_SSL(self.config["smtp_server"], 465) as srv:
                srv.login(self.config["email"], self.config["password"])
                srv.sendmail(self.config["email"], recipient, msg.as_string())
            print(f"[EMAIL] SMTP_SENT to {recipient}")
            return True
        except Exception as e:
            print(f"[EMAIL] SMTP error: {e}")
            return False

    def _get_body(self, msg) -> str:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                    try: return part.get_payload(decode=True).decode()
                    except: pass
        else:
            try: return msg.get_payload(decode=True).decode()
            except: return msg.get_payload()
        return ""

    def _decode_hdr(self, hdr: str) -> str:
        if not hdr: return ""
        decoded, charset = decode_header(hdr)[0]
        if isinstance(decoded, bytes):
            return decoded.decode(charset or "utf-8", errors="ignore")
        return decoded

    def _clean(self, text: str) -> str:
        text = re.split(r"\nOn .* wrote:", text)[0]
        text = re.sub(r"--\s*\n.*", "", text, flags=re.DOTALL)
        return text.strip()


class SlackPortal(Portal):
    def fetch_messages(self) -> List[Dict]:
        if int(time.time()) % 30 < 5:
            return [{"id": f"slack_{str(uuid.uuid4())[:8]}", "sender": "slack_user_42",
                     "subject": "Slack Message", "body": "App Issue on my mobile. Need help!", "timestamp": time.ctime()}]
        return []
    def send_reply(self, recipient, text, context=None):
        print(f"[SLACK] DISPATCH: {text[:60]}... -> {recipient}")
        return True

class WhatsAppPortal(Portal):
    def fetch_messages(self) -> List[Dict]:
        if int(time.time()) % 45 < 5:
            return [{"id": f"wa_{str(uuid.uuid4())[:8]}", "sender": "+1234567890",
                     "subject": "WhatsApp Msg", "body": "App crashes on billing page!", "timestamp": time.ctime()}]
        return []
    def send_reply(self, recipient, text, context=None):
        print(f"[WHATSAPP] DISPATCH: {text[:60]}... -> {recipient}")
        return True

class PortalManager:
    def __init__(self):
        self.portals = {
            "email": EmailPortal(),
            "slack": SlackPortal(),
            "whatsapp": WhatsAppPortal()
        }

    def get_all_messages(self) -> List[Dict[str, Any]]:
        all_msgs = []
        for p_name, p_obj in self.portals.items():
            try:
                msgs = p_obj.fetch_messages()
                for m in msgs:
                    m["platform"] = p_name
                all_msgs.extend(msgs)
            except Exception as e:
                print(f"[PORTAL:{p_name}] poll error: {e}")
        return all_msgs

    def reply(self, platform: str, recipient: str, text: str, context: Dict = None):
        if platform in self.portals:
            return self.portals[platform].send_reply(recipient, text, context)
        return False
