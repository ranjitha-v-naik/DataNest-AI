
import os
from datetime import datetime, timedelta, timezone

from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

# Keep this secret stable using an environment variable in deployment.
SECRET_KEY = os.getenv("DATANEST_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "DATANEST_SECRET_KEY environment variable is not configured."
    )

serializer = URLSafeTimedSerializer(
    SECRET_KEY,
    salt="datanest-auth-v1"
)

TOKEN_MAX_AGE = 60 * 60 * 8  # 8 hours


def create_access_token(user_id):
    return serializer.dumps({
        "user_id": int(user_id),
        "created_at": datetime.now(timezone.utc).isoformat()
    })


def verify_access_token(token):
    try:
        data = serializer.loads(
            token,
            max_age=TOKEN_MAX_AGE
        )

        user_id = data.get("user_id")

        if not isinstance(user_id, int):
            return None

        return user_id

    except (BadSignature, SignatureExpired, TypeError, ValueError):
        return None
