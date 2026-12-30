<div dir="rtl">

# FITTAU – מכון הכושר של אוניברסיטת תל אביב

![דף הבית של האתר](docs/home.png)

פרויקט בקורס תכנון מערכות בסיסי נתונים, חלק ב׳: אתר Flask מעל MySQL.

האתר מנהל את המכון משני צדדים:

- **מתאמנים:** נרשמים לאתר, חותמים על הצהרת בריאות, רוכשים מנוי ונרשמים לאימונים בלוח של 14 הימים הקרובים. הם יכולים גם לבטל הרשמה לפני תחילת האימון.
- **מנהלים:** מנהלים את המאמנים, את ההסמכות שלהם ואת סוגי האימונים המיוחדים, וצופים בדוחות ניהוליים.

תכנית העבודה והמעקב אחרי המשימות נמצאים ב-[docs/PLAN.md](docs/PLAN.md).

## קישורים

| מה | קישור |
| --- | --- |
| האתר החי | https://fittau-06-gmdtama4e7a8abgp.israelcentral-01.azurewebsites.net |
| הקוד | https://github.com/ellabaru-cmd/fittau |
| בדיקות ידניות | [tests/checklist.md](tests/checklist.md) |

## חשבונות בדיקה

| תפקיד | אימייל | סיסמה |
| --- | --- | --- |
| מנהלת | manager1@fittau.test | Fittau2027! |
| מתאמן, מנוי שנתי | ori.shapira2@fittau.test | Fittau2027! |
| מתאמן, מנוי שנתי | omer.friedman3@fittau.test | Fittau2027! |
| מנהל, חשבון למתרגל | eran@fittau.test | Fittau2027! |

החשבונות קיימים גם באתר החי וגם במחשב המקומי, אחרי הרצת קובצי ה-SQL.

## הרצה מקומית

**1. סביבת פייתון.** פותחים את הפרויקט ב-PyCharm עם סביבת `InformationSystem`, ומתקינים את הספריות:

<div dir="ltr">

```
pip install -r requirements.txt
```

</div>

**2. קובץ ההגדרות.** מעתיקים את `‎.env.example` לקובץ חדש בשם `‎.env`, וממלאים בו את הסיסמה ל-MySQL ואת `SECRET_KEY`. הקובץ `‎.env` לא עולה ל-GitHub, כי הוא מופיע ב-`‎.gitignore`.

השורה `FAKE_NOW=2027-01-11 10:00` נשארת כמו שהיא. נתוני הבדיקה בנויים כאילו היום הוא 11.01.2027, יום ההגשה, והשורה הזו גורמת לאתר לעבוד לפי השעה הזו. בשרת בענן משאירים אותה ריקה.

**3. מסד הנתונים.** ב-Workbench מריצים לפי הסדר:

<div dir="ltr">

```
sql/schema.sql
sql/fixed_slots.sql
sql/seed.sql
sql/test_accounts.sql
```

</div>

**4. הרצה.** בטרמינל:

<div dir="ltr">

```
flask --app app run --debug
```

</div>

ואז פותחים בדפדפן את http://127.0.0.1:5000

## מבנה התיקיות

<div dir="ltr">

```
fittau/
├── app.py                 # Flask app and blueprints
├── config.py              # settings from .env and business constants
├── db.py                  # MySQL connection and db_cursor
├── clock.py               # clock.now(): the single time source
├── auth.py                # register, login, logout, role decorators
├── trainee.py             # trainee pages
├── manager.py             # manager pages
├── manager_reports.py     # management reports pages
├── services/              # business rules and SQL, one file per area
│   ├── home.py
│   ├── users.py
│   ├── subscriptions.py
│   ├── plans.py
│   ├── timetable.py
│   ├── registrations.py
│   ├── schedule.py
│   ├── trainers.py
│   ├── trainees.py
│   └── reports.py
├── templates/             # Jinja2 pages: auth, trainee, manager, errors
├── static/                # style.css and logo
├── sql/                   # schema, fixed slots, seed data, test accounts, reports
├── tests/checklist.md     # manual tests, one row per business rule
├── docs/PLAN.md           # work plan and task tracking
├── requirements.txt
└── .env.example           # variable names, without real values
```

</div>

**החלוקה לשכבות:** קובצי הדפים (`trainee.py`, `manager.py`) רק מקבלים את הבקשה ומציגים תבנית. כל הכללים העסקיים והשאילתות נמצאים ב-`services/`. כך כל כלל כתוב במקום אחד, וקל לבדוק אותו.

## קבצי SQL

| קובץ | מה יש בו |
| --- | --- |
| `sql/schema.sql` | יצירת הסכמה `fittau` ו-10 הטבלאות. מוחק ובונה מחדש בכל הרצה. |
| `sql/fixed_slots.sql` | הלוח השבועי הקבוע: 26 מועדים, 22 רגילים ו-4 מיוחדים. 1 = ראשון, 7 = שבת. |
| `sql/seed.sql` | נתוני הבדיקה מחלק א׳: מנהלים, מאמנים, מתאמנים, מנויים, אימונים והרשמות. כל הנתונים פיקטיביים. |
| `sql/test_accounts.sql` | סיסמה ידועה לשלושה חשבונות בדיקה: מנהלת ושני מתאמנים. |
| `sql/reports.sql` | חמשת הדוחות מחלק א׳, סעיפים 3.1 עד 3.5, כפי שהוגשו. |

## האתר בענן

האתר רץ ב-**Azure App Service**, ומסד הנתונים ב-**Azure Database for MySQL**. שניהם באזור Israel Central, במנוי Azure for Students.

- **עדכון האתר:** כל מיזוג ל-`main` מפעיל ב-GitHub Actions את הקובץ שבתיקייה `‎.github/workflows`, והאתר מתעדכן לבד תוך כמה דקות.
- **סודות:** הסיסמה למסד ו-`SECRET_KEY` שמורים רק בהגדרות של Azure (Environment variables), ולא בקוד.
- **שעה:** `FAKE_NOW` ריק בענן, ולכן האתר החי עובד לפי השעה האמיתית בישראל.

בחרנו ב-Azure ולא ב-AWS שבמדריך הקורס, כי Azure for Students לא דורש כרטיס אשראי. ב-PythonAnywhere החינמי אין MySQL לחשבונות חדשים.

## כלים שלא נלמדו בקורס

| כלי | איפה | למה |
| --- | --- | --- |
| `werkzeug.security` (`generate_password_hash`, `check_password_hash`) | `auth.py` | בתרגול הסיסמאות נשמרו כטקסט רגיל. באתר אמיתי שומרים רק גיבוב (hash) של הסיסמה, כדי שגם מי שרואה את המסד לא יידע את הסיסמאות. הספרייה מגיעה עם Flask, ולא צריך להתקין אותה. |
| טרנזקציה עם `SELECT ... FOR UPDATE` | `services/registrations.py` | בלי נעילה, שני מתאמנים שנרשמים באותה שנייה למקום האחרון יכולים לעבור שניהם את בדיקת התפוסה. הנעילה של שורת האימון גורמת לשני לחכות עד שהראשון מסיים. |
| `zoneinfo` ו-`tzdata` | `clock.py` | השרת בענן עובד לפי שעון UTC. כדי שכל הכללים שתלויים בזמן יעבדו לפי שעון ישראל, השעה מחושבת לפי `Asia/Jerusalem`. |
| `gunicorn` | `requirements.txt` | השרת ש-Azure מריץ בו אתרי Flask. השרת של `flask run` מתאים רק לפיתוח. |
| GitHub Actions | `‎.github/workflows` | עדכון אוטומטי של האתר אחרי כל מיזוג ל-`main`. הקובץ נוצר על ידי Azure. |

## הנחות

- **שעון אחד.** כל כלל שתלוי בזמן משתמש ב-`clock.now()`, לפי שעון ישראל. כך אפשר לבדוק במחשב "מה יקרה ביום אחר" בעזרת `FAKE_NOW`.
- **חלון של 14 יום.** הלוח מציג אימונים מעכשיו ועד 14 יום קדימה, ואפשר להירשם רק אליהם.
- **שבוע לצורך המכסה** הוא ראשון עד שבת, לפי תאריך האימון ולא לפי תאריך ההרשמה. נספרות רק הרשמות פעילות.
- **אימונים מיוחדים חינם:** שניים בכל חודש, לפי החודש של האימון. הרשמה שבוטלה מפנה מקום להרשמה חינמית אחרת.
- **ביטול:** אפשר רק לפני תחילת האימון. אין החזר כספי, וההרשמה לא נמחקת אלא מקבלת `status = 'cancelled'`. אחרי ביטול אי אפשר להירשם שוב לאותו אימון.
- **מנוי חדש** מתחיל היום, או ביום שאחרי סוף המנוי האחרון אם יש עדיין מנוי בתוקף.
- **הסכום ששולם** נשמר בהרשמה (`amount_paid`), ולא משתנה אם המנהל משנה אחר כך את המחיר.

## שינויים מחלק א׳

בבדיקת ההתאמה במשימה A2 נמצא שכל 10 הטבלאות ב-`sql/schema.sql` זהות לסכמה הטבלאית המנורמלת בחלק א׳ ולמודל בקובץ `‎.mwb` של Workbench: אותן עמודות, אותם טיפוסים, אותם מפתחות ראשיים ואותם מפתחות זרים.

השינויים שנעשו בקבצים, ואף אחד מהם לא משנה את מודל הנתונים:

| # | שינוי | סיבה |
| --- | --- | --- |
| 1 | תוקנה שגיאת הדבקה בקובץ הסכמה: `CREATE TABLfixed_slotE` ל-`CREATE TABLE` | הקובץ המקורי נכשל בהרצה בשורה 55 |
| 2 | נוספה בראש הקובץ השורה `DROP SCHEMA IF EXISTS fittau;` | כדי שאפשר יהיה להריץ את הסכמה שוב מאפס |
| 3 | שאילתות הדוחות הועברו מקובץ הסכמה לקובץ נפרד, `sql/reports.sql` | הפרדה בין יצירת המבנה לבין שאילתות |

כל שינוי עתידי במבנה הטבלאות נרשם בטבלה הזו, ומתעדכן גם במסמך Group\_06\_PartA.

</div>
