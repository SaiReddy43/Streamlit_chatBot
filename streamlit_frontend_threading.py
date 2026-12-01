import streamlit as st
from langgraph_backend import workflow,llm
from langchain_core.messages import HumanMessage
import uuid


def get_thread_id():
    return str(uuid.uuid4())

# def add_thread(thread):
#     if thread not in st.session_state['chat_thread']:
#         st.session_state['chat_thread'].append(thread)



def chat():
    st.session_state['thread_id']=get_thread_id()
    st.session_state['chat_thread'].append({'title':'current_conversation','thread':st.session_state['thread_id']})
    st.session_state['message_history']=[]

def load_conversation(thread_id):
    state=workflow.get_state(config={'configurable':{'thread_id':thread_id}})
    if not state.values:
        return []
    return state.values.get('messages',[])

if 'message_history' not in st.session_state:
    st.session_state['message_history']=[]

if 'chat_thread' not in st.session_state:
    st.session_state['chat_thread']=[]

if 'thread_id' not in st.session_state:
    chat()


st.sidebar.title("ChatBot")
if st.sidebar.button("New Chat"):
    # prompt=f"""generate the title for conversation based on the following message history {st.session_state['message_history']}"""
    # title=llm.invoke(prompt).content
    # st.session_state['chat_thread'].append({'title':title,'thread':st.session_state['thread_id']})
    prompt = f"""
        Generate a short title for this conversation:
        {st.session_state['message_history']}

        Return only the title.
        """

    title = llm.invoke(prompt).content

        # Update existing conversation title
    for conversation in st.session_state['chat_thread']:

        if conversation['thread'] == st.session_state['thread_id']:
            conversation['title'] = title
            break
    chat()

    
st.sidebar.header("History")



# id=get_thread_id()
# st.session_state['get_thread_id']=id



# st.sidebar.text(st.session_state['get_thread_id'])

# if 'id' not in st.session_state['id']:
#     convnum=st.session_state[]



for conversation in st.session_state['chat_thread'][::-1]:
    title = conversation['title']
    thread = conversation['thread']
    if st.sidebar.button(title,key=thread):
        st.session_state['thread_id']=thread
        msgs=load_conversation(thread)
        temp_messages=[]
        for message in msgs:
            if isinstance(message,HumanMessage):
                role='user'
            else:
                role='assistant'
            temp_messages.append({'role':role,'content':message.content})
        st.session_state['message_history']=temp_messages

for message in st.session_state['message_history']:
    with st.chat_message(message['role']):
        st.text(message['content'])

config={"configurable":{"thread_id":st.session_state['thread_id']}}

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
            