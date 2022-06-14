# -*- coding: utf-8 -*-
import os
import sys
from decouple import AutoConfig

sys.path.append(".")
from send_email import send_email_notification

settings = AutoConfig(search_path=os.path.join("settings", "mathijs"))

test_entries = [[1,2,3,4,5,6], [6,5,4,3,2,1]]
# send_email_notification(test_entries)
# print("Sent an e-mail.")

error_msg = "Cannot find table with current parking actions."
send_email_notification(config=settings, topic="🚨 !!! " + error_msg + " !!! 🚨")
