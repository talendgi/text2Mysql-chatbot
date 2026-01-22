from langchain_groq import ChatGroq
import os
import dotenv

dotenv.load_dotenv()

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=os.getenv("GROQ_API_KEY")
)

print(llm.invoke("Say hello"))