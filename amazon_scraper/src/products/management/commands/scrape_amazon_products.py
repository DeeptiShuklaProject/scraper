# D:\web_scrapping\amazon_scraper\src\products\management\commands\scrape_amazon_products.py

from django.core.management.base import BaseCommand
from products.models import Product, ProductImage
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time, re


def clean_price(price_text):
    if not price_text:
        return None
    try:
        clean = re.sub(r"[^\d.]", "", price_text)
        return float(clean) if clean else None
    except:
        return None


class Command(BaseCommand):
    help = "Scrape all Amazon products from Excel file"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            required=True,
            help="Path to Excel file with product URLs"
        )
        parser.add_argument(
            "--headless",
            action="store_true",
            default=False,
            help="Run Chrome in headless mode"
        )

    def handle(self, *args, **kwargs):
        file_path = kwargs["file"]
        headless = kwargs["headless"]

        df = pd.read_excel(file_path)
        urls = df.iloc[:, 13].dropna().tolist()
        urls = [u for u in urls if isinstance(u, str) and "amazon" in u.lower()]

        self.stdout.write(self.style.SUCCESS(f"✅ Found {len(urls)} Amazon URLs."))

        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

        for idx, url in enumerate(urls, start=1):
            self.stdout.write(self.style.SUCCESS(f"[{idx}/{len(urls)}] Scraping: {url}"))
            driver.get(url)
            time.sleep(2)

            def safe_get(by, value, attr="text"):
                try:
                    elem = driver.find_element(by, value)
                    return elem.get_attribute(attr).strip() if attr != "text" else elem.text.strip()
                except:
                    return None

            asin = None
            try:
                asin = url.split("/dp/")[1].split("/")[0]
            except:
                pass

            title = safe_get(By.ID, "productTitle")
            price_text = safe_get(By.CLASS_NAME, "a-price-whole")
            price = clean_price(price_text)
            rating_text = safe_get(By.CLASS_NAME, "a-icon-alt")
            rating = float(rating_text.split()[0]) if rating_text else None
            reviews_text = safe_get(By.ID, "acrCustomerReviewText")
            reviews = int(re.sub(r"[^\d]", "", reviews_text)) if reviews_text else None
            image = safe_get(By.ID, "landingImage", attr="src")
            availability = safe_get(By.ID, "availability")
            brand = safe_get(By.ID, "bylineInfo")
            category = safe_get(By.CLASS_NAME, "a-breadcrumb")
            description = safe_get(By.ID, "feature-bullets")

            gallery_images = []
            try:
                thumbs = driver.find_elements(By.CSS_SELECTOR, "#altImages img")
                for t in thumbs:
                    src = t.get_attribute("src")
                    if src:
                        gallery_images.append(src.replace("._SS40_", ""))
            except:
                pass

            # --- Save product safely even if duplicates exist ---
            defaults = dict(
                title=title,
                price=price,
                price_text=price_text,
                rating=rating,
                reviews=reviews,
                url=url,
                image=image,
                availability=availability,
                brand=brand,
                category=category,
                description=description,
                source="Amazon",
            )

            existing = Product.objects.filter(asin=asin).first()
            if existing:
                for k, v in defaults.items():
                    setattr(existing, k, v)
                existing.save()
                product = existing
                created = False
            else:
                product = Product.objects.create(asin=asin, **defaults)
                created = True

            if gallery_images:
                ProductImage.objects.filter(product=product).delete()
                for g in gallery_images:
                    ProductImage.objects.create(product=product, image_url=g)

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {'Created' if created else 'Updated'} [Amazon] {title} | Price: {price}"
                )
            )

        driver.quit()







# # D:\web_scrapping\amazon_scraper\src\products\management\commands\scrape_amazon_products.py

# from django.core.management.base import BaseCommand
# from products.models import Product, ProductImage
# import pandas as pd
# from selenium import webdriver
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.common.by import By
# from webdriver_manager.chrome import ChromeDriverManager
# import time, re


# def clean_price(price_text):
#     if not price_text:
#         return None
#     try:
#         clean = re.sub(r"[^\d.]", "", price_text)
#         return float(clean) if clean else None
#     except:
#         return None


# class Command(BaseCommand):
#     help = "Scrape all Amazon products from Excel file"

#     def add_arguments(self, parser):
#         parser.add_argument(
#             "--file",
#             type=str,
#             default=r"D:\web_scrapping\amazon_scraper\data\nishant work file.xlsx",
#             help="Path to Excel file with product URLs"
#         )
#         parser.add_argument(
#             "--headless",
#             action="store_true",
#             default=False,
#             help="Run Chrome in headless mode"
#         )

#     def handle(self, *args, **kwargs):
#         file_path = kwargs["file"]
#         headless = kwargs["headless"]

#         df = pd.read_excel(file_path)
#         urls = df.iloc[:, 13].dropna().tolist()
#         urls = [u for u in urls if isinstance(u, str) and "amazon" in u.lower()]

#         self.stdout.write(self.style.SUCCESS(f"✅ Found {len(urls)} Amazon URLs."))

#         options = webdriver.ChromeOptions()
#         if headless:
#             options.add_argument("--headless=new")
#         driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

#         for idx, url in enumerate(urls, start=1):
#             self.stdout.write(self.style.SUCCESS(f"[{idx}/{len(urls)}] Scraping: {url}"))
#             driver.get(url)
#             time.sleep(2)

#             def safe_get(by, value, attr="text"):
#                 try:
#                     elem = driver.find_element(by, value)
#                     return elem.get_attribute(attr).strip() if attr != "text" else elem.text.strip()
#                 except:
#                     return None

#             asin = None
#             try:
#                 asin = url.split("/dp/")[1].split("/")[0]
#             except:
#                 pass

#             title = safe_get(By.ID, "productTitle")
#             price_text = safe_get(By.CLASS_NAME, "a-price-whole")
#             price = clean_price(price_text)
#             rating_text = safe_get(By.CLASS_NAME, "a-icon-alt")
#             rating = float(rating_text.split()[0]) if rating_text else None
#             reviews_text = safe_get(By.ID, "acrCustomerReviewText")
#             reviews = int(re.sub(r"[^\d]", "", reviews_text)) if reviews_text else None
#             image = safe_get(By.ID, "landingImage", attr="src")
#             availability = safe_get(By.ID, "availability")
#             brand = safe_get(By.ID, "bylineInfo")
#             category = safe_get(By.CLASS_NAME, "a-breadcrumb")
#             description = safe_get(By.ID, "feature-bullets")

#             gallery_images = []
#             try:
#                 thumbs = driver.find_elements(By.CSS_SELECTOR, "#altImages img")
#                 for t in thumbs:
#                     src = t.get_attribute("src")
#                     if src:
#                         gallery_images.append(src.replace("._SS40_", ""))
#             except:
#                 pass

#             product, created = Product.objects.update_or_create(
#                 asin=asin,
#                 defaults=dict(
#                     title=title,
#                     price=price,
#                     price_text=price_text,
#                     rating=rating,
#                     reviews=reviews,
#                     url=url,
#                     image=image,
#                     availability=availability,
#                     brand=brand,
#                     category=category,
#                     description=description,
#                     source="Amazon",  # ✅ set source
#                 ),
#             )

#             if gallery_images:
#                 ProductImage.objects.filter(product=product).delete()
#                 for g in gallery_images:
#                     ProductImage.objects.create(product=product, image_url=g)

#             self.stdout.write(
#                 self.style.SUCCESS(
#                     f"✅ {'Created' if created else 'Updated'} [Amazon] {title} | Price: {price}"
#                 )
#             )

#         driver.quit()
