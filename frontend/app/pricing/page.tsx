"use client";

import Script from "next/script";
import { useState } from "react";
import { useAuth } from "../../context/auth-context";
import { createPaymentOrder } from "../../lib/api";

const PLANS = [
  { id: "free", name: "Free", price: "₹0", credits: 2, description: "Try the platform" },
  { id: "pro", name: "Pro", price: "₹800", credits: 10, description: "For individual surveyors" },
  { id: "premium", name: "Premium", price: "₹2000", credits: 30, description: "For teams and agencies" }
];

declare global {
  interface Window {
    Razorpay?: any;
  }
}

export default function PricingPage() {
  const { user, token, refreshCredits } = useAuth();
  const [error, setError] = useState<string | null>(null);

  const handleBuy = async (planId: string) => {
    if (!user?.id || !token) return;
    setError(null);

    try {
      const order = await createPaymentOrder({ userId: user.id, planId, token });

      if (order.order_id === "FREE_PLAN") {
        await refreshCredits();
        return;
      }

      const options = {
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: "ReportSaarthi",
        description: "FSR Credits",
        order_id: order.order_id,
        prefill: {
          email: user.email || ""
        },
        handler: async () => {
          setTimeout(() => refreshCredits(), 2000);
        }
      };

      if (window.Razorpay) {
        const rzp = new window.Razorpay(options);
        rzp.open();
      }
    } catch (err: any) {
      if (String(err.message).includes("PAYMENTS_DISABLED")) {
        setError("Payments are disabled. Add Razorpay test keys in .env to enable checkout.");
      } else {
        setError(err.message || "Payment failed");
      }
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Script src="https://checkout.razorpay.com/v1/checkout.js" strategy="afterInteractive" />
      <div className="max-w-5xl mx-auto px-6 py-12">
        <div className="text-center">
          <h1 className="text-3xl font-semibold">Pricing</h1>
          <p className="text-slate-600 mt-2">Choose a plan that fits your volume.</p>
          {error && <p className="text-sm text-red-600 mt-3">{error}</p>}
        </div>

        <div className="mt-10 grid md:grid-cols-3 gap-6">
          {PLANS.map((plan) => (
            <div key={plan.id} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="text-sm uppercase tracking-widest text-slate-500">{plan.name}</div>
              <div className="text-3xl font-semibold mt-2">{plan.price}</div>
              <div className="text-sm text-slate-600 mt-1">{plan.credits} reports</div>
              <p className="text-sm text-slate-500 mt-3">{plan.description}</p>
              <button
                className="mt-6 w-full rounded-md bg-slate-900 text-white py-2 text-sm font-semibold"
                onClick={() => handleBuy(plan.id)}
              >
                Choose {plan.name}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}