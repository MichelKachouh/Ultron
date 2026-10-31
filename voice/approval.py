"""Non-interactive default for the standalone voice console.

The desktop supplies its existing explicit approval dialog instead. Speech is
never an approval channel, and a worker never competes for console stdin.
"""
class DenyVoiceApproval:
    def resolve(self, request, manager, cancellation_token=None):
        outcome = "cancel" if cancellation_token and cancellation_token.cancelled else "deny"
        return manager.submit_decision(request.request_id, outcome)
