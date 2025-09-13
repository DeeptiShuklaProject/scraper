from django.core.management.base import BaseCommand
from products.models import Product, ProductImage

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time


def scrape_ebay_product(url, stdout=None):
    """Scrape a single eBay product page using Selenium"""

    # Setup Chrome options (headless)
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    driver.get(url)

    time.sleep(3)  # can replace with WebDriverWait for better reliability

    # ---- SCRAPING ----
    def safe_find(selector):
        try:
            return driver.find_element(By.CSS_SELECTOR, selector).text.strip()
        except:
            return None

    title = safe_find("h1.x-item-title__mainTitle")
    price_text = safe_find("div.x-price-primary")
    try:
        price = float("".join(ch for ch in price_text if ch.isdigit() or ch == ".")) if price_text else None
    except:
        price = None
    condition = safe_find("div.d-item-condition span")
    seller = safe_find("div.x-sellercard-atf__info__about-seller a")
    availability = safe_find("span.d-quantity__availability")

    # Main image
    try:
        main_img = driver.find_element(By.CSS_SELECTOR, "div.ux-image-carousel-item.active img").get_attribute("src")
    except:
        main_img = None

    # Gallery images
    images = []
    try:
        img_elements = driver.find_elements(By.CSS_SELECTOR, "div.ux-image-carousel-item img")
        for img in img_elements:
            img_url = img.get_attribute("src")
            if img_url and img_url not in images:
                if "s-l64" in img_url:
                    img_url = img_url.replace("s-l64", "s-l1600")
                images.append(img_url)
    except:
        pass

    driver.quit()

    # ---- SAVE TO DB ----
    try:
        product = Product.objects.create(
            title=title or "No Title",
            price=price,
            price_text=price_text,
            url=url,
            image=main_img,
            availability=availability,
            brand=seller,
            source="ebay"
        )
        if stdout:
            stdout.write(f"✅ Product saved with ID: {product.id}")
    except Exception as e:
        if stdout:
            stdout.write(f"❌ Failed to save product: {e}")
        return None

    # Save gallery images
    for img_url in images:
        try:
            img_obj = ProductImage.objects.create(product=product, image_url=img_url)
            if stdout:
                stdout.write(f"   ➤ Image saved with ID: {img_obj.id}")
        except Exception as e:
            if stdout:
                stdout.write(f"   ⚠️ Failed to save image {img_url}: {e}")

    return product


class Command(BaseCommand):
    help = "Scrape an eBay product page and save to DB"

    def add_arguments(self, parser):
        parser.add_argument("url", type=str, help="eBay product URL")

    def handle(self, *args, **kwargs):
        url = kwargs["url"]
        self.stdout.write(f"🔍 Scraping {url} ...")

        product = scrape_ebay_product(url, stdout=self.stdout)

        if product:
            self.stdout.write(self.style.SUCCESS(f"🎉 Successfully saved: {product.title}"))
        else:
            self.stdout.write(self.style.ERROR("❌ Failed to scrape product"))











# from django.core.management.base import BaseCommand
# from products.models import Product, ProductImage

# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.options import Options
# from webdriver_manager.chrome import ChromeDriverManager
# import time


# def scrape_ebay_product(url):
#     """Scrape a single eBay product page using Selenium"""

#     # Setup Chrome options (headless browser)
#     chrome_options = Options()
#     chrome_options.add_argument("--headless=new")  # run without opening browser
#     chrome_options.add_argument("--disable-gpu")
#     chrome_options.add_argument("--no-sandbox")

#     driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
#     driver.get(url)

#     time.sleep(3)  # wait for page to load (can use WebDriverWait instead)

#     # ---- SCRAPING ----
#     # Title
#     try:
#         title = driver.find_element(By.CSS_SELECTOR, "h1.x-item-title__mainTitle").text.strip()
#     except:
#         title = None

#     # Price
#     try:
#         price_text = driver.find_element(By.CSS_SELECTOR, "div.x-price-primary").text.strip()
#         price = "".join(ch for ch in price_text if (ch.isdigit() or ch == ".")) or None
#         price = float(price) if price else None
#     except:
#         price_text, price = None, None

#     # Condition
#     try:
#         condition = driver.find_element(By.CSS_SELECTOR, "div.d-item-condition span").text.strip()
#     except:
#         condition = None

#     # Seller name
#     try:
#         seller = driver.find_element(By.CSS_SELECTOR, "div.x-sellercard-atf__info__about-seller a").text.strip()
#     except:
#         seller = None

#     # Availability
#     try:
#         availability = driver.find_element(By.CSS_SELECTOR, "span.d-quantity__availability").text.strip()
#     except:
#         availability = None

#     # Main image
#     try:
#         main_img = driver.find_element(By.CSS_SELECTOR, "div.ux-image-carousel-item.active img").get_attribute("src")
#     except:
#         main_img = None

#     # ✅ Gallery images (all thumbnails & big images)
#     images = []
#     try:
#         img_elements = driver.find_elements(By.CSS_SELECTOR, "div.ux-image-carousel-item img")
#         for img in img_elements:
#             img_url = img.get_attribute("src")
#             if img_url and img_url not in images:
#                 # sometimes eBay shows thumbnail like ...s-l64.jpg -> we can replace with ...s-l1600.jpg for HD
#                 if "s-l64" in img_url:
#                     img_url = img_url.replace("s-l64", "s-l1600")
#                 images.append(img_url)
#     except:
#         pass

#     driver.quit()

#     # ---- SAVE TO DB ----
#     product = Product.objects.create(
#         title=title,
#         price=price,
#         price_text=price_text,
#         url=url,
#         image=main_img,
#         availability=availability,
#         brand=seller,       # storing seller as "brand"
#         source="ebay"
#     )

#     # ✅ Save gallery images
#     for img_url in images:
#         ProductImage.objects.create(product=product, image_url=img_url)

#     return product


# class Command(BaseCommand):
#     help = "Scrape an eBay product page and save to DB"

#     def add_arguments(self, parser):
#         parser.add_argument("url", type=str, help="eBay product URL")

#     def handle(self, *args, **kwargs):
#         url = kwargs["url"]
#         self.stdout.write(self.style.NOTICE(f"Scraping {url} ..."))

#         product = scrape_ebay_product(url)

#         if product:
#             self.stdout.write(self.style.SUCCESS(f"Saved product: {product.title}"))
#         else:
#             self.stdout.write(self.style.ERROR("Failed to scrape product"))







































# from django.core.management.base import BaseCommand
# from products.models import Product, ProductImage

# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.options import Options
# from webdriver_manager.chrome import ChromeDriverManager
# import time


# def scrape_ebay_product(url):
#     """Scrape a single eBay product page using Selenium"""

#     # Setup Chrome options (headless browser)
#     chrome_options = Options()
#     chrome_options.add_argument("--headless=new")  # run without opening browser
#     chrome_options.add_argument("--disable-gpu")
#     chrome_options.add_argument("--no-sandbox")

#     driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
#     driver.get(url)

#     time.sleep(3)  # wait for page to load (you can use WebDriverWait for better handling)

#     # ---- SCRAPING ----
#     # Title
#     try:
#         title = driver.find_element(By.CSS_SELECTOR, "h1.x-item-title__mainTitle").text.strip()
#     except:
#         title = None

#     # Price
#     try:
#         price_text = driver.find_element(By.CSS_SELECTOR, "div.x-price-primary").text.strip()
#         price = "".join(ch for ch in price_text if (ch.isdigit() or ch == ".")) or None
#         price = float(price) if price else None
#     except:
#         price_text, price = None, None

#     # Condition
#     try:
#         condition = driver.find_element(By.CSS_SELECTOR, "div.d-item-condition span").text.strip()
#     except:
#         condition = None

#     # Seller name
#     try:
#         seller = driver.find_element(By.CSS_SELECTOR, "div.x-sellercard-atf__info__about-seller a").text.strip()
#     except:
#         seller = None

#     # Availability
#     try:
#         availability = driver.find_element(By.CSS_SELECTOR, "span.d-quantity__availability").text.strip()
#     except:
#         availability = None

#     # Main image
#     try:
#         main_img = driver.find_element(By.CSS_SELECTOR, "div.ux-image-carousel-item.active img").get_attribute("src")
#     except:
#         main_img = None

#     # All images
#     images = []
#     try:
#         img_elements = driver.find_elements(By.CSS_SELECTOR, "div.ux-image-carousel-item img")
#         for img in img_elements:
#             img_url = img.get_attribute("src")
#             if img_url and img_url not in images:
#                 images.append(img_url)
#     except:
#         pass

#     driver.quit()

#     # ---- SAVE TO DB ----
#     product = Product.objects.create(
#         title=title,
#         price=price,
#         price_text=price_text,
#         url=url,
#         image=main_img,
#         availability=availability,
#         brand=seller,       # storing seller as "brand" field
#         source="ebay"
#     )

#     for img_url in images:
#         ProductImage.objects.create(product=product, image_url=img_url)

#     return product


# class Command(BaseCommand):
#     help = "Scrape an eBay product page and save to DB"

#     def add_arguments(self, parser):
#         parser.add_argument("url", type=str, help="eBay product URL")

#     def handle(self, *args, **kwargs):
#         url = kwargs["url"]
#         self.stdout.write(self.style.NOTICE(f"Scraping {url} ..."))

#         product = scrape_ebay_product(url)

#         if product:
#             self.stdout.write(self.style.SUCCESS(f"Saved product: {product.title}"))
#         else:
#             self.stdout.write(self.style.ERROR("Failed to scrape product"))
