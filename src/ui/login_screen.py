"""
Login screen for user authentication.
Simple email/password login form.
"""

import logging
from typing import Callable, Optional

try:
    import customtkinter as ctk
    USE_CUSTOM_TK = True
except ImportError:
    import tkinter as tk
    USE_CUSTOM_TK = False

from src.ui.auth_manager import AuthManager

logger = logging.getLogger("insurance_claim_processor")


class LoginScreen:
    """Simple login screen for user authentication."""
    
    def __init__(self, auth_manager: AuthManager, on_login_success: Callable[[str], None]):
        """
        Initialize login screen.
        
        Args:
            auth_manager: AuthManager instance for authentication
            on_login_success: Callback function called with user_id on successful login
        """
        self.auth_manager = auth_manager
        self.on_login_success = on_login_success
        
        # Create main window
        if USE_CUSTOM_TK:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()
        
        self.root.title("Login - Insurance Claim Processor")
        self.root.geometry("400x350")
        self.root.resizable(False, False)
        
        # Center window on screen
        self._center_window()
        
        self._create_widgets()
    
    def _center_window(self):
        """Center the window on screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def _create_widgets(self):
        """Create login form widgets."""
        if USE_CUSTOM_TK:
            self._create_custom_widgets()
        else:
            self._create_standard_widgets()
    
    def _create_custom_widgets(self):
        """Create widgets using customtkinter."""
        # Title
        title = ctk.CTkLabel(
            self.root,
            text="🔐 Login",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title.pack(pady=30)
        
        # Subtitle
        subtitle = ctk.CTkLabel(
            self.root,
            text="Insurance Claim Document Processor",
            font=ctk.CTkFont(size=12)
        )
        subtitle.pack(pady=5)
        
        # Form frame
        form_frame = ctk.CTkFrame(self.root, fg_color="transparent")
        form_frame.pack(pady=20, padx=40, fill="both", expand=True)
        
        # Email field
        ctk.CTkLabel(
            form_frame,
            text="Email:",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", pady=(10, 5))
        
        self.email_entry = ctk.CTkEntry(
            form_frame,
            width=300,
            height=40,
            placeholder_text="Enter your email"
        )
        self.email_entry.pack(pady=(0, 15))
        
        # Password field
        ctk.CTkLabel(
            form_frame,
            text="Password:",
            font=ctk.CTkFont(size=12)
        ).pack(anchor="w", pady=(0, 5))

        # Password container frame for entry and toggle button
        password_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        password_frame.pack(pady=(0, 10))

        self.password_entry = ctk.CTkEntry(
            password_frame,
            width=255,
            height=40,
            placeholder_text="Enter your password",
            show="●"
        )
        self.password_entry.pack(side="left", padx=(0, 5))

        # Toggle password visibility button
        self.password_visible = False
        self.toggle_password_btn = ctk.CTkButton(
            password_frame,
            text="👁",
            width=40,
            height=40,
            font=ctk.CTkFont(size=16),
            command=self._toggle_password_visibility
        )
        self.toggle_password_btn.pack(side="left")
        
        # Error label
        self.error_label = ctk.CTkLabel(
            form_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="red"
        )
        self.error_label.pack(pady=5)
        
        # Login button
        self.login_btn = ctk.CTkButton(
            form_frame,
            text="Login",
            width=300,
            height=45,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._handle_login
        )
        self.login_btn.pack(pady=15)
        
        # Bind Enter key to login
        self.root.bind('<Return>', lambda e: self._handle_login())
        
        # Focus on email field
        self.email_entry.focus()
    
    def _create_standard_widgets(self):
        """Create widgets using standard tkinter."""
        # Title
        title = tk.Label(
            self.root,
            text="🔐 Login",
            font=("Arial", 20, "bold")
        )
        title.pack(pady=20)
        
        # Subtitle
        subtitle = tk.Label(
            self.root,
            text="Insurance Claim Document Processor",
            font=("Arial", 10)
        )
        subtitle.pack(pady=5)
        
        # Form frame
        form_frame = tk.Frame(self.root)
        form_frame.pack(pady=20, padx=40, fill="both", expand=True)
        
        # Email field
        tk.Label(
            form_frame,
            text="Email:",
            font=("Arial", 10)
        ).pack(anchor="w", pady=(10, 5))
        
        self.email_entry = tk.Entry(
            form_frame,
            width=35,
            font=("Arial", 11)
        )
        self.email_entry.pack(pady=(0, 15), ipady=5)
        
        # Password field
        tk.Label(
            form_frame,
            text="Password:",
            font=("Arial", 10)
        ).pack(anchor="w", pady=(0, 5))

        # Password container frame for entry and toggle button
        password_frame = tk.Frame(form_frame)
        password_frame.pack(pady=(0, 10))

        self.password_entry = tk.Entry(
            password_frame,
            width=30,
            font=("Arial", 11),
            show="●"
        )
        self.password_entry.pack(side="left", ipady=5, padx=(0, 5))

        # Toggle password visibility button
        self.password_visible = False
        self.toggle_password_btn = tk.Button(
            password_frame,
            text="👁",
            width=3,
            font=("Arial", 12),
            command=self._toggle_password_visibility
        )
        self.toggle_password_btn.pack(side="left", ipady=5)
        
        # Error label
        self.error_label = tk.Label(
            form_frame,
            text="",
            font=("Arial", 9),
            fg="red"
        )
        self.error_label.pack(pady=5)
        
        # Login button
        self.login_btn = tk.Button(
            form_frame,
            text="Login",
            width=30,
            height=2,
            font=("Arial", 12, "bold"),
            command=self._handle_login
        )
        self.login_btn.pack(pady=15)
        
        # Bind Enter key to login
        self.root.bind('<Return>', lambda e: self._handle_login())
        
        # Focus on email field
        self.email_entry.focus()

    def _toggle_password_visibility(self):
        """Toggle password visibility between hidden and visible."""
        self.password_visible = not self.password_visible

        if self.password_visible:
            # Show password
            self.password_entry.configure(show="")
        else:
            # Hide password
            self.password_entry.configure(show="●")

    def _handle_login(self):
        """Handle login button click."""
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        
        # Clear previous error
        self._show_error("")
        
        # Validate inputs
        if not email:
            self._show_error("Please enter your email")
            return
        
        if not password:
            self._show_error("Please enter your password")
            return
        
        # Disable button during authentication
        self.login_btn.configure(state="disabled")
        if USE_CUSTOM_TK:
            self.login_btn.configure(text="Authenticating...")
        else:
            self.login_btn.configure(text="Authenticating...")
        
        self.root.update()
        
        # Authenticate
        logger.info(f"Attempting login for: {email}")
        user_id = self.auth_manager.authenticate(email, password)
        
        if user_id:
            logger.info(f"Login successful for: {email}")
            # Close login window
            self.root.destroy()
            # Call success callback with user_id
            self.on_login_success(user_id)
        else:
            # Show error
            self._show_error("Invalid email or password, or account is inactive")
            # Re-enable button
            self.login_btn.configure(state="normal")
            if USE_CUSTOM_TK:
                self.login_btn.configure(text="Login")
            else:
                self.login_btn.configure(text="Login")
            # Clear password field
            self.password_entry.delete(0, 'end')
            logger.warning(f"Login failed for: {email}")
    
    def _show_error(self, message: str):
        """
        Display error message.
        
        Args:
            message: Error message to display
        """
        if USE_CUSTOM_TK:
            self.error_label.configure(text=message)
        else:
            self.error_label.configure(text=message)
    
    def run(self):
        """Start the login screen."""
        logger.info("Login screen opened")
        self.root.mainloop()
