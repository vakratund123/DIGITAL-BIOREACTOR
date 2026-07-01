import { NextRequest, NextResponse } from 'next/server';
import { supabase } from '@/lib/supabase';
import { auth } from '@clerk/nextjs/server';
import { resend, EMAIL_CONFIG } from '@/lib/resend';
import { PaymentVerifiedEmail, OrderShippedEmail } from '@/lib/email-templates';

export async function POST(request: NextRequest) {
    try {
        // Check authentication
        // Check authentication
        const { userId, sessionClaims } = await auth();
        const userEmail = sessionClaims?.email as string | undefined;
        const ADMIN_EMAIL = "nirmale.shridhar94@gmail.com";

        if (!userId || userEmail !== ADMIN_EMAIL) {
            return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
        }

        const body = await request.json();
        const { orderId, status } = body;

        if (!orderId || !status) {
            return NextResponse.json({ error: 'Missing required fields' }, { status: 400 });
        }

        // Update order status
        const { data, error } = await supabase
            .from('orders')
            .update({ status })
            .eq('id', orderId)
            .select('*, shipping_address')
            .single();

        if (error) {
            console.error('Error updating order status:', error);
            return NextResponse.json({ error: 'Failed to update status' }, { status: 500 });
        }

        // Send appropriate email based on status
        try {
            const orderUrl = `${process.env.NEXT_PUBLIC_APP_URL || 'https://www.ai7.co.in'}/orders/${orderId}`;
            const shippingAddress = data.shipping_address as { name: string; phone: string; address: string };

            if (status === 'verified') {
                // Send payment verified email
                await resend.emails.send({
                    from: EMAIL_CONFIG.from,
                    to: data.email,
                    replyTo: EMAIL_CONFIG.replyTo,
                    subject: `Payment Verified - ${data.order_number}`,
                    react: PaymentVerifiedEmail({
                        orderNumber: data.order_number,
                        customerName: shippingAddress.name,
                        total: data.total,
                        orderUrl,
                    }),
                });
                console.log('Payment verified email sent to:', data.email);
            } else if (status === 'shipped') {
                // Send order shipped email
                await resend.emails.send({
                    from: EMAIL_CONFIG.from,
                    to: data.email,
                    replyTo: EMAIL_CONFIG.replyTo,
                    subject: `Order Shipped - ${data.order_number}`,
                    react: OrderShippedEmail({
                        orderNumber: data.order_number,
                        customerName: shippingAddress.name,
                        orderUrl,
                    }),
                });
                console.log('Order shipped email sent to:', data.email);
            }
        } catch (emailError) {
            console.error('Failed to send status update email:', emailError);
            // Don't fail the status update if email fails
        }

        return NextResponse.json({ success: true, order: data });
    } catch (error) {
        console.error('Internal server error:', error);
        return NextResponse.json({ error: 'Internal server error' }, { status: 500 });
    }
}
