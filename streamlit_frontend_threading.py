
import streamlit as st
import uuid
import logging

from langgraph_tool_backend import (
    workflow,
    llm,
    save_thread,
    update_thread_title,
    retrieve_all_threads
)

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    AIMessageChunk,
    ToolMessage
)

from langgraph.errors import GraphRecursionError


logger = logging.getLogger(__name__)



st.set_page_config(
    page_title="Agentic AI ChatBot",
    page_icon="🤖",
    layout="wide"
)



def get_thread_id():

    return str(uuid.uuid4())



def chat():

    st.session_state["thread_id"] = get_thread_id()

    st.session_state["message_history"] = []



def load_conversation(thread_id):

    state = workflow.get_state(
        config={
            "configurable": {
                "thread_id": thread_id
            }
        }
    )

    if not state.values:

        return []

    return state.values.get(
        "messages", []
    )


def extract_text(content):

    if isinstance(content, str):

        return content

    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, str):

                text_parts.append(block)

            elif isinstance(block, dict):

                if block.get("type") == "text":

                    text_parts.append(
                        block.get("text", "")
                    )

        return "".join(text_parts)

    return ""



def switch_conversation(thread_id):

    st.session_state["thread_id"] = thread_id

    msgs = load_conversation(thread_id)

    temp_messages = []

    for message in msgs:

        if isinstance(message, HumanMessage):

            role = "user"

        elif isinstance(message, AIMessage):

            # Hide internal tool-call messages

            if message.tool_calls:

                continue

            role = "assistant"

        else:


            continue

        content = extract_text(
            message.content
        )

        if not content:

            continue

        temp_messages.append({
            "role": role,
            "content": content
        })

    st.session_state[
        "message_history"
    ] = temp_messages



def generate_title(user_input):

    prompt = f"""
    Generate a short title for this conversation.

    User message:
    {user_input}

    Rules:
    - Maximum 5 words.
    - Return only the title.
    - Do not include explanations.
    """

    try:

        title = llm.invoke(prompt).content

        title = extract_text(title)

        if title.strip():

            return title.strip().strip('"')

    except Exception:

        pass

    return user_input[:40]



TOOL_LABELS = {
    "search_tool": "🔍 Searching the web...",
    "calculator": "🧮 Performing calculation...",
    "search_stock_symbol": "🔎 Finding stock symbol...",
    "get_stock_price": "📈 Fetching stock price..."
}



def stream_agent_response(
    user_input,
    config,
    status_container
):

    response = workflow.stream(
        {
            "messages": [
                HumanMessage(
                    content=user_input
                )
            ]
        },
        config=config,
        stream_mode=[
            "messages",
            "updates"
        ]
    )

    for stream_mode, event in response:


        if stream_mode == "messages":

            message_chunk, metadata = event

            if (
                isinstance(
                    message_chunk,
                    AIMessageChunk
                )
                and metadata.get(
                    "langgraph_node"
                ) == "chat_node"
            ):

                text = extract_text(
                    message_chunk.content
                )

                if text:

                    yield text


        elif stream_mode == "updates":

            if not isinstance(event, dict):

                continue

            # LLM requested a tool

            if "chat_node" in event:

                node_output = event[
                    "chat_node"
                ]

                if not isinstance(
                    node_output, dict
                ):

                    continue

                messages = node_output.get(
                    "messages", []
                )

                for message in messages:

                    if isinstance(
                        message, AIMessage
                    ):

                        for tool_call in message.tool_calls:

                            tool_name = tool_call.get(
                                "name", "tool"
                            )

                            label = TOOL_LABELS.get(
                                tool_name,
                                f"⚙️ Running {tool_name}..."
                            )

                            status_container.info(
                                label
                            )

            # Tool finished execution

            if "tools" in event:

                status_container.info(
                    "🤖 Processing tool results..."
                )



if "message_history" not in st.session_state:

    st.session_state[
        "message_history"
    ] = []


if "chat_thread" not in st.session_state:

    st.session_state[
        "chat_thread"
    ] = retrieve_all_threads()


if "thread_id" not in st.session_state:

    if st.session_state["chat_thread"]:

        latest_thread = st.session_state[
            "chat_thread"
        ][0]["thread"]

        switch_conversation(
            latest_thread
        )

    else:

        chat()


st.sidebar.title("🤖 ChatBot")


if st.sidebar.button(
    "➕ New Chat",
    use_container_width=True
):

    chat()

    st.rerun()


st.sidebar.header("History")


for conversation in st.session_state[
    "chat_thread"
]:

    title = conversation["title"]

    thread = conversation["thread"]

    if st.sidebar.button(
        title,
        key=thread,
        use_container_width=True
    ):

        switch_conversation(thread)

        st.rerun()



st.title("Agentic AI ChatBot")

st.caption(
    "Groq · LangGraph · SQLite · Tool Calling"
)



for message in st.session_state[
    "message_history"
]:

    with st.chat_message(
        message["role"]
    ):

        st.markdown(
            message["content"]
        )



config = {
    "configurable": {
        "thread_id": st.session_state[
            "thread_id"
        ]
    },


    "recursion_limit": 20
}



user_input = st.chat_input(
    "Enter your query here"
)


if user_input:

    thread_id = st.session_state[
        "thread_id"
    ]


    is_new_chat = not any(
        conversation["thread"] == thread_id

        for conversation in st.session_state[
            "chat_thread"
        ]
    )


    if is_new_chat:

        title = generate_title(
            user_input
        )

        save_thread(
            thread_id,
            title
        )

        st.session_state[
            "chat_thread"
        ] = retrieve_all_threads()



    with st.chat_message("user"):

        st.markdown(user_input)


    st.session_state[
        "message_history"
    ].append({
        "role": "user",
        "content": user_input
    })


    execution_success = False

    with st.chat_message("assistant"):

        status_container = st.empty()

        status_container.info(
            "🤖 Thinking..."
        )

        try:

            content = st.write_stream(
                stream_agent_response(
                    user_input,
                    config,
                    status_container
                )
            )

            execution_success = True

        except GraphRecursionError:

            st.warning(
                "The agent reached its execution "
                "limit. Please start a new chat "
                "or simplify your question."
            )

        except Exception as e:

            logger.error(
                "Agent execution failed: %s",
                type(e).__name__
            )

            st.error(
                "Something went wrong while "
                "processing your request. "
                "Please start a new chat and try again."
            )

        finally:

            status_container.empty()



    if execution_success:

        switch_conversation(
            thread_id
        )

        if is_new_chat:

            st.rerun()
