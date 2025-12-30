import os
import stripe
from fastapi import FastAPI, HTTPException, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Field, Session, SQLModel, create_engine, select
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

# Database Config
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Order(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    stripe_pid: str
    amount: int
    status: str = "pending"

engine = create_engine(DATABASE_URL if DATABASE_URL else "sqlite:///local_dev.db")

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

class PaymentRequest(BaseModel):
    amount: int 

@app.get("/")
def read_root():
    return {"message": "Payment API is running!"}

@app.post("/create-payment-intent")
async def create_payment_intent(data: PaymentRequest):
    try:
        intent = stripe.PaymentIntent.create(
            amount=data.amount,
            currency="usd",
            automatic_payment_methods={"enabled": True},
        )
        with Session(engine) as session:
            order = Order(stripe_pid=intent.id, amount=data.amount, status="pending")
            session.add(order)
            session.commit()
        return {"clientSecret": intent.client_secret}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/webhook")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None)):
    payload = await request.body()
    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, endpoint_secret
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        pid = payment_intent["id"]
        with Session(engine) as session:
            statement = select(Order).where(Order.stripe_pid == pid)
            results = session.exec(statement)
            order = results.first()
            if order:
                order.status = "paid"
                session.add(order)
                session.commit()
                print(f"✅ Order {order.id} paid!")
    return {"status": "success"}
