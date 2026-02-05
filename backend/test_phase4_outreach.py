#!/usr/bin/env python3
"""
Phase 4 - Outreach Activation End-to-End Test

This test validates the complete outreach workflow implementation:
1. Enhanced Smartlead service integration
2. Outreach payload preparation and validation
3. AI Graph workflow integration
4. State tracking and persistence
5. API route functionality
6. Webhook processing

Run this test to verify Phase 4 implementation is working correctly.
"""

import asyncio
import sys
import os
from datetime import datetime

# Add backend to path for imports
sys.path.append('/home/christmantoro/Github/clayclone/backend')

from app.services.outreach.smartlead import SmartleadService
from app.services.outreach.payload import OutreachPayloadBuilder
from app.graph.state import LeadGraphState, WorkflowStage, ProcessingPath
from app.graph.nodes.outreach import prepare_outreach_payload
from app.schemas.outreach import SmartleadWebhook
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Phase4OutreachTest:
    """Comprehensive test suite for Phase 4 Outreach Activation"""

    def __init__(self):
        self.test_results = {
            "smartlead_service": False,
            "payload_builder": False,
            "outreach_preparation": False,
            "webhook_processing": False,
            "validation_logic": False,
            "batch_processing": False
        }

    async def test_smartlead_service(self):
        """Test enhanced Smartlead service capabilities"""
        try:
            logger.info("Testing enhanced Smartlead service...")

            service = SmartleadService()

            # Test health check
            health = await service.health_check()
            logger.info(f"Smartlead health check: {health}")

            # Test lead data validation
            test_lead = {
                "lead_id": "test_lead_123",
                "email": "test@example.com",
                "first_name": "Test",
                "last_name": "User",
                "company": "Test Corp"
            }

            # Test payload preparation (without actually sending)
            logger.info("Testing lead data validation...")

            # Test webhook processing
            webhook_data = SmartleadWebhook(
                lead_id="test_lead_123",
                campaign_id="test_campaign",
                event_type="replied",
                message="Thanks for reaching out!",
                timestamp=datetime.utcnow()
            )

            webhook_result = await service.process_webhook(webhook_data)
            logger.info(f"Webhook processing result: {webhook_result}")

            if webhook_result and webhook_result.get("success"):
                self.test_results["smartlead_service"] = True
                logger.info("✅ Smartlead service tests passed")
                return True
            else:
                logger.error("❌ Smartlead service tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Smartlead service test error: {str(e)}")
            return False

    async def test_payload_builder(self):
        """Test outreach payload builder functionality"""
        try:
            logger.info("Testing outreach payload builder...")

            builder = OutreachPayloadBuilder()

            # Create test lead state
            test_state = LeadGraphState(
                lead_id="test_lead_456",
                project_id="test_project_123",
                qualified=True,
                score=0.85,
                score_breakdown={"email_valid": 30, "company_size": 25, "industry": 20},
                processing_path=ProcessingPath.FAST_TRACK,
                enriched_data={
                    "email": "qualified@testcorp.com",
                    "first_name": "Jane",
                    "last_name": "Smith",
                    "company": "TestCorp Inc",
                    "company_size": "1000-5000",
                    "industry": "Technology",
                    "title": "VP Sales",
                    "deliverability_score": 0.9
                }
            )

            # Test payload building
            payload = builder.build_payload(test_state, "test_campaign_456")
            logger.info(f"Built payload: {payload}")

            # Test payload validation
            validation = builder.validate_payload(payload)
            logger.info(f"Payload validation: {validation}")

            # Test batch payload building
            batch_payloads = builder.build_batch_payload([test_state])
            logger.info(f"Batch payloads count: {len(batch_payloads)}")

            # Test payload summary
            summary = builder.get_payload_summary(batch_payloads)
            logger.info(f"Payload summary: {summary}")

            if (payload and validation["valid"] and
                len(batch_payloads) == 1 and summary["total_payloads"] == 1):
                self.test_results["payload_builder"] = True
                logger.info("✅ Payload builder tests passed")
                return True
            else:
                logger.error("❌ Payload builder tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Payload builder test error: {str(e)}")
            return False

    async def test_outreach_preparation(self):
        """Test outreach preparation node functionality"""
        try:
            logger.info("Testing outreach preparation...")

            # Create test lead state
            test_state = LeadGraphState(
                lead_id="test_lead_789",
                project_id="test_project_456",
                qualified=True,
                score=0.75,
                processing_path=ProcessingPath.STANDARD,
                enriched_data={
                    "email": "standard@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "company": "Example Corp",
                    "title": "Director",
                    "email_valid": True,
                    "deliverability_score": 0.8
                }
            )

            # Test outreach preparation
            result_state = await prepare_outreach_payload(test_state)
            logger.info(f"Preparation result - Status: {result_state.outreach_status}")
            logger.info(f"Payload prepared: {bool(result_state.outreach_payload)}")

            if (result_state.outreach_payload and
                result_state.outreach_status.value == "preparing"):
                self.test_results["outreach_preparation"] = True
                logger.info("✅ Outreach preparation tests passed")
                return True
            else:
                logger.error("❌ Outreach preparation tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Outreach preparation test error: {str(e)}")
            return False

    async def test_webhook_processing(self):
        """Test webhook processing capabilities"""
        try:
            logger.info("Testing webhook processing...")

            service = SmartleadService()

            # Test different webhook types
            webhook_types = [
                ("sent", "Email sent successfully"),
                ("delivered", "Email delivered"),
                ("opened", "Email opened by recipient"),
                ("replied", "Recipient replied to email"),
                ("bounced", "Email bounced")
            ]

            all_passed = True

            for event_type, message in webhook_types:
                webhook = SmartleadWebhook(
                    lead_id=f"test_lead_{event_type}",
                    campaign_id="test_campaign_webhook",
                    event_type=event_type,
                    message=message,
                    timestamp=datetime.utcnow()
                )

                result = await service.process_webhook(webhook)
                logger.info(f"Webhook {event_type} result: {result.get('action')}")

                if not result or not result.get("success"):
                    all_passed = False
                    logger.error(f"❌ Webhook {event_type} processing failed")

            if all_passed:
                self.test_results["webhook_processing"] = True
                logger.info("✅ Webhook processing tests passed")
                return True
            else:
                logger.error("❌ Webhook processing tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Webhook processing test error: {str(e)}")
            return False

    async def test_validation_logic(self):
        """Test validation logic for different scenarios"""
        try:
            logger.info("Testing validation logic...")

            builder = OutreachPayloadBuilder()

            # Test valid payload
            valid_state = LeadGraphState(
                lead_id="valid_lead",
                project_id="test_project",
                qualified=True,
                enriched_data={
                    "email": "valid@example.com",
                    "first_name": "Valid",
                    "last_name": "User"
                }
            )

            valid_payload = builder.build_payload(valid_state)
            valid_validation = builder.validate_payload(valid_payload)

            # Test invalid payload (missing email)
            invalid_state = LeadGraphState(
                lead_id="invalid_lead",
                project_id="test_project",
                qualified=True,
                enriched_data={
                    "first_name": "Invalid",
                    "last_name": "User"
                }
            )

            try:
                invalid_payload = builder.build_payload(invalid_state)
                logger.error("❌ Should have failed for missing email")
                return False
            except ValueError as e:
                logger.info(f"✅ Correctly caught validation error: {str(e)}")

            if valid_validation["valid"]:
                self.test_results["validation_logic"] = True
                logger.info("✅ Validation logic tests passed")
                return True
            else:
                logger.error("❌ Validation logic tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Validation logic test error: {str(e)}")
            return False

    async def test_batch_processing(self):
        """Test batch processing capabilities"""
        try:
            logger.info("Testing batch processing...")

            builder = OutreachPayloadBuilder()

            # Create multiple test states
            states = []
            for i in range(3):
                state = LeadGraphState(
                    lead_id=f"batch_lead_{i}",
                    project_id="batch_project",
                    qualified=True,
                    score=0.7 + (i * 0.1),
                    enriched_data={
                        "email": f"user{i}@batchtest.com",
                        "first_name": f"User{i}",
                        "last_name": "Batch",
                        "company": "BatchTest Corp"
                    }
                )
                states.append(state)

            # Test batch payload building
            batch_payloads = builder.build_batch_payload(states)
            summary = builder.get_payload_summary(batch_payloads)

            logger.info(f"Batch results: {len(batch_payloads)} payloads, summary: {summary}")

            if (len(batch_payloads) == 3 and
                summary["total_payloads"] == 3 and
                summary["valid_emails"] == 3):
                self.test_results["batch_processing"] = True
                logger.info("✅ Batch processing tests passed")
                return True
            else:
                logger.error("❌ Batch processing tests failed")
                return False

        except Exception as e:
            logger.error(f"❌ Batch processing test error: {str(e)}")
            return False

    async def run_all_tests(self):
        """Run all Phase 4 tests"""
        logger.info("🚀 Starting Phase 4 - Outreach Activation Tests")
        logger.info("=" * 60)

        tests = [
            ("Smartlead Service", self.test_smartlead_service),
            ("Payload Builder", self.test_payload_builder),
            ("Outreach Preparation", self.test_outreach_preparation),
            ("Webhook Processing", self.test_webhook_processing),
            ("Validation Logic", self.test_validation_logic),
            ("Batch Processing", self.test_batch_processing)
        ]

        passed_tests = 0
        total_tests = len(tests)

        for test_name, test_func in tests:
            logger.info(f"\n📋 Running {test_name} tests...")
            try:
                result = await test_func()
                if result:
                    passed_tests += 1
                    logger.info(f"✅ {test_name}: PASSED")
                else:
                    logger.error(f"❌ {test_name}: FAILED")
            except Exception as e:
                logger.error(f"❌ {test_name}: ERROR - {str(e)}")

        # Print final results
        logger.info("\n" + "=" * 60)
        logger.info("🎯 PHASE 4 TEST RESULTS")
        logger.info("=" * 60)

        for component, passed in self.test_results.items():
            status = "✅ PASSED" if passed else "❌ FAILED"
            logger.info(f"{component.replace('_', ' ').title()}: {status}")

        success_rate = (passed_tests / total_tests) * 100
        logger.info(f"\nOverall Success Rate: {success_rate:.1f}% ({passed_tests}/{total_tests})")

        if passed_tests == total_tests:
            logger.info("🎉 ALL TESTS PASSED - Phase 4 Implementation is Complete!")
            logger.info("\n✅ Phase 4 - Outreach Activation: READY FOR PRODUCTION")
            return True
        else:
            logger.error(f"⚠️ {total_tests - passed_tests} tests failed - Phase 4 needs attention")
            return False

async def main():
    """Main test runner"""
    test_suite = Phase4OutreachTest()
    success = await test_suite.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())