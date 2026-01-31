import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'secret' 

DB_NAME = "database.db"

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.Error as e:
        print(f"Błąd połączenia z bazą: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                rating INTEGER NOT NULL,
                review_text TEXT,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        conn.commit()
        conn.close()

class MovieReview:
    def __init__(self, id, title, rating, review_text, author):
        self.id = id
        self.title = title
        self.rating = rating
        self.review_text = review_text
        self.author = author

    def get_stars(self):
        return "★" * self.rating + "☆" * (10 - self.rating)

def bubble_sort_reviews(reviews_list):
    n = len(reviews_list)
    for i in range(n):
        for j in range(0, n - i - 1):
            if reviews_list[j].rating < reviews_list[j + 1].rating:
                reviews_list[j], reviews_list[j + 1] = reviews_list[j + 1], reviews_list[j]
    return reviews_list

@app.route('/')
def index():
    conn = get_db_connection()
    reviews_data = conn.execute('''
        SELECT reviews.id, title, rating, review_text, users.username 
        FROM reviews 
        JOIN users ON reviews.user_id = users.id
    ''').fetchall()
    conn.close()

    reviews_objects = []
    for row in reviews_data:
        review_obj = MovieReview(row['id'], row['title'], row['rating'], row['review_text'], row['username'])
        reviews_objects.append(review_obj)

    sorted_reviews = bubble_sort_reviews(reviews_objects)

    return render_template('index.html', reviews=sorted_reviews)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
            conn.commit()
            flash('Zarejestrowano pomyślnie! Zaloguj się.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Taki użytkownik już istnieje.', 'error')
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('index'))
        else:
            flash('Błędny login lub hasło.', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/add', methods=['GET', 'POST'])
def add_review():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title']
        try:
            rating = int(request.form['rating'])
            if rating < 1 or rating > 10:
                raise ValueError("Ocena poza skalą")
        except ValueError:
            flash('Ocena musi być liczbą od 1 do 10', 'error')
            return redirect(url_for('add_review'))
            
        review_text = request.form['review_text']

        conn = get_db_connection()
        conn.execute('INSERT INTO reviews (title, rating, review_text, user_id) VALUES (?, ?, ?, ?)',
                     (title, rating, review_text, session['user_id']))
        conn.commit()
        conn.close()
        return redirect(url_for('index'))

    return render_template('add.html')

if __name__ == '__main__':
    init_db() 
    app.run(debug=True)