"""הגדרות הפרויקט: נקראות מקובץ .env המקומי, ומשם עוברות לשאר הקוד."""
import os

from dotenv import load_dotenv

load_dotenv()

# חיבור לבסיס הנתונים
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_USER = os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'fittau')

# מפתח להצפנת ה-session של Flask
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-only-change-me')

# קבועים עסקיים מההנחיות: משנים כאן, ולא בתוך הקוד
TRAINING_MINUTES = 60          # משך כל אימון
WINDOW_DAYS = 14               # כמה ימים קדימה אפשר להירשם
MAX_REGULAR_PARTICIPANTS = 20  # מקסימום משתתפים באימון רגיל
WEEKLY_REGULAR_LIMIT = 3       # מקסימום אימונים רגילים בשבוע
FREE_SPECIAL_PER_MONTH = 2     # אימונים מיוחדים חינם בחודש
TIMEZONE = 'Asia/Jerusalem'

# זמן מדומה לבדיקות, בפורמט 2027-01-20 09:00. ריק = הזמן האמיתי
FAKE_NOW = os.getenv('FAKE_NOW', '')