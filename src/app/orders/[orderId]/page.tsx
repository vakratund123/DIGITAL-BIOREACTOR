"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CheckCircle, Clock, Package } from "lucide-react";
import Link from "next/link";

interface Order {
    id: string;
    order_number: string;
    email: string;
    total: number;
    status: string;
    transaction_id?: string;
    created_at: string;
    payment_submitted_at?: string;
    shipping_address?: {
        name: string;
        phone: string;
        address: string;
    };
}

interface OrderItem {
    product_name: string;
    quantity: number;
    price_at_purchase: number;
    size?: string;
    color?: string;
}

export default function OrderConfirmationPage() {
    const params = useParams();
    const router = useRouter();
    const [order, setOrder] = useState<Order | null>(null);
    const [orderItems, setOrderItems] = useState<OrderItem[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        async function fetchOrder() {
            const { data: orderData, error: orderError } = await supabase
                .from('orders')
                .select('*')
                .eq('id', params.orderId)
                .single();

            if (orderError) {
                console.error('Error fetching order:', orderError);
                setLoading(false);
                return;
            }

            const { data: itemsData, error: itemsError } = await supabase
                .from('order_items')
                .select('*')
                .eq('order_id', params.orderId);

            if (itemsError) {
                console.error('Error fetching order items:', itemsError);
            }

            setOrder(orderData);
            setOrderItems(itemsData || []);
            setLoading(false);
        }

        fetchOrder();
    }, [params.orderId]);

    if (loading) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <p className="text-muted-foreground">Loading order details...</p>
            </div>
        );
    }

    if (!order) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="text-center">
                    <h1 className="text-2xl font-bold mb-4">Order Not Found</h1>
                    <Button onClick={() => router.push("/shop")}>Continue Shopping</Button>
                </div>
            </div>
        );
    }

    const getStatusInfo = (status: string) => {
        switch (status) {
            case 'pending':
                return {
                    icon: <Clock className="h-12 w-12 text-yellow-500" />,
                    title: 'Payment Pending',
                    description: 'Please complete the payment to proceed with your order.',
                };
            case 'payment_submitted':
                return {
                    icon: <CheckCircle className="h-12 w-12 text-blue-500" />,
                    title: 'Payment Submitted',
                    description: 'We\'re verifying your payment. You\'ll receive confirmation within 24 hours.',
                };
            case 'verified':
            case 'processing':
                return {
                    icon: <Package className="h-12 w-12 text-green-500" />,
                    title: 'Order Confirmed',
                    description: 'Your order is being processed and will be shipped soon.',
                };
            case 'shipped':
                return {
                    icon: <Package className="h-12 w-12 text-green-500" />,
                    title: 'Order Shipped',
                    description: 'Your order is on its way!',
                };
            default:
                return {
                    icon: <Clock className="h-12 w-12 text-gray-500" />,
                    title: 'Order Placed',
                    description: 'Your order has been received.',
                };
        }
    };

    const statusInfo = getStatusInfo(order.status);

    return (
        <div className="min-h-screen bg-background py-12">
            <div className="max-w-3xl mx-auto px-4">
                {/* Success Message */}
                <div className="text-center mb-8">
                    <div className="flex justify-center mb-4">
                        {statusInfo.icon}
                    </div>
                    <h1 className="text-3xl font-bold mb-2">{statusInfo.title}</h1>
                    <p className="text-muted-foreground">{statusInfo.description}</p>
                </div>

                {/* Order Details */}
                <Card className="mb-6">
                    <CardHeader>
                        <CardTitle>Order Details</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <p className="text-sm text-muted-foreground">Order Number</p>
                                <p className="font-medium">{order.order_number}</p>
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Order Date</p>
                                <p className="font-medium">
                                    {new Date(order.created_at).toLocaleDateString('en-IN')}
                                </p>
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Total Amount</p>
                                <p className="font-medium">₹{order.total}</p>
                            </div>
                            <div>
                                <p className="text-sm text-muted-foreground">Payment Status</p>
                                <p className="font-medium capitalize">{order.status.replace('_', ' ')}</p>
                            </div>
                        </div>

                        {order.transaction_id && (
                            <div>
                                <p className="text-sm text-muted-foreground">Transaction ID</p>
                                <p className="font-medium">{order.transaction_id}</p>
                            </div>
                        )}
                    </CardContent>
                </Card>

                {/* Order Items */}
                <Card className="mb-6">
                    <CardHeader>
                        <CardTitle>Order Items</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            {orderItems.map((item, index) => (
                                <div key={index} className="flex justify-between items-start pb-4 border-b last:border-0">
                                    <div>
                                        <p className="font-medium">{item.product_name}</p>
                                        <p className="text-sm text-muted-foreground">
                                            {item.color && `${item.color} | `}
                                            {item.size && `${item.size} | `}
                                            Qty: {item.quantity}
                                        </p>
                                    </div>
                                    <p className="font-medium">₹{item.price_at_purchase * item.quantity}</p>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Shipping Details */}
                <Card className="mb-6">
                    <CardHeader>
                        <CardTitle>Shipping Details</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2">
                        <div>
                            <p className="text-sm text-muted-foreground">Name</p>
                            <p className="font-medium">{order.shipping_address?.name}</p>
                        </div>
                        <div>
                            <p className="text-sm text-muted-foreground">Email</p>
                            <p className="font-medium">{order.email}</p>
                        </div>
                        <div>
                            <p className="text-sm text-muted-foreground">Phone</p>
                            <p className="font-medium">{order.shipping_address?.phone}</p>
                        </div>
                        <div>
                            <p className="text-sm text-muted-foreground">Address</p>
                            <p className="font-medium whitespace-pre-line">{order.shipping_address?.address}</p>
                        </div>
                    </CardContent>
                </Card>

                {/* Actions */}
                <div className="flex gap-4">
                    <Button asChild className="flex-1">
                        <Link href="/shop">Continue Shopping</Link>
                    </Button>
                </div>
            </div>
        </div>
    );
}
