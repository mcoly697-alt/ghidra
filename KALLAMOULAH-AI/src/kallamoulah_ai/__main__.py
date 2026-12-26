"""Start the KALLAMOULAH AI development server."""

import logging

from kallamoulah_ai.config import Settings
from kallamoulah_ai.orchestrator import Assistant
from kallamoulah_ai.server import create_server


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = Settings.from_env()
    server = create_server(settings, Assistant(settings))
    logging.getLogger("kallamoulah").info(
        "Listening on %s:%s", settings.host, settings.port
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
