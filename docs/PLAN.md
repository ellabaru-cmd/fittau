<div dir="rtl">

# FITTAU – תכנית עבודה לחלק ב׳ (הנדסת מערכות מידע)

Dec 14, 2026 · @hila

## תמונת מצב

חלק ב׳ הוא אפליקציית Flask שרצה מול בסיס הנתונים מחלק א׳, מתארחת ב-PaaS ומוגשת עם קישור ל-GitHub. משקל הציון: 80% פונקציונליות מלאה, 10% קריאות ותיעוד קוד, 10% עיצוב וחוויית משתמש. מועד ההגשה לפי ההנחיות הוא 11.01.2027. ב-Study Organizer רשום 17.01.2027, ולכן כדאי לוודא במודל איזה מהם נכון. התכנית בנויה לסיים עד 08.01.2027.

**מה כבר קיים בתיקיית הפרויקט**

- `FITTAU_schema.sql`: סכמה מנורמלת ב-MySQL 8 עם 10 טבלאות: manager, trainee, trainer, special\_training\_type, trainer\_certification, fixed\_slot, training, registration, subscription\_plan, subscription\_purchase.
- `Group_06_PartA.docx`: ERD, הנחות תכנון ושאילתות לחמשת הדוחות של חלק א׳.
- `סכמה טבלאית מנורמלת.mwb` ו-png: מודל ה-Workbench.
- אין עדיין קוד Python, אין repository ואין נתוני התחלה.

**מה צריך לתקן בקובץ ה-SQL לפני שמתחילים**

- בשורת היצירה של special\_training\_type יש טקסט שהודבק בטעות: `CREATE TABLfixed_slotE special_training_type`. הקובץ לא ירוץ עד שזה יתוקן ל-`CREATE TABLE special_training_type`.
- בסוף הקובץ נמצאת שאילתת דוח 1 עם `SET @now`. היא שייכת לקובץ נפרד של שאילתות, לא לסכמה.
- משך אימון של 60 דקות כתוב בתוך השאילתות (`INTERVAL 60 MINUTE`). באפליקציה הוא צריך להיות קבוע אחד בקוד, למשל `TRAINING_MINUTES = 60`.

**מה הסכמה כבר נותנת לאפליקציה**

- המפתח הראשי של registration (מתאמן, מועד, תאריך) חוסם הרשמה מחדש אחרי ביטול, בלי קוד נוסף.
- המפתח הראשי של training (מועד, תאריך) מבטיח אימון אחד לכל מועד קבוע בכל תאריך.
- `amount_paid` נשמר ברכישה ובהרשמה, כך ששינוי מחיר לא משנה תשלומים קודמים.
- `removal_date` ב-trainer מאפשר הסרת מאמן בלי מחיקה.
- תאריך סיום המנוי לא נשמר. האפליקציה מחשבת אותו: `start_date + duration_months`.

## סטאק וכלים

כל רכיב נבחר לפי מה שנלמד בהנדסת מערכות מידע, כדי שהבודק יזהה את הדפוסים מהתרגולים. מה שלא נלמד מסומן "תוספת" וצריך הנמקה קצרה ב-README.

| שכבה | כלי | איפה נלמד | שימוש בפרויקט |
| --- | --- | --- | --- |
| סביבת עבודה | PyCharm + conda env בשם `InformationSystem` | תרגול 1 | סביבה אחת לשלושתכן, ו-`requirements.txt` שמתעדכן |
| שרת | Flask, routes, `request`, `redirect`, `url_for` | תרגולים 1–2 | כל המסכים |
| תבניות | Jinja2: `extends`, `block`, `for`, `if`, פילטרים | Exc2 עמ׳ 29–43 | `layout.html` אחד, וכל דף יורש ממנו |
| עיצוב | CSS חיצוני בתיקיית `static` דרך `url_for('static', ...)` | Exc3 עמ׳ 10–27 | `style.css` אחד עם משתני צבע (`:root`) ולוגו FITTAU |
| טפסים והתחברות | `<form method="post">`, `request.form`, `session` | תרגול 5 (Forms) | הרשמה, התחברות, כל פעולה שמשנה נתונים ב-POST |
| בסיס נתונים | `mysql-connector-python`, cursor, `%s` עם tuple, `fetchone/fetchall` | תרגול 6 (MySQL) | כל הגישה ל-DB, בלי ORM |
| ניהול חיבורים | `db.py` נפרד, `g`, `teardown_appcontext`, `@contextmanager` | תרגול 6 עמ׳ 15–25 | חיבור לכל בקשה ו-cursor לכל פעולה |
| מבנה קוד | מחלקות, `@property`, `@classmethod`, `@staticmethod`, ABC | OOP1–3, תרגול 8 | מחלקות לישויות ושכבת שירות לכללים העסקיים |
| דקורטורים | פונקציה שעוטפת פונקציה, `*args, **kwargs` | OOP3, תרגול 8 | `@login_required`, `@manager_required`, `@active_subscription_required` |
| תבניות עיצוב | Façade, Singleton | DP1–DP2 | שכבת שירות אחת שמסתירה את הבדיקות מה-routes (Façade) |
| ניהול גרסאות | Git, GitHub, branches, Pull Requests | תרגול 7 | repository פרטי, branch לכל פיצ׳ר |
| אירוח | PaaS | תרגול 7 עמ׳ 39 ואילך | אתר חי ו-MySQL מנוהל (ראו החלטות פתוחות) |

**תוספות שלא נלמדו (מומלץ, עם הנמקה ב-README)**

- `werkzeug.security` (`generate_password_hash`, `check_password_hash`): מגיע עם Flask. לא שומרים סיסמה גלויה, והסכמה כבר מגדירה `password_hash`.
- `python-dotenv` וקובץ `.env`: פרטי החיבור ל-DB ו-`SECRET_KEY` לא נכנסים ל-GitHub.
- `zoneinfo` (ספריית תקן): שעון ישראל. שרתי PaaS רצים בדרך כלל ב-UTC, וכל כללי "לפני תחילת האימון" ו"14 הימים הקרובים" תלויים בשעה הנכונה.
- `gunicorn`: שרת WSGI להרצה ב-PaaS, במקום `app.run(debug=True)`.

## מבנה תיקיות הפרויקט

העיקרון: `app.py` מכיל רק routes, וכל הלוגיקה העסקית יושבת בשכבת שירותים, בדיוק כמו ההפרדה בין `db.py` ל-`app.py` בתרגול 6. כך כל כלל עסקי כתוב במקום אחד, וקל לבדוק אותו. שמות קבצים ותיקיות באנגלית בלבד, בלי רווחים (תרגול 1).

```text
fittau/
├── app.py                 # יצירת האפליקציה וה-routes בלבד
├── config.py              # קבועים: TRAINING_MINUTES, WINDOW_DAYS=14, REGULAR_MAX=20, WEEKLY_REGULAR_QUOTA=3, FREE_SPECIAL_PER_MONTH=2
├── db.py                  # get_db(), close_db(), @contextmanager db_cursor()
├── auth.py                # דקורטורים: login_required, manager_required, active_subscription_required
├── clock.py               # now() בשעון ישראל; נקודה אחת לשליטה בזמן בבדיקות
├── services/              # שכבת הלוגיקה (Façade)
│   ├── users.py           # הרשמה, התחברות, אישור מתאמנים
│   ├── subscriptions.py   # סטטוס מנוי, רכישה, חישוב תאריך התחלה
│   ├── schedule.py        # לוח אימונים, שיבוץ, החלפת מאמן
│   ├── registrations.py   # הרשמה, ביטול, מכסות, תשלום נוסף
│   ├── trainers.py        # מאמנים, הסמכות, הסרה
│   └── reports.py         # שאילתות הדוחות
├── templates/
│   ├── layout.html        # תבנית אב: לוגו, תפריט לפי תפקיד, הודעות flash
│   ├── auth/              # login, register, pending
│   ├── trainee/           # dashboard, subscription, schedule, my_registrations, confirm_payment
│   └── manager/           # dashboard, approvals, trainees, trainers, special_types, schedule, plans, reports
├── static/
│   ├── css/style.css
│   └── img/logo.png
├── sql/
│   ├── schema.sql         # הסכמה המתוקנת
│   └── reports.sql        # שאילתות חלק א׳, לשימוש חוזר
├── seed/
│   └── seed.py            # נתוני התחלה, מחושבים יחסית לתאריך עוגן
├── tests/
│   └── checklist.md       # תרחישי בדיקה ידניים
├── requirements.txt
├── .env.example           # שמות המשתנים בלי ערכים
├── .gitignore             # .env, __pycache__, .idea
└── README.md
```

## לוח זמנים ואבני דרך

יש 4 שבועות עד ההגשה. התכנית מסיימת את הפיתוח ב-04.01 ומשאירה שבוע לעיצוב, לבדיקות ולמסמך. את הפריסה הראשונה עושים כבר בשבוע הראשון, כי בעיות של ענן ו-DB מרוחק לוקחות זמן שקשה להעריך מראש.

&#91;embedded content: ציר זמנים · 10 שלבים, 4 שבועות\]

שלבי המתאמן והמנהל רצים במקביל, כל אחד אצל שותפה אחרת. שניהם נשענים על ה-seed ועל ההתחברות, ולכן אלה נגמרים קודם.

**נקודות בדיקה בסוף כל שבוע**

- [ ] 20.12: השלד עולה באתר החי, הסכמה רצה על ה-DB בענן, ומועדים קבועים בטבלה.
- [ ] 27.12: מתאמן נרשם, מנהל מאשר אותו, והמתאמן רוכש מנוי. ה-seed מלא.
- [ ] 03.01: כל שורות טבלת הכללים ממומשות, וכל מסכי המנהל קיימים.
- [ ] 08.01: הדוחות, העיצוב וה-README גמורים. ה-seed הסופי רץ, וה-PDF מוכן.

## משימות מפורטות לפי שלבים

העבודה מחולקת ל-10 שלבים (0, A עד I) ו-54 משימות. בכל טבלה מופיעים: איפה עובדים (סביבה וקובץ), הצעדים המעשיים לפי הסדר, ומתי המשימה נחשבת גמורה. מי מבצעת כל משימה מופיע בחלק "חלוקת עבודה". המזהה (למשל C5) משמש בשם ה-branch ובהודעת ה-commit.

### איך מסמנים התקדמות בקובץ הזה

1. ‏בעמוד של הקובץ ב-GitHub לוחצים על העיפרון (Edit this file), למעלה מימין.
2. ‏מחפשים את השורה של המשימה עם Cmd+F, לפי המזהה שלה (למשל `| C5 |`).
3. ‏כשהמשימה בוצעה במלואה, מחליפים בעמודה "בוצע" את ⬜ ב-✅. אם היא בוצעה חלקית, אפשר לשים 🟡.
4. ‏בעמודה "הערות" כותבים בקצרה מה נשאר או מה חשוב לדעת. אסור להשתמש בתו `|` בתוך הערה, כי הוא שובר את הטבלה.
5. ‏לוחצים Commit changes, ובהודעה כותבים למשל `C5: done`.
6. ‏אם GitHub מודיע שהקובץ השתנה בינתיים (חברה אחרת עדכנה אותו), מרעננים את הדף ועושים את השינוי שוב.

### סביבות העבודה

| סביבה | מה עושים בה | הגדרה חד-פעמית |
| --- | --- | --- |
| PyCharm | כותבים את כל הקבצים: `.py`, `.html`, `.css`, `.sql` | Open על תיקיית `fittau`, ואז Settings > Project > Python Interpreter > conda env `InformationSystem` |
| Terminal של PyCharm (לשונית Terminal למטה) | `git`, `pip install`, הרצת השרת והרצת ה-seed | לוודא שבתחילת השורה מופיע `(InformationSystem)`. אם לא: `conda activate InformationSystem` |
| MySQL Workbench | DB מקומי בשם `fittau`, הרצת `schema.sql`, בדיקת שאילתות ונתונים | חיבור Local instance עם המשתמש `root` |
| דפדפן (Chrome) | בדיקת האתר ב-`http://127.0.0.1:5000`. חלון גלישה בסתר משמש למשתמש שני | DevTools (Cmd+Option+I) לבדיקת מובייל |
| GitHub (אתר) | Pull Requests, בדיקת קוד של חברה, הרשאות | כל אחת מקבלת הזמנה כ-collaborator ומאשרת |
| לוח הבקרה של ה-PaaS | משתני סביבה, לוגים, DB בענן | חשבון אחד של הקבוצה, ושלושתכן מקבלות גישה |
| Word | מסמך ההגשה | קובץ משותף ב-OneDrive |

### שגרת עבודה לכל משימה

1. מעדכנים את main: `git checkout main` ואז `git pull`.
2. פותחים branch בשם המשימה: `git checkout -b c5-register`.
3. כותבים קוד ב-PyCharm, רק בקבצים שמופיעים בעמודה "איפה".
4. מריצים מה-Terminal: `flask --app app run --debug`, ובודקים בדפדפן את תנאי ה"גמור".
5. שינוי במבנה ה-DB נכתב תמיד ב-`sql/schema.sql`, לא רק ב-Workbench. אחרת הוא ייעלם בענן ואצל החברות.
6. חבילה חדשה: `pip install <name>`, ומוסיפים שורה ידנית ל-`requirements.txt`.
7. שומרים: `git add <files>` ואז `git commit -m "C5: register to training"`.
8. מעלים: `git push -u origin c5-register`. באתר GitHub פותחים Pull Request, חברה אחרת בודקת, ורק אז merge.

### שלב 0: תשתית וסביבת עבודה

כדאי לעשות את שלב זה יחד, בפגישה אחת של כ-3 שעות, כדי שכל אחת תסיים עם פרויקט שרץ אצלה.

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.1 | repository משותף | אתר GitHub, Terminal | 1. ‏יצירת repository חדש בשם `fittau`: פרטי, עם README ו-`.gitignore` מסוג Python.<br>2. ‏בהגדרות (Settings > Collaborators): הזמנת אלה ואבישג, והוספת חשבון המתרגל מההנחיות.<br>3. ‏כל אחת מריצה `git clone <url>` לתיקייה בלי עברית ובלי רווחים בנתיב, למשל `~/projects/fittau`.<br>4. ‏פתיחת התיקייה ב-PyCharm (Open). | שלושתכן עשו push ו-pull של שינוי קטן | ✅ |  | [#1](https://github.com/ellabaru-cmd/fittau/issues/1) |
| 0.2 | שלד Flask | PyCharm · `app.py`, `templates/layout.html`, `templates/index.html`, `static/` | 1. ‏יצירת התיקיות לפי מבנה התיקיות למעלה.<br>2. ‏ב-`app.py`: `app = Flask(__name__)` ו-route ל-`/` שמחזיר `render_template('index.html')`.<br>3. ‏בקובץ `layout.html`: התגית `<html dir="rtl" lang="he">`, לוגו ו-`{% block content %}`.<br>4. ‏בקובץ `index.html`: `{% extends 'layout.html' %}`.<br>5. ‏העתקת הלוגו ל-`static/img/logo.png`.<br>6. ‏הרצה: `flask --app app run --debug`. | הדף עם הלוגו עולה אצל שלושתכן | ✅ |  | [#2](https://github.com/ellabaru-cmd/fittau/issues/2) |
| 0.3 | קובץ הגדרות | PyCharm · `config.py`, `.env`, `.env.example`, `.gitignore` | 1. ‏התקנה: `pip install python-dotenv mysql-connector-python`.<br>2. ‏ב-`.env`: `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=fittau`, `SECRET_KEY`.<br>3. ‏ב-`config.py`: `load_dotenv()` וקריאה עם `os.getenv`, וגם הקבועים `TRAINING_MINUTES`, `WINDOW_DAYS` וכו׳.<br>4. ‏ב-`app.py`: `app.secret_key = config.SECRET_KEY`.<br>5. ‏להוסיף `.env` ל-`.gitignore` ולבדוק ב-`git status` שהוא לא מופיע.<br>6. ‏קובץ `.env.example` עם שמות המשתנים בלי ערכים. | אין סיסמה בקוד, וכל אחת מחזיקה `.env` מקומי משלה | ✅ |  | [#3](https://github.com/ellabaru-cmd/fittau/issues/3) |
| 0.4 | `db.py` | PyCharm · `db.py`, `app.py` | 1. ‏לפי תרגול 6: `get_db()` יוצרת חיבור אם אין ב-`g`, עם `charset='utf8mb4'` ו-`autocommit=True`.<br>2. ‏הפונקציה `close_db(e=None)` סוגרת את `g.db`.<br>3. ‏הפונקציה `@contextmanager def db_cursor()` עם `cursor(dictionary=True)`, `yield` ו-`finally: cur.close()`.<br>4. ‏ב-`app.py`: `app.teardown_appcontext(close_db)`.<br>5. ‏route זמני `/health` שמריץ `SELECT 1`. | `/health` מחזיר OK, ואז מוחקים את ה-route | ✅ |  | [#4](https://github.com/ellabaru-cmd/fittau/issues/4) |
| 0.5 | שעון מרכזי | PyCharm · `clock.py` | 1. ‏ייבוא: `from zoneinfo import ZoneInfo`.<br>2. ‏הפונקציה `now()` מחזירה `datetime.now(ZoneInfo('Asia/Jerusalem')).replace(tzinfo=None)`.<br>3. ‏אם קיים משתנה הסביבה `FAKE_NOW`, מחזירים אותו (לבדיקות מקומיות בלבד).<br>4. ‏כל שאילתה מקבלת את הזמן כפרמטר `%s`, ולא משתמשת ב-`NOW()`. | עם `FAKE_NOW=2027-01-20 09:00` ב-`.env` האתר "חי" בתאריך הזה | ✅ |  | [#5](https://github.com/ellabaru-cmd/fittau/issues/5) |
| 0.6 | כללי עבודה ב-Git | אתר GitHub | 1. ‏בהגדרות (Settings > Branches): כלל ל-main שמחייב Pull Request.<br>2. ‏סוכמות על שגרת העבודה שלמעלה.<br>3. ‏תרגול יבש: כל אחת פותחת PR קטן וממזגת PR של חברה. | שלושתכן עברו את המחזור המלא פעם אחת | ✅ |  | [#6](https://github.com/ellabaru-cmd/fittau/issues/6) |

### שלב A: בסיס נתונים ונתוני התחלה

ה-seed רץ מחוץ ל-Flask, כסקריפט רגיל, ופותח חיבור משלו לפי `config.py`. כך אפשר להריץ אותו גם מול ה-DB בענן.

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | תיקון הסכמה | PyCharm · `sql/schema.sql`, `sql/reports.sql` · Workbench | 1. ‏להעתיק את `FITTAU_schema.sql` ל-`sql/schema.sql`.<br>2. ‏לתקן את `CREATE TABLfixed_slotE` ל-`CREATE TABLE`.<br>3. ‏להעביר את שאילתת דוח 1 ל-`sql/reports.sql`.<br>4. ‏להוסיף `DROP SCHEMA IF EXISTS fittau;` בראש הקובץ ואינדקסים עם `CREATE INDEX`.<br>5. ‏ב-Workbench: File > Open SQL Script, ואז הרצה (הברק). | 10 טבלאות מופיעות ב-Navigator בלי שגיאות | ✅ |  | [#7](https://github.com/ellabaru-cmd/fittau/issues/7) |
| A2 | בדיקת התאמה לחלק א׳ | Workbench · `.mwb` · `README.md` | 1. ‏לפתוח את קובץ ה-`.mwb` לצד ה-ERD.<br>2. ‏לעבור על כל טבלה: עמודות, מפתחות, FK.<br>3. ‏כל שינוי נרשם ב-README בסעיף "שינויים מחלק א׳" ומתעדכן גם ב-Group\_06\_PartA. | אין סתירה בין המסמכים | ✅ |  | [#8](https://github.com/ellabaru-cmd/fittau/issues/8) |
| A3 | מועדים קבועים | PyCharm · `sql/fixed_slots.sql` · Workbench | 1. ‏לקבוע שעות לכל יום (החלטה פתוחה).<br>2. ‏לכתוב `INSERT INTO fixed_slot (day_of_week, start_time, training_kind) VALUES (1,'07:00','regular'), ...` עם 26 שורות.<br>3. ‏להריץ ב-Workbench.<br>4. ‏בדיקה: `SELECT day_of_week, training_kind, COUNT(*) FROM fixed_slot GROUP BY 1, 2`. | התוצאה תואמת לטבלה בהנחיות (22 ו-4) | ✅ |  | [#9](https://github.com/ellabaru-cmd/fittau/issues/9) |
| A4 | סקריפט seed | PyCharm · `seed/seed.py` · Terminal | 1. ‏קבלת פרמטרים עם `argparse`: `--anchor 2027-01-11`.<br>2. ‏קיבוע אקראיות עם `random.seed(42)`, כדי שכל הרצה תיתן אותם נתונים.<br>3. ‏הפונקציה `reset()`: `SET FOREIGN_KEY_CHECKS=0` ו-`TRUNCATE` לכל טבלה חוץ מ-`fixed_slot`.<br>4. ‏פונקציות נפרדות: `seed_managers`, `seed_trainers`, `seed_types`, `seed_plans`.<br>5. ‏סיסמאות עם `generate_password_hash`.<br>6. ‏הרצה: `python seed/seed.py --anchor 2027-01-11`. | שתי הרצות רצופות נותנות אותה תוצאה בדיוק | ✅ | הוחלף ב-`sql/seed.sql`: נתוני חלק א׳, במקום סקריפט Python | [#10](https://github.com/ellabaru-cmd/fittau/issues/10) |
| A5 | מתאמנים לדוגמה | `seed/seed.py` | 1. ‏רשימות שמות פרטיים ומשפחה בעברית וערים.<br>2. ‏הפונקציה `valid_israeli_id()` שמחשבת ספרת ביקורת.<br>3. ‏תאריכי לידה בכל קבוצות הגיל של דוח 2.<br>4. ‏50 עם מנוי בתוקף (חודשי ושנתי, חלקם עם מנוי שנרכש מראש), 10 לא פעילים, 3–5 ממתינים.<br>5. ‏רכישות עם `purchased_at` בעבר ומחיר ששולם. | ב-Workbench: 50 בתוקף בתאריך העוגן | ✅ | ב-`sql/seed.sql`: 60 מתאמנים, 50 בתוקף ב-11.01.2027 | [#11](https://github.com/ellabaru-cmd/fittau/issues/11) |
| A6 | לוח אימונים | `seed/seed.py` | 1. ‏לולאה על כל יום מ-`anchor - 28` עד `anchor + 14`.<br>2. ‏מספר היום בסכמה (1 = ראשון): `d.isoweekday() % 7 + 1`.<br>3. ‏לכל מועד קבוע של אותו יום: מאמן פעיל, ובמיוחד סוג ומאמן מוסמך לו.<br>4. ‏השדה `assigned_by` מתוך שני המנהלים. | בכל שבוע יש 22 אימונים רגילים ו-4 מיוחדים | ✅ | ב-`sql/seed.sql`: 06.12.2026–30.01.2027, 26 אימונים בשבוע | [#12](https://github.com/ellabaru-cmd/fittau/issues/12) |
| A7 | הרשמות וביטולים | `seed/seed.py`, ופונקציות הכללים מ-`services/registrations.py` | 1. ‏לכל אימון, מספר משתתפים אקראי עד המקסימום, כולל אימונים ריקים.<br>2. ‏לפני כל הכנסה, בדיקה באותה פונקציה של C5 (מכסה שבועית, חינם או בתשלום).<br>3. ‏השדה `registered_at` לפני תחילת האימון.<br>4. ‏כ-10% מבוטלות, עם `cancelled_at` לפני האימון. | ב-Workbench, חמשת דוחות חלק א׳ מחזירים 5 שורות לפחות | ✅ | ב-`sql/seed.sql`: 894 פעילות, 110 ביטולים | [#13](https://github.com/ellabaru-cmd/fittau/issues/13) |
| A8 | חשבונות בדיקה | `seed/seed.py` · `README.md` | 1. ‏מנהל קבוע, למשל `admin@fittau.test`.<br>2. ‏שני מתאמנים קבועים עם מנוי שנתי והצהרה חתומה.<br>3. ‏סיסמאות בדיקה שנכתבות ב-README וב-PDF. | ההתחברות עובדת עם הפרטים מה-README | ⬜ |  | [#14](https://github.com/ellabaru-cmd/fittau/issues/14) |

### שלב B: הרשמה והתחברות

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | שכבת משתמשים | PyCharm · `services/users.py` | 1. ‏מחלקה מופשטת `User(ABC)` עם `id`, `email` ו-`full_name` כ-`@property`, ו-`home_url()` מופשטת.<br>2. ‏מחלקות יורשות: `Trainee(User)` ו-`Manager(User)`.<br>3. ‏המתודה `@classmethod find_by_email(cls, email)`, שמריצה SELECT עם `%s` דרך `db_cursor()`.<br>4. ‏המתודה `@staticmethod valid_email(s)` עם regex. | ב-Python Console של PyCharm: `Trainee.find_by_email('...')` מחזיר אובייקט | ⬜ |  | [#15](https://github.com/ellabaru-cmd/fittau/issues/15) |
| B2 | הרשמת מתאמן | `auth.py`, `templates/auth/register.html` | 1. ‏ב-`auth.py`: `Blueprint('auth', __name__)`, ורישום ב-`app.py` עם `app.register_blueprint`.<br>2. ‏כתובת `/register` עם GET ו-POST.<br>3. ‏ב-POST: קריאת `request.form`, בדיקת שדות חובה, ת״ז ואימייל ייחודי, ו-`generate_password_hash`.<br>4. ‏הכנסה (INSERT) עם `is_approved=0`.<br>5. ‏בשגיאה, החזרת הטופס עם הודעה והערכים שכבר הוקלדו.<br>6. ‏בהצלחה, `redirect(url_for('auth.login'))` עם `flash`. | מתאמן חדש מופיע ב-Workbench עם hash ולא עם הסיסמה | ⬜ |  | [#16](https://github.com/ellabaru-cmd/fittau/issues/16) |
| B3 | התחברות והתנתקות | `auth.py`, `templates/auth/login.html` | 1. ‏בכתובת `/login`: חיפוש קודם בטבלת manager ואחר כך ב-trainee, ובדיקה עם `check_password_hash`.<br>2. ‏מתאמן לא מאושר מקבל הודעה ולא נכנס.<br>3. ‏שמירה ב-session: `session['user_id']` ו-`session['role']`.<br>4. ‏בכתובת `/logout`: `session.clear()`.<br>5. ‏הודעת שגיאה אחת לאימייל או סיסמה שגויים. | מנהל ומתאמן מגיעים כל אחד לדף הבית שלו | ⬜ |  | [#17](https://github.com/ellabaru-cmd/fittau/issues/17) |
| B4 | הגנה על דפים | `auth.py` | 1. ‏דקורטור `login_required(role)` עם `functools.wraps` ו-`*args, **kwargs`, כמו ב-OOP3.<br>2. ‏בלי session: הפניה ל-login.<br>3. ‏תפקיד לא נכון: `abort(403)`.<br>4. ‏טיפול בשגיאות: `@app.errorhandler(403)` ו-404 עם תבניות משלהם. | הקלדה ידנית של `/manager/...` כמתאמן מחזירה 403 | ⬜ |  | [#18](https://github.com/ellabaru-cmd/fittau/issues/18) |
| B5 | משתמש מחובר בתבניות | `app.py`, `templates/layout.html` | 1. ‏הפונקציה `@app.before_request` טוענת את המשתמש ל-`g.user`.<br>2. ‏הפונקציה `@app.context_processor` מעבירה את `user` לכל התבניות.<br>3. ‏ב-`layout.html`, תפריט שונה למנהל ולמתאמן, עם שם וכפתור יציאה. | התפריט משתנה לפי סוג המשתמש | ⬜ |  | [#19](https://github.com/ellabaru-cmd/fittau/issues/19) |

### שלב C: ממשק מתאמן

הכללים העסקיים נכתבים רק ב-`services/`. ה-route קורא לפונקציה, מקבל תוצאה או שגיאה (`BusinessRuleError` עם הודעה בעברית), ומציג אותה. כך גם ה-seed (A7) משתמש באותו קוד.

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | דף בית מתאמן | `trainee.py` (Blueprint), `templates/trainee/home.html` | 1. ‏כתובת `/trainee/` עם `@login_required('trainee')`.<br>2. ‏שאילתות: מצב מנוי, הצהרת בריאות, האימונים הקרובים שלי ומונה מיוחדים חינמיים החודש.<br>3. ‏כרטיסים בתבנית, עם קישור לכל פעולה. | הנתונים תואמים ל-Workbench עבור מתאמן הבדיקה | ⬜ |  | [#20](https://github.com/ellabaru-cmd/fittau/issues/20) |
| C2 | הצהרת בריאות | `trainee.py`, `templates/trainee/health.html` | 1. ‏טקסט ההצהרה ותיבת סימון חובה.<br>2. ‏ב-POST: `UPDATE trainee SET health_declaration_signed=1`.<br>3. ‏לפי ההנחה בשאלות לפורום, אין אפשרות לבטל. | אחרי חתימה, דף הבית מציג "חתום" | ⬜ |  | [#21](https://github.com/ellabaru-cmd/fittau/issues/21) |
| C3 | רכישת מנוי | `services/subscriptions.py`, `templates/trainee/buy.html` | 1. ‏הפונקציה `plans()` מחזירה את התוכניות ומחיריהן.<br>2. ‏הפונקציה `next_start_date(tid)`: היום, או יום אחרי סוף המנוי האחרון.<br>3. ‏מסך אישור עם תאריכי התחלה וסיום וסכום.<br>4. ‏הכנסה ל-`subscription_purchase` עם `amount_paid` לפי המחיר הנוכחי. | רכישה שנייה מתחילה ביום שאחרי סוף הראשונה | ⬜ |  | [#22](https://github.com/ellabaru-cmd/fittau/issues/22) |
| C4 | לוח אימונים | `services/schedule.py`, `templates/trainee/schedule.html` | 1. ‏שאילתה לאימונים מ-`clock.now()` עד 14 יום קדימה, עם JOIN ל-`fixed_slot`, `trainer` ו-`special_training_type`.<br>2. ‏ספירת רשומים פעילים עם `LEFT JOIN` ו-`GROUP BY`.<br>3. ‏קיבוץ לפי יום ב-Python.<br>4. ‏לכל אימון: מקומות פנויים ומצב (רשומה, מלא, בוטל על ידי).<br>5. ‏סינון לפי סוג עם `?kind=`. | שבועיים קדימה מוצגים, עם תפוסה נכונה | ⬜ |  | [#23](https://github.com/ellabaru-cmd/fittau/issues/23) |
| C5 | הרשמה לאימון | `services/registrations.py`, `trainee.py` | 1. ‏הפונקציה `register(tid, slot, date)` רצה בטרנזקציה: `conn.start_transaction()`.<br>2. ‏נעילת שורת האימון: `SELECT ... FOR UPDATE`.<br>3. ‏הבדיקות לפי הסדר: מנוי בתוקף, הצהרה, חלון 14 יום, לא עבר, לא נרשמה ולא ביטלה בעבר, מקום פנוי, מכסה שבועית (רגיל) או חינם/תשלום (מיוחד).<br>4. ‏הכנסה (INSERT) ואז `commit`. בשגיאה: `rollback` ו-`raise BusinessRuleError`.<br>5. ‏ב-route: `try/except` ו-`flash`. | כל כלל בטבלת הכללים נבדק ידנית ומחזיר את ההודעה הנכונה | ⬜ |  | [#24](https://github.com/ellabaru-cmd/fittau/issues/24) |
| C6 | אישור תשלום למיוחד | `trainee.py`, `templates/trainee/confirm_pay.html` | 1. ‏כשהמכסה החינמית נגמרה, `register` מחזיר "נדרש תשלום" ולא נרשם.<br>2. ‏מסך אישור עם המחיר ואמירה שאין החזר.<br>3. ‏שליחה חוזרת (POST) עם `confirm=1`, ונרשם עם `is_paid=1` ו-`amount_paid`. | אימון מיוחד שלישי בחודש מחייב אישור | ⬜ |  | [#25](https://github.com/ellabaru-cmd/fittau/issues/25) |
| C7 | האימונים שלי וביטול | `services/registrations.py`, `templates/trainee/my.html` | 1. ‏רשימת אימונים עתידיים ואימונים שעברו.<br>2. ‏הפונקציה `cancel()`: רק לפני תחילת האימון, `UPDATE status='cancelled', cancelled_at=%s`.<br>3. ‏מיוחד בתשלום: הודעה שאין החזר.<br>4. ‏כפתור ביטול בטופס POST קטן, עם `confirm()` ב-JS. | אחרי ביטול, ההרשמה מחדש נחסמת | ⬜ |  | [#26](https://github.com/ellabaru-cmd/fittau/issues/26) |

### שלב D: ממשק מנהל

כל ה-routes של המנהל נמצאים ב-`manager.py` (Blueprint עם `url_prefix='/manager'`), וכולם מוגנים ב-`@login_required('manager')`.

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 | דף בית מנהל | `manager.py`, `templates/manager/home.html` | 1. ‏מונים: מתאמנים שמחכים לאישור, אימונים היום, מאמנים פעילים.<br>2. ‏קישורים לכל אזורי הניהול. | המספרים תואמים ל-`COUNT(*)` ב-Workbench | ⬜ |  | [#27](https://github.com/ellabaru-cmd/fittau/issues/27) |
| D2 | אישור מתאמנים | `services/users.py`, `templates/manager/pending.html` | 1. ‏רשימה של `WHERE is_approved=0`.<br>2. ‏כפתור אישור בטופס POST שמריץ `UPDATE ... SET is_approved=1`.<br>3. ‏אפשר גם דחייה, לפי החלטה בהנחות. | מתאמן שאושר מצליח להתחבר | ⬜ |  | [#28](https://github.com/ellabaru-cmd/fittau/issues/28) |
| D3 | ניהול מאמנים | `services/trainers.py`, `templates/manager/trainers.html`, `trainer_form.html` | 1. ‏רשימה עם סינון פעילים והוסרו.<br>2. ‏הוספה ועריכה בטופס אחד: GET ריק, או מלא כשיש `trainer_id`.<br>3. ‏הסרה: `UPDATE trainer SET removal_date=%s`, אסורה אם המאמן משובץ לאימון עתידי. | מאמן שהוסר לא מופיע ברשימות השיבוץ | ⬜ |  | [#29](https://github.com/ellabaru-cmd/fittau/issues/29) |
| D4 | הסמכות | `services/trainers.py`, `templates/manager/trainer_certs.html` | 1. ‏רשימת סוגים מיוחדים עם תיבות סימון לפי ההסמכות הקיימות.<br>2. ‏הוספה עם INSERT.<br>3. ‏הסרה: בדיקת `EXISTS` לאימון עתידי מאותו סוג עם אותו מאמן. אם יש, שגיאה עם שם האימון. | אי אפשר להסיר הסמכה שבשימוש עתידי | ⬜ |  | [#30](https://github.com/ellabaru-cmd/fittau/issues/30) |
| D5 | סוגי אימונים מיוחדים | `services/schedule.py`, `templates/manager/types.html` | 1. ‏טבלת סוגים: רמת קושי, מקסימום ומחיר.<br>2. ‏הוספה ועריכה.<br>3. ‏ולידציה ב-Python לפני INSERT, בנוסף ל-CHECK בסכמה: קושי 1–5, מקסימום 1–20, מחיר 0 ומעלה. | ערך לא חוקי מחזיר הודעה, לא שגיאת MySQL | ⬜ |  | [#31](https://github.com/ellabaru-cmd/fittau/issues/31) |
| D6 | שיבוץ אימונים | `services/schedule.py`, `templates/manager/schedule.html` | 1. ‏תצוגה שבועית עם `?week=` לניווט.<br>2. ‏יצירת אימון בתאריך מסוים לפי מועד קבוע, רק אם עוד לא קיים.<br>3. ‏בחירת מאמן מרשימה מסוננת: פעיל, ובמיוחד גם מוסמך לסוג.<br>4. ‏שמירת המנהל המשבץ: `assigned_by = session['user_id']`. | אימון חדש מופיע בלוח של המתאמן | ⬜ |  | [#32](https://github.com/ellabaru-cmd/fittau/issues/32) |
| D7 | החלפת מאמן או סוג | `services/schedule.py`, `templates/manager/training_edit.html` | 1. ‏החלפת מאמן מעדכנת גם את `assigned_by`.<br>2. ‏החלפת סוג מיוחד מותרת רק כש-`COUNT` של רשומים פעילים הוא 0.<br>3. ‏לא אפשרי באימון שכבר עבר. | ההגבלות פועלות לפי טבלת הכללים | ⬜ |  | [#33](https://github.com/ellabaru-cmd/fittau/issues/33) |
| D8 | מחירי מנויים | `services/subscriptions.py`, `templates/manager/plans.html` | 1. ‏טופס עם מחיר לכל תוכנית.<br>2. ‏עדכון: `UPDATE subscription_plan SET price=%s`.<br>3. ‏רכישות קודמות לא משתנות, כי `amount_paid` נשמר בנפרד. | מחיר חדש מוצג ברכישה הבאה | ⬜ |  | [#34](https://github.com/ellabaru-cmd/fittau/issues/34) |
| D9 | צפייה במתאמנים | `templates/manager/trainees.html` | 1. ‏טבלת מתאמנים עם חיפוש לפי שם או ת״ז (`LIKE %s`).<br>2. ‏דף מתאמן: מנויים, הרשמות וביטולים. | מוצגים פרטים מלאים למתאמן מה-seed | ⬜ |  | [#35](https://github.com/ellabaru-cmd/fittau/issues/35) |

### שלב E: דוחות ניהוליים

ה-SQL מחלק א׳ כבר כתוב. העבודה היא להעביר אותו לקוד, להחליף את `@now` בפרמטר `%s` מ-`clock.now()`, ולהציג את התוצאה.

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | שכבת דוחות | `services/reports.py` | 1. ‏מחלקה `Report` עם `title`, `columns`, `sql` ו-`run(now)`.<br>2. ‏מחלקה לכל דוח (או מילון), שה-SQL שלה מועתק מ-Group\_06\_PartA.<br>3. ‏רישום מרכזי `REPORTS = {...}`, כמו Façade. | `Report.run()` מחזיר שורות ב-Python Console | ⬜ |  | [#36](https://github.com/ellabaru-cmd/fittau/issues/36) |
| E2 | העברת 5 השאילתות | `services/reports.py`, `sql/reports.sql` | 1. ‏כל `@now` הופך ל-`%s`, ובשאילתה עם כמה הופעות מעבירים tuple מתאים.<br>2. ‏מריצים קודם ב-Workbench עם `SET @now`, ואחר כך מהקוד, ומשווים תוצאות. | אותן תוצאות בשתי הסביבות | ⬜ |  | [#37](https://github.com/ellabaru-cmd/fittau/issues/37) |
| E3 | דף דוחות | `manager.py`, `templates/manager/reports.html`, `report.html` | 1. ‏כתובת `/manager/reports` עם רשימת דוחות.<br>2. ‏כתובת `/manager/reports/<key>` מציגה טבלה גנרית: `{% for col in columns %}`.<br>3. ‏הסבר קצר מעל כל דוח: מה הוא מודד ולמה זה עוזר למנהל. | 5 הדוחות נפתחים בלי שגיאות | ⬜ |  | [#38](https://github.com/ellabaru-cmd/fittau/issues/38) |
| E4 | פרמטרים לדוחות | `report.html` | 1. ‏לדוחות שתלויים בתקופה, טופס GET עם `from` ו-`to`.<br>2. ‏ברירת מחדל: החודש האחרון. | שינוי התאריכים משנה את התוצאה | ⬜ |  | [#39](https://github.com/ellabaru-cmd/fittau/issues/39) |
| E5 | תצוגה נקייה | `report.html`, `static/css/style.css` | 1. ‏מספרים מעוצבים עם `{{ '%.1f' % x }}` או `format`.<br>2. ‏מצב ריק: "אין נתונים בתקופה".<br>3. ‏ייצוא CSV אופציונלי, עם מודול `csv` ו-`Response`. | הטבלה קריאה ונראית טוב גם במובייל | ⬜ |  | [#40](https://github.com/ellabaru-cmd/fittau/issues/40) |

### שלב F: עיצוב וחוויית משתמש

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | מערכת עיצוב | `static/css/style.css` | 1. ‏משתני CSS ב-`:root`: צבע ראשי מהלוגו, רקע, טקסט, הצלחה ושגיאה.<br>2. ‏גופן עברי, למשל Heebo או Assistant, עם `<link>` ב-`layout.html`.<br>3. ‏מחלקות בסיס: `.card`, `.btn`, `.btn-primary`, `.table`, `.badge`, `.alert`.<br>4. ‏קישור דרך `url_for('static', filename='css/style.css')`, כמו בתרגול 3. | כל הדפים נראים אחידים | ⬜ |  | [#41](https://github.com/ellabaru-cmd/fittau/issues/41) |
| F2 | מבנה הדף | `templates/layout.html` | 1. ‏כותרת עליונה (header) עם לוגו ותפריט, תוכן (main) ותחתית (footer).<br>2. ‏הודעות `flash` במקום קבוע עם `get_flashed_messages(with_categories=true)`.<br>3. ‏כותרת לכל דף עם `{% block title %}`. | הודעות מופיעות אחרי כל פעולה | ⬜ |  | [#42](https://github.com/ellabaru-cmd/fittau/issues/42) |
| F3 | התאמה למובייל | `style.css` · DevTools | 1. ‏ב-layout: `<meta name="viewport">`.<br>2. ‏במסך צר, `@media (max-width: 700px)`: תפריט מקופל וטבלאות עם `overflow-x: auto`.<br>3. ‏בדיקה ב-DevTools בגודל iPhone. | אין גלילה אופקית בדפים הראשיים | ⬜ |  | [#43](https://github.com/ellabaru-cmd/fittau/issues/43) |
| F4 | ליטוש | כל התבניות | 1. ‏מצבים ריקים עם הסבר והפניה לפעולה.<br>2. ‏תגיות צבע: מלא, נרשמת, בתשלום.<br>3. ‏שמות ברורים לכפתורים: "הרשמה לאימון", לא "שלח".<br>4. ‏מעבר על כל הדפים עם רשימת בדיקה. | מעבר מלא על האתר בלי דף "שבור" | ⬜ |  | [#44](https://github.com/ellabaru-cmd/fittau/issues/44) |

### שלב G: איכות קוד ותיעוד

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | סגנון קוד | PyCharm | 1. ‏בתפריט Code > Reformat Code על כל קובץ.<br>2. ‏בתפריט Code > Inspect Code, ותיקון האזהרות.<br>3. ‏שמות באנגלית, `snake_case`, בלי קוד מוער שנשאר. | Inspect Code בלי אזהרות משמעותיות | ⬜ |  | [#45](https://github.com/ellabaru-cmd/fittau/issues/45) |
| G2 | docstrings והערות | כל קבצי `services/` | 1. ‏תיעוד (docstring) לכל פונקציה: מה היא עושה ואילו כללים היא אוכפת.<br>2. ‏הערה ליד כל כלל עסקי עם הפניה לסעיף בהנחיות. | כל קובץ נבדק על ידי חברה אחרת | ⬜ |  | [#46](https://github.com/ellabaru-cmd/fittau/issues/46) |
| G3 | README | `README.md` | 1. ‏מה זה, צילום מסך והקישורים.<br>2. ‏התקנה: `conda activate`, `pip install -r requirements.txt`, `.env`, הרצת `schema.sql` ו-`seed.py`.<br>3. ‏מבנה התיקיות.<br>4. ‏כלים שלא נלמדו, עם נימוק.<br>5. ‏הנחות ושינויים מחלק א׳. | חברה שלישית מצליחה להריץ מאפס לפי ה-README בלבד | ⬜ |  | [#47](https://github.com/ellabaru-cmd/fittau/issues/47) |

### שלב H: פריסה ובדיקות

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | פריסה ראשונה | לוח הבקרה של ה-PaaS · Terminal | 1. ‏התקנה: `pip install gunicorn`, והוספה ל-`requirements.txt`.<br>2. ‏קובץ הפעלה לפי הספק, למשל `Procfile` עם `web: gunicorn app:app` (לפי תרגול 7).<br>3. ‏יצירת DB MySQL בענן, והרצת `schema.sql` ו-`fixed_slots.sql` מ-Workbench בחיבור לכתובת של הענן.<br>4. ‏משתני סביבה בלוח הבקרה, לפי `.env.example`.<br>5. ‏חיבור ה-repo לפריסה אוטומטית מ-main. | דף ההתחברות עולה בכתובת הציבורית | ⬜ |  | [#48](https://github.com/ellabaru-cmd/fittau/issues/48) |
| H2 | seed בענן | Terminal | 1. ‏קובץ מקומי `.env.cloud` עם פרטי ה-DB בענן, שגם הוא ב-`.gitignore`.<br>2. ‏הרצת `seed.py` מולו.<br>3. ‏בדיקה שהזמן בשרת נכון לפי `clock.now()`. | התחברות למשתמשי הבדיקה עובדת באתר החי | ⬜ |  | [#49](https://github.com/ellabaru-cmd/fittau/issues/49) |
| H3 | בדיקות ידניות | `tests/checklist.md` | 1. ‏שורה לכל כלל מטבלת הכללים: צעדים, תוצאה צפויה, תוצאה בפועל.<br>2. ‏כל אחת בודקת ממשק שלא כתבה.<br>3. ‏כל באג נפתח כ-Issue ב-GitHub עם צילום מסך. | כל השורות בסטטוס "עבר" | ⬜ |  | [#50](https://github.com/ellabaru-cmd/fittau/issues/50) |
| H4 | טעינה סופית | Terminal · האתר החי | 1. ‏הרצת seed מחדש עם `--anchor` של תאריך ההגשה.<br>2. ‏לוודא שיש אימונים עד שבועיים אחרי.<br>3. ‏לא לגעת בנתונים אחרי ההגשה. | האתר החי תואם למסמך ההגשה | ⬜ |  | [#51](https://github.com/ellabaru-cmd/fittau/issues/51) |

### שלב I: מסמך ההגשה

| מזהה | משימה | איפה | צעדים מעשיים | גמור כאשר | בוצע | הערות | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| I1 | `Group_06.pdf` | Word (OneDrive) | 1. ‏פרטי שלוש החברות.<br>2. ‏קישור ל-GitHub ולאתר.<br>3. ‏פרטי התחברות: מנהל ושני מתאמנים.<br>4. ‏הנחות: מה הנחנו, מה לא נעשה ומה נוסף.<br>5. ‏שמירה כ-PDF: File > Save As > PDF. | הקובץ נבדק על ידי שלושתכן | ⬜ |  | [#52](https://github.com/ellabaru-cmd/fittau/issues/52) |
| I2 | בדיקת הרשאות | GitHub · חלון גלישה בסתר | 1. ‏חשבון המתרגל מופיע ב-Collaborators.<br>2. ‏פתיחת הקישור לאתר ממכשיר אחר. | הכל נגיש מבחוץ | ⬜ |  | [#53](https://github.com/ellabaru-cmd/fittau/issues/53) |
| I3 | הגשה | Moodle | 1. ‏העלאת ה-PDF.<br>2. ‏צילום מסך של אישור ההגשה לקבוצה. | ההגשה מופיעה ב-Moodle | ⬜ |  | [#54](https://github.com/ellabaru-cmd/fittau/issues/54) |

## כללים עסקיים ובדיקות

כל כלל מההנחיות נאכף בשכבת השירות ומקבל לפחות בדיקה ידנית אחת. כשיש אילוץ ב-DB הוא שכבת הגנה שנייה, לא תחליף לבדיקה בקוד. הטבלה הזו היא גם הבסיס ל-`checklist.md` (H3).

| כלל | נאכף ב | בדיקה ידנית |
| --- | --- | --- |
| רק מתאמן שאושר יכול לרכוש מנוי | `subscriptions.purchase` | משתמש ממתין מנסה לרכוש ונחסם |
| מנוי בתוקף = הצהרה חתומה + רכישה שמכסה את היום | `subscription_status` | מתאמן עם רכישה בתוקף בלי הצהרה לא רואה את הלוח |
| מנוי חדש מתחיל היום, או יום אחרי סוף המנוי האחרון | `subscriptions.purchase` | שתי רכישות ברצף: השנייה מתחילה ביום שאחרי סוף הראשונה |
| לוח ופעולות אימון רק למנוי בתוקף | `@active_subscription_required` | מנוי שפג מקבל הפניה לעמוד המנוי |
| מוצגים רק אימונים בחלון של 14 יום מעכשיו | `schedule.trainee_view` | אימון בעוד 15 יום לא מופיע |
| הרשמה רק עד תחילת האימון | `registrations.register` | אימון שהתחיל לפני דקה נחסם |
| תפוסה: עד 20 ברגיל, עד המקסימום של הסוג במיוחד | `registrations.register` | הרשמה למקום האחרון עוברת, הבאה נחסמת |
| עד 3 הרשמות פעילות לאימון רגיל בשבוע ראשון–שבת, לפי תאריך האימון | `registrations.register` | הרביעית באותו שבוע נחסמת, הרשמה לשבוע הבא עוברת |
| 2 הרשמות חינם לאימון מיוחד בחודש של האימון, לפי הרשמות פעילות | `registrations.register` | השלישית מציגה מחיר. אחרי ביטול של חינמית, הבאה שוב חינם |
| תשלום דורש אישור לפני השלמת ההרשמה | מסך C6 | ביטול במסך האישור לא יוצר הרשמה |
| הסכום ששולם נשמר ולא מושפע משינוי מחיר | `amount_paid` | שינוי מחיר, ואז בדיקה שההרשמה הישנה לא השתנתה |
| ביטול רק לפני תחילת האימון, ללא החזר, ללא מחיקה | `registrations.cancel` | ההרשמה נשארת עם `status = 'cancelled'` |
| אין הרשמה מחדש לאימון שבוטל | PK של `registration` + הודעה בקוד | ניסיון חוזר מקבל הודעה ולא שגיאת 500 |
| אימון אחד לכל מועד קבוע בכל תאריך | PK של `training` | שיבוץ כפול נחסם עם הודעה |
| יום התאריך תואם ליום של המועד הקבוע | `schedule.create_training` | בחירת יום שני למועד של יום ראשון נחסמת |
| אימון מיוחד רק לסוג שיש לו מאמן מוסמך, ורק עם מאמן פעיל ומוסמך | `schedule.create_training` | סוג בלי מאמן מוסמך לא מופיע ברשימה |
| מאמן שהוסר לא משובץ לאימונים חדשים | `schedule`, `trainers` | המאמן לא מופיע ברשימת השיבוץ אחרי ההסרה |
| אין הסרת הסמכה כשהמאמן משובץ לאימון עתידי מאותו סוג | `trainers.update_certifications` | ההודעה מציגה את האימונים החוסמים |
| החלפת מאמן שומרת את המנהל שהחליף ולא מבטלת הרשמות | `schedule.change_trainer` | `assigned_by` מתעדכן ומספר ההרשמות לא משתנה |
| שינוי סוג אימון מיוחד רק בלי הרשמות פעילות | `schedule.change_special_type` | אימון עם רשום אחד חוסם את השינוי |
| דוחות סופרים רק הרשמות פעילות ואימונים שהתקיימו, אלא אם הדוח מבקש אחרת | `reports.py` | השוואה לפלט של חלק א׳ על אותם נתונים |

**שתי נקודות טכניות שמבדילות עבודה מצוינת**

- **מרוץ על המקום האחרון.** שני מתאמנים שנרשמים באותה שנייה יכולים לעבור את בדיקת התפוסה יחד. הפתרון: טרנזקציה עם `SELECT ... FOR UPDATE` על שורת האימון, ואז ספירה והכנסה. זה לא נלמד בקורס, אבל זה עוד שורה אחת, וכדאי לציין אותו ב-README.
- **שעון אחד.** כל הכללים שתלויים בזמן משתמשים ב-`clock.now()`. כך אפשר לבדוק "מה יקרה בעוד שבוע" בלי לחכות שבוע, ואין הבדלים בין המחשב שלכן לשרת שרץ ב-UTC.

## חלוקת עבודה מוצעת

החלוקה היא לפי תחומים. כל אחת אחראית על חלק שלם מהמערכת, כולל השירותים, ה-routes והתבניות, כך ששלוש אנשים לא עורכות את אותם קבצים במקביל. שלבי היסוד (0, A1–A2) והסיום (G, H, I) משותפים. זו הצעה בלבד, וכדאי להחליף ביניכן לפי מה שכל אחת רוצה ללמוד.

| חברה | תחום | משימות | קבצים עיקריים |
| --- | --- | --- | --- |
| הילה | הרשמה, התחברות וממשק מתאמן | 0.1, 0.5, B1–B5, C1–C7 | `auth.py`, `trainee.py`, `services/users.py`, `subscriptions.py`, `registrations.py`, `templates/auth`, `templates/trainee` |
| אלה | ממשק מנהל ועיצוב | 0.2, D1–D9, F1–F4 | `manager.py`, `services/trainers.py`, `schedule.py`, `templates/manager`, `static/css` |
| אבישג | נתונים, דוחות ותיעוד | 0.3, 0.4, A3–A8, E1–E5, G3, H2 | `config.py`, `db.py`, `seed/`, `sql/`, `services/reports.py`, `README.md` |
| שלושתכן | יסודות, בדיקות והגשה | 0.6, A1–A2, G1–G2, H1, H3–H4, I1–I3 | `tests/checklist.md`, מסמך ההגשה |

**נקודות ממשק שכדאי לסגור מוקדם:**

- `services/schedule.py` משמש גם את הילה (C4) וגם את אלה (D5–D7). אלה כותבת אותו, והילה רק קוראת ממנו.
- `register()` של הילה (C5) משמש גם את ה-seed של אבישג (A7), ולכן A7 מחכה ל-C5.
- מחלקות ה-CSS של אלה (F1) צריכות להיות מוכנות עד סוף שבוע 1, כדי שכולן ישתמשו באותם שמות.

**כללי עבודה משותפים**

- כל Pull Request נבדק על ידי חברה אחרת לפני merge. כך כל אחת מכירה גם את הקוד של האחרות, וזה עוזר גם למבחן.
- `subscription_status` (C1) משמשת גם את הדוחות וגם את הסינון במסך המנויים. היא נכתבת מוקדם ומסוכמת ביניכן לפני D2 ו-E1.
- במפגש שבועי קצר עוברים על טבלת הכללים ומסמנים מה נבדק.

## החלטות פתוחות, שאלות לפורום וסיכונים

שלוש החלטות חוסמות את שלב A וצריך לסגור אותן בימים הראשונים: ה-PaaS, שעות המועדים ומועד ההגשה.

**החלטות שלכן**

- [ ] **PaaS ו-MySQL.** הסכמה כתובה ל-MySQL 8, ולכן צריך ספק שמציע אותו. לבדוק קודם את הספק שהוצג בתרגול 7. את התנאים של החבילה החינמית צריך לאמת באתר הספק עצמו לפני שבוחרים: האם האתר "נרדם", האם ה-DB פג אחרי תקופה, והאם יש מגבלת חיבורים. האתר צריך לעבוד עד סוף תקופת הבדיקה.
- [ ] **תחום הסטודיו, משך אימון ושעות.** השאילתות בחלק א׳ מניחות 60 דקות, ואת זה משאירים. צריך לבחור שעות שנופלות בבוקר (לפני 12:00), בצהריים (12:00–16:59) ובערב (17:00 ואילך), כדי שדוח 2 יחזיר ערכים בכל העמודות.
- [ ] **מועד ההגשה.** בהנחיות כתוב 11.01.2027, וב-Study Organizer רשום 17.01.2027. קובעים מול מודל, וממנו גם את תאריך העוגן של ה-seed.
- [ ] **מה נחשב "לא פעיל".** הצעה: מתאמן מאושר שאין לו מנוי בתוקף היום, מכל סיבה. ממתינים לאישור נספרים בנפרד.

**שאלות לפורום הפרויקט במודל** (עד שתגיע תשובה, עובדים לפי ההנחה ומתעדים אותה)

1. מתאמן שמנויו נגמר בעוד 5 ימים: האם מותר לו להירשם לאימון בעוד 10 ימים? הנחה מוצעת: רק אם המנוי (כולל מנוי שנרכש מראש) מכסה גם את תאריך האימון.
2. האם מתאמן יכול לבטל חתימה על הצהרת בריאות? הנחה מוצעת: לא, החתימה חד-כיוונית.
3. האם מנהל רשאי לשבץ אימון לתאריך שעבר? הנחה מוצעת: לא, רק למועד עתידי. העבר נבנה רק דרך ה-seed.
4. מחיקת סוג אימון מיוחד שכבר התקיים: האם נדרשת? הנחה מוצעת: רק יצירה ועדכון, כמו שכתוב בהנחיות, בלי מחיקה שתפגע בדוחות.

**סיכונים**

| סיכון | מה קורה | מניעה |
| --- | --- | --- |
| הלוח "מתיישן" בזמן הבדיקה | האימונים העתידיים כבר עברו, והבודק לא מוצא למה להירשם | seed יחסי לתאריך עוגן (A4), ושיבוץ דרך ממשק המנהל שנבדק (D6) |
| עברית מופיעה כסימני שאלה | שמות וערים נשברים ב-DB החי | `utf8mb4` בסכמה וגם `charset='utf8mb4'` בחיבור |
| סיסמאות ב-GitHub | פרטי ה-DB חשופים ב-repo | `.env` ב-`.gitignore` מה-commit הראשון |
| שעון שרת ב-UTC | אימון נחשב כ"התחיל" שעתיים מוקדם מדי | `clock.now()` בשעון ישראל (0.5) |
| פריסה ברגע האחרון | האתר עובד מקומית ונכשל בענן | פריסה בשבוע הראשון (H1) |
| סתירה בין חלק א׳ לחלק ב׳ | שינוי בסכמה שלא עודכן ב-ERD | כל שינוי נרשם ב-A2 ומעודכן בשני המסמכים |


</div>
