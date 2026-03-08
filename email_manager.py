import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.header import decode_header
import time
import re
from typing import List, Dict, Optional

class EmailManager:
    def __init__(self, user: str, password: str, imap_server: str, smtp_server: str):
        self.user = user
        self.password = password
        self.imap_server = imap_server
        self.smtp_server = smtp_server
        self.mail = None

    def connect_imap(self):
        try:
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.user, self.password)
            self.mail.select("inbox")
            return True
        except Exception as e:
            print(f"IMAP Connection Error: {e}")
            return False

    def fetch_new_emails(self) -> List[Dict]:
        if not self.mail:
            if not self.connect_imap(): return []
            
        emails = []
        try:
            self.mail.select("inbox")
            status, messages = self.mail.search(None, "UNSEEN")
            if status != "OK": return []

            for num in messages[0].split():
                status, data = self.mail.fetch(num, "(RFC822)")
                if status != "OK": continue
                
                raw_email = data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                # Extract basic headers
                subject = self._decode_header(msg.get("Subject"))
                sender = self._decode_header(msg.get("From"))
                date = msg.get("Date")
                message_id = msg.get("Message-ID")
                
                # Extract body
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        content_disposition = str(part.get("Content-Disposition"))
                        if content_type == "text/plain" and "attachment" not in content_disposition:
                            body = part.get_payload(decode=True).decode()
                            break
                else:
                    body = msg.get_payload(decode=True).decode()

                emails.append({
                    "id": message_id,
                    "sender": sender,
                    "subject": subject,
                    "timestamp": date,
                    "body": self._clean_body(body),
                    "raw_msg": msg
                })
            return emails
        except Exception as e:
            print(f"Fetch Error: {e}")
            return []

    def send_reply(self, to_email: str, subject: str, body: str, reply_to_id: Optional[str] = None):
        try:
            msg = MIMEText(body)
            msg["Subject"] = f"Re: {subject}" if not subject.startswith("Re:") else subject
            msg["From"] = self.user
            msg["To"] = to_email
            
            if reply_to_id:
                msg["In-Reply-To"] = reply_to_id
                msg["References"] = reply_to_id

            with smtplib.SMTP_SSL(self.smtp_server, 465) as server:
                server.login(self.user, self.password)
                server.sendmail(self.user, to_email, msg.as_string())
            return True
        except Exception as e:
            print(f"SMTP Error: {e}")
            return False

    def _decode_header(self, header):
        if not header: return ""
        decoded_bytes, charset = decode_header(header)[0]
        if isinstance(decoded_bytes, bytes):
            return decoded_bytes.decode(charset if charset else "utf-8")
        return decoded_bytes

    def _clean_body(self, text: str) -> str:
        # Strip common email signatures and historical threads
        text = re.split(r'From: |On .* wrote:', text)[0]
        text = re.sub(r'--\s*\n.*', '', text, flags=re.DOTALL) # Strip sigs after --
        return text.strip()

    def convert_to_pipeline_format(self, email_data: Dict) -> List[Dict[str, str]]:
        """Requirement 2: Structured conversation format."""
        return [
            {"speaker": "customer", "text": email_data["body"]}
        ]
