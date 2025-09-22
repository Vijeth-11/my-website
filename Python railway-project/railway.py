import streamlit as st
import sqlite3
import pandas as pd

# ---------------- DATABASE CONNECTION ---------------- #
conn = sqlite3.connect("railway.db", check_same_thread=False)
c = conn.cursor()

# ---------------- DATABASE CREATION ---------------- #
def create_db():
    # USERS table
    c.execute("""CREATE TABLE IF NOT EXISTS USERS (
                    username TEXT UNIQUE, 
                    password TEXT, 
                    email TEXT, 
                    phone TEXT
                )""")
    
    # EMPLOYEES table
    c.execute("""CREATE TABLE IF NOT EXISTS EMPLOYEES (
                    employee_id TEXT UNIQUE, 
                    password TEXT, 
                    designation TEXT
                )""")
    
    # TRAINS table
    c.execute("""CREATE TABLE IF NOT EXISTS TRAINS (
                    train_number TEXT PRIMARY KEY, 
                    train_name TEXT, 
                    start_destination TEXT, 
                    end_destination TEXT
                )""")
    conn.commit()

create_db()

# ---------------- USER AUTH ---------------- #
def add_user(username, password, email, phone):
    try:
        c.execute("INSERT INTO USERS (username, password, email, phone) VALUES (?, ?, ?, ?)", 
                  (username, password, email, phone))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    c.execute("SELECT * FROM USERS WHERE username=? AND password=?", (username, password))
    return c.fetchone()

def login_employee(emp_id, password):
    c.execute("SELECT * FROM EMPLOYEES WHERE employee_id=? AND password=?", (emp_id, password))
    return c.fetchone()

# ---------------- TRAIN MANAGEMENT ---------------- #
def add_train(train_number, train_name, start, end):
    c.execute("INSERT OR IGNORE INTO TRAINS (train_number, train_name, start_destination, end_destination) VALUES (?, ?, ?, ?)",
              (train_number, train_name, start, end))
    conn.commit()
    create_seat_table(train_number)
    st.success(f"Train {train_name} added successfully!")

def create_seat_table(train_number):
    table_name = f"seats_{train_number}"
    c.execute(f"""CREATE TABLE IF NOT EXISTS {table_name} (
                    seat_number INTEGER PRIMARY KEY,
                    seat_type TEXT,
                    passenger_name TEXT,
                    passenger_age INTEGER,
                    passenger_gender TEXT,
                    is_booked INTEGER DEFAULT 0
                 )""")
    # Initialize 50 seats
    for i in range(1, 51):
        seat_type = categorize_seat(i)
        c.execute(f"INSERT OR IGNORE INTO {table_name} (seat_number, seat_type, is_booked) VALUES (?, ?, 0)", 
                  (i, seat_type))
    conn.commit()

def categorize_seat(seat_number):
    if seat_number % 6 == 1 or seat_number % 6 == 4:
        return "lower"
    elif seat_number % 6 == 2 or seat_number % 6 == 5:
        return "middle"
    elif seat_number % 6 == 3 or seat_number % 6 == 0:
        return "upper"
    elif seat_number % 3 == 1:
        return "side lower"
    else:
        return "side upper"

def search_train(start, end):
    c.execute("SELECT * FROM TRAINS WHERE start_destination=? AND end_destination=?", (start, end))
    return c.fetchall()

def view_seats(train_number):
    table_name = f"seats_{train_number}"
    c.execute(f"SELECT seat_number, seat_type, passenger_name, passenger_age, passenger_gender, is_booked FROM {table_name}")
    result = c.fetchall()
    if result:
        df = pd.DataFrame(result, columns=["Seat No", "Type", "Name", "Age", "Gender", "Booked"])
        st.dataframe(df)

def allocate_next_available_seat(train_number, seat_type):
    table_name = f"seats_{train_number}"
    c.execute(f"SELECT seat_number FROM {table_name} WHERE is_booked=0 AND seat_type=? LIMIT 1", (seat_type,))
    res = c.fetchone()
    return res[0] if res else None

def book_ticket(train_number, seat_type, name, age, gender):
    seat = allocate_next_available_seat(train_number, seat_type)
    if seat:
        table_name = f"seats_{train_number}"
        c.execute(f"UPDATE {table_name} SET is_booked=1, passenger_name=?, passenger_age=?, passenger_gender=? WHERE seat_number=?",
                  (name, age, gender, seat))
        conn.commit()
        st.success(f"Ticket booked! Your seat number: {seat}")
    else:
        st.error("No seats available in this category!")

def cancel_ticket(train_number, seat_number):
    table_name = f"seats_{train_number}"
    c.execute(f"UPDATE {table_name} SET is_booked=0, passenger_name=NULL, passenger_age=NULL, passenger_gender=NULL WHERE seat_number=?",
              (seat_number,))
    conn.commit()
    st.success(f"Ticket for seat {seat_number} cancelled!")

def delete_train(train_number):
    c.execute("DELETE FROM TRAINS WHERE train_number=?", (train_number,))
    conn.commit()
    c.execute(f"DROP TABLE IF EXISTS seats_{train_number}")
    conn.commit()
    st.success(f"Train {train_number} deleted!")

# ---------------- STREAMLIT APP ---------------- #
def main():
    st.title("🚆 Railway Reservation System")

    menu = ["Home", "User Signup", "User Login", "Admin Login"]
    choice = st.sidebar.selectbox("Menu", menu)

    if choice == "Home":
        st.write("Welcome to the Railway Reservation System")

    elif choice == "User Signup":
        st.subheader("Create Account")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        if st.button("Signup"):
            if add_user(username, password, email, phone):
                st.success("Account created! Please login.")
            else:
                st.error("Username already exists!")

    elif choice == "User Login":
        st.subheader("User Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            user = login_user(username, password)
            if user:
                st.success(f"Welcome {username}!")
                user_dashboard()
            else:
                st.error("Invalid credentials")

    elif choice == "Admin Login":
        st.subheader("Admin Login")
        emp_id = st.text_input("Employee ID")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            emp = login_employee(emp_id, password)
            if emp:
                st.success(f"Welcome Admin {emp_id}!")
                admin_dashboard()
            else:
                st.error("Invalid credentials")

# ---------------- USER DASHBOARD ---------------- #
def user_dashboard():
    st.subheader("User Dashboard")
    task = st.selectbox("Choose Task", ["Search Train", "Book Ticket", "Cancel Ticket"])

    if task == "Search Train":
        start = st.text_input("Start Destination")
        end = st.text_input("End Destination")
        if st.button("Search"):
            trains = search_train(start, end)
            if trains:
                df = pd.DataFrame(trains, columns=["Train No", "Train Name", "From", "To"])
                st.dataframe(df)
            else:
                st.error("No trains found!")

    elif task == "Book Ticket":
        train_no = st.text_input("Train Number")
        seat_type = st.selectbox("Seat Type", ["lower", "middle", "upper", "side lower", "side upper"])
        name = st.text_input("Passenger Name")
        age = st.number_input("Passenger Age", min_value=0, max_value=120)
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        if st.button("Book"):
            book_ticket(train_no, seat_type, name, age, gender)

    elif task == "Cancel Ticket":
        train_no = st.text_input("Train Number")
        seat_no = st.number_input("Seat Number", min_value=1, step=1)
        if st.button("Cancel"):
            cancel_ticket(train_no, seat_no)

# ---------------- ADMIN DASHBOARD ---------------- #
def admin_dashboard():
    st.subheader("Admin Dashboard")
    task = st.selectbox("Choose Task", ["Add Train", "View Seats", "Delete Train"])

    if task == "Add Train":
        train_no = st.text_input("Train Number")
        train_name = st.text_input("Train Name")
        start = st.text_input("Start Destination")
        end = st.text_input("End Destination")
        if st.button("Add Train"):
            add_train(train_no, train_name, start, end)

    elif task == "View Seats":
        train_no = st.text_input("Train Number")
        if st.button("View Seats"):
            view_seats(train_no)

    elif task == "Delete Train":
        train_no = st.text_input("Train Number")
        if st.button("Delete Train"):
            delete_train(train_no)

# ---------------- RUN APP ---------------- #
if __name__ == "__main__":
    main()
