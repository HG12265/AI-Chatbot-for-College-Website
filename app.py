import os
import re
import sqlite3
import csv
from datetime import datetime
from functools import wraps
from difflib import SequenceMatcher
from dotenv import load_dotenv

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    Response
)
from werkzeug.security import generate_password_hash, check_password_hash

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "college_chatbot_secret_key_2026_x92")

@app.context_processor
def inject_now():
    return {'datetime': datetime}


# Database Helper
def get_db():
    db_path = os.path.join(app.root_path, 'college_chatbot.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# Text Normalizer for AI matching
def normalize_text(text):
    if not text:
        return ""
    text = text.lower()
    # Remove punctuation
    text = re.sub(r'[^\w\s]', '', text)
    return text.strip()

# Helper to extract word stems (first 4 letters) for simple offline NLP
def get_word_stems(tokens_set):
    stems = set()
    for word in tokens_set:
        if len(word) > 3:
            stems.add(word[:4])
        else:
            stems.add(word)
    return stems

# AI Similarity Matching Engine
def calculate_match_score(user_query, faq_question, faq_keywords, faq_category):
    q_clean = normalize_text(user_query)
    faq_clean = normalize_text(faq_question)
    cat_clean = normalize_text(faq_category)
    
    if not q_clean:
        return 0.0
        
    # 1. Sequence similarity ratio (difflib)
    difflib_ratio = SequenceMatcher(None, q_clean, faq_clean).ratio()
    
    # 2. Token overlap ratio
    q_tokens = set(q_clean.split())
    faq_tokens = set(faq_clean.split())
    
    token_overlap = len(q_tokens & faq_tokens)
    token_ratio = token_overlap / max(len(faq_tokens), 1)
    
    # 3. Stem overlap ratio (advanced NLP heuristic)
    q_stems = get_word_stems(q_tokens)
    faq_stems = get_word_stems(faq_tokens)
    stem_overlap = len(q_stems & faq_stems)
    stem_ratio = stem_overlap / max(len(faq_stems), 1)
    
    # 4. Keyword matches
    keywords_list = [normalize_text(k) for k in faq_keywords.split(',')] if faq_keywords else []
    kw_stems = get_word_stems(set(keywords_list))
    
    kw_matches = 0
    kw_exact_overlap = 0
    for kw in keywords_list:
        if not kw:
            continue
        if kw in q_clean:
            kw_matches += 1
        if kw in q_tokens:
            kw_exact_overlap += 1
            
    kw_ratio = kw_matches / len(keywords_list) if keywords_list else 0.0
    
    # Check if stems of keywords overlap with stems of query
    kw_stem_overlap = len(q_stems & kw_stems)
    kw_stem_ratio = kw_stem_overlap / max(len(kw_stems), 1) if kw_stems else 0.0
    
    # 5. Category overlap
    cat_stem = cat_clean[:4] if len(cat_clean) > 3 else cat_clean
    category_match = 1.0 if cat_clean in q_tokens or cat_clean in q_clean or cat_stem in q_stems else 0.0
    
    # Combine scores with weights
    base_score = (
        (difflib_ratio * 0.30) + 
        (token_ratio * 0.20) + 
        (stem_ratio * 0.20) + 
        (kw_ratio * 0.15) + 
        (kw_stem_ratio * 0.10) + 
        (category_match * 0.05)
    )
    
    # Apply boosts for high-relevance markers
    if kw_exact_overlap > 0:
        base_score += 0.15
        
    if kw_stem_overlap > 0:
        base_score += 0.05
        
    if category_match > 0:
        base_score += 0.10
        
    # Cap at 100%
    final_score = min(base_score, 1.0) * 100.0
    return round(final_score, 2)

# Optional Gemini Rephrasing Integration
def rephrase_with_gemini(faq_answer):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return faq_answer
    
    import urllib.request
    import json
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{
            "parts": [{
                "text": f"You are a helpful college website chatbot. Rephrase the following pre-approved FAQ answer to make it more conversational, friendly, and natural. Keep all factual details, fees, contact numbers, dates, and requirements EXACTLY as they are written. Do NOT make up, assume, or add any new facts:\n\n{faq_answer}"
            }]
        }]
    }
    
    try:
        req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')
        with urllib.request.urlopen(req, timeout=4) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            rephrased = res_data['candidates'][0]['content']['parts'][0]['text'].strip()
            if rephrased:
                return rephrased
    except Exception as e:
        # Fallback silently to database answer
        pass
    return faq_answer

# Database Seed helper
def seed_faqs(conn):
    faqs = [
        {
            "question": "What is the admission process for undergraduate courses?",
            "answer": "To apply, fill out the online application form on our portal, upload required documents (10th/12th marksheets, ID proof), and pay the application fee. Admissions are merit-based and subject to eligibility.",
            "category": "Admission",
            "keywords": "apply, admission, undergraduate, registration, join",
            "status": "Active"
        },
        {
            "question": "What courses and branches are offered at the college?",
            "answer": "We offer undergraduate and postgraduate courses in Engineering (Computer Science, Electronics, Mechanical, Civil), Management (BBA, MBA), and Sciences (B.Sc, M.Sc). Please visit the courses page for a full list.",
            "category": "Courses",
            "keywords": "courses, branches, departments, degree, study, programs",
            "status": "Active"
        },
        {
            "question": "What are the tuition fee details for the programs?",
            "answer": "Tuition fees vary by course. Engineering courses range from $1,500 to $2,500 per semester, while Management courses range from $1,200 to $2,000 per semester. Additional fees apply for hostel, transport, and exams.",
            "category": "Fees",
            "keywords": "fees, tuition, payment, cost, semester fee, pricing",
            "status": "Active"
        },
        {
            "question": "What is the eligibility criteria for engineering courses?",
            "answer": "Candidates must have completed 10+2 or equivalent with Physics, Chemistry, and Mathematics as core subjects, securing a minimum of 50% aggregate marks (45% for reserved categories).",
            "category": "Eligibility",
            "keywords": "eligibility, criteria, requirements, percentage, qualification",
            "status": "Active"
        },
        {
            "question": "What documents are required during physical admission verification?",
            "answer": "You must bring: 1. 10th and 12th original marksheets, 2. Transfer and Migration certificates, 3. Character certificate, 4. Identity proof (Aadhar/Passport), 5. Category certificate (if applicable), and 6. Four passport-sized photographs.",
            "category": "Documents",
            "keywords": "documents, certificates, marksheet, verification, papers, photo",
            "status": "Active"
        },
        {
            "question": "Are there hostel facilities available for students?",
            "answer": "Yes, we provide separate hostel facilities for male and female students with 24/7 security, Wi-Fi, laundry, recreation rooms, and a mess serving nutritious vegetarian and non-vegetarian meals.",
            "category": "Hostel",
            "keywords": "hostel, accommodation, rooms, lodging, mess, stay",
            "status": "Active"
        },
        {
            "question": "Does the college provide bus or transport facilities?",
            "answer": "Yes, the college operates a fleet of buses covering major routes across the city and surrounding areas. Students can opt for transport services at the time of admission by paying the annual transport fee.",
            "category": "Transport",
            "keywords": "transport, bus, routes, pickup, travel, commute",
            "status": "Active"
        },
        {
            "question": "What scholarships are available for students?",
            "answer": "We offer merit-based scholarships for students with 90% or above in 10+2, need-based scholarships for families with annual income below threshold, and special sports/defense quota scholarships.",
            "category": "Scholarship",
            "keywords": "scholarship, concession, financial aid, waiver, discount",
            "status": "Active"
        },
        {
            "question": "What is the college placement record and average salary package?",
            "answer": "Our college has a strong placement cell. Over 85% of eligible students get placed annually in top IT and core companies like TCS, Infosys, Cognizant, and Wipro. The average package is $5 LPA, with the highest reaching $15 LPA.",
            "category": "Placement",
            "keywords": "placement, job, recruit, package, salary, companies, hiring",
            "status": "Active"
        },
        {
            "question": "What are the working hours and college timings?",
            "answer": "The college operates from Monday to Friday, between 9:00 AM and 4:30 PM. The central library and computer labs remain open until 6:00 PM for research and studies.",
            "category": "Timing",
            "keywords": "timing, hours, working days, schedule, open, close",
            "status": "Active"
        },
        {
            "question": "How can I contact the college admission office?",
            "answer": "You can contact the admission office at +1 (555) 019-9000 or email us at admissions@college.edu. For general queries, call our main reception at +1 (555) 019-9001.",
            "category": "Contact",
            "keywords": "contact, phone, email, helpline, address, support",
            "status": "Active"
        },
        {
            "question": "What facilities are available at the college library?",
            "answer": "The central library holds over 50,000 books, journals, and digital resources. It features reading halls, discussion rooms, and high-speed internet access. Students can borrow up to 4 books for 14 days.",
            "category": "Library",
            "keywords": "library, books, journals, borrow, study space, digital resources",
            "status": "Active"
        },
        {
            "question": "When are semester exams conducted and where are schedules posted?",
            "answer": "Odd semester exams are typically conducted in November/December, and even semester exams in April/May. Detailed timetables and seating plans are posted on the digital notice board and student portal 3 weeks prior.",
            "category": "Exam",
            "keywords": "exam, semester, timetable, schedule, test, results",
            "status": "Active"
        },
        {
            "question": "Where is the college located and how do I reach it?",
            "answer": "The campus is situated at 500 University Avenue, Academic Hills. It is easily reachable by city public buses, and is located just 2 kilometers away from the nearest metro station.",
            "category": "Location",
            "keywords": "location, address, map, reach, direction, station",
            "status": "Active"
        },
        {
            "question": "What extracurricular activities and clubs are active?",
            "answer": "We have active student clubs, including the Coding Club, Robotics Club, Drama Society, Music & Arts Club, and Sports Council. We host an annual cultural festival, 'Campus Fest', and technical events.",
            "category": "General",
            "keywords": "clubs, activities, sports, festival, events, extra-curricular",
            "status": "Active"
        }
    ]
    cursor = conn.cursor()
    for faq in faqs:
        cursor.execute(
            "INSERT INTO faqs (question, answer, category, keywords, status) VALUES (?, ?, ?, ?, ?)",
            (faq['question'], faq['answer'], faq['category'], faq['keywords'], faq['status'])
        )
    conn.commit()

# DB Initialization
def init_db():
    db_path = os.path.join(app.root_path, 'college_chatbot.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    # Execute Schema
    schema_path = os.path.join(app.root_path, 'database', 'schema.sql')
    if os.path.exists(schema_path):
        with open(schema_path, 'r', encoding='utf-8') as f:
            conn.executescript(f.read())
            
    # Seed Admin
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM admin")
    if cursor.fetchone()[0] == 0:
        hashed = generate_password_hash('admin123')
        cursor.execute("INSERT INTO admin (username, password_hash) VALUES (?, ?)", ('admin', hashed))
        conn.commit()
        
    # Seed FAQs
    cursor.execute("SELECT COUNT(*) FROM faqs")
    if cursor.fetchone()[0] == 0:
        seed_faqs(conn)
        
    conn.close()

# Session decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            flash('Access Denied. Please login first.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== PUBLIC ROUTES ====================

@app.route('/')
def index():
    return render_template('chatbot.html', start_open=False)

@app.route('/chat')
def chat_page():
    return render_template('chatbot.html', start_open=True)

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({"error": "Invalid request body"}), 400
        
    user_message = data['message'].strip()
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400
        
    db = get_db()
    cursor = db.cursor()
    
    # Fetch all Active FAQs
    cursor.execute("SELECT id, question, answer, category, keywords FROM faqs WHERE status = 'Active'")
    active_faqs = cursor.fetchall()
    
    best_faq = None
    best_score = 0.0
    
    # Search and score FAQs
    for faq in active_faqs:
        score = calculate_match_score(
            user_message,
            faq['question'],
            faq['keywords'],
            faq['category']
        )
        if score > best_score:
            best_score = score
            best_faq = faq
            
    # Threshold check
    MATCH_THRESHOLD = 45.0
    
    if best_faq and best_score >= MATCH_THRESHOLD:
        matched_faq_id = best_faq['id']
        matched_category = best_faq['category']
        confidence_score = best_score
        is_fallback = 0
        raw_answer = best_faq['answer']
        # Try optional Gemini rephrasing
        bot_response = rephrase_with_gemini(raw_answer)
    else:
        matched_faq_id = None
        matched_category = None
        confidence_score = best_score
        is_fallback = 1
        bot_response = (
            "Sorry, I don't have exact information for this question. "
            "Please contact the college admission office or check the official college notice."
        )
        
    # Save to Chat History
    try:
        cursor.execute(
            """
            INSERT INTO chat_history 
            (user_question, bot_response, matched_faq_id, matched_category, confidence_score, is_fallback)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_message, bot_response, matched_faq_id, matched_category, confidence_score, is_fallback)
        )
        db.commit()
    except Exception as e:
        db.rollback()
        # Log error in backend, but do not fail the request
        print("Failed to save chat history:", e)
        
    db.close()
    
    return jsonify({
        "bot_response": bot_response,
        "matched_category": matched_category,
        "confidence_score": confidence_score,
        "matched_faq_id": matched_faq_id,
        "is_fallback": is_fallback
    })

# ==================== AUTH ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'admin_logged_in' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please fill in all fields.', 'error')
            return render_template('login.html')
            
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT password_hash FROM admin WHERE username = ?", (username,))
        row = cursor.fetchone()
        db.close()
        
        if row and check_password_hash(row['password_hash'], password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            flash('Successfully logged in as administrator.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    flash('Successfully logged out.', 'success')
    return redirect(url_for('login'))

# ==================== ADMIN ROUTES ====================

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor()
    
    # 1. Total FAQs
    cursor.execute("SELECT COUNT(*) FROM faqs")
    total_faqs = cursor.fetchone()[0]
    
    # 2. Active FAQs
    cursor.execute("SELECT COUNT(*) FROM faqs WHERE status = 'Active'")
    active_faqs = cursor.fetchone()[0]
    
    # 3. Total Chats
    cursor.execute("SELECT COUNT(*) FROM chat_history")
    total_chats = cursor.fetchone()[0]
    
    # 4. Today Chats
    cursor.execute("SELECT COUNT(*) FROM chat_history WHERE date(created_at) = date('now')")
    today_chats = cursor.fetchone()[0]
    
    # 5. Fallback Queries (Unanswered)
    cursor.execute("SELECT COUNT(*) FROM chat_history WHERE is_fallback = 1")
    unanswered_queries = cursor.fetchone()[0]
    
    # 6. Low Confidence Queries (< 50% and not fallback)
    cursor.execute("SELECT COUNT(*) FROM chat_history WHERE confidence_score < 50.0 AND is_fallback = 0")
    low_confidence_queries = cursor.fetchone()[0]
    
    # Recent Chats
    cursor.execute(
        """
        SELECT c.*, f.question as faq_question 
        FROM chat_history c 
        LEFT JOIN faqs f ON c.matched_faq_id = f.id 
        ORDER BY c.created_at DESC LIMIT 6
        """
    )
    recent_chats = cursor.fetchall()
    
    # Most Asked Categories
    cursor.execute(
        """
        SELECT matched_category, COUNT(*) as count 
        FROM chat_history 
        WHERE matched_category IS NOT NULL 
        GROUP BY matched_category 
        ORDER BY count DESC LIMIT 5
        """
    )
    most_asked_categories = cursor.fetchall()
    
    # Low confidence queries for action panel
    cursor.execute(
        """
        SELECT id, user_question, confidence_score, created_at 
        FROM chat_history 
        WHERE is_fallback = 1 OR confidence_score < 50.0 
        ORDER BY created_at DESC LIMIT 5
        """
    )
    low_conf_actions = cursor.fetchall()
    
    # Average Confidence Score
    cursor.execute("SELECT AVG(confidence_score) FROM chat_history WHERE is_fallback = 0")
    avg_conf_row = cursor.fetchone()
    avg_confidence = round(avg_conf_row[0], 2) if avg_conf_row and avg_conf_row[0] is not None else 0.0
    
    db.close()
    
    # Analytics suggestions
    insights = []
    if unanswered_queries > 0:
        insights.append(f"There are {unanswered_queries} unanswered fallback queries. Consider creating new FAQs from these questions to improve coverage.")
    if avg_confidence < 60.0 and total_chats > 5:
        insights.append("Average matching confidence is low. Adding more comma-separated keywords to your FAQs can significantly improve matching accuracy.")
    if total_faqs - active_faqs > 0:
        insights.append(f"You have {total_faqs - active_faqs} inactive FAQ(s). Turn them on in FAQ management to make them available to the chatbot.")
    if len(insights) == 0:
        insights.append("Your AI chatbot is running smoothly! Keep reviewing chat history periodically for new candidate queries.")
        
    return render_template(
        'dashboard.html',
        total_faqs=total_faqs,
        active_faqs=active_faqs,
        total_chats=total_chats,
        today_chats=today_chats,
        unanswered_queries=unanswered_queries,
        low_confidence_queries=low_confidence_queries,
        recent_chats=recent_chats,
        most_asked_categories=most_asked_categories,
        low_conf_actions=low_conf_actions,
        avg_confidence=avg_confidence,
        insights=insights
    )

# FAQ Management
@app.route('/faqs')
@login_required
def faqs_list():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM faqs ORDER BY category ASC, id DESC")
    faqs = cursor.fetchall()
    db.close()
    
    # Categories list for filters
    categories = [
        "Admission", "Courses", "Fees", "Eligibility", "Documents",
        "Hostel", "Transport", "Scholarship", "Placement", "Timing",
        "Contact", "Library", "Exam", "Location", "General"
    ]
    return render_template('faqs.html', faqs=faqs, categories=categories)

@app.route('/faqs/add', methods=['GET', 'POST'])
@login_required
def add_faq():
    categories = [
        "Admission", "Courses", "Fees", "Eligibility", "Documents",
        "Hostel", "Transport", "Scholarship", "Placement", "Timing",
        "Contact", "Library", "Exam", "Location", "General"
    ]
    
    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        answer = request.form.get('answer', '').strip()
        category = request.form.get('category', '')
        keywords = request.form.get('keywords', '').strip()
        status = request.form.get('status', 'Active')
        
        if not question or not answer or not category:
            flash('Question, Answer, and Category are required.', 'error')
            return render_template('add_faq.html', categories=categories)
            
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO faqs (question, answer, category, keywords, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (question, answer, category, keywords, status)
            )
            db.commit()
            flash('FAQ successfully created.', 'success')
            return redirect(url_for('faqs_list'))
        except Exception as e:
            db.rollback()
            flash(f'Database error: {str(e)}', 'error')
        finally:
            db.close()
            
    # Check if we are creating FAQ from a chat query
    prefilled_question = request.args.get('query_text', '')
    return render_template('add_faq.html', categories=categories, prefilled_question=prefilled_question)

@app.route('/faqs/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_faq(id):
    categories = [
        "Admission", "Courses", "Fees", "Eligibility", "Documents",
        "Hostel", "Transport", "Scholarship", "Placement", "Timing",
        "Contact", "Library", "Exam", "Location", "General"
    ]
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT * FROM faqs WHERE id = ?", (id,))
    faq = cursor.fetchone()
    
    if not faq:
        db.close()
        flash('FAQ not found.', 'error')
        return redirect(url_for('faqs_list'))
        
    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        answer = request.form.get('answer', '').strip()
        category = request.form.get('category', '')
        keywords = request.form.get('keywords', '').strip()
        status = request.form.get('status', 'Active')
        
        if not question or not answer or not category:
            flash('Question, Answer, and Category are required.', 'error')
            db.close()
            return render_template('edit_faq.html', faq=faq, categories=categories)
            
        try:
            cursor.execute(
                """
                UPDATE faqs 
                SET question = ?, answer = ?, category = ?, keywords = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (question, answer, category, keywords, status, id)
            )
            db.commit()
            flash('FAQ successfully updated.', 'success')
            return redirect(url_for('faqs_list'))
        except Exception as e:
            db.rollback()
            flash(f'Error updating FAQ: {str(e)}', 'error')
        finally:
            db.close()
            
    db.close()
    return render_template('edit_faq.html', faq=faq, categories=categories)

@app.route('/faqs/toggle/<int:id>')
@login_required
def toggle_faq(id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT status FROM faqs WHERE id = ?", (id,))
    faq = cursor.fetchone()
    
    if not faq:
        db.close()
        flash('FAQ not found.', 'error')
        return redirect(url_for('faqs_list'))
        
    new_status = 'Inactive' if faq['status'] == 'Active' else 'Active'
    try:
        cursor.execute("UPDATE faqs SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_status, id))
        db.commit()
        flash(f"FAQ status set to {new_status}.", 'success')
    except Exception as e:
        db.rollback()
        flash(f"Failed to toggle status: {str(e)}", 'error')
    finally:
        db.close()
        
    return redirect(url_for('faqs_list'))

@app.route('/faqs/delete/<int:id>')
@login_required
def delete_faq(id):
    db = get_db()
    cursor = db.cursor()
    
    # We allow deleting FAQ, but the chat history rows referencing this FAQ
    # will set matched_faq_id to NULL due to ON DELETE SET NULL constraint.
    try:
        cursor.execute("DELETE FROM faqs WHERE id = ?", (id,))
        db.commit()
        flash('FAQ successfully deleted.', 'success')
    except Exception as e:
        db.rollback()
        flash(f'Failed to delete FAQ: {str(e)}', 'error')
    finally:
        db.close()
        
    return redirect(url_for('faqs_list'))

# Chat History Management
@app.route('/chat-history')
@login_required
def chat_history():
    db = get_db()
    cursor = db.cursor()
    
    cursor.execute(
        """
        SELECT c.*, f.question as faq_question 
        FROM chat_history c 
        LEFT JOIN faqs f ON c.matched_faq_id = f.id 
        ORDER BY c.created_at DESC
        """
    )
    chats = cursor.fetchall()
    db.close()
    
    categories = [
        "Admission", "Courses", "Fees", "Eligibility", "Documents",
        "Hostel", "Transport", "Scholarship", "Placement", "Timing",
        "Contact", "Library", "Exam", "Location", "General"
    ]
    return render_template('chat_history.html', chats=chats, categories=categories)

@app.route('/chat-history/delete/<int:id>')
@login_required
def delete_chat(id):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("DELETE FROM chat_history WHERE id = ?", (id,))
        db.commit()
        flash('Chat log successfully deleted.', 'success')
    except Exception as e:
        db.rollback()
        flash(f'Failed to delete chat log: {str(e)}', 'error')
    finally:
        db.close()
        
    return redirect(url_for('chat_history'))

@app.route('/chat-history/create-faq/<int:id>')
@login_required
def create_faq_from_query(id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT user_question FROM chat_history WHERE id = ?", (id,))
    row = cursor.fetchone()
    db.close()
    
    if not row:
        flash('Chat query not found.', 'error')
        return redirect(url_for('chat_history'))
        
    # Redirect to the Add FAQ page with the user question pre-filled in query parameter
    return redirect(url_for('add_faq', query_text=row['user_question']))

# CSV Exporters
@app.route('/export/chat-history')
@login_required
def export_chat_csv():
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        """
        SELECT id, user_question, bot_response, matched_faq_id, matched_category, confidence_score, is_fallback, created_at 
        FROM chat_history 
        ORDER BY created_at DESC
        """
    )
    rows = cursor.fetchall()
    db.close()
    
    def generate():
        data = csv.writer(WriteBuffer())
        yield data.writerow([
            "Chat ID", "User Question", "Bot Response", "Matched FAQ ID", 
            "Category", "Confidence Score (%)", "Fallback Status", "Created Date"
        ])
        for row in rows:
            is_fallback_text = "Fallback" if row['is_fallback'] == 1 else "Matched"
            yield data.writerow([
                row['id'],
                row['user_message'] if 'user_message' in row.keys() else row['user_question'],
                row['bot_response'],
                row['matched_faq_id'] if row['matched_faq_id'] is not None else "N/A",
                row['matched_category'] if row['matched_category'] is not None else "N/A",
                row['confidence_score'],
                is_fallback_text,
                row['created_at']
            ])
            
    class WriteBuffer:
        def write(self, value):
            return value

    response = Response(generate(), mimetype='text/csv')
    response.headers.set("Content-Disposition", "attachment", filename=f"college_chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    return response

@app.route('/export/faqs')
@login_required
def export_faqs_csv():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id, question, answer, category, keywords, status, created_at, updated_at FROM faqs ORDER BY id ASC")
    rows = cursor.fetchall()
    db.close()
    
    def generate():
        data = csv.writer(WriteBuffer())
        yield data.writerow(["FAQ ID", "Question", "Answer", "Category", "Keywords", "Status", "Created At", "Updated At"])
        for row in rows:
            yield data.writerow([
                row['id'],
                row['question'],
                row['answer'],
                row['category'],
                row['keywords'] if row['keywords'] else "",
                row['status'],
                row['created_at'],
                row['updated_at']
            ])
            
    class WriteBuffer:
        def write(self, value):
            return value

    response = Response(generate(), mimetype='text/csv')
    response.headers.set("Content-Disposition", "attachment", filename=f"college_faqs_dataset_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    return response

if __name__ == '__main__':
    init_db()
    app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
