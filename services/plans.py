"""מחירי תוכניות המנוי (D8).

הקריאה של התוכניות נעשית עם הפונקציה plans() של services/subscriptions.py,
וכאן רק העדכון של המחיר. רכישות קודמות לא משתנות, כי הסכום ששולם נשמר
בנפרד בעמודה amount_paid של subscription_purchase.
"""
from decimal import Decimal, InvalidOperation

from db import db_cursor

MAX_PRICE = Decimal('99999.99')  # DECIMAL(8,2) בסכמה


def parse_price(text):
    """ממירה את מה שהוקלד למחיר. מחזירה (מחיר, None) או (None, הודעת שגיאה)."""
    try:
        price = Decimal((text or '').strip())
    except InvalidOperation:
        return None, 'המחיר צריך להיות מספר.'
    if not price.is_finite() or price < 0:
        return None, 'המחיר צריך להיות 0 ומעלה.'
    if price > MAX_PRICE:
        return None, f'המחיר המקסימלי הוא {MAX_PRICE}.'
    return price.quantize(Decimal('0.01')), None


def update_price(plan_name, price):
    """מעדכנת מחיר של תוכנית אחת. מחזירה False אם אין תוכנית בשם הזה."""
    # כלל (הנחיות, "רקע"): מנהל קובע ומעדכן את המחיר. שינוי מחיר לא משפיע על תשלומים שכבר בוצעו.
    with db_cursor() as cur:
        cur.execute('SELECT 1 FROM subscription_plan WHERE plan_name = %s', (plan_name,))
        if cur.fetchone() is None:
            return False
        cur.execute('UPDATE subscription_plan SET price = %s WHERE plan_name = %s',
                    (price, plan_name))
    return True
