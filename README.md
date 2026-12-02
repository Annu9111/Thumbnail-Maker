# ThumbnailMaker — AI YouTube Thumbnail Generator

Create eye-catching YouTube thumbnails using AI! Upload your headshot, describe your thumbnail idea, and generate thumbnails in different visual styles.

## 🚀 Live Demo

**Frontend:** https://frontend-omega-vert-49.vercel.app/

> **Deployment status:** The frontend is deployed on Vercel. The FastAPI backend has not been deployed yet, so the complete thumbnail-generation workflow is not available on the public website.

## ✨ Features

- Upload a personal headshot.
- Describe your YouTube thumbnail idea using a text prompt.
- Generate 1–3 thumbnail variations.
- Choose from different visual styles:
  - Bold Dramatic
  - Clean Minimal
  - Vibrant Energetic
- Generate images using OpenAI.
- Store generated images using ImageKit.
- Track thumbnail-generation progress.
- View generated thumbnail results.

## 🛠️ Tech Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- SQLModel
- SQLite
- OpenAI API
- ImageKit
- Server-Sent Events (SSE)

## 📁 Project Structure

```text
Thumbnail-Maker/
│
├── backend/
│   ├── services/
│   │   ├── openai.py
│   │   ├── imagekit.py
│   │   └── generator.py
│   │
│   ├── main.py
│   ├── routes.py
│   ├── models.py
│   ├── database.py
│   ├── config.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

## ⚙️ Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Annu9111/Thumbnail-Maker.git
cd Thumbnail-Maker
```

### 2. Start the backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**macOS / Linux:**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file inside the `backend` folder:

```env
OPENAI_API_KEY=your_openai_api_key
IMAGEKIT_PRIVATE_KEY=your_imagekit_private_key
IMAGEKIT_PUBLIC_KEY=your_imagekit_public_key
IMAGEKIT_URL_ENDPOINT=your_imagekit_url_endpoint
```

Never commit your `.env` file or expose private API keys publicly.

### 4. Run the backend server

```bash
uvicorn main:app --reload --port 8000
```

Backend API:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

### 5. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend development URL:

```text
http://localhost:5173
```

## 🔐 Environment Variables

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key |
| `IMAGEKIT_PRIVATE_KEY` | ImageKit private key |
| `IMAGEKIT_PUBLIC_KEY` | ImageKit public key |
| `IMAGEKIT_URL_ENDPOINT` | ImageKit URL endpoint |

## 📌 Deployment Status

| Component | Platform | Status |
|---|---|---|
| Frontend | Vercel | Deployed |
| Backend | Not deployed | Pending |
| Database | SQLite | Local development |
| Image storage | ImageKit | Configured in backend |

## 🔮 Future Improvements

- Deploy the FastAPI backend.
- Connect the deployed frontend to the production API.
- Add user authentication.
- Add thumbnail download options.
- Improve error handling and generation progress.
- Add more thumbnail styles.

## 👩‍💻 Author

**Annu Kumari Soni**

GitHub: https://github.com/Annu9111

---

⭐ If you like this project, consider giving the repository a star!
