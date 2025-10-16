import os
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build

import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import tkinter as tk
from tkinter import messagebox
import threading
import sys
import io

SERVICE_ACCOUNT_FILE = 'service_account.json'
SPREADSHEET_ID = '1y-9D10ld1_grUKYflWaUs02hUo6YU86mkO32NWfmlMw'
RANGE_NAME = "'国内株式'!C6:C"
ROW_NUMBER = 6
KABUTAN_URL = "https://kabutan.jp/"
TOYOKEIZAI_URL = "https://shikiho.toyokeizai.net/"
MONEX_LOGIN_URL = "https://www.monex.co.jp/"
MONEX_FIND_URL = "https://monex.ifis.co.jp/index.php?sa=find&ta=e&wd="
WEB_DRIVER_PATH = os.path.join(os.getcwd(), "chromedriver-win64", "chromedriver.exe")

with open("settings.json", "r") as file:
    settings = json.load(file)
TOYOKEIZAI_EMAIL = settings.get("toyokeizai", {}).get("email")
TOYOKEIZAI_PASSWORD = settings.get("toyokeizai", {}).get("password")

MONEX_LOGIN_ID = settings.get("monex", {}).get("login_id")
MONEX_PASSWORD = settings.get("monex", {}).get("password")
def get_google_sheets_data(start_row):
    global ROW_NUMBER
    ROW_NUMBER = start_row
    RANGE_NAME = f"'国内株式'!C{ROW_NUMBER}:C"
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )

    # Build the Sheets API service
    service = build('sheets', 'v4', credentials=credentials)

    try:
        print("Authenticating...")
        credentials = service_account.Credentials.from_service_account_file(
            SERVICE_ACCOUNT_FILE, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"]
        )
        service = build('sheets', 'v4', credentials=credentials)
        print("Successfully authenticated!")
        print("Fetching spreadsheet metadata...")
        # Read data from the specified range
        sheet = service.spreadsheets()
        # result = service.files().copy(fileId=SPREADSHEET_ID,convert=True).execute()

        result = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range=RANGE_NAME).execute()

        # Get the values from column D starting from row 6
        values = result.get('values', [])

        if not values:
            print('No data found.')
        else:
            # options = Options()
            # options.debugger_address = "127.0.0.1:9222"  # Connect to the debugging port

            # # Create the WebDriver using the existing browser session
            # driver = webdriver.Chrome(options=options)
            driverService = Service(WEB_DRIVER_PATH)
            driver = webdriver.Chrome(service=driverService)
            login_toyokeizai(driver)
            time.sleep(3)
            login_monex(driver)
            time.sleep(3)
            for i, row in enumerate(values):
                company_name = row[0]
                print(company_name)
                if company_name == "" or company_name == None:  # Check if the stop event is set
                    stop_scraping(driver)
                    break  # Exit the loop if the stop event is set
                daikin, dekidaka = search_kabutan(driver, company_name)
                fudou = search_toyokeizai(driver, company_name)
                ebitda = search_monex(driver, company_name)
                print(ebitda)
                if dekidaka!=0 and daikin!=1:
                    dekidaka = dekidaka.replace(" 株", "")
                if ebitda!=0:
                    ebitda = ebitda.replace("倍", "")
                if daikin!=0 and daikin!=1:
                    daikin = daikin.replace(" 百万円", "")
                    # Update spreadsheet for this row
                    update_google_sheet([(i, dekidaka, daikin, fudou, ebitda)])
                

    except Exception as e:
        print("Error:", e)

def search_kabutan(driver, company_name):
    """
    Searches the Kabutan website for a given company name and extracts the kabutan.
    """
    driver.get(KABUTAN_URL)
    try:
        
        search_box = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="input_id"]'))
        )
        search_box.clear()
        search_box.send_keys(company_name)
        search_box.send_keys(Keys.RETURN)

        time.sleep(3)  # Wait for results to load

        current_url = driver.current_url
        
        if "/stock/?code=" in current_url:
            # Already on the company info page
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#kobetsu_left table:nth-of-type(2) tbody"))
                )
                table_rows = driver.find_elements(By.CSS_SELECTOR, "#kobetsu_left table:nth-of-type(2) tbody tr")

                # Extract text from the first and second rows
                if len(table_rows) >= 2:
                    dekidaka = table_rows[0].find_element(By.TAG_NAME, "td").text.strip()
                    daikin = table_rows[1].find_element(By.TAG_NAME, "td").text.strip()
                    return daikin, dekidaka
                else:
                    print("Insufficient rows in the table.")
                    return 0, 0
            except Exception as e:
                print(f"Error finding kabutan for {company_name}: {e}")
                return 1,1
        else:
            try:
                result = driver.find_element(By.CSS_SELECTOR, "#kensaku_kekka > ul a[href*='/search/']")
                href = result.get_attribute("href")
                
                driver.get(href)

                # Wait for the table to load and extract the required values
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#kobetsu_left table:nth-of-type(2) tbody"))
                )
                table_rows = driver.find_elements(By.CSS_SELECTOR, "#kobetsu_left table:nth-of-type(2) tbody tr")

                # Extract text from the first and second rows
                if len(table_rows) >= 2:
                    dekidaka = table_rows[0].find_element(By.TAG_NAME, "td").text.strip()
                    daikin = table_rows[1].find_element(By.TAG_NAME, "td").text.strip()
                    return daikin, dekidaka
                else:
                    print("Insufficient rows in the table.")
                    return 0, 0
            except Exception as e:
                print(f"Error finding details for {company_name}: {e}")
                return 1,1
    except Exception as e:
        print(f"Error from kabutan searching 出来高/売買代金 for company {company_name}: {e}")
    
def login_toyokeizai(driver):
    """
    Logs in to the website if the user is not already logged in.
    """
    try:
        driver.get(TOYOKEIZAI_URL)

        time.sleep(3)  # Wait for results to load
        # Check if the login button is visible (indicating the user is not logged in)
        login_check_buttons = driver.find_elements(By.CSS_SELECTOR, ".button-square.header__button.-small.-user.-g")
        
        if login_check_buttons:
            print("User not logged in. Proceeding to login...")

            # Click the login button to open the first modal
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(login_check_buttons[0])
            ).click()

            # Wait for the second button to appear and click it to open the login form modal
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CLASS_NAME, "button-border.header-user-status__button.-gray.-userPopup"))
            ).click()

            iframe = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//iframe[starts-with(@id, "piano-id-")]'))
            )

            # Switch to the iframe

            driver.switch_to.frame(iframe)
            # Locate the email and password input fields within <screen-login>
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//input[@fieldloginemail]'))
            ).send_keys(TOYOKEIZAI_EMAIL)

            # Wait for the password input field to be present
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//input[@type="password"]'))
            ).send_keys(TOYOKEIZAI_PASSWORD)

            # Wait for the login button to be clickable and click it
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//button[@actionlogin]'))
            ).click()

            # Wait for a successful login indication, e.g., checking if the login form is no longer visible
            WebDriverWait(driver, 10).until(
                EC.invisibility_of_element((By.CSS_SELECTOR, "screen-login"))
            )
            print("Login successful!")
            driver.switch_to.default_content()
        else:
            print("User already logged in.")
    except Exception as e:
        print(f"An error occurred during toyokeizai login: {e}")
        
def login_monex(driver):
    """
    Logs in to the website if the user is not already logged in.
    """
    try:
        driver.get(MONEX_LOGIN_URL)

        # Locate the email and password input fields within <screen-login>
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="loginid"]'))
        ).send_keys(MONEX_LOGIN_ID)

        # Wait for the password input field to be present
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, '//*[@id="passwd"]'))
        ).send_keys(MONEX_PASSWORD)

        time.sleep(2)
        # Wait for the login button to be clickable and click it
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//button[@class="btn_login_top"]'))
        ).click()

        time.sleep(5)
        first_checkbox = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '(//label[@for="tool2903"])'))
        )
        if not first_checkbox.is_selected():
            first_checkbox.click()

        tool_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, '//li[@id="btnTool2903"]/a'))
        )
        tool_link.click()

        print("Login successful!")
    except Exception as e:
        print(f"An error occurred during monex login: {e}")


def search_toyokeizai(driver, company_name):
    """
    Searches the Toyokeizai website for a given company name and extracts the 浮動株比率.
    """
    
    driver.get(TOYOKEIZAI_URL)
    
    # Find the search box and enter the company name
    try:
        search_box = WebDriverWait(driver, 3).until(
            EC.presence_of_element_located((By.CLASS_NAME, "input-search__textbox"))
        )
        search_box.clear()
        search_box.send_keys(company_name)
        search_box.send_keys(Keys.RETURN)  # Press Enter
    except Exception as e:
        print(f"Error interacting with the search box.")
        return 1

    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".result__list .list-item .list-item__cell.-name a"))
        )
        result_link = driver.find_element(By.CSS_SELECTOR, ".result__list .list-item .list-item__cell.-name a")
        href = result_link.get_attribute("href")  # Get the link URL

        # Navigate to the link
        driver.get(href)

        # Wait for the target page to load and extract the required values
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'div[data-v-46394128].information'))
        )
        
        # Traverse the structure to locate the desired span
        # parent_div = driver.find_element(By.CSS_SELECTOR, 'div[data-v-46394128].information')
        # ratio_list_div = parent_div.find_elements(By.CSS_SELECTOR, 'div.ratio-list')
        # first_ratio_div = ratio_list_div.find_elements(By.CSS_SELECTOR, 'div')
        # target_span = first_ratio_div.find_elements(By.CSS_SELECTOR, 'span.ratio-list__item__ratio > span.ratio')[0]
        parent_div = driver.find_element(By.CSS_SELECTOR, 'div[data-v-46394128].information')

        # Find all ratio list divs
        ratio_list_div = parent_div.find_elements(By.CSS_SELECTOR, 'div.ratio-list')

        # Assuming you want the first ratio list div
        if ratio_list_div:  # Check if the list is not empty
            first_ratio_div = ratio_list_div[0].find_elements(By.CSS_SELECTOR, 'div')  # Get the divs inside the first ratio list

            # Assuming you want the first div from that list
            if first_ratio_div:  # Check if the list is not empty
                target_span = first_ratio_div[0].find_elements(By.CSS_SELECTOR, 'span.ratio-list__item__ratio > span.ratio')

                # Assuming you want the first span from that list
                if target_span:  # Check if the list is not empty
                    target_span = target_span[0]
                else:
                    print("No target span found.")
            else:
                print("No divs found inside the first ratio list.")
        else:
            print("No ratio list divs found.")
        
        # Return the text from the target span
        return target_span.text.strip()

    except Exception as e:
        print(f"Error finding 浮動株比率 for {company_name}.")
        return 0
    
def search_monex(driver, company_name):
    """
    Searches the monex website for a given company name and extracts the EV/EBITDA.
    """
    
    driver.get(MONEX_FIND_URL+company_name)
    
    try:
        wariyasu_div = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "wariyasu"))
        )

        # Extract the EV/EBITDA value using XPath
        ev_ebitda_value = driver.find_element(By.XPATH, '//div[@class="wariyasu"]//tr[th[contains(text(), "EV/EBITDA")]]/td/span').text

        
        # Return the text from the target span
        return ev_ebitda_value

    except Exception as e:
        print(f"Error finding EV/EBITDA for {company_name}.")
        return 0

def update_google_sheet(data):
    """
    Updates Google Sheet columns.
    """
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE,
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    service = build('sheets', 'v4', credentials=credentials)
    sheet = service.spreadsheets()

    # Prepare data to write to column G
    requests = [
        {
            "range": f"'国内株式'!H{row + ROW_NUMBER}:K{row + ROW_NUMBER}",
            "values": [[dekidaka, daikin, fudou, ebitda]]
        }
        for row, dekidaka, daikin, fudou, ebitda in data
    ]

    body = {"valueInputOption": "RAW", "data": requests}
    result = sheet.values().batchUpdate(spreadsheetId=SPREADSHEET_ID, body=body).execute()
    print(f"Updated {result.get('totalUpdatedCells')} cells.")

def start_scraping():
    # Run the scraping function
    start_row = int(start_row_entry.get())  # Get the starting row from the input
    threading.Thread(target=get_google_sheets_data, args=(start_row,)).start()

def stop_scraping(driver=None):
    print("Stopping scraping...")
    if driver is not None:
        driver.quit()
    messagebox.showinfo("Stopped", "Scraping process has been stopped.")

def close_program():
    root.destroy()

def redirect_console(output_widget):
    class RedirectText(io.TextIOBase):
        def write(self, string):
            output_widget.insert(tk.END, string)
            output_widget.see(tk.END)  # Scroll to the end

    sys.stdout = RedirectText()  # Redirect stdout

# GUI Setup
root = tk.Tk()
root.title("企業情報取得アプリ")
root.geometry("500x450")

tk.Label(root, text="開始行番号:").pack(pady=10)
start_row_entry = tk.Entry(root)
start_row_entry.pack(pady=5)
start_row_entry.insert(0, "6")

start_button = tk.Button(root, text="　　　　始める　　　　", command=start_scraping)
start_button.pack(pady=10)
start_button.config(anchor='center')

stop_button = tk.Button(root, text="　　　　終　了　　　　", command=close_program)
stop_button.pack(pady=10)
stop_button.config(anchor='center')

output_frame = tk.Frame(root)
output_frame.pack(expand=True, fill=tk.BOTH)

output_widget = tk.Text(output_frame, wrap=tk.WORD)
output_widget.pack(expand=True, fill=tk.BOTH)

# Redirect console output to the Text widget
redirect_console(output_widget)

root.mainloop()

