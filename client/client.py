import grpc
import banking_pb2
import banking_pb2_grpc


# =========================
# Configuration
# Do NOT hardcode in logic — use global variable
# =========================
SERVER_HOST = "localhost"
SERVER_PORT = 50051


# =========================
# Color Codes
# =========================
class Color:
    RESET = "\033[0m"

    MENU = "\033[94m"      # For menu options (BLUE)
    INPUT = "\033[93m"     # For user input prompts (YELLOW)
    OUTPUT = "\033[92m"    # For server responses/output (GREEN)


# =========================
# Client Menu Functions
# =========================

def get_balance(stub):
    user_id = input(Color.INPUT + "Enter User ID: " + Color.RESET)

    response = stub.GetBalance(
        banking_pb2.BalanceRequest(user_id=user_id)
    )

    print(Color.OUTPUT + f"\n[ GetBalance Response ]\n"
          f"User ID: {response.user_id}\n"
          f"Balance: {response.balance}\n"
          f"Message: {response.message}\n" + Color.RESET)


def update_balance(stub):
    user_id = input(Color.INPUT + "Enter User ID: " + Color.RESET)

    try:
        amount = float(input(Color.INPUT + "Enter Amount (+ / -): " + Color.RESET))
    except ValueError:
        print(Color.OUTPUT + "Invalid amount! Must be a number.\n" + Color.RESET)
        return

    response = stub.UpdateBalance(
        banking_pb2.UpdateBalanceRequest(user_id=user_id, amount=amount)
    )

    print(Color.OUTPUT + f"\n[ UpdateBalance Response ]\n"
          f"User ID: {response.user_id}\n"
          f"Previous Balance: {response.previous_balance}\n"
          f"New Balance: {response.new_balance}\n"
          f"Message: {response.message}\n" + Color.RESET)


def transfer_money(stub):
    from_user = input(Color.INPUT + "From User: " + Color.RESET)
    to_user = input(Color.INPUT + "To User: " + Color.RESET)

    try:
        amount = float(input(Color.INPUT + "Amount: " + Color.RESET))
    except ValueError:
        print(Color.OUTPUT + "Invalid amount! Must be a number.\n" + Color.RESET)
        return

    response = stub.InitiateTransfer(
        banking_pb2.TransferRequest(
            from_user=from_user,
            to_user=to_user,
            amount=amount
        )
    )

    print(Color.OUTPUT + f"\n[ InitiateTransfer Response ]\n"
          f"Status: {response.status}\n"
          f"Message: {response.message}\n" + Color.RESET)


def view_history(stub):
    user_id = input(Color.INPUT + "Enter User ID: " + Color.RESET)

    response = stub.GetTransactionHistory(
        banking_pb2.TransactionHistoryRequest(user_id=user_id)
    )

    print(Color.OUTPUT + f"\n[ TransactionHistory Response ]\n"
          f"User ID: {response.user_id}\n" + Color.RESET)

    if len(response.transactions) == 0:
        print(Color.OUTPUT + "No transactions found.\n" + Color.RESET)
        return

    print(Color.OUTPUT + "Transactions:" + Color.RESET)

    for tx in response.transactions:
        print(Color.OUTPUT +
              f"- Type: {tx.type}\n"
              f"  Amount: {tx.amount}\n"
              f"  From: {tx.from_user}\n"
              f"  To: {tx.to_user}\n"
              f"  Timestamp: {tx.timestamp}\n"
              + Color.RESET)


# =========================
# Main Program
# =========================

def main():
    # Establish gRPC connection using global port variable
    channel = grpc.insecure_channel(f"{SERVER_HOST}:{SERVER_PORT}")

    # Stubs
    account_stub = banking_pb2_grpc.AccountManagementServiceStub(channel)
    txn_stub = banking_pb2_grpc.TransactionServiceStub(channel)

    while True:
        print(Color.MENU + "\n=== gRPC Banking Client ===" + Color.RESET)
        print(Color.MENU + "1. Get Balance")
        print("2. Update Balance")
        print("3. Transfer Money")
        print("4. View Transaction History")
        print("5. Exit" + Color.RESET)

        choice = input(Color.INPUT + "Choose an option: " + Color.RESET)

        if choice == "1":
            get_balance(account_stub)

        elif choice == "2":
            update_balance(account_stub)

        elif choice == "3":
            transfer_money(txn_stub)

        elif choice == "4":
            view_history(txn_stub)

        elif choice == "5":
            print(Color.MENU + "Exiting... Bye!" + Color.RESET)
            break

        else:
            print(Color.OUTPUT + "Invalid choice! Please try again.\n" + Color.RESET)


if __name__ == "__main__":
    main()
