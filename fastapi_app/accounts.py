import hashlib
import hmac
import re
import secrets

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .db import users


ROLES = {"admin": "Amministratore", "technician": "Tecnico", "commercial": "Commerciale"}
ROUNDS = 600_000
_USERNAME = re.compile(r"[a-z0-9][a-z0-9._@+-]{0,253}")


def password_matches(password, encoded):
    if len(password.encode()) > 256:
        return False
    salt, expected = encoded.split(":", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ROUNDS)
    return hmac.compare_digest(actual, bytes.fromhex(expected))


def hash_password(password):
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS)
    return f"{salt.hex()}:{hashed.hex()}"


def validate_new_password(password):
    if len(password) < 8 or len(password.encode()) > 256:
        raise ValueError("Usa almeno 8 caratteri e non superare 256 byte.")


class Accounts:
    def __init__(self, engine):
        self.engine = engine

    @staticmethod
    def new_credentials(password):
        return {"password_hash": hash_password(password), "csrf_secret": secrets.token_hex(32)}

    def seed(self, username, password):
        if not password or self.configured():
            return
        credentials = self.new_credentials(password)
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            if db.scalar(select(users.c.id).limit(1)) is None:
                db.execute(users.insert().values(
                    **credentials, username=username.strip().casefold(),
                    role="admin", active=True, can_pdf=True, auth_version=1,
                ))

    def configured(self):
        with self.engine.connect() as db:
            return db.scalar(select(users.c.id).limit(1)) is not None

    def get(self, user_id):
        with self.engine.connect() as db:
            return db.execute(select(
                users.c.id, users.c.username, users.c.role, users.c.can_pdf,
                users.c.active, users.c.auth_version, users.c.csrf_secret,
            ).where(users.c.id == user_id)).mappings().one_or_none()

    def authenticate(self, username, password):
        with self.engine.connect() as db:
            user = db.execute(select(users).where(users.c.username == username.strip().casefold())).mappings().one_or_none()
        if user and password_matches(password, user["password_hash"]) and user["active"]:
            return {key: value for key, value in user.items() if key != "password_hash"}
        return None

    def list(self):
        with self.engine.connect() as db:
            return db.execute(select(
                users.c.id, users.c.username, users.c.role, users.c.can_pdf, users.c.active,
            ).order_by(users.c.username)).mappings().all()

    def create(self, username, password, role, can_pdf):
        username = username.strip().casefold()
        if not _USERNAME.fullmatch(username):
            raise ValueError("Usa un nome utente o un indirizzo email valido.")
        if role not in ROLES:
            raise ValueError("Seleziona un ruolo valido.")
        validate_new_password(password)
        credentials = self.new_credentials(password)
        try:
            with self.engine.begin() as db:
                db.execute(users.insert().values(
                    **credentials, username=username, role=role, can_pdf=can_pdf, active=True, auth_version=1,
                ))
        except IntegrityError as exc:
            raise ValueError("Esiste già un account con questo nome.") from exc

    def change_password(self, user, current, new):
        validate_new_password(new)
        verified = self.authenticate(user["username"], current)
        if not verified or verified["auth_version"] != user["auth_version"]:
            raise ValueError("La password attuale non è corretta.")
        if hmac.compare_digest(current.encode(), new.encode()):
            raise ValueError("Scegli una password diversa da quella attuale.")
        credentials = self.new_credentials(new)
        with self.engine.begin() as db:
            changed = db.execute(users.update().where(
                users.c.id == user["id"], users.c.auth_version == user["auth_version"], users.c.active.is_(True),
            ).values(**credentials, auth_version=users.c.auth_version + 1))
            if changed.rowcount != 1:
                raise ValueError("L’account è stato aggiornato. Accedi di nuovo e riprova.")

    def update_access(self, user_id, role, can_pdf, active):
        if role not in ROLES:
            raise ValueError("Seleziona un ruolo valido.")
        with self.engine.begin() as db:
            db.exec_driver_sql("BEGIN IMMEDIATE")
            user = db.execute(select(users.c.role, users.c.active).where(users.c.id == user_id)).one_or_none()
            if user is None:
                raise LookupError(user_id)
            if user.active and user.role == "admin" and (not active or role != "admin"):
                count = db.scalar(select(func.count()).select_from(users).where(
                    users.c.active.is_(True), users.c.role == "admin",
                ))
                if count <= 1:
                    raise ValueError("Deve restare almeno un amministratore attivo.")
            db.execute(users.update().where(users.c.id == user_id).values(
                role=role, can_pdf=can_pdf, active=active,
                auth_version=users.c.auth_version + int(user.active != active),
            ))
