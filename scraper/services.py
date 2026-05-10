
# import os
# import time
# import random
# import re
# import json
# import requests
# from playwright.sync_api import sync_playwright
# from .models import Product, ProductVariant, ProductImage
# from decouple import config


# # ─── UTILS ───────────────────────────────────────────

# def get_random_delay(a=2, b=4):
#     time.sleep(random.uniform(a, b))


# def extract_product_id(url):
#     match = re.search(r'/item/(\d+)', url)
#     return match.group(1) if match else ''


# def clean_url(url):
#     pid = extract_product_id(url)
#     return f"https://www.aliexpress.com/item/{pid}.html" if pid else url


# def extract_price_number(text):
#     text = str(text).replace(',', '')
#     nums = re.findall(r'\d+\.?\d*', text)
#     return float(nums[0]) if nums else 0


# def detect_block(html):
#     lower = html.lower()
#     return any(x in lower for x in ['robot', 'captcha', 'verify you are human'])


# # ─── SCORING SYSTEM ──────────────────────────────────

# def score_data(data):
#     """
#     Data kitna complete hai — score karo
#     Higher score = better data
#     """
#     score = 0
#     if data.get('title') and len(data['title']) > 10:
#         score += 3
#     if data.get('price') and float(data['price']) > 0:
#         score += 3
#     if len(data.get('images', [])) >= 3:
#         score += 2
#     if len(data.get('variants', [])) >= 1:
#         score += 1
#     if data.get('description'):
#         score += 1
#     return score  # max = 10


# def is_valid(data):
#     return score_data(data) >= 4


# # ─── SOURCE 1: CJ DROPSHIPPING API ───────────────────

# def fetch_from_cj(product_id):
#     """
#     CJ Dropshipping official API
#     Jab API key mil jaye tab kaam karega
#     """
#     cj_key = config('CJ_API_KEY', default='')
#     if not cj_key or cj_key == 'your-cj-api-key':
#         print("⚠️  CJ API key nahi hai — skip")
#         return None

#     try:
#         headers = {'CJ-Access-Token': cj_key}
#         payload = {'pid': product_id}
#         res = requests.post(
#             'https://developers.cjdropshipping.com/api2.0/v1/product/query',
#             json=payload,
#             headers=headers,
#             timeout=15
#         )
#         if res.status_code != 200:
#             return None

#         data = res.json().get('data', {})
#         if not data:
#             return None

#         images = data.get('productImage', '').split(',')
#         images = [img.strip() for img in images if img.strip()]

#         variants = []
#         for v in data.get('variants', []):
#             key = v.get('variantKey', '')
#             if key:
#                 variants.append({'Variant': key})

#         result = {
#             'title': data.get('productName', ''),
#             'price': float(data.get('sellPrice', 0)),
#             'currency': 'USD',
#             'images': images[:8],
#             'description': data.get('description', ''),
#             'variants': variants,
#             'source': 'cj_api'
#         }
#         print(f"✅ CJ API score: {score_data(result)}/10")
#         return result

#     except Exception as e:
#         print(f"❌ CJ API error: {e}")
#         return None


# # ─── SOURCE 2: ALIEXPRESS API (future) ───────────────

# def fetch_from_aliexpress_api(product_id):
#     """
#     AliExpress Affiliate API
#     Jab approval mile tab yahan code aayega
#     Abhi None return karta hai
#     """
#     ae_key = config('ALIEXPRESS_APP_KEY', default='')
#     if not ae_key or ae_key == 'your-key-here':
#         print("⚠️  AliExpress API key nahi hai — skip")
#         return None

#     # TODO: AliExpress API approval ke baad implement karna
#     return None


# # ─── SOURCE 3: PLAYWRIGHT SCRAPER ────────────────────

# def fetch_from_scraper(url):
#     """
#     Playwright se seedha AliExpress scrape karo
#     Last resort — slow but always available
#     """
#     with sync_playwright() as p:
#         browser = p.chromium.launch(
#             headless=False,
#             args=['--no-sandbox', '--disable-blink-features=AutomationControlled']
#         )
#         context = browser.new_context(
#             user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
#             viewport={'width': 1280, 'height': 800},
#             locale='en-US',
#             timezone_id='America/New_York',
#             extra_http_headers={'Accept-Language': 'en-US,en;q=0.9'},
#         )
#         page = context.new_page()
#         page.add_init_script("""
#             Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
#             Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
#             window.chrome = {runtime: {}};
#         """)

#         try:
#             goto_url = clean_url(url) + '?currency=USD'
#             page.goto(goto_url, wait_until='domcontentloaded', timeout=30000)
#             page.wait_for_timeout(5000)
#             html = page.content()

#             if detect_block(html):
#                 raise Exception("CAPTCHA detected")

#             # Title
#             title = ''
#             try:
#                 title = page.eval_on_selector(
#                     'meta[property="og:title"]',
#                     "el => el ? el.getAttribute('content') : ''"
#                 ) or ''
#                 title = title.replace(' - AliExpress', '').strip()
#             except:
#                 pass

#             if not title or title.lower() == 'aliexpress':
#                 for sel in ['h1[class*="title"]', '[class*="product-title"]', 'h1']:
#                     el = page.query_selector(sel)
#                     if el:
#                         t = el.inner_text().strip()
#                         if t and t.lower() != 'aliexpress' and len(t) > 5:
#                             title = t
#                             break

#             # Price
#             price = 0
#             currency = 'USD'

#             try:
#                 json_ld = page.eval_on_selector(
#                     'script[type="application/ld+json"]',
#                     "el => el ? el.textContent : ''"
#                 ) or ''
#                 if '"USD"' in json_ld:
#                     m = re.search(r'"price"\s*:\s*"?([\d.]+)"?', json_ld)
#                     if m:
#                         price = float(m.group(1))
#             except:
#                 pass

#             if price == 0:
#                 for sel in [
#                     '[class*="price-default--current"]',
#                     '[class*="price--current"]',
#                     'span[class*="price"]',
#                 ]:
#                     el = page.query_selector(sel)
#                     if el:
#                         raw = el.inner_text().strip()
#                         if 'PKR' in raw:
#                             currency = 'PKR'
#                         elif '$' in raw:
#                             currency = 'USD'
#                         p = extract_price_number(raw)
#                         if p > 0:
#                             price = p
#                             break

#             # Images
#             images = page.eval_on_selector_all(
#                 'img[src*="alicdn"]',
#                 """els => els.map(e => e.src).filter(s =>
#                     s.includes('alicdn') &&
#                     !s.includes('_50x50') &&
#                     !s.includes('_60x60') &&
#                     !s.includes('20x20') &&
#                     !s.includes('.gif')
#                 )"""
#             )
#             images = list(dict.fromkeys(images))[:8]

#             # Description
#             desc = ''
#             el = page.query_selector('[class*="description"]')
#             if el:
#                 desc = el.inner_text().strip()[:2000]

#             # Variants
#             variants = []
#             for sku_el in page.query_selector_all('[data-sku-col]'):
#                 alt = sku_el.get_attribute('alt')
#                 if alt and len(alt) < 50:
#                     if alt not in [list(v.values())[0] for v in variants]:
#                         variants.append({'Color': alt})

#             for prop in page.query_selector_all('[class*="sku-property"]'):
#                 name_el = prop.query_selector('[class*="sku-property-title"]')
#                 if not name_el:
#                     continue
#                 attr_name = name_el.inner_text().strip()
#                 for val_el in prop.query_selector_all('[class*="sku-property-item"]'):
#                     val = val_el.inner_text().strip() or val_el.get_attribute('title') or ''
#                     if val and len(val) < 30:
#                         variants.append({attr_name: val})

#             seen = set()
#             unique_variants = []
#             for v in variants:
#                 key = tuple(sorted(v.items()))
#                 if key not in seen:
#                     seen.add(key)
#                     unique_variants.append(v)

#             result = {
#                 'title': title,
#                 'price': price,
#                 'currency': currency,
#                 'images': images,
#                 'description': desc,
#                 'variants': unique_variants,
#                 'source': 'scraper'
#             }
#             print(f"✅ Scraper score: {score_data(result)}/10")
#             return result

#         except Exception as e:
#             raise Exception(f"Scraper failed: {str(e)}")
#         finally:
#             browser.close()


# # ─── UNIFIED ENGINE ──────────────────────────────────

# def get_product_data(url):
#     """
#     3 sources try karo — best score wala use karo
#     Priority: CJ API > AliExpress API > Scraper
#     """
#     product_id = extract_product_id(url)
#     best_data = None
#     best_score = 0

#     # Source 1 — CJ API
#     print("\n📡 Trying CJ API...")
#     cj_data = fetch_from_cj(product_id)
#     if cj_data:
#         s = score_data(cj_data)
#         if s > best_score:
#             best_data = cj_data
#             best_score = s
#             print(f"✅ CJ data accepted — score: {s}/10")

#     # Source 2 — AliExpress API
#     print("\n📡 Trying AliExpress API...")
#     ae_data = fetch_from_aliexpress_api(product_id)
#     if ae_data:
#         s = score_data(ae_data)
#         if s > best_score:
#             best_data = ae_data
#             best_score = s
#             print(f"✅ AliExpress API data accepted — score: {s}/10")

#     # Source 3 — Scraper (always try)
#     print("\n📡 Trying Playwright scraper...")
#     try:
#         scr_data = fetch_from_scraper(url)
#         if scr_data:
#             s = score_data(scr_data)
#             if s > best_score:
#                 best_data = scr_data
#                 best_score = s
#                 print(f"✅ Scraper data accepted — score: {s}/10")
#     except Exception as e:
#         print(f"❌ Scraper failed: {e}")

#     if not best_data:
#         raise Exception("All sources failed — no data available")

#     print(f"\n🏆 Best source: {best_data.get('source')} — score: {best_score}/10")
#     return best_data


# # ─── SAVE TO DB ──────────────────────────────────────

# def scrape_and_save(url):
#     url = clean_url(url)

#     existing = Product.objects.filter(source_url=url).first()
#     if existing:
#         if existing.status == 'failed':
#             existing.delete()
#         else:
#             return existing

#     product = Product.objects.create(
#         source='aliexpress',
#         source_url=url,
#         source_id=extract_product_id(url),
#         status='pending'
#     )

#     try:
#         data = get_product_data(url)

#         product.raw_title = data['title']
#         product.raw_description = data['description']
#         product.price = float(data['price']) if data['price'] else 0
#         product.currency = data.get('currency', 'USD')
#         product.status = 'scraped'
#         product.save()

#         for i, img_url in enumerate(data['images']):
#             ProductImage.objects.create(
#                 product=product,
#                 original_url=img_url,
#                 is_primary=(i == 0),
#                 order=i
#             )

#         for v in data['variants']:
#             for attr_name, attr_val in v.items():
#                 ProductVariant.objects.create(
#                     product=product,
#                     name=f"{attr_name}: {attr_val}",
#                     attributes={attr_name: attr_val}
#                 )

#         return product

#     except Exception as e:
#         product.status = 'failed'
#         product.error_log = str(e)
#         product.save()
#         raise



# import os
# import time
# import random
# import re
# import json
# import requests
# import logging

# from playwright.sync_api import sync_playwright
# from .models import Product, ProductVariant, ProductImage
# from decouple import config

# logger = logging.getLogger(__name__)

# # ─────────────────────────────
# # 🔧 CONFIG
# # ─────────────────────────────

# PROXIES = [
#     # "http://user:pass@ip:port",
# ]

# USER_AGENTS = [
#     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0",
#     "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
# ]


# def get_proxy():
#     return random.choice(PROXIES) if PROXIES else None


# def human_delay(a=2, b=5):
#     time.sleep(random.uniform(a, b))


# # ─────────────────────────────
# # 🧠 UTILS
# # ─────────────────────────────

# def extract_product_id(url):
#     match = re.search(r'/item/(\d+)', url)
#     return match.group(1) if match else ''


# def clean_url(url):
#     pid = extract_product_id(url)
#     return f"https://www.aliexpress.com/item/{pid}.html" if pid else url


# def extract_price(text):
#     nums = re.findall(r'\d+\.?\d*', str(text).replace(',', ''))
#     return float(nums[0]) if nums else 0


# def detect_block(html):
#     html = html.lower()
#     return any(x in html for x in ['captcha', 'robot', 'verify you are human'])


# # ─────────────────────────────
# # 📊 SCORING
# # ─────────────────────────────

# def score_data(data):
#     score = 0

#     if data.get('title') and len(data['title']) > 10:
#         score += 3
#     if data.get('price') and float(data['price']) > 0:
#         score += 3
#     if len(data.get('images', [])) >= 3:
#         score += 2
#     if len(data.get('variants', [])) >= 1:
#         score += 1
#     if data.get('description'):
#         score += 1

#     return score


# def is_valid(data):
#     return score_data(data) >= 6


# # ─────────────────────────────
# # 🔥 CJ API
# # ─────────────────────────────

# def fetch_from_cj(product_id):
#     cj_key = config('CJ_API_KEY', default='')

#     if not cj_key:
#         logger.warning("CJ key missing")
#         return None

#     try:
#         headers = {"CJ-Access-Token": cj_key}
#         payload = {"pid": product_id}

#         res = requests.post(
#             "https://developers.cjdropshipping.com/api2.0/v1/product/query",
#             json=payload,
#             headers=headers,
#             timeout=15
#         )

#         if res.status_code != 200:
#             return None

#         data = res.json().get("data", {})
#         if not data:
#             return None

#         images = data.get("productImage", "").split(",")
#         images = [i.strip() for i in images if i.strip()]

#         variants = []
#         for v in data.get("variants", []):
#             key = v.get("variantKey")
#             if key:
#                 variants.append({"Variant": key})

#         result = {
#             "title": data.get("productName", ""),
#             "price": float(data.get("sellPrice", 0)),
#             "currency": "USD",
#             "images": images[:8],
#             "description": data.get("description", ""),
#             "variants": variants,
#             "source": "cj"
#         }

#         logger.info(f"CJ score: {score_data(result)}")
#         return result

#     except Exception as e:
#         logger.error(f"CJ error: {e}")
#         return None


# # ─────────────────────────────
# # 🔥 ALIEXPRESS API (placeholder)
# # ─────────────────────────────

# def fetch_from_aliexpress_api(product_id):
#     return None


# # ─────────────────────────────
# # 🔥 SCRAPER (PROXY + RETRY)
# # ─────────────────────────────

# def fetch_from_scraper(url):

#     for attempt in range(3):
#         proxy = get_proxy()
#         logger.info(f"Scraper attempt {attempt+1}")

#         try:
#             with sync_playwright() as p:

#                 browser = p.chromium.launch(
#                     headless=False,
#                     proxy={"server": proxy} if proxy else None,
#                     args=['--no-sandbox', '--disable-blink-features=AutomationControlled']
#                 )

#                 context = browser.new_context(
#                     user_agent=random.choice(USER_AGENTS),
#                     viewport={'width': 1280, 'height': 800},
#                     locale='en-US'
#                 )

#                 page = context.new_page()

#                 page.add_init_script("""
#                     Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
#                 """)

#                 page.goto(clean_url(url) + "?currency=USD", timeout=30000)
#                 human_delay()

#                 html = page.content()

#                 if detect_block(html):
#                     raise Exception("CAPTCHA detected")

#                 # TITLE
#                 title = page.eval_on_selector(
#                     'meta[property="og:title"]',
#                     "el => el ? el.content : ''"
#                 ) or ''

#                 # PRICE
#                 price = 0
#                 script = page.query_selector('script[type="application/ld+json"]')
#                 if script:
#                     try:
#                         data = json.loads(script.inner_text())
#                         price = float(data.get('offers', {}).get('price', 0))
#                     except:
#                         pass

#                 if price == 0:
#                     el = page.query_selector('[class*="price"]')
#                     if el:
#                         price = extract_price(el.inner_text())

#                 # IMAGES
#                 images = page.eval_on_selector_all(
#                     'img[src*="alicdn"]',
#                     "els => els.map(e => e.src)"
#                 )

#                 # VARIANTS
#                 variants = []
#                 for el in page.query_selector_all('[data-sku-col]'):
#                     alt = el.get_attribute('alt')
#                     if alt:
#                         variants.append({'Color': alt})

#                 browser.close()

#                 result = {
#                     "title": title,
#                     "price": price,
#                     "images": images[:8],
#                     "description": "",
#                     "variants": variants,
#                     "source": "scraper"
#                 }

#                 return result

#         except Exception as e:
#             logger.error(f"Scraper failed: {e}")
#             time.sleep(3)

#     return None


# # ─────────────────────────────
# # 🧠 UNIFIED ENGINE
# # ─────────────────────────────

# def get_product_data(url):

#     product_id = extract_product_id(url)

#     best_data = None
#     best_score = 0

#     # CJ
#     cj = fetch_from_cj(product_id)
#     if cj:
#         s = score_data(cj)
#         if s > best_score:
#             best_data = cj
#             best_score = s

#     # AE API
#     ae = fetch_from_aliexpress_api(product_id)
#     if ae:
#         s = score_data(ae)
#         if s > best_score:
#             best_data = ae
#             best_score = s

#     # Scraper
#     scr = fetch_from_scraper(url)
#     if scr:
#         s = score_data(scr)
#         if s > best_score:
#             best_data = scr
#             best_score = s

#     if not best_data:
#         raise Exception("All sources failed")

#     logger.info(f"Best source: {best_data['source']} score={best_score}")

#     return best_data


# # ─────────────────────────────
# # 💾 SAVE
# # ─────────────────────────────

# def scrape_and_save(url):

#     existing = Product.objects.filter(source_url=url).first()
#     if existing:
#         return existing

#     product = Product.objects.create(
#         source="aliexpress",
#         source_url=url,
#         source_id=extract_product_id(url),
#         status="pending"
#     )

#     try:
#         data = get_product_data(url)

#         product.raw_title = data["title"]
#         product.price = data["price"]
#         product.raw_description = data["description"]
#         product.status = "scraped"
#         product.save()

#         for i, img in enumerate(data["images"]):
#             ProductImage.objects.create(
#                 product=product,
#                 original_url=img,
#                 order=i,
#                 is_primary=(i == 0)
#             )

#         for v in data["variants"]:
#             for k, val in v.items():
#                 ProductVariant.objects.create(
#                     product=product,
#                     name=f"{k}: {val}",
#                     attributes={k: val}
#                 )

#         return product

#     except Exception as e:
#         product.status = "failed"
#         product.error_log = str(e)
#         product.save()
#         raise



import time
import random
import re
import json
import requests
import logging

from playwright.sync_api import sync_playwright
from .models import Product, ProductVariant, ProductImage
from decouple import config

logger = logging.getLogger(__name__)

# ─────────────────────────────
# UTILS
# ─────────────────────────────

def extract_product_id(url):
    match = re.search(r'/item/(\d+)', url)
    return match.group(1) if match else ''


def clean_url(url):
    pid = extract_product_id(url)
    return f"https://www.aliexpress.com/item/{pid}.html" if pid else url


def extract_price(text):
    nums = re.findall(r'\d+\.?\d*', str(text).replace(',', ''))
    return float(nums[0]) if nums else 0


def detect_block(html):
    html = html.lower()
    return any(x in html for x in ['captcha', 'robot', 'verify you are human'])


# ─────────────────────────────
# SCORING + VALIDATION
# ─────────────────────────────

def score_data(data):
    score = 0

    if data.get('title') and len(data['title']) > 10:
        score += 3
    if data.get('price') and float(data['price']) > 0:
        score += 3
    if len(data.get('images', [])) >= 3:
        score += 2
    if len(data.get('variants', [])) >= 1:
        score += 1
    if data.get('description'):
        score += 1
    return score


def is_valid(data):
    """
    Relaxed validation - accept products with minimum data
    """
    score = score_data(data)
    # Lower threshold from 6 to 4
    return score >= 4


def is_strict_valid(data):
    """
    More lenient strict validation - accept if we have basic data
    """
    # Accept if we have title OR (price + images)
    has_title = data.get("title") and len(data.get("title", "")) > 3
    has_price = float(data.get("price", 0)) > 0
    has_images = len(data.get("images", [])) >= 1
    
    # Must have at least title OR (price + one image)
    if has_title and has_price:
        return True
    if has_title and has_images:
        return True
    if has_price and has_images:
        return True
    
    return False


# ─────────────────────────────
# CJ API
# ─────────────────────────────

def fetch_from_cj(product_id):
    cj_key = config('CJ_API_KEY', default='')
    if not cj_key:
        logger.warning("CJ key missing")
        return None
    try:
        headers = {"CJ-Access-Token": cj_key}
        payload = {"pid": product_id}
        logger.info(f"CJ API: querying product {product_id}")
        
        res = requests.post(
            "https://developers.cjdropshipping.com/api2.0/v1/product/query",
            json=payload,
            headers=headers,
            timeout=15
        )

        logger.info(f"CJ API response status: {res.status_code}")
        
        if res.status_code != 200:
            logger.warning(f"CJ API returned {res.status_code}: {res.text[:200]}")
            return None

        data = res.json()
        logger.info(f"CJ API response: {data}")
        
        product_data = data.get("data", {})
        if not product_data:
            logger.warning("CJ API returned empty data")
            return None

        images = product_data.get("productImage", "").split(",")
        images = [i.strip() for i in images if i.strip()]

        variants = []
        for v in product_data.get("variants", []):
            key = v.get("variantKey")
            if key:
                variants.append({"Variant": key})

        result = {
            "title": product_data.get("productName", ""),
            "price": float(product_data.get("sellPrice", 0)),
            "images": images[:8],
            "description": product_data.get("description", ""),
            "variants": variants,
            "source": "cj"
        }
        
        logger.info(f"CJ result: title={result['title'][:30]}..., price={result['price']}, images={len(result['images'])}")

        return result

    except Exception as e:
        logger.error(f"CJ error: {e}")
        return None


# ─────────────────────────────
# SCRAPER (FIXED - ANTI-DETECTION + BETTER SELECTORS)
# ─────────────────────────────

def fetch_from_scraper(url):
    """
    Fixed scraper with proper anti-detection and working selectors
    """
    for attempt in range(3):
        try:
            with sync_playwright() as p:
                # Launch with stealth options
                browser = p.chromium.launch(
                    headless=False,
                    args=[
                        '--no-sandbox',
                        '--disable-blink-features=AutomationControlled',
                        '--disable-dev-shm-usage',
                        '--disable-accelerated-2d-canvas',
                        '--no-first-run',
                        '--no-zygote',
                        '--disable-gpu',
                    ]
                )

                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-US',
                    timezone_id='America/New_York',
                    extra_http_headers={
                        'Accept-Language': 'en-US,en;q=0.9',
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    }
                )

                page = context.new_page()

                # Anti-detection scripts
                page.add_init_script("""
                    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                    Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                    Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
                    window.chrome = {runtime: {}};
                    const originalQuery = window.navigator.permissions.query;
                    window.navigator.permissions.query = (parameters) => (
                        parameters.name === 'notifications' ?
                            Promise.resolve({ state: Notification.permission }) :
                            originalQuery(parameters)
                    );
                """)

                # Navigate with better wait strategy
                goto_url = clean_url(url) + "?currency=USD"
                logger.info(f"Scraping: {goto_url}")
                
                response = page.goto(goto_url, wait_until='networkidle', timeout=45000)
                
                if response and response.status >= 400:
                    logger.warning(f"HTTP {response.status} - retrying")
                    continue

                # Wait for product to load
                page.wait_for_timeout(5000)
                
                # Check for block
                html = page.content()
                html_lower = html.lower()
                if any(x in html_lower for x in ['captcha', 'robot', 'verify you are human', 'access denied']):
                    logger.warning("CAPTCHA/Block detected - saving HTML for debug")
                    # Save the HTML to a file for inspection
                    debug_path = f"aliexpress_captcha_debug_{int(time.time())}.html"
                    try:
                        with open(debug_path, "w", encoding="utf-8") as f:
                            f.write(html)
                        logger.warning(f"Blocked HTML saved to {debug_path}")
                    except Exception as e:
                        logger.error(f"Failed to save debug HTML: {e}")
                    continue

                # TITLE - Multiple selectors for reliability
                title = ""
                title_selectors = [
                    'h1[class*="product-title"]',
                    'h1[class*="title"]',
                    '[class*="productTitle"]',
                    '.product-title',
                    '#productTitle',
                    'h1',
                ]
                
                for sel in title_selectors:
                    try:
                        el = page.query_selector(sel)
                        if el:
                            txt = el.inner_text().strip()
                            if txt and len(txt) > 5 and txt.lower() != 'aliexpress':
                                title = txt
                                logger.info(f"Title found via: {sel}")
                                break
                    except:
                        continue
                
                # Fallback: try meta tags
                if not title or title.lower() == 'aliexpress':
                    try:
                        og_title = page.eval_on_selector(
                            'meta[property="og:title"]',
                            "el => el ? el.content : ''"
                        )
                        if og_title and len(og_title) > 5:
                            title = og_title.replace(' - AliExpress', '').strip()
                    except:
                        pass

                # PRICE - Multiple strategies
                price = 0
                price_selectors = [
                    '.price-value',
                    '.price--final',
                    '[data-price*="price"]',
                    '.product-price-value',
                    '#price',
                    '[class*="price"]',
                ]
                
                for sel in price_selectors:
                    try:
                        el = page.query_selector(sel)
                        if el:
                            txt = el.inner_text().strip()
                            p = extract_price(txt)
                            if p > 0:
                                price = p
                                logger.info(f"Price found via: {sel} = {price}")
                                break
                    except:
                        continue
                
                # Try JSON-LD as fallback
                if price == 0:
                    try:
                        script = page.query_selector('script[type="application/ld+json"]')
                        if script:
                            data = json.loads(script.inner_text())
                            if isinstance(data, dict):
                                offers = data.get('offers', {})
                                price = float(offers.get('price', 0) or 0)
                            elif isinstance(data, list):
                                for item in data:
                                    if item.get('@type') == 'Product':
                                        offers = item.get('offers', {})
                                        price = float(offers.get('price', 0) or 0)
                                        break
                    except Exception as e:
                        logger.debug(f"JSON-LD parse failed: {e}")

                # IMAGES - Better filtering
                images = []
                try:
                    all_imgs = page.query_selector_all('img')
                    for img in all_imgs:
                        src = img.get_attribute('src') or ''
                        # Filter for product images
                        if ('alicdn' in src or 'aliimg' in src) and not any(x in src for x in ['_50x50', '_60x60', '20x20', '30x30', '.gif', 'logo', 'icon']):
                            if src not in images:
                                images.append(src)
                except Exception as e:
                    logger.debug(f"Image extraction error: {e}")

                # VARIANTS
                variants = []
                try:
                    # Look for size/color options
                    for prop in page.query_selector_all('[class*="sku-property"]'):
                        try:
                            name_el = prop.query_selector('[class*="sku-property-title"]')
                            if name_el:
                                attr_name = name_el.inner_text().strip()
                                for val_el in prop.query_selector_all('[class*="sku-property-item"]'):
                                    val = val_el.get_attribute('title') or val_el.inner_text().strip()
                                    if val and len(val) < 40:
                                        variants.append({attr_name: val})
                        except:
                            continue
                except Exception as e:
                    logger.debug(f"Variant extraction error: {e}")

                browser.close()

                result = {
                    "title": title,
                    "price": price,
                    "images": images[:8],
                    "description": "",
                    "variants": variants,
                    "source": "scraper"
                }
                
                logger.info(f"Scraped: title={title[:30]}..., price={price}, images={len(images)}")
                return result

        except Exception as e:
            logger.error(f"Scraper attempt {attempt+1} failed: {e}")
            time.sleep(3)

    return None


# ─────────────────────────────
# ENGINE
# ─────────────────────────────

def get_product_data(url):
    """
    Try CJ API first (most reliable), then fallback to scraper
    """
    product_id = extract_product_id(url)
    logger.info(f"=== Starting scrape for: {url} ===")

    best_data = None
    best_score = 0

    # CJ API - Try first (most reliable when it works)
    logger.info(">>> Trying CJ API...")
    cj = fetch_from_cj(product_id)
    if cj:
        s = score_data(cj)
        logger.info(f"CJ returned: score={s}, title={cj.get('title','')[:30]}...")
        if s > best_score:
            best_data = cj
            best_score = s
            logger.info(f"CJ data accepted (score: {s})")

    # Scraper - Fallback
    if not best_data or best_score < 6:
        logger.info(">>> Trying scraper...")
        try:
            scr = fetch_from_scraper(url)
            if scr:
                s = score_data(scr)
                logger.info(f"Scraper returned: score={s}, title={scr.get('title','')[:30]}...")
                if s > best_score:
                    best_data = scr
                    best_score = s
                    logger.info(f"Scraper data accepted (score: {s})")
        except Exception as e:
            logger.error(f"Scraper failed: {e}")

    if not best_data:
        raise Exception("All sources failed - no data available")

    logger.info(f"=== Best source: {best_data['source']} (score: {best_score}) ===")
    return best_data


# ─────────────────────────────
# SAVE
# ─────────────────────────────

def scrape_and_save(url):
    url = clean_url(url)
    logger.info(f" scrape_and_save: {url}")

    existing = Product.objects.filter(source_url=url).first()
    if existing:
        logger.info(f"Found existing product: {existing.id} ({existing.status})")
        if existing.status == 'failed':
            existing.delete()
            logger.info("Deleted failed product, will retry")
        else:
            return existing

    product = Product.objects.create(
        source="aliexpress",
        source_url=url,
        source_id=extract_product_id(url),
        status="pending"
    )
    logger.info(f"Created product record: {product.id}")

    try:
        data = get_product_data(url)
        
        logger.info(f"Data before validation: title='{data.get('title','')[:50]}', price={data.get('price')}, images={len(data.get('images',[]))}")

        # VALIDATION - More lenient
        if not is_valid(data):
            raise Exception(f"Invalid data - score too low: {score_data(data)}")
        
        if not is_strict_valid(data):
            logger.warning(f"Strict validation failed but continuing: title={bool(data.get('title'))}, price={data.get('price')}, images={len(data.get('images',[]))}")

        product.raw_title = data["title"]
        product.price = data["price"]
        product.raw_description = data.get("description", "")
        product.status = "scraped"
        product.save()
        
        logger.info(f"Saved product: id={product.id}, title={data['title'][:30]}...")

        for i, img in enumerate(data["images"]):
            ProductImage.objects.create(
                product=product,
                original_url=img,
                order=i,
                is_primary=(i == 0)
            )
        logger.info(f"Saved {len(data['images'])} images")

        for v in data["variants"]:
            for k, val in v.items():
                ProductVariant.objects.create(
                    product=product,
                    name=f"{k}: {val}",
                    attributes={k: val}
                )
        logger.info(f"Saved {len(data['variants'])} variants")

        return product

    except Exception as e:
        product.status = "failed"
        product.error_log = str(e)
        product.save()
        logger.error(f"Product failed: {e}")
        raise

    #             python manage.py runserver