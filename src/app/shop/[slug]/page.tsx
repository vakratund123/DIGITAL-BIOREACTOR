"use client";

import { useParams } from "next/navigation";
import { products } from "@/lib/data";
import { Button } from "@/components/ui/button";
import { useCartStore } from "@/lib/store";
import { useState, useEffect } from "react";
import { Check, Minus, Plus } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";

export default function ProductPage() {
    const params = useParams();
    const product = products.find((p) => p.id === params.slug);
    const { addItem } = useCartStore();
    const [quantity, setQuantity] = useState(1);
    const [selectedSize, setSelectedSize] = useState("M");
    const [selectedColor, setSelectedColor] = useState(product?.colors?.[0]);

    useEffect(() => {
        if (product?.colors) {
            setSelectedColor(product.colors[0]);
        }
    }, [product]);

    if (!product) {
        return (
            <div className="min-h-screen flex items-center justify-center">
                <div className="text-center">
                    <h1 className="text-2xl font-bold mb-4">Product Not Found</h1>
                    <Button asChild>
                        <Link href="/shop">Back to Shop</Link>
                    </Button>
                </div>
            </div>
        );
    }

    const handleAddToCart = () => {
        for (let i = 0; i < quantity; i++) {
            addItem(product, selectedSize, selectedColor?.name);
        }
    };

    return (
        <div className="min-h-screen bg-background py-12">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-12">
                    {/* Image */}
                    <div className="aspect-square bg-muted rounded-lg overflow-hidden border border-border/50 relative group">
                        {/* Base Image (Always visible, provides background/texture) */}
                        <img
                            src={product.image}
                            alt={product.name}
                            className="w-full h-full object-cover"
                        />

                        {/* Mode 1: Hue Rotate (Hoodie, Tee, Cap) - Duplicate Image with Filter & Mask */}
                        {selectedColor && !selectedColor.blend && product.mask && (
                            <img
                                src={product.image}
                                alt={product.name}
                                className="absolute inset-0 w-full h-full object-cover transition-all duration-500 ease-in-out"
                                style={{
                                    filter: selectedColor.filter,
                                    maskImage: product.mask,
                                    WebkitMaskImage: product.mask
                                }}
                            />
                        )}

                        {/* Mode 2: Blend Overlay (Mug) - Color Div with Blend Mode & Mask */}
                        {selectedColor?.blend && (
                            <div
                                className="absolute inset-0 pointer-events-none transition-colors duration-500"
                                style={{
                                    backgroundColor: selectedColor.class.replace('bg-[', '').replace(']', ''),
                                    mixBlendMode: selectedColor.blend as any,
                                    maskImage: product.mask || "none",
                                    WebkitMaskImage: product.mask || "none"
                                }}
                            />
                        )}

                        {/* Fallback for legacy/no-mask behavior (if any) */}
                        {selectedColor && !selectedColor.blend && !product.mask && (
                            <img
                                src={product.image}
                                alt={product.name}
                                className="absolute inset-0 w-full h-full object-cover transition-all duration-500 ease-in-out"
                                style={{ filter: selectedColor.filter }}
                            />
                        )}

                        {/* Glow effect behind image for "Aura" feel */}
                        <div
                            className="absolute inset-0 opacity-20 blur-3xl -z-10 transition-colors duration-500"
                            style={{ backgroundColor: selectedColor?.class.replace('bg-[', '').replace(']', '') || 'transparent' }}
                        />
                    </div>

                    {/* Details */}
                    <div>
                        <div className="mb-8">
                            <h1 className="text-4xl font-bold tracking-tighter mb-2">{product.name}</h1>
                            <p className="text-2xl font-bold text-primary">₹{product.price}</p>
                        </div>

                        <p className="text-muted-foreground text-lg mb-8 leading-relaxed">
                            {product.description}
                        </p>

                        {/* Color Selector */}
                        {product.colors && (
                            <div className="mb-8">
                                <h3 className="text-sm font-medium mb-4">Color: <span className="text-muted-foreground">{selectedColor?.name}</span></h3>
                                <div className="flex gap-3">
                                    {product.colors.map((color) => (
                                        <button
                                            key={color.name}
                                            onClick={() => setSelectedColor(color)}
                                            className={cn(
                                                "w-8 h-8 rounded-full transition-all duration-300 hover:scale-110",
                                                color.class,
                                                selectedColor?.name === color.name ? "ring-2 ring-white scale-110" : "ring-1 ring-white/20 opacity-70 hover:opacity-100"
                                            )}
                                            title={color.name}
                                        />
                                    ))}
                                </div>
                            </div>
                        )}

                        {/* Size Selector (Mock) */}
                        <div className="mb-8">
                            <h3 className="text-sm font-medium mb-4">Size</h3>
                            <div className="flex gap-4">
                                {["S", "M", "L", "XL"].map((size) => (
                                    <Button
                                        key={size}
                                        variant={selectedSize === size ? "default" : "outline"}
                                        onClick={() => setSelectedSize(size)}
                                        className="w-12 h-12"
                                    >
                                        {size}
                                    </Button>
                                ))}
                            </div>
                        </div>

                        {/* Quantity & Add to Cart */}
                        <div className="flex gap-4 mb-8">
                            <div className="flex items-center border border-border rounded-md">
                                <button
                                    className="p-3 hover:bg-muted"
                                    onClick={() => setQuantity(Math.max(1, quantity - 1))}
                                >
                                    <Minus className="h-4 w-4" />
                                </button>
                                <span className="px-4 font-medium">{quantity}</span>
                                <button
                                    className="p-3 hover:bg-muted"
                                    onClick={() => setQuantity(quantity + 1)}
                                >
                                    <Plus className="h-4 w-4" />
                                </button>
                            </div>
                            <Button size="lg" className="flex-1 text-lg" onClick={handleAddToCart}>
                                Add to Cart
                            </Button>
                        </div>

                        {/* Product Details List */}
                        {product.details && (
                            <div className="border-t border-border pt-8">
                                <h3 className="font-bold mb-4">Details</h3>
                                <ul className="space-y-2">
                                    {product.details.map((detail, index) => (
                                        <li key={index} className="flex items-center text-muted-foreground">
                                            <Check className="h-4 w-4 mr-2 text-primary" />
                                            {detail}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}
