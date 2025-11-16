from fastapi import FastAPI
from pydantic import BaseModel
import google.generativeai as genai

genai.configure(api_key="YOUR_GEMINI_API_KEY")

class StoryBot:
    def __init__(self):
        self.story = ""

    def set_story(self, text):
        self.story = text

    def ask(self, q):
        prompt = (
            "Use the story to answer the question.\n\n"
            f"STORY:\n{self.story}\n\n"
            f"QUESTION: {q}\nANSWER:"
        )
        model = genai.GenerativeModel("gemini-1.5-flash")
        res = model.generate_content(prompt)
        return res.text

bot = StoryBot()
app = FastAPI()

class Input(BaseModel):
    text: str

@app.post("/set_story")
def set_story(data: Input):
    bot.set_story(data.text)
    return {"status": "story_loaded"}

@app.post("/ask")
def ask(data: Input):
    ans = bot.ask(data.text)
    return {"answer": ans}
