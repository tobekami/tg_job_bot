"""One place that turns message text into a decision. No Telegram, no I/O."""
from dataclasses import dataclass

from classifier.keyword_classifier import score_message
from classifier.llm_classifier import classify_message_llm
from classifier.model_classifier import classify_message_model

MIN_TEXT_LENGTH = 15  # shorter than this and with no rule evidence there is nothing to judge


@dataclass
class Decision:
    label: str            # final label
    source: str           # which stage decided: rules | model | llm | none
    reason: str
    confidence: float = 0.0
    response: str = ""    # only set when we should contact the sender

    @property
    def should_contact(self) -> bool:
        return self.label == "employer" and bool(self.response)


async def classify(text, *, llm=classify_message_llm, model=classify_message_model) -> Decision:
    text = (text or "").strip()
    rules = score_message(text)

    if rules.label == "barred":
        return Decision("barred", "rules", ", ".join(rules.reasons), 1.0)

    label, source, confidence, reason = rules.label, "rules", rules.confidence, ", ".join(rules.reasons)

    if label == "unsure":
        if len(text) < MIN_TEXT_LENGTH:
            return Decision("unsure", "none", "too short to judge")
        label, confidence = model(text)
        source, reason = "model", f"model p={confidence:.2f}"

    if label != "employer":
        return Decision(label, source, reason, confidence)

    verdict = await llm(text)
    if verdict.get("label") != "employer":
        return Decision(verdict.get("label", "unclear"), "llm",
                        f"LLM vetoed ({source} said employer): {verdict.get('reason', '')}", confidence)
    return Decision("employer", "llm", verdict.get("reason", ""), confidence, verdict.get("response", ""))
