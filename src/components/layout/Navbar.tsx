"use client";

import Link from "next/link";
import { Menu, X } from "lucide-react";
import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { motion, AnimatePresence } from "framer-motion";
import { cn } from "@/lib/utils";

const navLinks = [
    { label: "Mission", href: "/mission" },
    { label: "Products", href: "/products" },
    { label: "Bioreactor Twin", href: "/bioreactor/" },
    { label: "Internships", href: "/internship" },
    { label: "Contact", href: "/contact" },
];

export function Navbar() {
    const [isOpen, setIsOpen] = useState(false);
    const [scrolled, setScrolled] = useState(false);

    useEffect(() => {
        const handleScroll = () => setScrolled(window.scrollY > 50);
        window.addEventListener("scroll", handleScroll);
        return () => window.removeEventListener("scroll", handleScroll);
    }, []);

    return (
        <>
            <motion.nav
                initial={{ y: -100, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.8, ease: "easeOut" }}
                className={cn(
                    "fixed top-6 left-1/2 -translate-x-1/2 z-50 w-[95%] max-w-5xl rounded-full border transition-all duration-300",
                    scrolled
                        ? "bg-black/60 backdrop-blur-xl border-white/10 shadow-[0_0_20px_rgba(0,0,0,0.5)]"
                        : "bg-black/20 backdrop-blur-sm border-white/5"
                )}
            >
                <div className="px-6 h-16 flex items-center justify-between relative">
                    {/* Logo */}
                    <Link href="/" className="z-10 flex items-center">
                        <div className="relative h-8 w-24 overflow-hidden">
                            <img
                                src="/ai7-logo-transparent.png"
                                alt="AI7"
                                className="h-full w-full object-contain scale-125"
                            />
                        </div>
                    </Link>

                    {/* Desktop Menu - Absolutely Centered */}
                    <div className="hidden md:flex items-center gap-10 absolute left-1/2 -translate-x-1/2">
                        {navLinks.map((item) => (
                            <Link
                                key={item.label}
                                href={item.href}
                                className="text-sm font-medium text-muted-foreground hover:text-primary transition-colors relative group"
                            >
                                {item.label}
                                <span className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-0 h-[2px] bg-primary transition-all duration-300 group-hover:w-full" />
                                <span className="absolute inset-0 rounded-lg bg-white/5 opacity-0 group-hover:opacity-100 transition-opacity duration-300 -z-10 scale-110 blur-sm" />
                            </Link>
                        ))}
                    </div>

                    {/* Right Side */}
                    <div className="flex items-center gap-4 z-10">
                        {/* Mobile Toggle */}
                        <div className="md:hidden">
                            <Button variant="ghost" size="icon" onClick={() => setIsOpen(!isOpen)}>
                                {isOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
                            </Button>
                        </div>
                    </div>
                </div>

                {/* Mobile Menu */}
                <AnimatePresence>
                    {isOpen && (
                        <motion.div
                            initial={{ opacity: 0, height: 0, marginTop: 0 }}
                            animate={{ opacity: 1, height: "auto", marginTop: 12 }}
                            exit={{ opacity: 0, height: 0, marginTop: 0 }}
                            className="md:hidden overflow-hidden bg-black/90 backdrop-blur-xl rounded-2xl border border-white/10 mx-2 mb-2"
                        >
                            <div className="p-4 space-y-2">
                                {navLinks.map((item) => (
                                    <Link
                                        key={item.label}
                                        href={item.href}
                                        className="block px-4 py-3 rounded-xl text-base font-medium text-foreground hover:bg-white/5 transition-colors"
                                        onClick={() => setIsOpen(false)}
                                    >
                                        {item.label}
                                    </Link>
                                ))}
                            </div>
                        </motion.div>
                    )}
                </AnimatePresence>
            </motion.nav>
        </>
    );
}
