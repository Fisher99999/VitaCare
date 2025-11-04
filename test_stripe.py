import os
from dotenv import load_dotenv
import stripe

# Load your .env file
load_dotenv()

# Set your Stripe API key
stripe.api_key = os.getenv("STRIPE_API_KEY")

try:
    # Create a PaymentIntent for $10.00 USD
    payment_intent = stripe.PaymentIntent.create(
        amount=1000,  # amount in cents ($10.00)
        currency='usd',
        payment_method_types=['card'],
        description='Test payment'
    )

    print("✅ PaymentIntent created successfully!")
    print("ID:", payment_intent.id)
    print("Status:", payment_intent.status)
except Exception as e:
    print("❌ Error creating PaymentIntent:", e)
