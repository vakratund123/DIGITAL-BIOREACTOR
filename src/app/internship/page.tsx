"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Award, Briefcase, Code, CheckCircle, FileText, ArrowRight, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function InternshipPage() {
    const [formData, setFormData] = useState({
        name: "",
        email: "",
        phone: "",
        college: "",
        graduationYear: "",
        transactionId: "",
        message: "",
    });
    const [resumeFile, setResumeFile] = useState<File | null>(null);
    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState<{ type: "success" | "error"; text: string } | null>(null);

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
        const { name, value } = e.target;
        setFormData((prev) => ({ ...prev, [name]: value }));
    };

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            setResumeFile(e.target.files[0]);
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setLoading(true);
        setStatus(null);

        if (!resumeFile) {
            setStatus({ type: "error", text: "Please upload your resume." });
            setLoading(false);
            return;
        }

        try {
            const data = new FormData();
            Object.entries(formData).forEach(([key, val]) => {
                data.append(key, val);
            });
            data.append("resume", resumeFile);

            const response = await fetch("/api/internship", {
                method: "POST",
                body: data,
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Failed to submit application.");
            }

            setStatus({
                type: "success",
                text: "Application submitted successfully! We will verify your transaction ID and get back to you via email within 24 hours.",
            });
            // Reset form
            setFormData({
                name: "",
                email: "",
                phone: "",
                college: "",
                graduationYear: "",
                transactionId: "",
                message: "",
            });
            setResumeFile(null);
            const fileInput = document.getElementById("resume-input") as HTMLInputElement;
            if (fileInput) fileInput.value = "";
        } catch (err: any) {
            console.error(err);
            setStatus({ type: "error", text: err.message || "Something went wrong. Please try again." });
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-background pt-24 pb-32">
            <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
                
                {/* Hero Header */}
                <div className="text-center max-w-3xl mx-auto mb-16">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8 }}
                    >
                        <h1 className="text-4xl md:text-6xl font-bold tracking-tighter mb-6 bg-clip-text text-transparent bg-gradient-to-b from-white to-white/50">
                            Internship <span className="text-primary">Program</span>
                        </h1>
                        <p className="text-lg md:text-xl text-muted-foreground leading-relaxed">
                            Join AI7's Biotech Internship-cum-Training Program. Work on live projects, build experience, and fast-track your career in computational biology.
                        </p>
                    </motion.div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
                    
                    {/* Left Side: Info and Benefits */}
                    <div className="lg:col-span-5 space-y-8">
                        
                        {/* Benefits card */}
                        <div className="rounded-3xl border border-white/5 bg-zinc-950/40 backdrop-blur-sm p-8 space-y-6">
                            <h2 className="text-2xl font-bold font-heading">Program Highlights</h2>
                            
                            <div className="space-y-6">
                                <div className="flex gap-4">
                                    <div className="w-10 h-10 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center shrink-0">
                                        <Code className="w-5 h-5 text-primary" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-foreground">Live Project Work</h3>
                                        <p className="text-sm text-muted-foreground mt-1">
                                            Work directly on our mechanistic physics digital twins, neural simulator stacks, or reinforcement learning agents.
                                        </p>
                                    </div>
                                </div>

                                <div className="flex gap-4">
                                    <div className="w-10 h-10 rounded-lg bg-secondary/10 border border-secondary/20 flex items-center justify-center shrink-0">
                                        <Award className="w-5 h-5 text-secondary" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-foreground">Experience Certificate</h3>
                                        <p className="text-sm text-muted-foreground mt-1">
                                            Earn an official Internship Completion Certificate verifying your contributions to computational biotechnology.
                                        </p>
                                    </div>
                                </div>

                                <div className="flex gap-4">
                                    <div className="w-10 h-10 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center shrink-0">
                                        <Briefcase className="w-5 h-5 text-blue-400" />
                                    </div>
                                    <div>
                                        <h3 className="font-semibold text-foreground">PPO Opportunities</h3>
                                        <p className="text-sm text-muted-foreground mt-1">
                                            High-performing interns will be directly considered for full-time permanent roles at AI7.
                                        </p>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Payment Box */}
                        <div className="rounded-3xl border border-orange-500/20 bg-orange-500/5 backdrop-blur-sm p-8 space-y-6">
                            <div className="flex justify-between items-center flex-wrap gap-2">
                                <h2 className="text-2xl font-bold">Registration Fee</h2>
                                <span className="text-2xl font-extrabold text-orange-400">₹5,000 INR</span>
                            </div>
                            <p className="text-sm text-muted-foreground leading-relaxed">
                                Please transfer the program fee to AI7's official corporate bank account to lock in your seat and submit your application.
                            </p>

                            {/* Bank Details */}
                            <div className="space-y-4">
                                <div className="space-y-3 bg-black/40 p-5 rounded-2xl border border-white/5 text-sm">
                                    <div className="flex justify-between border-b border-white/5 pb-2">
                                        <span className="text-xs text-muted-foreground">Account Holder</span>
                                        <span className="font-semibold text-foreground select-all">AI7 PRIVATE LIMITED</span>
                                    </div>
                                    <div className="flex justify-between border-b border-white/5 pb-2">
                                        <span className="text-xs text-muted-foreground">Bank Name</span>
                                        <span className="font-semibold text-foreground">Kotak Mahindra Bank</span>
                                    </div>
                                    <div className="flex justify-between border-b border-white/5 pb-2">
                                        <span className="text-xs text-muted-foreground">Account Number</span>
                                        <span className="font-mono font-bold text-orange-400 tracking-wide select-all">8054901014</span>
                                    </div>
                                    <div className="flex justify-between border-b border-white/5 pb-2">
                                        <span className="text-xs text-muted-foreground">Account Type</span>
                                        <span className="font-semibold text-foreground">Current Account</span>
                                    </div>
                                    <div className="flex justify-between border-b border-white/5 pb-2">
                                        <span className="text-xs text-muted-foreground">IFSC Code</span>
                                        <span className="font-mono font-bold text-foreground select-all">KKBK0000447</span>
                                    </div>
                                    <div className="flex justify-between pb-1">
                                        <span className="text-xs text-muted-foreground">Branch</span>
                                        <span className="font-semibold text-foreground text-right">Tilakwadi, Belagavi</span>
                                    </div>
                                </div>
                                <div className="text-center text-xs text-muted-foreground flex justify-center items-center gap-1.5">
                                    <ShieldCheck className="w-4 h-4 text-green-500" /> Safe & secure bank transfer (IMPS, NEFT, RTGS, UPI)
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Right Side: Form */}
                    <div className="lg:col-span-7">
                        <div className="rounded-3xl border border-white/10 bg-zinc-950/60 p-8 md:p-10 shadow-2xl">
                            <h2 className="text-2xl font-bold font-heading mb-6">Internship Application</h2>

                            {status && (
                                <div
                                    className={`p-4 mb-6 rounded-xl border text-sm flex gap-3 ${
                                        status.type === "success"
                                            ? "bg-green-500/10 border-green-500/20 text-green-400"
                                            : "bg-red-500/10 border-red-500/20 text-red-400"
                                    }`}
                                >
                                    <CheckCircle className="w-5 h-5 shrink-0" />
                                    <span>{status.text}</span>
                                </div>
                            )}

                            <form onSubmit={handleSubmit} className="space-y-6">
                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                                    <div className="space-y-2">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Full Name</label>
                                        <input
                                            type="text"
                                            name="name"
                                            required
                                            value={formData.name}
                                            onChange={handleInputChange}
                                            placeholder="John Doe"
                                            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
                                        />
                                    </div>

                                    <div className="space-y-2">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Email Address</label>
                                        <input
                                            type="email"
                                            name="email"
                                            required
                                            value={formData.email}
                                            onChange={handleInputChange}
                                            placeholder="john@example.com"
                                            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
                                        />
                                    </div>
                                </div>

                                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                                    <div className="space-y-2">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Phone Number</label>
                                        <input
                                            type="text"
                                            name="phone"
                                            required
                                            value={formData.phone}
                                            onChange={handleInputChange}
                                            placeholder="+91 98765 43210"
                                            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
                                        />
                                    </div>

                                    <div className="space-y-2">
                                        <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Graduation Year</label>
                                        <select
                                            name="graduationYear"
                                            required
                                            value={formData.graduationYear}
                                            onChange={handleInputChange}
                                            className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
                                        >
                                            <option value="" disabled className="bg-zinc-950">Select Year</option>
                                            <option value="2025" className="bg-zinc-950">2025</option>
                                            <option value="2026" className="bg-zinc-950">2026</option>
                                            <option value="2027" className="bg-zinc-950">2027</option>
                                            <option value="2028" className="bg-zinc-950">2028</option>
                                            <option value="2029" className="bg-zinc-950">2029</option>
                                        </select>
                                    </div>
                                </div>

                                <div className="space-y-2">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">College / University</label>
                                    <input
                                        type="text"
                                        name="college"
                                        required
                                        value={formData.college}
                                        onChange={handleInputChange}
                                        placeholder="Indian Institute of Technology"
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
                                    />
                                </div>

                                <div className="space-y-2">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground block">Resume Upload (PDF / DOC / DOCX)</label>
                                    <div className="relative border border-dashed border-white/10 hover:border-primary/50 transition-colors rounded-xl bg-black/20 p-6 flex flex-col items-center justify-center gap-2 cursor-pointer">
                                        <input
                                            id="resume-input"
                                            type="file"
                                            required
                                            accept=".pdf,.doc,.docx"
                                            onChange={handleFileChange}
                                            className="absolute inset-0 opacity-0 cursor-pointer"
                                        />
                                        <FileText className="w-8 h-8 text-muted-foreground" />
                                        <span className="text-sm text-foreground font-medium">
                                            {resumeFile ? resumeFile.name : "Click to select or drag your file here"}
                                        </span>
                                        <span className="text-xs text-muted-foreground">Max file size 5MB</span>
                                    </div>
                                </div>

                                <div className="space-y-2 border-t border-white/5 pt-6">
                                    <label className="text-xs font-bold uppercase tracking-wider text-orange-400">Transaction ID / Reference Number</label>
                                    <input
                                        type="text"
                                        name="transactionId"
                                        required
                                        value={formData.transactionId}
                                        onChange={handleInputChange}
                                        placeholder="e.g. UTR / IMPS / UPI Ref Number"
                                        className="w-full bg-black/40 border border-orange-500/20 focus:border-orange-400 rounded-xl px-4 py-3 text-sm focus:outline-none transition-colors placeholder:text-zinc-600 font-mono"
                                    />
                                    <p className="text-[11px] text-muted-foreground mt-1">
                                        Enter the bank transfer transaction ID or reference number (e.g., UTR / IMPS Ref) to confirm payment verification.
                                    </p>
                                </div>

                                <div className="space-y-2">
                                    <label className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Message / Cover Letter (Optional)</label>
                                    <textarea
                                        name="message"
                                        rows={4}
                                        value={formData.message}
                                        onChange={handleInputChange}
                                        placeholder="Tell us why you want to intern at AI7..."
                                        className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors resize-none"
                                    />
                                </div>

                                <Button
                                    type="submit"
                                    disabled={loading}
                                    className="w-full bg-primary hover:bg-primary/95 hover:opacity-90 transition-all text-primary-foreground font-semibold py-3.5 rounded-xl flex items-center justify-center gap-2 cursor-pointer shadow-[0_0_20px_rgba(139,92,246,0.3)] disabled:opacity-50"
                                >
                                    {loading ? (
                                        <>Submitting Application...</>
                                    ) : (
                                        <>
                                            Submit Application <ArrowRight className="w-4 h-4" />
                                        </>
                                    )}
                                </Button>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
