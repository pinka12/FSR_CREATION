"""
End-to-End Test: Full Excel Generation (Particulars + Assessment)
Real flow: Upload docs → LLM extraction → Save to DB → Fetch from DB → Generate Excel
"""

import os
import asyncio
import logging
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from src.agents.agent_invoker import extract_all_documents
from src.db.repositories.document_repository import DocumentRepository
from src.db.repositories.user_repository import UserRepository
from src.db.connection import MongoDBConnection
from src.ui.services.document_persistence_service import DocumentPersistenceService
from src.ui.services.excel_export_service import ExcelExportService

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


async def process_and_save_documents(documents, user_id, openai_api_key, document_repo):
    """
    Process documents with LLM and save to database.
    Simulates: DocumentProcessingService + DocumentPersistenceService
    """
    logger.info("\nStep 2: Running LLM extraction...")
    
    # Run LLM extraction in parallel
    results = await extract_all_documents(documents, openai_api_key)
    
    # Save to database
    persistence_service = DocumentPersistenceService()
    saved_count = 0
    
    logger.info("\nStep 3: Saving extracted data to MongoDB...")
    for doc_info, extraction_result in zip(documents, results):
        try:
            saved_doc = persistence_service.save_document(
                doc_info=doc_info,
                extraction_result=extraction_result,
                user_id=user_id,
                document_repo=document_repo
            )
            if saved_doc:
                saved_count += 1
                category = doc_info['category']
                filename = doc_info['filename']
                logger.info(f"  ✓ Saved [{category}]: {filename}")
        except Exception as e:
            logger.error(f"  ✗ Failed to save {doc_info['filename']}: {str(e)}")
    
    logger.info(f"\n  Total saved: {saved_count}/{len(documents)}")
    return saved_count


def test_full_excel_generation():
    """
    Test complete Excel generation with REAL flow:
    1. Upload sample documents
    2. Run LLM extraction
    3. Save to MongoDB
    4. Fetch from MongoDB
    5. Generate Excel with both sheets
    """
    
    logger.info("\n" + "="*80)
    logger.info("END-TO-END TEST: FULL EXCEL GENERATION (REAL FLOW)")
    logger.info("="*80)
    
    # Get API key
    openai_api_key = os.getenv('OPENAI_API_KEY')
    if not openai_api_key:
        logger.error("✗ OPENAI_API_KEY not found in environment")
        return False
    
    # Output
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"output/test_e2e_excel_{timestamp}.xlsx"
    test_user_id = None
    
    try:
        # Initialize DB connection
        logger.info("\nStep 1: Initializing MongoDB and creating test user...")
        db_conn = MongoDBConnection.get_instance()
        document_repo = DocumentRepository()
        user_repo = UserRepository()
        logger.info(f"  ✓ Connected to MongoDB")
        
        # Create test user
        test_user_email = f"test_e2e_{timestamp}@test.com"
        test_user = user_repo.create_user(
            email=test_user_email,
            password="test_password_123"
        )
        
        if not test_user:
            logger.error("✗ Failed to create test user")
            return False
        
        test_user_id = str(test_user.id)
        logger.info(f"  ✓ Created test user: {test_user_email} (ID: {test_user_id})")
        
        # Prepare sample documents for processing
        sample_documents = [
            {
                'file_path': 'sample_document/sample_document/RC (1).jpeg',
                'category': 'RC',
                'document_id': 'test_doc_1_rc',
                'filename': 'RC (1).jpeg',
                'claim_id': f'TEST_CLAIM_{timestamp}',
                'user_id': test_user_id,
                'file_count': 1
            },
            {
                'file_path': 'sample_document/sample_document/POLICY.pdf',
                'category': 'POLICY',
                'document_id': 'test_doc_2_policy',
                'filename': 'POLICY.pdf',
                'claim_id': f'TEST_CLAIM_{timestamp}',
                'user_id': test_user_id,
                'file_count': 1
            },
            {
                'file_path': 'sample_document/sample_document/CLAIM FORM (1).jpeg',
                'category': 'CLAIM_FORM',
                'document_id': 'test_doc_3_claim',
                'filename': 'CLAIM FORM (1).jpeg',
                'claim_id': f'TEST_CLAIM_{timestamp}',
                'user_id': test_user_id,
                'file_count': 1
            },
            {
                'file_path': 'sample_document/sample_document/FINAL INVOICE.pdf',
                'category': 'FINAL_INVOICE',
                'document_id': 'test_doc_4_invoice',
                'filename': 'FINAL INVOICE.pdf',
                'claim_id': f'TEST_CLAIM_{timestamp}',
                'user_id': test_user_id,
                'file_count': 1
            }
        ]
        
        # Verify files exist
        for doc in sample_documents:
            if not os.path.exists(doc['file_path']):
                logger.error(f"✗ Sample file not found: {doc['file_path']}")
                return False
        
        logger.info(f"  ✓ Prepared {len(sample_documents)} documents for processing")
        for doc in sample_documents:
            logger.info(f"    - [{doc['category']}] {doc['filename']}")
        
        # Process documents and save to DB
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        saved_count = loop.run_until_complete(
            process_and_save_documents(sample_documents, test_user_id, openai_api_key, document_repo)
        )
        loop.close()
        
        if saved_count == 0:
            logger.error("✗ No documents were saved to database")
            return False
        
        # Step 4: Generate Excel (fetch from DB)
        logger.info("\nStep 4: Generating Excel from database...")
        export_service = ExcelExportService()
        record_count = export_service.export_to_excel(
            user_id=test_user_id,
            output_path=output_path,
            document_repo=document_repo
        )
        
        logger.info(f"  ✓ Excel generated with {record_count} record(s)")
        
        # Verification
        logger.info("\n" + "="*80)
        logger.info("✓ END-TO-END TEST SUCCESSFUL")
        logger.info("="*80)
        logger.info(f"\nTest Summary:")
        logger.info(f"  • User ID: {test_user_id}")
        logger.info(f"  • Documents processed: {saved_count}")
        logger.info(f"  • Excel file: {output_path}")
        
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            logger.info(f"  • File size: {file_size:,} bytes")
            logger.info(f"\n✓ Excel file successfully created with both sheets!")
        else:
            logger.error(f"  ✗ File not found: {output_path}")
            return False
        
        # Cleanup (optional - comment out to keep test data)
        logger.info(f"\nCleanup: Deleting test data from DB...")
        delete_count = document_repo.delete_by_user_id(test_user_id)
        logger.info(f"  ✓ Deleted {delete_count} test documents")
        
        # Delete test user
        if test_user_id:
            user_repo.hard_delete_by_id(test_user_id)
            logger.info(f"  ✓ Deleted test user")
        
        return True
    
    except Exception as e:
        logger.error(f"\n✗ TEST FAILED: {str(e)}", exc_info=True)
        
        # Cleanup on error
        try:
            if 'document_repo' in locals() and test_user_id:
                document_repo.delete_by_user_id(test_user_id)
                logger.info(f"  ✓ Cleaned up test documents")
            if 'user_repo' in locals() and test_user_id:
                user_repo.hard_delete_by_id(test_user_id)
                logger.info(f"  ✓ Cleaned up test user")
        except:
            pass
        
        return False


if __name__ == "__main__":
    success = test_full_excel_generation()
    exit(0 if success else 1)
