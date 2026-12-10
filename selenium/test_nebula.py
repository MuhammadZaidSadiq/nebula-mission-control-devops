import json
import os
import time
import urllib.request

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


BASE_URL = os.environ.get("NEBULA_URL", "http://127.0.0.1").rstrip("/")
SCREENSHOT = os.environ.get("SELENIUM_SCREENSHOT", "selenium-nebula.png")


def delete_mission_by_name(name):
    with urllib.request.urlopen(f"{BASE_URL}/api/missions", timeout=10) as response:
        payload = json.load(response)

    missions = payload.get("missions", []) if isinstance(payload, dict) else payload

    for mission in missions:
        if mission.get("name") == name:
            request = urllib.request.Request(
                f"{BASE_URL}/api/missions/{mission['id']}",
                method="DELETE",
            )
            with urllib.request.urlopen(request, timeout=10):
                pass
            return True
    return False


def main():
    mission_name = f"Selenium Test {int(time.time())}"

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1600,1200")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    try:
        driver.get(BASE_URL)

        wait.until(EC.title_contains("Nebula Mission Control"))
        print("PASS: Homepage title is Nebula Mission Control")

        wait.until(
            lambda d: d.find_element(By.ID, "systemStatus").text.strip()
            not in ("", "Connecting to backend…")
        )
        status = driver.find_element(By.ID, "systemStatus").text.strip()
        print(f"PASS: Backend status displayed: {status}")

        wait.until(lambda d: d.find_element(By.ID, "totalMissions").text.strip().isdigit())
        print(
            "PASS: Mission statistics loaded, total missions = "
            + driver.find_element(By.ID, "totalMissions").text.strip()
        )

        driver.find_element(By.ID, "missionName").send_keys(mission_name)
        driver.find_element(By.ID, "spacecraft").send_keys("NSV Selenium")
        Select(driver.find_element(By.ID, "destination")).select_by_visible_text("Europa")
        driver.find_element(By.ID, "commander").send_keys("Commander Selenium")
        driver.find_element(By.ID, "objective").send_keys(
            "Verify the complete Nebula user journey with Selenium."
        )
        Select(driver.find_element(By.ID, "priority")).select_by_visible_text("High")
        driver.find_element(By.ID, "launchDate").send_keys("2030-01-15")

        driver.find_element(By.ID, "launchMission").click()

        wait.until(
            lambda d: mission_name in d.find_element(By.ID, "missionGrid").text
        )
        print(f"PASS: Mission created and displayed: {mission_name}")

        driver.save_screenshot(SCREENSHOT)
        print(f"PASS: Screenshot saved to {SCREENSHOT}")

        if delete_mission_by_name(mission_name):
            print("PASS: Selenium test mission cleaned up through the API")

        print("SELENIUM TEST PASSED")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
