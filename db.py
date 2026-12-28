from contextlib import contextmanager

import mysql.connector
from flask import g

import config


def get_db():
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=config.DB_HOST,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
            charset="utf8mb4",
            autocommit=True,
        )
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def db_cursor():
    cur = get_db().cursor(dictionary=True)
    try:
        yield cur
    finally:
        cur.close()
