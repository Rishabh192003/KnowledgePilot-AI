# KnowledgePilot AI

A Retrieval-Grounded AI Assistant powered by Google Gemini and MongoDB.

KnowledgePilot AI is a backend conversational AI system capable of answering questions from stored knowledge, summarizing articles, and generating complete articles through a guided multi-step workflow.

Unlike traditional chatbots that rely purely on general model knowledge, this system retrieves contextual data from a database and generates grounded responses using an LLM.

---
## LLM Invocation Strategy

The system implements a hybrid LLM invocation mechanism.

The assistant can interact with the Gemini model using two methods:
1. Official SDK-based interaction
2. Direct REST API request fallback

This design improves reliability and debugging capability.  
If one invocation pathway fails or returns incomplete responses, the system can still successfully obtain a model output through the alternate path.

This approach simulates real-world production systems where AI services must remain available even during API inconsistencies.

## Key Features

* Retrieval-based question answering from MongoDB knowledge base
* Contextual article summarization
* Multi-step article writing AI agent
* Session-based conversational memory
* FastAPI REST API interface
* Prompt-engineered structured responses

---

## System Architecture

Client Request
→ FastAPI Server
→ Conversation Logic
→ MongoDB Retrieval
→ Gemini LLM
→ Structured Response

The assistant first retrieves relevant knowledge and then generates the response, reducing hallucinations.

---
## Grounded Responses

Unlike general-purpose chatbots, the assistant answers questions based only on stored knowledge retrieved from the database.  
This significantly reduces hallucinations and makes the system suitable for documentation assistants, support bots, and internal knowledge tools.

## Tech Stack

* Python
* FastAPI
* MongoDB Atlas
* Google Gemini API
* Prompt Engineering
* REST APIs

---

## Example Capabilities

### Knowledge Assistant

User:

> summarize article 1

AI:
Returns a complete summary based only on stored database content.

### Article Writing Agent

User:

> write a new article on sports

AI:

1. Asks for audience
2. Suggests titles
3. Generates a full article

This demonstrates a stateful AI workflow agent rather than a simple chatbot.

---

## Installation

### 1. Clone Repository

git clone https://github.com/Rishabh192003/knowledgepilot-ai.git
cd knowledgepilot-ai

### 2. Create Virtual Environment

python -m venv venv
venv\Scripts\activate

### 3. Install Dependencies

pip install -r requirements.txt

---

## Environment Variables

Create a `.env` file:

GOOGLE_API_KEY=your_gemini_api_key
MONGO_URI=your_mongodb_connection_string
DATABASE_NAME=ai_assistant
COLLECTION_NAME=articles

---

## Run the Project

python api.py

Open in browser:
http://127.0.0.1:8000/docs

---

## API Endpoint

### POST /chat

Example:

{
"session_id": "user1",
"message": "summarize article 1",
"text": ""
}

---

## Future Improvements

* Vector search (RAG embeddings)
* Web UI frontend
* Multi-document upload
* Tool-using AI agent

---

## Author

Rishabh Jain
https://github.com/Rishabh192003