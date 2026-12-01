
import streamlit as st
from langgraph_database_backend import (
    workflow,
    llm,
    retrieve_all_threads,
    save_thread,
    update_thread_title
)
from langchain_core.messages import HumanMessage
import uuid


# Generate unique conversation ID
def get_thread_id():
    return str(uuid.uuid4())


# Load conversation messages from LangGraph
def load_conversation(thread_id):

    state = workflow.get_state(
        config={"configurable": {"thread_id": thread_id}}
    )

    if not state.values:
        return []

    return state.values.get("messages", [])


# Convert LangGraph messages into Streamlit format
def convert_messages(messages):

    temp_messages = []

    for message in messages:

        if isinstance(message, HumanMessage):
            role = "user"
        else:
            role = "assistant"

        temp_messages.append({
            "role": role,
            "content": message.content
        })

    return temp_messages


# Remove duplicate entries having the same thread ID
def remove_duplicates(conversations):

    unique = {}

    for conversation in conversations:

        thread = conversation["thread"]

        unique[thread] = {
            "title": conversation["title"],
            "thread": thread
        }

    return list(unique.values())


# Create a new conversation
def chat():

    thread_id = get_thread_id()

    st.session_state["thread_id"] = thread_id

    st.session_state["chat_thread"].append({
        "title": "New Chat",
        "thread": thread_id
    })

    save_thread(thread_id, "New Chat")

    st.session_state["message_history"] = []


# Generate title for the previous conversation
def generate_title():

    prompt = f"""
    Generate a short title for this conversation.

    Conversation:
    {st.session_state['message_history']}

    Return only the title, maximum 5 words.
    """

    response = llm.invoke(prompt)

    return response.content.strip()


# Initialize session state
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "chat_thread" not in st.session_state:

    conversations = retrieve_all_threads()

    st.session_state["chat_thread"] = remove_duplicates(
        conversations
    )


# Restore the latest conversation instead of creating
# another empty conversation whenever the app restarts.
if "thread_id" not in st.session_state:

    if st.session_state["chat_thread"]:

        # Assumes retrieve_all_threads() returns newest first
        latest = st.session_state["chat_thread"][0]

        st.session_state["thread_id"] = latest["thread"]

        messages = load_conversation(latest["thread"])

        st.session_state["message_history"] = convert_messages(
            messages
        )

    else:
        chat()


# Sidebar
st.sidebar.title("ChatBot")


# New Chat button
if st.sidebar.button("New Conversation"):

    if st.session_state["message_history"]:

        title = generate_title()

        current_thread = st.session_state["thread_id"]

        # Update title in persistent storage
        update_thread_title(current_thread, title)

        # Update title in session state
        for conversation in st.session_state["chat_thread"]:

            if conversation["thread"] == current_thread:

                conversation["title"] = title

                break

    # Create a fresh conversation
    chat()


st.sidebar.header("History")


# Display conversation history
for conversation in st.session_state["chat_thread"][::-1]:

    title = conversation["title"]

    thread = conversation["thread"]

    # Don't display previous empty conversations
    if (
        not st.session_state["message_history"]
        and thread != st.session_state["thread_id"]
    ):
        messages = load_conversation(thread)

        if not messages:
            continue

    if st.sidebar.button(title, key=f"chat_{thread}"):

        st.session_state["thread_id"] = thread

        messages = load_conversation(thread)

        st.session_state["message_history"] = convert_messages(
            messages
        )


# Display current conversation
for message in st.session_state["message_history"]:

    with st.chat_message(message["role"]):

        st.write(message["content"])


# Current conversation configuration
config = {
    "configurable": {
        "thread_id": st.session_state["thread_id"]
    }
}


# Chat input
user_input = st.chat_input("Enter your query here")


if user_input:

    current_thread = st.session_state["thread_id"]

    # Display user message
    with st.chat_message("user"):

        st.write(user_input)

    st.session_state["message_history"].append({
        "role": "user",
        "content": user_input
    })


    # Generate chatbot response
    response = workflow.stream(
        {
            "messages": [
                HumanMessage(content=user_input)
            ]
        },
        config={
            "configurable": {
                "thread_id": current_thread
            }
        },
        stream_mode="messages"
    )


    # Stream AI response
    def generate_response():

        for message_chunk, metadata in response:

            if metadata.get("langgraph_node") != "chat":
                continue

            content = message_chunk.content

            if isinstance(content, str):

                yield content

            elif isinstance(content, list):

                for block in content:

                    if (
                        isinstance(block, dict)
                        and block.get("type") == "text"
                    ):

                        yield block.get("text", "")


    with st.chat_message("assistant"):

        content = st.write_stream(generate_response())


    # Save assistant response in session history
    st.session_state["message_history"].append({
        "role": "assistant",
        "content": content
    })
