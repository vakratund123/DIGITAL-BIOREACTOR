"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Product, useCartStore } from "@/lib/store";

interface ProductCardProps {
    product: Product;
}

export function ProductCard({ product }: ProductCardProps) {
    const { addItem } = useCartStore();

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
            viewport={{ once: true }}
        >
            <Card className="overflow-hidden border-border/50 hover:border-primary/50 transition-colors group h-full flex flex-col">
                <Link href={`/shop/${product.id}`} className="block aspect-square bg-muted relative overflow-hidden">
                    <img
                        src={product.image}
                        alt={product.name}
                        className="object-cover w-full h-full transition-transform duration-500 group-hover:scale-105"
                    />
                </Link>
                <CardHeader>
                    <Link href={`/shop/${product.id}`}>
                        <CardTitle className="text-lg hover:text-primary transition-colors">{product.name}</CardTitle>
                    </Link>
                </CardHeader>
                <CardContent className="flex-grow">
                    <p className="text-sm text-muted-foreground line-clamp-2">
                        {product.description || "High-performance gear for the exponential age."}
                    </p>
                </CardContent>
                <CardFooter className="flex justify-between items-center border-t border-border/40 pt-4">
                    <span className="text-lg font-bold text-primary">₹{product.price}</span>
                    <Button size="sm" variant="secondary" onClick={() => addItem(product)}>
                        Add to Cart
                    </Button>
                </CardFooter>
            </Card>
        </motion.div>
    );
}
