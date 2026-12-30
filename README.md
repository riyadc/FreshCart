# FreshCart Full Web Application

This is a web conversion of the FreshCart C# Windows Forms grocery-store project. It carries over the major workflows: product catalog and search, customer registration/login, profile, cart, checkout, order history, inventory updates, admin dashboard, customer management, order status management, and SQLite persistence.

## Stack
HTML5, CSS3, Vanilla JavaScript, Python Flask, SQLite.

## Run locally
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000.

## Demo administrator
Email: `admin@freshcart.local`
Password: `Admin@123`
Change the demo password and set a strong `SECRET_KEY` before any public deployment.

## Public deployment
Push the project to GitHub, then create a Render Blueprint from `render.yaml`. Free Render instances may sleep and local SQLite storage is not durable on ephemeral free instances. For a real public multi-user deployment, use persistent managed database storage and configure secure secrets. This is a student demonstration app, not a production payment system.

## Notes
- Payment methods are recorded as demo order/payment records; no real payment gateway is connected.
- For a production deployment, add CSRF protection, rate limiting, stronger validation, secure cookie settings, and a persistent database.
