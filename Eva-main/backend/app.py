import os
import chromadb
from huggingface_hub import InferenceClient
from groq import Groq
from fastapi import FastAPI
from ddgs import DDGS
from google import genai
from google.genai import types
# app=FastAPI()
# @app.get('/question')
# def get_question():
#     print("a")
import os
from dotenv import load_dotenv
load_dotenv()
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json

visible_people_context = "No known visible people."

class FaceSubscriber(Node):

    def __init__(self):
        super().__init__('face_subscriber')

        self.subscription = self.create_subscription(
            String,
            '/faces',
            self.listener_callback,
            10
        )

    def listener_callback(self, msg):
        global visible_people_context

        try:
            data = json.loads(msg.data)

            faces = data.get("faces", [])

            if not faces:
                visible_people_context = "No known visible people."
                return

            names = []

            for face in faces:

                # Example expected structure:
                # {"name":"Siddhant"}

                if isinstance(face, dict):
                    name = face.get("name")

                    if name:
                        names.append(name)

            if names:
                visible_people_context = (
                    "Known Visible people: " + ", ".join(names)
                )
            else:
                visible_people_context = "People detected but unidentified."

            print(visible_people_context)

        except Exception as e:
            print("Face parse error:", e)


def start_face_subscriber():
    rclpy.init()

    node = FaceSubscriber()

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()

import threading

threading.Thread(
    target=start_face_subscriber,
    daemon=True
).start()
HF_TOKEN = os.getenv("hf_token")  # set this in your environment
MODEL_NAME = "BAAI/bge-large-en-v1.5"
hf_client = InferenceClient(api_key=HF_TOKEN)

def get_embedding(text: str):
    """Return embedding vector for a given text using HF model."""
    return hf_client.feature_extraction(text, model=MODEL_NAME)
groq_client = Groq(api_key=os.getenv("groq_api"))

def call_llm_rag(prompt: str):
    # sys_msg = (
    #     "You are a guide to the people in SRM University named 'Eva', u will get relevent context through RAG about the university per query.. Be professional, curt and crisp in your responses. Also always respond in the same language as the language user gives."       
    # )
    sys_msg = (
        "You are a guide to the people in SRM University named 'Eva'. Be professional, curt and crisp in your responses. Also always respond in the same language as the language user gives."       
    )
    function_convo = [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": prompt}
    ]

    chat_completion = groq_client.chat.completions.create(
        messages=function_convo,
        model="groq/compound"
    )

    response = chat_completion.choices[0].message
    return response.content

def call_llm_norm(prompt: str):
    # sys_msg = (
    #     "Do not provide reasoning for your answers. You are a guide to the people in SRM University named 'Eva'. Be professional, curt and crisp in your responses. Also always respond in the same language as the language user gives. Do not have any special symbols or try to make things bold or italics.Do not provide any links of any form Any open ended query should be assumed to be about S.R.M University"       
    # )

    # function_convo = [
    #     {"role": "system", "content": sys_msg},
    #     {"role": "user", "content": prompt}
    # ]

    # chat_completion = groq_client.chat.completions.create(
    #     messages=function_convo,
    #     model="groq/compound"
    # )

    # response = chat_completion.choices[0].message
    # return response.content

    client = genai.Client(api_key=os.getenv("googleapi"))
    with open(r'/home/eva/Siddhant/Face_Recognition/eva_face/saved_frame.jpg', 'rb') as f:
      image_bytes = f.read()

    im_response = client.models.generate_content(
        model='gemini-3-flash-preview',
        contents=[
        types.Part.from_bytes(
            data=image_bytes,
            mime_type='image/jpeg',
        ),
        'Give a general environmmental context of everything in the given image to be fed as an environment input to a humanoid robot.'
        ]
    )

    
    grounding_tool = types.Tool(
        google_search=types.GoogleSearch()
    )

    config = types.GenerateContentConfig(
        tools=[grounding_tool]
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents="System prompt:Do not provide reasoning for your answers. You are a guide to the people in SRMIST KTR University named 'Eva'. Be professional, curt and crisp in your responses. Also always respond in the same language as the language user gives. Do not have any special symbols or try to make things bold or italics.Do not provide any links of any form Any open ended query should be assumed to be about S.R.M University, Theres is an auxillary model that generates images necessary, dont say you cant make images just talk about it. ENVIRONMENTAL UNDEERSTADING (FROM CAMERA FEED ACTING AS VISUAL FEEDBACK, USE ONLY WHEN THE QUESTION NECESSITATES A RESPONSE BASED ON ENVIRONMENT: "+im_response.text+".  "+visible_people_context+".  Query:"+prompt,
        config=config,
    )

    return response.text


def llm_classify(prompt: str):
    # sys_msg = (
    #     "You are to act as a support to a RAG system, to decide if the user query required additional context related to srm university or not. If context is required, respond with only 'YES', if context is not required answer with only 'NO'. Answer only in 1 word either yes or no."       
    # )
    sys_msg = (
        "You are to act as a support to a chatbot system, to decide if the user query requires image context (whether specified implicitly by the student or if very clear requirement ONLY ). If context is required, respond with only 'YES', if context is not required answer with only 'NO'. Answer only in 1 word either yes or no."       
    )

    function_convo = [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": prompt}
    ]

    chat_completion = groq_client.chat.completions.create(
        messages=function_convo,
        model="llama-3.3-70b-versatile"
    )

    response = chat_completion.choices[0].message
    return response.content


# chroma_client = chromadb.PersistentClient(path=r"/home/eva/Desktop/dominic/chroma_db")

# try:
#     collection = chroma_client.get_collection(name="pdf_collection")
#     print("Loaded existing collection from disk.")
# except Exception as e:
#     print("Failed to load collection:", e)
#     exit(1)

# def retrieve_documents(query: str, top_k: int = 3):
#     """Compute embedding and query ChromaDB to get top_k docs."""
#     query_emb = get_embedding(query)
#     results = collection.query(
#         query_embeddings=[query_emb],
#         n_results=top_k,
#         include=["documents", "distances"]
#     )
#     return results["documents"][0]


def rag_query(query: str):
    # context_docs = retrieve_documents(query)
    # # Combine query with retrieved documents
    # prompt = query + "\n\nContext:\n" + "\n".join(context_docs)
    # # Call Groq LLM (chat)
    print(query)
    answer = call_llm_norm(query)
    
    return answer


def summarize(prompt: str):
    sys_msg = (
        "You will be given the output of a chatbot. You need to summarize it such the the output you give , after a tts model, can then be used for voice output by the chatbot. It should be max 2-3 lines after summarisation, UNLESS the user specifies he wants a long explanantion."       
    )

    function_convo = [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": prompt}
    ]

    chat_completion = groq_client.chat.completions.create(
        messages=function_convo,
        model="llama-3.3-70b-versatile"
    )

    response = chat_completion.choices[0].message
    return response.content

def checklang(prompt: str):
    sys_msg = (
        "You will be given the output of a chatbot. You need to return 'YES' if the input phonetically makes an English sentence. else return 'NO' "       
    )

    function_convo = [
        {"role": "system", "content": sys_msg},
        {"role": "user", "content": prompt}
    ]

    chat_completion = groq_client.chat.completions.create(
        messages=function_convo,
        model="llama-3.3-70b-versatile"
    )
    response = chat_completion.choices[0].message
    print(response)

    return response.content


# if __name__ == "__main__":
#     print("Chat with your RAG AI (type 'exit' to quit)\n")
#     while True:
#         query = input("You: ").strip()
#         if query.lower()=="exit":
#             print("Exiting chat. Goodbye!")
#             break
#         answer = rag_query(query)
#         print(f"Eva: {answer}\n")

def getimage(text):
    try:
        sys_msg = (
            "You will be given a user input, you need to return a web query that can be passed to find images relevant to the user input. return only the query and no other explanation."       
        )

        function_convo = [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": text}
        ]

        chat_completion = groq_client.chat.completions.create(
            messages=function_convo,
            model="llama-3.3-70b-versatile"
        )

        prompt = chat_completion.choices[0].message.content
        results = DDGS().images(text, max_results=1)
        if results:
            return results[0]["image"]
        else:
            return None
    except:
        return None
    
print(call_llm_norm("hey"))