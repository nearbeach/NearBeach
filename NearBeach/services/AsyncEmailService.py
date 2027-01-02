from typing import List, Optional, Tuple

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

import threading, logging

# (filename, content, mimetype)
Attachment = Tuple[str, str, str]


class AsyncEmailService(threading.Thread):
    """Service to help send emails asynchronously"""

    def __init__(
        self,
        subject: str,
        template: str,
        recipient_list: List[str],
        context: dict,
        attachments: Optional[List[Attachment]] = None,
    ) -> None:
        """Initialise the class"""
        self.subject = subject
        self.template = template
        self.recipient_list = recipient_list
        self.context = context
        self.attachments = attachments or []
        threading.Thread.__init__(self)

    def send_now(self) -> None:
        """Send in the calling thread. Raises when the email can not be sent"""
        html_content = render_to_string(
            template_name=self.template,
            context=self.context,
        )

        email = EmailMultiAlternatives(
            subject=self.subject,
            body=strip_tags(html_content),
            to=self.recipient_list,
        )

        email.attach_alternative(html_content, "text/html")
        for filename, content, mimetype in self.attachments:
            email.attach(filename, content, mimetype)
        email.send()

    def run(self) -> None:
        """Send emails asynchronously"""
        try:
            self.send_now()
        except Exception as e:
            logging.error(e)
