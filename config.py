import os
from dotenv import load_dotenv

load_dotenv()
SECRET_KEY = os.environ["SECRET_KEY"]
GOOGLE_CLIENT_ID = os.environ["GOOGLE_CLIENT_ID"]
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "credentials/token.json")
PRODUCTION = os.getenv("PRODUCTION") == "1"

# Render par secret file /etc/secrets/ mein milti hai; env galat ho to bhi wahi use karein
if not os.path.isfile(TOKEN_FILE) and os.path.isfile("/etc/secrets/token.json"):
    TOKEN_FILE = "/etc/secrets/token.json"
if not os.path.isfile(TOKEN_FILE):
    print(f"WARNING: token file nahi mili: {TOKEN_FILE}. get_token.py chalayein / Render Secret Files check karein.")
