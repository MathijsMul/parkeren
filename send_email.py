# -*- coding: utf-8 -*-
import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from decouple import AutoConfig

from constants import CONSTANTS


def send_email_notification(
    config: AutoConfig, table_row_texts=None, topic=CONSTANTS.EMAIL_TOPIC
):
    message = MIMEMultipart("alternative")
    message["Subject"] = topic
    if table_row_texts:
        message.attach(MIMEText(_compose_email(config, table_row_texts), "html"))

    with smtplib.SMTP_SSL(
        CONSTANTS.SMTP_SERVER,
        CONSTANTS.SSL_PORT,
        context=ssl.create_default_context(),
    ) as server:
        server.login(
            config(CONSTANTS.EMAIL_SENDER), config(CONSTANTS.EMAIL_SENDER_PASSWORD)
        )
        server.sendmail(
            config(CONSTANTS.EMAIL_SENDER),
            config(CONSTANTS.EMAIL_RECEIVER),
            message.as_string(),
        )
        logging.info(f"Sent e-mail notification to {config(CONSTANTS.EMAIL_RECEIVER)}.")


def _compose_email(config, table_rows):
    message = f"<p>Hallo {config(CONSTANTS.PERSON)},</p>"
    message += "<p>De volgende parkeeractie is zojuist gestart:</p>\n"
    message += _generate_html_table(table_rows)
    message += "<p>Groetjes,</p><p>Mathijs</p>"
    return message


def _generate_html_table(table_rows):
    header = ["Naam", "Kenteken", "Zone", "Start", "Eind"]
    table_rows = [header] + table_rows
    table_rows = [
        [cell for cell in row if cell and cell != "Stop"] for row in table_rows
    ]

    html_rows = "\n".join(
        f"\t<tr>\n{_generate_html_row(row)}\n\t</tr>" for row in table_rows
    )
    html_table = f"<table border=1>\n{html_rows}\n</table>"
    return html_table


def _generate_html_row(table_row):
    html_row = "\n".join(f"\t\t<td> {text} </td>" for text in table_row)
    return html_row
