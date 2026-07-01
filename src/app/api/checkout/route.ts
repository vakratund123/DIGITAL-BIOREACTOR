import { NextRequest, NextResponse } from 'next/server';
import { supabase } from '@/lib/supabase';
import { PAYMENT_CONFIG } from '@/lib/payment-config';
import { resend, EMAIL_CONFIG } from '@/lib/resend';
import { OrderConfirmationEmail } from '@/lib/email-templates';

export async function POST(request: NextRequest) {
    try {
        const body = await request.json();
        const { items, customerDetails, total } = body;

        console.log('=== CHECKOUT API CALLED ===');
        console.log('Items:', JSON.stringify(items, null, 2));
        console.log('Customer Details:', JSON.stringify(customerDetails, null, 2));
        console.log('Total:', total);

        // Generate unique order number
        const orderNumber = `AI7-${Date.now()}-${Math.random().toString(36).substr(2, 9).toUpperCase()}`;

        const orderData = {
            order_number: orderNumber,
            email: customerDetails.email,
            total: total,
            status: 'pending',
            shipping_address: {
                name: customerDetails.name,
                phone: customerDetails.phone,
                address: customerDetails.address,
            },
        };

        console.log('Attempting to insert order:', JSON.stringify(orderData, null, 2));

        // Create order in database
        const { data: order, error: orderError } = await supabase
            .from('orders')
            .insert(orderData)
            .select()
            .single();

        if (orderError) {
            console.error('=== ORDER CREATION ERROR ===');
            console.error('Error code:', orderError.code);
            console.error('Error message:', orderError.message);
            console.error('Error details:', orderError.details);
            console.error('Error hint:', orderError.hint);
            console.error('Full error:', JSON.stringify(orderError, null, 2));
            return NextResponse.json(
                { error: 'Failed to create order', details: orderError.message },
                { status: 500 }
            );
        }

        console.log('Order created successfully:', order.id);

        // Create order items
        const orderItems = items.map((item: any) => ({
            order_id: order.id,
            product_id: item.id,
            product_name: item.name,
            quantity: item.quantity,
            price_at_purchase: item.price,
            size: item.size,
            color: item.color,
        }));

        const { error: itemsError } = await supabase
            .from('order_items')
            .insert(orderItems);

        if (itemsError) {
            console.error('Order items error:', itemsError);
            // Rollback order creation
            await supabase.from('orders').delete().eq('id', order.id);
            return NextResponse.json(
                { error: 'Failed to create order items' },
                { status: 500 }
            );
        }

        // Send order confirmation email
        try {
            const orderUrl = `${process.env.NEXT_PUBLIC_APP_URL || 'https://www.ai7.co.in'}/orders/${order.id}`;

            await resend.emails.send({
                from: EMAIL_CONFIG.from,
                to: customerDetails.email,
                replyTo: EMAIL_CONFIG.replyTo,
                subject: `Order Confirmation - ${orderNumber}`,
                react: OrderConfirmationEmail({
                    orderNumber,
                    customerName: customerDetails.name,
                    items: items.map((item: any) => ({
                        name: item.name,
                        quantity: item.quantity,
                        price: item.price,
                        color: item.color,
                        size: item.size,
                    })),
                    total,
                    orderUrl,
                    upiId: PAYMENT_CONFIG.upiId,
                }),
            });
            console.log('Order confirmation email sent to:', customerDetails.email);
        } catch (emailError) {
            console.error('Failed to send order confirmation email:', emailError);
            // Don't fail the order if email fails
        }

        return NextResponse.json({
            success: true,
            orderId: order.id,
            orderNumber: order.order_number,
        });
    } catch (error) {
        console.error('Checkout error:', error);
        return NextResponse.json(
            { error: 'Internal server error' },
            { status: 500 }
        );
    }
}
