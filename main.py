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

def automate_trenitalia_booking(departure_time="20:10", preferred_seat="2D", carrozza=5, travel_date="October 15, 2025"):
    """
    Automate booking a train ticket on Trenitalia website
    
    This function automates the complete booking process for:
    - Route: Firenze S. M. Novella → Torino Porta Nuova
    - Date: October 15, 2025 (configurable)
    
    Args:
        departure_time (str): The departure time to select (e.g., "10:53", "20:10")
        preferred_seat (str): The preferred seat to select (e.g., "2D", "1A", "3C")
        carrozza (int): The carrozza (wagon) number to select the seat from (e.g., 5, 6, 7, 8)
        travel_date (str): The travel date in format "Month Day, Year" (e.g., "October 15, 2025")
    """
    
    # Parse the travel date
    day_number, data_date_string, month_name = parse_travel_date(travel_date)
    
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
    
    try:
        # Step 1: Navigate to Trenitalia website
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
        
        # Set departure and arrival stations
        print("Setting departure and arrival stations...")
        
        # Set departure station
        try:
            # Try the main input field first (not readonly)
            departure_input = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input[id='partenza']"))
            )
            # Clear the field safely
            try:
                departure_input.clear()
            except:
                # If clear fails, select all and delete
                departure_input.send_keys(Keys.CONTROL + "a")
                departure_input.send_keys(Keys.DELETE)
            
            departure_input.send_keys("Firenze S. M. Novella")
            time.sleep(1)
            print("✓ Set departure station")
        except TimeoutException:
            print("Could not find departure input field")
            return
        
        # Set arrival station
        try:
            # Try the main input field first (not readonly)
            arrival_input = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input[id='arrivo']"))
            )
            # Clear the field safely
            try:
                arrival_input.clear()
            except:
                # If clear fails, select all and delete
                arrival_input.send_keys(Keys.CONTROL + "a")
                arrival_input.send_keys(Keys.DELETE)
            
            arrival_input.send_keys("Torino Porta Nuova")
            time.sleep(1)
            print("✓ Set arrival station")
        except TimeoutException:
            print("Could not find arrival input field")
            return
        
        # Set date using the parsed travel date
        try:
            # First try to find and click the date picker button
            date_picker_selectors = [
                f"button[aria-label*='{day_number} {month_name} 2025']",  # Try target date first
                f"button[aria-label*='{month_name} 2025']",               # Try month/year match
                "button[class*='date']",                                   # Try class-based selector
                "input[type='date']",                                      # Try date input
                "button[aria-label*='date']",                              # Try generic date button
                ".pika-lendar",                                            # Try Pika calendar container
                "[data-date]"                                              # Try any element with data-date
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
                # Try clicking on any date-related element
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
                    # Target the Pika calendar date using data-date attribute
                    target_date_element = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, f"td[data-date='{data_date_string}']"))
                    )
                    target_date_element.click()
                    print(f"✓ Set date to {travel_date} using data-date attribute")
                    time.sleep(1)
                except TimeoutException:
                    print(f"Could not find date {day_number} using data-date, trying text content...")
                    # Fallback to text content
                    try:
                        target_date_element = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, f"//td[contains(text(), '{day_number}') and not(contains(@class, 'disabled'))]"))
                        )
                        target_date_element.click()
                        print(f"✓ Set date to {travel_date} using text content")
                        time.sleep(1)
                    except TimeoutException:
                        print(f"Could not find date {day_number} in calendar, trying to navigate...")
                        # Try navigating to the correct date
                        try:
                            # Look for navigation arrows
                            nav_buttons = driver.find_elements(By.CSS_SELECTOR, "button[aria-label*='successivo'], button[aria-label*='precedente'], .arrow-right, .arrow-left")
                            for button in nav_buttons:
                                try:
                                    button.click()
                                    time.sleep(1)
                                    # Check if target date is now visible
                                    try:
                                        target_date_element = driver.find_element(By.CSS_SELECTOR, f"td[data-date='{data_date_string}']")
                                        if target_date_element.is_displayed():
                                            target_date_element.click()
                                            print(f"Found and clicked date {day_number} after navigation")
                                            break
                                    except:
                                        continue
                                except:
                                    continue
                        except:
                            print(f"Could not navigate to date {day_number}")
            else:
                print("Could not access date picker, will try to set date after search")
            
        except Exception as e:
            print(f"Error setting date: {e}")
            print("Will try to set date after search")
        
        # Step 2: Set departure time to 01:00 (1:00 AM)
        print("Setting departure time to 01:00...")
        try:
            # First, look for the displayed time value to open the time dropdown
            orario_selectors = [
                "span.text-truncate.time-n.left-time",  # The exact displayed time span
                "span[id='andata-orarioMenu']",  # The time menu span
                "span.text-truncate.time-n",  # Time span with classes
                "span.text-truncate",  # Text truncate span
                "#idButtonOrarioAndata",  # The button itself as fallback
                "button[id='idButtonOrarioAndata']",  # Alternative ID selector
                "button[data-bs-toggle='dropdown'][aria-labelledby='buttonOrarioAndata']",  # Specific attributes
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
                    time.sleep(2)  # Wait for dropdown to open
                    break
                except (NoSuchElementException, TimeoutException):
                    continue
            
            # Try XPath approach for time display element
            if not orario_clicked:
                try:
                    time_display = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, "//span[@class='text-truncate time-n left-time']"))
                    )
                    time_display.click()
                    print("Clicked time display element using XPath")
                    orario_clicked = True
                    time.sleep(2)  # Wait for dropdown to open
                except TimeoutException:
                    try:
                        # Try alternative XPath for time display
                        time_display = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, "//span[contains(@class, 'text-truncate') and contains(@class, 'time-n') and contains(@class, 'left-time')]"))
                        )
                        time_display.click()
                        print("Clicked time display using alternative XPath")
                        orario_clicked = True
                        time.sleep(2)  # Wait for dropdown to open
                    except TimeoutException:
                        try:
                            # Try by text content
                            time_display = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.XPATH, "//span[contains(@class, 'time-n') and contains(text(), ':')]"))
                            )
                            time_display.click()
                            print("Clicked time display using text content XPath")
                            orario_clicked = True
                            time.sleep(2)  # Wait for dropdown to open
                        except TimeoutException:
                            print("Could not find time display element with any method")
            
            if orario_clicked:
                # Now look for the 01:00 time option using XPath (CSS can't select by text content)
                try:
                    time_01_00 = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'time-p') and contains(text(), '01:00')]"))
                    )
                    time_01_00.click()
                    print("✓ Successfully selected 01:00 as departure time")
                    time.sleep(1)
                except TimeoutException:
                    print("Could not find 01:00 with XPath, trying alternative selectors...")
                    # Try alternative XPath approaches
                    try:
                        time_01_00 = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, "//button[@class='time-p dropdown-item' and text()='01:00']"))
                        )
                        time_01_00.click()
                        print("✓ Successfully selected 01:00 using alternative XPath")
                        time.sleep(1)
                    except TimeoutException:
                        try:
                            time_01_00 = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.XPATH, "//div[@class='time-list dropdown-menu show']//button[text()='01:00']"))
                            )
                            time_01_00.click()
                            print("✓ Successfully selected 01:00 using dropdown-specific XPath")
                            time.sleep(1)
                        except TimeoutException:
                            print("✗ Could not find 01:00 time option with any method")
            else:
                print("Could not access orario dropdown, continuing...")
                
        except Exception as e:
            print(f"Error setting departure time: {e}")
            print("Continuing with search...")
        
        # Step 3: Click search button
        print("Clicking search button...")
        try:
            search_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button[id='searchBtn']"))
            )
            search_button.click()
            print("✓ Search button clicked")
            time.sleep(8)  # Wait longer for search results to load completely
        except TimeoutException:
            print("Could not find search button")
            return
        
        # Step 4: Select train with specified departure time
        print(f"Looking for train with departure time {departure_time}...")
        try:
            # Multiple strategies to find and click the train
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
                    
                    # Improved scroll positioning to avoid breadcrumb interception
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", train_row)
                    time.sleep(3)  # Wait longer for trains to load completely
                    
                    # Try multiple click methods
                    try:
                        train_row.click()
                        print(f"✓ Selected train with departure time {departure_time} (regular click)")
                        train_selected = True
                        break
                    except Exception as e1:
                        print(f"Regular click failed: {e1}")
                        try:
                            # Try JavaScript click
                            driver.execute_script("arguments[0].click();", train_row)
                            print(f"✓ Selected train with departure time {departure_time} (JavaScript click)")
                            train_selected = True
                            break
                        except Exception as e2:
                            print(f"JavaScript click failed: {e2}")
                            try:
                                # Try ActionChains click
                                ActionChains(driver).move_to_element(train_row).click().perform()
                                print(f"✓ Selected train with departure time {departure_time} (ActionChains click)")
                                train_selected = True
                                break
                            except Exception as e3:
                                print(f"ActionChains click failed: {e3}")
                                try:
                                    # Try force click by temporarily hiding overlays
                                    driver.execute_script("""
                                        // Hide breadcrumb and other overlays
                                        var breadcrumb = document.querySelector('.breadcrumb');
                                        if (breadcrumb) breadcrumb.style.display = 'none';
                                        
                                        // Hide any other overlays
                                        var overlays = document.querySelectorAll('[class*="overlay"], [class*="modal"], [class*="popup"]');
                                        overlays.forEach(function(overlay) {
                                            if (overlay.style.display !== 'none') {
                                                overlay.style.display = 'none';
                                            }
                                        });
                                    """)
                                    time.sleep(0.5)
                                    train_row.click()
                                    print(f"✓ Selected train with departure time {departure_time} (force click)")
                                    train_selected = True
                                    break
                                except Exception as e4:
                                    print(f"Force click failed: {e4}")
                                    try:
                                        # Try clicking on specific inner elements
                                        clickable_elements = train_row.find_elements(By.CSS_SELECTOR, "button, a, [onclick], [role='button']")
                                        for element in clickable_elements:
                                            try:
                                                element.click()
                                                print(f"✓ Selected train with departure time {departure_time} (inner element click)")
                                                train_selected = True
                                                break
                                            except:
                                                continue
                                        if train_selected:
                                            break
                                    except Exception as e5:
                                        print(f"Inner element click failed: {e5}")
                                        continue
                except TimeoutException:
                    continue
            
            if not train_selected:
                print(f"Could not find or select train with departure time {departure_time}")
                return
                
        except Exception as e:
            print(f"Error selecting train: {e}")
            return
        
        time.sleep(3)  # Wait for train selection to process
        
        # Step 5: Enable seat selection
        print("Enabling seat selection...")
        try:
            scegli_posti_element = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "label[for='switch-seat']"))
            )
            driver.execute_script("arguments[0].scrollIntoView(true);", scegli_posti_element)
            time.sleep(1)
            scegli_posti_element.click()
            print("✓ Enabled seat selection")
            time.sleep(3)  # Wait for seat map to load
        except TimeoutException:
            print("Could not find seat selection toggle")
            return
        
        # Step 5.5: Click CONTINUA button after enabling seat selection
        print("Clicking CONTINUA button...")
        try:
            # Try multiple selectors for the CONTINUA button, starting with the most specific
            continue_selectors = [
                "div.d-flex.justify-content-end.py-2 button[au-target-id='1452']",  # Most specific - targets the button within the specific div
                "button[au-target-id='1452']",  # Direct button by au-target-id
                "div.d-flex.justify-content-end.py-2 button.btn.btn-primary.au-target",  # Button with classes within the div
                "button[disabled.bind='continueDisabled'][click.delegate='goForward($event)']",  # Original selector
                "button.btn.btn-primary.au-target",  # Button with classes
                "button[class*='btn-primary'][class*='au-target']"  # Button with partial class match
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
            
            # Try XPath as fallback
            if not continue_button:
                try:
                    print("Trying XPath fallback...")
                    continue_button = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.XPATH, "//div[@class='d-flex justify-content-end py-2']//button[contains(@class, 'btn-primary')]"))
                    )
                    print("✓ Found CONTINUA button using XPath")
                except TimeoutException:
                    try:
                        continue_button = WebDriverWait(driver, 3).until(
                            EC.presence_of_element_located((By.XPATH, "//button[contains(text(), 'Continua')]"))
                        )
                        print("✓ Found CONTINUA button using XPath text search")
                    except TimeoutException:
                        pass
            
            if not continue_button:
                print("✗ Could not find CONTINUA button with any selector")
                return
            
            # Scroll to the button
            driver.execute_script("arguments[0].scrollIntoView(true);", continue_button)
            time.sleep(2)
            
            # Wait for button to become enabled (not disabled)
            try:
                WebDriverWait(driver, 10).until(
                    lambda driver: continue_button.is_enabled()
                )
                print("✓ CONTINUA button is now enabled")
            except TimeoutException:
                print("⚠️ CONTINUA button still disabled, trying to force enable...")
                
                # Try to force enable the button by modifying the view model
                driver.execute_script("""
                    // Try to find and modify the view model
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
                    // Fallback: remove disabled attributes
                    arguments[0].removeAttribute('disabled');
                    arguments[0].removeAttribute('disabled.bind');
                """, continue_button)
                
                time.sleep(1)
            
            if continue_button:
                print("=== DEBUGGING BUTTON STATE ===")
                print(f"Button found: {continue_button is not None}")
                if continue_button:
                    print(f"Button location: {continue_button.location}")
                    print(f"Button size: {continue_button.size}")
                    print(f"Button tag name: {continue_button.tag_name}")
                    print(f"Button outer HTML: {continue_button.get_attribute('outerHTML')[:200]}...")

                # Also check if there are any overlays or modals
                try:
                    overlays = driver.find_elements(By.CSS_SELECTOR, ".modal, .overlay, .backdrop, [class*='modal'], [class*='overlay']")
                    if overlays:
                        print(f"Found {len(overlays)} potential overlays that might be blocking clicks")
                        for i, overlay in enumerate(overlays):
                            if overlay.is_displayed():
                                print(f"  Overlay {i+1}: {overlay.get_attribute('class')} - Displayed: {overlay.is_displayed()}")
                except:
                    pass
                
                # Now try to click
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
                
                # Method 4: Force click with event dispatch
                if not clicked:
                    try:
                        driver.execute_script("""
                            var button = arguments[0];
                            var event = new MouseEvent('click', {
                                view: window,
                                bubbles: true,
                                cancelable: true,
                                clientX: button.offsetLeft + button.offsetWidth/2,
                                clientY: button.offsetTop + button.offsetHeight/2
                            });
                            button.dispatchEvent(event);
                        """, continue_button)
                        print("✓ Event dispatch click succeeded")
                        clicked = True
                    except Exception as e:
                        print(f"✗ Event dispatch click failed: {e}")
                
                # Method 5: Try clicking the inner div
                if not clicked:
                    try:
                        inner_div = continue_button.find_element(By.CSS_SELECTOR, "div[au-target-id='1453']")
                        driver.execute_script("arguments[0].click();", inner_div)
                        print("✓ Inner div click succeeded")
                        clicked = True
                    except Exception as e:
                        print(f"✗ Inner div click failed: {e}")
                
                if not clicked:
                    print("✗ All click methods failed")
                else:
                    print("✓ Button click successful!")
                
                # Wait a moment after clicking
                time.sleep(3)
                
                # Handle modal popup that appears after clicking continue
                print("Looking for modal popup...")
                
                try:
                    # Wait for the modal to appear and find the "PROSEGUO SENZA CAMBIARE" button
                    modal_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'PROSEGUO SENZA CAMBIARE')]"))
                    )
                    
                    # Scroll to the button to make sure it's visible
                    driver.execute_script("arguments[0].scrollIntoView(true);", modal_button)
                    time.sleep(1)
                    
                    # Click the button
                    modal_button.click()
                    print("✓ Successfully clicked 'PROSEGUO SENZA CAMBIARE' button")
                    
                    # Wait for modal to close
                    time.sleep(2)
                    
                except TimeoutException:
                    print("✗ Could not find 'PROSEGUO SENZA CAMBIARE' button")
                    # Try alternative selectors
                    try:
                        modal_button = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[au-target-id='3154']"))
                        )
                        modal_button.click()
                        print("✓ Successfully clicked modal button using au-target-id")
                        time.sleep(2)
                    except TimeoutException:
                        print("✗ Could not find modal button with any method")
                        # Try to close modal with escape key as fallback
                        try:
                            ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                            print("✓ Pressed ESC to close modal")
                            time.sleep(1)
                        except:
                            print("✗ Could not close modal")

                except Exception as e:
                    print(f"Error handling modal: {e}")

        except TimeoutException:
            print("Continue button not found with specific selector, trying alternatives...")
            # Try alternative selectors for CONTINUA button
            continue_selectors = [
                "button[disabled.bind='continueDisabled']",
                "button[click.delegate='goForward($event)']",
                "button.btn.btn-primary.au-target:not(.aurelia-hide)",
                "button[class*='btn-primary']:not(.aurelia-hide)"
            ]
            
            continue_found = False
            for selector in continue_selectors:
                try:
                    continue_button = WebDriverWait(driver, 3).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    
                    print(f"✓ Found CONTINUA button with selector: {selector}")
                    continue_found = True
                    break
                except TimeoutException:
                    continue
            
            if not continue_found:
                print("✗ Could not find CONTINUA button with any selector")
                return
        except Exception as e:
            print(f"Error in continue button process: {e}")
        
        # Step 6: Select a specific seat from a specific carrozza with infinite restart loop
        print(f"Looking for seat {preferred_seat} in carrozza {carrozza} to select...")
        print("🔄 INFINITE RESTART LOOP: Will keep restarting browser until the specific seat becomes available")
        print("Press Ctrl+C to stop the automation")
        print("=" * 60)
        
        restart_attempt = 0
        correct_seat_selected = False

        while not correct_seat_selected:  # Infinite loop - no maximum attempts
            try:
                # First, try to find the seat by targeting the seatmap-seat element within the specific carrozza
                try:
                    # Target the seatmap-seat element that contains the preferred seat within the specific carrozza
                    seat_selector = f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//seatmap-seat[contains(@id, '{preferred_seat}') and .//caption1[contains(text(), '{preferred_seat}')]]"
                    
                    print(f"Looking for seat {preferred_seat} in carrozza {carrozza} with selector: {seat_selector}")
                    
                    # Wait for the seat to be present and visible
                    seat_element = WebDriverWait(driver, 8).until(
                        EC.presence_of_element_located((By.XPATH, seat_selector))
                    )
                    
                    # Check if the seat is available by looking at the inner clickable div
                    try:
                        # Find the clickable div inside the seat element using a more specific selector
                        clickable_div = seat_element.find_element(By.CSS_SELECTOR, "div.position-absolute.d-flex.align-items-center.justify-content-center")
                        
                        # Check if the seat is available by looking at the classes
                        seat_classes = clickable_div.get_attribute("class") or ""
                        is_available = ("seatmap-seat--background__available" in seat_classes and 
                                      "seatmap-seat--background__unavailable" not in seat_classes and
                                      "disabled" not in seat_classes)
                        
                        print(f"Seat element found - Size: {seat_element.size}, Displayed: {seat_element.is_displayed()}")
                        print(f"Clickable div classes: {seat_classes}")
                        print(f"Is available: {is_available}")
                        
                        if is_available and clickable_div.is_enabled() and clickable_div.is_displayed():
                            # Try to click the seat with multiple methods
                            try:
                                # Scroll to the seat
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", seat_element)
                                time.sleep(1)
                                
                                # Method 1: Try clicking the clickable div (the actual clickable element)
                                try:
                                    clickable_div.click()
                                    print(f"✓ Clicked clickable div for seat {preferred_seat}")
                                    
                                    # Wait a moment and check if seat is now selected
                                    time.sleep(2)
                                    
                                    # Check if the seat is now selected by looking for 'selected' class
                                    updated_classes = clickable_div.get_attribute("class") or ""
                                    if "seatmap-seat--background__selected" in updated_classes:
                                        print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza}")
                                        correct_seat_selected = True
                                        break
                                    else:
                                        print(f"✗ Seat click did not result in selection. Classes: {updated_classes}")
                                        
                                except Exception as e:
                                    print(f"Clickable div click failed: {e}")
                                    
                                    # Method 2: Try JavaScript click on the clickable div
                                    try:
                                        driver.execute_script("arguments[0].click();", clickable_div)
                                        print(f"✓ JavaScript clicked clickable div for seat {preferred_seat}")
                                        
                                        time.sleep(2)
                                        updated_classes = clickable_div.get_attribute("class") or ""
                                        if "seatmap-seat--background__selected" in updated_classes:
                                            print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (JavaScript click)")
                                            correct_seat_selected = True
                                            break
                                        else:
                                            print(f"✗ JavaScript click did not result in selection. Classes: {updated_classes}")
                                            
                                    except Exception as e2:
                                        print(f"JavaScript click failed: {e2}")
                                        
                                        # Method 3: Try ActionChains click on the clickable div
                                        try:
                                            ActionChains(driver).move_to_element(clickable_div).click().perform()
                                            print(f"✓ ActionChains clicked clickable div for seat {preferred_seat}")
                                            
                                            time.sleep(2)
                                            updated_classes = clickable_div.get_attribute("class") or ""
                                            if "seatmap-seat--background__selected" in updated_classes:
                                                print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (ActionChains click)")
                                                correct_seat_selected = True
                                                break
                                            else:
                                                print(f"✗ ActionChains click did not result in selection. Classes: {updated_classes}")
                                                
                                        except Exception as e3:
                                            print(f"ActionChains click failed: {e3}")
                                            
                                            # Method 4: Try clicking the caption1 element
                                            try:
                                                caption1 = seat_element.find_element(By.CSS_SELECTOR, "caption1")
                                                caption1.click()
                                                print(f"✓ Clicked caption1 for seat {preferred_seat}")
                                                
                                                time.sleep(2)
                                                updated_classes = clickable_div.get_attribute("class") or ""
                                                if "seatmap-seat--background__selected" in updated_classes:
                                                    print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (caption1 click)")
                                                    correct_seat_selected = True
                                                    break
                                                else:
                                                    print(f"✗ Caption1 click did not result in selection. Classes: {updated_classes}")
                                                    
                                            except Exception as e4:
                                                print(f"Caption1 click failed: {e4}")
                                                
                                                # Method 5: Try force click with event dispatch
                                                try:
                                                    driver.execute_script("""
                                                        var element = arguments[0];
                                                        var event = new MouseEvent('click', {
                                                            view: window,
                                                            bubbles: true,
                                                            cancelable: true,
                                                            clientX: element.offsetLeft + element.offsetWidth/2,
                                                            clientY: element.offsetTop + element.offsetHeight/2
                                                        });
                                                        element.dispatchEvent(event);
                                                    """, clickable_div)
                                                    print(f"✓ Event dispatch clicked seat {preferred_seat}")
                                                    
                                                    time.sleep(2)
                                                    updated_classes = clickable_div.get_attribute("class") or ""
                                                    if "seatmap-seat--background__selected" in updated_classes:
                                                        print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} (event dispatch)")
                                                        correct_seat_selected = True
                                                        break
                                                    else:
                                                        print(f"✗ Event dispatch click did not result in selection. Classes: {updated_classes}")
                                                        
                                                except Exception as e5:
                                                    print(f"Event dispatch click failed: {e5}")
                                                    print(f"✗ Could not click seat {preferred_seat} in carrozza {carrozza} with any method")
                            except Exception as e:
                                print(f"Error clicking seat: {e}")
                        else:
                            print(f"✗ Seat {preferred_seat} in carrozza {carrozza} is not available or not properly rendered")
                            print(f"  Available: {is_available}, Enabled: {clickable_div.is_enabled()}, Displayed: {clickable_div.is_displayed()}")
                            
                    except NoSuchElementException:
                        print(f"✗ Could not find clickable div for seat {preferred_seat} in carrozza {carrozza}")
                        
                except TimeoutException:
                    print(f"✗ Seat {preferred_seat} not found in carrozza {carrozza}")
                
                # Fallback: Try alternative selectors within the specific carrozza
                if not correct_seat_selected:
                    seat_selectors = [
                        # Target by aria-label in the caption1 element within the specific carrozza
                        f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//seatmap-seat[.//caption1[@aria-label='Posto a sedere {preferred_seat}, disponibile ']]",
                        # Target by caption1 text content within the specific carrozza
                        f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//caption1[contains(text(), '{preferred_seat}')]/ancestor::seatmap-seat",
                        # Target by au-target-id if available within the specific carrozza
                        f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//seatmap-seat[contains(@class, 'au-target') and .//caption1[contains(text(), '{preferred_seat}')]]",
                        # Target by ID pattern within the specific carrozza
                        f"//div[@id='wagon_{carrozza}']/following-sibling::div[contains(@class, 'seatmap-wagon')]//seatmap-seat[contains(@id, '{preferred_seat}')]",
                    ]
                    
                    for i, selector in enumerate(seat_selectors):
                        try:
                            print(f"Trying fallback selector {i+1}: {selector}")
                            seat_element = WebDriverWait(driver, 3).until(
                                EC.presence_of_element_located((By.XPATH, selector))
                            )
                            
                            # Find the clickable div inside the seat element using a more specific selector
                            try:
                                clickable_div = seat_element.find_element(By.CSS_SELECTOR, "div.position-absolute.d-flex.align-items-center.justify-content-center")
                                
                                seat_classes = clickable_div.get_attribute("class") or ""
                                is_available = ("seatmap-seat--background__available" in seat_classes and 
                                              "seatmap-seat--background__unavailable" not in seat_classes and
                                              "disabled" not in seat_classes)
                                
                                if is_available and clickable_div.is_enabled() and clickable_div.is_displayed():
                                    try:
                                        driver.execute_script("arguments[0].scrollIntoView(true);", seat_element)
                                        time.sleep(1)
                                        
                                        # Try clicking the clickable div
                                        clickable_div.click()
                                        print(f"✓ Clicked clickable div for seat {preferred_seat} using fallback selector {i+1}")
                                        
                                        # Verify the click was successful
                                        time.sleep(2)
                                        updated_classes = clickable_div.get_attribute("class") or ""
                                        if "seatmap-seat--background__selected" in updated_classes:
                                            print(f"✓ Successfully selected seat {preferred_seat} in carrozza {carrozza} using fallback selector {i+1}")
                                            correct_seat_selected = True
                                            break
                                        else:
                                            print(f"✗ Fallback selector {i+1} click did not result in selection. Classes: {updated_classes}")
                                    except Exception as e:
                                        print(f"Fallback selector {i+1} click failed: {e}")
                                        continue
                                else:
                                    print(f"Fallback selector {i+1}: Seat is not available or not properly rendered")
                                    print(f"  Available: {is_available}, Enabled: {clickable_div.is_enabled()}, Displayed: {clickable_div.is_displayed()}")
                                    continue
                            except NoSuchElementException:
                                print(f"Fallback selector {i+1}: Could not find clickable div")
                                continue
                                
                        except TimeoutException:
                            print(f"Fallback selector {i+1}: Seat not found")
                            continue
                
                if not correct_seat_selected:
                    restart_attempt += 1
                    print(f"✗ Seat {preferred_seat} not found or not available in carrozza {carrozza}")
                    print(f"🔄 Restarting entire browser process... (Attempt {restart_attempt})")
                    print("⏰ Waiting 3 seconds before restart...")
                    time.sleep(3)
                    
                    try:
                        # Close current browser
                        driver.quit()
                        print("✓ Browser closed")
                        
                        # Wait a moment
                        time.sleep(2)
                        
                        # Restart the entire process
                        print("🔄 Restarting browser and re-navigating...")
                        automate_trenitalia_booking(departure_time, preferred_seat, carrozza, travel_date)
                        return  # Exit this instance since we're starting a new one
                        
                    except Exception as e:
                        print(f"⚠️ Error during restart: {e}")
                        print("🔄 Continuing with next attempt...")
                        time.sleep(2)
                
                if correct_seat_selected:
                    time.sleep(2)  # Wait after seat selection
                    break
            
            except KeyboardInterrupt:
                print("\n" + "=" * 60)
                print("🛑 SEAT SELECTION STOPPED BY USER (Ctrl+C)")
                print("=" * 60)
                print(f"Total restart attempts: {restart_attempt}")
                print("Seat was never found or selected")
                break
            except Exception as e:
                print(f"⚠️ Error in seat selection process: {e}")
                print("🔄 Continuing with next restart attempt...")
                time.sleep(2)
        
        if not correct_seat_selected:
            print("❌ Seat selection failed after all attempts")
            return
        
        # Step 7: Continue with the rest of the booking process
        print("Continuing with booking process...")

        # Click continue/next button - Updated to target the specific "Conferma" button
        try:
            # Try multiple selectors for the specific "Conferma" button
            continue_selectors = [
                "button[au-target-id='1448']",  # Most specific - targets the exact button
                "button[click.trigger='goForward()']",  # Target by click trigger
                "button.btn.btn-primary.position-relative.border-0.au-target",  # Full class match
                "//button[contains(@class, 'btn-primary') and contains(@class, 'au-target') and contains(text(), 'Conferma')]",  # XPath with text
                "//button[@click.trigger='goForward()']",  # XPath by attribute
                "//button[contains(text(), 'Conferma')]"  # XPath by text content
            ]
            
            continue_button = None
            for i, selector in enumerate(continue_selectors):
                try:
                    print(f"Trying selector {i+1}: {selector}")
                    if selector.startswith("//"):
                        # XPath selector
                        continue_button = WebDriverWait(driver, 3).until(
                            EC.presence_of_element_located((By.XPATH, selector))
                        )
                    else:
                        # CSS selector
                        continue_button = WebDriverWait(driver, 3).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                    print(f"✓ Found CONTINUA button using selector: {selector}")
                    break
                except TimeoutException:
                    print(f"✗ Selector {i+1} failed")
                    continue
            
            if not continue_button:
                print("✗ Could not find CONTINUA button with any selector")
                return
            
            # Scroll to the button
            driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", continue_button)
            time.sleep(2)
            
            # Wait for button to become enabled (not disabled)
            try:
                WebDriverWait(driver, 10).until(
                    lambda driver: continue_button.is_enabled()
                )
                print("✓ CONTINUA button is now enabled")
            except TimeoutException:
                print("⚠️ CONTINUA button still disabled, trying to force enable...")
                
                # Try to force enable the button by modifying the view model
                driver.execute_script("""
                    // Try to find and modify the view model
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
                    // Fallback: remove disabled attributes
                    arguments[0].removeAttribute('disabled');
                    arguments[0].removeAttribute('disabled.bind');
                """, continue_button)
                
                time.sleep(1)
            
            # Now try to click the button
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
            
            # Method 4: Force click with event dispatch
            if not clicked:
                try:
                    driver.execute_script("""
                        var button = arguments[0];
                        var event = new MouseEvent('click', {
                            view: window,
                            bubbles: true,
                            cancelable: true,
                            clientX: button.offsetLeft + button.offsetWidth/2,
                            clientY: button.offsetTop + button.offsetHeight/2
                        });
                        button.dispatchEvent(event);
                    """, continue_button)
                    print("✓ Event dispatch click succeeded")
                    clicked = True
                except Exception as e:
                    print(f"✗ Event dispatch click failed: {e}")
            
            if not clicked:
                print("✗ All click methods failed")
            else:
                print("✓ Button click successful!")
            
            # Wait a moment after clicking
            time.sleep(3)
            
            # Handle modal popup that appears after clicking continue
            print("Looking for modal popup...")
            
            try:
                # Wait for the modal to appear and find the "PROSEGUO SENZA CAMBIARE" button
                modal_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'PROSEGUO SENZA CAMBIARE')]"))
                )
                
                # Scroll to the button to make sure it's visible
                driver.execute_script("arguments[0].scrollIntoView(true);", modal_button)
                time.sleep(1)
                
                # Click the button
                modal_button.click()
                print("✓ Successfully clicked 'PROSEGUO SENZA CAMBIARE' button")
                
                # Wait for modal to close
                time.sleep(2)
                
            except TimeoutException:
                print("✗ Could not find 'PROSEGUO SENZA CAMBIARE' button")
                # Try alternative selectors
                try:
                    modal_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[au-target-id='3154']"))
                    )
                    modal_button.click()
                    print("✓ Successfully clicked modal button using au-target-id")
                    time.sleep(2)
                except TimeoutException:
                    print("✗ Could not find modal button with any method")
                    # Try to close modal with escape key as fallback
                    try:
                        ActionChains(driver).send_keys(Keys.ESCAPE).perform()
                        print("✓ Pressed ESC to close modal")
                        time.sleep(1)
                    except:
                        print("✗ Could not close modal")

            except Exception as e:
                print(f"Error handling modal: {e}")

        except TimeoutException:
            print("Continue button not found with specific selector, trying alternatives...")
            # Fallback to generic selectors
            try:
                continue_button = WebDriverWait(driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'], button[class*='continue'], button[class*='next'], button[class*='btn-primary']"))
                )
                continue_button.click()
                print("✓ Clicked continue button with fallback selector")
                time.sleep(3)
            except TimeoutException:
                print("Could not find continue button with any method")
                return
        
        
        # Step 10: INFINITE RESTART LOOP
        print("=" * 60)
        print("🔄 INFINITE RESTART LOOP STARTED")
        print("=" * 60)
        print("This automation will now:")
        print("1. Wait 9 minutes on the final page")
        print("2. Close browser and restart entire process")
        print("3. Repeat forever (Press Ctrl+C to stop)")
        print("=" * 60)
        
        cycle_count = 0
        
        while True:  # Infinite loop
            try:
                cycle_count += 1
                print(f"\n🔄 CYCLE {cycle_count} - Waiting 9 minutes...")
                print("⏰ Started waiting at:", time.strftime("%H:%M:%S"))
                
                # Wait for 9 minutes (540 seconds)
                for minute in range(9):
                    for second in range(60):
                        time.sleep(1)
                        if (minute * 60 + second) % 60 == 0:  # Print every minute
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
                return  # Exit this instance since we're starting a new one
                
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
        
        print("🏁 Automation completed!")
        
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
    departure_time = "7:55"  # Change this to "10:53" or any other time
    carrozza = 8             # Change this to your preferred carrozza (e.g., 5, 6, 7, 8)
    seat_number = "1B"        # Change this to your preferred seat (e.g., "1A", "3C", "4B")
    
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