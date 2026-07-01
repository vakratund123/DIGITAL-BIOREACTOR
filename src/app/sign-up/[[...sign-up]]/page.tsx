import { SignUp } from '@clerk/nextjs'

export default function SignUpPage() {
    return (
        <div className="flex min-h-screen items-center justify-center">
            <SignUp
                appearance={{
                    elements: {
                        rootBox: "mx-auto",
                        card: "bg-background border border-border",
                        headerTitle: "text-foreground",
                        headerSubtitle: "text-muted-foreground",
                        socialButtonsBlockButton: "bg-muted hover:bg-muted/80",
                        formFieldLabel: "text-foreground",
                        formFieldInput: "bg-background border-border",
                        footerActionLink: "text-primary hover:text-primary/80",
                    }
                }}
            />
        </div>
    )
}
