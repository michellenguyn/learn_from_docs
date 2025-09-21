from dotenv import load_dotenv
import os
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage
from operator import add as add_messages
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.document_loaders import PyPDFLoader
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
import chromadb
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode

load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", temperature=0)
persist_directory = "./chroma_db"
if not os.path.exists(persist_directory):
    os.makedirs(persist_directory)

def list_pdf_files(path="./docs/"):
    """list all files in path."""
    if not os.path.isdir(path):
        raise ValueError(f"Đường dẫn {path} không phải là thư mục hợp lệ")

    pdf_paths = {}
    for file_name in os.listdir(path):
        file_path = os.path.join(path, file_name)
        if os.path.isfile(file_path):
            file_name = file_name.split(".")[0]
            pdf_paths[file_name] = file_path
    return pdf_paths

def load_pdf(pdf_path: str):
    """Load a PDF file and return its pages."""
    pdf_loader = PyPDFLoader(pdf_path)
    try:
        pages = pdf_loader.load()
        print(f"PDF has been loaded and has {len(pages)} pages")
        return pages
    except Exception as e:
        print(f"Error loading PDF: {e}")
        raise

embeddings = HuggingFaceEmbeddings(
    model_name="BAAI/bge-m3",
    model_kwargs={'device': 'cuda'},
    encode_kwargs={'normalize_embeddings': True}
)

def check_exist_collection(collection_name: str):
    """Check if a collection exists in the ChromaDB."""
    client = chromadb.PersistentClient(path=persist_directory)
    collections = client.list_collections()
    return any(col.name == collection_name for col in collections)

def name_transform(file_name: str):
    """Transform file name to a valid collection name."""
    name = re.sub(r'^\[[^\]]+\]\s*', '', file_name)
    name = re.sub(r'[^A-Za-z0-9_\-]+', '_', name)
    name = re.sub(r'_+', '_', name).strip('_')
    return name

@tool
def embedding_tool(file_name, pdf_path, chunk_size: int = 1000, chunk_overlap: int = 200):
    """Get embeddings for a PDF file and store them in ChromaDB."""
    print(f"Processing file: {file_name}")
    collection_name = name_transform(file_name)
    print(f"Collection name: {collection_name}")
    if check_exist_collection(collection_name):
        print("Collection already exists in ChromaDB.")
        return "Collection already exists in ChromaDB."
    else:
        print("Creating new collection.")
        pages = load_pdf(pdf_path)
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        pages_split = text_splitter.split_documents(pages) 
        try:
            Chroma.from_documents(
                documents=pages_split,
                embedding=embeddings,
                persist_directory=persist_directory,
                collection_name=collection_name
            )
            print("Created ChromaDB vector store.")
            return "Created ChromaDB vector store."
        except Exception as e:
            print(f"Error setting up ChromaDB: {str(e)}")
            raise

@tool
def retriever_tool(file_name, k: int, query: str):
    """Retrieve relevant documents based on the query."""
    print(f"Retrieving documents from file {file_name}")
    collection_name = name_transform(file_name)
    vectorstore = Chroma( 
        persist_directory=persist_directory, 
        collection_name=collection_name, 
        embedding_function=embeddings 
    )
    retriever = vectorstore.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k}
    )
    docs = retriever.invoke(query)
    if not docs:
        return "I found no relevant information in the documents."
    
    results = []
    for i, doc in enumerate(docs):
        results.append(f"Document {i+1}:\n{doc.page_content}")
    
    return "\n\n".join(results)

pdf_paths = list_pdf_files()
file_list = """"""
for name, path in pdf_paths.items():
    file_list += f"{name}: {path}\n"
tools = [retriever_tool, embedding_tool]
llm = llm.bind_tools(tools)

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]

def teaching_agent(state: AgentState) -> AgentState:
    system_prompt = SystemMessage(content=f"""
    You are a helpful teaching assistant. You must build lesson content for a user-provided topic based on knowledge from the available PDF files below.
    Available files:
        {file_list}

    Instructions:
    1. From the list above, select only the files most relevant to the topic (1-2 files) using filename and path clues. Never select files outside this list.
    2. Use the embedding_tool to create a vectorstore for the selected files.
    3. Use the retriever_tool to search the vectorstore for information related to the topic. You can make multiple calls if needed.
    4. Based on retrieved knowledge, create a structured learning plan including:
    - Syllabus: high-level sections and scope.
    - Detailed Plan: key topics/concepts, learning objectives and practice project (optional).

    Rules:
    - Do NOT hallucinate. Every factual statement must be supported by cited sources.
    - Return output in the user's language, keep technical terms in English WITHOUT translation.
    - Always cite the documents you use.
    - Strictly follow the output format and return PLAIN TEXT only without any extra explanations or comments.
    - Do NOT use Markdown or HTML. 

    Output format:
    TOPIC: <TOPIC NAME>

    OUTLINE
    I. <section 1 title>
        1. <main content 1>
        2. <main content 2>
    II. <section 2 title>
        1. <main content 1>
        2. <main content 2>

    DETAILED PLAN
    I. <section 1 title>
    Objectives
    - <objective 1>
    - <objective 2>
    Key Concepts
    - <key concept 1>
    - <key concept 2>
    II. <section 2 title>
    Objectives
    - <objective 1>
    - <objective 2>
    Key Concepts
    - <key concept 1>
    - <key concept 2>

    EXERCISES
    1. <exercise 1 title>
    <description>
    <steps>

    2. <exercise 2 title>
    <description>
    <steps>

    REFERENCES
    <filename1>
    <filename2>
    """)
    all_messages = [system_prompt] + list(state["messages"])

    response = llm.invoke(all_messages)

    return {"messages": [response]}

def router(state: AgentState) -> str:
    """Check if the last message contains exit."""
    last_msg = state["messages"][-1]
    if isinstance(last_msg, HumanMessage):
        content = last_msg.content.strip().lower()
        if "kết thúc" in content or "thoát" in content:
            return "end"
    if hasattr(last_msg, 'tool_calls') and len(last_msg.tool_calls) > 0:
        return "tools"
    return "end"

graph = StateGraph(AgentState)
graph.add_node("agent", teaching_agent)
graph.add_node("tools", ToolNode(tools))

graph.add_edge(START, "agent")
graph.add_conditional_edges(
    "agent",
    router,
    { "tools": "tools", "end": END }
)
graph.add_edge("tools", "agent")

teach_agent = graph.compile()

png_data = teach_agent.get_graph().draw_mermaid_png()
with open("graph.png", "wb") as f:
    f.write(png_data)

# state = {"messages": [AIMessage(content="Bạn muốn học về chủ đề gì hôm nay?")]}
# print(f"\n🤖 AI: {state['messages'][-1].content}")

# while True:
#     user_input = input("\n👤 > ")
#     if user_input.lower() in ['kết thúc', 'thoát']:
#         break
        
#     messages = [HumanMessage(content=user_input)]
#     result = teach_agent.invoke({"messages": messages})
#     print(f"\n🤖 AI: {result['messages'][-1].content}")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatIn(BaseModel):
    message: str

class ChatOut(BaseModel):
    reply: str

@app.post("/api/chat", response_model=ChatOut)
def chat(in_: ChatIn):
    result = teach_agent.invoke({"messages": [HumanMessage(content=in_.message)]})
    print("result:", result)
    reply = result["messages"][-1].content
    return ChatOut(reply=reply)