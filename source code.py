import sqlite3
import time

# --- 1. Database Setup and Connection ---
DATABASE_NAME = 'billing_system.db'

def connect_db():
    """Establishes a connection to the SQLite database."""
    return sqlite3.connect(DATABASE_NAME)

def setup_database():
    """Creates the necessary tables if they don't exist."""
    conn = connect_db()
    cursor = conn.cursor()
    # Table for available items
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            price REAL NOT NULL
        )
    ''')
    # Table for bills (header information)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bills (
            bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_date TEXT NOT NULL,
            total_amount REAL NOT NULL
        )
    ''')
    # Table for individual bill line items (details)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bill_details (
            detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price_per_unit REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (bill_id) REFERENCES bills (bill_id)
        )
    ''')
    conn.commit()
    conn.close()
    print("Database setup complete: Tables (items, bills, bill_details) ensured.")

# --- 2. Item Management Functions ---
def add_item(name, price):
    """Adds a new item to the 'items' table."""
    conn = None
    try:
        conn = connect_db()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO items (name, price) VALUES (?, ?)", (name, price))
        conn.commit()
        print(f"✅ Item '{name}' added successfully.")
    except sqlite3.IntegrityError:
        print(f"❌ Error: Item '{name}' already exists.")
    except Exception as e:
        print(f"❌ An error occurred while adding item: {e}")
    finally:
        if conn:
            conn.close()

def get_all_items():
    """Fetches all items from the 'items' table."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT item_id, name, price FROM items ORDER BY item_id")
    items = cursor.fetchall()
    conn.close()
    return items

def display_items(items):
    """Prints the list of items in a readable format."""
    if not items:
        print("\nNo items in the inventory. Please add some first.")
        return
    print("\n--- Available Items ---")
    print(f"{'ID':<4} | {'Name':<20} | {'Price (₹)':>10}")
    print("-" * 37)
    for item in items:
        print(f"{item[0]:<4} | {item[1]:<20} | {item[2]:>10.2f}")
    print("-" * 37)

# --- 3. Billing Functionality ---
def create_new_bill():
    """Handles the full process of creating and saving a new bill."""
    conn = connect_db()
    cursor = conn.cursor()
    
    items = get_all_items()
    if not items:
        print("\nCannot create a bill: Inventory is empty.")
        conn.close()
        return
    display_items(items)
    item_map = {item[0]: {'name': item[1], 'price': item[2]} for item in items}
    
    bill_items = []
    total_bill_amount = 0.0
    print("\n--- Create New Bill ---")
    
    while True:
        item_id_input = input("Enter Item ID to add (or 'D' for Done): ").strip()
        
        if item_id_input.upper() == 'D':
            break
        try:
            item_id = int(item_id_input)
            if item_id not in item_map:
                print("⚠ Invalid Item ID. Please try again.")
                continue
            
            quantity = int(input(f"Enter quantity for {item_map[item_id]['name']}: "))
            if quantity <= 0:
                print("⚠ Quantity must be greater than zero.")
                continue
            
            item_info = item_map[item_id]
            subtotal = round(item_info['price'] * quantity, 2)
            
            bill_items.append({
                'name': item_info['name'],
                'price_per_unit': item_info['price'],
                'quantity': quantity,
                'subtotal': subtotal
            })
            total_bill_amount += subtotal
            print(f"✅ Added {quantity} x {item_info['name']}. Subtotal: {subtotal:.2f}")
        except ValueError:
            print("⚠ Invalid input. Please enter a number for ID and quantity.")
        except Exception as e:
            print(f"❌ An unexpected error occurred: {e}")

    if not bill_items:
        print("❌ Bill cancelled as no items were added.")
        conn.close()
        return

    # 1. Insert into the 'bills' (header) table
    bill_date = time.strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute(
        "INSERT INTO bills (bill_date, total_amount) VALUES (?, ?)", 
        (bill_date, total_bill_amount)
    )
    new_bill_id = cursor.lastrowid

    # 2. Insert into the 'bill_details' (line items) table
    for item in bill_items:
        cursor.execute(
            """
            INSERT INTO bill_details 
            (bill_id, item_name, quantity, price_per_unit, subtotal) 
            VALUES (?, ?, ?, ?, ?)
            """, 
            (new_bill_id, item['name'], item['quantity'], item['price_per_unit'], item['subtotal'])
        )
    conn.commit()
    conn.close()
    
    print("\n" + "="*40)
    print(f"🎉 Bill #{new_bill_id} created successfully!")
    print(f"Date: {bill_date}")
    print(f"TOTAL AMOUNT: ₹{total_bill_amount:.2f}")
    print("="*40)

# --- 4. Reporting Functionality ---
def display_all_bills():
    """Fetches and displays all bills and their details."""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT bill_id, bill_date, total_amount FROM bills ORDER BY bill_id DESC")
    bills = cursor.fetchall()
    
    if not bills:
        print("\nNo bills recorded yet.")
        conn.close()
        return
    print("\n" + "="*50)
    print("              🧾 BILLING HISTORY 🧾")
    print("="*50)
    for bill in bills:
        bill_id, bill_date, total_amount = bill
        print(f"\n--- Bill ID: {bill_id} | Date: {bill_date} | Total: ₹{total_amount:.2f} ---")
        
        cursor.execute(
            "SELECT item_name, quantity, price_per_unit, subtotal FROM bill_details WHERE bill_id = ?",
            (bill_id,)
        )
        details = cursor.fetchall()
        print(f"{'Item Name':<20} | {'Qty':>5} | {'Price/Unit':>10} | {'Subtotal':>10}")
        print("-" * 50)
        for detail in details:
            item_name, quantity, price_per_unit, subtotal = detail
            print(f"{item_name:<20} | {quantity:>5} | {price_per_unit:>10.2f} | {subtotal:>10.2f}")
        print("-" * 50)
    conn.close()

# --- 5. Main Application Loop ---
def main():
    setup_database()
    
    # Optional: Seed the database with some initial data
    if not get_all_items():
        print("\nSeeding initial items...")
        add_item("Laptop Charger", 1500.00)
        add_item("Wireless Mouse", 850.50)
        add_item("USB Cable (Type C)", 150.00)
        add_item("Monitor Stand", 2500.00)

    while True:
        print("\n\n===== Simple Billing System Menu =====")
        print("1. View/Add Items")
        print("2. Create New Bill")
        print("3. View Billing History")
        print("4. Exit")
        
        choice = input("Enter your choice (1-4): ")
        
        if choice == '1':
            while True:
                items = get_all_items()
                display_items(items)
                print("\n--- Item Management ---")
                print("A. Add New Item")
                print("B. Back to Main Menu")
                item_choice = input("Enter option (A/B): ").upper()
                
                if item_choice == 'A':
                    name = input("Enter Item Name: ")
                    try:
                        price = float(input("Enter Price (e.g., 99.99): "))
                        if price <= 0:
                            print("⚠ Price must be positive.")
                            continue
                        add_item(name, price)
                    except ValueError:
                        print("⚠ Invalid price format.")
                elif item_choice == 'B':
                    break
                else:
                    print("⚠ Invalid option.")
        elif choice == '2':
            create_new_bill()
        elif choice == '3':
            display_all_bills()
        elif choice == '4':
            print("Exiting the Billing System. Goodbye! 👋")
            break
        else:
            print("⚠ Invalid choice. Please select a number between 1 and 4.")

# Execute the main function
if __name__ == '__main__':
    main()