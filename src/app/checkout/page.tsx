"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCartStore } from "@/lib/store";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PAYMENT_CONFIG } from "@/lib/payment-config";
import { Loader2, Copy, Check } from "lucide-react";
import Image from "next/image";

export default function CheckoutPage() {
    const router = useRouter();
    const { items, clearCart } = useCartStore();
    const [loading, setLoading] = useState(false);
    const [orderId, setOrderId] = useState<string | null>(null);
    const [orderNumber, setOrderNumber] = useState<string | null>(null);
    const [copied, setCopied] = useState(false);

    const [customerDetails, setCustomerDetails] = useState({
        name: "",
        email: "",
        phone: "",
        address: "",
    });

    const [paymentDetails, setPaymentDetails] = useState({
        transactionId: "",
    });
    const [error, setError] = useState<string | null>(null);

    // Filter out items with quantity 0
    const validItems = items.filter(item => item.quantity > 0);
    const total = validItems.reduce((acc, item) => acc + item.price * item.quantity, 0);

    if (validItems.length === 0 && !orderId) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="text-center">
                    <h1 className="text-2xl font-bold mb-4">Your cart is empty</h1>
                    <Button onClick={() => router.push("/shop")}>Continue Shopping</Button>
                </div>
            </div>
        );
    }



    const handleCreateOrder = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setError(null);

        try {
            const response = await fetch("/api/checkout", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    items: validItems,
                    customerDetails,
                    total,
                }),
            });

            const data = await response.json();

            if (data.success) {
                setOrderId(data.orderId);
                setOrderNumber(data.orderNumber);
            } else {
                setError(data.error || "Failed to create order. Please try again.");
            }
        } catch (error) {
            console.error("Checkout error:", error);
            setError("Network error. Please check your connection.");
        } finally {
            setLoading(false);
        }
    };

    const handleSubmitPayment = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);

        try {
            const response = await fetch("/api/orders/submit-payment", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    orderId,
                    transactionId: paymentDetails.transactionId,
                }),
            });

            const data = await response.json();

            if (data.success) {
                clearCart();
                router.push(`/orders/${orderId}`);
            } else {
                alert("Failed to submit payment. Please try again.");
            }
        } catch (error) {
            console.error("Payment submission error:", error);
            alert("Something went wrong. Please try again.");
        } finally {
            setLoading(false);
        }
    };

    const copyUpiId = () => {
        navigator.clipboard.writeText(PAYMENT_CONFIG.upiId);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    // Step 1: Customer Details & Order Summary
    if (!orderId) {
        return (
            <div className="min-h-screen bg-background py-12">
                <div className="max-w-4xl mx-auto px-4">
                    <h1 className="text-3xl font-bold mb-8">Checkout</h1>

                    <div className="grid md:grid-cols-2 gap-8">
                        {/* Customer Details Form */}
                        <Card>
                            <CardHeader>
                                <CardTitle>Customer Details</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <form onSubmit={handleCreateOrder} className="space-y-4">
                                    <div>
                                        <Label htmlFor="name" className="mb-2 block">Full Name *</Label>
                                        <Input
                                            id="name"
                                            required
                                            value={customerDetails.name}
                                            onChange={(e) =>
                                                setCustomerDetails({ ...customerDetails, name: e.target.value })
                                            }
                                        />
                                    </div>

                                    <div>
                                        <Label htmlFor="email" className="mb-2 block">Email *</Label>
                                        <Input
                                            id="email"
                                            type="email"
                                            required
                                            value={customerDetails.email}
                                            onChange={(e) =>
                                                setCustomerDetails({ ...customerDetails, email: e.target.value })
                                            }
                                        />
                                    </div>

                                    <div>
                                        <Label htmlFor="phone" className="mb-2 block">Phone Number *</Label>
                                        <Input
                                            id="phone"
                                            type="tel"
                                            required
                                            value={customerDetails.phone}
                                            onChange={(e) =>
                                                setCustomerDetails({ ...customerDetails, phone: e.target.value })
                                            }
                                        />
                                    </div>

                                    <div>
                                        <Label htmlFor="address" className="mb-2 block">Shipping Address *</Label>
                                        <Textarea
                                            id="address"
                                            required
                                            rows={3}
                                            value={customerDetails.address}
                                            onChange={(e) =>
                                                setCustomerDetails({ ...customerDetails, address: e.target.value })
                                            }
                                        />
                                    </div>

                                    {error && (
                                        <div className="p-3 bg-red-500/10 border border-red-500/20 rounded text-red-500 text-sm">
                                            {error}
                                        </div>
                                    )}

                                    <Button type="submit" className="w-full" disabled={loading}>
                                        {loading ? (
                                            <>
                                                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                                Creating Order...
                                            </>
                                        ) : (
                                            "Proceed to Payment"
                                        )}
                                    </Button>
                                </form>
                            </CardContent>
                        </Card>

                        {/* Order Summary */}
                        <Card>
                            <CardHeader>
                                <CardTitle>Order Summary</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="space-y-4">
                                    {validItems.map((item) => (
                                        <div key={`${item.id}-${item.size}-${item.color}`} className="flex justify-between">
                                            <div>
                                                <p className="font-medium">{item.name}</p>
                                                <p className="text-sm text-muted-foreground">
                                                    {item.color} | {item.size} | Qty: {item.quantity}
                                                </p>
                                            </div>
                                            <p className="font-medium">₹{item.price * item.quantity}</p>
                                        </div>
                                    ))}

                                    <div className="border-t pt-4">
                                        <div className="flex justify-between text-lg font-bold">
                                            <span>Total</span>
                                            <span>₹{total}</span>
                                        </div>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>
                    </div>
                </div>
            </div>
        );
    }

    // Step 2: Payment Instructions
    return (
        <div className="min-h-screen bg-background py-12">
            <div className="max-w-2xl mx-auto px-4">
                <Card>
                    <CardHeader>
                        <CardTitle className="text-center">Complete Your Payment</CardTitle>
                        <p className="text-center text-muted-foreground">Order #{orderNumber}</p>
                    </CardHeader>
                    <CardContent className="space-y-6">
                        {/* Payment Amount */}
                        <div className="text-center p-6 bg-muted rounded-lg">
                            <p className="text-sm text-muted-foreground mb-2">Amount to Pay</p>
                            <p className="text-4xl font-bold">₹{total}</p>
                        </div>

                        {/* QR Code */}
                        <div className="text-center">
                            <p className="font-medium mb-4">Scan QR Code to Pay</p>
                            <div className="inline-block p-4 bg-white rounded-lg">
                                <Image
                                    src={PAYMENT_CONFIG.qrCodePath}
                                    alt="Payment QR Code"
                                    width={200}
                                    height={200}
                                    className="mx-auto"
                                />
                            </div>
                        </div>

                        {/* UPI ID */}
                        <div className="text-center">
                            <p className="font-medium mb-2">Or use UPI ID</p>
                            <div className="flex items-center justify-center gap-2">
                                <code className="px-4 py-2 bg-muted rounded">{PAYMENT_CONFIG.upiId}</code>
                                <Button variant="outline" size="sm" onClick={copyUpiId}>
                                    {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                                </Button>
                            </div>
                        </div>

                        {/* Instructions */}
                        <div className="bg-muted p-4 rounded-lg">
                            <p className="font-medium mb-2">Payment Instructions:</p>
                            <ol className="list-decimal list-inside space-y-1 text-sm text-muted-foreground">
                                {PAYMENT_CONFIG.instructions.map((instruction, index) => (
                                    <li key={index}>{instruction}</li>
                                ))}
                            </ol>
                        </div>

                        {/* Transaction ID Form */}
                        <form onSubmit={handleSubmitPayment} className="space-y-4">
                            <div>
                                <Label htmlFor="transactionId">Transaction ID / UTR Number *</Label>
                                <Input
                                    id="transactionId"
                                    required
                                    placeholder="Enter 12-digit transaction ID"
                                    value={paymentDetails.transactionId}
                                    onChange={(e) =>
                                        setPaymentDetails({ ...paymentDetails, transactionId: e.target.value })
                                    }
                                />
                                <p className="text-xs text-muted-foreground mt-1">
                                    You can find this in your payment app after completing the transaction
                                </p>
                            </div>

                            <Button type="submit" className="w-full" disabled={loading}>
                                {loading ? (
                                    <>
                                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                        Submitting...
                                    </>
                                ) : (
                                    "Submit Payment Details"
                                )}
                            </Button>
                        </form>
                    </CardContent>
                </Card>
            </div>
        </div>
    );
}
