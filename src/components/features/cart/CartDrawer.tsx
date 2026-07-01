"use client";

import { ShoppingBag, X, Plus, Minus } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
    Sheet,
    SheetContent,
    SheetHeader,
    SheetTitle,
    SheetTrigger,
    SheetFooter,
    SheetClose,
} from "@/components/ui/sheet";
import { useCartStore } from "@/lib/store";
import { ScrollArea } from "@/components/ui/scroll-area";
import Image from "next/image";
import Link from "next/link";

export function CartDrawer() {
    const { items, isOpen, closeCart, removeItem, updateQuantity } = useCartStore();

    const total = items.reduce((acc, item) => acc + item.price * item.quantity, 0);

    return (
        <Sheet open={isOpen} onOpenChange={(open) => !open && closeCart()}>
            <SheetContent className="w-full sm:max-w-md flex flex-col bg-background border-l border-border">
                <SheetHeader className="border-b border-border pb-4">
                    <SheetTitle className="flex items-center justify-between">
                        <span className="text-lg font-bold tracking-tight">Your Cart ({items.length})</span>
                    </SheetTitle>
                </SheetHeader>

                {items.length === 0 ? (
                    <div className="flex-1 flex flex-col items-center justify-center text-center p-4">
                        <ShoppingBag className="h-12 w-12 text-muted-foreground mb-4" />
                        <p className="text-lg font-medium mb-2">Your cart is empty</p>
                        <p className="text-sm text-muted-foreground mb-6">Looks like you haven't added any gear yet.</p>
                        <SheetClose asChild>
                            <Button variant="outline" className="w-full">Continue Shopping</Button>
                        </SheetClose>
                    </div>
                ) : (
                    <>
                        <div className="flex-1 overflow-y-auto py-4">
                            <div className="space-y-6">
                                {items.map((item) => (
                                    <div key={`${item.id}-${item.size}-${item.color}`} className="flex gap-4">
                                        <div className="h-24 w-24 flex-shrink-0 overflow-hidden rounded-md border border-border bg-muted">
                                            <img
                                                src={item.image}
                                                alt={item.name}
                                                className="h-full w-full object-cover object-center"
                                            />
                                        </div>

                                        <div className="flex flex-1 flex-col">
                                            <div>
                                                <div className="flex justify-between text-base font-medium">
                                                    <h3>{item.name}</h3>
                                                    <p className="ml-4">₹{item.price * item.quantity}</p>
                                                </div>
                                                <p className="mt-1 text-sm text-muted-foreground">
                                                    {item.color} {item.size ? `| ${item.size}` : ""}
                                                </p>
                                            </div>
                                            <div className="flex flex-1 items-end justify-between text-sm">
                                                <div className="flex items-center border border-border rounded-md">
                                                    <button
                                                        className="p-1 hover:bg-muted"
                                                        onClick={() => updateQuantity(item.id, Math.max(0, item.quantity - 1), item.size, item.color)}
                                                    >
                                                        <Minus className="h-3 w-3" />
                                                    </button>
                                                    <span className="px-2">{item.quantity}</span>
                                                    <button
                                                        className="p-1 hover:bg-muted"
                                                        onClick={() => updateQuantity(item.id, item.quantity + 1, item.size, item.color)}
                                                    >
                                                        <Plus className="h-3 w-3" />
                                                    </button>
                                                </div>

                                                <button
                                                    type="button"
                                                    className="font-medium text-primary hover:text-primary/80"
                                                    onClick={() => removeItem(item.id, item.size, item.color)}
                                                >
                                                    Remove
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        <div className="border-t border-border pt-4">
                            <div className="flex justify-between text-base font-medium mb-4">
                                <p>Subtotal</p>
                                <p>₹{total.toFixed(2)}</p>
                            </div>
                            <p className="mt-0.5 text-sm text-muted-foreground mb-6">
                                Shipping and taxes calculated at checkout.
                            </p>
                            <Button
                                className="w-full py-6 text-lg"
                                size="lg"
                                onClick={() => {
                                    closeCart();
                                    window.location.href = '/checkout';
                                }}
                            >
                                Secure Checkout
                            </Button>
                        </div>
                    </>
                )}
            </SheetContent>
        </Sheet>
    );
}
