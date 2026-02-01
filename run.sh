#!/bin/bash

echo "[+] Checking for ydotool and dependencies..."
sudo pacman -S ydotool python-evdev gtk4 libadwaita python-gobject alsa-utils --noconfirm --needed

sudo pkill ydotoold
sudo modprobe uinput

echo "[+] Starting ydotool daemon..."
sudo ydotoold --socket-path=/tmp/.ydotool_socket --socket-perm=0666 &

sleep 2

export YDOTOOL_SOCKET="/tmp/.ydotool_socket"
echo "[+] Launching Automate..."
sudo -E env PYTHONPATH=src python -m automate.main