pip install -r requirements.txt
# add 'products' to INSTALLED_APPS in settings.py

python manage.py makemigrations products
python manage.py migrate
python manage.py createsuperuser
# follow prompts (email/name/password)
python manage.py runserver
# visit http://127.0.0.1:8000/admin and login with superuser


web_scrapping\amazon_scraper\src>python manage.py scrape_amazon_products


for ebay data
python manage.py scrape_ebay "https://www.ebay.com/itm/311796890310"
python manage.py scrape_ebay "https://www.ebay.com/itm/356732249660"
python manage.py scrape_ebay "https://www.ebay.com/itm/356717787142"