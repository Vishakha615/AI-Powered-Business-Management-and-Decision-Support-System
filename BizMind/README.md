# BizMind

**AI Business Management & Decision Support System**

BizMind is an AI-powered business management and decision support platform for business
owners and managers. It will help businesses manage and analyze sales, products and
inventory, employees and attendance, payroll, expenses, and suppliers.

This repository contains the **frontend** (welcome page and four role-based login pages),
built with Python, Streamlit, HTML, CSS, and Streamlit session state.

> **Status:** frontend demonstration only. Login forms are not connected to a database and
> no real authentication happens yet. Submitting a form shows:
> *"Frontend demonstration: Authentication will be connected later."*

## Pages

| Page | Opens from |
|------|-----------|
| Welcome / role selection | Default start page |
| Manager Login | "Continue as Manager" card |
| Admin Login | "Continue as Admin" card |
| Employee Login | "Continue as Employee" card |
| Supplier Login | "Continue as Supplier" card |

Every login page has a "Back to Role Selection" button that returns to the welcome page.

## Folder structure

```
BizMind/
├── app.py                  # Entry point: welcome page, role cards, navigation router
├── components.py           # Shared helpers: CSS loader, logo, icons, header/footer, login layout
├── views/                  # One file per role login page
│   ├── __init__.py
│   ├── manager_login.py
│   ├── admin_login.py
│   ├── employee_login.py
│   └── supplier_login.py
├── static/
│   ├── logo.png            # Original BizMind logo (unmodified)
│   └── style.css           # Blue & white theme: cards, buttons, typography, shadows, hover
├── .streamlit/
│   └── config.toml         # Streamlit theme colors and UI settings
├── requirements.txt
└── README.md
```

**Why `views/` and not `pages/`?** Streamlit automatically turns any folder named `pages/`
into its own sidebar navigation, which would bypass the welcome page and conflict with the
session-state navigation used here. Naming the folder `views/` keeps full control of the
navigation flow.

## How navigation works

`st.session_state.page` holds the current page (`welcome`, `manager`, `admin`, `employee`,
or `supplier`). Role-card buttons and back buttons use `on_click` callbacks (`go_to` in
`components.py`) to change it, and `app.py` renders the matching view.

## Run on Windows (VS Code)

Open the terminal in the `BizMind` project folder and run:

**Step 1 - Create a virtual environment**

```powershell
py -m venv venv
```

**Step 2 - Activate it**

```powershell
venv\Scripts\activate
```

If PowerShell blocks the script, run this once and activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

**Step 3 - Install dependencies**

```powershell
py -m pip install -r requirements.txt
```

**Step 4 - Run the website**

```powershell
py -m streamlit run app.py
```

The website opens in your browser automatically. If it does not, open the URL printed in the
terminal, normally:

```
http://localhost:8501
```

Press `Ctrl + C` in the terminal to stop the server.

## Notes

- Fonts load from Google Fonts. Without internet access the site falls back to Segoe UI.
- The logo is displayed in a square white tile using `object-fit: cover`, which keeps its
  original proportions and only trims the blank margin around it. The file in `static/` is
  never changed.
- Planned next steps: MySQL connection, real authentication, and role-based dashboards.
