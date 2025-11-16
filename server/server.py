import grpc
from concurrent import futures
from datetime import datetime

import banking_pb2
import banking_pb2_grpc

# =========================
# Configuration
# =========================
SERVER_PORT = 50051


# =========================
# In-Memory Database
# =========================
accounts = {
    "user1": 5000,
    "user2": 3000,
    "user3": 10000
}

transactions = {
    "user1": [],
    "user2": [],
    "user3": []
}


# =========================
# Helper Functions (DRY)
# =========================

def user_exists(user_id):
    """Check if a user exists in the accounts DB."""
    return user_id in accounts


def validate_amount(amount):
    """Ensure amount is positive and non-zero."""
    return amount > 0


def get_balance(user_id):
    """Return the balance for a user (safe accessor)."""
    return accounts.get(user_id, 0)


def add_transaction(user_id, tx_type, amount, from_user, to_user):
    """
    Add a transaction to the transaction history.
    tx_type: 'DEBIT' or 'CREDIT'
    """
    entry = banking_pb2.TransactionEntry(
        type=tx_type,
        amount=amount,
        from_user=from_user,
        to_user=to_user,
        timestamp=datetime.now().isoformat()
    )
    transactions[user_id].append(entry)


# =========================
# Account Management Service
# =========================
class AccountManagementService(banking_pb2_grpc.AccountManagementServiceServicer):

    def GetBalance(self, request, context):
        user_id = request.user_id

        # Check if user exists
        if not user_exists(user_id):
            return banking_pb2.BalanceResponse(
                user_id=user_id,
                balance=0.0,
                message="USER_NOT_FOUND"
            )

        return banking_pb2.BalanceResponse(
            user_id=user_id,
            balance=get_balance(user_id),
            message="SUCCESS"
        )

    def UpdateBalance(self, request, context):
        user_id = request.user_id
        amount = request.amount

        # User validation
        if not user_exists(user_id):
            return banking_pb2.UpdateBalanceResponse(
                user_id=user_id,
                previous_balance=0.0,
                new_balance=0.0,
                message="USER_NOT_FOUND"
            )

        # Amount validation
        if not validate_amount(abs(amount)):
            return banking_pb2.UpdateBalanceResponse(
                user_id=user_id,
                previous_balance=get_balance(user_id),
                new_balance=get_balance(user_id),
                message="INVALID_AMOUNT"
            )

        previous = get_balance(user_id)
        new_balance = previous + amount

        # Prevent negative balance
        if new_balance < 0:
            return banking_pb2.UpdateBalanceResponse(
                user_id=user_id,
                previous_balance=previous,
                new_balance=previous,
                message="INSUFFICIENT_FUNDS"
            )

        # Update account balance
        accounts[user_id] = new_balance

        # Record transaction entry (positive = CREDIT, negative = DEBIT)
        if amount > 0:
            add_transaction(user_id, "CREDIT", amount, "SYSTEM", user_id)
        else:
            add_transaction(user_id, "DEBIT", abs(amount), user_id, "SYSTEM")

        return banking_pb2.UpdateBalanceResponse(
            user_id=user_id,
            previous_balance=previous,
            new_balance=new_balance,
            message="SUCCESS"
        )


# =========================
# Transaction Service
# =========================
class TransactionService(banking_pb2_grpc.TransactionServiceServicer):

    def InitiateTransfer(self, request, context):
        from_user = request.from_user
        to_user = request.to_user
        amount = request.amount

        # Validate distinct users
        if from_user == to_user:
            return banking_pb2.TransferResponse(
                status="FAILED",
                message="CANNOT_TRANSFER_TO_SELF"
            )

        # Validate users exist
        if not user_exists(from_user) or not user_exists(to_user):
            return banking_pb2.TransferResponse(
                status="FAILED",
                message="USER_NOT_FOUND"
            )

        # Validate amount
        if not validate_amount(amount):
            return banking_pb2.TransferResponse(
                status="FAILED",
                message="INVALID_AMOUNT"
            )

        # Check sufficient funds
        if accounts[from_user] < amount:
            return banking_pb2.TransferResponse(
                status="FAILED",
                message="INSUFFICIENT_FUNDS"
            )

        # Process transfer
        accounts[from_user] -= amount
        accounts[to_user] += amount

        # Record transactions
        add_transaction(from_user, "DEBIT", amount, from_user, to_user)
        add_transaction(to_user, "CREDIT", amount, from_user, to_user)

        return banking_pb2.TransferResponse(
            status="SUCCESS",
            message="TRANSFER_COMPLETED"
        )

    def GetTransactionHistory(self, request, context):
        user_id = request.user_id

        # Validate user
        if not user_exists(user_id):
            return banking_pb2.TransactionHistoryResponse(
                user_id=user_id,
                transactions=[]
            )

        return banking_pb2.TransactionHistoryResponse(
            user_id=user_id,
            transactions=transactions[user_id]
        )


# =========================
# gRPC Server Setup
# =========================
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    banking_pb2_grpc.add_AccountManagementServiceServicer_to_server(
        AccountManagementService(), server
    )
    banking_pb2_grpc.add_TransactionServiceServicer_to_server(
        TransactionService(), server
    )

    # Use global port variable
    server.add_insecure_port(f"[::]:{SERVER_PORT}")

    print(f"Server running on port {SERVER_PORT}...")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
