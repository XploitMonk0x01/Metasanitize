"""
Main entry point for running metasanitize as a module.

Usage:
    python -m metasanitize         # Launch GUI
    python -m metasanitize gui     # Launch GUI
    python -m metasanitize cli     # Launch CLI
    python -m metasanitize <cmd>   # Run specific CLI command
"""

import sys


def main():
    """Main entry point supporting both GUI and CLI modes."""
    args = sys.argv[1:]
    
    # If no args or 'gui' specified, launch GUI
    if not args or (len(args) == 1 and args[0].lower() == 'gui'):
        try:
            from metasanitize.gui.app import MetaSanitizeApp
            app = MetaSanitizeApp()
            sys.exit(app.run())
        except ImportError as e:
            print(f"GUI not available: {e}")
            print("Please install PySide6: pip install PySide6")
            print("Falling back to CLI...")
            from metasanitize.cli.main import cli
            cli()
    
    # If 'cli' specified, run CLI without that argument
    elif args[0].lower() == 'cli':
        sys.argv = [sys.argv[0]] + args[1:]
        from metasanitize.cli.main import cli
        cli()
    
    # Otherwise, pass all args to CLI
    else:
        from metasanitize.cli.main import cli
        cli()


if __name__ == '__main__':
    main()
