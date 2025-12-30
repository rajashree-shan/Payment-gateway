# 💳 Secure Payment Gateway (Stripe + FastAPI + React)

![Status](https://img.shields.io/badge/Status-Live-green)
![Tech](https://img.shields.io/badge/Stack-FastAPI%20%7C%20React%20%7C%20PostgreSQL-blue)
![License](https://img.shields.io/badge/License-MIT-purple)

A full-stack e-commerce payment integration ensuring PCI compliance and transaction reliability. This project implements a secure "Two-Handshake" authentication flow using **Stripe Payment Intents** and **Webhooks** to handle real-time transaction states.

**[🚀 View Live Demo](https://payment-gateway-ten-psi.vercel.app)** *(Note: Use Test Card `4242 4242 4242 4242`)*

---

## 🏗 Architecture

The system is decoupled into a **React Frontend** (Vercel) and a **FastAPI Backend** (Render). It utilizes a stateful database design to track order lifecycle events (`pending` → `paid`) verified via cryptographic webhook signatures.

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend (React)
    participant B as Backend (FastAPI)
    participant S as Stripe API
    participant D as Database (Postgres)

    U->>F: Clicks "Checkout"
    F->>B: POST /create-payment-intent
    B->>S: Create Intent ($20.00)
    S-->>B: Returns Client Secret
    B->>D: Create Order (Status: Pending)
    B-->>F: Returns Client Secret
    
    F->>S: Submits Card Details (Secure)
    S-->>F: Payment Success
    
    par Async Confirmation
        S->>B: Webhook (payment_intent.succeeded)
        B->>B: Verify Stripe Signature
        B->>D: Update Order (Status: Paid)
    end
    
    F-->>U: Show Success Screen
```

## Tech Stack
Frontend: React.js, Vite, Tailwind CSS, Stripe.js

Backend: Python, FastAPI, Pydantic

Database: PostgreSQL (via Neon.tech), SQLModel (ORM)

Payments: Stripe Payment Intents API, Webhook Event Listeners

DevOps: Vercel (Frontend), Render (Containerized Backend)


## Key Features
PCI Compliance: No sensitive credit card data touches the backend server. All card tokenization happens directly between the Client and Stripe.

Webhook Reliability: Implements a robust webhook listener to confirm payments even if the user closes the browser immediately after checkout.

Signature Verification: Backend cryptographically verifies that webhook events genuinely originate from Stripe to prevent spoofing attacks.

Idempotency & State: Database transactions ensure that order status is only updated once per successful payment event.

