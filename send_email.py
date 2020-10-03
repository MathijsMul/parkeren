import smtplib
import ssl

from decouple import config

from constants import CONSTANTS


def send_email_notification(message):
    # message = """\
    # Subject: Een bericht van de ParkeerApp
    #
    # Hoi, hoe gaat het met je?"""

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(
        CONSTANTS.SMTP_SERVER, CONSTANTS.SSL_PORT, context=context
    ) as server:
        server.login(
            config(CONSTANTS.EMAIL_SENDER), config(CONSTANTS.EMAIL_SENDER_PASSWORD)
        )
        server.sendmail(
            config(CONSTANTS.EMAIL_SENDER), config(CONSTANTS.EMAIL_RECEIVER), message
        )
