# Fake News Detection System

Automated system for identifying unreliable news publications using machine learning methods. Classifies news into **Fake News** and **Real News** categories.

## Features

- **Import Data** – upload CSV with news publications (title, text, source, label)
- **SQLite Storage** – persistent storage with integrity control (SHA-256 hashing)
- **Text Preprocessing** – lowercasing, punctuation removal, stop-word filtering, URL/HTML cleaning
- **EDA & Visualization** – class distribution, word frequency, text length, source ranking
- **Vectorization** – TF-IDF and Count Vectorizer (max_features=15000, ngram_range=(1,2))
- **ML Models** – Naive Bayes, Logistic Regression with 5-fold cross-validation
- **Prediction** – classify new texts with confidence score
- **Error Analysis** – confusion matrix, analysis of misclassified samples
- **Reports** – by source, by fakes, by model results (CSV + HTML export)
- **Audit Log** – track all user actions (login, predict, import, training, role changes)
- **Role-based Access** – viewer / moderator / admin
- **Data Integrity** – SHA-256 hash verification for each publication
- **REST API** – `/api/predict`, `/api/news`, `/api/audit`

## Tech Stack

| Component    | Technology             |
|-------------|------------------------|
| Backend     | Python, Flask          |
| Database    | SQLite                 |
| ML          | scikit-learn           |
| NLP         | NLTK, BeautifulSoup    |
| Visualization | matplotlib, seaborn  |
| Auth        | Flask-Login, Werkzeug  |

## Installation

```bash
# 1. Clone the repository
git clone <repo-url>
cd fake-true-news-app

# 2. Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python run.py
```

## Usage

1. Open `http://localhost:5000` in a browser
2. Log in with one of the default accounts:
   - **Admin**: `admin` / `admin123`
   - **Moderator**: `moderator` / `moderator123`
   - **Viewer**: `viewer` / `viewer123`
3. Import a CSV dataset (admin/moderator)
4. Train the model (admin)
5. Check news texts via the Predict form
6. Browse news, generate reports, view audit logs

## API Endpoints

| Method | Endpoint       | Description                     |
|--------|---------------|---------------------------------|
| POST   | `/api/predict` | Classify news text              |
| GET    | `/api/news`    | List all news (optional `?status=fake`) |
| GET    | `/api/audit`   | List audit log entries          |

### Example

```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{"text": "Scientists discover new planet"}' \
  --user admin:admin123
```

## Project Structure

```
├── app/
│   ├── __init__.py      # Flask app factory
│   ├── config.py         # Configuration
│   ├── database.py       # SQLite setup and helpers
│   ├── models.py         # User model (Flask-Login)
│   ├── auth.py           # Authentication routes
│   ├── routes.py         # Main routes and API
│   ├── preprocess.py     # Text cleaning
│   ├── vectorizer.py     # TF-IDF / CountVectorizer
│   ├── train.py          # Model training and evaluation
│   ├── predict.py        # Prediction pipeline
│   ├── integrity.py      # SHA-256 hashing
│   ├── eda.py            # EDA plots
│   ├── error_analysis.py # Error analysis
│   ├── reports.py        # Report generation
│   ├── templates/        # HTML templates
│   └── static/           # CSS
├── tests/
│   ├── test_preprocess.py
│   ├── test_integrity.py
│   └── test_api.py
├── data/                 # Dataset directory
├── reports/              # Generated reports
├── models/               # Trained models
├── requirements.txt      # Python dependencies
└── run.py                # Entry point
```

## Testing

```bash
pytest tests/ -v
```

## Dataset

Recommended: **Fake and Real News Dataset** (FakeNewsNet / Kaggle).  
Place the CSV file in the `data/` directory and import it via the web interface.

## License

MIT
