# IoT-Based Automatic Power Theft Detection and Monitoring System
Software-only Flask + MySQL web application. It uses simulated meter readings; it does not connect to physical meters or hardware.

## Requirements
- Python 3.10+
- MySQL Server 8+
- A web browser

## Setup (Windows)
1. Install Python and MySQL Server.
2. Open MySQL Workbench or the MySQL command line.
3. Run `database/power_theft.sql` to create the database and tables.
4. Open a terminal in this project folder.
5. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
6. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
7. Set your MySQL password (PowerShell):
   ```powershell
   $env:DB_USER="root"
   $env:DB_PASSWORD="YOUR_MYSQL_PASSWORD"
   $env:DB_NAME="power_theft_db"
   $env:SECRET_KEY="replace-with-a-long-random-secret"
   ```
   If your MySQL root account has no password, set `DB_PASSWORD` to an empty string.
8. Start the app:
   ```powershell
   python app.py
   ```
9. Open `http://127.0.0.1:5000`.

## Demo login
- Username: `admin`
- Password: `admin123`

The app creates this demo administrator on first run if the `admins` table is empty. Change the password and secret key before any real deployment.

## Features
- Admin login/logout
- Consumer create/list/delete
- Simulated meter-reading generation
- Basic area-level energy-difference flagging
- Alert review
- Daily summary reports and usage chart

## Important interpretation
A supply-versus-consumption difference is only an anomaly signal. It can also result from measurement timing, technical losses, meter error, or data quality issues. The app flags an area-level anomaly for human review; it does not prove theft or identify a culprit. The demo simulation is not an actual IoT connection.
