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


    response=workflow.invoke({'messages':[HumanMessage(content=user_input)]},config=config)
    ai_message=response['messages'][-1].content
    with st.chat_message("assistant"):
        st.session_state['message_history'].append({'role':"assistant",'content':ai_message})
        st.text(ai_message)