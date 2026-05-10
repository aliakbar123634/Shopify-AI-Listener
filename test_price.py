import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'first.settings')
django.setup()

from playwright.sync_api import sync_playwright
import re, time

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)

    context = browser.new_context(
        locale='en-US',
        timezone_id='America/New_York',
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    )

    page = context.new_page()

    page.goto("https://www.aliexpress.com", wait_until='domcontentloaded', timeout=30000)
    time.sleep(3)

    context.add_cookies([
        {'name': 'aep_usuc_f', 'value': 'site=glo&c_tp=USD', 'domain': '.aliexpress.com', 'path': '/'},
        {'name': 'intl_locale', 'value': 'en_US', 'domain': '.aliexpress.com', 'path': '/'},
        {'name': 'xman_us_f', 'value': 'x_local_currency=USD&x_l=0&x_locale=en_US', 'domain': '.aliexpress.com', 'path': '/'},
    ])

    page.goto(
        "https://www.aliexpress.com/item/1005010462456293.html?currency=USD",
        wait_until='networkidle',  # domcontentloaded ki jagah networkidle
        timeout=60000
    )
    
    # Zyada wait karo
    time.sleep(10)

    # Page ka title dekho — load hua ya nahi
    print(f"Page title: {page.title()}")
    print(f"Current URL: {page.url}")

    # Sab text nikalo page se
    body_text = page.inner_text('body')
    
    # Price dhundo body text mein
    print("\n--- Body mein price related lines ---")
    for line in body_text.split('\n'):
        line = line.strip()
        if line and ('$' in line or 'USD' in line or 'price' in line.lower()):
            if len(line) < 100:
                print(repr(line))

    # Screenshot lo
    page.screenshot(path='C:/Users/User/main/first/screenshot.png')
    print("\n✅ Screenshot saved — VS Code mein dekho!")

    # HTML save karo
    html = page.content()
    with open('C:/Users/User/main/first/debug_page.html', 'w', encoding='utf-8') as f:
        f.write(html)
    print("✅ HTML saved!")

    browser.close()