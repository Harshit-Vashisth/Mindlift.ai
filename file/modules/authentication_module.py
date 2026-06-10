import csv
import hashlib
import os

# Use local path instead of Colab path
# Handle both script execution and interactive environments (IPython/Jupyter)
try:
    _file_path = os.path.abspath(__file__)
except NameError:
    # __file__ is not defined in IPython/Jupyter, use current working directory
    _file_path = os.path.join(os.getcwd(), 'authentication_module.py')
    if not os.path.exists(_file_path):
        _file_path = os.path.join(os.getcwd(), 'file', 'authentication_module.py')

BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(_file_path)), "data")
USER_DB_FILE = os.path.join(BASE_DIR, "users.csv")
os.makedirs(BASE_DIR, exist_ok=True)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    if not os.path.exists(USER_DB_FILE):
        with open(USER_DB_FILE, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["username", "password"])

def register_user(username, password):
    init_db()
    with open(USER_DB_FILE, "r") as f:
        for row in csv.reader(f):
            if row and row[0] == username:
                return False
    with open(USER_DB_FILE, "a", newline="") as f:
        csv.writer(f).writerow([username, hash_password(password)])
    return True

def login_user(username, password):
    init_db()
    h = hash_password(password)
    with open(USER_DB_FILE, "r") as f:
        for row in csv.reader(f):
            if row and row[0] == username and row[1] == h:
                return True
    return False

