#!/bin/bash
# /usr/local/bin/wifi_check.sh on worker01
# Run every 2 minutes via cron (sudo crontab -e):
#   */2 * * * * /usr/local/bin/wifi_check.sh >> /var/log/wifi_check.log 2>&1

if ! ping -c 1 -W 3 8.8.8.8 &> /dev/null; then
    netplan apply
fi
