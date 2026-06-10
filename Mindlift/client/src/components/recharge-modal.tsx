import { useState } from "react";
import { X, CreditCard, Check } from "lucide-react";
import { loadStripe } from "@stripe/stripe-js";
import { Elements, PaymentElement, useStripe, useElements } from "@stripe/react-stripe-js";
import { apiRequest } from "@/lib/queryClient";
import { useToast } from "@/hooks/use-toast";

if (!import.meta.env.VITE_STRIPE_PUBLIC_KEY) {
  throw new Error("Missing required Stripe key: VITE_STRIPE_PUBLIC_KEY");
}

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLIC_KEY);

interface RechargeModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentTokens: number;
  userId: string;
  onSuccess?: () => void;
}

interface TokenPackage {
  id: string;
  tokens: number;
  price: number;
  label: string;
  popular?: boolean;
}

const tokenPackages: TokenPackage[] = [
  { id: "starter", tokens: 500, price: 4.99, label: "Starter" },
  { id: "basic", tokens: 1000, price: 9.99, label: "Basic", popular: true },
  { id: "pro", tokens: 2500, price: 19.99, label: "Pro" },
  { id: "premium", tokens: 5000, price: 34.99, label: "Premium" },
];

function CheckoutForm({ amount, tokens, onSuccess }: { amount: number; tokens: number; onSuccess: () => void }) {
  const stripe = useStripe();
  const elements = useElements();
  const { toast } = useToast();
  const [isProcessing, setIsProcessing] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!stripe || !elements) {
      return;
    }

    setIsProcessing(true);

    try {
      const { error } = await stripe.confirmPayment({
        elements,
        confirmParams: {
          return_url: `${window.location.origin}/payment-success?tokens=${tokens}`,
        },
      });

      if (error) {
        toast({
          title: "Payment Failed",
          description: error.message || "Something went wrong. Please try again.",
          variant: "destructive",
        });
      }
    } catch (err: any) {
      toast({
        title: "Payment Error",
        description: err.message || "An unexpected error occurred.",
        variant: "destructive",
      });
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="bg-muted/50 p-4 rounded-lg">
        <div className="flex justify-between items-center mb-2">
          <span className="text-sm text-muted-foreground">Tokens to receive:</span>
          <span className="text-lg font-bold text-primary">{tokens} tokens</span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-sm text-muted-foreground">Total amount:</span>
          <span className="text-2xl font-bold">${amount.toFixed(2)}</span>
        </div>
      </div>

      <PaymentElement />

      <button
        type="submit"
        disabled={!stripe || isProcessing}
        className="w-full bg-primary text-primary-foreground py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        data-testid="button-complete-payment"
      >
        {isProcessing ? "Processing..." : `Pay $${amount.toFixed(2)}`}
      </button>

      <p className="text-xs text-center text-muted-foreground">
        Secure payment powered by Stripe. All major payment methods accepted.
      </p>
    </form>
  );
}

export function RechargeModal({ isOpen, onClose, currentTokens, userId, onSuccess }: RechargeModalProps) {
  const [selectedPackage, setSelectedPackage] = useState<TokenPackage | null>(null);
  const [clientSecret, setClientSecret] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSelectPackage = async (pkg: TokenPackage) => {
    setSelectedPackage(pkg);
    setIsLoading(true);

    try {
      // SECURITY: Send only packageId and userId - server validates pricing
      const response = await apiRequest("POST", "/api/create-payment-intent", {
        packageId: pkg.id,
        userId: userId,
      });
      const data = await response.json();
      setClientSecret(data.clientSecret);
    } catch (error: any) {
      console.error("Failed to create payment intent:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleBack = () => {
    setSelectedPackage(null);
    setClientSecret(null);
  };

  const handleClose = () => {
    setSelectedPackage(null);
    setClientSecret(null);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-background/95 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-card w-full max-w-lg rounded-xl shadow-2xl border border-border overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-500 to-purple-600 p-6 text-white">
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-2xl font-bold">Recharge Tokens</h2>
            <button
              onClick={handleClose}
              className="p-1 hover:bg-white/20 rounded-lg transition-colors"
              data-testid="button-close-recharge"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
          <p className="text-blue-100">Current Balance: {currentTokens} tokens</p>
        </div>

        {/* Content */}
        <div className="p-6">
          {!selectedPackage ? (
            <div className="space-y-4">
              <p className="text-muted-foreground text-sm mb-4">
                Choose a token package to recharge your account:
              </p>
              <div className="grid gap-3">
                {tokenPackages.map((pkg) => (
                  <button
                    key={pkg.id}
                    onClick={() => handleSelectPackage(pkg)}
                    className={`relative border-2 rounded-xl p-4 text-left transition-all hover:border-primary hover:shadow-md ${
                      pkg.popular ? "border-primary bg-primary/5" : "border-border"
                    }`}
                    data-testid={`button-package-${pkg.id}`}
                  >
                    {pkg.popular && (
                      <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-primary text-primary-foreground px-3 py-1 rounded-full text-xs font-medium">
                        Most Popular
                      </div>
                    )}
                    <div className="flex items-center justify-between">
                      <div>
                        <h3 className="font-bold text-lg">{pkg.label}</h3>
                        <p className="text-2xl font-bold text-primary mt-1">{pkg.tokens} tokens</p>
                      </div>
                      <div className="text-right">
                        <p className="text-3xl font-bold">${pkg.price}</p>
                        <p className="text-xs text-muted-foreground">
                          ${(pkg.price / pkg.tokens * 100).toFixed(2)}/100 tokens
                        </p>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
              <div className="mt-6 p-4 bg-muted rounded-lg">
                <div className="flex items-start gap-2">
                  <CreditCard className="w-5 h-5 text-primary mt-0.5 flex-shrink-0" />
                  <div className="text-sm text-muted-foreground">
                    <p className="font-medium text-foreground mb-1">All US Payment Methods Accepted</p>
                    <p>Credit cards, debit cards, Apple Pay, Google Pay, and more. Secure checkout powered by Stripe.</p>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <button
                onClick={handleBack}
                className="text-sm text-muted-foreground hover:text-foreground transition-colors mb-4"
                data-testid="button-back-to-packages"
              >
                ← Back to packages
              </button>

              {isLoading ? (
                <div className="flex items-center justify-center py-12">
                  <div className="animate-spin w-12 h-12 border-4 border-primary border-t-transparent rounded-full" />
                </div>
              ) : clientSecret ? (
                <Elements stripe={stripePromise} options={{ clientSecret }}>
                  <CheckoutForm
                    amount={selectedPackage.price}
                    tokens={selectedPackage.tokens}
                    onSuccess={() => {
                      onSuccess?.();
                      handleClose();
                    }}
                  />
                </Elements>
              ) : (
                <div className="text-center py-12">
                  <p className="text-muted-foreground">Failed to initialize payment. Please try again.</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
