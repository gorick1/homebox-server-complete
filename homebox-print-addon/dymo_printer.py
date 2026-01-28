import usb.backend.libusb1
import usb.core
import usb.util
import logging

logger = logging.getLogger(__name__)

# DYMO LabelWriter 450 USB IDs
DYMO_VENDOR_ID = 0x0922
DYMO_PRODUCT_IDS = [0x1001, 0x0020]  # LabelWriter 450 (different firmware versions)

class DYMOPrinter:
    """Interface to DYMO LabelWriter 450 printer via USB"""
    
    def __init__(self):
        self.device = None
        self.printer_name = None
        self.ep_out = None
        self.ep_in = None
        
    @staticmethod
    def list_available_printers():
        """List all available DYMO printers"""
        try:
            backend = usb.backend.libusb1.get_backend()
            devices = usb.core.find(find_all=True, backend=backend, idVendor=DYMO_VENDOR_ID)
            
            printers = []
            for device in devices:
                try:
                    name = usb.util.get_string(device, 256, device.iProduct)
                    printers.append({
                        "name": name,
                        "vendor": "DYMO",
                        "bus": device.bus,
                        "address": device.address
                    })
                except:
                    printers.append({
                        "name": "DYMO LabelWriter 450",
                        "vendor": "DYMO",
                        "bus": device.bus,
                        "address": device.address
                    })
            return printers
        except Exception as e:
            logger.error(f"Error listing printers: {e}")
            return []
    
    def find_printer(self):
        """Find and initialize connection to DYMO printer"""
        try:
            backend = usb.backend.libusb1.get_backend()
            
            # Try to find the printer with any of the known product IDs
            self.device = None
            for product_id in DYMO_PRODUCT_IDS:
                self.device = usb.core.find(
                    backend=backend,
                    idVendor=DYMO_VENDOR_ID,
                    idProduct=product_id
                )
                if self.device is not None:
                    logger.info(f"Found DYMO printer with product ID: 0x{product_id:04x}")
                    break
            
            if self.device is None:
                logger.warning("No DYMO LabelWriter 450 found")
                return False
            
            # Try to get device name
            try:
                self.printer_name = usb.util.get_string(self.device, 256, self.device.iProduct)
            except:
                self.printer_name = "DYMO LabelWriter 450"
            
            # Set active configuration and claim interface
            try:
                self.device.set_configuration()
            except usb.core.USBError:
                # Device might already be configured
                pass
            
            # Find endpoints
            cfg = self.device.get_active_configuration()
            intf = cfg[(0, 0)]
            
            # Bulk Out endpoint (for sending commands)
            self.ep_out = usb.util.find_descriptor(
                intf,
                custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT
            )
            
            # Bulk In endpoint (for status)
            self.ep_in = usb.util.find_descriptor(
                intf,
                custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN
            )
            
            logger.info(f"Successfully connected to {self.printer_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error finding printer: {e}")
            return False
    
    def is_connected(self):
        """Check if printer is still connected"""
        return self.device is not None and self.ep_out is not None
    
    def get_status(self):
        """Get printer status"""
        if not self.is_connected():
            return "disconnected"
        
        try:
            # Query printer status
            status_cmd = b'\x1b!\x00'
            self.ep_out.write(status_cmd)
            
            # Read response
            response = self.ep_in.read(8, timeout=500)
            
            if response:
                return "ready"
            return "unknown"
        except:
            return "unknown"
    
    def print_label(self, dymo_xml, copies=1):
        """Print a label from DYMO XML format"""
        if not self.is_connected():
            logger.error("Printer not connected")
            return False
        
        try:
            # Convert XML to DYMO printer commands
            print_data = self._xml_to_print_commands(dymo_xml)
            
            if not print_data:
                logger.error("Failed to convert label")
                return False
            
            # Send print command for each copy
            for _ in range(copies):
                self.ep_out.write(print_data)
                
                # Wait for printer to process
                try:
                    self.ep_in.read(8, timeout=1000)
                except:
                    pass  # Status read timeout is okay
            
            logger.info(f"Printed {copies} label(s)")
            return True
            
        except Exception as e:
            logger.error(f"Print error: {e}")
            return False
    
    def print_image(self, image_path, copies=1):
        """Print a label from PNG image file"""
        if not self.is_connected():
            logger.error("Printer not connected")
            return False
        
        try:
            from PIL import Image
            import io
            
            # Load and validate image
            image = Image.open(image_path)
            logger.info(f"Loaded image: {image.size} {image.mode}")
            
            # Convert to grayscale for printer
            if image.mode != 'L':
                image = image.convert('L')
            
            # DYMO LabelWriter 450 has limited label width (around 832 pixels at 203 DPI)
            # Resize if necessary
            max_width = 832
            if image.width > max_width:
                ratio = max_width / image.width
                new_height = int(image.height * ratio)
                image = image.resize((max_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized image to: {image.size}")
            
            # Convert image to printer format (raster graphics)
            print_data = self._image_to_print_commands(image)
            
            if not print_data:
                logger.error("Failed to convert image")
                return False
            
            logger.info(f"Print data generated: {len(print_data)} bytes")
            
            # Send print command for each copy
            for copy_num in range(copies):
                try:
                    logger.info(f"Sending print command {copy_num + 1}/{copies}...")
                    bytes_written = self.ep_out.write(print_data)
                    logger.info(f"Wrote {bytes_written} bytes to printer")
                    
                    # Wait for printer to process
                    try:
                        status = self.ep_in.read(8, timeout=2000)
                        logger.debug(f"Printer status: {status.hex()}")
                    except Exception as status_err:
                        logger.debug(f"Status read timeout (OK): {status_err}")
                except Exception as write_err:
                    logger.error(f"Failed to write to printer: {write_err}")
                    return False
            
            logger.info(f"Printed {copies} image label(s)")
            return True
            
        except Exception as e:
            logger.error(f"Print image error: {e}", exc_info=True)
            return False
    
    def _image_to_print_commands(self, image):
        """Convert PIL Image to DYMO printer commands"""
        try:
            import io
            
            # Get image dimensions
            width = image.width
            height = image.height
            
            logger.info(f"Converting image to print format: {width}x{height} pixels")
            
            # DYMO LabelWriter 450 expects raw bitmap data
            # Each row is sent with: ESC i D width_bytes, then the bitmap data
            
            commands = bytearray()
            
            # Initialize printer - reset
            commands.extend(b'\x1b@')  # ESC @ - Reset
            
            # Set raster print mode
            commands.extend(b'\x1b\x69\x00\x00')  # ESC i <null> <null>
            
            # For each scanline, send bitmap data
            # Each scanline format: ESC * m nL nH followed by bitmap data
            bytes_per_row = (width + 7) // 8
            
            for y in range(height):
                # ESC * m nL nH - Select image type and set data width
                # m = 0 for 8-bit density
                # nL = bytes per row (low byte)
                # nH = bytes per row (high byte)
                row_command = b'\x1b\x2a\x00'
                row_command += bytes([bytes_per_row & 0xFF, (bytes_per_row >> 8) & 0xFF])
                commands.extend(row_command)
                
                # Convert row to bitmap
                row_data = bytearray()
                for x in range(width):
                    pixel = image.getpixel((x, y))
                    # Black = 1 (pixel < 128), White = 0
                    bit = 1 if pixel < 128 else 0
                    
                    byte_idx = x // 8
                    bit_idx = 7 - (x % 8)
                    
                    # Ensure byte exists
                    while len(row_data) <= byte_idx:
                        row_data.append(0)
                    
                    row_data[byte_idx] |= (bit << bit_idx)
                
                # Pad row
                while len(row_data) < bytes_per_row:
                    row_data.append(0)
                
                # Add bitmap data
                commands.extend(row_data[:bytes_per_row])
            
            # Print/feed
            commands.extend(b'\x0c')  # FF (Form Feed) - Print label
            
            logger.info(f"Generated {len(commands)} bytes of print commands")
            return bytes(commands) if commands else None
            
        except Exception as e:
            logger.error(f"Image conversion error: {e}", exc_info=True)
            return None
    
    def _xml_to_print_commands(self, dymo_xml):
        """Convert DYMO XML to printer commands"""
        try:
            import xml.etree.ElementTree as ET
            
            root = ET.fromstring(dymo_xml)
            
            # Basic command structure for DYMO printer
            # This is a simplified version - full implementation would parse all elements
            commands = bytearray()
            
            # Reset printer
            commands.extend(b'\x1b!\x00')
            
            # Set print density (0-100%)
            commands.extend(b'\x1b!\x50')
            
            # Extract text and barcodes from XML and convert to printer format
            for elem in root.iter():
                if elem.tag.endswith('TextObject'):
                    text = elem.findtext('.//{*}String', '')
                    if text:
                        # Add text to print (simplified)
                        commands.extend(text.encode('utf-8'))
                        commands.extend(b'\n')
                
                elif elem.tag.endswith('BarcodeObject'):
                    barcode = elem.findtext('.//{*}String', '')
                    if barcode:
                        commands.extend(barcode.encode('utf-8'))
                        commands.extend(b'\n')
            
            # Print command
            commands.extend(b'\x1b!\x00')
            
            return bytes(commands) if commands else None
            
        except Exception as e:
            logger.error(f"XML conversion error: {e}")
            return None
