from django.core.management.base import BaseCommand
from django.core.management import call_command
import pandas as pd


class Command(BaseCommand):
    help = "Scrape Amazon, eBay, and IndiaMART products from a single Excel file"

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            required=True,
            help="Path to Excel file containing product URLs (column 14 / 'Unnamed: 13')",
        )
        parser.add_argument(
            "--headless",
            action="store_true",
            default=True,
            help="Run browser in headless mode",
        )

    def handle(self, *args, **options):
        file_path = options["file"]
        headless = options["headless"]

        try:
            df = pd.read_excel(file_path)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Failed to read Excel file: {e}"))
            return

        if "Unnamed: 13" not in df.columns:
            self.stdout.write(
                self.style.ERROR("❌ Expected URLs in column 14 ('Unnamed: 13') but not found.")
            )
            return

        urls = df["Unnamed: 13"].dropna().astype(str).tolist()
        self.stdout.write(self.style.SUCCESS(f"✅ Found {len(urls)} URLs in Excel."))

        # --- Handle Amazon first (bulk scrape) ---
        amazon_urls = [u for u in urls if "amazon" in u.lower()]
        if amazon_urls:
            self.stdout.write(self.style.NOTICE(f"=== Scraping {len(amazon_urls)} Amazon URLs ==="))
            # Amazon scraper already loops through Excel file, so just call once
            call_command("scrape_amazon_products", file=file_path, headless=headless)

        # --- Handle eBay one by one ---
        ebay_urls = [u for u in urls if "ebay" in u.lower()]
        for url in ebay_urls:
            self.stdout.write(self.style.NOTICE(f"=== Scraping eBay: {url} ==="))
            call_command("scrape_ebay", url)

        # --- Handle IndiaMART one by one ---
        indiamart_urls = [u for u in urls if "indiamart" in u.lower()]
        for url in indiamart_urls:
            self.stdout.write(self.style.NOTICE(f"=== Scraping IndiaMART: {url} ==="))
            call_command("scrape_indiamart", url)

        self.stdout.write(self.style.SUCCESS("🎉 Scraping finished for all supported sites."))
