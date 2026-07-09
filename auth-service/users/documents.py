from datetime import datetime

from mongoengine import DateTimeField, Document, EmailField, StringField


class UserDocument(Document):
    username = StringField(required=True, unique=True, max_length=80)
    email = EmailField(required=True, unique=True)
    password_hash = StringField(required=True)
    first_name = StringField(max_length=80, default="")
    last_name = StringField(max_length=80, default="")
    specialty = StringField(max_length=120, default="")
    rpps = StringField(max_length=32, null=True)
    clinic_name = StringField(max_length=120, default="")
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "users",
        "indexes": [
            "username",
            "email",
            "rpps",
        ],
    }
