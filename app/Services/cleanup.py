from datetime import datetime, timedelta
from sqlalchemy import func
from app.Core.database import session
import logging
from app.Model.model import ChatMessages

logger = logging.getLogger(__name__)


def cleanup_inactive_chats():
    db = None
    try:
        db = session()
        cutoff = datetime.now() - timedelta(minutes=15)

        inactive_session = (
            db.query(ChatMessages.session_id)
            .group_by(ChatMessages.session_id)
            .having(func.max(ChatMessages.created_at) < cutoff)
            .all()
        )
        inactive_session = [s[0] for s in inactive_session]

        if inactive_session:
            (
                db.query(ChatMessages)
                .filter(ChatMessages.session_id.in_(inactive_session))
                .delete(synchronize_session=False)
            )
            db.commit()

        logger.info("Successfully deleted inactive chats")

    except Exception:
        if db is not None:
            db.rollback()
        logger.exception("Failed to retrieve the chats")

    finally:
        if db is not None:
            db.close()
