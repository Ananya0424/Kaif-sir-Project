from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.core.config import get_settings
from app.services.ai.prompt_library import build_system_prompt, classify_intent
from app.services.content.language_catalog import get_language_spec


@dataclass
class AIGeneratedReply:
    reply_text: str
    provider_mode: str  # openai | mock
    intent: str
    follow_up_prompts: List[str] = field(default_factory=list)
    grammar_tip: Optional[str] = None
    hint: Optional[str] = None


class AIResponseProvider(ABC):
    @abstractmethod
    def generate(
        self,
        child_name: str,
        child_age: int,
        age_group: str,
        module_slug: str,
        message: str,
        reply_language: str,
        regional_language_code: str,
        learning_level: str,
        history: List[Dict[str, str]],
        lesson_context: Optional[str] = None,
    ) -> AIGeneratedReply:
        raise NotImplementedError


class OpenAIResponseProvider(AIResponseProvider):
    """Real OpenAI Chat Completions provider (used when OPENAI_API_KEY is configured)."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(
        self,
        child_name: str,
        child_age: int,
        age_group: str,
        module_slug: str,
        message: str,
        reply_language: str,
        regional_language_code: str,
        learning_level: str,
        history: List[Dict[str, str]],
        lesson_context: Optional[str] = None,
    ) -> AIGeneratedReply:
        from openai import OpenAI

        intent = classify_intent(message, module_slug)
        system_prompt = build_system_prompt(
            child_name=child_name,
            child_age=child_age,
            age_group=age_group,
            module_slug=module_slug,
            reply_language=reply_language,
            regional_language_code=regional_language_code,
            intent=intent,
            learning_level=learning_level,
            lesson_context=lesson_context,
        )

        messages = [{"role": "system", "content": system_prompt}]
        for item in history[-6:]:
            role = "assistant" if item["role"] == "assistant" else "user"
            messages.append({"role": role, "content": item["content"]})
        messages.append({"role": "user", "content": message})

        client = OpenAI(api_key=self.settings.OPENAI_API_KEY)
        max_tokens = 150 if age_group == "little_explorer" else 260
        completion = client.chat.completions.create(
            model=self.settings.OPENAI_CHAT_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=max_tokens,
        )
        reply = (completion.choices[0].message.content or "").strip()
        follow_ups = _suggest_follow_ups(module_slug, age_group, reply_language)
        return AIGeneratedReply(
            reply_text=reply,
            provider_mode="openai",
            intent=intent,
            follow_up_prompts=follow_ups,
        )


class EducationalMockAIProvider(AIResponseProvider):
    """
    Transparent Educational Mock Mode provider.
    Clearly reports provider_mode="mock" so users and parents always know when
    OPENAI_API_KEY is not configured, while providing genuinely age-differentiated,
    pedagogically sound, multilingual responses for testing and offline-ready demos.
    """

    GENTLE_GRAMMAR_CORRECTIONS = [
        (r"\bi goed\b", "I went", "We use 'went' for something that already happened!"),
        (r"\bi eated\b", "I ate", "For past tense of eat, we say 'ate'!"),
        (r"\bi runned\b", "I ran", "For past tense of run, we say 'ran'!"),
        (r"\bi seed\b", "I saw", "We say 'I saw' when we saw something earlier!"),
        (r"\bhe don'?t\b", "he doesn't", "With 'he' or 'she', we use 'doesn't'!"),
        (r"\bshe have\b", "she has", "With 'he' or 'she', we say 'has'!"),
    ]

    def generate(
        self,
        child_name: str,
        child_age: int,
        age_group: str,
        module_slug: str,
        message: str,
        reply_language: str,
        regional_language_code: str,
        learning_level: str,
        history: List[Dict[str, str]],
        lesson_context: Optional[str] = None,
    ) -> AIGeneratedReply:
        intent = classify_intent(message, module_slug)
        lower = message.lower().strip()
        is_young = age_group == "little_explorer" or child_age <= 5
        follow_ups = _suggest_follow_ups(module_slug, age_group, reply_language)

        # 1. Polite English Grammar Correction (High-priority feature from prompt)
        for pattern, corrected, tip in self.GENTLE_GRAMMAR_CORRECTIONS:
            if re.search(pattern, lower):
                fixed_sentence = re.sub(pattern, corrected, message, flags=re.IGNORECASE)
                reply = (
                    f"Very good, {child_name}! You shared a lovely thought with me. "
                    f"We usually say, \"{fixed_sentence}.\" Can you say it with me?"
                )
                return AIGeneratedReply(
                    reply_text=reply,
                    provider_mode="mock",
                    intent="english_practice",
                    follow_up_prompts=["Repeat the sentence", "Try another sentence", "Learn a new word"],
                    grammar_tip=tip,
                )

        # 2. Hindi response mode
        if reply_language == "hi":
            if "dinosaur" in lower or "डायनासोर" in lower:
                reply = (
                    f"वाह {child_name}! डायनासोर बहुत समय पहले धरती पर रहने वाले अद्भुत जानवर थे। "
                    "कुछ डायनासोर बहुत बड़े थे और कुछ छोटे थे। क्या आप टी-रेक्स के बारे में जानना चाहेंगे?"
                    if is_young
                    else f"बहुत अच्छा सवाल, {child_name}! डायनासोर करोड़ों साल पहले धरती पर रहते थे। "
                    "वैज्ञानिक उनके जीवाश्म (fossils) से उनके बारे में जानते हैं। क्या आप जानते हैं कि कुछ डायनासोर सिर्फ पौधे खाते थे? बताइए क्यों?"
                )
            elif "planet" in lower or "solar" in lower or "ग्रह" in lower:
                reply = (
                    f"चलो अंतरिक्ष की सैर करें, {child_name}! सूरज के चारों ओर 8 ग्रह घूमते हैं। हमारी पृथ्वी (Earth) पर पानी और पेड़ हैं। आपका पसंदीदा ग्रह कौन सा है?"
                )
            else:
                reply = (
                    f"शाबाश {child_name}! आपने पूछा: \"{message}\". "
                    + (
                        "यह बहुत मज़ेदार बात है! चलो इसे आसान तरीके से समझते हैं। क्या आप इसका एक उदाहरण बता सकते हैं?"
                        if is_young
                        else "बहुत बढ़िया सोच! क्या आप पहले अपना अंदाज़ा बताएँगे कि ऐसा क्यों होता होगा? फिर हम साथ में इसे समझेंगे!"
                    )
                )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent=intent,
                follow_up_prompts=["हिंदी में और बताओ", "अंग्रेजी में समझाओ", "एक सवाल पूछो"],
            )

        # 3. Configured Regional Indian Language response mode (extensible, not hardcoded!)
        if reply_language != "en-IN":
            reg_spec = get_language_spec(reply_language)
            reply = (
                f"{reg_spec['greeting']} {child_name}! {reg_spec['praise']} "
                f"({reg_spec['name']} mode) You asked about \"{message}\". "
                + (
                    "Let us learn one new word together in simple steps! Ready for a fun question?"
                    if is_young
                    else "Let us explore the reason behind it step by step. What do you think happens first?"
                )
            )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent=intent,
                follow_up_prompts=[f"Continue in {reg_spec['name']}", "Switch to English", "Switch to Hindi"],
            )

        # 4. Indian English — Topic & Module specific age-adapted pedagogy
        if "dinosaur" in lower:
            if is_young:
                reply = (
                    "A dinosaur was an amazing animal that lived on Earth a very long time ago. "
                    "Some dinosaurs were very big, and some were small! Would you like to learn about the T-Rex?"
                )
            else:
                reply = (
                    "Dinosaurs were reptiles that lived on Earth millions of years ago, long before humans! "
                    "Scientists learn about them by studying fossils preserved in rocks. Some were plant-eaters (herbivores) like Triceratops, "
                    "and others were meat-eaters (carnivores) like T-Rex. Why do you think herbivores needed flat teeth?"
                )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="information",
                follow_up_prompts=["Tell me about T-Rex", "What are fossils?", "Ask me a dinosaur quiz"],
            )

        if any(w in lower for w in ["planet", "solar system", "sun", "moon", "space", "mars", "earth"]):
            if is_young:
                reply = (
                    f"Ooh, space is exciting, {child_name}! The Sun is a giant glowing star that keeps Earth warm. "
                    "Earth is our home planet with blue oceans and green trees! Can you name the bright circle we see in the night sky?"
                )
            else:
                reply = (
                    f"Great space curiosity, {child_name}! Our Solar System has 8 planets orbiting the Sun. "
                    "Mercury is closest to the Sun, Earth has liquid water and life, and Saturn is famous for its icy rings. "
                    "Here is a thinking question: why do you think Earth is better for life than Mercury?"
                )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="information",
                follow_up_prompts=["Tell me about Saturn", "Why do stars twinkle?", "Take a Space Quiz"],
            )

        # Math expression hint-first solver (e.g. "what is 7 + 5" or "6 x 4")
        math_match = re.search(r"(\d+)\s*([+\-x*×÷/])\s*(\d+)", lower)
        if math_match or module_slug == "brain-maths-academy":
            if math_match:
                a, op, b = int(math_match.group(1)), math_match.group(2), int(math_match.group(3))
                if op == "+":
                    hint = f"Start at {max(a, b)} and count forward {min(a, b)} steps on your fingers!"
                elif op == "-":
                    hint = f"Imagine {a} mangoes on a plate and taking away {b} mangoes."
                elif op in ("x", "*", "×"):
                    hint = f"Think of {a} groups with {b} stars in each group, and skip-count!"
                else:
                    hint = f"Think about sharing {a} sweets equally among {b} friends."
                reply = (
                    f"Awesome maths question, {child_name}! Before I tell you the answer, let us try it together. "
                    f"Hint: {hint} What number do you get?"
                )
                return AIGeneratedReply(
                    reply_text=reply,
                    provider_mode="mock",
                    intent="learning",
                    hint=hint,
                    follow_up_prompts=["Give me another hint", "Show me with apples", "Next maths puzzle"],
                )
            reply = (
                f"Let us play a fun maths game, {child_name}! "
                + (
                    "If you have 3 red apples and your friend gives you 2 more apples, how many apples do you have in all?"
                    if is_young
                    else "A bicycle has 2 wheels. If 4 friends ride their bicycles to the park, how many wheels are there altogether? Tell me how you figured it out!"
                )
            )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="learning",
                hint="Try drawing or grouping the numbers in your mind!",
                follow_up_prompts=["Give me a hint", "Easier question", "Harder challenge"],
            )

        if module_slug == "interactive-story-world" or intent == "story":
            if is_young:
                reply = (
                    f"Once upon a time, {child_name}, a tiny baby elephant named Chintu found a shiny golden bell near a mango tree! "
                    "When Chintu shook the bell, a friendly peacock danced out of the bushes. "
                    "What should Chintu do next: follow the peacock to a rainbow river, or share sweet mangoes with his friends?"
                )
            else:
                reply = (
                    f"Story time, {child_name}! High above the clouds in Starlight Village, young inventor Tara built a solar-powered paper glider. "
                    "On its first flight, the glider spotted a lost baby owl sitting on a windmill tower! "
                    "What happens next? Should Tara glide closer with a warm scarf, or signal her village friends for a clever rescue plan?"
                )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="story",
                follow_up_prompts=["Choice 1", "Choice 2", "Make my own ending!"],
            )

        if module_slug == "creativity-problem-solving" or "fly" in lower or "what if" in lower:
            reply = (
                f"Ooh, what a brilliant imagination, {child_name}! "
                + (
                    "If humans could fly like birds, where is the very first place YOU would fly to? Tell me what you would see!"
                    if is_young
                    else "That is a fascinating 'what if' question! I won't spoil it with my answer yet—how do you think schools, roads, or playgrounds would change if people could fly? Explain your idea!"
                )
            )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="learning",
                follow_up_prompts=["Tell me a riddle", "Another 'What if?'", "Invent a robot!"],
            )

        if module_slug == "daily-growth-coach" or intent == "emotions":
            reply = (
                f"Thank you for sharing how you feel, {child_name}. Every feeling is okay to talk about! "
                "Taking three slow belly breaths can help our mind feel calm and strong. "
                "What is one kind thing you did today, or one thing you are thankful for?"
            )
            return AIGeneratedReply(
                reply_text=reply,
                provider_mode="mock",
                intent="emotions",
                follow_up_prompts=["Share a kind moment", "Gratitude game", "Good habit mission"],
            )

        # Default warm, interactive educational reply
        if is_young:
            reply = (
                f"Hello {child_name}! That is a lovely thing to talk about: \"{message}\". "
                "You are such a curious Little Explorer! Can you tell me one word that describes what you like most about it?"
            )
        else:
            reply = (
                f"Great question, {child_name}! Let us think like a Super Explorer about \"{message}\". "
                "First, what do you already know or guess about it? Share your reasoning and we will discover the next clue together!"
            )

        return AIGeneratedReply(
            reply_text=reply,
            provider_mode="mock",
            intent=intent,
            follow_up_prompts=follow_ups,
        )


def _suggest_follow_ups(module_slug: str, age_group: str, language: str) -> List[str]:
    if language == "hi":
        return ["और बताओ", "एक मज़ेदार सवाल पूछो", "English में समझाओ"]
    if age_group == "little_explorer":
        return ["Tell me more!", "Ask me a fun question", "Hear a short story"]
    return ["Explain why!", "Give me a challenge", "Teach me a new word"]


class AIOrchestrator:
    """Central AI orchestration service selecting real OpenAI or transparent Mock mode."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.openai_provider = OpenAIResponseProvider()
        self.mock_provider = EducationalMockAIProvider()

    def get_provider(self) -> AIResponseProvider:
        if self.settings.active_ai_mode == "openai":
            return self.openai_provider
        return self.mock_provider

    def generate_reply(
        self,
        child_name: str,
        child_age: int,
        age_group: str,
        module_slug: str,
        message: str,
        reply_language: str,
        regional_language_code: str,
        learning_level: str,
        history: List[Dict[str, str]],
        lesson_context: Optional[str] = None,
    ) -> AIGeneratedReply:
        provider = self.get_provider()
        try:
            return provider.generate(
                child_name=child_name,
                child_age=child_age,
                age_group=age_group,
                module_slug=module_slug,
                message=message,
                reply_language=reply_language,
                regional_language_code=regional_language_code,
                learning_level=learning_level,
                history=history,
                lesson_context=lesson_context,
            )
        except Exception:
            # Graceful fallback if OpenAI API call encounters transient network/quota issue
            return self.mock_provider.generate(
                child_name=child_name,
                child_age=child_age,
                age_group=age_group,
                module_slug=module_slug,
                message=message,
                reply_language=reply_language,
                regional_language_code=regional_language_code,
                learning_level=learning_level,
                history=history,
                lesson_context=lesson_context,
            )
