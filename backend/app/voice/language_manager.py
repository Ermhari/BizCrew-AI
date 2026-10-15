"""Language detection, code-mix handling, goal normalization, and natural spoken response generation."""

import re
from typing import Dict, Any, Optional, Tuple, List
from backend.app.core.logging import get_logger

logger = get_logger("LanguageManager")

# Tamil Unicode range: U+0B80 to U+0BFF
TAMIL_CHAR_PATTERN = re.compile(r"[\u0B80-\u0BFF]")

# Common Thanglish vocabulary markers
THANGLISH_KEYWORDS = {
    "pannu", "pannunga", "panniten", "panniyachu", "pannidu", "pannidunga",
    "irukku", "epdi", "eppadi", "indha", "intha", "enna", "pathi", "paaru",
    "paarkkanum", "eduthu", "thevai", "vendam", "vendaam", "machan", "sollinga",
    "sollu", "sollidu", "kudukka", "kudu", "pottu", "parunga", "mudiyuma",
    "mudiyum", "romba", "konjam", "nalla", "illai", "aama", "kuda", "kooda",
    "la", "oda", "kitta", "nu", "thaan", "kekkaru", "rendu", "seri", "anna",
    "avlo", "theriyuma", "yethavathu", "edhavadhu", "katunga", "situation"
}

# Explicit language switch command patterns
SWITCH_PATTERNS = [
    (re.compile(r"\b(speak in english|switch to english|english[\s\-_]*la\s+(?:pesu|sollu)|in english)\b", re.IGNORECASE), "en"),
    (re.compile(r"\b(speak in tamil|switch to tamil|tamil[\s\-_]*la\s+(?:pesu|sollu)|தமிழில்\s+(?:பேசு|சொல்))\b", re.IGNORECASE), "ta"),
    (re.compile(r"\b(speak in thanglish|switch to thanglish|thanglish[\s\-_]*la\s+(?:pesu|sollu)|tanglish|tamil\s+english[\s\-_]*la\s+pesu)\b", re.IGNORECASE), "thanglish"),
]


class LanguageManager:
    """Manages language identification, Tamil-English code-mix normalization, and natural spoken response localization."""

    def __init__(self):
        pass

    def detect_language(self, text: str) -> str:
        """Detects whether text is pure Tamil (ta), English (en), or Tamil-English code-mix (thanglish)."""
        if not text or not text.strip():
            return "thanglish"

        cleaned = text.strip()

        # 1. Check for Tamil script characters
        tamil_chars = len(TAMIL_CHAR_PATTERN.findall(cleaned))
        total_chars = len(re.sub(r"\s+", "", cleaned))
        if total_chars > 0 and (tamil_chars / total_chars) > 0.25:
            return "ta"

        # 2. Check for Tamil-English vocabulary markers in Roman script
        words = [w.lower().strip(".,?!:;\"'") for w in cleaned.split()]
        thanglish_count = sum(1 for w in words if w in THANGLISH_KEYWORDS)

        if thanglish_count > 0:
            return "thanglish"

        # 3. Check for typical Tamil morphological suffixes (e.g., -ku, -la, -um, -ah, -aa)
        tamil_suffixes = ("-ku", "-la", "-um", "-ah", "-aa", "ku", "um")
        for w in words:
            if any(w.endswith(sfx) and len(w) > len(sfx) + 2 for sfx in ("-ku", "-la", "-um", "-ah")):
                return "thanglish"

        return "en"

    def check_explicit_language_switch(self, text: str) -> Optional[str]:
        """Checks if user is explicitly commanding to switch active conversation language."""
        if not text:
            return None
        for pattern, lang_code in SWITCH_PATTERNS:
            if pattern.search(text):
                return lang_code
        return None

    def resolve_effective_language(
        self,
        input_text: str,
        user_preference: Optional[str] = "thanglish",
        session_active_language: Optional[str] = None
    ) -> Tuple[str, str]:
        """Resolves (input_language, response_language) given text and preferences."""
        detected = self.detect_language(input_text)
        explicit_switch = self.check_explicit_language_switch(input_text)

        pref = (user_preference or "thanglish").lower().strip()
        if explicit_switch:
            return detected, explicit_switch

        if pref in ("ta", "tamil"):
            return detected, "ta"
        elif pref in ("en", "english"):
            return detected, "en"
        elif pref in ("thanglish", "tamil + english", "tamil_english"):
            return detected, "thanglish"
        else:
            # Auto preference: default to Tamil-English mixed unless pure Tamil or explicit English
            resp_lang = detected if detected in ("ta", "thanglish", "en") else (session_active_language or "thanglish")
            return detected, resp_lang

    def normalize_goal(self, raw_input: str, detected_language: str) -> str:
        """Normalizes Tamil or Tamil-English mixed input into a language-neutral natural business goal."""
        cleaned = raw_input.strip()
        lowered = cleaned.lower()

        # Handle explicit language commands
        if self.check_explicit_language_switch(cleaned):
            return cleaned

        # 1. Thanglish / Tamil-English Mixed Normalization
        if detected_language == "thanglish" or any(k in lowered for k in THANGLISH_KEYWORDS) or detected_language == "en":
            # Sales check: "Machan, indha month sales epdi?", "Indha month sales epdi irukku?", "Show me this month's sales."
            if ("sales" in lowered or "revenue" in lowered or "viṟpanai" in lowered) and (
                "epdi" in lowered or "eppadi" in lowered or "check" in lowered or "katunga" in lowered or 
                "paru" in lowered or "sollinga" in lowered or "sollu" in lowered or "machan" in lowered or
                "show" in lowered or "tell" in lowered or "what" in lowered or "how" in lowered or
                "this month" in lowered or "current month" in lowered
            ):
                if "compare" in lowered or "last month" in lowered or "munthaiya" in lowered:
                    return "Analyze sales for the current month and compare with last month revenue trend."
                return "Analyze sales for the current month."

            # Profit check: "Profit um sollu", "Profit um check pannu", "Profit?"
            if "profit" in lowered and ("check" in lowered or "pannu" in lowered or "sollu" in lowered or "paru" in lowered or "um" in lowered or len(lowered.split()) <= 2):
                return "Analyze profit margins and compute net revenue."

            # Stock situation phrase: "Konjam stock situation sollu", "Stock situation sollu"
            if ("stock" in lowered or "inventory" in lowered) and ("situation" in lowered or "konjam" in lowered):
                return "Check low-stock products."

            # Low stock items check only: "Low stock items um check pannu", "Low stock check pannu"
            if ("low stock" in lowered or "low-stock" in lowered or "kuraintha" in lowered) and ("reorder" not in lowered and "order" not in lowered):
                return "Check low-stock products."

            # Reorder list ready: "Reorder list ready pannu", "Reorder list prepare pannu"
            if ("reorder" in lowered or "list" in lowered) and ("ready" in lowered or "prepare" in lowered or "pannu" in lowered) and ("place" not in lowered and "supplier order" not in lowered):
                return "Check low-stock products and prepare a reorder list."

            # Supplier order place (Consequential): "Supplier order ready pannidu", "Supplier order pannidu", "Supplier order place pannu"
            if "supplier" in lowered and ("order" in lowered or "place" in lowered or "pannidu" in lowered or "anuppu" in lowered):
                return "Place supplier order for replenishment."

            # Customer message prepare: "Customer-ku message prepare pannu", "Customer offer ready pannu"
            if "customer" in lowered and ("message" in lowered or "offer" in lowered or "discount" in lowered) and ("prepare" in lowered or "ready" in lowered or "pannu" in lowered):
                return "Identify inactive customers, create promotional offer, and prepare message batch."

            # Inactive customer detection: "Inactive customers check pannu"
            if "inactive" in lowered and "customer" in lowered:
                return "Identify inactive customers who have not purchased recently."

            # Ambiguous customer query: "Customer pathi something pannu", "Customer pathi edhavadhu pannu"
            if "customer" in lowered and ("something" in lowered or "edhavadhu" in lowered or "yethavathu" in lowered or "pathi" in lowered):
                return "Do something about customers."

            # Ambiguous update query: "Adha update pannu", "Update pannu", "Adha maathu"
            if ("update" in lowered or "maathu" in lowered or "maaththu" in lowered) and ("adha" in lowered or "adhu" in lowered or len(lowered.split()) <= 3):
                return "Update item details."

        # 2. Pure Tamil Normalization
        if detected_language == "ta":
            if "விற்பனை" in lowered and ("எப்படி" in lowered or "காட்டு" in lowered or "சரிபார்" in lowered or "சொல்" in lowered):
                if "முந்தைய" in lowered or "ஒப்பிடு" in lowered:
                    return "Analyze sales for the current month and compare with last month revenue trend."
                return "Analyze sales for the current month."

            if ("குறைவாக" in lowered or "இருப்பு" in lowered) and "பொருட்கள்" in lowered:
                if "ஆர்டர்" in lowered or "மறுஆர்டர்" in lowered:
                    return "Place supplier order for replenishment."
                return "Check low-stock products and prepare a supplier reorder list."

            if "லாபம்" in lowered:
                return "Analyze profit margins and compute net revenue."

            if "வாடிக்கையாளர்" in lowered and ("செயலற்ற" in lowered or "பார்த்து" in lowered):
                return "Identify inactive customers and create promotional offer."

            if "சப்ளையர்" in lowered and "ஆர்டர்" in lowered:
                return "Place supplier order for replenishment."

        return cleaned

    def format_spoken_response(
        self,
        response_language: str,
        goal_summary: str,
        workflow_status: str,
        action_class: Optional[str] = None,
        approval_required: bool = False,
        verification_status: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> Tuple[str, str]:
        """Generates (text_response, speakable_response) in natural spoken Tamil-English employee style.
        
        Personality: Calm, short (1-3 sentences), practical, respectful, natural Chennai business employee.
        Hides all internal technical terms (agent IDs, tool names, capabilities, DAG, schemas).
        """
        details = details or {}
        lang = response_language.lower()
        g_low = goal_summary.lower()

        # Case 1: Approval Required (e.g. Consequential Supplier Order or Message Batch)
        if approval_required or workflow_status == "WAITING_APPROVAL":
            amount_str = details.get("amount_formatted")
            amount_clause_ta = f" மொத்தம் {amount_str}." if amount_str else ""
            amount_clause_te = f" Total {amount_str}." if amount_str else ""
            amount_clause_en = f" Total {amount_str}." if amount_str else ""
            if "supplier" in g_low or "order" in g_low or action_class == "money":
                if lang == "ta":
                    text = f"சப்ளையர் ஆர்டர் தயார்.{amount_clause_ta} Place பண்ண உங்கள் approval வேணும்."
                    speak = f"சப்ளையர் ஆர்டர் தயார்.{amount_clause_ta} Place பண்ண உங்கள் approval வேணும்."
                elif lang == "thanglish":
                    text = f"Supplier order ready.{amount_clause_te} Place panna unga approval venum."
                    speak = f"Supplier order ready.{amount_clause_te} Place panna unga approval venum."
                else:
                    text = f"Supplier order is ready.{amount_clause_en} Owner approval is required to place it."
                    speak = f"Supplier order is ready.{amount_clause_en} Need your approval to place it."
            else:
                if lang == "ta":
                    text = "Action draft தயார். இதை அனுப்ப உங்கள் approval வேணும்."
                    speak = "Action draft தயார். இதை அனுப்ப உங்கள் approval வேணும்."
                elif lang == "thanglish":
                    text = "Action draft ready. Proceed panna unga approval venum."
                    speak = "Action draft ready. Proceed panna unga approval venum."
                else:
                    text = "Action draft is ready. Owner approval is required before proceeding."
                    speak = "Action draft is ready. Need your approval to proceed."
            return text, speak

        # Case 2: Clarification Required (Conversational, targeted choices)
        if workflow_status == "NEEDS_CLARIFICATION":
            clarif_q = details.get("clarification_question")
            if "customer" in g_low or "வாடிக்கையாளர்" in g_low:
                if lang == "ta":
                    text = "வாடிக்கையாளர் பற்றி என்ன check பண்ணனும்? Inactive customers-aa, purchase history-aa, இல்ல customer segment-aa?"
                    speak = text
                elif lang == "thanglish":
                    text = "Customer pathi enna check pannanum? Inactive customers-aa, purchase history-aa, illa customer segment-aa?"
                    speak = text
                else:
                    text = "What would you like to check about customers? Inactive buyers, purchase history, or customer segments?"
                    speak = text
            elif "update" in g_low or "மாற்று" in g_low or "புதுப்பி" in g_low or "item" in g_low:
                if lang == "ta":
                    text = "எந்த item update பண்ணனும்? Product details-ஆ, இல்ல inventory quantity-ஆ?"
                    speak = text
                elif lang == "thanglish":
                    text = "Endha item update pannanum? Product details-a, illa inventory quantity-a?"
                    speak = text
                else:
                    text = "Which item should be updated? Product details or inventory quantity?"
                    speak = text
            else:
                if lang == "ta":
                    text = clarif_q or "இதுல என்ன விவரம் சரிபார்க்க வேண்டும் என்று சொல்ல முடியுமா?"
                    speak = text
                elif lang == "thanglish":
                    text = clarif_q or "Idhula enna details check pannanum nu konjam sollunga."
                    speak = text
                else:
                    text = clarif_q or "Could you clarify what specific details you would like to inspect?"
                    speak = text
            return text, speak

        # Case 3: Completed Workflows
        if workflow_status == "COMPLETED":
            # Approved order execution completion
            if details.get("approval_executed") or ("supplier" in g_low and ("order" in g_low or "place" in g_low)):
                if lang == "ta":
                    text = "Done. சப்ளையர் ஆர்டர் place பண்ணிட்டேன். Result verify பண்ணியாச்சு."
                    speak = "Done. சப்ளையர் ஆர்டர் place பண்ணிட்டேன். Result verify பண்ணியாச்சு."
                elif lang == "thanglish":
                    text = "Done. Supplier order place panniten. Result verify panniyachu."
                    speak = "Done. Supplier order place panniten. Result verify panniyachu."
                else:
                    text = "Done. Supplier order has been placed. Results independently verified."
                    speak = "Done. Supplier order placed. Results verified."
                return text, speak

            # Profit check: "Profit um sollu"
            if "profit" in g_low:
                profit_val = details.get("profit")
                margin_val = details.get("margin")
                if profit_val is None:
                    if lang == "ta":
                        text = "லாப விவரங்கள் கிடைக்கவில்லை."
                        speak = text
                    elif lang == "thanglish":
                        text = "Profit details kidaikkala. Data illai."
                        speak = text
                    else:
                        text = "Profit metrics are currently unavailable."
                        speak = text
                else:
                    margin_clause = f" Margin around {margin_val}." if margin_val else ""
                    if lang == "ta":
                        text = f"Profit {profit_val}.{margin_clause}"
                        speak = f"Profit {profit_val}.{margin_clause}"
                    elif lang == "thanglish":
                        text = f"Profit {profit_val}.{margin_clause}"
                        speak = f"Profit {profit_val}.{margin_clause}"
                    else:
                        text = f"Profit is {profit_val}{' with a margin of ' + margin_val if margin_val else ''}."
                        speak = f"Profit is {profit_val}{', margin around ' + margin_val if margin_val else ''}."
                return text, speak

            # Sales check: "Indha month sales epdi?"
            if "sales" in g_low or "revenue" in g_low:
                revenue = details.get("revenue")
                trend = details.get("trend")
                if revenue is None:
                    if lang == "ta":
                        text = "விற்பனை விவரங்கள் கிடைக்கவில்லை."
                        speak = text
                    elif lang == "thanglish":
                        text = "Sales details kidaikkala."
                        speak = text
                    else:
                        text = "Sales figures are currently unavailable."
                        speak = text
                else:
                    trend_clause_ta = f" Last month compare பண்ணா {trend} increase இருக்கு." if trend else ""
                    trend_clause_te = f" Last month compare panna {trend} increase irukku." if trend else ""
                    trend_clause_en = f" Compared to last month, there is a {trend} increase." if trend else ""
                    if lang == "ta":
                        text = f"இந்த month sales {revenue}.{trend_clause_ta}"
                        speak = f"இந்த month sales {revenue}.{trend_clause_ta}"
                    elif lang == "thanglish":
                        text = f"Indha month sales {revenue}.{trend_clause_te}"
                        speak = f"Indha month sales {revenue}.{trend_clause_te}"
                    else:
                        text = f"This month's sales are {revenue}.{trend_clause_en}"
                        speak = f"This month's sales are {revenue}{', up ' + trend if trend else ''}."
                return text, speak

            # Low stock check / Reorder draft: "Low stock items um check pannu", "Reorder list ready pannu"
            if "low stock" in g_low or "reorder" in g_low or "stock" in g_low:
                count = details.get("low_stock_count")
                if count is None:
                    if lang == "ta":
                        text = "இருப்பு விவரங்கள் கிடைக்கவில்லை."
                        speak = text
                    elif lang == "thanglish":
                        text = "Stock details kidaikkala."
                        speak = text
                    else:
                        text = "Stock details are currently unavailable."
                        speak = text
                else:
                    if lang == "ta":
                        text = f"{count} products low stock-ல இருக்கு. Reorder list ready பண்ணிட்டேன்."
                        speak = f"{count} products low stock-ல இருக்கு. Reorder list ready பண்ணிட்டேன்."
                    elif lang == "thanglish":
                        text = f"{count} products low stock-la irukku. Reorder list ready panniten."
                        speak = f"{count} products low stock-la irukku. Reorder list ready panniten."
                    else:
                        text = f"{count} products are low in stock. Reorder replenishment list is ready."
                        speak = f"{count} products are low in stock. Reorder list is ready."
                return text, speak

            # Customer analysis & message draft: "Customer-ku message prepare pannu"
            if "customer" in g_low or "offer" in g_low or "message" in g_low:
                cust_count = details.get("customer_count")
                if cust_count is None:
                    if lang == "ta":
                        text = "வாடிக்கையாளர் விவரங்கள் கிடைக்கவில்லை."
                        speak = text
                    elif lang == "thanglish":
                        text = "Customer details kidaikkala."
                        speak = text
                    else:
                        text = "Customer metrics are currently unavailable."
                        speak = text
                else:
                    if lang == "ta":
                        text = f"{cust_count} inactive customers identify பண்ணிட்டேன். Offer message draft ready."
                        speak = f"{cust_count} inactive customers identify பண்ணிட்டேன். Offer message draft ready."
                    elif lang == "thanglish":
                        text = f"{cust_count} inactive customers identify panniten. Offer message draft ready."
                        speak = f"{cust_count} inactive customers identify panniten. Offer message draft ready."
                    else:
                        text = f"Identified {cust_count} inactive customers. Offer message draft is ready."
                        speak = f"I identified {cust_count} inactive customers and prepared the offer message draft."
                return text, speak

            # Default generic completed
            if lang == "ta":
                text = "Done. Result verify பண்ணியாச்சு."
                speak = "Done. Result verify பண்ணியாச்சு."
            elif lang == "thanglish":
                text = "Done. Result verify panniyachu."
                speak = "Done. Result verify panniyachu."
            else:
                text = "Done. Task completed and result verified."
                speak = "Done. Results verified."
            return text, speak

        # Case 4: Failed Workflow
        if workflow_status == "FAILED":
            err = details.get("error_message") or "Check panna mudiyala"
            if lang == "ta":
                text = f"மன்னிக்கவும், இதை முடிக்க முடியல: {err}"
                speak = "மன்னிக்கவும், இதை முடிக்க முடியல."
            elif lang == "thanglish":
                text = f"Sorry, idhu complete panna mudiyala: {err}"
                speak = "Sorry, complete panna mudiyala. Konjam check pannunga."
            else:
                text = f"I could not complete this request: {err}"
                speak = "Sorry, I could not complete this request."
            return text, speak

        # Default in-progress
        return "Check pannuren...", "Check pannuren."

