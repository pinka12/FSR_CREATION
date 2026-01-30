"""
Main entry point for Insurance Claim Document Processor application.
"""

import os
import sys
from dotenv import load_dotenv
from tkinter import messagebox

from src.db.connection import MongoDBConnection
from src.db.repositories.document_repository import DocumentRepository
from src.db.repositories.user_repository import UserRepository
# from src.llm.openai_client import OpenAIClient
from src.ui.app_ui import AppUI
from src.ui.login_screen import LoginScreen
from src.ui.auth_manager import AuthManager
from src.utils.logger import setup_logger


def get_base_path():
    """Get the base path for the application (works with PyInstaller)."""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        return sys._MEIPASS
    else:
        # Running as script
        return os.path.dirname(os.path.abspath(__file__))


def main():
    """Main entry point for the application."""
    # Setup logging first
    logger = setup_logger()
    logger.info("="*60)
    logger.info("Insurance Claim Document Processor - Starting")
    logger.info("="*60)

    # Load environment variables from the correct location
    env_path = os.path.join(get_base_path(), '.env')
    load_dotenv(dotenv_path=env_path)
    logger.info(f"Environment variables loaded from: {env_path}")
    
    # Get API key from environment
    api_key = os.getenv("OPENAI_API_KEY")
    
    if not api_key or api_key == "your_openai_api_key_here":
        error_msg = "OPENAI_API_KEY not found in .env file"
        logger.error(error_msg)
        print(f"Error: {error_msg}")
        print("Please add your OpenAI API key to the .env file")
        try:
            messagebox.showerror(
                "Configuration Error",
                "OPENAI_API_KEY not found in .env file.\n\n"
                "Please add your OpenAI API key to the .env file and restart the application."
            )
        except:
            pass
        sys.exit(1)
    
    logger.info("API key found")
    
    try:
        # Initialize MongoDB connection
        logger.info("Initializing MongoDB connection...")
        print("Initializing MongoDB connection...")
        mongo_conn = MongoDBConnection()
        
        # Initialize repositories
        logger.info("Initializing repositories...")
        document_repo = DocumentRepository()
        user_repo = UserRepository()
        
        # Initialize OpenAI client
        logger.info("Initializing OpenAI client...")
        print("Initializing OpenAI client...")
        # openai_client = OpenAIClient(api_key)
        
        # Initialize auth manager
        auth_manager = AuthManager(user_repo)
        
        # Create login screen first
        logger.info("Starting login screen...")
        print("Starting login screen...")
        
        def on_login_success(user_id: str):
            """Callback when login is successful - launch main app."""
            logger.info(f"Login successful, launching main app for user: {user_id}")
            print(f"Login successful! Launching application...")

            # Create and run main UI with authenticated user_id
            app = AppUI(document_repo, user_repo, user_id, api_key)
            app.run()

            # After app closes (logout), restart login screen
            logger.info("Main app closed, restarting login screen...")
            login_screen = LoginScreen(auth_manager, on_login_success)
            login_screen.run()
        
        # Start with login screen
        login_screen = LoginScreen(auth_manager, on_login_success)
        login_screen.run()
        
        # Cleanup
        mongo_conn.close()
        logger.info("MongoDB connection closed")
        logger.info("Application shutdown complete")
        print("Application closed.")
    
    except Exception as e:
        error_msg = f"Error starting application: {str(e)}"
        logger.error(error_msg, exc_info=True)
        print(error_msg)
        try:
            messagebox.showerror("Startup Error", f"Failed to start application:\n{str(e)}")
        except:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
