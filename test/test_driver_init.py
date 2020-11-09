import sys

sys.path.append(".")
from park import init_chrome_browser

browser = init_chrome_browser()
browser.quit()

print("Initialized and quit browser.")
