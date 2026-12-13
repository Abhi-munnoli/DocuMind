from documind.config import settings
from documind.database import Base, make_engine
from documind import models as _models


def init_db() -> None:
    settings.ensure_directories()
    engine = make_engine(settings.database_url)
    try:
        Base.metadata.create_all(bind=engine)
    finally:
        engine.dispose()
