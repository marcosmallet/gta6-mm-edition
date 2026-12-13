import os
import sqlite3

from .settings import config, save, workspace

c = config()
if os.getenv("MM_SETUP"):
    c.workspace = os.environ["MM_SETUP"]
save(c)
sqlite3.connect(workspace() / "archives.sqlite").close()
print(workspace())
