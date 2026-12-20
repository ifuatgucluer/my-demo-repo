#!/usr/bin/env python3
"""Email generated monthly expense reports using SMTP environment settings."""
from __future__ import annotations

import argparse
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path


def build_message(*, sender: str, recipient: str, subject: str, body: str, attachments: list[Path]) -> EmailMessage:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    for path in attachments:
        content = path.read_bytes()
        maintype, subtype = ("image", "png") if path.suffix.lower() == ".png" else ("application", "json")
        message.add_attachment(content, maintype=maintype, subtype=subtype, filename=path.name)
    return message


def send_email(message: EmailMessage, *, host: str, port: int, username: str | None, password: str | None, use_ssl: bool = False) -> None:
    smtp_class = smtplib.SMTP_SSL if use_ssl else smtplib.SMTP
    with smtp_class(host, port, timeout=30) as server:
        if not use_ssl:
            server.starttls()
        if username:
            server.login(username, password or "")
        server.send_message(message)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True)
    parser.add_argument("--forecast")
    parser.add_argument("--chart")
    parser.add_argument("--recipient", default=os.getenv("REPORT_EMAIL_TO"))
    parser.add_argument("--subject", default="Monthly expense report")
    parser.add_argument("--attachment", action="append", default=[], help="Additional file to attach; may be repeated")
    parser.add_argument("--dry-run", action="store_true", help="Build and validate the email without connecting to SMTP")
    args = parser.parse_args()
    if not args.recipient:
        raise SystemExit("Recipient is required via --recipient or REPORT_EMAIL_TO.")
    attachments = [Path(args.report)]
    if args.forecast:
        attachments.append(Path(args.forecast))
    if args.chart:
        attachments.append(Path(args.chart))
    attachments.extend(Path(path) for path in args.attachment)
    missing = [str(path) for path in attachments if not path.exists()]
    if missing:
        raise SystemExit(f"Attachment does not exist: {', '.join(missing)}")
    sender = os.getenv("REPORT_EMAIL_FROM", os.getenv("SMTP_USERNAME", "expense-reports@localhost"))
    message = build_message(
        sender=sender,
        recipient=args.recipient,
        subject=args.subject,
        body="Attached are the generated monthly expense category and forecast reports. Review predictions and assumptions before making financial decisions.",
        attachments=attachments,
    )
    if args.dry_run:
        print(f"Dry run: prepared email for {args.recipient} with {len(attachments)} attachment(s).")
        return
    host = os.getenv("SMTP_HOST")
    if not host:
        raise SystemExit("SMTP_HOST is required unless --dry-run is used.")
    send_email(
        message,
        host=host,
        port=int(os.getenv("SMTP_PORT", "587")),
        username=os.getenv("SMTP_USERNAME"),
        password=os.getenv("SMTP_PASSWORD"),
        use_ssl=os.getenv("SMTP_USE_SSL", "false").lower() in {"1", "true", "yes"},
    )
    print(f"Sent monthly expense report to {args.recipient}.")


if __name__ == "__main__":
    main()
