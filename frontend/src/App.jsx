import React, { useState, useEffect } from "react";
import { loadStripe } from "@stripe/stripe-js";
import { Elements } from "@stripe/react-stripe-js";
import CheckoutForm from "./CheckoutForm";
import "./App.css";

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY);

export default function App() {
  const [clientSecret, setClientSecret] = useState("");
  const [paymentStatus, setPaymentStatus] = useState(null); // New state to track success

  const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

  useEffect(() => {
    // 1. CHECK URL: Did we just come back from Stripe?
    const query = new URLSearchParams(window.location.search);
    if (query.get("redirect_status") === "succeeded") {
      setPaymentStatus("success");
      return; // Stop here, don't create a new order
    }

    if (query.get("redirect_status") === "canceled") {
      setPaymentStatus("canceled");
    }

    // 2. If valid new session, create a new PaymentIntent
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

  // 3. Render Success Screen if paid
  if (paymentStatus === "success") {
    return (
      <div className="App" style={{ textAlign: "center", marginTop: "50px" }}>
        <h1 style={{ color: "green" }}>✅ Payment Successful!</h1>
        <p>Thank you for your purchase.</p>
        <button onClick={() => window.location.href = "/"}>Buy Again</button>
      </div>
    );
  }

  return (
    <div className="App">
      <h1>My Portfolio Store</h1>
      {clientSecret ? (
        <Elements options={options} stripe={stripePromise}>
          <CheckoutForm />
        </Elements>
      ) : (
        <p>Loading payment details...</p>
      )}
    </div>
  );
}