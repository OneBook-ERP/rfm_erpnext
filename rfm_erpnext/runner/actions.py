"""What to do about each segment. Segments a profile adds fall back to a generic review."""

URGENT_SEGMENTS = ("At Risk", "Cannot Lose Them")
URGENT_DUE_DAYS = 2
STANDARD_DUE_DAYS = 7

RECOMMENDED_ACTIONS = {
	"Champions": "Reward and ask for a referral. Do not discount.",
	"Loyal Customers": "Upsell or cross-sell and offer the loyalty programme.",
	"Potential Loyalists": "Nudge a repeat purchase or offer membership.",
	"New Customers": "Send a welcome message and a second-order incentive.",
	"At Risk": "Run a win-back now with a personal call or offer.",
	"Cannot Lose Them": "Account manager reaches out personally this week.",
	"Hibernating": "Low-cost reactivation message, then stop spending on them.",
	"Lost": "Make one last win-back attempt, then suppress.",
}
DEFAULT_ACTION = "Review the account and decide the next step."


def recommended_action(segment: str) -> str:
	return RECOMMENDED_ACTIONS.get(segment, DEFAULT_ACTION)


def due_days(segment: str) -> int:
	return URGENT_DUE_DAYS if segment in URGENT_SEGMENTS else STANDARD_DUE_DAYS
