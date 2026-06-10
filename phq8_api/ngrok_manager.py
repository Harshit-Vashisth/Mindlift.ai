"""
Ngrok tunnel manager with retry logic and monitoring
"""
import os
import time
import logging
import threading
from typing import Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class NgrokManager:
    """Manages ngrok tunnel with automatic reconnection"""
    
    def __init__(self, authtoken: Optional[str] = None, region: str = "us"):
        self.authtoken = authtoken or os.getenv("NGROK_AUTHTOKEN")
        self.region = region
        self.tunnel = None
        self.public_url = None
        self.ngrok_module = None
        self.monitor_thread = None
        self.is_running = False
        self.port = None
        
    def _import_ngrok(self):
        """Import ngrok module"""
        try:
            import pyngrok
            from pyngrok import ngrok
            self.ngrok_module = ngrok
            return True
        except ImportError:
            logger.warning("pyngrok not available. Install with: pip install pyngrok")
            return False
    
    def start(self, port: int, authtoken: Optional[str] = None, region: Optional[str] = None, max_retries: int = 3) -> Optional[str]:
        """
        Start ngrok tunnel with retry logic
        
        Args:
            port: Local port to tunnel
            authtoken: Optional ngrok authtoken (overrides instance token)
            region: Optional region (overrides instance region)
            max_retries: Maximum number of retry attempts
            
        Returns:
            Public URL if successful, None otherwise
        """
        if not self._import_ngrok():
            return None
        
        self.port = port
        
        # Use provided authtoken or instance token
        token = authtoken or self.authtoken
        if token:
            try:
                self.ngrok_module.set_auth_token(token)
                logger.info("✓ Ngrok authtoken configured")
            except Exception as e:
                logger.warning(f"Failed to set ngrok authtoken: {e}")
        
        # Use provided region or instance region
        tunnel_region = region or self.region
        
        # Try to create tunnel with retries
        for attempt in range(max_retries):
            try:
                logger.info(f"Creating ngrok tunnel (attempt {attempt + 1}/{max_retries})...")
                
                # Kill any existing tunnels on this port
                try:
                    self.ngrok_module.kill()
                except:
                    pass
                
                # Create new tunnel
                self.tunnel = self.ngrok_module.connect(
                    port,
                    region=tunnel_region
                )
                self.public_url = self.tunnel.public_url
                self.is_running = True
                
                logger.info(f"✅ Ngrok tunnel created: {self.public_url}")
                
                # Start monitoring thread
                self._start_monitoring()
                
                return self.public_url
                
            except Exception as e:
                logger.warning(f"Failed to create ngrok tunnel (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)  # Wait before retry
                else:
                    logger.error("Failed to create ngrok tunnel after all retries")
                    return None
        
        return None
    
    def _start_monitoring(self):
        """Start background thread to monitor tunnel health"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            return
        
        self.monitor_thread = threading.Thread(
            target=self._monitor_tunnel,
            daemon=True
        )
        self.monitor_thread.start()
    
    def _monitor_tunnel(self):
        """Monitor tunnel and reconnect if needed"""
        check_interval = 30  # Check every 30 seconds
        
        while self.is_running:
            try:
                time.sleep(check_interval)
                
                # Check if tunnel is still active
                if self.tunnel and hasattr(self.tunnel, 'public_url'):
                    try:
                        # Try to get tunnel info
                        tunnels = self.ngrok_module.get_tunnels()
                        active = any(t.public_url == self.public_url for t in tunnels)
                        
                        if not active and self.port:
                            logger.warning("Ngrok tunnel appears inactive, attempting to reconnect...")
                            self.start(self.port, max_retries=1)
                    except Exception as e:
                        logger.debug(f"Tunnel check error: {e}")
                        
            except Exception as e:
                logger.error(f"Error in tunnel monitor: {e}")
                break
    
    def stop(self):
        """Stop ngrok tunnel"""
        self.is_running = False
        
        if self.ngrok_module:
            try:
                self.ngrok_module.kill()
                logger.info("✓ Ngrok tunnel closed")
            except Exception as e:
                logger.debug(f"Error closing ngrok tunnel: {e}")
        
        self.tunnel = None
        self.public_url = None
    
    @contextmanager
    def tunnel_context(self, port: int):
        """Context manager for ngrok tunnel"""
        url = self.start(port)
        try:
            yield url
        finally:
            self.stop()


# Global ngrok manager instance
ngrok_manager = NgrokManager()

