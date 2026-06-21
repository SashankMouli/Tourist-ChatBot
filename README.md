# Tourist Chatbot

A full-stack AI travel assistant that helps users explore tourist destinations, ask travel-related questions, and get recommendations for places in and around Visakhapatnam.

## ✨ Features
- Conversational travel assistant for tourist queries
- Live place lookups using public APIs
- Support for city-specific recommendations
- Frontend landing page to showcase the project
- Backend API for chatbot responses

## 🧰 Tech Stack
- **Backend:** Python, Flask, pandas, sentence-transformers
- **Frontend:** React, Vite, TypeScript, Tailwind CSS
- **AI/ML:** Sentence embeddings + LLM-based response generation

## 📁 Project Structure
- `app.py` — Flask backend API
- `project/` — React frontend for the landing page and chat UI
- `scripts/` — utility scripts
- `tourist.xlsx` — dataset used for question/answer retrieval

## 🚀 Getting Started

### 1) Backend setup
```bash
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### 2) Frontend setup
```bash
cd project
npm install
npm run dev
```

> The frontend expects the backend API to be running on the configured proxy endpoint.

## 🧪 Notes
- The backend uses external APIs for live tourism information.
- Some responses depend on the availability of local models/services.
- The notebook in `QA training.ipynb` is included for reference and experimentation.

## 📌 Portfolio Tip
This repo is a strong portfolio project because it combines:
- AI/chatbot logic
- backend API development
- frontend UI design
- real-world data integration
