export default function PrivacyPage() {
    return (
        <div className="min-h-screen bg-background py-24 px-4">
            <div className="max-w-3xl mx-auto">
                <h1 className="text-4xl font-bold mb-8">Privacy Policy</h1>
                <div className="prose prose-invert">
                    <p>Last updated: {new Date().toLocaleDateString()}</p>
                    <p>
                        At AI7, we take your privacy seriously. Given the sensitive nature of our advisory services and biological data, we employ military-grade encryption and strict data isolation protocols.
                    </p>
                    <h2>1. Data Collection</h2>
                    <p>
                        We collect only the minimum data necessary to provide our services. For advisory clients, this includes financial and biological data which is stored in air-gapped servers.
                    </p>
                    <h2>2. Data Usage</h2>
                    <p>
                        Your data is used solely for the purpose of generating personalized insights and products. We do not sell data to third parties.
                    </p>
                    <h2>3. Security</h2>
                    <p>
                        We use quantum-resistant encryption standards for all sensitive communications.
                    </p>
                </div>
            </div>
        </div>
    );
}
