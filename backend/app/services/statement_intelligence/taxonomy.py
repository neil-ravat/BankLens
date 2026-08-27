"""Versioned, explainable taxonomy for Indian bank-statement narrations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SignalRule:
    code: str
    category: str
    subcategory: str
    intent: str
    direction: str
    patterns: tuple[str, ...]
    confidence: float


CLASSIFIER_VERSION = "rules-v1"

# Ordered from high-specificity risk events to broad merchant categories.
SIGNAL_RULES: tuple[SignalRule, ...] = (
    SignalRule("RETURN", "repayment_risk", "returned_payment", "Failed or returned payment", "any", ("nach return", "ach return", "ecs return", "emi bounce", "cheque return", "insufficient fund", "mandate fail"), 0.99),
    SignalRule("EMI", "obligation", "emi", "Recurring loan instalment", "debit", (" emi ", "loan emi", "ach d", "nach debit", "ecs debit", "loan repayment"), 0.96),
    SignalRule("CARD", "obligation", "credit_card", "Credit-card repayment", "debit", ("credit card", "card payment", "cc payment", "hdfcbank cc", "icici card", "sbi card"), 0.95),
    SignalRule("BNPL", "obligation", "bnpl", "Buy-now-pay-later repayment", "debit", ("simpl", "lazypay", "zestmoney", "amazon pay later", "flipkart pay later", "postpe", "slice"), 0.95),
    SignalRule("SALARY", "income", "salary", "Recurring salaried income", "credit", ("salary", "payroll", "sal cr", "salary credit", "neft cr sal"), 0.98),
    SignalRule("BUSINESS", "income", "business", "Business or professional receipt", "credit", ("invoice", "merchant settlement", "razorpay settlement", "cashfree settlement", "pos settlement", "business receipt", "client payment"), 0.91),
    SignalRule("RENT_IN", "income", "rental", "Rental income", "credit", ("rent received", "rental income", "rent cr"), 0.94),
    SignalRule("INTEREST", "income", "interest", "Interest or investment income", "credit", ("interest credit", "int cr", "dividend", "redemption"), 0.93),
    SignalRule("LOAN_IN", "financing", "loan_disbursement", "Loan proceeds, not operating income", "credit", ("loan disbursement", "loan credited", "personal loan disb", "consumer loan"), 0.97),
    SignalRule("CASH_IN", "cash", "cash_deposit", "Cash deposit", "credit", ("cash deposit", "cash dep", "cdm deposit", "by cash"), 0.98),
    SignalRule("CASH_OUT", "cash", "cash_withdrawal", "Cash withdrawal", "debit", ("cash withdrawal", "atm wdl", "atm cash", "self withdrawal"), 0.98),
    SignalRule("RENT_OUT", "essential_expense", "rent", "Housing rent", "debit", ("house rent", "rent payment", "rent debit", "nobroker rent"), 0.93),
    SignalRule("UTILITY", "essential_expense", "utilities", "Utility or telecom payment", "debit", ("electricity", "bescom", "adani electricity", "tata power", "water bill", "gas bill", "broadband", "jio", "airtel", "vodafone"), 0.90),
    SignalRule("INSURANCE", "protection", "insurance", "Insurance premium", "debit", ("insurance", "lic premium", "policy premium"), 0.94),
    SignalRule("MEDICAL", "essential_expense", "medical", "Medical or pharmacy expense", "debit", ("hospital", "pharmacy", "medical", "apollo", "practo"), 0.89),
    SignalRule("EDUCATION", "essential_expense", "education", "Education expense", "debit", ("school fee", "college fee", "tuition", "education fee", "university"), 0.91),
    SignalRule("INVEST", "investment", "investment", "Investment contribution", "debit", ("mutual fund", "sip", "zerodha", "groww", "upstox", "demat", "fixed deposit"), 0.92),
    SignalRule("GAMBLING", "high_risk_spend", "gaming_or_betting", "Gaming or betting expenditure", "debit", ("dream11", "rummy", "betway", "stake", "gaming wallet", "poker"), 0.97),
    SignalRule("FOOD", "discretionary_expense", "food", "Food delivery or dining", "debit", ("swiggy", "zomato", "restaurant", "cafe", "food"), 0.88),
    SignalRule("SHOPPING", "discretionary_expense", "shopping", "Retail or online shopping", "debit", ("amazon", "flipkart", "myntra", "ajio", "shopping"), 0.86),
    SignalRule("TRAVEL", "discretionary_expense", "travel", "Travel or mobility expense", "debit", ("uber", "ola", "irctc", "makemytrip", "air india", "indigo", "hotel"), 0.88),
    SignalRule("BANK_FEE", "financial_charge", "bank_charge", "Bank fee or penalty", "debit", ("bank charge", "annual fee", "penalty", "late fee", "sms charge"), 0.94),
    SignalRule("SELF_XFER", "transfer", "self_transfer", "Transfer between own accounts", "any", ("self transfer", "own account", "sweep transfer"), 0.95),
    SignalRule("REFUND", "non_income_credit", "refund", "Refund or reversal", "credit", ("refund", "reversal", "cashback"), 0.91),
)

GENERIC_TRANSFER_PATTERNS = ("upi", "neft", "imps", "rtgs", "fund transfer")
