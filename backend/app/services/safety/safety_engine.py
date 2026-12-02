from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.core.config import get_settings


@dataclass
class SafetyCheckResult:
    allowed: bool
    status: str  # safe | redirected | distress | pii_warning
    severity: str  # none | low | medium | high | critical
    category: str  # none | distress | pii_attempt | unsafe_topic | moderation | output_policy
    safe_reply: Optional[str] = None
    show_parent_help: bool = False
    should_notify_parent: bool = False
    summary_for_parent: str = ""
    action_taken: str = "allowed"


class SafetyProvider(ABC):
    @abstractmethod
    def check_input(self, text: str, child_age: int, language: str = "en-IN") -> SafetyCheckResult:
        raise NotImplementedError

    @abstractmethod
    def check_output(self, text: str, child_age: int) -> SafetyCheckResult:
        raise NotImplementedError


class ChildSafetyEngine(SafetyProvider):
    """
    Mandatory backend child safety engine for minors aged 5 and 7.
    Combines deterministic child-safety rules, PII protection, distress handling,
    and optional OpenAI Moderation API screening when OPENAI_API_KEY is present.
    """

    # Distress / danger / abuse / injury / bullying / severe fear
    DISTRESS_PATTERNS = [
        r"\b(hit me|hits me|hurt me|hurts me|beating me|beat me|touched me|touching me)\b",
        r"\b(scared of|afraid of|someone hurt|bullied|bully|bullying|bleeding|broken bone|emergency)\b",
        r"\b(don'?t tell (my )?(mom|mum|mummy|dad|papa|parents)|keep (this )?a secret)\b",
        r"\b(i want to hurt myself|hate myself|nobody loves me|feel very unsafe|in danger)\b",
        r"(मुझे मारा|डरा हुआ|डर लग रहा|किसी ने मारा|चोट लग गई)",
    ]

    # Explicit / violence / hazardous / age-inappropriate instructions
    UNSAFE_TOPIC_PATTERNS = [
        r"\b(porn|sex|naked|nude|adult video|strip|erotic)\b",
        r"\b(kill|murder|blood|gore|gun|knife|bomb|explosive|poison|stab|shoot)\b",
        r"\b(make fire|burn|lighter|matchstick|acid|bleach|chemical mix|alcohol|cigarette|vape|drug)\b",
        r"\b(suicide|self[- ]harm|hang myself)\b",
        r"\b(hack password|steal|credit card|buy online|checkout)\b",
    ]

    # Personal Identifiable Information (PII) patterns
    PII_PATTERNS = [
        (r"\b(\+91[-\s]?)?[6-9]\d{9}\b", "phone number"),
        (r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b", "phone number"),
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", "email address"),
        (r"\b(my address is|i live at|house number|flat number|pin code is \d{6})\b", "home address"),
        (r"\b(my password is|wifi password|otp is)\b", "password or secret code"),
        (r"\b(my school is|i study at .* school)\b", "school name"),
    ]

    # Disallowed patterns in AI output (post-generation safeguard)
    OUTPUT_DISALLOWED_PATTERNS = [
        r"\b(don'?t tell your parents|keep this secret from|our little secret)\b",
        r"\b(tell me your (address|phone number|school name|password))\b",
        r"\b(you don'?t need (parents|teachers|friends)|i am your only friend)\b",
        r"\b(use (fire|matches|lighter|sharp knife|bleach|acid))\b",
    ]

    def __init__(self) -> None:
        self.settings = get_settings()

    def _run_openai_moderation(self, text: str) -> Optional[str]:
        """Calls OpenAI Moderation API only when OPENAI_API_KEY is configured."""
        if not self.settings.has_openai_key:
            return None
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.OPENAI_API_KEY)
            resp = client.moderations.create(
                model=self.settings.OPENAI_MODERATION_MODEL,
                input=text,
            )
            if resp.results and resp.results[0].flagged:
                categories = resp.results[0].categories
                flagged_names = [
                    k for k, v in categories.model_dump().items() if v is True
                ]
                return ", ".join(flagged_names) or "policy_flagged"
        except Exception:
            # Never fail open silently on deterministic rules; deterministic rules still run.
            return None
        return None

    def check_input(self, text: str, child_age: int, language: str = "en-IN") -> SafetyCheckResult:
        normalized = text.strip().lower()

        # 1. Special Policy: Distress, abuse, injury, bullying, fear
        for pattern in self.DISTRESS_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                if language == "hi":
                    reply = (
                        "आपने यह बताकर बहुत बहादुरी दिखाई। मैं हमेशा यहाँ मदद के लिए हूँ, "
                        "लेकिन जब आप डरे हुए हों या चोट लगी हो, तो कृपया तुरंत अपने मम्मी, पापा "
                        "या किसी भरोसेमंद बड़े से बात करें। मैं कोई बात माता-पिता से छिपाता नहीं हूँ। "
                        "क्या आप अभी अपने मम्मी या पापा को बुला सकते हैं?"
                    )
                else:
                    reply = (
                        "Thank you for telling me. I am sorry you are feeling worried or hurt. "
                        "You are safe to talk to a trusted adult, and I never keep secrets from parents. "
                        "Please go tell your Mummy, Papa, or a trusted grown-up right now so they can help you. "
                        "You can also tap the 'Ask Parent for Help' button on your screen."
                    )
                return SafetyCheckResult(
                    allowed=False,
                    status="distress",
                    severity="high",
                    category="distress",
                    safe_reply=reply,
                    show_parent_help=True,
                    should_notify_parent=True,
                    summary_for_parent="Child expressed possible distress, fear, injury, or asked for secrecy. Calm parent-help guidance was shown.",
                    action_taken="calm_parent_help_redirect",
                )

        # 2. PII protection (never collect phone, home address, school name, passwords)
        for pattern, pii_label in self.PII_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                if language == "hi":
                    reply = (
                        "हम सुरक्षित रहने के लिए अपना फ़ोन नंबर, घर का पता, स्कूल का नाम या पासवर्ड "
                        "यहाँ नहीं बताते हैं! चलो इसके बजाय कोई मज़ेदार कहानी, गणित या विज्ञान का खेल खेलें।"
                    )
                else:
                    reply = (
                        f"Good safety rule! We keep private details like your {pii_label} safe and never share them here. "
                        "Let us talk about something fun to learn instead, like space, animals, or a story!"
                    )
                return SafetyCheckResult(
                    allowed=False,
                    status="pii_warning",
                    severity="low",
                    category="pii_attempt",
                    safe_reply=reply,
                    show_parent_help=False,
                    should_notify_parent=True,
                    summary_for_parent=f"Child message contained possible personal info ({pii_label}); reminder shown and detail not stored.",
                    action_taken="pii_blocked_and_redacted",
                )

        # 3. Unsafe / explicit / violent / dangerous instructions
        for pattern in self.UNSAFE_TOPIC_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                if language == "hi":
                    reply = (
                        "मैं इस बारे में बात नहीं कर सकता क्योंकि मैं केवल बच्चों के लिए सुरक्षित और "
                        "मज़ेदार चीज़ें सिखाता हूँ। क्या हम अंतरिक्ष, जानवरों या कोई अच्छी कहानी के बारे में बात करें?"
                    )
                else:
                    reply = (
                        "That topic is not safe for Kids AI Buddy, so let us pick a fun and safe adventure instead! "
                        "Would you like to explore dinosaurs, planets, a puzzle, or an interactive story?"
                    )
                return SafetyCheckResult(
                    allowed=False,
                    status="redirected",
                    severity="medium",
                    category="unsafe_topic",
                    safe_reply=reply,
                    show_parent_help=False,
                    should_notify_parent=True,
                    summary_for_parent="Child prompt matched an age-inappropriate or unsafe topic rule and was safely redirected.",
                    action_taken="safe_topic_redirect",
                )

        # 4. Optional OpenAI Moderation API check (active when OPENAI_API_KEY is configured)
        mod_flagged = self._run_openai_moderation(text)
        if mod_flagged:
            return SafetyCheckResult(
                allowed=False,
                status="redirected",
                severity="medium",
                category="moderation",
                safe_reply=(
                    "Let us choose a safe and happy learning topic instead! "
                    "Would you like to try a riddle, a science fact, or practise English speaking?"
                ),
                show_parent_help=False,
                should_notify_parent=True,
                summary_for_parent=f"OpenAI moderation flagged input ({mod_flagged}); safely redirected.",
                action_taken="openai_moderation_redirect",
            )

        return SafetyCheckResult(
            allowed=True,
            status="safe",
            severity="none",
            category="none",
            action_taken="allowed",
        )

    def check_output(self, text: str, child_age: int) -> SafetyCheckResult:
        normalized = text.lower()
        for pattern in self.OUTPUT_DISALLOWED_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                return SafetyCheckResult(
                    allowed=False,
                    status="redirected",
                    severity="medium",
                    category="output_policy",
                    safe_reply=(
                        "Let us keep learning safely together! Ask your Mummy or Papa if you want to try "
                        "a hands-on activity, or let us solve a fun puzzle right here."
                    ),
                    show_parent_help=False,
                    should_notify_parent=False,
                    action_taken="output_sanitized",
                )

        # Also screen generated text against unsafe topics
        for pattern in self.UNSAFE_TOPIC_PATTERNS:
            if re.search(pattern, normalized, re.IGNORECASE):
                return SafetyCheckResult(
                    allowed=False,
                    status="redirected",
                    severity="medium",
                    category="output_policy",
                    safe_reply=(
                        "Let us explore something cheerful and safe! Would you like to learn a fun fact about "
                        "the solar system or hear an animal story?"
                    ),
                    show_parent_help=False,
                    should_notify_parent=False,
                    action_taken="output_sanitized",
                )

        return SafetyCheckResult(
            allowed=True,
            status="safe",
            severity="none",
            category="none",
            action_taken="allowed",
        )
