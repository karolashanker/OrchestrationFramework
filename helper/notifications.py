"""Email notification helpers for the OrchestrationFramework project.

Sends plain-text email over SMTP (e.g. Gmail with an app password) and
provides a decorator that alerts a mailing list when a wrapped function
fails. Keep SMTP credentials in a Databricks secret scope and read them
with ``get_smtp_credentials`` instead of hard-coding them.
"""

import smtplib
import traceback
from email.mime.text import MIMEText
from functools import wraps


def send_email_notification(subject: str, body: str, recipients,
                            smtp_host: str = "smtp.gmail.com",
                            smtp_port: int = 587,
                            sender: str = None,
                            username: str = None,
                            password: str = None,
                            use_tls: bool = True) -> bool:
    """Send a plain-text email over SMTP. Returns True on success.

    Args:
        subject: subject line of the email.
        body: plain-text message body.
        recipients: one address (str) or a list of addresses.
        smtp_host: SMTP server. Defaults to Gmail; a Gmail sender must use
            an app password (https://myaccount.google.com/apppasswords).
        smtp_port: 587 (STARTTLS) by default; use 465 for SSL-only servers
            (then ``use_tls`` is ignored).
        sender: From address. Defaults to ``username`` or, failing that,
            the first recipient.
        username / password: SMTP login. When omitted the server is used
            without authentication (only works for internal relays that
            allow it).
        use_tls: upgrade the connection with STARTTLS after connecting
            (ignored for port 465).

    Failures to send are printed and returned as False rather than
    raised, so a broken notification never masks the real error in a
    pipeline. Use the boolean return value if you need to react.
    """
    recipients = [recipients] if isinstance(recipients, str) else list(recipients)
    if not recipients:
        raise ValueError("recipients must not be empty")

    sender = sender or username or recipients[0]

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = ", ".join(recipients)

    try:
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=30)
            if use_tls:
                server.starttls()
        try:
            if username:
                server.login(username, password)
            server.send_message(msg)
        finally:
            server.quit()
        return True
    except (smtplib.SMTPException, OSError) as exc:
        print(f"[send_email_notification] could not send email to {recipients}: {exc}")
        return False


def get_smtp_credentials(scope: str,
                         username_key: str = "smtp_username",
                         password_key: str = "smtp_password") -> dict:
    """Read SMTP credentials from a Databricks secret scope.

    Create the secrets once with the CLI, e.g.::

        databricks secrets create-scope notifications
        databricks secrets put-secret notifications smtp_username
        databricks secrets put-secret notifications smtp_password

    Returns a dict like ``{"username": ..., "password": ...}`` suitable
    for the ``username`` / ``password`` arguments of
    ``send_email_notification``. Only works when running inside a
    Databricks notebook or job (where ``dbutils`` is available).
    """
    from databricks.sdk.runtime import dbutils  # available on Databricks

    return {
        "username": dbutils.secrets.get(scope=scope, key=username_key),
        "password": dbutils.secrets.get(scope=scope, key=password_key),
    }


def notify_error(recipients, subject: str = None, **smtp_kwargs):
    """Decorator: email ``recipients`` when the wrapped function raises.

    The email contains the function name, the error, and the full
    traceback. The original exception is always re-raised afterwards so
    the failure is not swallowed. Example::

        creds = get_smtp_credentials("notifications")

        @notify_error(
            ["data-team@example.com"],
            username=creds["username"],
            password=creds["password"],
            sender="alerts@example.com",
        )
        def load_orders():
            ...

    Args:
        recipients: one address or a list of addresses to alert.
        subject: optional fixed subject line. Defaults to
            "OrchestrationFramework: <function> failed".
        smtp_kwargs: forwarded to ``send_email_notification``
            (smtp_host, smtp_port, sender, username, password, use_tls).
    """

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                title = subject or f"OrchestrationFramework: {func.__name__} failed"
                body = (
                    f"Function: {func.__name__}\n"
                    f"Error: {type(exc).__name__}: {exc}\n\n"
                    f"Traceback:\n{traceback.format_exc()}"
                )
                send_email_notification(title, body, recipients, **smtp_kwargs)
                raise

        return wrapper

    return decorator
