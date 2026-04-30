import base64
from pathlib import Path
import pypdf

import litellm

from helpers import setup_env


class PolicyAgent:
    def __init__(self) -> None:
        setup_env()
        with Path("data/2026AnthemgHIPSBC.pdf").open("rb") as file:
            self.pdf_data = base64.standard_b64encode(file.read()).decode("utf-8")

    def answer_query(self, prompt: str) -> str:
        pdf_text = ""
        with open("data/2026AnthemgHIPSBC.pdf", "rb") as file:
            reader = pypdf.PdfReader(file)
            for page in reader.pages:
                pdf_text += page.extract_text() + "\n"

        response = litellm.completion(
            model="gpt-4o",
            max_tokens=1000,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert insurance agent designed to assist with coverage queries. Use the provided documents to answer questions about insurance policies. If the information is not available in the documents, respond with 'I don't know'",
                },
                {
                    "role": "user",
                    "content": f"Here is the policy document:\n{pdf_text}\n\nQuestion: {prompt}"
                },
            ],
        )

        return response.choices[0].message.content.replace("$", r"\$")
