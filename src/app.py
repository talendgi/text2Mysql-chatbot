from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import StrOutputParser
# from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
import streamlit as st
import os
import pandas as pd
import plotly.express as px
import numpy as np
import socket

def init_database() -> SQLDatabase:
    user = os.getenv('MYSQL_USER', 'MYSQL_USER')
    password = os.getenv('MYSQL_PASSWORD', 'MYSQL_PASSWORD')
    host = os.getenv('MYSQL_HOST', 'MYSQL_HOST')
    port = os.getenv('MYSQL_PORT', 'MYSQL_PORT')
    database = os.getenv('MYSQL_DATABASE', 'MYSQL_DATABASE')
    db_uri = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{database}"
    return SQLDatabase.from_uri(db_uri)
    try:
      socket.gethostbyname(host)
    except:
      st.error("Database host unreachable")
      return None

def get_sql_chain(db):
  template = """
    You are a data analyst at a company. You are interacting with a user who is asking you questions about the company's database.
    Based on the table schema below, write a SQL query that would answer the user's question. Take the conversation history into account.
    
    <SCHEMA>{schema}</SCHEMA>
    
    Conversation History: {chat_history}
    
    Write only the SQL query and nothing else. Do not wrap the SQL query in any other text, not even backticks.
    
    For example:
    Question: which 3 artists have the most tracks?
    SQL Query: SELECT ArtistId, COUNT(*) as track_count FROM Track GROUP BY ArtistId ORDER BY track_count DESC LIMIT 3;
    Question: Name 10 artists
    SQL Query: SELECT Name FROM Artist LIMIT 10;
    
    Your turn:
    
    Question: {question}
    SQL Query:
    """
    
  prompt = ChatPromptTemplate.from_template(template)
  
  # Remove proxy env vars that might cause issues
  for key in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'HTTPX_PROXY', 'HTTPSX_PROXY']:
    os.environ.pop(key, None)

  # Use ChatGroq with Groq's OpenAI-compatible endpoint
  llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0, groq_api_key=os.getenv('GROQ_API_KEY'))
  
  def get_schema(_):
    return db.get_table_info()
  
  return (
    RunnablePassthrough.assign(schema=get_schema)
    | prompt
    | llm
    | StrOutputParser()
  )
    
def get_response(user_query: str, db: SQLDatabase, chat_history: list):
    sql_chain = get_sql_chain(db)
    
    try:
        query = sql_chain.invoke({"question": user_query, "chat_history": chat_history})
    except Exception as e:
        return f"Error generating SQL query: {str(e)}", None
    
    is_select = query.strip().upper().startswith("SELECT")
    
    # try:
    #     if is_select:
    #         df = db.get_pandas_dataframe(query)
    #         data = df
    #         sql_response = df.to_string()
    #     else:
    #         data = None
    #         sql_response = db.run(query)
    # except Exception as e:
    #     return f"Error executing query: {str(e)}. Generated query: {query}", None
    try:
        if is_select:
          with db._engine.connect() as conn:
            df = pd.read_sql(query, conn)
            data = df
            sql_response = df.to_string()
        else:
          data = None
          sql_response = db.run(query)
    except Exception as e:
        return f"Error executing query: {str(e)}. Generated query: {query}", None
    template = """
    You are a data analyst at a company. You are interacting with a user who is asking you questions about the company's database.
    Based on the table schema below, question, sql query, and sql response, write a natural language response.
    <SCHEMA>{schema}</SCHEMA>

    Conversation History: {chat_history}
    SQL Query: <SQL>{query}</SQL>
    User question: {question}
    SQL Response: {response}"""
  
    prompt = ChatPromptTemplate.from_template(template)
    
    # Remove proxy env vars that might cause issues
    for key in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'HTTPX_PROXY', 'HTTPSX_PROXY']:
      os.environ.pop(key, None)
    
    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0, groq_api_key=os.getenv('GROQ_API_KEY'))
    
    try:
        chain = prompt | llm | StrOutputParser()
        
        natural_response = chain.invoke({
            "schema": db.get_table_info(),
            "chat_history": chat_history,
            "query": query,
            "question": user_query,
            "response": sql_response
        })
    except Exception as e:
        return f"Error generating response: {str(e)}", data if is_select else None
    
    return natural_response, data
    
  
if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
      AIMessage(content="Hello! I'm a blood donation data analyst assistant. I can help you analyze donation patterns, predict future donations, compare blood type availability across regions, and validate compatibility rules.\n\nExample questions:\n\n• Show me blood compatibility lookup rules\n\n• What are the population distributions by blood type?\n\n• Analyze donation registry data for eligibility patterns\n• Compare rare blood type availability by country\n\n• Predict donation counts for the next 6 months"),
    ]

load_dotenv()

st.set_page_config(page_title="Chat with MySQL", page_icon=":speech_balloon:")

st.title("Chat with MySQL")

with st.sidebar:
    st.subheader("Settings")
    st.write("This app connects to a synthetic blood donation database. It simulates eligibility, deferrals, donation history, rare blood types, and compatibility rules. Connect to start analyzing blood donation data.")
    
    if st.button("Connect"):
        with st.spinner("Connecting to database..."):
            db = init_database()
            st.session_state.db = db
            st.success("Connected to database!")
    
for message in st.session_state.chat_history:
    if isinstance(message, AIMessage):
        with st.chat_message("AI"):
            st.markdown(message.content)
    elif isinstance(message, HumanMessage):
        with st.chat_message("Human"):
            st.markdown(message.content)

user_query = st.chat_input("Type a message...")
if user_query is not None and user_query.strip() != "":
    if "db" not in st.session_state:
        st.warning("Please connect to the database first.")
    else:
        st.session_state.chat_history.append(HumanMessage(content=user_query))
        
        with st.chat_message("Human"):
            st.markdown(user_query)
            
        with st.chat_message("AI"):
            response, data = get_response(user_query, st.session_state.db, st.session_state.chat_history)
            st.markdown(response)
            
            if data is not None:
                st.dataframe(data)
                
                # Interactive Visualization
                st.subheader("Interactive Visualization")
                numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
                if len(data.columns) > 0 and len(numeric_cols) > 0:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        x_col = st.selectbox("X-axis", data.columns, key="x_axis")
                    with col2:
                        y_col = st.selectbox("Y-axis", numeric_cols, key="y_axis")
                    with col3:
                        chart_type = st.selectbox("Chart Type", ["bar", "line", "scatter"], key="chart_type")
                    
                    if chart_type == "bar":
                        fig = px.bar(data, x=x_col, y=y_col)
                    elif chart_type == "line":
                        fig = px.line(data, x=x_col, y=y_col)
                    elif chart_type == "scatter":
                        fig = px.scatter(data, x=x_col, y=y_col)
                    st.plotly_chart(fig)
            
        st.session_state.chat_history.append(AIMessage(content=response))
