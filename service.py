import platform
import logging
import asyncio
from database import DatabaseManager
from engine import FeedEngine

logger = logging.getLogger(__name__)

class ServiceManager:
    def __init__(self):
        self.os_type = self._detect_os()
        self.db_manager = DatabaseManager()
        self.engine = FeedEngine(self.db_manager)

    def _detect_os(self) -> str:
        """Detect the operating system."""
        os_name = platform.system()
        logger.info(f"Detected OS: {os_name}")
        return os_name

    async def start_service(self):
        """Start the background service."""
        logger.info(f"Starting SentinelBrief Service on {self.os_type}...")
        try:
            await self.engine.run_loop()
        except asyncio.CancelledError:
            logger.info("Service cancelled.")
        finally:
            self.stop_service()

    def stop_service(self):
        """Stop the background service."""
        logger.info("Stopping SentinelBrief Service...")
        self.engine.stop()

    def purge_data(self):
        """Execute manual purge."""
        logger.info("Initiating manual purge...")
        # If the service is running in a separate process/thread, we might need IPC.
        # For this implementation, we assume the CLI calls this directly on the DB.
        # The running engine will pick up the empty DB state on next poll, 
        # but to be safe, we should probably stop the engine if it was running in *this* process.
        # Note: In a real daemon scenario, the CLI is a separate process efficiently.
        # So we just interact with the DB.
        
        self.db_manager.purge_all()
        logger.info("Purge complete.")

if __name__ == "__main__":
    # Test run
    service = ServiceManager()
    try:
        asyncio.run(service.start_service())
    except KeyboardInterrupt:
        service.stop_service()
