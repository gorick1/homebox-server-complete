from flask import Flask, request, jsonify
import logging
import os
from dymo_printer import DYMOPrinter
import xml.etree.ElementTree as ET

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
printer = None

def init_printer():
    """Initialize DYMO printer connection"""
    global printer
    try:
        printer = DYMOPrinter()
        if printer.find_printer():
            logger.info(f"Found DYMO printer: {printer.printer_name}")
            return True
        else:
            logger.warning("No DYMO printer found")
            return False
    except Exception as e:
        logger.error(f"Error initializing printer: {e}")
        return False

@app.before_request
def startup():
    """Initialize on first request"""
    if printer is None:
        init_printer()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    try:
        import subprocess
        result = subprocess.run(['lpstat', '-p'], capture_output=True, text=True, timeout=5)
        if 'DYMO' in result.stdout:
            return jsonify({"status": "healthy", "printer": "DYMO LabelWriter 450"}), 200
    except:
        pass
    return jsonify({"status": "unhealthy", "message": "Printer not available in CUPS"}), 503

@app.route('/printers', methods=['GET'])
def list_printers():
    """List available DYMO printers"""
    try:
        printers = DYMOPrinter.list_available_printers()
        return jsonify({
            "printers": printers,
            "count": len(printers),
            "connected": printer.printer_name if printer and printer.is_connected() else None
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/printer/info', methods=['GET'])
def printer_info():
    """Get connected printer information"""
    if not printer or not printer.is_connected():
        return jsonify({"error": "No printer connected"}), 503
    
    return jsonify({
        "name": printer.printer_name,
        "model": "DYMO LabelWriter 450",
        "connected": True,
        "status": printer.get_status()
    }), 200

@app.route('/print', methods=['POST'])
def print_label():
    """Print a label from DYMO XML format"""
    if not printer or not printer.is_connected():
        return jsonify({"error": "Printer not connected"}), 503
    
    try:
        data = request.get_json()
        
        if 'label' not in data:
            return jsonify({"error": "Missing 'label' field in request"}), 400
        
        label_xml = data.get('label')
        copies = data.get('copies', 1)
        
        # Validate XML
        try:
            ET.fromstring(label_xml)
        except ET.ParseError as e:
            return jsonify({"error": f"Invalid DYMO XML: {str(e)}"}), 400
        
        # Send to printer
        success = printer.print_label(label_xml, copies=copies)
        
        if success:
            return jsonify({
                "ok": True,
                "message": f"Label sent to printer ({copies} copies)",
                "printer": printer.printer_name
            }), 200
        else:
            return jsonify({"ok": False, "message": "Failed to send label to printer"}), 500
            
    except Exception as e:
        logger.error(f"Print error: {e}", exc_info=True)
        return jsonify({"ok": False, "message": str(e)}), 500


@app.route('/print/image', methods=['POST'])
def print_image():
    """Print a label from PNG image using CUPS"""
    try:
        # Get the image file
        if 'image' not in request.files:
            return jsonify({"ok": False, "message": "Missing 'image' file in request"}), 400
        
        image_file = request.files['image']
        copies = request.form.get('copies', 1, type=int)
        
        if not image_file.filename:
            return jsonify({"ok": False, "message": "No image selected"}), 400
        
        # Save temp file
        import tempfile
        import subprocess
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            image_file.save(tmp.name)
            temp_image_path = tmp.name
        
        try:
            # Use CUPS to print
            for copy_num in range(copies):
                try:
                    result = subprocess.run(
                        ['lp', '-d', 'DYMO_LabelWriter_450', temp_image_path],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    
                    if result.returncode == 0:
                        logger.info(f"Print job {copy_num + 1} submitted via CUPS: {result.stdout.strip()}")
                    else:
                        logger.error(f"CUPS print failed: {result.stderr}")
                        return jsonify({"ok": False, "message": f"Print failed: {result.stderr}"}), 500
                        
                except subprocess.TimeoutExpired:
                    logger.error("CUPS print command timed out")
                    return jsonify({"ok": False, "message": "Print timeout"}), 500
            
            # Clean up temp file
            import os
            try:
                os.unlink(temp_image_path)
            except:
                pass
            
            return jsonify({
                "ok": True,
                "message": f"Image sent to printer ({copies} copies)",
                "printer": "DYMO LabelWriter 450"
            }), 200
            
        except Exception as e:
            logger.error(f"Failed to send image to printer: {e}")
            return jsonify({"ok": False, "message": "Failed to send image to printer"}), 500
            
    except Exception as e:
        logger.error(f"Print error: {e}")
        return jsonify({"ok": False, "message": str(e)}), 500

@app.route('/print/file', methods=['POST'])
def print_file():
    """Print a label from uploaded file"""
    if not printer or not printer.is_connected():
        return jsonify({"error": "Printer not connected"}), 503
    
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        copies = request.form.get('copies', 1, type=int)
        
        label_xml = file.read().decode('utf-8')
        
        # Validate XML
        try:
            ET.fromstring(label_xml)
        except ET.ParseError as e:
            return jsonify({"error": f"Invalid DYMO XML: {str(e)}"}), 400
        
        success = printer.print_label(label_xml, copies=copies)
        
        if success:
            return jsonify({
                "status": "sent",
                "message": f"Label printed ({copies} copies)",
                "filename": file.filename
            }), 200
        else:
            return jsonify({"error": "Print failed"}), 500
            
    except Exception as e:
        logger.error(f"File print error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

@app.route('/', methods=['GET'])
def index():
    """Service info endpoint"""
    return jsonify({
        "service": "homebox-print-addon",
        "version": "1.0.0",
        "description": "DYMO LabelWriter 450 Print Server",
        "endpoints": {
            "GET /health": "Health check",
            "GET /printers": "List available printers",
            "GET /printer/info": "Get connected printer info",
            "POST /print": "Print label from DYMO XML",
            "POST /print/file": "Print label from uploaded file"
        },
        "printer_connected": printer.is_connected() if printer else False
    }), 200

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    logger.info("Starting DYMO Print Server...")
    init_printer()
    app.run(host='0.0.0.0', port=8001, debug=False)
