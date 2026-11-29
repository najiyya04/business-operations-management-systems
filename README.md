# Internship Details — Business Operations Management and Monitoring System

## Technology
Python 3.14, Flask 3.x, MySQL Server, HTML, CSS and JavaScript.

## Modules
Dashboard; Materials and material search; Customers; Orders; Inventory movements (Stock In, Stock Out, Adjustment); material availability.

## Business rules
- Orders are created as Pending. Stock is not deducted at order creation.
- Confirming a Pending order checks all requested quantities inside a database transaction. If any item has insufficient stock, nothing is deducted.
- A successful confirmation deducts stock and records Stock Out movements.
- Cancelling a Confirmed order restores stock and records Stock In movements. The status and stock_deducted flag prevent a second restoration through the normal workflow.
- Delivered orders cannot be cancelled in this version.
- Stock cannot become negative.
- Adjustment quantity means the new physical stock level, not a difference.

## Setup (Windows / VS Code)
1. Start MySQL Server.
2. Open config by setting Windows environment variables if needed. Defaults are host localhost, port 3306, user root, blank password, database internship_business_db.
   PowerShell example for this terminal only:
   `$env:DB_USER="root"; $env:DB_PASSWORD="your_mysql_password"`
3. In VS Code terminal, activate venv:
   `.env\Scripts\Activate.ps1`
4. Install packages:
   `python -m pip install -r requirements.txt`
5. Run the app:
   `python app.py`
   On first run, the app creates the database and tables. Open http://127.0.0.1:5000
6. Stop with Ctrl+C.

The first run creates 20 fictional materials and 20 fictional customers. Orders are created through the website. No real company or SAP data is used.

## Folder structure
app.py, requirements.txt, README.md, templates/, static/css/style.css, static/js/main.js.

## Documentation accuracy
Use the actual running application and test results for the final report. Take screenshots after testing. This README describes implementation behaviour; it does not prove that tests have passed.

## Limitations before public deployment
This is a local academic prototype. Before public deployment, add authentication and authorization, CSRF protection, secure production configuration and secret management, backups, HTTPS, and a security review.
