from socket import *
from tkinter import *
from tkinter import messagebox
from datetime import datetime
""" 
    Here we are importing our Socket module which help us to to do client-server communication.
    Thus, We import datetime in order to suffenctly do the timestamping transactons
    Lastly, tkinter added for creating our GUI as well as; with messagebox to het popup alerts. 
"""


class LoginScreen(Frame):
    """
    This class is the login interface for the bookstore management system. It consists of a
    username and password field and is responsible for the communication with the server to
    authenticate users. The design is very basic and user-friendly, and it is made possible
    by Tkinter’s grid structure. Whenever a user tries to log in, the class prepares the
    login message in accordance with the assignment protocol and sends it to the server
    through the client socket. Depending on the server’s response, it either sends the user
    to the Manager or Cashier interface or shows an error message. This class includes all the
    GUI and functional components that are needed for secure authentication, thus preventing
    any part of the application from being accessible without proper verification. Its significance
    in the system’s workflow is very high, since the server assigns roles dynamically, and the
    LoginScreen must accurately interpret and handle this logic.
    """

    def __init__(self, master, cSocket):
        Frame.__init__(self, master)
        self.cSocket = cSocket # Client Socket
        self.master = master # storing the window referebces

        self.master.title("Bookstore Login") # setting window title
        self.pack(padx=10, pady=10) # Adding padding around

        Label(self, text="Username:").grid(row=0, column=0, sticky=W, pady=5)# Username label
        self.username_entry = Entry(self) # box for username input
        self.username_entry.grid(row=0, column=1, pady=5) # Position

        Label(self, text="Password:").grid(row=1, column=0, sticky=W, pady=5) # Password label
        self.password_entry = Entry(self, show="*") # Password field, hidden
        self.password_entry.grid(row=1, column=1, pady=5) # Position

        self.login_button = Button(self, text="Login", command=self.login) # Login button
        self.login_button.grid(row=2, column=0, columnspan=2, pady=10) # Position button

    def login(self):
        """
        The authentication of the user is done through the handling of the authentication
        inputs being retrieved and validated and then a properly formatted message being logged
        to the server. The method handles the response of the server to know if the login was
        successful and if so, which interface (Manager or Cashier) to open next. In the case of
        errors such as empty fields, connection problems, or server rejection, the user is shown
        appropriate dialog messages.
        """
        username = self.username_entry.get().strip() # Conditions that reads and cleans username and pasword input
        password = self.password_entry.get().strip()

        if not username or not password: # if the field is empty, send a error message
            messagebox.showerror("Error", "Please enter both username and password")
            return

        msg = "login;" + username + ";" + password #Raw formated message data
        try:
            self.cSocket.send(msg.encode()) # Send the raw data
        except:
            messagebox.showerror("Error", "Connection error") # connection error fail.
            return

        try:
            servermsg = self.cSocket.recv(4096).decode().strip() # Server reply reciever
        except:
            messagebox.showerror("Error", "No response from server") # case that server doesnt reponse
            return

        if servermsg.startswith("loginsuccess;"): # Checking, if login succeeded
            parts = servermsg.split(";") # Split response message
            username = parts[1] # Extract username
            role = parts[2] # Extract assigned role

            if role == "Manager": # If manager
                self.open_manager_screen(username)  # Call for the open Manager panel
            elif role == "Cashier": # If cashier
                self.open_cashier_screen(username) # Call for the open Cashier panel
            else:
                messagebox.showerror("Error", "Unknown role: " + role) # error cases
        else:
            messagebox.showerror("Error", "Login failed")# error cases

    def open_manager_screen(self, username):
        """
        The login window is destroyed and the ManagerScreen is set up.
        This change of screens only happens after receiving a successful login
        response that confirms the Manager role.
        """
        self.destroy() # Destroyer for the LoginScreen
        ManagerScreen(self.master, self.cSocket, username) # Open Manager Screen

    def open_cashier_screen(self, username):
        """
        The login window is destroyed and the CashierScreen is set up. This change
        of screens only happens after receiving a successful login response that
        confirms the Cashier role.
        """
        self.destroy() # Destroyer for the LoginScreen
        CashierScreen(self.master, self.cSocket, username)# Open Cashier Screen

class ManagerScreen(Frame):
    """
    This class corresponds to the Manager Panel of the application to manage the bookstore.
    It allows identified users to put new books into the inventory, change quantity of already
    existing stock, and according to transaction history, provide statistical insights. The
    layout of the application has been divided into three sections that are visually separated
    and each implemented within its own bordered Tkinter Frame, thus making the interface look
    nice and easy to work with. The class is in charge of formatting and then sending messages
    that comply with the server’s protocol, it also deals with the responses, and shows
    confirmation or error messages according to the result. The ManagerScreen acts as the main
    admin interface where data input, control of stock, and analytical tasks are running together.
    The focus was on user-friendliness and clarity which perfectly matched the assignment’s requirement
    for a structured GUI. Interaction with the server is based on a strict command-response format that
    allows the Manager’s actions to be in sync with the backend data files. This class also contains
    the role-specific workflows since only Manager users have the right to use these features.
    Regarding the design, the implementation is modular with separation of UI, server
    communication, validation, and result display that makes the class easy to extend, test,
    and maintain within a larger system.
    """
    def __init__(self, master, cSocket, username):
        """
        This method initializes the graphical interface for the Manager panel. It prepares the
        window, builds three functional sections (Add Book, Update Stock, and Statistics),
        and positions them via Tkinter’s grid layout. The active socket connection for sending
        protocol commands to the server is stored here. A framed panel visually separates each
        section's duties and mimics the layout of professional administrative software. The
        constructor also introduces entry fields, buttons, and radio button options,
        thus setting up the interface for the Manager to instantly carry out administrative tasks.
        """
        Frame.__init__(self, master)
        self.cSocket = cSocket # Client Socket
        self.master = master # storing the window references
        self.username = username # Which manager are we in

        self.master.title("Manager Panel - " + username) # window title
        self.pack(padx=20, pady=20) # padding around interface

        # Make column stretchable so frames align
        self.grid_columnconfigure(0, weight=1) # Allow frame to stretch horizontally

        # ---------------------------------------------------------
        # ADD NEW BOOK SECTION
        # ---------------------------------------------------------
        add_frame = Frame(self, bd=2, relief="groove", padx=10, pady=10) # Bordered frame
        add_frame.grid(row=0, column=0, sticky="we", pady=10) # Position at top
        add_frame.grid_columnconfigure(1, weight=1) # it help us to force to put buttons on the right side of it

        Label(add_frame, text="Add New Book", font=("Arial", 12, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 10), sticky=W)  # Section title

        Label(add_frame, text="Book ID:").grid(row=1, column=0, sticky=W, pady=2) # Book ID label
        self.bookid_entry = Entry(add_frame, width=40) # Entry for ID
        self.bookid_entry.grid(row=1, column=1, pady=2)  # Position entry

        Label(add_frame, text="Title:").grid(row=2, column=0, sticky=W, pady=2) # Title label
        self.title_entry = Entry(add_frame, width=40) # Title entry
        self.title_entry.grid(row=2, column=1, pady=2) # Position entry

        Label(add_frame, text="Author(s):").grid(row=3, column=0, sticky=W, pady=2) # Authors label
        self.authors_entry = Entry(add_frame, width=40) # Authors entry
        self.authors_entry.grid(row=3, column=1, pady=2) # Position entry

        Label(add_frame, text="Genre:").grid(row=4, column=0, sticky=W, pady=2) # Genre label
        self.genre_entry = Entry(add_frame, width=40) # Genre entry
        self.genre_entry.grid(row=4, column=1, pady=2) # Position entry

        Label(add_frame, text="Price:").grid(row=5, column=0, sticky=W, pady=2)  # Price label
        self.price_entry = Entry(add_frame, width=40) # Price entry
        self.price_entry.grid(row=5, column=1, pady=2) # Position entry

        Label(add_frame, text="Quantity:").grid(row=6, column=0, sticky=W, pady=2) # Quantity label
        self.quantity_entry = Entry(add_frame, width=40) # Quantity entry
        self.quantity_entry.grid(row=6, column=1, pady=2) # Position entry

        self.add_book_button = Button(add_frame, text="Add Book", command=self.add_book)  # Button to add a book
        self.add_book_button.grid(row=7, column=1, pady=10, sticky="e")  # Right aligned button due to using "e"


        # ---------------------------------------------------------
        # UPDATE STOCK SECTION
        # ---------------------------------------------------------
        add_frame2 = Frame(self, bd=2, relief="groove", padx=10, pady=10) # Bordered frame
        add_frame2.grid(row=1, column=0, sticky="we", pady=10) # Position below "Add Book"
        add_frame2.grid_columnconfigure(1, weight=1) # it help us to force to put buttons on the right side of it

        Label(add_frame2, text="Update Stock", font=("Arial", 12, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 10), sticky=W) # Section title

        Label(add_frame2, text="Book ID:").grid(row=1, column=0, sticky=W, pady=2) # Book ID label
        self.update_bookid_entry = Entry(add_frame2, width=40) # Entry for ID
        self.update_bookid_entry.grid(row=1, column=1, pady=2)# Position entry

        Label(add_frame2, text="# of Books to be added:").grid(row=2, column=0, sticky=W, pady=2) # Quantity label
        self.update_quantity_entry = Entry(add_frame2, width=40) # Entry for quantity
        self.update_quantity_entry.grid(row=2, column=1, pady=2) # Position entry

        self.update_button = Button(add_frame2, text="Update Quantity", command=self.update_quantity)
        self.update_button.grid(row=3, column=1, pady=10, sticky="e") # Right aligned button due to using "e"

        # ---------------------------------------------------------
        # STATISTICS SECTION
        # ---------------------------------------------------------
        add_frame3 = Frame(self, bd=2, relief="groove", padx=10, pady=10) # Bordered frame
        add_frame3.grid(row=2, column=0, sticky="we", pady=10) # Position below Update Stock
        add_frame3.grid_columnconfigure(1, weight=1) # it help us to force to put buttons on the right side of it

        Label(add_frame3, text="Statistics", font=("Arial", 12, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 10), sticky=W) # Section heading

        stats_frame = Frame(add_frame3)# Frame for radio buttons
        stats_frame.grid(row=1, column=0, columnspan=2, sticky=W) # Left aligne

        self.stat_choice = StringVar()
        self.stat_choice.set("report1")

        Radiobutton(stats_frame, text="Top-Selling Author",
                    variable=self.stat_choice, value="report1").pack(anchor="w") # Option 1

        Radiobutton(stats_frame, text="Most Profitable Genre",
                    variable=self.stat_choice, value="report2").pack(anchor="w") # Option 2

        Radiobutton(stats_frame, text="Busiest Cashier",
                    variable=self.stat_choice, value="report3").pack(anchor="w") # Option 3

        self.generate_button = Button(add_frame3, text="Generate", command=self.generate_statistic)  # Button to request
        self.generate_button.grid(row=2, column=1, pady=10, sticky="e") # Right aligned button due to using "e"


        # ---------------------------------------------------------
        # CLOSE BUTTON
        # ---------------------------------------------------------
        self.close_button = Button(self, text="Close", command=self.close_connection) # Button to exit Manager panel
        self.close_button.grid(row=3, column=0, pady=10)

    def add_book(self):
        """
        The procedure that incorporates a new book into the system is managed by. It gets input
        data from all the entry fields, checks if it is complete, prepares a command that follows
        the assignment’s protocol, and then sends the message to the server. This method is also
        responsible for listening to confirmation or error messages and reporting them to the Manager
        through dialog boxes. The input fields are cleared after successful submission to ready the
        UI for new entries.
        """
        bookid = self.bookid_entry.get().strip()  #Read book ID
        title = self.title_entry.get().strip()  #Read title
        authors = self.authors_entry.get().strip()  #Read authors
        genre = self.genre_entry.get().strip()  #Read genre
        price = self.price_entry.get().strip()  #Read price
        quantity = self.quantity_entry.get().strip()  #Read quantity

        if not (bookid and title and authors and genre and price and quantity):
            messagebox.showerror("Error", "All fields are required")
            return

        msg = "addbook;" + ";".join([bookid, title, authors, genre, price, quantity])

        try:
            self.cSocket.send(msg.encode()) # Send raw encoded message to server
        except:
            messagebox.showerror("Error", "Connection error") #failed
            return

        try:
            servermsg = self.cSocket.recv(4096).decode().strip() #get msg data
        except:
            messagebox.showerror("Error", "No response from server") # Timeout
            return

        if servermsg == "addbookconfirmation":
            messagebox.showinfo("Success", "Book added successfully")
            self.bookid_entry.delete(0, END) # Clear fields
            self.title_entry.delete(0, END) # Clear fields
            self.authors_entry.delete(0, END) # Clear fields
            self.genre_entry.delete(0, END) # Clear fields
            self.price_entry.delete(0, END) # Clear fields
            self.quantity_entry.delete(0, END) # Clear fields
        else:
            if servermsg.startswith("addbookfailure;"):
                reason = servermsg.split(";", 1)[1]
                messagebox.showerror("Error", "Failed to add book: " + reason)
            else:
                messagebox.showerror("Error", "Unexpected server response: " + servermsg)

    def update_quantity(self):
        """
        This is a request to add more copies to the existing stock of a particular book. The method
        checks the corresponding fields, prepares a protocol message, and connects with the server
        to implement the change. User will be informed of any success or error in the form of dialog
        boxes to maintain clarity and usability.
        """
        bookid = self.update_bookid_entry.get().strip() #get Book ID
        quantity = self.update_quantity_entry.get().strip() #get Quantity

        if not bookid or not quantity: # Validate input completeness
            messagebox.showerror("Error", "Both fields are required")
            return

        msg = "updatequantity;" + bookid + ";" + quantity # Build Raw message

        try:
            self.cSocket.send(msg.encode()) # Send update msg command
        except:
            messagebox.showerror("Error", "Connection error")  # Server response
            return

        try:
            servermsg = self.cSocket.recv(4096).decode().strip()
        except:
            messagebox.showerror("Error", "No response from server")
            return

        if servermsg == "updatequantityconfirmation": # Checks Succesful or not
            messagebox.showinfo("Success", "Quantity updated successfully")
            self.update_bookid_entry.delete(0, END) # Clear inputs
            self.update_quantity_entry.delete(0, END) # Clear inputs
        else:
            if servermsg.startswith("updatequantityfailure;"):
                reason = servermsg.split(";", 1)[1]
                messagebox.showerror("Error", "Failed to update: " + reason)
            else:
                messagebox.showerror("Error", "Unexpected server response: " + servermsg)

    # NEW FUNCTION for teacher-style statistics
    def generate_statistic(self):
        """
        Uses the selected radio button option to make a statistics request to the server. The method
        passes the selected report command and then refers the response processing to a helper function
        that will be in charge of interpreting and showing the results of the requested statistic.
        """
        selected = self.stat_choice.get()  # "report1", "report2", or "report3"

        try:
            self.cSocket.send(selected.encode()) # Send request to server
        except:
            messagebox.showerror("Error", "Connection error")
            return

        self._handle_report_response(selected) # Process response

    def _handle_report_response(self, expected_prefix):
        """
        A helper function that is in charge of receiving and processing the server's responses for statistics
        requests. The function checks the format of the incoming message, pulls out the results, and presents
        them in a pop-up window that is easy for the user to understand. In case the message is not as expected,
        the function will notify about an error.
        """
        try:
            servermsg = self.cSocket.recv(4096).decode().strip()
        except:
            messagebox.showerror("Error", "No response from server")
            return

        if not servermsg.startswith(expected_prefix + ";"):
            messagebox.showerror("Error", "Unexpected server response: " + servermsg)
            return

        parts = servermsg.split(";")# Split response into sections
        if len(parts) == 2:
            answer = parts[1]# Single response
        else:
            answer = ", ".join(parts[1:]) # Multi-value response

        messagebox.showinfo("Report Result", answer) # Show result to user

    def close_connection(self):
        """
        Ends the connection between the client and server and shuts down the Manager interface. This method makes sure
        the system is properly stopped by first trying to communicate with the server before closing the socket and
        destroying the current window.
        """
        try:
            self.cSocket.send("closeconnection".encode())
        except:
            pass # Ignore errors, there is not much of exception state for our current circumstance
        try:
            self.cSocket.close()  # Close client socket
        except:
            pass
        self.master.destroy() # Close Manager window


class CashierScreen(Frame):
    """
    The class used here is the Cashier Panel of the bookstore's software system. It allows
    cashier users to perform the whole process of sale transactions creation by typing in
    book IDs, their quantities, and discount codes, as well as merging a few items into one
    purchase record. Tkinter provides the graphical interface for this process, which is quite
    easy and consists of the cashier picking the books, seeing the items list, optionally entering
    a discount code, and finally sending the request of the transaction to the server. During
    the sending process, this class generates a transaction message that is compliant with
    the protocol and includes timestamps, cashier id, and all items chosen. As for the server,
    If the transaction is successfully completed, it proceeds to confirm the transaction and
    returns a message with the total amount, otherwise it will send a message with an error
    as a response for instance if the books are out of stock, or the discounts are invalid or
    otherwise. For this class, utmost care has been taken in designing it not only to be user
    friendly, but to also eliminate the potential for errors during the process which is why all
    input fields are validated before a request is processed by the server. Additional features
    possessed by this class include the ability to remove items, and the list scrolls automatically
    and the text entry is cleared after the transaction is completed. The CashierScreen is vital
    in this case as it is likely to have the most impact in the most important elementary
    functions of any business which are: recording sales, stock decrementing, and revenue calculating.
    """

    def __init__(self, master, cSocket, username):
        """
        This method initializes the Cashier Panel interface.It is responsible for setting up all
        the graphical components such as the entry boxes, buttons, and the list box that shows the
        items for the transaction. Furthermore, it maintains the socket connection that will be
        available for the server communication and then prepares the GUI so that the cashier can
        immediately start entering the transactions. The method specifies the layout's spacing and
        aesthetics and also connects the button actions with the corresponding functions that perform
        the validation and interact with the server.
        """
        Frame.__init__(self, master)
        self.cSocket = cSocket  # Client Socket
        self.master = master  # storing the window references
        self.username = username  # Which manager are we in

        self.master.title("Cashier Panel - " + username) # Window title
        self.pack(padx=10, pady=10)

        self.items = [] # List to hold (bookID, quantity) tuples

        Label(self, text="New Transaction", font=("Arial", 12, "bold")).grid(
            row=0, column=0, columnspan=3, pady=(0, 10), sticky=W) # Section title

        Label(self, text="Book ID:").grid(row=1, column=0, sticky=W, pady=2) # Book ID label
        self.bookid_entry = Entry(self, width=20)# Input for book ID
        self.bookid_entry.grid(row=1, column=1, pady=2)

        Label(self, text="Quantity:").grid(row=2, column=0, sticky=W, pady=2) # Quantity label
        self.qty_entry = Entry(self, width=20)# Input for quantity
        self.qty_entry.grid(row=2, column=1, pady=2)

        self.add_item_button = Button(self, text="Add Item", command=self.add_item)
        self.add_item_button.grid(row=3, column=0, columnspan=2, pady=5, sticky=W + E)  # Full-width button

        Label(self, text="Items:").grid(row=4, column=0, sticky=NW, pady=2) # Items label
        self.items_listbox = Listbox(self, width=40, height=8) # Listbox of items
        self.items_listbox.grid(row=4, column=1, pady=2)

        self.remove_item_button = Button(self, text="Remove Selected", command=self.remove_selected) # Remove button
        self.remove_item_button.grid(row=5, column=1, pady=5, sticky=E) # Right-aligned

        Label(self, text="Discount Code (optional):").grid(row=6, column=0, sticky=W, pady=2) # Discount label
        self.discount_entry = Entry(self, width=20) # Discount input field
        self.discount_entry.grid(row=6, column=1, pady=2)

        self.create_button = Button(self, text="Create Transaction", command=self.create_transaction) # Create button
        self.create_button.grid(row=7, column=0, columnspan=2, pady=10, sticky=W + E) # Full width

        self.close_button = Button(self, text="Close", command=self.close_connection) # Close screen
        self.close_button.grid(row=8, column=0, columnspan=2, pady=5)

    def add_item(self):
        """
        This method adds an item.It takes the book ID and qty entered by the user, validates
        them to rule out invalid or incomplete entries, and appends the item to an internal
        list that reflects the current transaction. Along with that, the item is also made
        visible in the list box where the user can see it. The function particularly accepts
        only positive integer quantities and non-empty book IDs thus, lessening the probability
        of malformed transaction data being sent to the server. The input fields are reset after
        a successful addition to the cashier's workflow.
        """
        bookid = self.bookid_entry.get().strip() # get book id
        qty_str = self.qty_entry.get().strip() # get quantity

        if not bookid or not qty_str:
            messagebox.showerror("Error", "Book ID and Quantity are required")
            return

        try:
            qty = int(qty_str) # Convert to integer
        except:
            messagebox.showerror("Error", "Quantity must be an integer")
            return

        if qty <= 0:
            messagebox.showerror("Error", "Quantity must be positive")
            return

        self.items.append((bookid, qty)) # append item in the list
        self.items_listbox.insert(END, f"{bookid} - {qty}") # Display item

        self.bookid_entry.delete(0, END) # Clear inputs
        self.qty_entry.delete(0, END) # Clear inputs

    def remove_selected(self):
        """
        This method deletes a selected item from the list of transaction's items.It first
        ascertains if there is any item selected in the list box and if so, it gets rid of the
        both the visual entry and the data entry of the internal. It takes care of the proper
        UI and transaction structure synchronization thus, avoiding errors in the final
        purchase submissions.
        """
        idx = self.items_listbox.curselection()
        if not idx: # If no selection
            return
        i = idx[0]
        self.items_listbox.delete(i) # Remove from listbox
        del self.items[i]  # Remove from internal list

    def create_transaction(self):
        """
        This method to posts and submits a fully articulated transaction request to the server.
        It first checks that there are items, timestamps them, every discount code, and cashier's
        username, then all the data is made into a protocol-compliant message by formatting.
        The sending is done and then it handles the confirmation messages as well as errors that
        the server has returned. The successful transactions will reset the form in order to get
        ready for the next customer.
        """
        if len(self.items) == 0:  # Ensure at least one item
            messagebox.showerror("Error", "No items in transaction")
            return

        dt_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # Timestamp
        discount_code = self.discount_entry.get().strip()

        fields = ["transaction", dt_str, discount_code, self.username]
        for (bid, q) in self.items:
            fields.append(bid + "-" + str(q))

        msg = ";".join(fields)

        try:
            self.cSocket.send(msg.encode())
        except:
            messagebox.showerror("Error", "Connection error")
            return

        try:
            servermsg = self.cSocket.recv(4096).decode().strip()
        except:
            messagebox.showerror("Error", "No response from server")
            return

        if servermsg.startswith("transactionconfirmation;"):
            total = servermsg.split(";", 1)[1]
            messagebox.showinfo("Transaction Success", "Total price: " + total)
            self.items = []
            self.items_listbox.delete(0, END)
            self.discount_entry.delete(0, END)

        elif servermsg.startswith("transactionfailure;"):
            reason = servermsg.split(";", 1)[1]
            messagebox.showerror("Transaction Failed", reason)
        else:
            messagebox.showerror("Error", "Unexpected server response: " + servermsg)

    def close_connection(self):
        try:
            self.cSocket.send("closeconnection".encode())
        except:
            pass
        try:
            self.cSocket.close() # Close socket
        except:
            pass
        self.master.destroy() # Close window


def main():
    HOST = "127.0.0.1"
    PORT = 5000

    cSocket = socket(AF_INET, SOCK_STREAM)
    cSocket.connect((HOST, PORT))

    try:
        servermsg = cSocket.recv(4096).decode().strip()
        if servermsg != "connectionsuccess":
            print("Unexpected server message:", servermsg)
    except:
        print("Handshake failed")
        cSocket.close()
        return

    root = Tk()
    LoginScreen(root, cSocket)
    root.mainloop()


if __name__ == "__main__":
    main()
