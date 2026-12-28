"""Users layer (B1): one class per user type that can log in."""
import re
from abc import ABC, abstractmethod

from flask import url_for

from db import db_cursor

EMAIL_RE = re.compile(r'[^@\s]+@[^@\s]+\.[^@\s]+')


class User(ABC):
    """What every system user has, trainee or manager."""

    TABLE = None  # each subclass names its own table

    def __init__(self, row):
        """Build a user from a DB row of its table."""
        self._id = row['id_number']
        self._email = row['email']
        self._full_name = row['full_name']
        self._password_hash = row['password_hash']

    @property
    def id(self):
        """ID number (teudat zehut), the primary key."""
        return self._id

    @property
    def email(self):
        """Login email, unique across trainees and managers."""
        return self._email

    @property
    def full_name(self):
        """Full name, shown in the header and in lists."""
        return self._full_name

    @property
    def password_hash(self):
        """Hashed password (werkzeug). The plain password is never stored."""
        return self._password_hash

    @property
    @abstractmethod
    def role(self):
        """'trainee' or 'manager' - saved in the session at login."""

    @abstractmethod
    def home_url(self):
        """Where this user lands after login."""

    @classmethod
    def find_by_email(cls, email):
        """The user with this email in this class's table, or None."""
        # TABLE is a fixed class constant, never user input, so the f-string is safe.
        # The email value itself always goes through %s.
        with db_cursor() as cur:
            cur.execute(f'SELECT * FROM {cls.TABLE} WHERE email = %s', (email,))
            row = cur.fetchone()
        return cls(row) if row else None

    @classmethod
    def find_by_id(cls, id_number):
        """The user with this ID number in this class's table, or None."""
        with db_cursor() as cur:
            cur.execute(f'SELECT * FROM {cls.TABLE} WHERE id_number = %s', (id_number,))
            row = cur.fetchone()
        return cls(row) if row else None

    @staticmethod
    def valid_email(s):
        """True if s looks like an email address (something@domain.tld)."""
        return bool(EMAIL_RE.fullmatch(s or ''))

    @staticmethod
    def email_taken(email):
        """An email may belong to one user only, in either table."""
        # Rule (guidelines, "רקע"): login details include a unique email.
        return bool(Trainee.find_by_email(email) or Manager.find_by_email(email))


class Trainee(User):
    """A trainee: registers alone, waits for a manager's approval, then buys a subscription."""

    TABLE = 'trainee'

    def __init__(self, row):
        """Build a trainee from a row of the trainee table."""
        super().__init__(row)
        self._health_signed = bool(row['health_declaration_signed'])
        self._is_approved = bool(row['is_approved'])

    @property
    def role(self):
        """Always 'trainee'."""
        return 'trainee'

    @property
    def health_signed(self):
        """True once the health declaration is signed. Needed for a valid subscription."""
        return self._health_signed

    @property
    def is_approved(self):
        """True once a manager approved the trainee. Needed before buying a subscription."""
        return self._is_approved

    def home_url(self):
        """The trainee area home page."""
        return url_for('trainee.home')

    def sign_health_declaration(self):
        """Sign the health declaration (C2). Per the forum assumption it cannot be undone."""
        with db_cursor() as cur:
            cur.execute('UPDATE trainee SET health_declaration_signed = TRUE WHERE id_number = %s',
                        (self.id,))
        self._health_signed = True

    @classmethod
    def create(cls, data, password_hash, registration_date):
        """New trainee from the registration form: not approved, health form not signed."""
        # Rule (guidelines, "רקע"): a new trainee registers alone and waits for a manager's approval.
        with db_cursor() as cur:
            cur.execute(
                'INSERT INTO trainee (id_number, full_name, phone, birth_date, email, password_hash, '
                'city, street, house_number, registration_date, '
                'health_declaration_signed, is_approved) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE, FALSE)',
                (data['id_number'], data['full_name'], data['phone'], data['birth_date'],
                 data['email'], password_hash, data['city'], data['street'],
                 data['house_number'], registration_date))


class Manager(User):
    """A studio manager. Managers are created in the DB, not through the site."""

    TABLE = 'manager'

    @property
    def role(self):
        """Always 'manager'."""
        return 'manager'

    def home_url(self):
        """The manager area home page."""
        return url_for('manager.home')
