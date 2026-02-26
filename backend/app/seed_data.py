from datetime import datetime, timedelta

from app.models import Trace, TraceCategory


def generate_seed_traces() -> list[Trace]:
    base = datetime.utcnow() - timedelta(days=2)
    rows = [
        ("Why was I charged twice this month?", "I can help review duplicate charges and open a billing ticket.", TraceCategory.billing, 820),
        ("Can I switch from monthly to annual billing?", "Yes, you can switch plans from your billing settings.", TraceCategory.billing, 760),
        ("Where do I download my latest invoice?", "Invoices are available in Billing > Documents.", TraceCategory.billing, 680),
        ("Please refund my last payment.", "I can start a refund request and share expected timelines.", TraceCategory.refund, 910),
        ("I canceled but still got charged, I want my money back.", "I understand. I can help file a charge dispute and refund review.", TraceCategory.refund, 1040),
        ("How long do refunds take to hit my card?", "Refunds usually settle in 5-10 business days.", TraceCategory.refund, 720),
        ("I cannot log in after resetting my password.", "Let's verify your reset link and account status.", TraceCategory.account_access, 890),
        ("My MFA code is not working.", "Try backup codes or re-sync your authenticator app.", TraceCategory.account_access, 780),
        ("My account got locked after too many attempts.", "I can help you unlock it after identity verification.", TraceCategory.account_access, 870),
        ("Cancel my subscription immediately.", "I can cancel now and confirm the effective date.", TraceCategory.cancellation, 810),
        ("I need to downgrade and close the extra workspace.", "I can guide you through downgrade and cancellation options.", TraceCategory.cancellation, 860),
        ("How do I stop auto-renew?", "Disable auto-renew from subscription settings.", TraceCategory.cancellation, 700),
        ("Do you support Slack integration?", "Yes, native Slack integration is available on Pro plans.", TraceCategory.general_inquiry, 650),
        ("Where can I find API docs?", "API documentation is in the developer portal.", TraceCategory.general_inquiry, 590),
        ("Is there a free trial for teams?", "Yes, we offer a 14-day team trial.", TraceCategory.general_inquiry, 640),
        ("Can I export conversation history?", "Yes, exports are available in workspace settings.", TraceCategory.general_inquiry, 710),
        ("My card failed, can you retry payment?", "Please update your payment method and retry invoice payment.", TraceCategory.billing, 760),
        ("I was billed after I requested cancellation.", "I can check cancellation timing and billing overlap.", TraceCategory.cancellation, 980),
        ("Need refund for accidental annual upgrade.", "I can submit a refund request for plan correction.", TraceCategory.refund, 930),
        ("Login works on mobile but not desktop.", "Clear browser cache and test in private mode.", TraceCategory.account_access, 840),
        ("What features are included in Enterprise?", "Enterprise includes SSO, audit logs, and priority support.", TraceCategory.general_inquiry, 620),
        ("How can I update my billing email?", "You can change billing contacts in account settings.", TraceCategory.billing, 700),
    ]

    traces: list[Trace] = []
    for i, row in enumerate(rows):
        user_message, bot_response, category, response_time_ms = row
        traces.append(
            Trace(
                user_message=user_message,
                bot_response=bot_response,
                category=category,
                response_time_ms=response_time_ms,
                timestamp=base + timedelta(minutes=i * 11),
            )
        )
    return traces
