from typing import Dict, Any, List
from .engine import DuckDBEngine
import logging

logger = logging.getLogger(__name__)

class DataLoader:
    """
    Loads data from various sources into DuckDB for processing
    """

    def __init__(self, engine: DuckDBEngine):
        self.engine = engine

    async def load_csv_leads(self, project_id: str, csv_file_path: str) -> Dict[str, Any]:
        """Load leads from CSV file into DuckDB"""
        try:
            logger.info(f"Loading CSV leads for project {project_id}")

            # Read CSV into DuckDB
            query = f"""
                INSERT INTO enrichment.raw_leads
                SELECT
                    gen_random_uuid() as lead_id,
                    '{project_id}' as project_id,
                    email,
                    first_name,
                    last_name,
                    company,
                    title,
                    NOW() as created_at
                FROM read_csv_auto('{csv_file_path}')
            """

            self.engine.execute_query(query)

            # Count loaded records
            count_query = """
                SELECT COUNT(*) as count
                FROM enrichment.raw_leads
                WHERE project_id = ?
            """
            result = self.engine.execute_query(count_query, [project_id])
            count = result[0]["count"]

            logger.info(f"Loaded {count} leads for project {project_id}")
            return {"project_id": project_id, "leads_loaded": count}

        except Exception as e:
            logger.error(f"Error loading CSV leads: {str(e)}")
            raise

    async def load_enrichment_sources(self) -> None:
        """Load external enrichment data sources"""
        try:
            logger.info("Loading enrichment data sources")

            # Create company data table
            self.engine.execute_query("""
                CREATE TABLE IF NOT EXISTS enrichment.company_data (
                    domain VARCHAR PRIMARY KEY,
                    company_size VARCHAR,
                    industry VARCHAR,
                    revenue_range VARCHAR,
                    technology_stack VARCHAR,
                    founded_year INTEGER,
                    headquarters VARCHAR
                )
            """)

            # Create email validation table
            self.engine.execute_query("""
                CREATE TABLE IF NOT EXISTS enrichment.email_validation (
                    email VARCHAR PRIMARY KEY,
                    is_valid BOOLEAN,
                    deliverability_score FLOAT,
                    risk_level VARCHAR,
                    domain_reputation VARCHAR
                )
            """)

            # Load sample company data
            await self._load_sample_company_data()

            # Load sample email validation data
            await self._load_sample_email_validation_data()

            logger.info("Enrichment sources loaded")

        except Exception as e:
            logger.error(f"Error loading enrichment sources: {str(e)}")
            raise

    async def _load_sample_company_data(self):
        """Load sample company data for testing"""
        sample_companies = [
            ("gmail.com", "Enterprise", "Technology", "$1B+", "Email, Cloud", 1996, "Mountain View, CA"),
            ("microsoft.com", "Enterprise", "Technology", "$1B+", "Cloud, Software", 1975, "Redmond, WA"),
            ("apple.com", "Enterprise", "Technology", "$1B+", "Hardware, Software", 1976, "Cupertino, CA"),
            ("amazon.com", "Enterprise", "Technology", "$1B+", "Cloud, E-commerce", 1994, "Seattle, WA"),
            ("salesforce.com", "Enterprise", "Technology", "$1B+", "CRM, Cloud", 1999, "San Francisco, CA"),
            ("hubspot.com", "Large", "Technology", "$100M-1B", "Marketing, CRM", 2006, "Cambridge, MA"),
            ("stripe.com", "Large", "Technology", "$100M-1B", "Payments, Fintech", 2010, "San Francisco, CA"),
            ("shopify.com", "Large", "Technology", "$100M-1B", "E-commerce, SaaS", 2006, "Ottawa, Canada"),
            ("slack.com", "Large", "Technology", "$100M-1B", "Communication, SaaS", 2009, "San Francisco, CA"),
            ("zoom.us", "Large", "Technology", "$100M-1B", "Communication, Video", 2011, "San Jose, CA"),
            ("startup.com", "Small", "Technology", "$1M-10M", "SaaS, B2B", 2020, "Austin, TX"),
            ("consulting.co", "Medium", "Consulting", "$10M-100M", "Business Services", 2010, "New York, NY"),
            ("agency.io", "Small", "Marketing", "$1M-10M", "Digital Marketing", 2018, "Los Angeles, CA"),
            ("law-firm.com", "Medium", "Legal", "$10M-100M", "Legal Services", 2000, "Chicago, IL"),
            ("hospital.org", "Large", "Healthcare", "$100M-1B", "Healthcare, Medical", 1950, "Boston, MA")
        ]

        for company in sample_companies:
            self.engine.execute_query("""
                INSERT OR REPLACE INTO enrichment.company_data
                (domain, company_size, industry, revenue_range, technology_stack, founded_year, headquarters)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, company)

        logger.info(f"Loaded {len(sample_companies)} sample companies")

    async def _load_sample_email_validation_data(self):
        """Load sample email validation data for testing"""
        # This would typically come from an email validation service
        sample_validations = [
            ("john@gmail.com", True, 0.95, "low", "excellent"),
            ("jane@microsoft.com", True, 0.98, "low", "excellent"),
            ("bob@startup.com", True, 0.88, "medium", "good"),
            ("alice@consulting.co", True, 0.92, "low", "good"),
            ("invalid@fakeemail123.com", False, 0.15, "high", "poor"),
            ("test@tempmail.com", False, 0.30, "high", "poor"),
            ("sales@hubspot.com", True, 0.99, "low", "excellent"),
            ("support@stripe.com", True, 0.97, "low", "excellent"),
            ("info@agency.io", True, 0.85, "medium", "good"),
            ("contact@law-firm.com", True, 0.90, "low", "good")
        ]

        for validation in sample_validations:
            self.engine.execute_query("""
                INSERT OR REPLACE INTO enrichment.email_validation
                (email, is_valid, deliverability_score, risk_level, domain_reputation)
                VALUES (?, ?, ?, ?, ?)
            """, validation)