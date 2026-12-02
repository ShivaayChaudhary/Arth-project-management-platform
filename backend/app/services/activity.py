from os import getenv
from time import time

from sqlalchemy.orm import Session

from app.models.extensions import Activity, EmailJob


def record(db: Session, actor_id: int, project_id: int, action: str, target_id: int) -> None:
    db.add(Activity(actor_id=actor_id, project_id=project_id, action=action, target_id=target_id))


def notify(db: Session, recipient: str, subject: str, body: str) -> None:
    if getenv("SMTP_HOST"):
        db.add(EmailJob(recipient=recipient, subject=subject, body=body, run_after=int(time())))
