import os
from dotenv import load_dotenv

load_dotenv()
SECRET_KEY = os.environ["SECRET_KEY"]
GOOGLE_CLIENT_ID = os.environ["GOOGLE_CLIENT_ID"]
TOKEN_FILE = os.getenv("GOOGLE_TOKEN_FILE", "credentials/token.json")
PRODUCTION = os.getenv("PRODUCTION") == "1"
