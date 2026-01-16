from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
import os
import time
import random
from datetime import datetime, timedelta
from collections import defaultdict

# CONFIG
USERNAME = "(input username)"
PASSWORD = "(input password)"
ACCOUNT = "BPJSTKinfo" #akun target
COOKIE_FILE = "twitter_cookies.json"

TARGET_TIMESTAMPS = [
    "2024-10-25 03:05:23+00:00",
    "2024-10-06 09:00:00+00:00",
    "2024-09-25 09:44:04+00:00"
]

TARGET_DT = sorted([datetime.fromisoformat(ts.replace("Z", "+00:00")) for ts in TARGET_TIMESTAMPS])
FUZZY_SECONDS = 5           # ±5 seconds fuzzy window
MAX_SCROLL = 8              # max scrolls per search
SCROLL_PAUSE_RANGE = (2, 5) # random pause seconds between scrolls

# DRIVER
def init_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    service = Service()  # use Service("C:/path/to/chromedriver.exe") if needed
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_window_size(1200, 800)
    return driver

# COOKIE MANAGEMENT
def save_cookies(driver, path):
    with open(path, "w") as f:
        json.dump(driver.get_cookies(), f)

def load_cookies(driver, path):
    with open(path, "r") as f:
        cookies = json.load(f)
    for cookie in cookies:
        if 'sameSite' in cookie and cookie['sameSite'] == 'None':
            cookie['sameSite'] = 'Strict'
        driver.add_cookie(cookie)

# LOGIN
def twitter_login(driver, username, password):
    driver.get("https://twitter.com/login")
    driver.implicitly_wait(5)

    if os.path.exists(COOKIE_FILE):
        driver.delete_all_cookies()
        load_cookies(driver, COOKIE_FILE)
        driver.get("https://twitter.com/home")
        time.sleep(5)
        if "login" not in driver.current_url:
            print("✅ Logged in using cookies.")
            return

    wait = WebDriverWait(driver, 20)
    user_input = wait.until(EC.presence_of_element_located((By.NAME, "text")))
    user_input.send_keys(username)
    user_input.send_keys(Keys.RETURN)
    time.sleep(2)

    try:
        alt_input = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.NAME, "text")))
        alt_input.send_keys(username)
        alt_input.send_keys(Keys.RETURN)
        time.sleep(2)
    except:
        pass

    pass_input = wait.until(EC.presence_of_element_located((By.NAME, "password")))
    pass_input.send_keys(password)
    pass_input.send_keys(Keys.RETURN)
    time.sleep(5)
    save_cookies(driver, COOKIE_FILE)
    print("✅ Logged in manually and cookies saved.")

# FUZZY SEARCH PER DATE
def search_fuzzy_day(driver, account, timestamps_for_day, fuzzy_seconds=FUZZY_SECONDS):
    # Determine the search range for the day
    day_start = min(timestamps_for_day) - timedelta(seconds=fuzzy_seconds)
    day_end = max(timestamps_for_day) + timedelta(seconds=fuzzy_seconds)
    since_date = day_start.strftime("%Y-%m-%d")
    until_date = (day_end + timedelta(days=1)).strftime("%Y-%m-%d")  # until is exclusive

    search_url = f"https://twitter.com/search?q=from:{account}%20since:{since_date}%20until:{until_date}&f=live"
    driver.get(search_url)
    time.sleep(random.uniform(2, 4))

    found = {}
    seen_links = set()
    stagnant_scrolls = 0

    for scroll in range(MAX_SCROLL):
        tweets = driver.find_elements(By.CSS_SELECTOR, 'article[data-testid="tweet"]')
        new_ids = 0
        for tweet in tweets:
            try:
                time_elem = tweet.find_element(By.XPATH, './/time')
                timestamp_str = time_elem.get_attribute('datetime')
                tweet_time = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                tweet_link = time_elem.find_element(By.XPATH, './..').get_attribute('href')

                if tweet_link not in seen_links:
                    seen_links.add(tweet_link)
                    new_ids += 1

                    # Check against all timestamps for this day
                    for ts in timestamps_for_day:
                        if ts not in found and abs((tweet_time - ts).total_seconds()) <= fuzzy_seconds:
                            try:
                                text_elem = tweet.find_element(By.XPATH, './/div[@data-testid="tweetText"]')
                                text = text_elem.text.strip()
                            except:
                                text = "[No text - possibly media only]"

                            print("\n=== MATCH FOUND ===")
                            print(f"Target Timestamp: {ts}")
                            print(f"Actual Timestamp: {timestamp_str}")
                            print(f"Text: {text}")
                            print(f"Link: {tweet_link}\n")

                            found[ts] = tweet_link

                    if len(found) == len(timestamps_for_day):
                        return found
            except:
                continue

        stagnant_scrolls = stagnant_scrolls + 1 if new_ids == 0 else 0
        if stagnant_scrolls >= 3:
            break

        driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.END)
        time.sleep(random.uniform(*SCROLL_PAUSE_RANGE))

    return found

# MAIN SCRAPER
def scrape_all_timestamps(driver, account, target_timestamps):
    # Group timestamps by date
    ts_by_date = defaultdict(list)
    for ts in target_timestamps:
        ts_by_date[ts.date()].append(ts)

    results = {}
    for day, ts_list in ts_by_date.items():
        print(f"\n🔍 Searching day {day} for {len(ts_list)} timestamp(s)...")
        found = search_fuzzy_day(driver, account, ts_list)
        for ts in ts_list:
            results[ts] = found.get(ts, None)
        time.sleep(random.uniform(5, 10))  # random wait to reduce rate limiting

    return results

# MAIN
if __name__ == "__main__":
    driver = init_driver()
    print("🔑 Logging in...")
    twitter_login(driver, USERNAME, PASSWORD)
    print("🔍 Starting second-level fuzzy timestamp search by day...")
    found = scrape_all_timestamps(driver, ACCOUNT, TARGET_DT)
    driver.quit()

    print("✅ Done. Found tweets:")
    for ts, link in found.items():
        if link:
            print(f"{ts} → {link}")
        else:
            print(f"{ts} → Not found")