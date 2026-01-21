"""
Thread-safe UI logger for status updates.
"""

from typing import Optional
import logging

try:
    import customtkinter as ctk
    TextWidget = ctk.CTkTextbox
except ImportError:
    import tkinter as tk
    TextWidget = tk.Text

logger = logging.getLogger("insurance_claim_processor")


class UILogger:
    """Thread-safe logger that updates UI status text."""
    
    def __init__(self, text_widget: TextWidget, root):
        """
        Initialize UI logger.
        
        Args:
            text_widget: Text widget for status output
            root: Root window for thread-safe updates
        """
        self.text_widget = text_widget
        self.root = root
    
    def log(self, message: str) -> None:
        """
        Log a message to the UI (thread-safe).
        
        Args:
            message: Message to log
        """
        def _log():
            self.text_widget.insert("end", message + "\n")
            self.text_widget.see("end")
        
        self.root.after(0, _log)
    
    def log_section(self, title: str, separator: str = "=") -> None:
        """
        Log a section header.
        
        Args:
            title: Section title
            separator: Separator character
        """
        self.log(f"\n{separator * 50}")
        self.log(title)
        self.log(separator * 50)
    
    def log_success(self, message: str) -> None:
        """
        Log a success message.
        
        Args:
            message: Success message
        """
        self.log(f"  ✓ {message}")
        logger.info(message)
    
    def log_error(self, message: str) -> None:
        """
        Log an error message.
        
        Args:
            message: Error message
        """
        self.log(f"  ✗ {message}")
        logger.error(message)
    
    def log_info(self, message: str) -> None:
        """
        Log an info message.
        
        Args:
            message: Info message
        """
        self.log(f"  {message}")
        logger.info(message)
    
    def clear(self) -> None:
        """Clear the text widget (thread-safe)."""
        def _clear():
            self.text_widget.delete("1.0", "end")
        
        self.root.after(0, _clear)
