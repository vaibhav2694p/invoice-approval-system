# Deployment Guide

## Windows Hyper-V Setup

Run `setup_hyperv.ps1` in an elevated PowerShell to create an Ubuntu VM for production hosting.

## Linux Deployment

Transfer the project to a Linux server and run `deploy_linux.sh`. This will:
1. Install Python, Nginx, and system dependencies
2. Create a virtual environment and install requirements
3. Configure systemd services for backend and frontend
4. Set up Nginx reverse proxy on port 80
