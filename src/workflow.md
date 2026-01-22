Imports
from dotenv import load_dotenv

🔹 Loads environment variables from a .env file (for secrets like API keys, DB passwords).

from langchain_core.messages import AIMessage, HumanMessage
🔹 Represents chat history messages:
HumanMessage → user input
AIMessage → chatbot responses
Used to preserve conversation context.

from langchain_core.prompts import ChatPromptTemplate
🔹 Lets you define structured prompts with placeholders ({schema}, {question}, etc.).

from langchain_core.runnables import RunnablePassthrough
🔹 Allows passing inputs through a chain unchanged, while adding new values (like schema).

from langchain_community.utilities import SQLDatabase
🔹 LangChain helper that:
Connects to SQL databases
Inspects table schemas
Executes SQL safely

from langchain_core.output_parsers import StrOutputParser
🔹 Converts LLM output into a plain Python string.

from langchain_groq import ChatGroq
🔹 Groq LLM client (fast inference for models like LLaMA).

import streamlit as st
🔹 Builds the web UI for your chatbot.

import os, pandas as pd, plotly.express as px, numpy as np
🔹 Supporting libraries:
os → env variables
pandas → tabular data
plotly → charts
numpy → numeric type detection

2️⃣ Database Initialization
def init_database() -> SQLDatabase:
🔹 Creates a reusable MySQL connection.

user = os.getenv('MYSQL_USER', 'root')
password = os.getenv('MYSQL_PASSWORD', 'Andorokta!321')
host = os.getenv('MYSQL_HOST', '127.0.0.1')
port = os.getenv('MYSQL_PORT', '3306')
database = os.getenv('MYSQL_DATABASE', 'blood_donor_reg')


🔹 Reads DB credentials from environment variables
✔ Uses defaults if .env is missing

db_uri = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{database}"

🔹 SQLAlchemy connection string format.
return SQLDatabase.from_uri(db_uri)

🔹 Creates a LangChain SQLDatabase object that:
Knows table schemas
Can execute queries

3️⃣ SQL Generation Chain (Natural Language → SQL)
def get_sql_chain(db):
🔹 This function builds an LLM pipeline that turns user questions into SQL.

🧠 Prompt Template
template = """
You are a data analyst...
"""

This prompt:
Shows table schema
Includes conversation history
Forces LLM to output ONLY SQL
Gives examples (few-shot learning)

✔ This is what makes SQL generation reliable.

prompt = ChatPromptTemplate.from_template(template)

🔹 Turns the text into a structured prompt.

🌐 Proxy cleanup (important on Windows)
for key in ['HTTP_PROXY', ...]:
    os.environ.pop(key, None)
🔹 Removes proxy variables that break Groq & OpenAI clients.

🤖 LLM Initialization
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0,
    groq_api_key=os.getenv('GROQ_API_KEY')
)

temperature=0 → deterministic SQL
Uses Groq’s fast inference

🗂️ Schema Injection
def get_schema(_):
    return db.get_table_info()
🔹 Fetches table names + columns dynamically.

🔗 Chain Composition
return (
    RunnablePassthrough.assign(schema=get_schema)
    | prompt
    | llm
    | StrOutputParser()
)

🔁 Flow:
Input question
Inject schema
Build prompt
LLM generates SQL
Output parsed as string

4️⃣ Handling User Queries
def get_response(user_query, db, chat_history):
This function:
Generates SQL
Executes SQL
Converts results to text + DataFrame
Generates a natural language explanation

🧪 SQL Generation
query = sql_chain.invoke({...})


LLM converts:
“Show top blood types”

➡

SELECT blood_type, COUNT(*) FROM donors GROUP BY blood_type;

🔍 Query Type Check
is_select = query.strip().upper().startswith("SELECT")

SELECT → fetch data
INSERT/UPDATE → execute only
📊 Execute SQL (corrected version)
with db._engine.connect() as conn:
    df = pd.read_sql(query, conn)

✔ Converts SQL results to Pandas
✔ Needed for charts & tables

5️⃣ Natural Language Response Generation

A second LLM call explains the SQL results.
template = """
Based on schema, question, SQL query and response...
"""
LLM now acts as:

“Data analyst explaining results to a user”
chain = prompt | llm | StrOutputParser()

Produces:
“There are 1,245 O+ donors, making it the most common blood type.”

6️⃣ Streamlit Session State
if "chat_history" not in st.session_state:
🔹 Persists conversation across messages.
AIMessage(...)
🔹 Initial greeting shown when app loads.

7️⃣ Streamlit UI Layout
st.set_page_config(...)
st.title("Chat with MySQL")

Sidebar
if st.button("Connect"):
    db = init_database()
🔹 Explicit DB connection trigger (good UX).

Chat Rendering
for message in st.session_state.chat_history:
🔹 Displays conversation like ChatGPT.

8️⃣ User Input Handling
user_query = st.chat_input("Type a message...")
When user types:
Store question
Call get_response
Display answer
Append to chat history

9️⃣ Data Visualization Logic
numeric_cols = data.select_dtypes(include=[np.number])
🔹 Auto-detect numeric columns.
px.bar / px.line / px.scatter
🔹 Creates interactive charts dynamically.


🔁 End-to-End Flow Summary
User Question
   ↓
LLM → SQL
   ↓
MySQL Execution
   ↓
Pandas DataFrame
   ↓
LLM → Explanation
   ↓
Streamlit UI + Charts


✔ Natural language → SQL
✔ Schema-aware querying
✔ Conversational memory
✔ Interactive visualizations
✔ Production-ready architecture