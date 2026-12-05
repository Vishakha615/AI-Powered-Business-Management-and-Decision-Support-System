# BizMind

**AI Business Management & Decision Support System**

Streamlit + MySQL (SQLAlchemy, PyMySQL) with bcrypt-hashed passwords and four roles:
Manager, Admin, Employee, Supplier.

## What is implemented

- Homepage and the four login pages (original design, logo and theme unchanged)
- Real login against MySQL: email + password + role check, inactive accounts blocked
- Self-registration for **Employee** and **Supplier** only (Admin / Manager have no public sign-up)
- One dashboard per role showing the user's name, role and a Logout button
  - **Admin**: overview counts, all users (search/filter), create users of any role,
    edit name/email/role, activate/deactivate, reset password
  - **Manager / Employee / Supplier**: structured "coming soon" placeholders that only restate what
    each homepage card already promises. No business features were invented.
- Every dashboard render re-checks the signed-in user **in the database**, so deactivating an account
  or changing a role takes effect on the next click.

## Project structure

```
BizMind/
├── app.py                      # router: homepage, login, registration, dashboards
├── auth.py                     # validation, bcrypt, login/session, admin rules
├── database.py                 # MySQL engine, auto-created users table, parameterised queries
├── components.py               # shared UI: header, login/register layouts, dashboard header
├── create_admin.py             # command-line creation of the FIRST admin
├── views/                      # *_login.py, *_register.py, dashboard.py, admin_users.py
├── static/                     # logo.png, style.css
├── tests/test_bizmind.py       # end-to-end tests against a real MySQL server
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example    # copy to secrets.toml (git-ignored)
├── requirements.txt
└── .gitignore
```

## 1. Run locally (Windows PowerShell)

```powershell
cd path\to\BizMind
py -m venv venv
.\venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
notepad .streamlit\secrets.toml        # put your real MySQL root password in
py create_admin.py                     # create the first admin (see section 3)
py -m streamlit run app.py
```

If PowerShell blocks `Activate.ps1`, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. Connect your local MySQL

Your MySQL server must be running on port **3307**. In `.streamlit/secrets.toml`:

```toml
[mysql]
host = "127.0.0.1"
port = 3307
user = "root"
password = "YOUR_REAL_PASSWORD"
database = "bizmind_db"
ssl = false
```

On first use the app creates the `bizmind_db` database (if the account is allowed to) and the
`users` table automatically. To check manually:
`mysql -h 127.0.0.1 -P 3307 -u root -p -e "USE bizmind_db; DESCRIBE users;"`

## 3. Create the first Admin securely

Nobody can register as Admin from the website, so the first admin is created from your own computer:

```powershell
py create_admin.py
```

It asks for name, email and a **hidden** password, hashes it with bcrypt and refuses to run if an admin
already exists. Afterwards, log in on the Admin page and create all other accounts under
**Create User**. To create the first admin on the *hosted* database, put the hosted credentials in your
local `secrets.toml` temporarily and run the same command.

## 4. Deploy for your friends (Streamlit Community Cloud)

Streamlit Cloud runs on the internet, so it **cannot reach `127.0.0.1` on your PC**. You need a MySQL
database that is hosted online and accepts connections from the internet.

1. Create a hosted MySQL database (for example Aiven, TiDB Cloud, Railway or any MySQL host; check
   each provider's current free tier). Note its host, port, user, password, database name.
   Providers usually require TLS: set `ssl = true` (or give `ssl_ca`).
   Cloud IPs are not fixed, so the database must allow public connections (use a strong password).
2. Create the first admin on that database (section 3, with the hosted values in your local secrets).
3. Push the project to GitHub (section 5).
4. On <https://share.streamlit.io> choose **Create app**, select your repo, branch and `app.py`.
5. Open **Advanced settings → Secrets** and paste:

```toml
[mysql]
host = "your-hosted-mysql-host"
port = 3306
user = "your_user"
password = "your_hosted_password"
database = "bizmind_db"
ssl = true
```

6. Deploy. Local and production settings stay separate: local uses `.streamlit/secrets.toml`,
   production uses the Cloud Secrets box. Neither is in Git.

## 5. Push to your existing GitHub repository

```powershell
cd path\to\BizMind
git status                               # secrets.toml must NOT be listed
git add .
git commit -m "Add MySQL authentication, registration and admin user management"
git push origin main                     # use your branch name if it is not main
```

If you ever committed a password by mistake, change that password immediately; deleting the file
later does not remove it from Git history.

## 6. Tests

```powershell
py -m pip install pytest
py -m pytest tests -v
```

The tests use their own database (`bizmind_test`, created automatically) and a real MySQL server.
They cover registration, duplicate emails, hashing, all four logins, wrong password / role, inactive
accounts, admin management, logout and protected pages.

## Notes

- Passwords: minimum 8 characters, at least one letter and one number.
- Sessions live in Streamlit session state. A full browser refresh starts a new session, so the user
  logs in again. (The old "Remember me" box was removed because it could not work this way.)
- "Forgot password?" tells users to contact an administrator, who can reset it under **Manage User**.
- Guard rails: an admin cannot deactivate or demote themselves, nor the last active admin.
