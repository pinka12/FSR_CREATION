"""
Excel export service for generating reports from database.
"""

import json
import os
import sys
from typing import List, Dict, Any, Optional, Tuple
import logging

from src.db.repositories.document_repository import DocumentRepository


def get_resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller bundle."""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = sys._MEIPASS
    else:
        # Running as script - go up from src/ui/services to project root
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return os.path.join(base_path, relative_path)


from src.db.repositories.user_repository import UserRepository
from src.db.services.storage_service import StorageService
from src.excel.excel_populator import ExcelPopulator, generate_output_filename

logger = logging.getLogger("insurance_claim_processor")


class ExcelExportService:
    """Handles Excel generation from database documents using template."""
    
    def __init__(self):
        """Initialize Excel export service."""
        # Define paths to template and mappings (use get_resource_path for PyInstaller compatibility)
        self.template_path = get_resource_path("src/excel/template.xlsx")
        self.canonical_mapping_path = get_resource_path("src/excel/canonical_mapping.json")
        self.excel_mapping_path = get_resource_path("src/excel/excel_mapping_particulars.json")
        self.canonical_mapping_assessment_path = get_resource_path("src/excel/canonical_mapping_assessment.json")
        self.excel_mapping_assessment_path = get_resource_path("src/excel/excel_mapping_assessment.json")

        # Initialize storage service for uploading Excel to cloud
        self.storage_service = StorageService()
    
    def export_to_excel(
        self,
        user_id: str,
        output_path: str,
        document_repo: DocumentRepository,
        user_repo: UserRepository,
        claim_id: Optional[str] = None
    ) -> Tuple[int, Optional[Dict[str, Any]]]:
        """
        Export documents to Excel file using template population.
        Also saves Excel to cloud storage and increments FSR count.

        Args:
            user_id: User identifier
            output_path: Path where Excel file should be saved
            document_repo: Document repository instance
            user_repo: User repository instance
            claim_id: Optional claim ID to filter documents (if None, uses current session documents)

        Returns:
            Tuple of (number of documents exported, excel_cloud_data dict)

        Raises:
            ValueError: If no documents found
            Exception: If generation fails
        """
        # Get documents from repository
        if claim_id:
            # Filter by specific claim_id
            logger.info(f"Retrieving documents for claim_id: {claim_id}")
            documents = document_repo.find_by_claim_id(claim_id)
        else:
            # Get recent documents from current session (last 20 documents)
            logger.info(f"No claim_id provided, retrieving recent documents for current session")
            documents = document_repo.find_by_user_id(user_id, skip=0, limit=20)
        
        if not documents:
            logger.warning("No data available for Excel generation")
            raise ValueError("No documents found for this user")
        
        logger.info(f"Retrieved {len(documents)} documents from database")
        
        # Merge structured_data from all documents
        merged_data = self._merge_documents_data(documents)
        
        if not merged_data:
            logger.warning("No structured data available for Excel generation")
            raise ValueError("No extracted data found in documents")
        
        # Initialize Excel populator
        populator = ExcelPopulator(
            template_path=self.template_path,
            canonical_mapping_path=self.canonical_mapping_path,
            excel_mapping_path=self.excel_mapping_path,
            sheet_name="Particulars",
            canonical_mapping_assessment_path=self.canonical_mapping_assessment_path,
            excel_mapping_assessment_path=self.excel_mapping_assessment_path
        )
        
        # Populate Particulars sheet from template
        logger.info(f"Populating Particulars sheet: {output_path}")
        success, stats = populator.populate(merged_data, output_path)
        
        if not success:
            raise Exception("Failed to populate Particulars sheet")
        
        logger.info(f"Particulars sheet populated successfully")
        logger.info(f"Particulars stats: {stats}")
        
        # Populate Assessment sheet (if final invoice data exists in claim_summary)
        gst_summary = None
        if "claim_summary" in merged_data:
            logger.info(f"Populating Assessment sheet: {output_path}")
            success_assessment, stats_assessment = populator.populate_assessment_sheet(
                merged_data, output_path
            )

            if not success_assessment:
                logger.warning("Failed to populate Assessment sheet, but Particulars sheet is complete")
            else:
                logger.info(f"Assessment sheet populated successfully")
                logger.info(f"Assessment stats: {stats_assessment}")
                # Capture GST summary from stats
                gst_summary = stats_assessment.get("gst_summary")
        else:
            logger.warning("No invoice data found - Assessment sheet will remain empty")

        logger.info(f"Excel file generated successfully: {output_path}")

        # Upload Excel to Cloudinary and save metadata to database
        document_ids = [str(doc.id) for doc in documents]
        filename = os.path.basename(output_path)

        logger.info(f"Uploading Excel to cloud storage: {filename}")
        excel_cloud_data = self.storage_service.upload_excel(
            file_path=output_path,
            user_id=user_id,
            document_ids=document_ids
        )

        if excel_cloud_data:
            logger.info(f"✓ Excel uploaded to cloud: {excel_cloud_data['excel_id']}")
            logger.info(f"✓ Excel URL: {excel_cloud_data['blob_url']}")

            # Update the excel record with GST summary and claim_id
            from src.db.repositories.excel_repository import ExcelRepository
            excel_repo = ExcelRepository()

            # Update with GST summary and claim_id
            update_data = {}
            if gst_summary:
                update_data["gst_summary"] = gst_summary
            if claim_id:
                update_data["claim_id"] = claim_id
            if filename:
                update_data["filename"] = filename

            if update_data:
                excel_repo.update_by_id(excel_cloud_data['excel_id'], update_data)
                logger.info(f"✓ Excel metadata updated with GST summary and claim_id")

            # Increment FSR count for user
            user_repo.increment_fsr_count(user_id, count=1)
            logger.info(f"✓ FSR count incremented for user: {user_id}")

            # Add cloud data to return value
            excel_cloud_data["gst_summary"] = gst_summary
            excel_cloud_data["claim_id"] = claim_id
        else:
            logger.error("Failed to upload Excel to cloud storage")

        return len(documents), excel_cloud_data
    
    def _merge_documents_data(self, documents: List) -> Dict[str, Any]:
        """
        Merge structured_data from all documents into a single data structure.
        
        Strategy:
        - Merge data preserving nested structure (policy_details, rc_details, etc.)
        - For arrays (like invoices), collect all items
        - Later documents override earlier ones for same fields
        - Match estimate costs to final invoice parts
        
        Args:
            documents: List of document models
            
        Returns:
            Merged dictionary with all extracted data
        """
        merged_data = {}
        
        for doc in documents:
            if not doc.structured_data:
                continue
            
            data = doc.structured_data
            
            # Skip metadata section if present
            if "metadata" in data:
                data = {k: v for k, v in data.items() if k != "metadata"}
            
            # Log what we're about to merge
            logger.debug(f"Merging document with keys: {list(data.keys())}")
            
            # Merge each top-level key intelligently
            for key, value in data.items():
                if key not in merged_data:
                    # First occurrence - just add it
                    merged_data[key] = value
                    logger.debug(f"  Added new key '{key}' (type: {type(value).__name__})")
                elif isinstance(value, dict) and isinstance(merged_data[key], dict):
                    # Both are dicts - merge nested values
                    logger.debug(f"  Merging dict '{key}' - before keys: {list(merged_data[key].keys())[:5]}")
                    merged_data[key].update(value)
                    logger.debug(f"  Merging dict '{key}' - after keys: {list(merged_data[key].keys())[:5]}")
                elif isinstance(value, list):
                    # Lists - append items (for invoice arrays, etc.)
                    if not isinstance(merged_data[key], list):
                        merged_data[key] = [merged_data[key]]
                    merged_data[key].extend(value)
                    logger.debug(f"  Extended list '{key}' - now has {len(merged_data[key])} items")
                else:
                    # Scalar value - override with latest
                    merged_data[key] = value
                    logger.debug(f"  Overrode scalar '{key}' with: {value}")
        
        # Merge final_invoice_details into claim_summary
        self._merge_final_invoice_into_claim_summary(merged_data)

        # Match estimate costs to final invoice parts
        self._match_estimate_to_final_parts(merged_data)

        logger.info(f"Merged data from {len(documents)} documents into structure with {len(merged_data)} top-level keys")
        logger.debug(f"Merged data keys: {list(merged_data.keys())}")
        
        # Log sample of data for debugging
        if "rc_details" in merged_data:
            logger.debug(f"RC details fields: {list(merged_data['rc_details'].keys())[:5]}...")
        if "policy_details" in merged_data:
            logger.debug(f"Policy details fields: {list(merged_data['policy_details'].keys())[:5]}...")
        
        return merged_data
    
    def _merge_final_invoice_into_claim_summary(self, merged_data: Dict[str, Any]):
        """
        Merge final_invoice_details parts into claim_summary.
        
        The final invoice document is extracted separately but needs to be combined
        with claim_summary for the Assessment sheet.
        
        Args:
            merged_data: Merged data dictionary (modified in-place)
        """
        logger.info("\n" + "="*80)
        logger.info("[MERGE DEBUG] Starting merge of final_invoice_details into claim_summary")
        logger.info(f"[MERGE DEBUG] Available keys in merged_data: {list(merged_data.keys())}")
        logger.info("="*80 + "\n")
        
        final_invoice_details = merged_data.get('final_invoice_details', {})
        
        if final_invoice_details:
            logger.info(f"[MERGE DEBUG] final_invoice_details keys: {list(final_invoice_details.keys())}")
            if 'parts_list' in final_invoice_details:
                logger.info(f"[MERGE DEBUG] final_invoice_details has {len(final_invoice_details['parts_list'])} parts")
                if final_invoice_details['parts_list']:
                    first_part = final_invoice_details['parts_list'][0]
                    logger.info(f"[MERGE DEBUG] First part fields: {list(first_part.keys())}")
        
        if not final_invoice_details:
            logger.warning("⚠️  No final_invoice_details found, nothing to merge into claim_summary")
            logger.warning("⚠️  This means FINAL_INVOICE document was not processed or incorrectly categorized")
            return
        
        # Ensure claim_summary exists
        if 'claim_summary' not in merged_data:
            merged_data['claim_summary'] = {}
        
        claim_summary = merged_data['claim_summary']
        
        # Merge invoice metadata
        invoice_fields = ['invoice_number', 'invoice_date', 'vendor_name', 'vehicle_registration_number']
        for field in invoice_fields:
            if field in final_invoice_details and final_invoice_details[field]:
                claim_summary[field] = final_invoice_details[field]
                logger.debug(f"Added {field} to claim_summary: {final_invoice_details[field]}")
        
        # Merge parts_list - final invoice parts go to claim_summary
        if 'parts_list' in final_invoice_details and final_invoice_details['parts_list']:
            claim_summary['parts_list'] = final_invoice_details['parts_list']
            logger.info(f"✓ Merged {len(final_invoice_details['parts_list'])} parts from final_invoice_details to claim_summary")
        
        # Merge labour_charges_list
        if 'labour_charges_list' in final_invoice_details and final_invoice_details['labour_charges_list']:
            claim_summary['labour_charges_list'] = final_invoice_details['labour_charges_list']
            logger.info(f"✓ Merged {len(final_invoice_details['labour_charges_list'])} labour charges from final_invoice_details to claim_summary")
        
        # Remove final_invoice_details as it's now merged
        if 'final_invoice_details' in merged_data:
            del merged_data['final_invoice_details']
            logger.debug("Removed final_invoice_details after merging")
    
    def _match_estimate_to_final_parts(self, merged_data: Dict[str, Any]):
        """
        Match final invoice assessed costs to estimate parts (REVERSED LOGIC).

        New structure (PRIMARY: ESTIMATE):
        - invoice_details: Contains ESTIMATE data (PRIMARY) - will be used for Excel
        - claim_summary: Contains FINAL INVOICE data (for matching assessed amounts)

        This function:
        1. Reads estimate parts from invoice_details (PRIMARY source)
        2. Reads final invoice from claim_summary (for assessed amounts)
        3. Matches them using 'matched_final_bill_part_description'
        4. Adds 'assessed_amount', 'part_material', 'quantity' fields to ESTIMATE parts
        5. Adds unmatched FINAL_INVOICE parts to estimate list (with estimated_cost = 0)

        Args:
            merged_data: Merged data dictionary (modified in-place)
        """
        # Get estimate data (from ESTIMATE_BILL document) - PRIMARY
        invoice_details = merged_data.get('invoice_details', {})
        estimate_parts = invoice_details.get('parts_list', [])
        estimate_labour = invoice_details.get('labour_charges_list', [])

        # Get final invoice data (from FINAL_INVOICE document) - for assessed amounts
        claim_summary = merged_data.get('claim_summary', {})
        final_parts = claim_summary.get('parts_list', [])
        final_labour = claim_summary.get('labour_charges_list', [])

        if not final_parts and not final_labour:
            logger.warning("No final invoice data found in claim_summary")
            # If no final invoice, keep estimate parts as-is with assessed_amount = 0
            for est_part in estimate_parts:
                est_part['assessed_amount'] = 0
                est_part['part_material'] = "NA"
                est_part['quantity'] = 1
            for est_labour in estimate_labour:
                est_labour['assessed_amount'] = 0
            return

        # Match spare parts
        if final_parts:
            logger.info(f"Matching {len(final_parts)} final invoice parts to {len(estimate_parts)} estimate parts (ESTIMATE PRIMARY)")

            # Create mapping: final_part_description -> final_part_data
            final_parts_map = {}
            for final_part in final_parts:
                description = final_part.get('description', '')
                if description and description != "NA":
                    final_parts_map[description] = final_part
                    logger.debug(f"Final invoice part: '{description}' -> assessed_amount={final_part.get('assessed_amount', 0)}")

            # Track which final parts were matched
            matched_final_parts = set()

            # Add assessed amounts to estimate parts
            matches_found = 0
            for est_part in estimate_parts:
                matched_desc = est_part.get('matched_final_bill_part_description')

                # Look up final invoice part by description
                if matched_desc and matched_desc != "NA" and matched_desc in final_parts_map:
                    final_part = final_parts_map[matched_desc]
                    est_part['assessed_amount'] = final_part.get('assessed_amount', 0)
                    est_part['part_material'] = final_part.get('part_material', 'NA')
                    est_part['quantity'] = final_part.get('quantity', 1)
                    est_part['final_invoice_serial_no'] = final_part.get('serial_no', 'NA')  # ⭐ ADD SERIAL NUMBER
                    matched_final_parts.add(matched_desc)
                    matches_found += 1
                    logger.debug(f"✓ Matched estimate '{est_part.get('description')}' to final '{matched_desc}' (serial: {est_part['final_invoice_serial_no']}): assessed_amount = {est_part['assessed_amount']}")
                else:
                    # No match found in final invoice, set to 0
                    est_part['assessed_amount'] = 0
                    est_part['part_material'] = 'NA'
                    est_part['quantity'] = 1
                    est_part['final_invoice_serial_no'] = 'NA'  # ⭐ NO SERIAL NUMBER IF NO MATCH
                    logger.debug(f"✗ No final invoice match for estimate part '{est_part.get('description')}', setting assessed_amount = 0")

            logger.info(f"✓ Matched {matches_found}/{len(estimate_parts)} estimate parts with final invoice assessed amounts")

            # Add unmatched FINAL_INVOICE parts (parts that exist in final invoice but NOT in estimate)
            unmatched_final_parts = [
                final_part for final_part in final_parts
                if final_part.get('description') not in matched_final_parts
            ]

            if unmatched_final_parts:
                logger.info(f"Adding {len(unmatched_final_parts)} unmatched final invoice parts to estimate list")
                for final_part in unmatched_final_parts:
                    # Create estimate entry with estimated_cost = 0
                    estimate_entry = {
                        'description': final_part.get('description'),
                        'price': 0,  # No estimate for this part
                        'matched_final_bill_part_description': final_part.get('description'),
                        'assessed_amount': final_part.get('assessed_amount', 0),
                        'part_material': final_part.get('part_material', 'NA'),
                        'quantity': final_part.get('quantity', 1),
                        'final_invoice_serial_no': final_part.get('serial_no', 'NA')  # ⭐ ADD SERIAL NUMBER
                    }
                    estimate_parts.append(estimate_entry)
                    logger.debug(f"Added unmatched final part: '{final_part.get('description')}' (serial: {final_part.get('serial_no')}) with assessed_amount={final_part.get('assessed_amount', 0)}")

        # Match labour charges
        if final_labour:
            logger.info(f"Matching {len(final_labour)} final labour charges to {len(estimate_labour)} estimate labour charges (ESTIMATE PRIMARY)")

            # Create mapping: labour_description -> final_labour_data
            final_labour_map = {}
            for final_labour_item in final_labour:
                description = final_labour_item.get('description', '')
                if description and description != "NA":
                    final_labour_map[description] = final_labour_item
                    logger.debug(f"Final labour: '{description}' -> assessed_amount={final_labour_item.get('assessed_amount', 0)}")

            # Track which final labour charges were matched
            matched_final_labour = set()

            # Add assessed amounts to estimate labour
            labour_matches_found = 0
            for est_labour_item in estimate_labour:
                # Check both possible field names for backwards compatibility
                matched_desc = est_labour_item.get('matched_final_bill_labour_description') or \
                               est_labour_item.get('matched_final_bill_part_description')

                # Look up final labour by description
                if matched_desc and matched_desc != "NA" and matched_desc in final_labour_map:
                    final_labour_item = final_labour_map[matched_desc]
                    est_labour_item['assessed_amount'] = final_labour_item.get('assessed_amount', 0)
                    est_labour_item['final_invoice_serial_no'] = final_labour_item.get('serial_no', 'NA')  # ⭐ ADD SERIAL NUMBER
                    matched_final_labour.add(matched_desc)
                    labour_matches_found += 1
                    logger.debug(f"✓ Matched estimate labour '{est_labour_item.get('description')}' to final '{matched_desc}' (serial: {est_labour_item['final_invoice_serial_no']}): assessed_amount = {est_labour_item['assessed_amount']}")
                else:
                    # No match found, set to 0
                    est_labour_item['assessed_amount'] = 0
                    est_labour_item['final_invoice_serial_no'] = 'NA'  # ⭐ NO SERIAL NUMBER IF NO MATCH
                    logger.debug(f"✗ No final invoice match for estimate labour '{est_labour_item.get('description')}', setting assessed_amount = 0")

            logger.info(f"✓ Matched {labour_matches_found}/{len(estimate_labour)} estimate labour charges with final invoice assessed amounts")

            # Add unmatched FINAL_INVOICE labour charges
            unmatched_final_labour = [
                final_labour_item for final_labour_item in final_labour
                if final_labour_item.get('description') not in matched_final_labour
            ]

            if unmatched_final_labour:
                logger.info(f"Adding {len(unmatched_final_labour)} unmatched final labour charges to estimate list")
                for final_labour_item in unmatched_final_labour:
                    # Create estimate entry with estimated_cost = 0
                    estimate_entry = {
                        'description': final_labour_item.get('description'),
                        'price': 0,  # No estimate for this labour
                        'matched_final_bill_labour_description': final_labour_item.get('description'),
                        'assessed_amount': final_labour_item.get('assessed_amount', 0),
                        'final_invoice_serial_no': final_labour_item.get('serial_no', 'NA')  # ⭐ ADD SERIAL NUMBER
                    }
                    estimate_labour.append(estimate_entry)
                    logger.debug(f"Added unmatched final labour: '{final_labour_item.get('description')}' (serial: {final_labour_item.get('serial_no')}) with assessed_amount={final_labour_item.get('assessed_amount', 0)}")
    
