# Setup
1. console.cloud.google.com par project banayein; **Google Sheets API** aur **Google Drive API** enable karein.
2. OAuth consent screen bharein aur publishing status **In production** karein (Testing mein token 7 din mein expire hota hai).
3. Credentials > OAuth client ID > **Web application**. Authorized JavaScript origins: `http://localhost:5000`, `http://localhost`, aur live domain. Client ID `.env` mein dalein.
4. Ek aur OAuth client ID > **Desktop app**. JSON download karke `credentials/oauth-desktop.json` rakhein.
5. `pip install -r requirements.txt`, `.env.example` ko `.env` banayein, `python get_token.py` chalayein (jis account mein data chahiye us se login).
6. `python app.py`, phir http://localhost:5000 kholein. Sheet aur Drive folder pehli entry par khud ban jate hain.

Sharing: kisi aur admin ko dekhna ho to Drive mein sirf usi email se share karein. "Anyone with link" kabhi nahi.

# Production
`PRODUCTION=1`, HTTPS, start command: `gunicorn --workers 1 --threads 4 app:app`
`token.json` ko hosting ke secret file mein rakhein, GitHub par nahi.

# Service account kyun nahi
Service account ke paas apni Drive storage nahi hoti, isliye normal Gmail ke folder mein upload fail hota hai.
