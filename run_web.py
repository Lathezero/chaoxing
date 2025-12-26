# -*- coding: utf-8 -*-
"""
Chaoxing Web UI - Entry Point
Run the web server: python run_web.py
"""
import argparse
import sys

from api.logger import logger


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Chaoxing Web UI - Browser-based automation tool",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        '--host', type=str, default='127.0.0.1',
        help='Host to bind the web server'
    )
    parser.add_argument(
        '--port', type=int, default=5000,
        help='Port to bind the web server'
    )
    parser.add_argument(
        '--debug', action='store_true',
        help='Enable debug mode'
    )
    parser.add_argument(
        '--prod', action='store_true',
        help='Production mode (serve built frontend)'
    )

    return parser.parse_args()


def main():
    """Main entry point for web server"""
    args = parse_args()

    try:
        # Import web app
        from web import create_app

        logger.info("Starting Chaoxing Web UI...")
        logger.info(f"Server will be available at http://{args.host}:{args.port}")

        # Create app and socketio instance
        app, socketio = create_app()

        # Run server
        socketio.run(
            app,
            host=args.host,
            port=args.port,
            debug=args.debug,
            allow_unsafe_werkzeug=True
        )

    except KeyboardInterrupt:
        logger.info("Web server stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error starting web server: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
