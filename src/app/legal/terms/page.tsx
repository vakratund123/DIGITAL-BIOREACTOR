export default function TermsPage() {
    return (
        <div className="min-h-screen bg-background py-24 px-4">
            <div className="max-w-3xl mx-auto">
                <h1 className="text-4xl font-bold mb-8">Terms of Service</h1>
                <div className="prose prose-invert">
                    <p>Last updated: {new Date().toLocaleDateString()}</p>
                    <p>
                        By accessing AI7 services, you agree to be bound by these terms.
                    </p>
                    <h2>1. Acceptance</h2>
                    <p>
                        Use of our platform constitutes acceptance of these terms.
                    </p>
                    <h2>2. Disclaimers</h2>
                    <p>
                        Our advisory services are for informational purposes only and do not constitute medical or financial advice.
                    </p>
                    <h2>3. Intellectual Property</h2>
                    <p>
                        All content, designs, and biological discoveries made by AI7 remain the property of AI7.
                    </p>
                </div>
            </div>
        </div>
    );
}
