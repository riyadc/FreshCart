# FreshCart — Online Grocery Store (Web Development Project)

A small web-based grocery product management application for CSE 3292. It demonstrates HTML forms, CSS Flexbox/Grid, JavaScript Fetch API, Python Flask routes, and SQLite CRUD operations.

## Technology
- HTML5
- CSS3 (Flexbox and Grid)
- Vanilla JavaScript (Fetch API)
- Python 3
- Flask
- SQLite

## Project structure
```text
FreshCart_Web_Project/
├── app.py
├── requirements.txt
├── freshcart.db          # created automatically on first run
├── templates/
│   └── index.html
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

## Run on Windows
1. Install Python 3.10 or later.
2. Extract the ZIP file.
3. Open Command Prompt or PowerShell in the `FreshCart_Web_Project` folder.
4. Create and activate a virtual environment (recommended):
   ```powershell
   py -m venv venv
   .\venv\Scripts\activate
   ```
5. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
6. Start the application:
   ```powershell
   python app.py
   ```
7. Open `http://127.0.0.1:5000` in your browser.

The SQLite database and sample products are created automatically on the first run.

## CRUD API endpoints

| Operation | Method | Endpoint |
|---|---|---|
| Create | POST | `/api/products` |
| Read | GET | `/api/products` |
| Update | PUT | `/api/products/<product_id>` |
| Delete | DELETE | `/api/products/<product_id>` |

### Example JSON for POST
```json
{
  "name": "Fresh Apples",
  "category": "Fruits",
  "price": 280.00,
  "stock": 35
}
```

## Screenshots for the assignment
After running the application, capture:
1. The FreshCart browser page showing the product form and product cards.
2. The `products` table and sample rows in DB Browser for SQLite (open `freshcart.db`).
3. Browser Developer Tools → Network tab showing `GET /api/products` and `POST /api/products` requests.

## Notes
- This is a student demonstration project. It is not a production e-commerce platform.
- The current scope is product CRUD; it does not include checkout, customer accounts, delivery, or payment processing.
- Do not upload your virtual environment folder (`venv`) to Google Drive. Upload the source files and README.


## Optional free public deployment (Render)

This repository includes `render.yaml` for a free Render web service. The app initializes its SQLite schema when imported by Gunicorn.

1. Upload this project folder to a GitHub repository.
2. Sign in to Render and choose **New → Blueprint**.
3. Connect the GitHub repository containing `render.yaml`.
4. Review the service and deploy it.
5. Render will provide a public `onrender.com` URL that you can share.

Important limitations:
- Free web services may sleep after inactivity, so the first visit after a quiet period can take a little time.
- The SQLite database on a free service may be stored on an ephemeral filesystem. Data can be lost when the service restarts or is redeployed. This demo is suitable for viewing and testing, not for storing important data.
- For durable shared data, use a managed database with a free tier if available, and configure its connection string as an environment variable.
