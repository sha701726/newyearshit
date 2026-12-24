import io
from functools import lru_cache

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

import config

SHEET = "New Year Selfie Competition – Participants"
FOLDER = "New Year Selfie Competition – Submitted Selfies"
TAB = "Registrations"
HEADER = ["Registration ID", "Registration Date & Time", "Full Name", "Phone Number", "Email Address",
          "Email Verification Status", "Partner Name", "Consent – Image Processing",
          "Consent – Competition Guidelines", "Selfie Google Drive File ID", "Selfie Google Drive URL",
          "Submission Status", "Submission Date & Time"]


def api(name, version):
    creds = Credentials.from_authorized_user_file(config.TOKEN_FILE)
    return build(name, version, credentials=creds, cache_discovery=False)


def find(name, mime):
    q = f"name='{name}' and mimeType='{mime}' and trashed=false"
    files = api("drive", "v3").files().list(q=q, fields="files(id)").execute()["files"]
    return files[0]["id"] if files else None


@lru_cache(maxsize=1)
def folder_id():
    mime = "application/vnd.google-apps.folder"
    return find(FOLDER, mime) or api("drive", "v3").files().create(
        body={"name": FOLDER, "mimeType": mime}, fields="id").execute()["id"]


@lru_cache(maxsize=1)
def sheet_id():
    found = find(SHEET, "application/vnd.google-apps.spreadsheet")
    sheets = api("sheets", "v4").spreadsheets()
    if not found:
        found = sheets.create(body={"properties": {"title": SHEET},
                                    "sheets": [{"properties": {"title": TAB}}]}).execute()["spreadsheetId"]
    if not sheets.values().get(spreadsheetId=found, range=f"{TAB}!A1").execute().get("values"):
        write(1, HEADER, found)
    return found


def write(number, row, sid=None):
    # RAW: user input formula ki tarah execute nahi hoga
    api("sheets", "v4").spreadsheets().values().update(
        spreadsheetId=sid or sheet_id(), range=f"{TAB}!A{number}",
        valueInputOption="RAW", body={"values": [row]}).execute()


def rows():
    data = api("sheets", "v4").spreadsheets().values().get(
        spreadsheetId=sheet_id(), range=f"{TAB}!A:M").execute().get("values", [])
    return [(n, r + [""] * (13 - len(r))) for n, r in enumerate(data, 1) if n > 1]


def append(row):
    api("sheets", "v4").spreadsheets().values().append(
        spreadsheetId=sheet_id(), range=f"{TAB}!A:M", valueInputOption="RAW",
        insertDataOption="INSERT_ROWS", body={"values": [row]}).execute()


def upload_selfie(reg_id, filename, jpeg):
    """Retry par duplicate nahi banata: pehle isi reg_id ki file dhoondta hai."""
    files = api("drive", "v3").files()
    q = f"appProperties has {{ key='reg' and value='{reg_id}' }} and trashed=false"
    old = files.list(q=q, fields="files(id,webViewLink)").execute()["files"]
    if old:
        return old[0]
    return files.create(
        body={"name": filename, "parents": [folder_id()], "appProperties": {"reg": reg_id}},
        media_body=MediaIoBaseUpload(io.BytesIO(jpeg), mimetype="image/jpeg"),
        fields="id,webViewLink").execute()
