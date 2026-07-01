"use client";

import { useEffect, useState } from "react";
import { useUser } from "@clerk/nextjs";
import { useRouter } from "next/navigation";
import { products } from "@/lib/data";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Plus, Edit, Trash, RefreshCw, CheckCircle, Truck, XCircle, Clock } from "lucide-react";
import { PAYMENT_CONFIG } from "@/lib/payment-config";
import { format } from "date-fns";

// Admin email configuration
const ADMIN_EMAIL = "nirmale.shridhar94@gmail.com";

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

export default function AdminPage() {
    const { user, isLoaded } = useUser();
    const router = useRouter();
    const [orders, setOrders] = useState<Order[]>([]);
    const [loading, setLoading] = useState(true);
    const [updating, setUpdating] = useState<string | null>(null);

    // Protect the page
    useEffect(() => {
        if (isLoaded) {
            if (!user) {
                router.push("/");
                return;
            }

            const email = user.primaryEmailAddress?.emailAddress;
            if (email !== ADMIN_EMAIL) {
                router.push("/");
            }
        }
    }, [isLoaded, user, router]);

    const fetchOrders = async () => {
        setLoading(true);
        const { data, error } = await supabase
            .from('orders')
            .select('*')
            .order('created_at', { ascending: false });

        if (error) {
            console.error('Error fetching orders:', error);
        } else {
            setOrders(data || []);
        }
        setLoading(false);
    };

    useEffect(() => {
        if (user?.primaryEmailAddress?.emailAddress === ADMIN_EMAIL) {
            fetchOrders();
        }
    }, [user]);

    if (!isLoaded || !user || user.primaryEmailAddress?.emailAddress !== ADMIN_EMAIL) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <p>Loading...</p>
            </div>
        );
    }

    const updateStatus = async (orderId: string, status: string) => {
        setUpdating(orderId);
        try {
            const response = await fetch('/api/admin/orders/update-status', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ orderId, status }),
            });

            if (response.ok) {
                // Optimistic update
                setOrders(orders.map(o => o.id === orderId ? { ...o, status } : o));
            } else {
                alert('Failed to update status');
            }
        } catch (error) {
            console.error('Error updating status:', error);
            alert('Error updating status');
        } finally {
            setUpdating(null);
        }
    };

    const getStatusBadge = (status: string) => {
        switch (status) {
            case 'pending':
                return <Badge variant="outline" className="bg-yellow-500/10 text-yellow-500 border-yellow-500/20">Pending</Badge>;
            case 'payment_submitted':
                return <Badge variant="outline" className="bg-blue-500/10 text-blue-500 border-blue-500/20">Paid (Verify)</Badge>;
            case 'verified':
                return <Badge variant="outline" className="bg-green-500/10 text-green-500 border-green-500/20">Verified</Badge>;
            case 'shipped':
                return <Badge variant="outline" className="bg-purple-500/10 text-purple-500 border-purple-500/20">Shipped</Badge>;
            case 'cancelled':
                return <Badge variant="outline" className="bg-red-500/10 text-red-500 border-red-500/20">Cancelled</Badge>;
            default:
                return <Badge variant="outline">{status}</Badge>;
        }
    };

    return (
        <div className="min-h-screen bg-background py-12 px-4">
            <div className="max-w-7xl mx-auto">
                <div className="flex justify-between items-center mb-8">
                    <h1 className="text-3xl font-bold">Admin Dashboard</h1>
                    <Button onClick={fetchOrders} variant="outline" size="icon">
                        <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                    </Button>
                </div>

                <Tabs defaultValue="orders" className="w-full">
                    <TabsList className="mb-8">
                        <TabsTrigger value="orders">Orders</TabsTrigger>
                        <TabsTrigger value="products">Products</TabsTrigger>
                    </TabsList>

                    <TabsContent value="orders">
                        <Card>
                            <CardHeader>
                                <CardTitle>Recent Orders</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <div className="rounded-md border">
                                    <Table>
                                        <TableHeader>
                                            <TableRow>
                                                <TableHead>Order #</TableHead>
                                                <TableHead>Date</TableHead>
                                                <TableHead>Customer</TableHead>
                                                <TableHead>Amount</TableHead>
                                                <TableHead>Transaction ID</TableHead>
                                                <TableHead>Status</TableHead>
                                                <TableHead className="text-right">Actions</TableHead>
                                            </TableRow>
                                        </TableHeader>
                                        <TableBody>
                                            {orders.length === 0 ? (
                                                <TableRow>
                                                    <TableCell colSpan={7} className="text-center py-8 text-muted-foreground">
                                                        No orders found
                                                    </TableCell>
                                                </TableRow>
                                            ) : (
                                                orders.map((order) => (
                                                    <TableRow key={order.id}>
                                                        <TableCell className="font-medium">{order.order_number}</TableCell>
                                                        <TableCell>{format(new Date(order.created_at), 'MMM d, yyyy')}</TableCell>
                                                        <TableCell>
                                                            <div className="flex flex-col">
                                                                <span>{order.shipping_address?.name}</span>
                                                                <span className="text-xs text-muted-foreground">{order.email}</span>
                                                            </div>
                                                        </TableCell>
                                                        <TableCell>₹{order.total}</TableCell>
                                                        <TableCell>
                                                            {order.transaction_id ? (
                                                                <code className="bg-muted px-2 py-1 rounded text-xs">{order.transaction_id}</code>
                                                            ) : (
                                                                <span className="text-muted-foreground text-xs">-</span>
                                                            )}
                                                        </TableCell>
                                                        <TableCell>{getStatusBadge(order.status)}</TableCell>
                                                        <TableCell className="text-right">
                                                            <div className="flex justify-end gap-2">
                                                                {order.status === 'payment_submitted' && (
                                                                    <Button
                                                                        size="sm"
                                                                        className="bg-green-600 hover:bg-green-700"
                                                                        onClick={() => updateStatus(order.id, 'verified')}
                                                                        disabled={updating === order.id}
                                                                    >
                                                                        <CheckCircle className="w-4 h-4 mr-1" />
                                                                        Verify
                                                                    </Button>
                                                                )}
                                                                {order.status === 'verified' && (
                                                                    <Button
                                                                        size="sm"
                                                                        variant="default"
                                                                        onClick={() => updateStatus(order.id, 'shipped')}
                                                                        disabled={updating === order.id}
                                                                    >
                                                                        <Truck className="w-4 h-4 mr-1" />
                                                                        Ship
                                                                    </Button>
                                                                )}
                                                                {(order.status === 'pending' || order.status === 'payment_submitted') && (
                                                                    <Button
                                                                        size="sm"
                                                                        variant="destructive"
                                                                        onClick={() => updateStatus(order.id, 'cancelled')}
                                                                        disabled={updating === order.id}
                                                                    >
                                                                        <XCircle className="w-4 h-4" />
                                                                    </Button>
                                                                )}
                                                            </div>
                                                        </TableCell>
                                                    </TableRow>
                                                ))
                                            )}
                                        </TableBody>
                                    </Table>
                                </div>
                            </CardContent>
                        </Card>
                    </TabsContent>

                    <TabsContent value="products">
                        <Card>
                            <CardHeader className="flex flex-row items-center justify-between">
                                <CardTitle>Products</CardTitle>
                                <Button>
                                    <Plus className="w-4 h-4 mr-2" />
                                    Add Product
                                </Button>
                            </CardHeader>
                            <CardContent>
                                <div className="rounded-md border">
                                    <Table>
                                        <TableHeader>
                                            <TableRow>
                                                <TableHead>Image</TableHead>
                                                <TableHead>Name</TableHead>
                                                <TableHead>Category</TableHead>
                                                <TableHead>Price</TableHead>
                                                <TableHead className="text-right">Actions</TableHead>
                                            </TableRow>
                                        </TableHeader>
                                        <TableBody>
                                            {products.map((product) => (
                                                <TableRow key={product.id}>
                                                    <TableCell>
                                                        <div className="w-12 h-12 bg-muted rounded overflow-hidden">
                                                            <img src={product.image} alt={product.name} className="w-full h-full object-cover" />
                                                        </div>
                                                    </TableCell>
                                                    <TableCell className="font-medium">{product.name}</TableCell>
                                                    <TableCell>{product.category}</TableCell>
                                                    <TableCell>₹{product.price}</TableCell>
                                                    <TableCell className="text-right">
                                                        <div className="flex justify-end gap-2">
                                                            <Button variant="ghost" size="icon">
                                                                <Edit className="w-4 h-4" />
                                                            </Button>
                                                            <Button variant="ghost" size="icon" className="text-destructive hover:text-destructive">
                                                                <Trash className="w-4 h-4" />
                                                            </Button>
                                                        </div>
                                                    </TableCell>
                                                </TableRow>
                                            ))}
                                        </TableBody>
                                    </Table>
                                </div>
                            </CardContent>
                        </Card>
                    </TabsContent>
                </Tabs>
            </div>
        </div>
    );
}
