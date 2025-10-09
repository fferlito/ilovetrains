from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import re
from datetime import datetime

def parse_travel_date(travel_date):
    """
    Parse travel date string and extract day number and data-date format
    
    Args:
        travel_date (str): Date in format "Month Day, Year" (e.g., "October 15, 2025")
    
    Returns:
        tuple: (day_number, data_date_string, month_name)
    """
    try:
        # Parse the date string
        date_obj = datetime.strptime(travel_date, "%B %d, %Y")
        
        # Extract components
        day_number = str(date_obj.day)
        year = date_obj.year
        month = date_obj.month
        
        # Create data-date string in format "YYYY-MM-DD"
        data_date_string = f"{year}-{month:02d}-{day_number:02d}"
        
        # Get month name in Italian (for aria-label)
        month_names = {
            1: "Gennaio", 2: "Febbraio", 3: "Marzo", 4: "Aprile",
            5: "Maggio", 6: "Giugno", 7: "Luglio", 8: "Agosto",
            9: "Settembre", 10: "Ottobre", 11: "Novembre", 12: "Dicembre"
        }
        month_name = month_names[month]
        
        return day_number, data_date_string, month_name
        
    except ValueError as e:
        print(f"Error parsing travel date '{travel_date}': {e}")
        print("Using default values: day=15, data_date=2025-10-15")
        return "15", "2025-10-15", "Ottobre"

def setup_browser():
    """
    Set up and initialize Chrome browser with options
    
    Returns:
        webdriver.Chrome: Configured Chrome driver instance
    """
    # Set up Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    # Initialize the driver
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    # Maximize the browser window to fit the screen
    driver.maximize_window()
    
    return driver

def retry_function(func, *args, max_retries=3, **kwargs):
    """
    Retry a function up to max_retries times if it fails
    
    Args:
        func: Function to retry
        *args: Arguments to pass to the function
        max_retries: Maximum number of retry attempts
        **kwargs: Keyword arguments to pass to the function
    
    Returns:
        Function result or raises the last exception
    """
    last_exception = None
    
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_exception = e
            if attempt < max_retries - 1:
                print(f"⚠️ Attempt {attempt + 1} failed: {e}")
                print(f"🔄 Retrying... ({attempt + 2}/{max_retries})")
                time.sleep(2)  # Wait before retry
            else:
                print(f"❌ All {max_retries} attempts failed for {func.__name__}")
    
    raise last_exception

def navigate_to_trenitalia(driver):
    """
    Navigate to Trenitalia website and handle cookie consent
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _navigate():
        print("Navigating to trenitalia.com...")
        driver.get("https://www.trenitalia.com")
        time.sleep(3)
        
        # Handle cookie consent popup
        try:
            cookie_button = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button[id='onetrust-accept-btn-handler']"))
            )
            cookie_button.click()
            print("✓ Accepted cookie consent")
            time.sleep(2)
        except TimeoutException:
            print("No cookie consent popup found or already accepted")
    
    return retry_function(_navigate)

def set_stations(driver):
    """
    Set departure and arrival stations
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _set_stations():
        print("Setting departure and arrival stations...")
        
        # Set departure station
        departure_input = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "input[id='partenza']"))
        )
        # Clear the field safely
        try:
            departure_input.clear()
        except:
            departure_input.send_keys(Keys.CONTROL + "a")
            departure_input.send_keys(Keys.DELETE)
        
        departure_input.send_keys("Firenze S. M. Novella")
        time.sleep(1)
        print("✓ Set departure station")
        
        # Set arrival station
        arrival_input = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "input[id='arrivo']"))
        )
        # Clear the field safely
        try:
            arrival_input.clear()
        except:
            arrival_input.send_keys(Keys.CONTROL + "a")
            arrival_input.send_keys(Keys.DELETE)
        
        arrival_input.send_keys("Torino Porta Nuova")
        time.sleep(1)
        print("✓ Set arrival station")
    
    return retry_function(_set_stations)

def set_travel_date(driver, day_number, data_date_string, month_name, travel_date):
    """
    Set the travel date using date picker
    
    Args:
        driver: Selenium WebDriver instance
        day_number: Day number as string
        data_date_string: Date in YYYY-MM-DD format
        month_name: Month name in Italian
        travel_date: Original travel date string
    """
    def _set_travel_date():
        # First try to find and click the date picker button
        date_picker_selectors = [
            f"button[aria-label*='{day_number} {month_name} 2025']",
            f"button[aria-label*='{month_name} 2025']",
            "button[class*='date']",
            "input[type='date']",
            "button[aria-label*='date']",
            ".pika-lendar",
            "[data-date]"
        ]
        
        date_picker_clicked = False
        for selector in date_picker_selectors:
            try:
                date_button = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                date_button.click()
                print(f"Clicked date picker using selector: {selector}")
                date_picker_clicked = True
                time.sleep(1)
                break
            except (NoSuchElementException, TimeoutException):
                continue
        
        if not date_picker_clicked:
            print("Could not find date picker button, trying alternative approach...")
            try:
                date_elements = driver.find_elements(By.XPATH, f"//button[contains(@aria-label, 'date') or contains(@class, 'date') or contains(text(), '{day_number}') or contains(text(), '{month_name}')]")
                for element in date_elements:
                    try:
                        element.click()
                        print("Clicked date element")
                        date_picker_clicked = True
                        time.sleep(1)
                        break
                    except:
                        continue
            except:
                pass
        
        if date_picker_clicked:
            # Look for the target date in the Pika calendar using data-date attribute
            try:
                target_date_element = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, f"td[data-date='{data_date_string}']"))
                )
                target_date_element.click()
                print(f"✓ Set date to {travel_date} using data-date attribute")
                time.sleep(1)
            except TimeoutException:
                print(f"Could not find date {day_number} using data-date, trying text content...")
                try:
                    target_date_element = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, f"//td[contains(text(), '{day_number}') and not(contains(@class, 'disabled'))]"))
                    )
                    target_date_element.click()
                    print(f"✓ Set date to {travel_date} using text content")
                    time.sleep(1)
                except TimeoutException:
                    print(f"Could not find date {day_number} in calendar")
        else:
            print("Could not access date picker, will try to set date after search")
    
    return retry_function(_set_travel_date)

def set_departure_time(driver):
    """
    Set departure time to 01:00 (1:00 AM)
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _set_departure_time():
        print("Setting departure time to 01:00...")
        
        # First, look for the displayed time value to open the time dropdown
        orario_selectors = [
            "span.text-truncate.time-n.left-time",
            "span[id='andata-orarioMenu']",
            "span.text-truncate.time-n",
            "span.text-truncate",
            "#idButtonOrarioAndata",
            "button[id='idButtonOrarioAndata']",
            "button[data-bs-toggle='dropdown'][aria-labelledby='buttonOrarioAndata']",
            "button[class*='orario']",
            "button[aria-label*='orario']",
            "button[title*='orario']",
            "button[data-bs-toggle='dropdown']",
            ".time-list",
            "button[class*='time']"
        ]
        
        orario_clicked = False
        for selector in orario_selectors:
            try:
                orario_button = WebDriverWait(driver, 3).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                orario_button.click()
                print(f"Clicked orario button using selector: {selector}")
                orario_clicked = True
                time.sleep(2)
                break
            except (NoSuchElementException, TimeoutException):
                continue
        
        if orario_clicked:
            # Now look for the 01:00 time option using XPath
            try:
                time_01_00 = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'time-p') and contains(text(), '01:00')]"))
                )
                time_01_00.click()
                print("✓ Successfully selected 01:00 as departure time")
                time.sleep(1)
            except TimeoutException:
                print("✗ Could not find 01:00 time option with any method")
        else:
            print("Could not access orario dropdown, continuing...")
    
    return retry_function(_set_departure_time)

def search_trains(driver):
    """
    Click search button to find trains
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _search_trains():
        print("Clicking search button...")
        search_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[id='searchBtn']"))
        )
        search_button.click()
        print("✓ Search button clicked")
        time.sleep(8)
    
    return retry_function(_search_trains)

def select_train(driver, departure_time):
    """
    Select train with specified departure time
    
    Args:
        driver: Selenium WebDriver instance
        departure_time: The departure time to select
    """
    def _select_train():
        print(f"Looking for train with departure time {departure_time}...")
        
        train_selectors = [
            f"//div[contains(@class, 'time')]//b[contains(text(), '{departure_time}')]/ancestor::div[contains(@class, 'solution')]",
            f"//div[contains(@class, 'solution')]//b[contains(text(), '{departure_time}')]/ancestor::div[contains(@class, 'solution')]",
            f"//div[contains(@class, 'solution')]//span[contains(text(), '{departure_time}')]/ancestor::div[contains(@class, 'solution')]",
            f"//div[contains(@class, 'time')]//span[contains(text(), '{departure_time}')]/ancestor::div[contains(@class, 'solution')]"
        ]
        
        train_selected = False
        for selector in train_selectors:
            try:
                train_row = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, selector))
                )
                
                driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", train_row)
                time.sleep(3)
                
                # Try multiple click methods
                try:
                    train_row.click()
                    print(f"✓ Selected train with departure time {departure_time} (regular click)")
                    train_selected = True
                    break
                except Exception as e1:
                    print(f"Regular click failed: {e1}")
                    try:
                        driver.execute_script("arguments[0].click();", train_row)
                        print(f"✓ Selected train with departure time {departure_time} (JavaScript click)")
                        train_selected = True
                        break
                    except Exception as e2:
                        print(f"JavaScript click failed: {e2}")
                        try:
                            ActionChains(driver).move_to_element(train_row).click().perform()
                            print(f"✓ Selected train with departure time {departure_time} (ActionChains click)")
                            train_selected = True
                            break
                        except Exception as e3:
                            print(f"ActionChains click failed: {e3}")
                            continue
            except TimeoutException:
                continue
        
        if not train_selected:
            raise Exception(f"Could not find or select train with departure time {departure_time}")
    
    return retry_function(_select_train)

def enable_seat_selection(driver):
    """
    Enable seat selection toggle
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _enable_seat_selection():
        print("Enabling seat selection...")
        scegli_posti_element = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "label[for='switch-seat']"))
        )
        driver.execute_script("arguments[0].scrollIntoView(true);", scegli_posti_element)
        time.sleep(1)
        scegli_posti_element.click()
        print("✓ Enabled seat selection")
        time.sleep(3)
    
    return retry_function(_enable_seat_selection)

def click_continue_button(driver):
    """
    Click the CONTINUA button after enabling seat selection
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _click_continue_button():
        print("Clicking CONTINUA button...")
        
        continue_selectors = [
            "div.d-flex.justify-content-end.py-2 button[au-target-id='1452']",
            "button[au-target-id='1452']",
            "div.d-flex.justify-content-end.py-2 button.btn.btn-primary.au-target",
            "button[disabled.bind='continueDisabled'][click.delegate='goForward($event)']",
            "button.btn.btn-primary.au-target",
            "button[class*='btn-primary'][class*='au-target']"
        ]
        
        continue_button = None
        for i, selector in enumerate(continue_selectors):
            try:
                print(f"Trying selector {i+1}: {selector}")
                continue_button = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                print(f"✓ Found CONTINUA button using selector: {selector}")
                break
            except TimeoutException:
                print(f"✗ Selector {i+1} failed")
                continue
        
        if not continue_button:
            raise Exception("Could not find CONTINUA button with any selector")
        
        # Scroll to the button
        driver.execute_script("arguments[0].scrollIntoView(true);", continue_button)
        time.sleep(2)
        
        # Wait for button to become enabled
        try:
            WebDriverWait(driver, 10).until(
                lambda driver: continue_button.is_enabled()
            )
            print("✓ CONTINUA button is now enabled")
        except TimeoutException:
            print("⚠️ CONTINUA button still disabled, trying to force enable...")
            driver.execute_script("""
                if (window.au && window.au.get) {
                    try {
                        var viewModel = window.au.get(arguments[0]).viewModel;
                        if (viewModel && typeof viewModel.continueDisabled !== 'undefined') {
                            viewModel.continueDisabled = false;
                            console.log('Set continueDisabled to false');
                        }
                    } catch(e) {
                        console.log('Could not access view model:', e);
                    }
                }
                arguments[0].removeAttribute('disabled');
                arguments[0].removeAttribute('disabled.bind');
            """, continue_button)
            time.sleep(1)
        
        # Try to click the button
        clicked = False
        
        # Method 1: Regular click
        try:
            continue_button.click()
            print("✓ Regular click succeeded")
            clicked = True
        except Exception as e:
            print(f"✗ Regular click failed: {e}")
        
        # Method 2: JavaScript click
        if not clicked:
            try:
                driver.execute_script("arguments[0].click();", continue_button)
                print("✓ JavaScript click succeeded")
                clicked = True
            except Exception as e:
                print(f"✗ JavaScript click failed: {e}")
        
        # Method 3: ActionChains click
        if not clicked:
            try:
                ActionChains(driver).move_to_element(continue_button).click().perform()
                print("✓ ActionChains click succeeded")
                clicked = True
            except Exception as e:
                print(f"✗ ActionChains click failed: {e}")
        
        if not clicked:
            raise Exception("All click methods failed")
        else:
            print("✓ Button click successful!")
        
        time.sleep(3)
        
        # Handle modal popup
        handle_modal_popup(driver)
    
    return retry_function(_click_continue_button)

def handle_modal_popup(driver):
    """
    Handle modal popup that appears after clicking continue
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _handle_modal_popup():
        print("Looking for modal popup...")
        
        try:
            modal_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'PROSEGUO SENZA CAMBIARE')]"))
            )
            
            driver.execute_script("arguments[0].scrollIntoView(true);", modal_button)
            time.sleep(1)
            
            modal_button.click()
            print("✓ Successfully clicked 'PROSEGUO SENZA CAMBIARE' button")
            
            time.sleep(2)
            
        except TimeoutException:
            print("✗ Could not find 'PROSEGUO SENZA CAMBIARE' button")
            try:
                modal_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[au-target-id='3154']"))
                )
                modal_button.click()
                print("✓ Successfully clicked modal button using au-target-id")
                time.sleep(2)
            except TimeoutException:
                print("✗ Could not find modal button with any method")
                try:
                    ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                    print("✓ Pressed ESC to close modal")
                    time.sleep(1)
                except:
                    print("✗ Could not close modal")
        except Exception as e:
            print(f"Error handling modal: {e}")
    
    return retry_function(_handle_modal_popup)

def select_seat(driver, preferred_seat, carrozza, departure_time, travel_date):
    """
    Select a specific seat from a specific carrozza with infinite restart loop
    
    Args:
        driver: Selenium WebDriver instance
        preferred_seat: The preferred seat to select
        carrozza: The carrozza (wagon) number
        departure_time: The departure time to select
        travel_date: The travel date
    """
    print(f"Looking for seat {preferred_seat} in carrozza {carrozza} to select...")
    print("🔄 INFINITE RESTART LOOP: Will keep restarting browser until the specific seat becomes available")
    print("Press Ctrl+C to stop the automation")
    print("=" * 60)
    
    restart_attempt = 0
    correct_seat_selected = False

    while not correct_seat_selected:
        try:
            # Try to find and select the seat
            if try_select_seat(driver, preferred_seat, carrozza):
                correct_seat_selected = True
                break
            
            # If seat not found, restart the entire process
            restart_attempt += 1
            print(f"✗ Seat {preferred_seat} not found or not available in carrozza {carrozza}")
            print(f"🔄 Restarting entire browser process... (Attempt {restart_attempt})")
            print("⏰ Waiting 3 seconds before restart...")
            time.sleep(3)
            
            try:
                driver.quit()
                print("✓ Browser closed")
                time.sleep(2)
                print("🔄 Restarting browser and re-navigating...")
                automate_trenitalia_booking(departure_time, preferred_seat, carrozza, travel_date)
                return
            except Exception as e:
                print(f"⚠️ Error during restart: {e}")
                print("🔄 Continuing with next attempt...")
                time.sleep(2)
                
        except KeyboardInterrupt:
            print("\n" + "=" * 60)
            print("🛑 SEAT SELECTION STOPPED BY USER (Ctrl+C)")
            print("=" * 60)
            print(f"Total restart attempts: {restart_attempt}")
            print("Seat was never found or selected")
            break
        except Exception as e:
            print(f"⚠️ Error in seat selection process: {e}")
            print("🔄 Continuing with next attempt...")
            time.sleep(2)
    
    if not correct_seat_selected:
        print("❌ Seat selection failed after all attempts")
        raise Exception("Seat selection failed")

def try_select_seat(driver, preferred_seat, carrozza):
    """
    Try to select a specific seat
    
    Args:
        driver: Selenium WebDriver instance
        preferred_seat: The preferred seat to select
        carrozza: The carrozza (wagon) number
        
    Returns:
        bool: True if seat was successfully selected, False otherwise
    """
    try:
        seat_selector = f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//seatmap-seat[contains(@id, '{preferred_seat}') and .//caption1[contains(text(), '{preferred_seat}')]]"
        
        print(f"Looking for seat {preferred_seat} in carrozza {carrozza} with selector: {seat_selector}")
        
        seat_element = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.XPATH, seat_selector))
        )
        
        try:
            clickable_div = seat_element.find_element(By.CSS_SELECTOR, "div.position-absolute.d-flex.align-items-center.justify-content-center")
            
            seat_classes = clickable_div.get_attribute("class") or ""
            is_available = ("seatmap-seat--background__available" in seat_classes and 
                          "seatmap-seat--background__unavailable" not in seat_classes and
                          "disabled" not in seat_classes)
            
            print(f"Seat element found - Size: {seat_element.size}, Displayed: {seat_element.is_displayed()}")
            print(f"Clickable div classes: {seat_classes}")
            print(f"Is available: {is_available}")
            
            if is_available and clickable_div.is_enabled() and clickable_div.is_displayed():
                return click_seat_with_multiple_methods(driver, seat_element, clickable_div, preferred_seat, carrozza)
            else:
                print(f"✗ Seat {preferred_seat} in carrozza {carrozza} is not available or not properly rendered")
                return False
                
        except NoSuchElementException:
            print(f"✗ Could not find clickable div for seat {preferred_seat} in carrozza {carrozza}")
            return False
            
    except TimeoutException:
        print(f"✗ Seat {preferred_seat} not found in carrozza {carrozza}")
        return False

def click_seat_with_multiple_methods(driver, seat_element, clickable_div, preferred_seat, carrozza):
    """
    Try multiple methods to click a seat
    
    Args:
        driver: Selenium WebDriver instance
        seat_element: The seat element
        clickable_div: The clickable div inside the seat
        preferred_seat: The preferred seat to select
        carrozza: The carrozza (wagon) number
        
    Returns:
        bool: True if seat was successfully selected, False otherwise
    """
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", seat_element)
        time.sleep(1)
        
        # Method 1: Try clicking the clickable div
        try:
            clickable_div.click()
            print(f"✓ Clicked clickable div for seat {preferred_seat}")
            
            time.sleep(2)
            updated_classes = clickable_div.get_attribute("class") or ""
            if "seatmap-seat--background__selected" in updated_classes:
                print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza}")
                return True
            else:
                print(f"✗ Seat click did not result in selection. Classes: {updated_classes}")
                
        except Exception as e:
            print(f"Clickable div click failed: {e}")
            
            # Method 2: Try JavaScript click
            try:
                driver.execute_script("arguments[0].click();", clickable_div)
                print(f"✓ JavaScript clicked clickable div for seat {preferred_seat}")
                
                time.sleep(2)
                updated_classes = clickable_div.get_attribute("class") or ""
                if "seatmap-seat--background__selected" in updated_classes:
                    print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (JavaScript click)")
                    return True
                else:
                    print(f"✗ JavaScript click did not result in selection. Classes: {updated_classes}")
                    
            except Exception as e2:
                print(f"JavaScript click failed: {e2}")
                
                # Method 3: Try ActionChains click
                try:
                    ActionChains(driver).move_to_element(clickable_div).click().perform()
                    print(f"✓ ActionChains clicked clickable div for seat {preferred_seat}")
                    
                    time.sleep(2)
                    updated_classes = clickable_div.get_attribute("class") or ""
                    if "seatmap-seat--background__selected" in updated_classes:
                        print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (ActionChains click)")
                        return True
                    else:
                        print(f"✗ ActionChains click did not result in selection. Classes: {updated_classes}")
                        
                except Exception as e3:
                    print(f"ActionChains click failed: {e3}")
                    return False
        
        return False
        
    except Exception as e:
        print(f"Error clicking seat: {e}")
        return False

def complete_booking_process(driver):
    """
    Complete the booking process by clicking the final continue button
    
    Args:
        driver: Selenium WebDriver instance
    """
    def _complete_booking_process():
        print("Continuing with booking process...")

        continue_selectors = [
            "button[au-target-id='1448']",
            "button[click.trigger='goForward()']",
            "button.btn.btn-primary.position-relative.border-0.au-target",
            "//button[contains(@class, 'btn-primary') and contains(@class, 'au-target') and contains(text(), 'Conferma')]",
            "//button[@click.trigger='goForward()']",
            "//button[contains(text(), 'Conferma')]"
        ]
        
        continue_button = None
        for i, selector in enumerate(continue_selectors):
            try:
                print(f"Trying selector {i+1}: {selector}")
                if selector.startswith("//"):
                    continue_button = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.XPATH, selector))
                    )
                else:
                    continue_button = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                print(f"✓ Found CONTINUA button using selector: {selector}")
                break
            except TimeoutException:
                print(f"✗ Selector {i+1} failed")
                continue
        
        if not continue_button:
            raise Exception("Could not find CONTINUA button with any selector")
        
        # Scroll to the button
        driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", continue_button)
        time.sleep(2)
        
        # Wait for button to become enabled
        try:
            WebDriverWait(driver, 10).until(
                lambda driver: continue_button.is_enabled()
            )
            print("✓ CONTINUA button is now enabled")
        except TimeoutException:
            print("⚠️ CONTINUA button still disabled, trying to force enable...")
            driver.execute_script("""
                if (window.au && window.au.get) {
                    try {
                        var viewModel = window.au.get(arguments[0]).viewModel;
                        if (viewModel && typeof viewModel.continueDisabled !== 'undefined') {
                            viewModel.continueDisabled = false;
                            console.log('Set continueDisabled to false');
                        }
                    } catch(e) {
                        console.log('Could not access view model:', e);
                    }
                }
                arguments[0].removeAttribute('disabled');
                arguments[0].removeAttribute('disabled.bind');
            """, continue_button)
            time.sleep(1)
        
        # Try to click the button
        clicked = False
        
        # Method 1: Regular click
        try:
            continue_button.click()
            print("✓ Regular click succeeded")
            clicked = True
        except Exception as e:
            print(f"✗ Regular click failed: {e}")
        
        # Method 2: JavaScript click
        if not clicked:
            try:
                driver.execute_script("arguments[0].click();", continue_button)
                print("✓ JavaScript click succeeded")
                clicked = True
            except Exception as e:
                print(f"✗ JavaScript click failed: {e}")
        
        # Method 3: ActionChains click
        if not clicked:
            try:
                ActionChains(driver).move_to_element(continue_button).click().perform()
                print("✓ ActionChains click succeeded")
                clicked = True
            except Exception as e:
                print(f"✗ ActionChains click failed: {e}")
        
        if not clicked:
            raise Exception("All click methods failed")
        else:
            print("✓ Button click successful!")
        
        time.sleep(3)
        
        # Handle modal popup
        handle_modal_popup(driver)
    
    return retry_function(_complete_booking_process)

def infinite_restart_loop(departure_time, preferred_seat, carrozza, travel_date):
    """
    Infinite restart loop that waits 9 minutes and restarts the entire process
    
    Args:
        departure_time: The departure time to select
        preferred_seat: The preferred seat to select
        carrozza: The carrozza (wagon) number
        travel_date: The travel date
    """
    print("=" * 60)
    print("🔄 INFINITE RESTART LOOP STARTED")
    print("=" * 60)
    print("This automation will now:")
    print("1. Wait 9 minutes on the final page")
    print("2. Close browser and restart entire process")
    print("3. Repeat forever (Press Ctrl+C to stop)")
    print("=" * 60)
    
    cycle_count = 0
    
    while True:
        try:
            cycle_count += 1
            print(f"\n🔄 CYCLE {cycle_count} - Waiting 9 minutes...")
            print("⏰ Started waiting at:", time.strftime("%H:%M:%S"))
            
            # Wait for 9 minutes (540 seconds)
            for minute in range(9):
                for second in range(60):
                    time.sleep(1)
                    if (minute * 60 + second) % 60 == 0:
                        remaining_minutes = 8 - minute
                        print(f"⏰ {remaining_minutes} minutes remaining...")
            
            print("⏰ 9 minutes completed! Restarting entire browser process...")
            
            # Close current browser
            try:
                driver.quit()
                print("✓ Browser closed")
            except Exception as e:
                print(f"⚠️ Error closing browser: {e}")
            
            # Wait a moment
            time.sleep(2)
            
            # Restart the entire process
            print("🔄 Restarting browser and re-navigating...")
            automate_trenitalia_booking(departure_time, preferred_seat, carrozza, travel_date)
            return
            
        except KeyboardInterrupt:
            print("\n" + "=" * 60)
            print("🛑 INFINITE LOOP STOPPED BY USER (Ctrl+C)")
            print("=" * 60)
            print(f"Total cycles completed: {cycle_count}")
            break
        except Exception as e:
            print(f"⚠️ Error in cycle {cycle_count}: {e}")
            print("🔄 Continuing with next cycle...")
            time.sleep(2)

def automate_trenitalia_booking(departure_time="20:10", preferred_seat="2D", carrozza=5, travel_date="October 15, 2025"):
    """
    Main automation function that orchestrates the entire booking process
    
    Args:
        departure_time: The departure time to select
        preferred_seat: The preferred seat to select
        carrozza: The carrozza (wagon) number
        travel_date: The travel date
    """
    # Parse the travel date
    day_number, data_date_string, month_name = parse_travel_date(travel_date)
    
    # Set up browser
    driver = setup_browser()
    
    try:
        # Step 1: Navigate to Trenitalia (with retry)
        navigate_to_trenitalia(driver)
        
        # Step 2: Set stations (with retry)
        set_stations(driver)
        
        # Step 3: Set travel date (with retry)
        set_travel_date(driver, day_number, data_date_string, month_name, travel_date)
        
        # Step 4: Set departure time (with retry)
        set_departure_time(driver)
        
        # Step 5: Search for trains (with retry)
        search_trains(driver)
        
        # Step 6: Select train (with retry)
        select_train(driver, departure_time)
        
        # Step 7: Enable seat selection (with retry)
        enable_seat_selection(driver)
        
        # Step 8: Click continue button (with retry)
        click_continue_button(driver)
        
        # Step 9: Select seat (with infinite restart loop - no retry needed here)
        select_seat(driver, preferred_seat, carrozza, departure_time, travel_date)
        
        # Step 10: Complete booking process (with retry)
        complete_booking_process(driver)
        
        # Step 11: Start infinite restart loop
        infinite_restart_loop(departure_time, preferred_seat, carrozza, travel_date)
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        print("Closing browser...")
        driver.quit()

def main():
    """
    Main function to run the automation
    """
    print("=" * 60)
    print("🚂 TRENITALIA AUTOMATION - BOOKING PARAMETERS")
    print("=" * 60)
    
    # ===== KEY PARAMETERS =====
    start_station = "Firenze S. M. Novella"
    arrival_station = "Torino Porta Nuova"
    travel_date = "October 15, 2025"
    departure_time = "7:55"
    carrozza = 8
    seat_number = "1B"
    
    print(f"📍 START STATION:     {start_station}")
    print(f"📍 ARRIVAL STATION:   {arrival_station}")
    print(f"📅 TRAVEL DATE:       {travel_date}")
    print(f"🕐 DEPARTURE TIME:    {departure_time}")
    print(f"🚇 CARROZZA:          {carrozza}")
    print(f"💺 SEAT NUMBER:       {seat_number}")
    print("=" * 60)
    print()
    
    print("This automation will:")
    print("1. Navigate to trenitalia.com")
    print("2. Handle cookie consent popup")
    print("3. Search for the specified route and date")
    print("4. Set departure time to 01:00 (1:00 AM)")
    print("5. Find and select train with specified departure time")
    print("6. INFINITE REFRESH LOOP:")
    print("   - Look for the specific seat in the specific carrozza")
    print("   - If seat not available, refresh page and try again")
    print("   - Repeat until the exact seat becomes available")
    print("   - NEVER select a wrong seat!")
    print("7. Complete the booking process")
    print("8. INFINITE RESELECTION LOOP:")
    print("   - Wait 9 minutes on the final page")
    print("   - Go back to previous page")
    print("   - Reselect the same seat")
    print("   - Click CONFERMA button")
    print("   - Repeat forever (Press Ctrl+C to stop)")
    print()
    
    automate_trenitalia_booking(departure_time, seat_number, carrozza, travel_date)

if __name__ == "__main__":
    main()