import { NextRequest, NextResponse } from 'next/server';
import { supabase } from '@/lib/supabase';
import { resend, EMAIL_CONFIG } from '@/lib/resend';
import { PaymentSubmittedEmail } from '@/lib/email-templates';

export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        const { orderId, transactionId } = body;

        // Update order with transaction ID
        const { data: order, error } = await supabase
            .from('orders')
            .update({
                transaction_id: transactionId,
                status: 'payment_submitted',
                payment_submitted_at: new Date().toISOString(),
            })
            .eq('id', orderId)
            .select('*, shipping_address')
            .single();

        if (error) {
            console.error('Payment submission error:', error);
            return NextResponse.json(
                { error: 'Failed to submit payment' },
                { status: 500 }
            );
        }

        // Send payment submitted email
        try {
            const orderUrl = `${process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000'}/orders/${orderId}`;
            const shippingAddress = order.shipping_address as { name: string; phone: string; address: string };

            await resend.emails.send({
                from: EMAIL_CONFIG.from,
                to: order.email,
                replyTo: EMAIL_CONFIG.replyTo,
                subject: `Payment Submitted - ${order.order_number}`,
                react: PaymentSubmittedEmail({
                    orderNumber: order.order_number,
                    customerName: shippingAddress.name,
                    transactionId,
                    total: order.total,
                    orderUrl,
                }),
            });
            console.log('Payment submitted email sent to:', order.email);
        } catch (emailError) {
            console.error('Failed to send payment submitted email:', emailError);
            // Don't fail the update if email fails
        }

        return NextResponse.json({ success: true });
    } catch (error) {
        console.error('Submit payment error:', error);
        return NextResponse.json(
            { error: 'Internal server error' },
            { status: 500 }
        );
    }
}
