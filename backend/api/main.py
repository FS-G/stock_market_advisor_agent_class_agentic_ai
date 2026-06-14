from config.settings import Settings

from .server import Api

app = Api(Settings()).create()
