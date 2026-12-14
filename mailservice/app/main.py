import os

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from exchangelib import Credentials, Account, Message, Mailbox, Configuration, DELEGATE, HTMLBody
from exchangelib.errors import UnauthorizedError, ErrorNonExistentMailbox

app = FastAPI(title="Mail Service (EWS - Exchange hosteado, no Microsoft 365)")

EWS_SERVER = os.environ.get("EWS_SERVER", "mail.example.com")
security = HTTPBasic()


class SendMailRequest(BaseModel):
    to: list[str]
    subject: str
    bodyHtml: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/send-mail")
def send_mail(req: SendMailRequest, creds: HTTPBasicCredentials = Depends(security)):
    if not req.to:
        raise HTTPException(status_code=400, detail="'to' no puede estar vacio")

    exch_creds = Credentials(username=creds.username, password=creds.password)
    config = Configuration(server=EWS_SERVER, credentials=exch_creds)

    try:
        account = Account(
            primary_smtp_address=creds.username,
            config=config,
            autodiscover=False,
            access_type=DELEGATE,
        )
        m = Message(
            account=account,
            subject=req.subject,
            body=HTMLBody(req.bodyHtml),
            to_recipients=[Mailbox(email_address=addr.strip()) for addr in req.to],
        )
        m.send()
    except UnauthorizedError:
        raise HTTPException(status_code=401, detail="Credenciales EWS rechazadas")
    except ErrorNonExistentMailbox as e:
        raise HTTPException(status_code=404, detail=f"Buzon no encontrado: {e}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"{type(e).__name__}: {e}")

    return {"status": "sent", "to": req.to}
