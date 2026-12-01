import streamlit as st
from langgraph_backend import workflow
from langchain_core.messages import HumanMessage

config={"configurable":{"thread_id":"thread_1"}}

if 'message_history' not in st.session_state:
    st.session_state['message_history']=[]

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

user_input=st.chat_input("enter the query here")

if user_input:

    with st.chat_message("user"):
        st.session_state['message_history'].append({'role':"user",'content':user_input})
        st.text(user_input)

    
    response=workflow.stream({'messages':[HumanMessage(content=user_input)]},config=config,stream_mode='messages')
    with st.chat_message("assistant"):
        content=st.write_stream(
            message_chunk.content for message_chunk,metadata in response
        )
    st.session_state['message_history'].append({'role':"assistant",'content':content})
            