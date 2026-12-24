"""Ek baar chalayein: Sheet/Drive ke owner account se login karke token banata hai."""
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "credentials/oauth-desktop.json", ["https://www.googleapis.com/auth/drive.file"])
creds = flow.run_local_server(port=8080, access_type="offline", prompt="consent")
with open("credentials/token.json", "w") as f:
    f.write(creds.to_json())
print("credentials/token.json ban gaya")
