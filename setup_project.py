import os

# --- CONTENT DEFINITIONS ---

BACKEND_MAIN = """import os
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
"""

BACKEND_REQS = """fastapi
uvicorn
stripe
python-dotenv
sqlmodel
python-multipart
psycopg2-binary
"""

BACKEND_ENV = """STRIPE_SECRET_KEY=sk_test_PLACEHOLDER
STRIPE_WEBHOOK_SECRET=whsec_PLACEHOLDER
# DATABASE_URL= (Not needed for local SQLite, required for Render)
"""

FRONTEND_APP = """import React, { useState, useEffect } from "react";
import { loadStripe } from "@stripe/stripe-js";
import { Elements } from "@stripe/react-stripe-js";
import CheckoutForm from "./CheckoutForm";
import "./App.css";

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY);

export default function App() {
  const [clientSecret, setClientSecret] = useState("");
  const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

  useEffect(() => {
    fetch(`${API_URL}/create-payment-intent`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount: 2000 }), 
    })
      .then((res) => res.json())
      .then((data) => setClientSecret(data.clientSecret))
      .catch((err) => console.error("Error connecting to backend:", err));
  }, []);

  const appearance = { theme: 'stripe' };
  const options = { clientSecret, appearance };

  return (
    <div className="App">
      <h1>My Portfolio Store</h1>
      {clientSecret ? (
        <Elements options={options} stripe={stripePromise}>
          <CheckoutForm />
        </Elements>
      ) : (
        <p>Loading payment details... (Server might be waking up)</p>
      )}
    </div>
  );
}
"""

FRONTEND_CHECKOUT = """import React, { useState } from "react";
import { PaymentElement, useStripe, useElements } from "@stripe/react-stripe-js";

export default function CheckoutForm() {
  const stripe = useStripe();
  const elements = useElements();
  const [message, setMessage] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!stripe || !elements) return;
    setIsLoading(true);

    const { error } = await stripe.confirmPayment({
      elements,
      confirmParams: {
        return_url: window.location.origin, 
      },
    });

    if (error) setMessage(error.message);
    setIsLoading(false);
  };

  return (
    <form id="payment-form" onSubmit={handleSubmit}>
      <PaymentElement id="payment-element" />
      <button disabled={isLoading || !stripe || !elements} id="submit" style={{marginTop: "20px"}}>
        <span>{isLoading ? "Processing..." : "Pay now"}</span>
      </button>
      {message && <div id="payment-message" style={{color: "red", marginTop: "10px"}}>{message}</div>}
    </form>
  );
}
"""

FRONTEND_ENV = """VITE_STRIPE_PUBLISHABLE_KEY=pk_test_PLACEHOLDER
VITE_API_URL=http://localhost:8000
"""

# --- DIRECTORY CREATION LOGIC ---

def create_file(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✅ Created: {path}")

def main():
    # 1. Setup Backend
    os.makedirs("backend", exist_ok=True)
    create_file("backend/main.py", BACKEND_MAIN)
    create_file("backend/requirements.txt", BACKEND_REQS)
    create_file("backend/.env", BACKEND_ENV)

    # 2. Setup Frontend (Overwrites existing files from 'npm create vite')
    if not os.path.exists("frontend/src"):
        print("❌ Error: 'frontend/src' not found. Did you run 'npm create vite...' first?")
        return

    create_file("frontend/src/App.jsx", FRONTEND_APP)
    create_file("frontend/src/CheckoutForm.jsx", FRONTEND_CHECKOUT)
    create_file("frontend/.env", FRONTEND_ENV)
    
    print("\\n🎉 Project structure generated successfully!")
    print("Next Steps:")
    print("1. cd frontend && npm install @stripe/stripe-js @stripe/react-stripe-js axios")
    print("2. cd ../backend && pip install -r requirements.txt")
    print("3. Add your Stripe keys to backend/.env and frontend/.env")

if __name__ == "__main__":
    main()