import httpx
import logging
from pathlib import Path
from typing import Optional, Dict
from urllib.parse import quote

logger = logging.getLogger(__name__)


class PrintError(Exception):
    """Custom exception for print operations"""
    pass


class OctoPrintConnector:
    """Connector for OctoPrint API"""

    def __init__(self, base_url: str, api_key: str, default_destination: str = "local"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_destination = default_destination
        self.client = httpx.Client(timeout=30.0)

    def test_connection(self) -> bool:
        """Test connection to OctoPrint"""
        try:
            response = self.client.get(
                f"{self.base_url}/api/version",
                headers={"X-Api-Key": self.api_key}
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"OctoPrint connection test failed: {e}")
            return False

    def upload_and_print(
        self,
        file_path: Path,
        filename: str,
        start_print: bool = False
    ) -> Dict[str, any]:
        """
        Upload a gcode file to OctoPrint and optionally start printing

        Args:
            file_path: Path to gcode file
            filename: Name to use in OctoPrint
            start_print: Whether to start printing immediately

        Returns:
            Response data from OctoPrint
        """
        try:
            logger.info(f"Uploading {filename} to OctoPrint (start={start_print})")

            with open(file_path, "rb") as f:
                files = {"file": (filename, f, "application/octet-stream")}

                # Build URL with parameters
                params = {
                    "select": "true"
                }
                if start_print:
                    params["print"] = "true"

                response = self.client.post(
                    f"{self.base_url}/api/files/{self.default_destination}",
                    headers={"X-Api-Key": self.api_key},
                    files=files,
                    params=params
                )

            if response.status_code not in [200, 201]:
                raise PrintError(f"OctoPrint upload failed: {response.status_code} {response.text}")

            result = response.json()
            logger.info(f"Successfully uploaded to OctoPrint: {result}")

            return result

        except Exception as e:
            logger.error(f"OctoPrint upload failed: {e}")
            raise PrintError(f"Failed to upload to OctoPrint: {e}")

    def get_job_status(self) -> Dict[str, any]:
        """Get current job status from OctoPrint"""
        try:
            response = self.client.get(
                f"{self.base_url}/api/job",
                headers={"X-Api-Key": self.api_key}
            )

            if response.status_code != 200:
                raise PrintError(f"Failed to get job status: {response.status_code}")

            return response.json()

        except Exception as e:
            logger.error(f"Failed to get OctoPrint job status: {e}")
            raise PrintError(f"Failed to get job status: {e}")

    def close(self):
        """Close HTTP client"""
        self.client.close()


class BambuConnectLauncher:
    """Launcher for Bambu Connect (URL scheme based)"""

    def __init__(self, url_template: str = "bambuconnect://import?file={file_url}"):
        """
        Initialize Bambu Connect launcher

        Args:
            url_template: URL scheme template with {file_url} placeholder
        """
        self.url_template = url_template

    def generate_launch_url(self, file_url: str) -> str:
        """
        Generate Bambu Connect launch URL

        Args:
            file_url: URL to the file to import (must be accessible to user's machine)

        Returns:
            Launch URL for Bambu Connect
        """
        # URL encode the file URL
        encoded_file_url = quote(file_url, safe="")

        # Replace placeholder in template
        launch_url = self.url_template.replace("{file_url}", encoded_file_url)

        logger.info(f"Generated Bambu Connect launch URL: {launch_url}")
        return launch_url

    @staticmethod
    def is_available() -> bool:
        """
        Check if Bambu Connect might be available
        (This is a best-effort check - can't know for sure without native code)
        """
        # In a real implementation, we might check for Bambu Connect installation
        # For MVP, we just return True and let the browser/OS handle it
        return True


class PrinterSettings:
    """Storage for printer settings"""

    def __init__(self):
        self._octoprint: Optional[Dict[str, str]] = None
        self._bambu_connect: Optional[Dict[str, str]] = None

    def set_octoprint(self, base_url: str, api_key: str, default_destination: str = "local"):
        """Set OctoPrint settings"""
        self._octoprint = {
            "base_url": base_url,
            "api_key": api_key,
            "default_destination": default_destination
        }

    def get_octoprint(self) -> Optional[OctoPrintConnector]:
        """Get OctoPrint connector if configured"""
        if not self._octoprint:
            return None

        return OctoPrintConnector(
            base_url=self._octoprint["base_url"],
            api_key=self._octoprint["api_key"],
            default_destination=self._octoprint.get("default_destination", "local")
        )

    def set_bambu_connect(self, url_template: str = "bambuconnect://import?file={file_url}"):
        """Set Bambu Connect settings"""
        self._bambu_connect = {
            "url_template": url_template
        }

    def get_bambu_connect(self) -> Optional[BambuConnectLauncher]:
        """Get Bambu Connect launcher if configured"""
        if not self._bambu_connect:
            return None

        return BambuConnectLauncher(
            url_template=self._bambu_connect.get("url_template", "bambuconnect://import?file={file_url}")
        )

    def is_octoprint_configured(self) -> bool:
        """Check if OctoPrint is configured"""
        return self._octoprint is not None

    def is_bambu_connect_configured(self) -> bool:
        """Check if Bambu Connect is configured"""
        return self._bambu_connect is not None


# Global printer settings instance
printer_settings = PrinterSettings()
