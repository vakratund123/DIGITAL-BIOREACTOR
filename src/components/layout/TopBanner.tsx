"use client";

import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";

export function TopBanner() {
    const [time, setTime] = useState<string>("");

    useEffect(() => {
        // Update time every second
        const updateTime = () => {
            const now = new Date();
            // Format time as HH:MM:SS
            const timeString = now.toLocaleTimeString('en-US', {
                hour12: false,
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit'
            });
            setTime(timeString);
        };

        // Initial call
        updateTime();

        const interval = setInterval(updateTime, 1000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="fixed top-0 left-0 w-full h-6 bg-black z-40 flex items-center justify-between px-4 sm:px-8 text-[10px] sm:text-xs font-mono tracking-widest text-muted-foreground border-b border-white/5">
            <div className="flex items-center gap-2">
                {/* CSS India Flag for cross-browser consistency */}
                <div className="relative w-4 h-2.5 shadow-sm overflow-hidden rounded-[1px]">
                    <div className="absolute top-0 left-0 w-full h-[33%] bg-[#FF9933]" />
                    <div className="absolute top-[33%] left-0 w-full h-[34%] bg-white flex items-center justify-center">
                        <div className="w-[2px] h-[2px] rounded-full bg-[#000080]" />
                    </div>
                    <div className="absolute bottom-0 left-0 w-full h-[33%] bg-[#138808]" />
                </div>
                <span className="uppercase pt-[1px]">An Official Website of AI7 Pvt Ltd</span>
            </div>

            <div className="font-variant-numeric tabular-nums">
                {time}
            </div>
        </div>
    );
}
