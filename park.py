# -*- coding: utf-8 -*-
import logging
import os
import sys
import time
from argparse import ArgumentParser
from datetime import datetime
from threading import Timer

import numpy as np
from decouple import AutoConfig
from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    ElementNotInteractableException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager

from constants import CONSTANTS
from send_email import send_email_notification

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(name)-12s %(levelname)-8s %(message)s"
)


def init_chrome_browser(open_browser=False):
    if "linux" in sys.platform:
        # Raspberry settings
        options = Options()
        options.binary_location = CONSTANTS.CHROMIUM_PATH
    elif "darwin" in sys.platform:
        # Mac settings
        options = webdriver.ChromeOptions()
    else:
        raise SystemError(f"System '{sys.platform}' not supported.")

    options.add_argument("--start-maximized")
    options.add_argument("--window-size=1920,1080")

    if not open_browser:
        # Run without opening browser
        options.add_argument("--headless")

    if "linux" in sys.platform:
        return webdriver.Chrome(options=options)
    elif "darwin" in sys.platform:
        return webdriver.Chrome(
            executable_path=ChromeDriverManager(log_level=logging.ERROR).install(),
            chrome_options=options,
        )


def login(config: AutoConfig, browser):
    browser.get(CONSTANTS.LOGIN_URL)
    browser.find_element_by_id(CONSTANTS.USERNAME_ID).send_keys(
        config(CONSTANTS.USERNAME)
    )
    browser.find_element_by_id(CONSTANTS.PASSWORD_ID).send_keys(
        config(CONSTANTS.PASSWORD)
    )
    browser.find_element_by_id(CONSTANTS.LOGIN_BUTTON_ID).click()
    time.sleep(CONSTANTS.SLEEP_TIME)
    return login_check(config, browser)


def login_check(config: AutoConfig, browser):
    html_page = browser.page_source

    if CONSTANTS.WELCOME_MESSAGE in html_page:
        logging.info("Failed to log in.")
        return False
    else:
        logging.info(
            "✅ Successfully logged in with username {}.".format(
                config(CONSTANTS.USERNAME)
            )
        )
        return True


def enter_details(config: AutoConfig, browser):
    kenteken_field = browser.find_element_by_id(CONSTANTS.KENTEKEN_ID)

    try:
        # Enter numberplate
        kenteken_field.send_keys("")
        browser.execute_script(
            "arguments[0].value = '{}'".format(config(CONSTANTS.KENTEKEN)),
            kenteken_field,
        )
    except ElementNotInteractableException:
        # Only one numberplate available, so check if it's correct
        kenteken_value = kenteken_field.get_attribute("value")
        if kenteken_value != config(CONSTANTS.KENTEKEN):
            logging.info(
                "Expected numberplate {} but found {}, which has to be changed manually.".format(
                    config(CONSTANTS.KENTEKEN), kenteken_value
                )
            )
        else:
            logging.info(
                "Found expected numberplate {} as default.".format(kenteken_value)
            )

    # Enter parking zone
    zone_field = browser.find_element_by_id(CONSTANTS.ZONE_ID)
    browser.execute_script("arguments[0].value = ''", zone_field)
    zone_field.send_keys(config(CONSTANTS.ZONE))

    # Press Enter
    zone_field.send_keys(Keys.RETURN)
    time.sleep(CONSTANTS.SLEEP_TIME)

    logging.info(
        "✅ Successfully entered numberplate {0} and parking zone {1}.".format(
            config(CONSTANTS.KENTEKEN), config(CONSTANTS.ZONE)
        )
    )


def start_parking_action(config: AutoConfig, browser):
    # Navigate to "Parkeeracties"
    browser.find_element_by_id(CONSTANTS.PARKEERACTIES_ID).click()
    time.sleep(CONSTANTS.SLEEP_TIME)
    enter_details(config, browser)

    try:
        status = browser.find_element_by_id(CONSTANTS.STATUS_ID).text

        if status == CONSTANTS.ACTIVATED:
            # Press OK button to confirm
            browser.find_element_by_id(CONSTANTS.OK_ID).click()
            time.sleep(CONSTANTS.SLEEP_TIME)
            logging.info("✅ Successfully activated parking action.")

            logging.info("Verifying that new action is in parking table...")
            if find_current_action_in_table(config, browser):
                logging.info("Current parking action correctly registered in table.")
            else:
                error_msg = "Cannot find current parking action in table."
                logging.info(error_msg)
                send_email_notification(config, topic="🚨 !!! " + error_msg + " !!! 🚨")

        elif status == CONSTANTS.NOT_ACTIVATED:
            # Press OK button to confirm
            browser.find_element_by_id(CONSTANTS.OK_ID).click()
            time.sleep(CONSTANTS.SLEEP_TIME)
            logging.info(
                "Failed to activate parking action; probably because of a conflicting "
                "action; trying to terminate it."
            )

            if find_current_action_in_table(config, browser, stop_action=True):
                if find_current_action_in_table(config, browser):
                    logging.info(
                        "Not all conflicting actions successfullly terminated."
                    )
                else:
                    logging.info("✅ Conflicting actions successfully terminated.")
                start_parking_action(config, browser)
            else:
                logging.info("Could not find any conflicting actions to terminate.")

        else:
            logging.info("Unknown parking status: {}. Trying again.".format(status))
            start_parking_action(config, browser)

    except NoSuchElementException:
        logging.info("Could not find parking status; trying to activate action again.")
        start_parking_action(config, browser)

    time.sleep(CONSTANTS.SLEEP_TIME)


def find_current_action_in_row(config, string_list):
    found_kenteken, found_zone, found_time = False, False, False
    moments = []

    for text in string_list:
        if config(CONSTANTS.KENTEKEN) in text:
            found_kenteken = True
        if config(CONSTANTS.ZONE) in text:
            found_zone = True

        potential_date = string_to_date(text)
        if potential_date:
            moments.append(potential_date)

    if len(moments) == 2 and moments[0] <= datetime.now() <= moments[1]:
        found_time = True

    return found_kenteken and found_zone and found_time


def string_to_date(string_value):
    dutch_to_english_months = {
        "mrt": "mar",
        "mei": "may",
        "okt": "oct",
    }

    try:
        # Try to recognize datetime in string.
        for dutch_month in dutch_to_english_months:
            # Translate month abbreviations.
            string_value = string_value.replace(
                dutch_month, dutch_to_english_months[dutch_month]
            )
        moment = datetime.strptime(string_value, "%d-%b %H:%M:%S")
        moment = moment.replace(year=datetime.now().year)
        return moment
    except ValueError:
        return


def find_current_action_in_table(config: AutoConfig, browser, stop_action=False):
    found_action = False

    try:
        tabel = browser.find_element_by_id(CONSTANTS.ACTIES_TABEL_ID)
    except NoSuchElementException:
        # No parking action table can be found at all, so trivially no action is found.
        return found_action

    nr_rows = len(tabel.find_elements_by_tag_name("tr"))

    for row_idx in range(2, nr_rows + 1):
        row = tabel.find_elements_by_xpath(
            "//table[@id='{0}']/tbody/tr[{1}]/td".format(
                CONSTANTS.ACTIES_TABEL_ID, row_idx
            )
        )
        row_texts = [cell.text for cell in row]

        if find_current_action_in_row(config, row_texts):
            found_action = True
            logging.info("Found current parking action: ")
            logging.info(format_row(row_texts))

            if stop_action:
                logging.info("Terminating current parking action.".format(row_texts))

                # Determine duration of current parking action
                for text in row_texts:
                    possible_start_time = string_to_date(text)

                    # First recognized datetime is start time of current action
                    if possible_start_time:
                        duration = datetime.now() - possible_start_time
                        hours = duration.seconds // 3600
                        minutes = duration.seconds % 3600 / 60.0
                        logging.info(
                            "Duration: {} hours and {} minutes.".format(hours, minutes)
                        )
                        break

                stop_id = (
                    "ctl00_cphMain_UcPermitParkingCasual1_dgRunningParkingActions"
                    "_ctl0{}_lnkStopParking".format(row_idx)
                )
                browser.find_element_by_id(stop_id).click()

    return found_action


def show_all_current_actions(config: AutoConfig, browser):
    # Navigate to "Parkeeracties"
    browser.find_element_by_id(CONSTANTS.PARKEERACTIES_ID).click()
    time.sleep(CONSTANTS.SLEEP_TIME)

    try:
        tabel = browser.find_element_by_id(CONSTANTS.ACTIES_TABEL_ID)
        nr_rows = len(tabel.find_elements_by_tag_name("tr"))
        all_row_texts = []

        logging.info("All current parking actions:")
        for row_idx in range(2, nr_rows + 1):
            row = tabel.find_elements_by_xpath(
                "//table[@id='{0}']/tbody/tr[{1}]/td".format(
                    CONSTANTS.ACTIES_TABEL_ID, row_idx
                )
            )
            row_texts = [cell.text for cell in row]
            logging.info(format_row(row_texts))
            all_row_texts.append(row_texts)
        send_email_notification(config, all_row_texts)
    except NoSuchElementException:
        error_msg = "Cannot find table with current parking actions."
        send_email_notification(config, topic="🚨 !!! " + error_msg + " !!! 🚨")
        return logging.info(error_msg)


def format_row(list_of_texts):
    log_string = "\t* "
    for item in list_of_texts:
        if item:
            log_string += item + "\t"
    return log_string


def init_logging(config: AutoConfig):
    logging.info(CONSTANTS.CARS_HEADER)
    logging.info("Username: \t {}".format(config(CONSTANTS.USERNAME)))
    logging.info("Numberplate: \t {}".format(config(CONSTANTS.KENTEKEN)))
    logging.info("Parking zone: \t {}".format(config(CONSTANTS.ZONE)))
    logging.info(CONSTANTS.CARS_HEADER)


def sleep_random():
    minutes_sleep = -1
    while minutes_sleep < 0 or minutes_sleep > 30:
        # Cannot sleep for negative nr of seconds and shouldn't sleep for more than 30 min.
        minutes_sleep = np.random.normal(loc=15, scale=5.0)

    logging.info(
        "Sleeping for {:.1f} minutes until starting new action...".format(minutes_sleep)
    )
    seconds_sleep = 60 * minutes_sleep
    time.sleep(seconds_sleep)


def night_or_weekend():
    # Determine if it is night or weekend (free parking)
    now = datetime.now()

    if now.weekday() in [5, 6]:
        # Saturday or Sunday
        return True
    if (19 <= now.hour < 24) or (0 <= now.hour < 6):
        # Between 19 and 6 o'clock
        return True
    return False


def automatic_parking(
    config: AutoConfig, interval=7200, only_office_hours=True, random_sleep=True
):
    # Default: repeat every 2 hrs => 7200 sec
    Timer(
        interval, automatic_parking, [config, interval, only_office_hours, random_sleep]
    ).start()

    if only_office_hours and night_or_weekend():
        # Don't activate any action at night or in the weekend
        logging.info("Not activating any action because it is night/weekend.")

        # TODO: terminate current actions if this is the case
        return

    if random_sleep:
        # Sleep random nr of seconds for natural effect
        sleep_random()

    browser = init_chrome_browser()
    if login(config, browser):
        start_parking_action(config, browser)
        show_all_current_actions(config, browser)
        logging.info(CONSTANTS.CARS_HEADER)

    # Kill browser instance
    browser.quit()


def parse_arguments():
    parser = ArgumentParser()
    parser.add_argument(
        "-always-on",
        action="store_true",
        default=False,
        help="Let the app always run. Defaults to False, in which case "
        "the app only activates actions when parking is not free.",
    )
    parser.add_argument(
        "-no-random-sleep",
        action="store_true",
        default=False,
        help="Do not randomly sleep for a few seconds at each iteration. "
        "Defaults to False for a natural effect.",
    )
    parser.add_argument(
        "-settings",
        type=str,
        help="Name of directory with .env file containing personal settings.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()

    settings = AutoConfig(search_path=os.path.join("settings", args.settings))

    init_logging(settings)
    automatic_parking(
        settings,
        only_office_hours=not args.always_on,
        random_sleep=not args.no_random_sleep,
    )
