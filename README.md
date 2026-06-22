# AI Chatbot for College Website 🏛️🤖

A complete, high-level, and visually premium web-based AI Chatbot designed for college websites. It runs **fully offline** (zero API costs or paid keys needed) using a structured SQLite FAQ database, keyword matching, and text similarity search algorithms to prevent hallucination of critical details. 

It features a polished, responsive college home landing page, a floating glassmorphic chatbot widget, and a comprehensive admin management dashboard to add/edit FAQs, inspect conversational logs, view matching metrics, and export analytics.

---

## 🚀 Key Features

* **High-Level UI/UX:** Built with a premium color palette (Indigo Academic primary, Cyan AI details, soft slate, glassmorphic filters).
* **Fully Responsive Widget:** Embedded floating chatbot button with pulsing ring indicator, sliding expandable window, bot typing animation, and quick question chips.
* **Offline AI-Style FAQ Matching:** Uses an advanced keyword overlap parser + `difflib` similarity text metric to calculate a matching confidence percentage.
* **Anti-Hallucination Safe Guard:** Never generates fake admission numbers, fee prices, or academic dates. Automatically responds with a professional fallback if similarity scores are low (< 45%).
* **Admin Dashboard Analytics:** KPIs (Total FAQs, Active items, Total/Today's Chats, Fallbacks, and Low confidence queries). Includes an Insight Panel calculating average scores and top-unanswered items.
* **"Create FAQ from Query" Actions:** Enables admins to instantly transform unanswered queries in log views into pre-filled FAQ creation forms.
* **CSV Export Utilities:** Export full FAQ tables and chat logs to spreadsheet formats at any time.

---

## 🛠️ Tech Stack

* **Frontend:** HTML5, CSS3 (Custom Grid, Variables, Keyframe Animations), Vanilla JavaScript (API fetching, client-side dynamic table search/filter, UI toggles).
* **Backend:** Python Flask (Routing, session authentication, SQLite wrapper).
* **Database:** SQLite (Auto-initialized and seeded with default administrative credentials and 15 default FAQs).

---

## 📂 Project Structure

```text
ai-college-chatbot/
│
├── app.py                     # Main Flask Application & Matching Logic
├── requirements.txt           # Dependency requirements list
├── college_chatbot.db         # SQLite Database (Auto-created on start)
│
├── database/
│   └── schema.sql             # SQL Database schema definitions
│
├── templates/
│   ├── base.html              # Core admin layout skeleton
│   ├── chatbot.html           # Public landing page with chatbot widget
│   ├── login.html             # Glassmorphic admin login
│   ├── dashboard.html         # Analytics & Insight center
│   ├── faqs.html              # FAQ CRUD list & toggles
│   ├── add_faq.html           # Pre-fillable FAQ creation form
│   ├── edit_faq.html          # Pre-filled FAQ edit form
│   └── chat_history.html      # Conversation logs & CSV triggers
│
└── static/
    ├── css/
    │   └── style.css          # CSS Layouts, dark/light themes, animations
    └── js/
        └── script.js          # Chatbot logic, client filtering, modals
```

---

## 📊 Database Schema Explanation

The SQLite database consists of three tables defined in [schema.sql](file:///d:/PROJECTS/FOR/SALES/AI-Chatbot-for-College-Website/database/schema.sql):

1. **`admin`**: Manages secure session login credentials.
   * `id`: Primary key (autoincrement).
   * `username`: Unique username (default is `admin`).
   * `password_hash`: Salted password hash.
2. **`faqs`**: Holds verified college information items.
   * `id`: Primary key.
   * `question`: The student query string.
   * `answer`: The official, verified response.
   * `category`: Categorized group (Admission, Fees, Timing, etc.).
   * `keywords`: Comma-separated keyword tags.
   * `status`: Active or Inactive.
3. **`chat_history`**: Tracks all chat interactions for audit.
   * `id`: Primary key.
   * `user_question`: Query sent by the student.
   * `bot_response`: Match response or fallback text.
   * `matched_faq_id`: FK linking to the matching FAQ row (ON DELETE SET NULL).
   * `matched_category`: Tagged category of matched item.
   * `confidence_score`: Score computed on a 0-100% scale.
   * `is_fallback`: Boolean (0 = match found, 1 = fallback returned).

---

## 🧠 FAQ Matching Heuristics

The chatbot uses a multi-faceted similarity scorer implemented in [app.py](file:///d:/PROJECTS/FOR/SALES/AI-Chatbot-for-College-Website/app.py):

1. **Text Normalization:** Lowercases inputs and strips out punctuation patterns to prevent symbol deviations from throwing off matching.
2. **Sequence Similarity (40% Weight):** Calculates similarity ratio using `difflib.SequenceMatcher` between normalized query and FAQ question.
3. **Token Overlap (30% Weight):** Split-word intersections to measure standard keyword frequency.
4. **Keywords Match (20% Weight):** Inspects matching tags in the comma-separated keyword list.
5. **Category Match (10% Weight):** Checks if the query references a category name.
6. **Dynamic Boosts:**
   * **+15% Boost** for exact keyword matches.
   * **+10% Boost** for explicit category name matches (helps handle short queries like "fees" or "hostel").
7. **Threshold Safeguard:** If the highest score is below **45.0%**, the system serves the fallback reply:
   > *"Sorry, I don't have exact information for this question. Please contact the college admission office or check the official college notice."*

---

## 🗺️ Route Index

### Public (No Login Needed)
* `GET /`: Renders college homepage.
* `GET /chat`: Renders college homepage with chatbot widget expanded.
* `POST /api/chat`: JSON communications API.

### Authentication
* `GET, POST /login`: Admin login portal.
* `GET /logout`: Clears session.

### Admin Dashboard (Protected)
* `GET /dashboard`: Analytics summary & KPIs.
* `GET /faqs`: FAQ table list with filters.
* `GET, POST /faqs/add`: Create new FAQ.
* `GET, POST /faqs/edit/<id>`: Edit FAQ.
* `GET /faqs/toggle/<id>`: Flip FAQ status.
* `GET /faqs/delete/<id>`: Delete FAQ.
* `GET /chat-history`: Audit logs table.
* `GET /chat-history/delete/<id>`: Delete chat record.
* `GET /chat-history/create-faq/<id>`: Prefill FAQ creation from a user question.
* `GET /export/chat-history`: Exports logs as CSV.
* `GET /export/faqs`: Exports FAQs as CSV.

---

## ⚙️ Setup & Installation

### Prerequisites
Make sure you have Python 3.8+ installed on your computer.

### Step 1: Install Dependencies
Open a command prompt/terminal in the project root directory and run:
```bash
pip install -r requirements.txt
```

### Step 2: Run the App
Start the Flask local development server:
```bash
python app.py
```

### Step 3: Open the Portal
Open your web browser and go to:
[http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## 🔑 Default Credentials

To access the administrator dashboard, go to the navbar click **Admin Login** or visit [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login) and enter:

* **Username:** `admin`
* **Password:** `admin123`
