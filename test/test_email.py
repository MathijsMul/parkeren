import sys

sys.path.append(".")
from send_email import send_email_notification

test_entries = [[1,2,3,4,5,6], [6,5,4,3,2,1]]
send_email_notification(test_entries)
print("Sent an e-mail.")
