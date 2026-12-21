from waitress import serve

from . import config, create_app

app = create_app()
print(f"Task tracker running on http://localhost:{config.PORT}", flush=True)
serve(app, port=config.PORT)
