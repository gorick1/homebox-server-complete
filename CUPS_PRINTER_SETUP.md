# CUPS Printer Setup - Summary

## Changes Made

The system has been successfully updated to use the DYMO printer via CUPS instead of direct USB connection. Here's what was changed:

### 1. **Updated Print Addon Configuration**
   - **File**: `/home/pi/homebox-print-addon/app.py`
   - **Change**: Updated the CUPS printer name from hardcoded `'DYMO'` to your actual CUPS printer name `'DYMO_LabelWriter_450'`
   - **Location**: Line 137 in the `print_image()` endpoint
   - **Old**: `['lp', '-d', 'DYMO', temp_image_path]`
   - **New**: `['lp', '-d', 'DYMO_LabelWriter_450', temp_image_path]`

### 2. **Container Rebuild**
   - The Docker container for `homebox-print-addon` was rebuilt with the updated code
   - The container is now running and ready to receive print jobs

## How It Works Now

```
Label Editor (Web UI)
    ↓
    Sends PNG image to /print/image endpoint
    ↓
Print Addon Service (Docker container)
    ↓
    Uses CUPS command: lp -d DYMO_LabelWriter_450 image.png
    ↓
CUPS Daemon (system service)
    ↓
    Sends job to DYMO printer via USB
    ↓
DYMO Printer
    ↓
    Prints label
```

## Key Components

1. **Label Designer Frontend** (Web UI on port 80)
   - Accessible from your browser
   - When you click "Print", it:
     - Renders the label as PNG
     - Sends PNG to the print endpoint
     - Shows success/failure notification

2. **Print Addon Service** (Docker container on port 8001)
   - Flask API that handles print requests
   - Converts requests to CUPS commands
   - Runs inside Docker with access to CUPS socket

3. **CUPS Daemon** (System service)
   - Manages print queue
   - Communicates with the printer via USB
   - Your printer is registered as: `DYMO_LabelWriter_450`

4. **Nginx Reverse Proxy** (Docker container)
   - Routes `/print/` requests from the frontend to the print addon
   - Routes other APIs as needed

## Verification

To verify everything is working:

### Check CUPS Printer Status
```bash
lpstat -p -l
```
Should show: `printer DYMO_LabelWriter_450 is idle.  enabled since [date]`

### Check Print Service Health
```bash
curl http://localhost:8001/health
```
Should return: `{"status":"healthy","printer":"DYMO LabelWriter 450"}`

### Check Print Addon Container
```bash
docker logs homebox-print-addon | grep -i "serving\|running"
```
Should show the Flask server is running

### View Recent Print Jobs
Check the label editor logs via:
```bash
docker logs label-designer 2>&1 | grep "POST /print/print/image" | tail -5
```
Successful prints show `200` status code

## Testing the Print Function

1. **Open the Label Designer** at your configured URL
2. **Create or load a label template**
3. **Click the Print button** (Printer icon in toolbar)
4. **Check for success notification**
5. **Verify label prints** on your DYMO printer

## Troubleshooting

### Print requests fail with 503 error
- The printer wasn't found by CUPS
- Solution: Verify printer is in CUPS with `lpstat -p`
- Restart the print addon: `docker restart homebox-print-addon`

### CUPS printer not showing jobs
- CUPS might be printing too quickly or jobs succeeded
- Check CUPS logs: `journalctl -u cups -f`
- Check print addon logs: `docker logs -f homebox-print-addon`

### Printer shows but jobs don't print
- USB permission issue
- Docker might not have USB access
- Check docker-compose.yml has: `devices: /dev/bus/usb:/dev/bus/usb`

## Environment Configuration

The DYMO printer name can be configured via environment variable in docker-compose.yml:
- `DYMO_PRINTER_NAME=DYMO_LabelWriter_450` (optional, but document the actual name)

## Next Steps

1. **Test printing** from the label editor
2. **Set up autoprint** (optional) - automatically print labels when items are added
3. **Create custom templates** - design labels for different item types
4. **Deploy externally** - use Caddy for HTTPS and Cloudflare tunnel if needed

---

**Last Updated**: January 27, 2026  
**Status**: ✅ CUPS Printer Integration Complete
