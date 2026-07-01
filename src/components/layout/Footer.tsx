import Link from "next/link";
import { NvidiaBadge } from "@/components/ui/nvidia-badge";

export function Footer() {
    return (
        <footer className="bg-background border-t border-border/40 py-12">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
                    <div className="col-span-1 md:col-span-2">
                        <Link href="/" className="flex items-center">
                            <div className="relative h-8 w-24 overflow-hidden">
                                <img
                                    src="/ai7-logo-transparent.png"
                                    alt="AI7"
                                    className="h-full w-full object-contain scale-125"
                                />
                            </div>
                        </Link>
                        <p className="mt-4 text-sm text-muted-foreground max-w-xs">
                            Simulating Tomorrow's Biology.
                            <br />
                            AI-powered drug discovery and biotech simulation.
                        </p>
                        {/* NVIDIA Inception Badge */}
                        <div className="mt-6">
                            <NvidiaBadge size="sm" />
                        </div>
                    </div>

                    <div>
                        <h3 className="text-sm font-semibold text-foreground tracking-wider uppercase">Company</h3>
                        <ul className="mt-4 space-y-4">
                            <li>
                                <Link href="/about" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    About
                                </Link>
                            </li>
                            <li>
                                <Link href="/mission" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    Mission
                                </Link>
                            </li>
                            <li>
                                <Link href="/products" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    Products
                                </Link>
                            </li>
                            <li>
                                <Link href="/contact" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    Contact
                                </Link>
                            </li>
                        </ul>
                    </div>

                    <div>
                        <h3 className="text-sm font-semibold text-foreground tracking-wider uppercase">Legal</h3>
                        <ul className="mt-4 space-y-4">
                            <li>
                                <Link href="/legal/privacy" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    Privacy
                                </Link>
                            </li>
                            <li>
                                <Link href="/legal/terms" className="text-sm text-muted-foreground hover:text-primary transition-colors">
                                    Terms
                                </Link>
                            </li>
                        </ul>
                    </div>
                </div>
                <div className="mt-12 border-t border-border/40 pt-8 flex flex-col md:flex-row justify-between items-center">
                    <p className="text-xs text-muted-foreground">
                        &copy; {new Date().getFullYear()} AI7 Private Limited. All rights reserved.
                    </p>
                    <p className="text-xs text-muted-foreground mt-2 md:mt-0">
                        Provisional Patent Holder · NVIDIA Inception Program
                    </p>
                </div>
            </div>
        </footer>
    );
}
