import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from time import sleep, time

from sqlalchemy import select

from app.database.connection import get_session_factory
from app.models.extensions import EmailJob

logger = logging.getLogger(__name__)


def deliver(job: EmailJob) -> None:
    message = EmailMessage()
    message["From"] = os.getenv("SMTP_FROM", "arth@example.test")
    message["To"] = job.recipient
    message["Subject"] = job.subject
    message["Message-ID"] = f"<arth-job-{job.id}@example.test>"
    message.set_content(job.body)
    starttls = os.getenv("SMTP_STARTTLS") == "1"
    smtp_user = os.getenv("SMTP_USER")
    if smtp_user and not starttls:
        raise ValueError("SMTP authentication requires STARTTLS.")
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "25")), timeout=10) as smtp:
        if starttls:
            smtp.starttls(context=ssl.create_default_context())
        if smtp_user:
            smtp.login(smtp_user, os.environ.get("SMTP_PASSWORD", ""))
        smtp.send_message(message)


def process_one() -> bool:
    with get_session_factory().begin() as db:
        job = db.scalar(
            select(EmailJob)
            .where(EmailJob.run_after <= int(time()), EmailJob.attempts < 5)
            .order_by(EmailJob.run_after, EmailJob.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if job is None:
            return False
        try:
            deliver(job)
        except (OSError, smtplib.SMTPException, ValueError) as error:
            job.attempts += 1
            job.run_after = int(time()) + 30 * 2 ** (job.attempts - 1)
            logger.warning("Email job %s failed on attempt %s (%s)", job.id, job.attempts, type(error).__name__)
        else:
            db.delete(job)
        return True


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    while True:
        if not process_one():
            sleep(2)
