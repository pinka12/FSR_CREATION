"""
Desktop UI for insurance claim document processor.
Uses customtkinter for a modern look.
"""

import os
from tkinter import filedialog, messagebox
from typing import List, Optional, Dict
import logging

try:
    import customtkinter as ctk
    USE_CUSTOM_TK = True
except ImportError:
    import tkinter as tk
    USE_CUSTOM_TK = False

from src.docs.categories import DocumentCategoryManager
from src.db.repositories.document_repository import DocumentRepository
from src.ui.state.document_state_manager import DocumentStateManager
# from src.ui.adapters.ui_logger import UILogger  # Removed - using simple status label instead
from src.ui.services.document_processing_service import DocumentProcessingService
from src.ui.services.document_persistence_service import DocumentPersistenceService
from src.ui.services.excel_export_service import ExcelExportService
from src.ui.services.aggregation_service import AggregationService

logger = logging.getLogger("insurance_claim_processor")


class AppUI:
    """Main application UI - thin controller coordinating services."""

    def __init__(self, document_repo: DocumentRepository, user_repo, user_id: str, openai_api_key: str = None):
        """
        Initialize the application UI.

        Args:
            document_repo: DocumentRepository instance
            user_repo: UserRepository instance
            user_id: Authenticated user ID for database operations
            openai_api_key: OpenAI API key for agent extraction
        """
        self.document_repo = document_repo
        self.user_repo = user_repo
        self.user_id = user_id
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')

        # Initialize services and state
        self.category_manager = DocumentCategoryManager()
        self.state_manager = DocumentStateManager()
        self.processing_service = DocumentProcessingService()
        self.persistence_service = DocumentPersistenceService()
        self.export_service = ExcelExportService()
        self.aggregation_service = AggregationService()
        
        # Create main window
        if USE_CUSTOM_TK:
            ctk.set_appearance_mode("dark")
            ctk.set_default_color_theme("blue")
            self.root = ctk.CTk()
        else:
            self.root = tk.Tk()
        
        self.root.title("Insurance Claim Document Processor")
        self.root.geometry("900x700")
        
        self._create_widgets()
    
    def _update_status(self, message: str, color: str = "gray"):
        """Update the status label with a message."""
        if hasattr(self, 'status_label'):
            if USE_CUSTOM_TK:
                self.status_label.configure(text=message, text_color=color)
            else:
                self.status_label.configure(text=message, fg=color)
            self.root.update_idletasks()

    def _create_widgets(self):
        """Create UI widgets."""
        if USE_CUSTOM_TK:
            self._create_custom_widgets()
        else:
            self._create_standard_widgets()
    
    def _create_custom_widgets(self):
        """Create widgets using customtkinter."""
        # Title
        title = ctk.CTkLabel(
            self.root,
            text="Insurance Claim Document Processor",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.pack(pady=15)
        
        # Header frame with logout button
        header_frame = ctk.CTkFrame(self.root)
        header_frame.pack(pady=5, padx=20, fill="x")

        # User info label
        fsr_count = self.user_repo.get_fsr_count(self.user_id)
        self.user_info_label = ctk.CTkLabel(
            header_frame,
            text=f"User ID: {self.user_id[:8]}... | FSR Generated: {fsr_count}",
            font=ctk.CTkFont(size=10)
        )
        self.user_info_label.pack(side="left", padx=5)

        ctk.CTkButton(
            header_frame,
            text="Logout",
            command=self._handle_logout,
            width=80,
            height=25
        ).pack(side="right", padx=5)
        
        # Document upload section - Scrollable frame with max height
        doc_frame = ctk.CTkScrollableFrame(self.root, height=280)
        doc_frame.pack(pady=10, padx=20, fill="x", expand=False)

        ctk.CTkLabel(doc_frame, text="Upload Documents by Category:",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)

        # Container for grid layout
        grid_container = ctk.CTkFrame(doc_frame)
        grid_container.pack(pady=5, padx=10, fill="both", expand=True)

        # Create upload buttons for each category in grid layout (2 columns)
        self.category_labels = {}
        categories = list(self.category_manager.get_all_categories_with_names().items())
        row, col = 0, 0
        max_cols = 2

        for category, display_name in categories:
            cat_container = ctk.CTkFrame(grid_container)
            cat_container.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

            # Configure column weights for responsive layout
            grid_container.grid_columnconfigure(col, weight=1)

            # Category button
            btn = ctk.CTkButton(
                cat_container,
                text=f"📎 {display_name}",
                command=lambda c=category: self._upload_category_document(c),
                width=220,
                height=35
            )
            btn.pack(side="left", padx=5)

            # File count label
            label = ctk.CTkLabel(cat_container, text="No files", font=ctk.CTkFont(size=10))
            label.pack(side="left", padx=5)
            self.category_labels[category] = label

            # Move to next column or row
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Process button
        self.process_btn = ctk.CTkButton(
            self.root,
            text="🔄 Process All Documents",
            command=self._process_documents,
            width=200,
            height=40,
            state="disabled"
        )
        self.process_btn.pack(pady=10)

        # Action buttons frame - right below process button
        action_frame = ctk.CTkFrame(self.root)
        action_frame.pack(pady=5)

        # Small status bar (single line) at the bottom
        self.status_label = ctk.CTkLabel(
            self.root,
            text="Ready. Upload documents by category to begin.",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.status_label.pack(side="bottom", pady=10)
        
        # Generate Excel button
        self.excel_btn = ctk.CTkButton(
            action_frame,
            text="📊 Generate Excel",
            command=self._generate_excel,
            width=180,
            height=40,
            state="disabled"
        )
        self.excel_btn.pack(side="left", padx=5)
        
        # New Session button
        self.new_session_btn = ctk.CTkButton(
            action_frame,
            text="🔄 New Session",
            command=self._new_session,
            width=180,
            height=40
        )
        self.new_session_btn.pack(side="left", padx=5)
    
    def _create_standard_widgets(self):
        """Create widgets using standard tkinter."""
        # Title
        title = tk.Label(
            self.root,
            text="Insurance Claim Document Processor",
            font=("Arial", 16, "bold")
        )
        title.pack(pady=10)
        
        # Header frame with logout button
        header_frame = tk.Frame(self.root)
        header_frame.pack(pady=5, fill="x")

        # User info label
        fsr_count = self.user_repo.get_fsr_count(self.user_id)
        self.user_info_label = tk.Label(
            header_frame,
            text=f"User ID: {self.user_id[:8]}... | FSR Generated: {fsr_count}",
            font=("Arial", 8)
        )
        self.user_info_label.pack(side="left", padx=10)

        tk.Button(
            header_frame,
            text="Logout",
            command=self._handle_logout,
            width=10
        ).pack(side="right", padx=10)
                
        # Document upload section - with max height and grid layout
        doc_frame = tk.Frame(self.root, height=280)
        doc_frame.pack(pady=10, fill="x", expand=False)

        canvas = tk.Canvas(doc_frame, height=280)
        scrollbar = tk.Scrollbar(doc_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        tk.Label(scrollable_frame, text="Upload Documents by Category:",
                 font=("Arial", 12, "bold")).pack(pady=5)

        # Container for grid layout
        grid_container = tk.Frame(scrollable_frame)
        grid_container.pack(pady=5, padx=10, fill="both", expand=True)

        # Create upload buttons for each category in grid layout (2 columns)
        self.category_labels = {}
        categories = list(self.category_manager.get_all_categories_with_names().items())
        row, col = 0, 0
        max_cols = 2

        for category, display_name in categories:
            cat_container = tk.Frame(grid_container)
            cat_container.grid(row=row, column=col, padx=5, pady=5, sticky="ew")

            # Configure column weights for responsive layout
            grid_container.grid_columnconfigure(col, weight=1)

            btn = tk.Button(
                cat_container,
                text=f"📎 {display_name}",
                command=lambda c=category: self._upload_category_document(c),
                width=25
            )
            btn.pack(side="left", padx=5)

            label = tk.Label(cat_container, text="No files", font=("Arial", 9))
            label.pack(side="left", padx=5)
            self.category_labels[category] = label

            # Move to next column or row
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Process button
        self.process_btn = tk.Button(
            self.root,
            text="🔄 Process All Documents",
            command=self._process_documents,
            width=25,
            height=2,
            state="disabled"
        )
        self.process_btn.pack(pady=5)

        # Action buttons frame - right below process button
        action_frame = tk.Frame(self.root)
        action_frame.pack(pady=5)

        # Small status bar (single line) at the bottom
        self.status_label = tk.Label(
            self.root,
            text="Ready. Upload documents by category to begin.",
            font=("Arial", 10),
            fg="gray"
        )
        self.status_label.pack(side="bottom", pady=10)
        
        # Generate Excel button
        self.excel_btn = tk.Button(
            action_frame,
            text="📊 Generate Excel",
            command=self._generate_excel,
            width=20,
            height=2,
            state="disabled"
        )
        self.excel_btn.pack(side="left", padx=5)
        
        # New Session button
        self.new_session_btn = tk.Button(
            action_frame,
            text="🔄 New Session",
            command=self._new_session,
            width=20,
            height=2
        )
        self.new_session_btn.pack(side="left", padx=5)
    
    def _upload_category_document(self, category: str):
        """Handle document upload for a specific category."""
        display_name = self.category_manager.get_category_display_name(category)
        allowed_formats = self.category_manager.get_allowed_formats(category)
        
        logger.info(f"Opening file dialog for category: {category}")
        
        # Build file type filter
        filetypes = self._build_file_type_filter(allowed_formats)
        
        file_paths = filedialog.askopenfilenames(
            title=f"Select {display_name}",
            filetypes=filetypes
        )
        
        if file_paths:
            self.state_manager.add_documents(category, list(file_paths))
            file_count = len(file_paths)
            self.category_labels[category].configure(
                text=f"{file_count} file(s) selected"
            )
            logger.info(f"[{display_name}] Selected {file_count} file(s): {[os.path.basename(f) for f in file_paths]}")
            self._update_status(f"[{display_name}] Selected {file_count} file(s)")

            # Enable process button if any documents are uploaded
            if self.state_manager.has_documents():
                self.process_btn.configure(state="normal")
    
    def _build_file_type_filter(self, allowed_formats: List[str]) -> List[tuple]:
        """
        Build file type filter for file dialog.
        
        Args:
            allowed_formats: List of allowed file extensions
            
        Returns:
            List of tuples for file dialog
        """
        # All supported documents (PDF and images)
        return [
            ("Supported files", "*.pdf *.png *.jpg *.jpeg"),
            ("PDF files", "*.pdf"),
            ("Image files", "*.png *.jpg *.jpeg"),
            ("All files", "*.*")
        ]
    
    def _process_documents(self):
        """Process all uploaded documents using parallel agent extraction."""
        if not self.state_manager.has_documents():
            messagebox.showwarning("No Documents", "Please upload at least one document first.")
            return
                
        logger.info(f"{'='*50}")
        logger.info(f"{'='*50}")

        self._update_status("Processing documents...", "blue")

        self.process_btn.configure(state="disabled")
        
        # Start async processing
        self.processing_service.process_documents_async(
            documents_by_category=self.state_manager.get_all_documents(),
            claim_id=self.state_manager.get_claim_id(),
            user_id=self.user_id,
            openai_api_key=self.openai_api_key,
            on_progress=self._on_processing_progress,
            on_complete=self._on_processing_complete,
            on_error=self._on_processing_error
        )
    
    def _on_processing_progress(self, message: str) -> None:
        """
        Callback for processing progress updates.

        Args:
            message: Progress message
        """
        self._update_status(message, "blue")
    
    def _on_processing_complete(self, documents: List[Dict], results: List[Dict]) -> None:
        """
        Callback for processing completion.
        
        Args:
            documents: List of document info dictionaries
            results: List of extraction results
        """
        # Save documents to database
        success_count, error_count, error_messages = self.persistence_service.save_documents_batch(
            documents=documents,
            results=results,
            user_id=self.user_id,
            document_repo=self.document_repo
        )
        
        # Log individual results (to file logger only)
        for doc, result in zip(documents, results):
            filename = doc['filename']
            file_count = doc.get('file_count', 1)

            # Handle display for single vs multi-file
            if isinstance(filename, list):
                display_name = f"{len(filename)} files: {', '.join(filename)}"
            else:
                display_name = filename

            if result.get('success'):
                logger.info(f"{display_name} - Saved successfully")
            else:
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"{display_name} - {error_msg}")


        # Summary
        logger.info(f"{'='*50}")
        logger.info(f"Processing complete - Success: {success_count}, Errors: {error_count}")
        logger.info(f"{'='*50}")

        # Update status with summary
        if error_count > 0:
            self._update_status(f"Processing complete: {success_count} success, {error_count} errors", "orange")
        else:
            self._update_status(f"Processing complete: {success_count} documents processed successfully", "green")
        
        # Re-enable button
        self.root.after(0, lambda: self.process_btn.configure(state="normal"))
        
        if success_count > 0:
            self.root.after(0, lambda: self.excel_btn.configure(state="normal"))
            self.root.after(0, lambda: messagebox.showinfo(
                "Processing Complete",
                f"Successfully processed {success_count} document(s).\nReady to generate Excel."
            ))
    
    def _on_processing_error(self, error: Exception) -> None:
        """
        Callback for processing errors.

        Args:
            error: Exception that occurred
        """
        self._update_status(f"Error: {str(error)}", "red")
        self.root.after(0, lambda: self.process_btn.configure(state="normal"))
        self.root.after(0, lambda: messagebox.showerror(
            "Processing Error",
            f"An error occurred during processing:\n{str(error)}"
        ))
    
    def _generate_excel(self):
        """Generate Excel file from database."""
        logger.info("Starting Excel generation")
        self._update_status("Generating Excel...", "blue")

        try:
            # Ask user where to save
            output_path = filedialog.asksaveasfilename(
                title="Save Excel File",
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
            )

            if not output_path:
                logger.info("Excel generation cancelled by user")
                self._update_status("Excel generation cancelled", "gray")
                return

            # Generate Excel via service
            claim_id = self.state_manager.get_claim_id()
            logger.info(f"Using claim ID: {claim_id}" if claim_id else "Using recent session documents")

            record_count, excel_cloud_data = self.export_service.export_to_excel(
                user_id=self.user_id,
                output_path=output_path,
                document_repo=self.document_repo,
                user_repo=self.user_repo,
                claim_id=claim_id
            )

            self._update_status(f"Excel generated successfully: {record_count} records", "green")
            logger.info(f"Excel saved to: {output_path}")
            if excel_cloud_data:
                logger.info(f"Excel uploaded to cloud: {excel_cloud_data.get('blob_url')}")

            # Update FSR count display
            self._update_fsr_count_display()

            messagebox.showinfo("Success", f"Excel file generated successfully with {record_count} record(s)!\n\n{output_path}")

        except ValueError as e:
            # No data available
            logger.warning(str(e))
            self._update_status(str(e), "red")
            messagebox.showwarning("No Data", str(e))

        except Exception as e:
            logger.error(f"Failed to generate Excel: {str(e)}", exc_info=True)
            self._update_status(f"Error: {str(e)}", "red")
            messagebox.showerror("Error", f"Failed to generate Excel:\n{str(e)}")
    
    def _update_fsr_count_display(self):
        """Update FSR count display in UI."""
        try:
            fsr_count = self.user_repo.get_fsr_count(self.user_id)
            new_text = f"User ID: {self.user_id[:8]}... | FSR Generated: {fsr_count}"
            self.user_info_label.configure(text=new_text)
            logger.info(f"FSR count display updated: {fsr_count}")
        except Exception as e:
            logger.error(f"Failed to update FSR count display: {e}")

    def _handle_logout(self):
        """Handle logout - close application."""
        logger.info(f"User logging out: {self.user_id}")
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            logger.info("Logout confirmed - closing application")
            self.root.destroy()
    
    def _new_session(self):
        """Start a new session - clear all uploaded documents and state."""
        if self.state_manager.has_documents():
            # Confirm if user wants to clear current session
            response = messagebox.askyesno(
                "New Session",
                "This will clear all uploaded documents in the current session.\n\nAre you sure?"
            )
            if not response:
                return

        # Clear state
        self.state_manager.clear()

        # Generate new claim_id for this session
        from datetime import datetime
        claim_id = f"CLAIM_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{self.user_id[:8]}"
        self.state_manager.set_claim_id(claim_id)

        # Reset UI
        for label in self.category_labels.values():
            label.configure(text="No files")

        self.process_btn.configure(state="disabled")
        self.excel_btn.configure(state="disabled")

        # Update status
        self._update_status(f"New session started. Ready to upload documents.", "gray")

        logger.info(f"New session started with claim_id: {claim_id}")
    
    def run(self):
        """Start the application."""
        # Initialize first session
        self._new_session()
        logger.info("Starting main UI loop")
        self.root.mainloop()
