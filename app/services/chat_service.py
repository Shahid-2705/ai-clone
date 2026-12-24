from app.core.config import Settings
from app.memory.retrieval_service import RetrievalService
from app.models.schemas import ChatRequest, ChatResponse, RiskLevel
from app.services.ollama_service import OllamaService
from app.services.role_service import get_role_prompt
from app.services.safety_service import classify_risk, sanitize_text


def _build_memory_context(memories: list[str]) -> str:
    if not memories:
        return "No relevant memory found."
    lines = [f"{index + 1}. {memory}" for index, memory in enumerate(memories)]
    return "\n".join(lines)


class ChatService:
    def __init__(
        self,
        settings: Settings,
        retrieval: RetrievalService,
        ollama: OllamaService,
    ) -> None:
        self.settings = settings
        self.retrieval = retrieval
        self.ollama = ollama

    def chat(self, request: ChatRequest) -> ChatResponse:
        safe_message = sanitize_text(request.message)
        risk = classify_risk(safe_message)
        namespace = request.namespace or f"co_{request.user_id}::memory"

        if risk == RiskLevel.BAD:
            return ChatResponse(
                role=request.role,
                risk=risk,
                namespace=namespace,
                response="I cannot help with that request.",
                retrieved_memories=[],
            )

        effective_limit = min(request.max_retrieval, self.settings.max_retrieval)
        retrieved = self.retrieval.search(namespace, safe_message, effective_limit)
        memory_context = _build_memory_context([item.text for item in retrieved])

        system_prompt = get_role_prompt(request.role)
        if risk == RiskLevel.RISKY:
            system_prompt += (
                " User request may involve sensitive actions. Refuse unsafe guidance, "
                "and provide a safer alternative."
            )

        prompt = (
            f"Memory context:\n{memory_context}\n\n"
            f"User message:\n{safe_message}\n\n"
            "Provide a concise, actionable response."
        )
        llm_output = self.ollama.generate(prompt=prompt, system_prompt=system_prompt)

        return ChatResponse(
            role=request.role,
            risk=risk,
            namespace=namespace,
            response=llm_output,
            retrieved_memories=retrieved,
        )

