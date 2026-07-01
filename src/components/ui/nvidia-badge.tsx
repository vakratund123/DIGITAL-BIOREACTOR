// Reusable dark-themed NVIDIA Inception badge component
// Matches official DARK layout provided by user: 
// [Green Square Eye + NVIDIA text] | [Inception Program]

export function NvidiaBadge({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
    const iconSizes = { sm: 20, md: 28, lg: 40 };
    const brandTextSizes = { sm: "text-[8px]", md: "text-[10px]", lg: "text-[14px]" };
    const programTextSizes = { sm: "text-[10px]", md: "text-[13px]", lg: "text-[18px]" };
    const gapSizes = { sm: "gap-2", md: "gap-4", lg: "gap-6" };

    const iconSize = iconSizes[size];

    // Official NVIDIA Spiral Logo Path (extracted from official SVG)
    const spiralPath = "M 82.2115,102.414 C 82.2115,102.414 104.7155,69.211 149.6485,65.777 L 149.6485,53.73 C 99.8795,57.727 56.7818,99.879 56.7818,99.879 C 56.7818,99.879 81.1915,170.445 149.6485,176.906 L 149.6485,164.102 C 99.4105,157.781 82.2115,102.414 82.2115,102.414 z M 149.6485,138.637 L 149.6485,150.363 C 111.6805,143.594 101.1415,104.125 101.1415,104.125 C 101.1415,104.125 119.3715,83.93 149.6485,80.656 L 149.6485,93.523 C 149.6255,93.523 149.6095,93.516 149.5905,93.516 C 133.6995,91.609 121.2855,106.453 121.2855,106.453 C 121.2855,106.453 128.2425,131.445 149.6485,138.637 M 149.6485,31.512 L 149.6485,53.73 C 151.1095,53.617 152.5705,53.523 154.0395,53.473 C 210.6215,51.566 247.4885,99.879 247.4885,99.879 C 247.4885,99.879 205.1455,151.367 161.0315,151.367 C 156.9885,151.367 153.2035,150.992 149.6485,150.363 L 149.6485,164.102 C 152.6885,164.488 155.8405,164.715 159.1295,164.715 C 200.1805,164.715 229.8675,143.75 258.6135,118.937 C 263.3795,122.754 282.8915,132.039 286.9025,136.105 C 259.5705,158.988 195.8715,177.434 159.7585,177.434 C 156.2775,177.434 152.9345,177.223 149.6485,176.906 L 149.6485,196.211 L 305.6805,196.211 L 305.6805,31.512 L 149.6485,31.512 z M 149.6485,80.656 L 149.6485,65.777 C 151.0945,65.676 152.5515,65.598 154.0395,65.551 C 194.7275,64.273 221.4225,100.516 221.4225,100.516 C 221.4225,100.516 192.5905,140.559 161.6765,140.559 C 157.2275,140.559 153.2385,139.844 149.6485,138.637 L 149.6485,93.523 C 165.4885,95.437 168.6765,102.434 178.1995,118.309 L 199.3795,100.449 C 199.3795,100.449 183.9185,80.172 157.8555,80.172 C 155.0205,80.172 152.3095,80.371 149.6485,80.656";

    return (
        <div
            className={`inline-flex items-center ${gapSizes[size]} px-4 py-2 rounded-lg border border-white/10 bg-black/40 backdrop-blur-md shadow-lg`}
        >
            {/* Left Section: Square Logo + NVIDIA Text below */}
            <div className="flex flex-col items-center gap-1.5 shrink-0">
                <div
                    className="flex items-center justify-center bg-[#76b900] rounded-sm relative overflow-hidden"
                    style={{ width: iconSize, height: iconSize }}
                >
                    <svg
                        width="100%"
                        height="100%"
                        viewBox="50 30 260 170" // Adjusted for the official path coordinates
                        fill="none"
                        xmlns="http://www.w3.org/2000/svg"
                        className="scale-110" // Slight bump to fill the square
                    >
                        <path
                            d={spiralPath}
                            fill="white"
                        />
                    </svg>
                </div>
                <span className={`font-[900] tracking-[-0.05em] text-white leading-none ${brandTextSizes[size]}`} style={{ fontFamily: 'system-ui, sans-serif' }}>
                    NVIDIA
                </span>
            </div>

            {/* Vertical Separator */}
            <div className="w-px self-stretch bg-white/30" />

            {/* Right Section: Program Name */}
            <div className="flex flex-col justify-center">
                <span className={`text-white font-medium leading-[1.15] whitespace-nowrap ${programTextSizes[size]}`} style={{ fontFamily: 'Inter, system-ui, sans-serif' }}>
                    Inception<br />Program
                </span>
            </div>
        </div>
    );
}
