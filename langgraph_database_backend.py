
from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq
from typing import TypedDict, Annotated
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
import sqlite3
from pathlib import Path

load_dotenv()


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


llm = ChatGroq(model="openai/gpt-oss-20b")

DB_PATH = Path(__file__).resolve().parent / "chatbot.db"

conn = sqlite3.connect(
    database=str(DB_PATH),
    check_same_thread=False
)

# conn = sqlite3.connect(
#     database="chatbot.db",
#     check_same_thread=False
# )

checkpointer = SqliteSaver(conn=conn)


# Create separate table for conversation titles
conn.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        thread_id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.commit()


def chat(state: ChatState):
    response = llm.invoke(state['messages'])

    return {
        "messages": [response]
    }


graph = StateGraph(ChatState)

graph.add_node("chat", chat)
graph.add_edge(START, "chat")
graph.add_edge("chat", END)

workflow = graph.compile(checkpointer=checkpointer)


# Save a new conversation
def save_thread(thread_id, title="New Chat"):

    conn.execute(
        """
        INSERT OR IGNORE INTO conversations (thread_id, title)
        VALUES (?, ?)
        """,
        (thread_id, title)
    )

    conn.commit()


# Update conversation title
def update_thread_title(thread_id, title):

    conn.execute(
        """
        UPDATE conversations
        SET title = ?
        WHERE thread_id = ?
        """,
        (title, thread_id)
    )

    conn.commit()


# Retrieve all conversations
def retrieve_all_threads():

    all_threads = set()

    for checkpoint in checkpointer.list(None):

        thread_id = checkpoint.config['configurable']['thread_id']
        all_threads.add(thread_id)

    # Import checkpoint threads that don't yet have metadata
    # Also give old "New Chat" entries a useful default title.
    for thread_id in all_threads:

        row = conn.execute(
            "SELECT title FROM conversations WHERE thread_id = ?",
            (thread_id,)
        ).fetchone()

        if row is None or row[0] == "New Chat":

            state = workflow.get_state({
                "configurable": {"thread_id": thread_id}
            })

            messages = state.values.get("messages", []) if state.values else []

            first_user = next(
                (m for m in messages if isinstance(m, HumanMessage)),
                None
            )

            if first_user:
                title = first_user.content
                if isinstance(title, str):
                    title = title[:40]
                else:
                    title = "Previous Conversation"
            else:
                title = "New Chat"

            if row is None:
                save_thread(thread_id, title)
            elif title != "New Chat":
                update_thread_title(thread_id, title)

    # Return dictionaries, not just thread IDs
    rows = conn.execute(
        """
        SELECT thread_id, title
        FROM conversations
        ORDER BY created_at DESC
        """
    ).fetchall()

    return [
        {
            "thread": row[0],
            "title": row[1]
        }
        for row in rows
    ]

# while True:

#     user_input=input("Type Here")
#     print(user_input)
#     if(user_input.lower()=="exit"):
#         break

    
    # config={"configurable":{"thread_id":"thread_1"}}

    # response=workflow.invoke({'messages':[HumanMessage(content=user_input)]},config=config)

    # print(response['messages'][-1].content)