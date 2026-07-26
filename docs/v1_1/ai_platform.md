# AI Platform & Prompt Abstraction

This document outlines the LLM interface models, prompt registries, and OCR/speech abstractions.

## 1. Unified AI Interface

No direct dependency on any LLM provider. Business services invoke the abstract `IAIPlatform` interface:

```python
class IAIPlatform(ABC):
    @abstractmethod
    def generate_chat_completion(self, prompt: str, system_instruction: str, temperature: float) -> str:
        pass

    @abstractmethod
    def extract_text_from_document(self, file_data: bytes) -> str:  # OCR
        pass

    @abstractmethod
    def generate_embeddings(self, text: str) -> List[float]:
        pass
```

## 2. Supported AI Providers

*   **Google Gemini**: Primary cloud model API.
*   **OpenAI / Azure OpenAI**: Fallback cloud API.
*   **Anthropic Claude**: Specialized reasoning tasks.
*   **Local LLM (llama.cpp / Ollama)**: Offline campus edge hosting.

## 3. Prompt Registry & Sandbox Isolation
*   **Prompt Registry**: Templates are externalized to prevent model-specific prompt leakage:
    ```json
    {
      "teacher_grading_helper": "Act as an academic assistant. Grade this student response based on the rubric: {rubric}. Student answer: {student_text}"
    }
    ```
*   **Sandbox**: Every API key runs in sandbox scopes restricting model calls to verified templates.
