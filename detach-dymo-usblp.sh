#!/bin/bash
# Script to detach the usblp driver from DYMO printer on startup
# This allows libusb to access the device instead of the kernel driver

DYMO_VENDOR_ID="0922"
DYMO_PRODUCT_ID="0020"

# Wait for USB devices to be detected
sleep 2

# Find the DYMO device in usblp driver
DYMO_DEVICE=$(ls /sys/bus/usb/drivers/usblp/ 2>/dev/null | grep -v -E "(^bind$|^unbind$|^module$|^new_id$|^remove_id$|^uevent$)")

if [ ! -z "$DYMO_DEVICE" ]; then
    echo "Found DYMO printer device: $DYMO_DEVICE"
    echo "$DYMO_DEVICE" > /sys/bus/usb/drivers/usblp/unbind
    echo "Detached usblp driver from DYMO printer"
else
    echo "No DYMO printer found attached to usblp driver"
fi
