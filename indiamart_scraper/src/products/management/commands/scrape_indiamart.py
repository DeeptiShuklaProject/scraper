# scrape_indiamart.py
from django.core.management.base import BaseCommand
from products.models import Product, ProductImage

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import time
import re


def _extract_price_from_text(text):
    """Find first ₹... amount in text and convert to float."""
    if not text:
        return None, None
    m = re.search(r'₹\s*[\d,\.]+', text)
    if not m:
        return None, None
    price_text = m.group().strip()
    num = re.sub(r'[^\d.]', '', price_text.replace(',', ''))
    try:
        price = float(num)
    except Exception:
        price = None
    return price_text, price


def scrape_indiamart_product(url, headless=True, wait_seconds=6):
    """
    Scrape a single IndiaMART product page and save to DB.
    """

    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options,
    )

    try:
        driver.get(url)
        wait = WebDriverWait(driver, 10)

        # Wait for page elements
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1, .tn9_gallery, .prod-title")))
        except Exception:
            time.sleep(wait_seconds)

        # ---- Check if page exists ----
        if "Page not found" in driver.title or "Page not found" in driver.page_source:
            print(f"[ERROR] Page not found for URL: {url}")
            return None

        # ---- TITLE ----
        title = None
        for sel in (
            "h1",
            "h1[itemprop='name']",
            ".prod-title",
            ".pdp-title",
            "h1.bo.center-heading.centerHeadHeight",  # new IndiaMART style
        ):
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                title = el.text.strip()
                if title:
                    break
            except Exception:
                pass

        # ---- PRICE ----
        price_text, price = None, None
        price_selectors = [
            ".price", ".pdp-price", ".product-price", ".p-price",
            ".proddetail-price", "span[itemprop='price']", "div.price", ".prodPrice"
        ]
        for sel in price_selectors:
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                pt, p = _extract_price_from_text(el.text)
                if pt:
                    price_text, price = pt, p
                    break
            except Exception:
                pass
        if price is None:
            pt, p = _extract_price_from_text(driver.page_source)
            if pt:
                price_text, price = pt, p

        # ---- ATTRIBUTES ----
        attributes = {}
        try:
            rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
            for r in rows:
                try:
                    cells = r.find_elements(By.TAG_NAME, "td")
                    if len(cells) >= 2:
                        key = cells[0].text.strip().rstrip(":")
                        val = cells[1].text.strip()
                        if key:
                            attributes[key] = val
                except Exception:
                    continue
        except Exception:
            pass
        if not attributes:
            try:
                pairs = driver.find_elements(By.CSS_SELECTOR, ".specs li, .prodSpec li, .product-specs li")
                for li in pairs:
                    text = li.text.strip()
                    if ":" in text:
                        k, v = map(str.strip, text.split(":", 1))
                        attributes[k] = v
            except Exception:
                pass

        # ---- DESCRIPTION ----
        description = None
        for sel in ("#description", ".product-description", ".prod-description", "div[itemprop='description']"):
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                description = el.text.strip()
                if description:
                    break
            except Exception:
                pass
        if not description:
            try:
                meta = driver.find_element(By.CSS_SELECTOR, "meta[name='description']")
                description = meta.get_attribute("content")
            except Exception:
                description = description or None

        # ---- SELLER / BRAND ----
        seller = None
        for sel in (
            ".supplier-name",
            ".company-name",
            ".seller-name",
            ".sellerDetails a",
            "h2.fs15",
        ):
            try:
                el = driver.find_element(By.CSS_SELECTOR, sel)
                seller = el.text.strip()
                if seller:
                    break
            except Exception:
                pass

        # ---- CATEGORY (breadcrumb or fallback) ----
        category = None
        try:
            spans = driver.find_elements(By.CSS_SELECTOR, "ul.breadcrumb li span, nav.breadcrumb span")
            if spans:
                category = spans[-1].text.strip()
        except Exception:
            pass
        if not category:
            category = attributes.get("Category") or "Uncategorized"
            try:
                category = driver.find_element(By.CSS_SELECTOR, "h1#cat-nm").text.strip()
            except Exception:
                pass

        # ---- IMAGES (main + gallery) ----
        images = []
        seen = set()
        image_selectors = [
            "div.tn9_card img",
            "div.tn9_gallery img",
            "img[alt*='Gallery']",
            "ul.gallery img",
            "div.product-images img",
            "img"
        ]
        for sel in image_selectors:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                for img in els:
                    src = img.get_attribute("src") or img.get_attribute("data-src") or img.get_attribute("data-lazy")
                    if not src:
                        continue
                    src = src.replace("-100x100", "-1000x1000").replace("100x100", "1000x1000")
                    if src not in seen:
                        seen.add(src)
                        images.append(src)
                if images:
                    break
            except Exception:
                pass
        if not images:
            try:
                og = driver.find_element(By.CSS_SELECTOR, "meta[property='og:image']").get_attribute("content")
                if og:
                    images.append(og)
            except Exception:
                pass

        main_img = images[0] if images else None
        gallery_imgs = images[1:] if len(images) > 1 else []

        # ---- PRODUCT ID from URL ----
        asin = None
        m = re.search(r'-(\d+)\.html', url)
        if m:
            asin = m.group(1)

        if not description and attributes:
            description = "\n".join(f"{k}: {v}" for k, v in attributes.items())

        defaults = {
            "title": title,
            "price": price,
            "price_text": price_text,
            "url": url,
            "image": main_img,
            "availability": attributes.get("Availability") or None,
            "brand": attributes.get("Brand") or attributes.get("Manufacturer") or seller,
            "category": category,
            "description": description,
            "source": "indiamart",
        }

        if asin:
            product, created = Product.objects.update_or_create(asin=asin, defaults=defaults)
        else:
            try:
                product = Product.objects.get(url=url)
                for k, v in defaults.items():
                    setattr(product, k, v)
                product.save()
            except Product.DoesNotExist:
                product = Product.objects.create(**defaults)

        # Remove old gallery images to avoid duplicates
        ProductImage.objects.filter(product=product).exclude(image_url=main_img).delete()
        # Save new gallery images
        for img_url in gallery_imgs:
            if img_url:
                ProductImage.objects.get_or_create(product=product, image_url=img_url)

        # Log missing fields
        if not title or not price or not seller:
            print(f"[WARNING] Missing details: Title={title}, Price={price}, Brand={seller}")

        return product

    finally:
        try:
            driver.quit()
        except Exception:
            pass


class Command(BaseCommand):
    help = "Scrape an IndiaMART product page and save to DB"

    def add_arguments(self, parser):
        parser.add_argument("url", type=str, help="IndiaMART product URL")
        parser.add_argument("--no-headless", action="store_true", help="Run browser visible (not headless)")

    def handle(self, *args, **kwargs):
        url = kwargs["url"]
        headless = not kwargs.get("no_headless", False)
        self.stdout.write(self.style.NOTICE(f"Scraping {url} ... (headless={headless})"))
        product = scrape_indiamart_product(url, headless=headless)
        if product:
            self.stdout.write(self.style.SUCCESS(f"Saved product: {product.title or product.id}"))
            self.stdout.write(self.style.SUCCESS(f"Brand: {product.brand} | Category: {product.category}"))
            self.stdout.write(self.style.SUCCESS(f"Main Image: {product.image}"))
            self.stdout.write(self.style.SUCCESS(f"Gallery Images: {product.images.count()}"))
        else:
            self.stdout.write(self.style.ERROR("Failed to scrape product"))











# # scrape_indiamart.py
# from django.core.management.base import BaseCommand
# from products.models import Product, ProductImage

# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.options import Options
# from webdriver_manager.chrome import ChromeDriverManager
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC

# import time
# import re


# def _extract_price_from_text(text):
#     """Find first ₹... amount in text and convert to float."""
#     if not text:
#         return None, None
#     m = re.search(r'₹\s*[\d,\.]+', text)
#     if not m:
#         return None, None
#     price_text = m.group().strip()
#     num = re.sub(r'[^\d.]', '', price_text.replace(',', ''))
#     try:
#         price = float(num)
#     except Exception:
#         price = None
#     return price_text, price


# def scrape_indiamart_product(url, headless=True, wait_seconds=6):
#     """
#     Scrape a single IndiaMART product page and save to DB.
#     """

#     chrome_options = Options()
#     if headless:
#         chrome_options.add_argument("--headless=new")
#     chrome_options.add_argument("--disable-gpu")
#     chrome_options.add_argument("--no-sandbox")
#     chrome_options.add_argument("--window-size=1920,1080")

#     driver = webdriver.Chrome(
#         service=Service(ChromeDriverManager().install()),
#         options=chrome_options,
#     )

#     try:
#         driver.get(url)
#         wait = WebDriverWait(driver, 10)

#         try:
#             wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1, .tn9_gallery, .prod-title")))
#         except Exception:
#             time.sleep(wait_seconds)

#         # ---- TITLE ----
#         title = None
#         for sel in (
#             "h1",
#             "h1[itemprop='name']",
#             ".prod-title",
#             ".pdp-title",
#             "h1.bo.center-heading.centerHeadHeight",  # new IndiaMART style
#         ):
#             try:
#                 el = driver.find_element(By.CSS_SELECTOR, sel)
#                 title = el.text.strip()
#                 if title:
#                     break
#             except Exception:
#                 pass

#         # ---- PRICE ----
#         price_text, price = None, None
#         price_selectors = [
#             ".price", ".pdp-price", ".product-price", ".p-price",
#             ".proddetail-price", "span[itemprop='price']", "div.price", ".prodPrice"
#         ]
#         for sel in price_selectors:
#             try:
#                 el = driver.find_element(By.CSS_SELECTOR, sel)
#                 pt, p = _extract_price_from_text(el.text)
#                 if pt:
#                     price_text, price = pt, p
#                     break
#             except Exception:
#                 pass
#         if price is None:
#             pt, p = _extract_price_from_text(driver.page_source)
#             if pt:
#                 price_text, price = pt, p

#         # ---- ATTRIBUTES ----
#         attributes = {}
#         try:
#             rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
#             for r in rows:
#                 try:
#                     cells = r.find_elements(By.TAG_NAME, "td")
#                     if len(cells) >= 2:
#                         key = cells[0].text.strip().rstrip(":")
#                         val = cells[1].text.strip()
#                         if key:
#                             attributes[key] = val
#                 except Exception:
#                     continue
#         except Exception:
#             pass
#         if not attributes:
#             try:
#                 pairs = driver.find_elements(By.CSS_SELECTOR, ".specs li, .prodSpec li, .product-specs li")
#                 for li in pairs:
#                     text = li.text.strip()
#                     if ":" in text:
#                         k, v = map(str.strip, text.split(":", 1))
#                         attributes[k] = v
#             except Exception:
#                 pass

#         # ---- DESCRIPTION ----
#         description = None
#         for sel in ("#description", ".product-description", ".prod-description", "div[itemprop='description']"):
#             try:
#                 el = driver.find_element(By.CSS_SELECTOR, sel)
#                 description = el.text.strip()
#                 if description:
#                     break
#             except Exception:
#                 pass
#         if not description:
#             try:
#                 meta = driver.find_element(By.CSS_SELECTOR, "meta[name='description']")
#                 description = meta.get_attribute("content")
#             except Exception:
#                 description = description or None

#         # ---- SELLER / BRAND ----
#         seller = None
#         for sel in (
#             ".supplier-name",
#             ".company-name",
#             ".seller-name",
#             ".sellerDetails a",
#             "h2.fs15",  # new IndiaMART seller class
#         ):
#             try:
#                 el = driver.find_element(By.CSS_SELECTOR, sel)
#                 seller = el.text.strip()
#                 if seller:
#                     break
#             except Exception:
#                 pass

#         # ---- CATEGORY (breadcrumb or fallback) ----
#         category = None
#         try:
#             # take the last span inside breadcrumb
#             spans = driver.find_elements(By.CSS_SELECTOR, "ul.breadcrumb li span, nav.breadcrumb span")
#             if spans:
#                 category = spans[-1].text.strip()
#         except Exception:
#             pass

#         # fallback to cat-nm if still not found
#         if not category:
#             try:
#                 category = driver.find_element(By.CSS_SELECTOR, "h1#cat-nm").text.strip()
#             except Exception:
#                 category = None



#         # ---- IMAGES ----
#         images = []
#         seen = set()
#         image_selectors = [
#             "div.tn9_card img",
#             "div.tn9_gallery img",
#             "img[alt*='Gallery']",
#             "ul.gallery img",
#             "div.product-images img",
#             "img"
#         ]
#         for sel in image_selectors:
#             try:
#                 els = driver.find_elements(By.CSS_SELECTOR, sel)
#                 for img in els:
#                     src = img.get_attribute("src") or img.get_attribute("data-src") or img.get_attribute("data-lazy")
#                     if not src:
#                         continue
#                     src = src.replace("-100x100", "-1000x1000").replace("100x100", "1000x1000")
#                     if src not in seen:
#                         seen.add(src)
#                         images.append(src)
#                 if images:
#                     break
#             except Exception:
#                 pass
#         if not images:
#             try:
#                 og = driver.find_element(By.CSS_SELECTOR, "meta[property='og:image']").get_attribute("content")
#                 if og:
#                     images.append(og)
#             except Exception:
#                 pass
#         main_img = images[0] if images else None

#         # ---- PRODUCT ID from URL ----
#         asin = None
#         m = re.search(r'-(\d+)\.html', url)
#         if m:
#             asin = m.group(1)

#         if not description and attributes:
#             description = "\n".join(f"{k}: {v}" for k, v in attributes.items())

#         defaults = {
#             "title": title,
#             "price": price,
#             "price_text": price_text,
#             "url": url,
#             "image": main_img,
#             "availability": attributes.get("Availability") or None,
#             "brand": attributes.get("Brand") or attributes.get("Manufacturer") or seller,
#             "category": category,
#             "description": description,
#             "source": "indiamart",
#         }

#         if asin:
#             product, created = Product.objects.update_or_create(asin=asin, defaults=defaults)
#         else:
#             try:
#                 product = Product.objects.get(url=url)
#                 for k, v in defaults.items():
#                     setattr(product, k, v)
#                 product.save()
#             except Product.DoesNotExist:
#                 product = Product.objects.create(**defaults)

#         for img_url in images:
#             if img_url:
#                 ProductImage.objects.get_or_create(product=product, image_url=img_url)

#         return product

#     finally:
#         try:
#             driver.quit()
#         except Exception:
#             pass



# class Command(BaseCommand):
#     help = "Scrape an IndiaMART product page and save to DB"

#     def add_arguments(self, parser):
#         parser.add_argument("url", type=str, help="IndiaMART product URL")
#         parser.add_argument("--no-headless", action="store_true", help="Run browser visible (not headless)")

#     def handle(self, *args, **kwargs):
#         url = kwargs["url"]
#         headless = not kwargs.get("no_headless", False)
#         self.stdout.write(self.style.NOTICE(f"Scraping {url} ... (headless={headless})"))
#         product = scrape_indiamart_product(url, headless=headless)
#         if product:
#             self.stdout.write(self.style.SUCCESS(f"Saved product: {product.title or product.id}"))
#             self.stdout.write(self.style.SUCCESS(f"Brand: {product.brand} | Category: {product.category}"))
#             self.stdout.write(self.style.SUCCESS(f"Images saved: {product.images.count()}"))
#         else:
#             self.stdout.write(self.style.ERROR("Failed to scrape product"))






