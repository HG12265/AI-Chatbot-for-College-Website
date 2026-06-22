-- SQLite Database Schema for AI Chatbot for College Website

-- 1. Admin Table
CREATE TABLE IF NOT EXISTS admin (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);

-- 2. FAQs Table
CREATE TABLE IF NOT EXISTS faqs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    category TEXT NOT NULL, -- e.g., 'Admission', 'Courses', 'Fees', etc.
    keywords TEXT, -- Comma-separated keywords
    status TEXT DEFAULT 'Active', -- 'Active' or 'Inactive'
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. Chat History Table
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_question TEXT NOT NULL,
    bot_response TEXT NOT NULL,
    matched_faq_id INTEGER DEFAULT NULL,
    matched_category TEXT DEFAULT NULL,
    confidence_score REAL DEFAULT 0.0,
    is_fallback INTEGER DEFAULT 0, -- 0 = matched, 1 = fallback
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (matched_faq_id) REFERENCES faqs (id) ON DELETE SET NULL
);
