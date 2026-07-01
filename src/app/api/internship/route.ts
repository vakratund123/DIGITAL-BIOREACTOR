import { NextRequest, NextResponse } from 'next/server';
import { resend } from '@/lib/resend';
import { InternshipApplicationEmail } from '@/lib/email-templates';

export async function POST(request: NextRequest) {
    try {
        console.log('=== INTERNSHIP APPLICATION SUBMITTED ===');
        const formData = await request.formData();

        const name = formData.get('name') as string;
        const email = formData.get('email') as string;
        const phone = formData.get('phone') as string;
        const college = formData.get('college') as string;
        const graduationYear = formData.get('graduationYear') as string;
        const transactionId = formData.get('transactionId') as string;
        const message = formData.get('message') as string;
        const resumeFile = formData.get('resume') as File | null;

        console.log('Applicant Details:', { name, email, phone, college, graduationYear, transactionId });

        if (!name || !email || !phone || !college || !graduationYear || !transactionId || !resumeFile) {
            return NextResponse.json(
                { error: 'All fields, including resume and Transaction ID, are required.' },
                { status: 400 }
            );
        }

        // Convert the File object to a Buffer for Resend attachment
        const bytes = await resumeFile.arrayBuffer();
        const buffer = Buffer.from(bytes);

        // Send email notification to founder
        await resend.emails.send({
            from: 'AI7 Careers <careers@ai7.co.in>',
            to: 'founder@ai7.co.in',
            replyTo: email,
            subject: `New Internship Application - ${name}`,
            react: InternshipApplicationEmail({
                name,
                email,
                phone,
                college,
                graduationYear,
                transactionId,
                message,
            }),
            attachments: [
                {
                    filename: resumeFile.name,
                    content: buffer,
                },
            ],
        });

        console.log('Internship application email sent successfully.');
        return NextResponse.json({ success: true });
    } catch (error: any) {
        console.error('Error handling internship submission:', error);
        return NextResponse.json(
            { error: 'Internal server error', details: error.message || error },
            { status: 500 }
        );
    }
}
