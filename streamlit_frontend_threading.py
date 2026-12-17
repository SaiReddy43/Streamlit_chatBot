
import streamlit as st
import uuid

from langgraph_database_backend import (
    workflow,
    llm,
    save_thread,
    update_thread_title,
    retrieve_all_threads
)

from langchain_core.messages import HumanMessage, AIMessage


# Generate unique thread ID
def get_thread_id():
    return str(uuid.uuid4())


# Create a new conversation
def chat():

    st.session_state['thread_id'] = get_thread_id()

    st.session_state['message_history'] = []


# Retrieve messages from SQLite
def load_conversation(thread_id):

    state = workflow.get_state(
        config={
            'configurable': {
                'thread_id': thread_id
            }
        }
    )

    if not state.values:
        return []

    return state.values.get('messages', [])


# Switch between conversations
def switch_conversation(thread_id):

    st.session_state['thread_id'] = thread_id

    msgs = load_conversation(thread_id)

    temp_messages = []

    for message in msgs:

        if isinstance(message, HumanMessage):
            role = 'user'

        elif isinstance(message, AIMessage):
            role = 'assistant'

        else:
            continue

        temp_messages.append({
            'role': role,
            'content': message.content
        })

    st.session_state['message_history'] = temp_messages


# Generate title using Groq
def generate_title(user_input):

    prompt = f"""
    Generate a short title for this conversation:

    {user_input}

    Maximum 5 words.
    Return only the title.
    """

    try:
        title = llm.invoke(prompt).content

        if isinstance(title, str) and title.strip():
            return title.strip().strip('"')

    except Exception:
        pass

    return user_input[:40]


# ============================
# Initialize session state
# ============================

if 'message_history' not in st.session_state:

    st.session_state['message_history'] = []


if 'chat_thread' not in st.session_state:

    # Load previous conversations from SQLite
    st.session_state['chat_thread'] = retrieve_all_threads()


if 'thread_id' not in st.session_state:

    # Open latest conversation if available
    if st.session_state['chat_thread']:

        latest_thread = st.session_state['chat_thread'][0]['thread']

        switch_conversation(latest_thread)

    else:

        chat()


# ============================
# Sidebar
# ============================

st.sidebar.title("ChatBot")


if st.sidebar.button("New Chat"):

    chat()

    st.rerun()


st.sidebar.header("History")


for conversation in st.session_state['chat_thread']:

    title = conversation['title']
    thread = conversation['thread']

    if st.sidebar.button(title, key=thread):

        switch_conversation(thread)

        st.rerun()


# ============================
# Display previous messages
# ============================

for message in st.session_state['message_history']:

    with st.chat_message(message['role']):

        st.markdown(message['content'])


# ============================
# Thread configuration
# ============================

config = {
    "configurable": {
        "thread_id": st.session_state['thread_id']
    }
}


# ============================
# User input
# ============================

user_input = st.chat_input("Enter the query here")


if user_input:

    thread_id = st.session_state['thread_id']

    # Check whether this conversation already exists
    is_new_chat = not any(
        conversation['thread'] == thread_id
        for conversation in st.session_state['chat_thread']
    )

    # Save new conversation in SQLite
    if is_new_chat:

        title = generate_title(user_input)

        save_thread(thread_id, title)

        st.session_state['chat_thread'] = retrieve_all_threads()


    # Display user message
    with st.chat_message("user"):

        st.markdown(user_input)


    st.session_state['message_history'].append({
        'role': 'user',
        'content': user_input
    })


    # Stream response from LangGraph
    response = workflow.stream(
        {
            'messages': [
                HumanMessage(content=user_input)
            ]
        },
        config=config,
        stream_mode='messages'
    )


    with st.chat_message("assistant"):

        content = st.write_stream(
            message_chunk.content
            for message_chunk, metadata in response
            if isinstance(message_chunk.content, str)
            and message_chunk.content
        )


    st.session_state['message_history'].append({
        'role': 'assistant',
        'content': content
    })


    # Refresh sidebar to display the new title
    if is_new_chat:

        st.rerun()
