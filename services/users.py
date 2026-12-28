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
        self._id = row['id_number']
        self._email = row['email']
        self._full_name = row['full_name']
        self._password_hash = row['password_hash']

    @property
    def id(self):
        return self._id

    @property
    def email(self):
        return self._email

    @property
    def full_name(self):
        return self._full_name

    @property
    def password_hash(self):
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
        # TABLE is a fixed class constant, never user input, so the f-string is safe.
        # The email value itself always goes through %s.
        with db_cursor() as cur:
            cur.execute(f'SELECT * FROM {cls.TABLE} WHERE email = %s', (email,))
            row = cur.fetchone()
        return cls(row) if row else None

    @classmethod
    def find_by_id(cls, id_number):
        with db_cursor() as cur:
            cur.execute(f'SELECT * FROM {cls.TABLE} WHERE id_number = %s', (id_number,))
            row = cur.fetchone()
        return cls(row) if row else None

    @staticmethod
    def valid_email(s):
        return bool(EMAIL_RE.fullmatch(s or ''))

    @staticmethod
    def email_taken(email):
        """An email may belong to one user only, in either table."""
        return bool(Trainee.find_by_email(email) or Manager.find_by_email(email))


class Trainee(User):
    TABLE = 'trainee'

    def __init__(self, row):
        super().__init__(row)
        self._health_signed = bool(row['health_declaration_signed'])
        self._is_approved = bool(row['is_approved'])

    @property
    def role(self):
        return 'trainee'

    @property
    def health_signed(self):
        return self._health_signed

    @property
    def is_approved(self):
        return self._is_approved

    def home_url(self):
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
    TABLE = 'manager'

    @property
    def role(self):
        return 'manager'

    def home_url(self):
        return url_for('manager.home')
