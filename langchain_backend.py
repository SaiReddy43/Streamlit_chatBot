from langgraph.graph import StateGraph,START,END
from langchain_groq import ChatGroq
from typing import TypedDict,Annotated
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage,HumanMessage,AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.message import add_messages

load_dotenv()

class chatState(TypedDict):
    messages:Annotated[list[BaseMessage],add_messages]

llm=ChatGroq(model="openai/gpt-oss-20b")

def chat(state:chatState):
    messages=state['messages']
    response=llm.invoke(messages)
    return {
        "messages":[response]
    }

graph=StateGraph(chatState)

graph.add_node("chat",chat)

graph.add_edge(START,"chat")
graph.add_edge("chat",END)

workflow=graph.compile(InMemorySaver())
# while True:

#     user_input=input("Type Here")
#     print(user_input)
#     if(user_input.lower()=="exit"):
#         break

    
    # config={"configurable":{"thread_id":"thread_1"}}

    # response=workflow.invoke({'messages':[HumanMessage(content=user_input)]},config=config)

    # print(response['messages'][-1].content)