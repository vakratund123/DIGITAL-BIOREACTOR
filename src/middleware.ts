import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";
import { NextResponse, NextRequest } from "next/server";

const isProtectedRoute = createRouteMatcher([
    '/admin(.*)',
]);

const isDisabledRoute = createRouteMatcher([
    '/shop(.*)',
    '/advisory(.*)',
    '/checkout(.*)',
    '/orders(.*)',
]);

const ADMIN_EMAIL = "nirmale.shridhar94@gmail.com";

// Check if Clerk is properly configured
const isClerkConfigured = Boolean(process.env.CLERK_SECRET_KEY);

export default async function middleware(req: NextRequest) {
    // Redirect disabled routes (shop, advisory, etc.) to home
    if (isDisabledRoute(req)) {
        return NextResponse.redirect(new URL('/', req.url));
    }

    // If Clerk is not configured, redirect admin routes to home
    if (!isClerkConfigured) {
        if (isProtectedRoute(req)) {
            return NextResponse.redirect(new URL('/', req.url));
        }
        return NextResponse.next();
    }

    // Use Clerk middleware when configured
    const clerkHandler = clerkMiddleware(async (auth, request) => {
        if (isProtectedRoute(request)) {
            const { userId } = await auth();

            // If not logged in, redirect to sign-in
            if (!userId) {
                return (await auth()).redirectToSignIn();
            }
        }
    });

    return clerkHandler(req, {} as any);
}

export const config = {
    matcher: ["/((?!.*\\..*|_next).*)", "/", "/(api|trpc)(.*)"],
};
