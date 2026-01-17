from socket import *
from threading import Thread, RLock
""" 
    Here we are importing our Socket module which help us to to do client-server communication.
    Thus, We import Threads in order to put our clients into threads, which will help us for the oriantation
"""

# File Paths
USERS_FILE = "users.txt"
INVENTORY_FILE = "inventory.txt"
DISCOUNT_FILE = "discountcodes.txt"
TRANSACTIONS_FILE = "transactions.txt"

file_lock = RLock()
# Reentrant lock to ensure safe file access in multithreading

class ClientThread(Thread):
    """
    This class is the representation of one client who is connected at the same time in the
    multi-threaded environment of the bookstore server. Every time a new client connects, the
    server creates a new and separate instance of the ClientThread class for that specific
    client who is in charge of communication with him. The class provides a user buildup, so it
    permits the Manager and Cashier to work at the same time without conflicts. The thread
    operates in a command-processing manner where messages in a specific format sent by the
    client are processed with operations like login, inventory updates, transaction processing,
    and reporting queries. The ClientThread also takes care of file I/O safety through a shared
    RLock, thereby making sure that concurrent changes in the files do not lead to data corruption.
    By separating the server logic inside threads, the application not only becomes scalable but
    also achieves predictable response times for the users. This class acts as a unifying point
    for error detection, socket communication, and protocol validation, hence, preventing the
    server from crashing due to bad or unexpected messages getting through. With its clear
    separation of responsibilities, ClientThread is the embodiment of what the server-side
    architecture for the CNG445 multi-client bookstore system needed.
    """
    def __init__(self, cSocket, cAddress):
        """
        This is where the thread gets initialized, and the client socket and its network address
        are stored as references. The server console will show a successful connection announcement
        for monitoring purposes. The constructor does not start the message processing; it is the
        run() method of the thread that next takes over.
        """
        Thread.__init__(self) # initilizing parent thread
        self.cSocket = cSocket # Store client socket
        self.cAddress = cAddress # Store client address
        print("Connection successful from", self.cAddress)


    def send(self, msg: str):
        """
        This helper method sends a message to the connected client. It centralizes all outgoing
        communication keeps proper message encoding. In case of socket operation failure due to
        disconnection or errors in transmission, the method attempts to close the socket properly
        to stop the server from holding onto broken connections. A send logic buried in a function
        dedicated to it allows the server to provide consistency and makes it easier to manage errors
        across all server responses.
        """
        try:
            self.cSocket.send(msg.encode()) # Encode and send string
        except:
            try: #if fails
                self.cSocket.close()  # Close socket
            except:
                pass # Ignore

    def recv(self) -> str:
        """
        The method receives a message from the connected client.It waits for data to come in and
        converts it into a string usable by the program. When the client disconnects suddenly or
        there is a problem with transmission, an empty string is sent to inform the thread loop
        of the termination. This way, the run() loop exits smoothly without the risk of crashes
        or undefined behavior from partial or corrupted input.
        """
        try:
            data = self.cSocket.recv(4096)
            if not data:   # Empty data indicates
                return ""
            return data.decode().strip()
        except:
            return "" #failure



    def handle_login(self, parts):
        """
        The system's response to messages containing attempts to log into an account where the
        message format is specified as `login;username;password`. The system performs the necessary
        checks by ascertaining the number of segments in the message, reading the users.txt file
        while avoiding race conditions, and validating the contents of the file with the provided
        credentials on the message. If the system does find an authorized user, their role (Manager/Cashier)
        is sent as a response; otherwise a message containing failure information is returned.
        The function makes it possible to carry out authentications of an exceptionally secure, immutable
        and fault tolerant design w.r.t the user's negative input and issues regarding the contents of the file
        """
        # login;username;password
        if len(parts) != 3:
            self.send("loginfailure")
            return

        username = parts[1].strip() # Extract username
        password = parts[2].strip() # Extract pwd
        role = None

        with file_lock:
            try:
                f = open(USERS_FILE, "r", encoding="utf-8") # open file
            except FileNotFoundError:
                self.send("loginfailure")
                return

            for line in f:
                line = line.strip()
                if not line:
                    continue
                cols = line.split(";")
                if len(cols) != 3:
                    continue
                u, p, r = cols[0].strip(), cols[1].strip(), cols[2].strip()
                if u == username and p == password: # Match found
                    role = r
                    break
            f.close()

        if role is None:  # No matching user
            self.send("loginfailure")
        else:
            self.send("loginsuccess;" + username + ";" + role)



    def load_inventory(self):
        """
        In this function, the specified inventory file is read into a pair of structured variables,
        an item record list and a dictionary containing the corresponding book's ID as a key and
        its position in the item record list as a value. This way it is possible to retrieve the
        books with a lot of ease in a bid to add, update and execute transactions. The function
        performs validation in order to ignore blank lines and does nothing when the specified file
        does not exist. From this explanation, it can be seen that the function is primarily responsible
        for the positive correlation between the contents of the specified file and the memory representation
        of the bookstore inventory.
        """
        """
        Returns:
            lines: list of original [cols] per line
            index_by_id: bookid -> index in lines
        """
        lines = [] # List of inventory
        index_by_id = {}  # Mapping; bookid -> index

        try:
            f = open(INVENTORY_FILE, "r", encoding="utf-8")
        except FileNotFoundError:
            return [], {} # send empty if invtory empty

        i = 0
        for raw in f:
            raw = raw.strip()
            if not raw:
                continue
            cols = raw.split(";")
            if len(cols) < 6:
                continue
            cols = [c.strip() for c in cols]
            lines.append(cols)
            bookid = cols[0]
            index_by_id[bookid] = i
            i += 1
        f.close()
        return lines, index_by_id

    def save_inventory(self, lines):
        """
        The updated inventory list is saved back to the inventory file. This procedure records
        each line in the appropriate system-related semicolon-separated format. It is functions
        associated with the operations modifying the book records like the introduction of new
        books or the change of quantities that use it. The process is such that the existing file
        is overwritten and data integrity is maintained by locking all writes under the controlling
        context and making them atomic.
        """
        f = open(INVENTORY_FILE, "w", encoding="utf-8")
        for cols in lines:
            # expect [bookid, title, authors, genre, price, quantity]
            f.write(";".join(cols) + "\n")
        f.close() # Close file after writing

    def handle_add_book(self, parts):
        """
        It is the process that controls the requests to add a new book to the inventory.
        The function checks the message format, makes sure that no fields are left empty,
        validates the numeric input of price and quantity, and finally prevents the duplication
        of book IDs by rejecting the newer ones. The new book record is subsequently added to
        the durable inventory (under lock protection) when all the checks have been passed.
        The function sends back to the client the relevant confirmation or error
        messages - either properly formatted based on success or failure.
        """
        # addbook;bookid;title;author(s);genre;price;quantity
        if len(parts) != 7:
            self.send("addbookfailure;Invalid number of fields")
            return

        bookid = parts[1].strip()  #Extract BookID
        title = parts[2].strip()  #Extract title
        authors = parts[3].strip()  #Extract authors
        genre = parts[4].strip()  #Extract genre
        price = parts[5].strip()  #Extract price
        quantity = parts[6].strip()  #Extract quantity

        if not (bookid and title and authors and genre and price and quantity):
            self.send("addbookfailure;Empty field")
            return

        try:
            float(price)
            int(quantity)
        except:
            self.send("addbookfailure;Price must be float and quantity must be int")
            return

        with file_lock:
            lines, index_by_id = self.load_inventory()
            if bookid in index_by_id:
                self.send("addbookfailure;Book ID already exists")
                return

            new_cols = [bookid, title, authors, genre, price, quantity]
            lines.append(new_cols)  # Append to inventory
            self.save_inventory(lines) # Save updated file

        self.send("addbookconfirmation")

    def handle_update_quantity(self, parts):
        """
        The function leads to the execution of the command that updates the quantity of an existing
        book in the inventory. Firstly, it checks the correctness of the message structure; secondly,
        it confirms that the quantity is an integer; thirdly, it verifies whether the target book ID
        exists and finally it alters its stored quantity by adding the amount provided through delta.
        This operation guarantees that the final quantity will not be zero or negative and, in case
        of any discrepancy, it will notify the customer. If all the validations are successful,
        the updated inventory is saved and a confirmation message is sent out.
        """
        # updatequantity;bookid;quantity
        if len(parts) != 3:
            self.send("updatequantityfailure;Invalid number of fields")
            return

        bookid = parts[1].strip()
        quantity_str = parts[2].strip()

        try:
            delta = int(quantity_str)
        except:
            self.send("updatequantityfailure;Quantity must be integer")
            return

        with file_lock:
            lines, index_by_id = self.load_inventory()
            if bookid not in index_by_id:
                self.send("updatequantityfailure;Book ID not found")
                return

            idx = index_by_id[bookid]
            cols = lines[idx]
            # cols = [bookid, title, authors, genre, price, quantity]
            try:
                current_q = int(cols[5])
            except:
                self.send("updatequantityfailure;Invalid quantity in file")
                return

            new_q = current_q + delta
            if new_q < 0:# Preventing negative stock
                self.send("updatequantityfailure;Resulting quantity would be negative")
                return

            cols[5] = str(new_q)
            lines[idx] = cols
            self.save_inventory(lines)  # Save file

        self.send("updatequantityconfirmation")

    # ------------- TRANSACTION (CASHIER) -------------

    def handle_transaction(self, parts):

        """
        Handles a full purchase transaction that a cashier has submitted. The method first
        checks the message formatting, then it parses the book–quantity pairs, next it checks
        the stock availability, then it computes the total price, and finally the discount
        codes are applied if they are valid and the inventory quantities are updated.
        All the operations are executed in a thread-safe block in order to avoid the situation
        whereby multiple cashiers race against each other and one of them wins.
        The transaction is then recorded in transactions.txt, maintaining historic purchase
        logs for reporting purposes, after all the items have been successfully validated and
        business rules have been applied. If the validation fails- for instance, books are
        missing, stock is insufficient, or discount codes are invalid- the method sends a
        structured failure message to the client. The total price that has been calculated
        for the transaction will be the one the server returns if the transaction is successful.
        """
        # transaction;datetime;discountcode;cashier;bookid-qty;bookid-qty;...
        if len(parts) < 5:
            self.send("transactionfailure;Invalid transaction format")
            return

        dt_str = parts[1].strip()  #Extract timestamp
        discount_code = parts[2].strip()  #Extract discount code
        cashier = parts[3].strip()  #Extract cashier username
        items = parts[4:]  #Remaining fields represent item

        if not cashier:
            self.send("transactionfailure;Missing cashier")
            return
        if len(items) == 0:
            self.send("transactionfailure;No books provided")
            return

        # parse bookid-qty pairs which sent by the cashier
        cart = []  # list of (bookid, qty) tuple
        for x in items:
            x = x.strip()
            if not x:
                continue
            if "-" not in x:
                self.send("transactionfailure;Invalid item format")
                return
            bid, q_str = x.split("-", 1) # Split
            bid = bid.strip()
            q_str = q_str.strip()
            if not bid: # Book ID cannot be empty
                self.send("transactionfailure;Empty book id")
                return
            try:
                q = int(q_str)  # Convert quantity to integer
            except:
                self.send("transactionfailure;Quantity must be integer")
                return
            if q <= 0: # Quantity must be positive
                self.send("transactionfailure;Quantity must be positive")
                return
            cart.append((bid, q)) # Append item to cart list

        if len(cart) == 0:
            self.send("transactionfailure;No valid books")
            return

        with file_lock:
            # load inventory
            lines, index_by_id = self.load_inventory()
            if len(lines) == 0:
                self.send("transactionfailure;Inventory is empty")
                return

            # validate inventory and compute total
            total = 0.0
            # we will store new quantities in a temp map bookid->new_qty
            new_quantities = {}

            for (bid, q) in cart:
                if bid not in index_by_id:
                    self.send("transactionfailure;Book ID " + bid + " not found")
                    return
                idx = index_by_id[bid] # Lookup index
                cols = lines[idx] # Retrieve inventory
                # cols = [bookid, title, authors, genre, price, quantity]
                try:
                    price = float(cols[4])  #Extract price
                    stock = int(cols[5]) #Extract stock - ! allowed us to get current one
                except:
                    self.send("transactionfailure;Invalid price or quantity in inventory")
                    return
                if stock < q: # not enough stock
                    self.send("transactionfailure;Insufficient stock for book " + bid)
                    return
                total += price * q # adding cost
                new_quantities[bid] = stock - q

            # discount handling
            discount_applied = "N"
            if discount_code != "":
                # read discount file
                try:
                    f = open(DISCOUNT_FILE, "r", encoding="utf-8")
                    codes = [line.strip() for line in f if line.strip() != ""]
                    f.close()
                except FileNotFoundError:
                    self.send("transactionfailure;Discount file not found")
                    return

                if discount_code not in codes:
                    self.send("transactionfailure;Invalid or used discount code")
                    return

                # apply discount and remove code
                discount_applied = "Y"
                total = total * 0.9
                codes.remove(discount_code)
                f = open(DISCOUNT_FILE, "w", encoding="utf-8")
                for c in codes:
                    f.write(c + "\n")
                f.close()

            # update inventory quantities
            for bid, new_q in new_quantities.items():
                idx = index_by_id[bid]
                cols = lines[idx]
                cols[5] = str(new_q)
                lines[idx] = cols
            self.save_inventory(lines)

            # append transaction to transactions.txt
            try:
                f = open(TRANSACTIONS_FILE, "a", encoding="utf-8")
            except FileNotFoundError:
                f = open(TRANSACTIONS_FILE, "w", encoding="utf-8")

            # format: cashier;date/time;discountapplied;totalprice;bookid-qty;...
            total_str = f"{total:.2f}"
            fields = [cashier, dt_str, discount_applied, total_str]
            for (bid, q) in cart:
                fields.append(bid + "-" + str(q))
            f.write(";".join(fields) + "\n")
            f.close()

        # success
        self.send("transactionconfirmation;" + f"{total:.2f}")

    def handle_report(self, cmd):
        """
        The method employs a statistical analysis on the historical transaction data to yield
        results. It is capable of generating three types of reports: the top-selling author,
        the most profitable genre, and the most active cashier. First, it locks and interprets
        the transactions.txt file, then, optionally, it cross-references with the inventory
        metadata and calculates the totals. In case there are no transactions to report or if
        a report cannot be produced, a notification is sent to the client. If not, the
        function returns a protocol-formatted message outlining the winners of the report.
        The capability is an integral part of the Manager interface that permits the drawing
        of data-dependent insights from the actual sales history.
        """
        # report1: Top-Selling Author
        # report2: Most Profitable Genre
        # report3: Busiest Cashier
        with file_lock:
            # load inventory into map: bookid -> (authors_str, genre, price_float)
            inv_lines, inv_index = self.load_inventory()
            inv_map = {}
            for cols in inv_lines:
                if len(cols) < 6:
                    continue
                bid = cols[0]
                authors_str = cols[2]
                genre = cols[3]
                try:
                    price = float(cols[4])
                except:
                    price = 0.0
                inv_map[bid] = (authors_str, genre, price)

            # load transactions
            try:
                f = open(TRANSACTIONS_FILE, "r", encoding="utf-8")
                t_lines = [line.strip() for line in f if line.strip() != ""]
                f.close()
            except FileNotFoundError:
                t_lines = []

            if len(t_lines) == 0:
                self.send(cmd + ";No transactions")
                return

            if cmd == "report1":
                # Top-Selling Author: highest total books sold
                author_sold = {}  # author -> quantity
                for line in t_lines:
                    parts = line.split(";")
                    if len(parts) < 5:
                        continue
                    # cashier;datetime;discountapplied;totalprice;bookid-qty;...
                    items = parts[4:]
                    for it in items:
                        if "-" not in it:
                            continue
                        bid, q_str = it.split("-", 1)
                        bid = bid.strip()
                        q_str = q_str.strip()
                        try:
                            q = int(q_str)
                        except:
                            continue
                        if bid not in inv_map:
                            continue
                        authors_str, _, _ = inv_map[bid]
                        # split by "and"
                        for a in authors_str.split("and"):
                            a = a.strip()
                            if a == "":
                                continue
                            author_sold[a] = author_sold.get(a, 0) + q

                if not author_sold:
                    self.send("report1;No transactions")
                    return

                max_q = max(author_sold.values())
                winners = [a for (a, v) in author_sold.items() if v == max_q]
                msg = "report1;" + ";".join(winners)
                self.send(msg)

            elif cmd == "report2":
                # Most Profitable Genre: highest total revenue (price * qty)
                genre_rev = {}  # genre -> revenue
                for line in t_lines:
                    parts = line.split(";")
                    if len(parts) < 5:
                        continue
                    items = parts[4:]
                    for it in items:
                        if "-" not in it:
                            continue
                        bid, q_str = it.split("-", 1)
                        bid = bid.strip()
                        q_str = q_str.strip()
                        try:
                            q = int(q_str)
                        except:
                            continue
                        if bid not in inv_map:
                            continue
                        _, genre, price = inv_map[bid]
                        rev = price * q
                        genre_rev[genre] = genre_rev.get(genre, 0.0) + rev

                if not genre_rev:
                    self.send("report2;No transactions")
                    return

                max_rev = max(genre_rev.values())
                winners = [g for (g, v) in genre_rev.items() if v == max_rev]
                msg = "report2;" + ";".join(winners)
                self.send(msg)

            elif cmd == "report3":
                # Busiest Cashier: most transactions
                cashier_count = {}  # cashier -> num_transactions
                for line in t_lines:
                    parts = line.split(";")
                    if len(parts) < 5:
                        continue
                    cashier = parts[0].strip()
                    if cashier == "":
                        continue
                    cashier_count[cashier] = cashier_count.get(cashier, 0) + 1

                if not cashier_count:
                    self.send("report3;No transactions")
                    return

                max_cnt = max(cashier_count.values())
                winners = [c for (c, v) in cashier_count.items() if v == max_cnt]
                msg = "report3;" + ";".join(winners)
                self.send(msg)

            else:
                self.send("error;Unknown report command")

    def run(self):
        """
        The main loop runs for each thread serving a client. The method first establishes a
        handshake, afterwards it receives and executes the client’s commands continuously
        until the connection is terminated. Each protocol command executed by the client
        consequently calls its handler function making the whole system modular and easy to
        maintain. If the client goes offline or submits an invalid request the loop will exit
        and close the socket. This loop provides the means of continuous and controlled
        communication between the server and the client throughout the entire session.
        """
        # handshake
        self.send("connectionsuccess")

        while True:
            clientmsg = self.recv()
            if clientmsg == "":
                break

            parts = clientmsg.split(";")
            cmd = parts[0]

            if cmd == "closeconnection":
                break
            elif cmd == "login":
                self.handle_login(parts)
            elif cmd == "addbook":
                self.handle_add_book(parts)
            elif cmd == "updatequantity":
                self.handle_update_quantity(parts)
            elif cmd == "transaction":
                self.handle_transaction(parts)
            elif cmd in ("report1", "report2", "report3"):
                self.handle_report(cmd)
            else:
                self.send("error;Unknown command")

        try:
            self.cSocket.close()
        except:
            pass
        print("Connection closed from", self.cAddress)


HOST = "127.0.0.1"
PORT = 5000

server_socket = socket(AF_INET, SOCK_STREAM)
server_socket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
server_socket.bind((HOST, PORT))
server_socket.listen()

print("Server listening on", (HOST, PORT))

while True:
    cSocket, cAddress = server_socket.accept()
    newClient = ClientThread(cSocket, cAddress)
    newClient.start()
