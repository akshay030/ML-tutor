
from pydantic import BaseModel
from deepeval.models import DeepEvalBaseLLM

from src.ai.llm import llm


class GroqJudge(DeepEvalBaseLLM):

    def __init__(self):
        self.model = llm

    def load_model(self):
        return self.model

    def generate(
        self,
        prompt: str,
        schema: type[BaseModel] | None = None,
    ):
        model = self.load_model()

        if schema is not None:
            structured_model = model.with_structured_output(
                schema,
                method="json_mode",
            )
            return structured_model.invoke(prompt)

        return model.invoke(prompt).content

    async def a_generate(
        self,
        prompt: str,
        schema: type[BaseModel] | None = None,
    ):
        model = self.load_model()

        if schema is not None:
            structured_model = model.with_structured_output(
                schema,
                method="json_mode",
            )
            return await structured_model.ainvoke(prompt)

        response = await model.ainvoke(prompt)
        return response.content

    def get_model_name(self):
        return "Groq openai/gpt-oss-20b"
